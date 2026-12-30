"""AI 网关 API 端点

代理 qwen4-35b-a3b（Chat，API Key 云端访问）、BGE-M3（Embeddings）与
qwen-audio-3.1-tts-flash（TTS）模型服务，
并提供基于推理结果切片的"AI 解读"与实验记录语义检索能力。
"""

import asyncio
import base64
import hashlib
import json
import logging

import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.api.predict import _load_prediction_volume, render_prediction_snapshot
from app.core.config import settings
from app.core.database import get_db
from app.schemas.schemas import (
    AiChatRequest,
    AiChatResponse,
    AiEmbedRequest,
    AiEmbedResponse,
    ExperimentSearchItem,
    ExperimentSearchRequest,
    ExperimentSearchResponse,
    ExperimentWithMetric,
    InterpretSliceRequest,
    InterpretSliceResponse,
    AiTtsRequest,
    AiAsrResponse,
)
from app.services import experiment_service
from app.services.ai_service import AiUpstreamError, ai_service

router = APIRouter(prefix="/api/ai", tags=["ai"])
logger = logging.getLogger(__name__)

# 切片解读系统提示词（BraTS 分割标签语义）
_INTERPRET_SYSTEM_PROMPT = (
    "你是一名神经影像分析助手，正在协助查看脑肿瘤分割实验结果。"
    "图片为脑部 MRI 切片，上面叠加了模型预测的分割结果，颜色含义如下："
    "红色 = 坏死/非增强肿瘤核心 (NCR/NET)，绿色 = 瘤周水肿 (Edema)，"
    "蓝色 = 增强肿瘤 (Enhancing Tumor)。"
    "请用中文给出专业但易懂的解读：描述影像所见、各分割区域的分布特征，"
    "并对分割结果的合理性给出简要评估。回答控制在 300 字以内。"
)

_DEFAULT_QUESTION = "请解读这张脑肿瘤 MRI 切片及其分割叠加结果。"


@router.get("/health")
async def ai_health():
    """聚合查询两个模型服务的健康状态"""
    return await ai_service.health()


def _sse(event: str, data: dict) -> str:
    """组装一条 SSE 消息"""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/chat")
async def ai_chat(req: AiChatRequest):
    """通用对话代理（OpenAI 兼容 messages，支持 base64 图像）

    stream=True 时返回 SSE 流：event=delta（文本片段）/ event=done（结束）。
    """
    if not req.messages:
        raise HTTPException(status_code=400, detail="messages 不能为空")

    messages = [m.model_dump() for m in req.messages]

    # ---- 流式分支 ----
    if req.stream:
        async def event_generator():
            try:
                async for text in ai_service.chat_stream(
                    messages=messages,
                    temperature=req.temperature,
                    max_tokens=req.max_tokens,
                ):
                    yield _sse("delta", {"text": text})
                yield _sse("done", {})
            except AiUpstreamError as e:
                yield _sse("error", {"detail": str(e), "status_code": e.status_code})

        return StreamingResponse(event_generator(), media_type="text/event-stream")

    # ---- 非流式分支（保持原逻辑）----
    try:
        result = await ai_service.chat(
            messages=messages,
            temperature=req.temperature,
            max_tokens=req.max_tokens,
        )
    except AiUpstreamError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    return AiChatResponse(content=result["content"], usage=result.get("usage"))


@router.post("/embeddings", response_model=AiEmbedResponse)
async def ai_embeddings(req: AiEmbedRequest):
    """文本向量化代理（BGE-M3）"""
    try:
        result = await ai_service.embed(req.input)
    except AiUpstreamError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    return AiEmbedResponse(
        data=result.get("data", []),
        model=result.get("model", "bge-m3"),
        usage=result.get("usage"),
    )


@router.post("/interpret-slice")
async def interpret_slice(req: InterpretSliceRequest):
    """AI 解读推理结果切片：渲染 MRI+分割叠加快照，交给 qwen4-35b-a3b 流式解读

    始终返回 SSE 流：
    - event=meta: 快照影像 + 总切片数（一次性）
    - event=delta: 文本片段（逐 token）
    - event=done: 结束标志
    - event=error: 错误信息
    """
    # 1. 渲染快照 PNG（复用下载端点逻辑）
    buf, actual_index = render_prediction_snapshot(
        req.prediction_id, req.plane, req.index, req.modality
    )
    image_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")

    # 1.5 该平面的总切片数（体形状 [D, H, W]；读失败不阻塞解读）
    total_slices = None
    try:
        volume = _load_prediction_volume(req.prediction_id)
        axis = {"axial": 0, "coronal": 1, "sagittal": 2}.get(req.plane, 0)
        total_slices = int(volume.shape[axis])
    except Exception:  # noqa: BLE001 - 翻页为增强能力，缺失时前端隐藏翻页按钮
        pass

    # 2. 组装多模态消息（模型服务仅支持 base64 图片）
    question = req.question or _DEFAULT_QUESTION
    messages = [
        {"role": "system", "content": _INTERPRET_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "image_url": f"data:image/png;base64,{image_b64}",
                },
                {"type": "text", "text": question},
            ],
        },
    ]

    # 3. 流式返回：先 meta，再 delta，最后 done
    async def event_generator():
        # 先发送元数据（影像 + 切片信息）
        yield _sse("meta", {
            "prediction_id": req.prediction_id,
            "plane": req.plane,
            "index": actual_index,
            "image_base64": image_b64,
            "total_slices": total_slices,
        })
        # 流式文本内容
        try:
            async for text in ai_service.chat_stream(
                messages, temperature=0.3, max_tokens=1024
            ):
                yield _sse("delta", {"text": text})
            yield _sse("done", {})
        except AiUpstreamError as e:
            yield _sse("error", {"detail": str(e), "status_code": e.status_code})

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ===== 实验记录语义检索（BGE-M3）=====

# 实验文本向量缓存：{内容指纹: (exp_id列表, 向量矩阵)}
_exp_emb_cache: dict[str, tuple[list[str], np.ndarray]] = {}


def _exp_to_search_text(exp: ExperimentWithMetric) -> str:
    """把实验记录拼成语义检索用的描述文本（中英双语利于 BGE-M3）"""
    parts = [
        f"{exp.exp_id} {exp.model_name} 实验组 {exp.exp_group}",
    ]
    if exp.width_scale is not None:
        parts.append(f"宽度缩放 width_scale={exp.width_scale}")
    if exp.norm_type:
        parts.append(f"归一化 {exp.norm_type}")
    if exp.mamba_policy:
        parts.append(f"Mamba 策略 {exp.mamba_policy}")
    for flag, name in (
        (exp.has_mas, "MAS 多尺度注意力"),
        (exp.has_hlmcb, "HLMCB 混合卷积-Mamba块"),
        (exp.has_se, "SE 通道注意力"),
        (exp.has_agd, "AGD 自适应门控"),
    ):
        if flag:
            parts.append(f"启用 {name}")
    m = exp.metric
    if m:
        parts.append(
            f"Dice均值 {m.dice_avg * 100:.2f}%，HD95均值 {m.hd95_avg:.2f}mm，"
            f"参数量 {m.params_m:.1f}M，FLOPs {m.flops_g:.1f}G，"
            f"推理速度 {m.fps:.1f}FPS，显存 {m.gpu_memory_gb:.1f}GB"
        )
    return "；".join(parts)


@router.post("/search-experiments", response_model=ExperimentSearchResponse)
async def search_experiments(
    req: ExperimentSearchRequest, db: Session = Depends(get_db)
):
    """基于 BGE-M3 的实验记录语义检索：自然语言描述 → 最相关实验 top_k"""
    query = req.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="query 不能为空")
    top_k = max(1, min(req.top_k, 50))

    exps = experiment_service.get_experiments(db)
    if not exps:
        raise HTTPException(status_code=404, detail="暂无实验数据，请先初始化数据库")

    texts = [_exp_to_search_text(e) for e in exps]
    exp_ids = [e.exp_id for e in exps]

    try:
        # 实验文本向量（内容指纹命中则复用缓存）
        fingerprint = hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()
        cached = _exp_emb_cache.get(fingerprint)
        if cached is not None:
            matrix = cached[1]
        else:
            resp = await ai_service.embed(texts)
            matrix = np.array([d["embedding"] for d in resp["data"]], dtype=np.float32)
            _exp_emb_cache.clear()  # 只保留一份，避免膨胀
            _exp_emb_cache[fingerprint] = (exp_ids, matrix)

        # 查询向量
        q_resp = await ai_service.embed(query)
        q_vec = np.array(q_resp["data"][0]["embedding"], dtype=np.float32)
    except AiUpstreamError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))

    # 余弦相似度（BGE-M3 输出已归一化）
    q_norm = np.linalg.norm(q_vec)
    scores = matrix @ q_vec / (np.linalg.norm(matrix, axis=1) * q_norm + 1e-9)
    order = np.argsort(-scores)[:top_k]

    exp_map = {e.exp_id: e for e in exps}
    items = []
    for idx in order:
        exp = exp_map[exp_ids[idx]]
        items.append(
            ExperimentSearchItem(
                exp_id=exp.exp_id,
                model_name=exp.model_name,
                exp_group=exp.exp_group,
                score=round(float(scores[idx]), 4),
                summary=texts[idx],
                dice_avg=exp.metric.dice_avg if exp.metric else None,
                hd95_avg=exp.metric.hd95_avg if exp.metric else None,
                params_m=exp.metric.params_m if exp.metric else None,
            )
        )
    return ExperimentSearchResponse(query=query, items=items)


@router.post("/tts")
async def ai_tts(req: AiTtsRequest):
    """文本转语音（qwen-audio-3.1-tts-flash），返回 mp3 音频流

    供 AI 解读结果"朗读"使用；文本截断至 600 字控制合成时长与费用。
    """
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="text 不能为空")
    try:
        audio = await ai_service.synthesize(text[:600], voice=req.voice)
    except AiUpstreamError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    return Response(
        content=audio,
        media_type="audio/mpeg",
        headers={"Cache-Control": "no-store"},
    )


@router.post("/asr", response_model=AiAsrResponse)
async def ai_asr(file: UploadFile = File(...)):
    """语音识别（qwen-audio-3.1-asr-flash）：音频文件 → 中文转写文本

    前端录音后以 wav 文件上传；支持 wav / mp3 / ogg(opus) 扩展名。
    内置医学影像热词（增强肿瘤、瘤周水肿等）提升专业词识别率。
    """
    filename = (file.filename or "audio.wav").lower()
    if filename.endswith(".mp3"):
        fmt = "mp3"
    elif filename.endswith((".ogg", ".opus")):
        fmt = "opus"
    else:
        fmt = "wav"
    audio = await file.read()
    if not audio:
        raise HTTPException(status_code=400, detail="音频文件为空")
    try:
        result = await ai_service.transcribe(audio, fmt=fmt)
    except AiUpstreamError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e))
    return AiAsrResponse(**result)


@router.websocket("/asr/stream")
async def ai_asr_stream(ws: WebSocket):
    """流式语音识别（qwen-audio-3.0-asr-flash-streaming）：边说边出字

    协议：
    - 客户端 → 服务端：二进制帧（16kHz 单声道 16-bit PCM 小端），结束时发文本 `stop`
    - 服务端 → 客户端：
      {"type":"partial","text":"已累积文本","sentence_end":false,"sentence_id":1}
      {"type":"done","text":"最终完整文本"}
      {"type":"error","message":"..."}
    """
    await ws.accept()
    try:
        import dashscope
        from dashscope.audio.asr import Recognition, RecognitionCallback
    except Exception as e:  # noqa: BLE001
        await ws.send_json({"type": "error", "message": f"服务端未安装 dashscope: {e}"})
        await ws.close()
        return

    loop = asyncio.get_running_loop()
    queue: asyncio.Queue = asyncio.Queue()
    state: dict = {"sentences": {}, "order": [], "complete": asyncio.Event()}

    def acc_text() -> str:
        return "".join(state["sentences"][i] for i in state["order"] if state["sentences"].get(i))

    def on_sentence(result):
        try:
            sentence = result.get_sentence()
        except Exception:  # noqa: BLE001
            return
        if not isinstance(sentence, dict):
            sentence = {}
        sid = sentence.get("sentence_id", 1)
        text = sentence.get("text") or ""
        if sid not in state["sentences"]:
            state["order"].append(sid)
        state["sentences"][sid] = text
        loop.call_soon_threadsafe(
            queue.put_nowait,
            {
                "type": "partial",
                "text": acc_text(),
                "sentence_end": bool(sentence.get("sentence_end")),
                "sentence_id": sid,
            },
        )

    class _Cb(RecognitionCallback):
        def on_event(self, result):
            on_sentence(result)

        def on_complete(self):
            loop.call_soon_threadsafe(state["complete"].set)
            loop.call_soon_threadsafe(queue.put_nowait, {"type": "complete"})

        def on_error(self, result):
            message = getattr(result, "message", None) or "实时识别出错"
            loop.call_soon_threadsafe(queue.put_nowait, {"type": "error", "message": f"实时识别错误: {message}"})

    recognition = None
    try:
        dashscope.api_key = settings.AI_API_KEY
        dashscope.base_websocket_api_url = settings.TTS_BASE_WS_URL
        recognition = Recognition(
            model=settings.ASR_STREAM_MODEL,
            callback=_Cb(),
            format="pcm",
            sample_rate=16000,
        )
        await asyncio.to_thread(recognition.start)
    except Exception as e:  # noqa: BLE001
        await ws.send_json({"type": "error", "message": f"启动实时识别失败: {e}"})
        await ws.close()
        return

    async def sender():
        try:
            while True:
                item = await queue.get()
                if item is None:
                    break
                if item["type"] == "complete":
                    try:
                        await ws.send_json({"type": "done", "text": acc_text()})
                    except Exception:  # noqa: BLE001
                        pass
                    break
                try:
                    await ws.send_json(item)
                except Exception:  # noqa: BLE001
                    break
        except Exception:  # noqa: BLE001
            pass

    send_task = asyncio.create_task(sender())
    stopped_by_client = False
    try:
        while True:
            message = await ws.receive()
            if message["type"] == "websocket.disconnect":
                break
            payload = message.get("bytes")
            if payload:
                await asyncio.to_thread(recognition.send_audio_frame, payload)
            elif message.get("text") == "stop":
                stopped_by_client = True
                break
    except WebSocketDisconnect:
        pass
    except Exception as e:  # noqa: BLE001
        logger.warning("实时识别连接异常: %s", e)
    finally:
        try:
            await asyncio.to_thread(recognition.stop)
        except Exception:  # noqa: BLE001
            pass
        if stopped_by_client:
            # 等待上游识别完最后一句，最多 4 秒
            try:
                await asyncio.wait_for(state["complete"].wait(), timeout=4.0)
            except asyncio.TimeoutError:
                try:
                    await ws.send_json({"type": "done", "text": acc_text()})
                    queue.put_nowait({"type": "complete"})
                except Exception:  # noqa: BLE001
                    pass
        await queue.put(None)
        try:
            await asyncio.wait_for(send_task, timeout=1.5)
        except Exception:  # noqa: BLE001
            send_task.cancel()
        try:
            await ws.close()
        except Exception:  # noqa: BLE001
            pass
