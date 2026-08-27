""" BGE-M3 Embedding 服务 (使用本地模型) OpenAI 兼容 API """
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Union
import uvicorn
import torch
import logging
import time
import os

# 导入监控工具
from monitor_utils import PerformanceMonitor

# 尝试导入 sentence-transformers
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    print("✗ 错误: sentence-transformers 未安装，请运行: pip install sentence-transformers")

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 初始化监控实例
monitor = PerformanceMonitor(log_file="logs/performance.log")

app = FastAPI(
    title="BGE-M3 Embedding Service",
    description="OpenAI Compatible Embeddings API (Local Model)",
    version="1.0.0"
)

# ============================================================================
# 配置
# ============================================================================

# 关键修改：使用您下载好的本地路径
# 请确认这个路径下有 config.json 和 model.safetensors 等文件
LOCAL_MODEL_PATH = "/home/zhangdd/qwen3vl_project/bge-m3"

# 全局模型变量
model = None

# ============================================================================
# 数据模型
# ============================================================================

class EmbeddingRequest(BaseModel):
    input: Union[str, List[str]]
    model: str = "bge-m3"
    encoding_format: str = Field(default="float", pattern="^(float|base64)$")

class EmbeddingData(BaseModel):
    object: str = "embedding"
    embedding: List[float]
    index: int

class EmbeddingUsage(BaseModel):
    prompt_tokens: int
    total_tokens: int

class EmbeddingResponse(BaseModel):
    object: str = "list"
    data: List[EmbeddingData]
    model: str
    usage: EmbeddingUsage

# ============================================================================
# 启动事件
# ============================================================================

@app.on_event("startup")
async def load_model():
    """启动时加载模型"""
    global model
    
    if not SENTENCE_TRANSFORMERS_AVAILABLE:
        logger.error("✗ sentence-transformers 未安装，无法启动服务")
        logger.error("请运行: pip install sentence-transformers")
        # 注意：这里不能 return，否则 FastAPI 可能会认为启动成功但实际上没加载模型
        raise RuntimeError("sentence-transformers 未安装")
    
    # 检查本地路径是否存在
    if not os.path.exists(LOCAL_MODEL_PATH):
        logger.error(f"✗ 本地模型路径不存在: {LOCAL_MODEL_PATH}")
        raise FileNotFoundError(f"找不到模型目录: {LOCAL_MODEL_PATH}")
    
    logger.info(f"正在从本地加载 BGE-M3 模型...")
    logger.info(f"模型路径: {LOCAL_MODEL_PATH}")
    
    start_time = time.time()
    
    try:
        # 使用本地路径加载模型 (trust_remote_code=True 对 BGE-M3 很重要)
        model = SentenceTransformer(
            LOCAL_MODEL_PATH,
            device='cuda',
            trust_remote_code=True
        )
        
        load_time = time.time() - start_time
        logger.info(f"✅ BGE-M3 模型加载完成! 耗时: {load_time:.2f} 秒")
        logger.info(f"✅ Embedding 维度: {model.get_sentence_embedding_dimension()}")
        logger.info(f"✅ 最大序列长度: {model.max_seq_length}")
        
    except Exception as e:
        logger.error(f"✗ BGE-M3 模型加载失败: {e}")
        logger.error("请检查模型文件是否完整，或检查 CUDA 是否可用")
        raise RuntimeError(f"模型加载失败: {e}")

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "ok",
        "model": "BGE-M3 (Local)",
        "ready": model is not None,
        "path": LOCAL_MODEL_PATH,
        "sentence_transformers_available": SENTENCE_TRANSFORMERS_AVAILABLE
    }

@app.post("/v1/embeddings", response_model=EmbeddingResponse)
async def create_embeddings(request: EmbeddingRequest):
    """Embeddings API (OpenAI 兼容)"""
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    # >>> 开始计时 <<<
    start_time = time.time()
    
    try:
        # 确保输入是列表
        texts = request.input if isinstance(request.input, list) else [request.input]
        
        # 生成 embeddings
        embeddings = model.encode(
            texts,
            batch_size=12,
            convert_to_numpy=True,
            normalize_embeddings=True  # 归一化，适合相似度计算
        )
        
        # 转换为列表格式
        data = []
        for i, emb in enumerate(embeddings):
            data.append({
                "object": "embedding",
                "embedding": emb.tolist(),
                "index": i
            })
        
        # 估算 token 数
        total_tokens = sum(len(t.split()) for t in texts)
        
        # >>> 记录成功日志 <<<
        latency_ms = (time.time() - start_time) * 1000
        monitor.log_request(
            endpoint="embeddings",
            latency_ms=latency_ms,
            success=True,
            extra={
                "model": request.model,
                "batch_size": len(texts),
                "total_tokens": total_tokens
            }
        )
        
        return {
            "object": "list",
            "data": data,
            "model": request.model,
            "usage": {
                "prompt_tokens": total_tokens,
                "total_tokens": total_tokens
            }
        }
        
    except Exception as e:
        logger.error(f"Embedding 生成错误: {e}")
        
        # >>> 记录失败日志 <<<
        latency_ms = (time.time() - start_time) * 1000
        monitor.log_request(
            endpoint="embeddings",
            latency_ms=latency_ms,
            success=False,
            error_msg=str(e)
        )
        
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/v1/models")
async def list_models():
    """列出可用模型"""
    return {
        "object": "list",
        "data": [
            {
                "id": "bge-m3",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "BAAI",
                "permission": [],
                "root": "bge-m3",
                "parent": None
            }
        ]
    }

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info",
        access_log=True
    )
