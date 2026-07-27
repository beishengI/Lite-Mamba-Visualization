"""指标查询 Service"""

import numpy as np
from sqlalchemy.orm import Session

from app.models.case import Case, Prediction
from app.models.experiment import Experiment
from app.schemas.schemas import DistributionData, PerCaseMetric


def get_distribution(db: Session, exp_id: str) -> list[DistributionData]:
    """获取单个实验的 per-case 指标分布"""
    exp = db.query(Experiment).filter(Experiment.exp_id == exp_id).first()
    if not exp:
        return []

    predictions = (
        db.query(Prediction)
        .filter(Prediction.experiment_id == exp.id)
        .all()
    )

    regions = ["TC", "WT", "ET"]
    result = []

    for region in regions:
        dice_attr = f"dice_{region.lower()}"
        hd95_attr = f"hd95_{region.lower()}"

        dice_values = [
            getattr(p, dice_attr) for p in predictions
            if getattr(p, dice_attr) is not None
        ]
        hd95_values = [
            getattr(p, hd95_attr) for p in predictions
            if getattr(p, hd95_attr) is not None
        ]

        if dice_values:
            arr = np.array(dice_values)
            result.append(DistributionData(
                region=f"{region}_dice",
                values=[round(float(v), 4) for v in dice_values[:200]],  # 限制返回数量
                mean=round(float(np.mean(arr)), 4),
                std=round(float(np.std(arr)), 4),
                median=round(float(np.median(arr)), 4),
                min_val=round(float(np.min(arr)), 4),
                max_val=round(float(np.max(arr)), 4),
            ))

        if hd95_values:
            arr = np.array(hd95_values)
            result.append(DistributionData(
                region=f"{region}_hd95",
                values=[round(float(v), 4) for v in hd95_values[:200]],
                mean=round(float(np.mean(arr)), 4),
                std=round(float(np.std(arr)), 4),
                median=round(float(np.median(arr)), 4),
                min_val=round(float(np.min(arr)), 4),
                max_val=round(float(np.max(arr)), 4),
            ))

    return result


def get_per_case_metrics(db: Session, exp_id: str) -> list[PerCaseMetric]:
    """获取单实验的 per-case 指标"""
    exp = db.query(Experiment).filter(Experiment.exp_id == exp_id).first()
    if not exp:
        return []

    predictions = (
        db.query(Prediction, Case)
        .join(Case, Prediction.case_id == Case.id)
        .filter(Prediction.experiment_id == exp.id)
        .all()
    )

    result = []
    for pred, case in predictions:
        for region, dice_attr, hd95_attr in [
            ("TC", "dice_tc", "hd95_tc"),
            ("WT", "dice_wt", "hd95_wt"),
            ("ET", "dice_et", "hd95_et"),
        ]:
            dice = getattr(pred, dice_attr)
            hd95 = getattr(pred, hd95_attr)
            if dice is not None and hd95 is not None:
                result.append(PerCaseMetric(
                    case=case.case_id,
                    region=region,
                    dice=round(float(dice), 4),
                    hd95=round(float(hd95), 4),
                ))

    return result
