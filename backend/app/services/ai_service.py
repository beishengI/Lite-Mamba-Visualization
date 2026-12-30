"""AI 模型服务网关（后端代理模式）

前端不直接访问模型服务，统一经本模块代理调用：
- LLM：qwen4-35b-a3b（OpenAI 兼容，默认阿里云百炼兼容端点 /chat/completions）
- Embedding：BGE-M3（OpenAI 兼容，/v1/embeddings），默认 localhost:8001
- TTS：qwen-audio-3.1-tts-flash（DashScope TTS v2，WebSocket）

认证、超时、错误归一化在此统一处理。LLM 走 API Key 云端访问，
不再依赖 HPC SSH 反向隧道；模型名 / 端点 / 思考开关均由 settings 提供。
"""

import asyncio
import base64
import json
import logging
from typing import Any, AsyncIterator, Optional, Union

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class AiUpstreamError(Exception):
    """模型服务上游错误（连接失败 / 非 200 响应等）"""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


def _normalize_content(content: Any) -> str:
    """把 chat/completions 的 message.content 归一化为纯文本

    兼容字符串、None，以及多模态/分段列表（[{"type": "text", "text": "..."}]）。
    """
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                text = item.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts)
    return str(content)


def _normalize_messages(messages: list[dict]) -> list[dict]:
    """在网关层统一多模态消息格式，兼容上游 OpenAI 语义

    - 本项目内部把图片项写作 {"type": "image", "image_url": "<dataURL|base64>"}（原自建服务约定），
      而阿里云兼容端点要求 {"type": "image_url", "image_url": {"url": ...}}；在此一次性归一化，
      所有调用方（interpret-slice / chat / 前端截图对比）无需各自适配。
    - 已是 image_url 但 url 为字符串的，也补成对象形态。
    """
    normalized: list[dict] = []
    for m in messages:
        content = m.get("content")
        if not isinstance(content, list):
            normalized.append(m)
            continue
        items: list[dict] = []
        for it in content:
            if isinstance(it, dict) and it.get("type") == "image":
                url = it.get("image_url") or it.get("url") or it.get("data")
                if isinstance(url, dict):
                    url = url.get("url")
                items.append({"type": "image_url", "image_url": {"url": url}})
            elif isinstance(it, dict) and it.get("type") == "image_url":
                url = it.get("image_url")
                items.append({
                    "type": "image_url",
                    "image_url": {"url": url} if isinstance(url, str) else url,
                })
            else:
                items.append(it)
        normalized.append({"role": m.get("role"), "content": items})
    return normalized


class AiService:
    """模型服务代理客户端"""

    @property
    def _headers(self) -> dict:
        if settings.AI_API_KEY:
            return {"Authorization": f"Bearer {settings.AI_API_KEY}"}
        return {}

    # ===== 健康检查 =====

    async def health(self) -> dict:
        """聚合探测 LLM（/models）与 Embedding（/health）两个服务的可用性"""
        result: dict = {}
        for key, base_url in (
            ("llm", settings.LLM_BASE_URL),
            ("embedding", settings.EMBEDDING_BASE_URL),
        ):
            probe_url = f"{base_url}/models" if key == "llm" else f"{base_url}/health"
            try:
                async with httpx.AsyncClient(timeout=8.0) as client:
                    resp = await client.get(probe_url, headers=self._headers)
                ok = resp.status_code == 200
                if key == "llm":
                    data = resp.json() if ok else {}
                    model_ids = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
                    result[key] = {
                        "available": ok,
                        "model": settings.LLM_MODEL,
                        "base_url": base_url,
                        "model_listed": settings.LLM_MODEL in model_ids if model_ids else None,
                    }
                else:
                    data = resp.json() if ok else {}
                    result[key] = {
                        "available": bool(ok and data.get("ready")),
                        "model": data.get("model"),
                        "base_url": base_url,
                    }
                if not result[key]["available"]:
                    result[key]["error"] = (
                        "模型服务不可达或鉴权失败，请检查 AI_API_KEY / LLM_BASE_URL"
                        if key == "llm"
                        else "服务不可达，请确认 HPC 隧道已建立且服务已启动"
                    )
            except Exception as e:
                logger.warning("模型服务健康检查失败 [%s] %s: %s", key, base_url, e)
                result[key] = {
                    "available": False,
                    "model": None,
                    "base_url": base_url,
                    "error": "服务不可达，请检查网络或模型服务地址",
                }
        return result

    # ===== Chat（qwen4-35b-a3b）=====

    async def chat(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int = 2048,
        model: Optional[str] = None,
        enable_thinking: Optional[bool] = None,
    ) -> dict:
        """调用 OpenAI 兼容 chat/completions，返回 {content, usage}

        messages 支持纯文本与多模态（content 为 list，image_url 仅支持 base64）。
        若思考模式耗尽 max_tokens 导致 content 为空，自动关闭思考重试一次。
        """
        model = model or settings.LLM_MODEL
        thinking = settings.LLM_ENABLE_THINKING if enable_thinking is None else enable_thinking

        async def _request(use_thinking: bool) -> dict:
            payload: dict[str, Any] = {
                "model": model,
                "messages": _normalize_messages(messages),
                "temperature": temperature,
                "max_tokens": max(max_tokens, 2048) if use_thinking else max_tokens,
                "enable_thinking": use_thinking,
            }
            try:
                async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT) as client:
                    resp = await client.post(
                        f"{settings.LLM_BASE_URL}/chat/completions",
                        json=payload,
                        headers=self._headers,
                    )
            except httpx.TimeoutException:
                raise AiUpstreamError("模型推理超时，请稍后重试或减小 max_tokens", 504)
            except httpx.HTTPError as e:
                raise AiUpstreamError(
                    f"无法连接 LLM 服务（{settings.LLM_BASE_URL}）: {e}", 502
                )

            if resp.status_code != 200:
                raise AiUpstreamError(
                    f"LLM 服务返回错误: {resp.status_code} {resp.text[:300]}",
                    resp.status_code if 400 <= resp.status_code < 500 else 502,
                )
            data = resp.json()
            try:
                choice = data["choices"][0]
                message = choice["message"]
            except (KeyError, IndexError):
                raise AiUpstreamError(f"LLM 响应格式异常: {str(data)[:300]}")
            content = _normalize_content(message.get("content"))
            return {
                "content": content,
                "usage": data.get("usage"),
                "finish_reason": choice.get("finish_reason"),
            }

        result = await _request(thinking)
        # 思考过程把 token 用光时 content 为空：关闭思考后重试一次，保证有正文返回
        if thinking and not result["content"] and result.get("finish_reason") == "length":
            logger.warning("思考模式耗尽 max_tokens，自动关闭 enable_thinking 重试")
            result = await _request(False)

        if not result["content"]:
            raise AiUpstreamError("LLM 未返回正文内容（可能 max_tokens 过小或上游异常）", 502)
        return {"content": result["content"], "usage": result.get("usage")}

    # ===== Chat 流式（逐 token SSE）=====

    async def chat_stream(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int = 2048,
        model: Optional[str] = None,
        enable_thinking: Optional[bool] = None,
    ) -> AsyncIterator[str]:
        """调用 OpenAI 兼容 chat/completions（stream=True），逐 token yield 文本

        每个 yield 的字符串是纯文本 delta（不含 SSE 协议包装）；
        思考模式的 reasoning_content 增量被过滤，不发给前端。
        """
        model = model or settings.LLM_MODEL
        thinking = settings.LLM_ENABLE_THINKING if enable_thinking is None else enable_thinking
        payload: dict[str, Any] = {
            "model": model,
            "messages": _normalize_messages(messages),
            "temperature": temperature,
            "max_tokens": max(max_tokens, 2048) if thinking else max_tokens,
            "enable_thinking": thinking,
            "stream": True,
        }
        try:
            async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT) as client:
                async with client.stream(
                    "POST",
                    f"{settings.LLM_BASE_URL}/chat/completions",
                    json=payload,
                    headers=self._headers,
                ) as resp:
                    if resp.status_code != 200:
                        body = await resp.aread()
                        raise AiUpstreamError(
                            f"LLM 服务返回错误: {resp.status_code} {body.decode(errors='replace')[:300]}",
                            resp.status_code if 400 <= resp.status_code < 500 else 502,
                        )
                    async for line in resp.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            return
                        try:
                            chunk = json.loads(data_str)
                            delta = chunk["choices"][0].get("delta", {})
                            # 忽略 reasoning_content（思考过程），只透传正文
                            text = delta.get("content") or ""
                            if text:
                                yield text
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue
        except httpx.TimeoutException:
            raise AiUpstreamError("模型推理超时，请稍后重试或减小 max_tokens", 504)
        except httpx.HTTPError as e:
            raise AiUpstreamError(
                f"无法连接 LLM 服务（{settings.LLM_BASE_URL}）: {e}", 502
            )

    # ===== Embeddings（BGE-M3）=====

    async def embed(self, texts: Union[str, list[str]], model: str = "bge-m3") -> dict:
        """调用 OpenAI 兼容 embeddings，返回 {data, model, usage}"""
        payload: dict[str, Any] = {"model": model, "input": texts}
        try:
            async with httpx.AsyncClient(timeout=min(settings.AI_TIMEOUT, 60.0)) as client:
                resp = await client.post(
                    f"{settings.EMBEDDING_BASE_URL}/v1/embeddings",
                    json=payload,
                    headers=self._headers,
                )
        except httpx.TimeoutException:
            raise AiUpstreamError("Embedding 服务响应超时", 504)
        except httpx.HTTPError as e:
            raise AiUpstreamError(
                f"无法连接 Embedding 服务（{settings.EMBEDDING_BASE_URL}）: {e}", 502
            )

        if resp.status_code != 200:
            raise AiUpstreamError(
                f"Embedding 服务返回错误: {resp.status_code} {resp.text[:300]}",
                resp.status_code if 400 <= resp.status_code < 500 else 502,
            )

        return resp.json()

    # ===== ASR（qwen-audio-3.1-asr-flash，HTTP API）=====

    # 医学影像领域热词：提升"增强肿瘤/瘤周水肿"等专业词的转写召回
    _ASR_HOTWORDS: dict[str, int] = {
        "胶质瘤": 5,
        "胶质母细胞瘤": 5,
        "增强肿瘤": 5,
        "瘤周水肿": 5,
        "水肿带": 4,
        "坏死核心": 4,
        "非增强肿瘤": 4,
        "全肿瘤": 4,
        "肿瘤核心": 4,
        "强化环": 4,
        "占位效应": 4,
        "中线移位": 4,
        "侧脑室": 3,
        "瘤周": 3,
        "占位": 3,
        "水肿": 3,
        "强化": 3,
        "边界": 2,
    }

    async def transcribe(self, audio: bytes, fmt: str = "wav") -> dict:
        """调用 Qwen-Audio ASR HTTP API 转写音频，返回 {text, duration_ms, model}

        Args:
            audio: 音频二进制（浏览器端录制的 16k 单声道 WAV，或 mp3/opus 等受支持格式）
            fmt: 音频格式（wav / mp3 / opus ...），需与 parameters.format 一致
        """
        if not audio:
            raise AiUpstreamError("音频内容为空", 400)
        if len(audio) > 15 * 1024 * 1024:
            raise AiUpstreamError("音频文件过大（上限 15MB）", 413)

        mime = {"wav": "audio/wav", "mp3": "audio/mpeg", "opus": "audio/ogg"}.get(fmt, f"audio/{fmt}")
        data_uri = f"data:{mime};base64,{base64.b64encode(audio).decode('ascii')}"
        payload: dict[str, Any] = {
            "model": settings.ASR_MODEL,
            "input": {
                "messages": [{
                    "role": "user",
                    "content": [{"type": "input_audio", "input_audio": {"data": data_uri}}],
                }]
            },
            "parameters": {
                "format": fmt,
                "sample_rate": "16000" if fmt == "wav" else "24000",
                "language_hints": ["zh"],
                "vocabulary": self._ASR_HOTWORDS,
            },
        }
        headers = {"Authorization": f"Bearer {settings.AI_API_KEY}", "Content-Type": "application/json"}
        try:
            async with httpx.AsyncClient(timeout=min(settings.AI_TIMEOUT, 120.0)) as client:
                resp = await client.post(settings.ASR_URL, json=payload, headers=headers)
        except httpx.TimeoutException:
            raise AiUpstreamError("语音识别超时，请稍后重试", 504)
        except httpx.HTTPError as e:
            raise AiUpstreamError(f"无法连接 ASR 服务: {e}", 502)

        if resp.status_code != 200:
            raise AiUpstreamError(
                f"ASR 服务返回错误: {resp.status_code} {resp.text[:300]}",
                resp.status_code if 400 <= resp.status_code < 500 else 502,
            )
        data = resp.json()
        # 不同版本/供应商响应结构略有差异：可能为顶层 sentence 或 output.sentence
        sentence = data.get("sentence") or (data.get("output") or {}).get("sentence") or {}
        text = sentence.get("text")
        if text is None:
            text = (data.get("output") or {}).get("text") or ""
        text = str(text).strip()
        if not text:
            raise AiUpstreamError("语音识别结果为空，请确认麦克风收音清晰", 422)
        return {
            "text": text,
            "duration_ms": sentence.get("end_time") or 0,
            "model": settings.ASR_MODEL,
        }

    # ===== TTS（qwen-audio-3.1-tts-flash）=====

    async def synthesize(self, text: str, voice: Optional[str] = None) -> bytes:
        """调用 DashScope TTS v2 合成语音，返回 mp3 字节

        dashscope SDK 为同步实现且基于 WebSocket，这里用 to_thread 包一层避免阻塞事件循环。
        """
        text = text.strip()
        if not text:
            raise AiUpstreamError("TTS 文本不能为空", 400)

        def _call() -> bytes:
            try:
                import dashscope
                from dashscope.audio.tts_v2 import SpeechSynthesizer
            except ImportError as e:
                raise AiUpstreamError(
                    "服务端未安装 dashscope SDK，请执行 pip install dashscope", 503
                ) from e

            dashscope.api_key = settings.AI_API_KEY
            dashscope.base_websocket_api_url = settings.TTS_BASE_WS_URL
            synthesizer = SpeechSynthesizer(
                model=settings.TTS_MODEL, voice=voice or settings.TTS_VOICE
            )
            audio = synthesizer.call(text)
            if not audio:
                raise AiUpstreamError("TTS 服务未返回音频数据，请检查密钥与模型名", 502)
            return audio

        try:
            return await asyncio.to_thread(_call)
        except AiUpstreamError:
            raise
        except Exception as e:
            logger.exception("TTS 合成失败")
            raise AiUpstreamError(f"TTS 合成失败: {e}", 502)


ai_service = AiService()
