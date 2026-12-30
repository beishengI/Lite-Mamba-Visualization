from pathlib import Path

from pydantic_settings import BaseSettings

# backend/ 目录绝对路径：供 .env 定位使用，
# 避免 env_file 相对路径随进程工作目录变化而读不到配置（如从项目根启动/测试）
_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    APP_NAME: str = "论文实验模型可视化系统"
    APP_VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"

    # 数据目录
    BACKEND_DIR: Path = _BACKEND_DIR
    DATA_DIR: Path = BACKEND_DIR.parent / "data"              # → 项目根/data/
    CONTEXT_DIR: Path = BACKEND_DIR.parent / "context"
    GROUND_TRUTH_DIR: Path = DATA_DIR / "extracted" / "ASNR-MICCAI-BraTS2023-GLI-Challenge-TrainingData"
    TEMP_PREDICTION_DIR: Path = DATA_DIR / "temp_predictions"
    PREDICTION_RESULTS_DIR: Path = DATA_DIR / "prediction_results"
    MESH_CACHE_DIR: Path = DATA_DIR / "mesh_cache"          # 3D 网格磁盘缓存
    THUMBNAIL_CACHE_DIR: Path = DATA_DIR / "thumbnail_cache"  # 病例缩略图磁盘缓存

    # 数据库（绝对路径）
    DATABASE_URL: str = f"sqlite:///{DATA_DIR / 'visualization.db'}"

    # 跨域
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # AI 模型服务
    # LLM: 通义千问 qwen4-35b-a3b（OpenAI 兼容，默认走阿里云百炼兼容端点）
    # 通过 API Key 访问云端，不再依赖 HPC SSH 反向隧道；如需回退本地服务，改 .env 即可
    LLM_BASE_URL: str = "https://cn-beijing.maas.qianwenaiapi.com/compatible-mode/v1"
    LLM_MODEL: str = "qwen4-35b-a3b"
    # 是否启用思考模式（enable_thinking）。开启时推理耗时更长且消耗 token，
    # 需配合足够的 max_tokens，否则可能出现 content 为空（token 全被 reasoning 占用）
    LLM_ENABLE_THINKING: bool = True
    # Embedding: BGE-M3（OpenAI 兼容，/v1/embeddings）
    EMBEDDING_BASE_URL: str = "http://localhost:8001"
    # 模型服务 API Key（以 Bearer 头携带）；真实取值放 backend/.env（已 gitignore）
    AI_API_KEY: str = ""
    # 模型推理超时（秒），云端 35B MoE + 思考模式建议 >= 120
    AI_TIMEOUT: float = 180.0

    # 语音合成（DashScope TTS v2，WebSocket 协议）
    TTS_BASE_WS_URL: str = "wss://cn-beijing.maas.qianwenaiapi.com/api-ws/v1/inference"
    TTS_MODEL: str = "qwen-audio-3.1-tts-flash"
    TTS_VOICE: str = "longanhuan_v3.1"

    # 语音识别（Qwen-Audio ASR HTTP API，multimodal-generation 端点）
    ASR_URL: str = "https://cn-beijing.maas.qianwenaiapi.com/api/v1/services/aigc/multimodal-generation/generation"
    ASR_MODEL: str = "qwen-audio-3.1-asr-flash"
    # 流式语音识别（WebSocket 实时转写，边说边出字）
    ASR_STREAM_MODEL: str = "qwen-audio-3.0-asr-flash-streaming"

    class Config:
        # 绝对路径：无论从哪个工作目录启动进程都能读到 backend/.env
        env_file = str(_BACKEND_DIR / ".env")
        env_file_encoding = "utf-8"


settings = Settings()
