import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.api import experiments, metrics, cases, export_ as export_api, predict, ai
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="论文《Lite-Mamba: Lightweight Mamba for Multimodal MRI Brain Tumor Segmentation》实验结果可视化系统",
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GZip 压缩（切片 JSON、3D 网格等大响应）；阈值 8KB 避开 4-6KB 缩略图 PNG 的无意义压缩
app.add_middleware(GZipMiddleware, minimum_size=8192)

# 注册路由
app.include_router(experiments.router)
app.include_router(metrics.router)
app.include_router(cases.router)
app.include_router(export_api.router)
app.include_router(predict.router)
app.include_router(ai.router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "version": settings.APP_VERSION}


if __name__ == "__main__":
    # 注意：端口不能用 8000/8001，会与 BGE-M3 等本地模型服务隧道映射冲突（LLM 已改走云端 API）
    uvicorn.run("main:app", host="0.0.0.0", port=8200, reload=True)
