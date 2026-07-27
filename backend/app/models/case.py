from sqlalchemy import Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.database import Base


class Case(Base):
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String(50), unique=True, nullable=False, comment="BraTS-GLI-XXXXX-XXX")
    split = Column(String(10), nullable=False, comment="train/val/test")

    predictions = relationship("Prediction", back_populates="case")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)

    dice_tc = Column(Float, nullable=True)
    dice_wt = Column(Float, nullable=True)
    dice_et = Column(Float, nullable=True)
    hd95_tc = Column(Float, nullable=True)
    hd95_wt = Column(Float, nullable=True)
    hd95_et = Column(Float, nullable=True)
    labelmap_path = Column(String(255), nullable=True, comment="npy 文件路径")

    case = relationship("Case", back_populates="predictions")
    experiment = relationship("Experiment", backref="predictions")
