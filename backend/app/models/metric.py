from sqlalchemy import Column, Float, ForeignKey, Integer
from sqlalchemy.orm import relationship

from app.core.database import Base


class Metric(Base):
    __tablename__ = "metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False, unique=True)

    # Dice
    dice_tc = Column(Float, nullable=False, comment="TC Dice")
    dice_wt = Column(Float, nullable=False, comment="WT Dice")
    dice_et = Column(Float, nullable=False, comment="ET Dice")
    dice_avg = Column(Float, nullable=False, comment="Avg Dice")

    # HD95
    hd95_tc = Column(Float, nullable=False, comment="TC HD95")
    hd95_wt = Column(Float, nullable=False, comment="WT HD95")
    hd95_et = Column(Float, nullable=False, comment="ET HD95")
    hd95_avg = Column(Float, nullable=False, comment="Avg HD95")

    # 模型复杂度
    params_m = Column(Float, nullable=False, comment="参数量(M)")
    flops_g = Column(Float, nullable=False, comment="计算量(G)")
    inference_time_s = Column(Float, nullable=False, comment="推理时间(s)")
    fps = Column(Float, nullable=False, comment="FPS")
    gpu_memory_gb = Column(Float, nullable=False, comment="显存占用(GB)")

    experiment = relationship("Experiment", back_populates="metric", uselist=False)
