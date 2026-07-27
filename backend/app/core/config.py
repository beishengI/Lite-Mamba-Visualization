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

    # 数据库（绝对路径）
    DATABASE_URL: str = f"sqlite:///{DATA_DIR / 'visualization.db'}"

    # 跨域
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
