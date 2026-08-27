from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "论文实验模型可视化系统"
    APP_VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"

    # 数据目录
    BACKEND_DIR: Path = Path(__file__).parent.parent.parent
    DATA_DIR: Path = BACKEND_DIR.parent / "data"              # → 项目根/data/
    CONTEXT_DIR: Path = BACKEND_DIR.parent / "context"
    GROUND_TRUTH_DIR: Path = DATA_DIR / "extracted" / "ASNR-MICCAI-BraTS2023-GLI-Challenge-TrainingData"
    TEMP_PREDICTION_DIR: Path = DATA_DIR / "temp_predictions"
    PREDICTION_RESULTS_DIR: Path = DATA_DIR / "prediction_results"
    MESH_CACHE_DIR: Path = DATA_DIR / "mesh_cache"          # 3D 网格磁盘缓存

    # 数据库（绝对路径）
    DATABASE_URL: str = f"sqlite:///{DATA_DIR / 'visualization.db'}"

    # 跨域
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # AI 模型服务（HPC GPU 节点经 SSH 反向隧道映射到本机 localhost）
    # LLM: Qwen3-VL-32B（OpenAI 兼容，/v1/chat/completions）
    LLM_BASE_URL: str = "http://localhost:8000"
    # Embedding: BGE-M3（OpenAI 兼容，/v1/embeddings）
    EMBEDDING_BASE_URL: str = "http://localhost:8001"
    # 模型服务约定 API Key（以 Bearer 头携带；服务未启用鉴权时留空亦可）
    # 真实取值放 backend/.env（已 gitignore），默认不写入代码仓库
    AI_API_KEY: str = ""
    # 模型推理超时（秒），32B 模型首次响应较慢，建议 >= 120
    AI_TIMEOUT: float = 180.0

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
