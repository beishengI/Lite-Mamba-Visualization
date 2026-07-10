"""实验管理 Service"""

from sqlalchemy.orm import Session

from app.models.experiment import Experiment
from app.models.metric import Metric
from app.schemas.schemas import (
    AblationResult,
    ExperimentWithMetric,
    MetricRead,
    RadarDataPoint,
    ScatterPoint,
)


def _exp_to_with_metric(exp: Experiment) -> ExperimentWithMetric:
    """将 ORM Experiment 转为 ExperimentWithMetric"""
    metric = None
    if exp.metric:
        metric = MetricRead.model_validate(exp.metric)
    return ExperimentWithMetric(
        id=exp.id,
        exp_id=exp.exp_id,
        model_name=exp.model_name,
        exp_group=exp.exp_group,
        width_scale=exp.width_scale,
        norm_type=exp.norm_type,
        mamba_policy=exp.mamba_policy,
        has_mas=exp.has_mas,
        has_hlmcb=exp.has_hlmcb,
        has_se=exp.has_se,
        has_agd=exp.has_agd,
        config_json=exp.config_json,
        created_at=exp.created_at,
        metric=metric,
    )


def get_experiments(db: Session, group: str | None = None) -> list[ExperimentWithMetric]:
    """获取实验列表"""
    query = db.query(Experiment)
    if group:
        query = query.filter(Experiment.exp_group == group)
    experiments = query.order_by(Experiment.id).all()
    return [_exp_to_with_metric(e) for e in experiments]


def get_experiment(db: Session, exp_id: str) -> ExperimentWithMetric | None:
    """获取单个实验详情"""
    exp = db.query(Experiment).filter(Experiment.exp_id == exp_id).first()
    if not exp:
        return None
    return _exp_to_with_metric(exp)


def compare_experiments(db: Session, ids: list[str]) -> list[ExperimentWithMetric]:
    """获取多个实验进行对比"""
    experiments = db.query(Experiment).filter(Experiment.exp_id.in_(ids)).order_by(Experiment.id).all()
    return [_exp_to_with_metric(e) for e in experiments]


def get_scatter_data(db: Session, x: str, y: str) -> list[ScatterPoint]:
    """获取散点图数据"""
    experiments = db.query(Experiment).order_by(Experiment.id).all()
    result = []
    for exp in experiments:
        if not exp.metric:
            continue
        x_val = getattr(exp.metric, x, 0)
        y_val = getattr(exp.metric, y, 0)
        size = exp.metric.params_m
        result.append(ScatterPoint(
            exp_id=exp.exp_id,
            model_name=exp.model_name,
            exp_group=exp.exp_group,
            x=float(x_val),
            y=float(y_val),
            size=float(size),
        ))
    return result


def get_radar_data(db: Session, ids: list[str] | None = None) -> list[RadarDataPoint]:
    """获取雷达图数据"""
    query = db.query(Experiment)
    if ids:
        query = query.filter(Experiment.exp_id.in_(ids))
    experiments = query.order_by(Experiment.id).all()
    result = []
    for exp in experiments:
        if not exp.metric:
            continue
        # 归一化到 0-100 范围
        dimensions = [
            {"name": "Dice", "value": round(exp.metric.dice_avg * 100, 1)},
            {"name": "HD95", "value": round(max(0, 10 - exp.metric.hd95_avg) * 10, 1)},
            {"name": "Params", "value": round(max(0, 100 - exp.metric.params_m), 1)},
            {"name": "FLOPs", "value": round(max(0, 100 - exp.metric.flops_g / 20), 1)},
            {"name": "Speed", "value": round(min(100, exp.metric.fps * 16), 1)},
        ]
        result.append(RadarDataPoint(
            exp_id=exp.exp_id,
            model_name=exp.model_name,
            dimensions=dimensions,
        ))
    return result


def get_ablation_data(db: Session) -> list[AblationResult]:
    """获取消融实验瀑布图数据

    消融序列: E005 → E006 → E007 → E008 → E009 → E010
    """
    exp_ids = ["E005", "E006", "E007", "E008", "E009", "E010"]
    experiments = (
        db.query(Experiment)
        .filter(Experiment.exp_id.in_(exp_ids))
        .order_by(Experiment.id)
        .all()
    )
    exp_map = {e.exp_id: e for e in experiments}
    ordered = [exp_map[eid] for eid in exp_ids if eid in exp_map]

    if not ordered or not ordered[0].metric:
        return []

    # 基础值（E005）
    base_dice = ordered[0].metric.dice_avg
    base_hd95 = ordered[0].metric.hd95_avg
    base_params = ordered[0].metric.params_m
    base_flops = ordered[0].metric.flops_g

    labels = [
        "Lite-Base",
        "+ MAS",
        "+ HLMCB",
        "+ SE",
        "+ AGD",
        "Selective Mamba",
    ]

    result = []
    prev = ordered[0]
    for i, exp in enumerate(ordered):
        if not exp.metric:
            continue

        delta_dice = exp.metric.dice_avg - (prev.metric.dice_avg if i > 0 else base_dice)
        delta_hd95 = exp.metric.hd95_avg - (prev.metric.hd95_avg if i > 0 else base_hd95)
        delta_params = exp.metric.params_m - base_params
        delta_flops = exp.metric.flops_g - base_flops

        result.append(AblationResult(
            step=exp.exp_id,
            label=labels[i],
            delta_dice_avg=round(delta_dice, 4),
            delta_hd95_avg=round(delta_hd95, 4),
            delta_params=round(delta_params, 4),
            delta_flops=round(delta_flops, 4),
            cumulative_params=round(exp.metric.params_m, 4),
            cumulative_flops=round(exp.metric.flops_g, 4),
            dice_avg=round(exp.metric.dice_avg, 4),
            hd95_avg=round(exp.metric.hd95_avg, 4),
        ))
        prev = exp

    return result
