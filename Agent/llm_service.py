""" Qwen3-VL-32B OpenAI 兼容服务 基于原生 Transformers 实现，支持 Chat 和 Vision """
import torch
from transformers import Qwen3VLForConditionalGeneration, AutoTokenizer, AutoProcessor
from PIL import Image
import base64
import io
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Union, Literal
import uuid
import time
import logging

# 导入监控工具
from monitor_utils import PerformanceMonitor

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 初始化全局监控实例
monitor = PerformanceMonitor(log_file="logs/performance.log")

app = FastAPI(
    title="Qwen3-VL-32B OpenAI Compatible API",
    description="Qwen3-VL-32B Inference Server",
    version="1.0.0"
)

# 模型路径
MODEL_PATH = "/home/zhangdd/qwen3vl_project/Qwen3-VL-32B/Qwen/Qwen3-VL-32B-Instruct"

# 全局模型变量
model = None
tokenizer = None
processor = None

# ============================================================================
# 数据模型
# ============================================================================

class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: Union[str, List[dict]]  # 可以是文本或多模态内容

class ChatCompletionRequest(BaseModel):
    model: str = "qwen3-vl-32b"
    messages: List[ChatMessage]
    temperature: float = Field(default=1.0, ge=0.0, le=2.0)
    max_tokens: int = Field(default=512, ge=1, le=32768)
    top_p: float = Field(default=1.0, ge=0.0, le=1.0)
    stream: bool = False
    presence_penalty: float = Field(default=0.0, ge=-2.0, le=2.0)
    frequency_penalty: float = Field(default=0.0, ge=-2.0, le=2.0)

class ChatCompletionChoice(BaseModel):
    index: int
    message: ChatMessage
    finish_reason: str

class ChatCompletionUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[ChatCompletionChoice]
    usage: ChatCompletionUsage

class EmbeddingRequest(BaseModel):
    input: Union[str, List[str]]
    model: str = "qwen3-vl-32b-embedding"

class EmbeddingData(BaseModel):
    object: str = "embedding"
    embedding: List[float]
    index: int

class EmbeddingResponse(BaseModel):
    object: str = "list"
    data: List[EmbeddingData]
    model: str
    usage: dict

# ============================================================================
# 工具函数
# ============================================================================

def base64_to_image(base64_string: str) -> Image.Image:
    """将 base64 字符串转换为 PIL Image"""
    image_data = base64.b64decode(base64_string)
    image = Image.open(io.BytesIO(image_data)).convert('RGB')
    return image

def encode_image_to_base64(image_path: str) -> str:
    """将图片文件编码为 base64"""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

# ============================================================================
# 端点
# ============================================================================

@app.on_event("startup")
async def load_model():
    """启动时加载模型"""
    global model, tokenizer, processor
    
    logger.info("正在加载模型...")
    logger.info(f"模型路径: {MODEL_PATH}")
    
    start_time = time.time()
    
    try:
        # 加载 tokenizer
        tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, trust_remote_code=True)
        logger.info(f"✓ Tokenizer 加载完成")
        
        # 加载 processor
        processor = AutoProcessor.from_pretrained(MODEL_PATH, trust_remote_code=True)
        logger.info(f"✓ Processor 加载完成")
        
        # 加载模型
        model = Qwen3VLForConditionalGeneration.from_pretrained(
            MODEL_PATH,
            torch_dtype=torch.bfloat16,
            device_map="auto",
            trust_remote_code=True
        ).eval()
        
        load_time = time.time() - start_time
        logger.info(f"✓ 模型加载完成! 耗时: {load_time:.2f} 秒")
        logger.info(f"✓ 模型参数量: {model.num_parameters() / 1e9:.2f}B")
        
    except Exception as e:
        logger.error(f"✗ 模型加载失败: {e}")
        raise

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "ok",
        "model": "Qwen3-VL-32B-Instruct",
        "ready": model is not None
    }

@app.get("/v1/models")
async def list_models():
    """列出可用模型"""
    return {
        "object": "list",
        "data": [
            {
                "id": "qwen3-vl-32b",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "qwen"
            }
        ]
    }

@app.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def create_chat_completion(request: ChatCompletionRequest):
    """Chat Completions API (OpenAI 兼容)"""
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    # >>> 开始计时 <<<
    start_time = time.time()
    
    try:
        # 解析消息，处理多模态内容
        images = []
        text_messages = []
        
        for msg in request.messages:
            if isinstance(msg.content, str):
                # 纯文本消息
                text_messages.append({"role": msg.role, "content": msg.content})
            elif isinstance(msg.content, list):
                # 多模态消息
                content_list = []
                for item in msg.content:
                    if item.get("type") == "text":
                        content_list.append({"type": "text", "text": item.get("text", "")})
                    elif item.get("type") == "image":
                        image_url = item.get("image_url", item.get("image", ""))
                        
                        # 处理不同格式的图片 URL
                        if image_url.startswith("data:image"):
                            # Base64 格式
                            base64_data = image_url.split(",")[1]
                            img = base64_to_image(base64_data)
                        elif image_url.startswith("http"):
                            # URL 格式 (需要下载，这里简化处理)
                            raise HTTPException(status_code=400, detail="Image URLs not supported, use base64")
                        else:
                            # 文件路径
                            img = Image.open(image_url).convert('RGB')
                        
                        images.append(img)
                        content_list.append({"type": "image"})
                
                text_messages.append({"role": msg.role, "content": content_list})
        
        # 应用 chat template
        if images:
            # 多模态场景
            text = processor.apply_chat_template(
                text_messages, 
                tokenize=False, 
                add_generation_prompt=True
            )
            inputs = processor(
                text=[text], 
                images=images if len(images) > 0 else None,
                return_tensors="pt"
            )
        else:
            # 纯文本场景
            text = processor.apply_chat_template(
                text_messages, 
                tokenize=False, 
                add_generation_prompt=True
            )
            inputs = processor(text=[text], return_tensors="pt")
        
        # 移动到设备
        inputs = {k: v.to(model.device) for k, v in inputs.items()}
        
        # 估算 prompt tokens
        prompt_tokens = inputs.get('input_ids', torch.tensor([[]])).shape[1]
        
        # 生成
        with torch.no_grad():
            # 处理采样参数
            if request.temperature == 0 or request.top_p == 1.0:
                # 确定性生成
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=request.max_tokens,
                    pad_token_id=tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id
                )
            else:
                # 随机采样生成
                # 注意：Qwen3-VL 的 generate 方法可能不支持某些参数
                # 这里使用基本的采样参数
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=request.max_tokens,
                    temperature=request.temperature,
                    top_p=request.top_p,
                    pad_token_id=tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id
                )
        
        # 解码
        generated_ids = outputs[0][inputs['input_ids'].shape[1]:]
        generated_text = tokenizer.decode(generated_ids, skip_special_tokens=True)
        completion_tokens = len(generated_ids)
        
        # 构建响应
        completion_id = str(uuid.uuid4())
        created = int(time.time())
        
        response = ChatCompletionResponse(
            id=completion_id,
            created=created,
            model=request.model,
            choices=[
                ChatCompletionChoice(
                    index=0,
                    message=ChatMessage(
                        role="assistant",
                        content=generated_text
                    ),
                    finish_reason="stop"
                )
            ],
            usage=ChatCompletionUsage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens
            )
        )
        
        # >>> 记录成功日志 <<<
        latency_ms = (time.time() - start_time) * 1000
        monitor.log_request(
            endpoint="chat_completion",
            latency_ms=latency_ms,
            success=True,
            extra={
                "model": request.model,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens
            }
        )
        
        return response
        
    except Exception as e:
        logger.error(f"推理错误: {e}")
        
        # >>> 记录失败日志 <<<
        latency_ms = (time.time() - start_time) * 1000
        monitor.log_request(
            endpoint="chat_completion",
            latency_ms=latency_ms,
            success=False,
            error_msg=str(e)
        )
        
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/v1/embeddings")
async def create_embeddings(request: EmbeddingRequest):
    """
    Embeddings API
    注意：Qwen3-VL 不适合做 embedding，建议使用 BGE-M3
    这个端点仅作为 DIRECT 降级路径的占位
    """
    raise HTTPException(
        status_code=400, 
        detail="Qwen3-VL 不支持 embeddings。请使用端口 8001 的 BGE-M3 Embedding 服务。"
    )

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        access_log=True
    )
