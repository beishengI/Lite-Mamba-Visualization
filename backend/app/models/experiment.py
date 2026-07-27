from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    exp_id = Column(String(10), unique=True, nullable=False, comment="实验编号 E001-E016")
    model_name = Column(String(100), nullable=False, comment="模型名称")
    exp_group = Column(
        String(20),
        nullable=False,
        comment="实验组: baseline/width/ablation/comparison/final",
    )
    width_scale = Column(Float, nullable=True, comment="宽度系数")
    norm_type = Column(String(20), nullable=True, comment="归一化类型: GN/BN/SparseBN")
    mamba_policy = Column(String(20), nullable=True, comment="Mamba 策略: always_conv/selective")
    has_mas = Column(Boolean, default=False, comment="是否包含 MAS 模块")
    has_hlmcb = Column(Boolean, default=False, comment="是否包含 HLMCB 模块")
    has_se = Column(Boolean, default=False, comment="是否包含 SE 模块")
    has_agd = Column(Boolean, default=False, comment="是否包含 AGD 模块")
    config_json = Column(Text, nullable=True, comment="完整配置 JSON")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")

    # 显式关系定义
    metric = relationship("Metric", back_populates="experiment", uselist=False)
