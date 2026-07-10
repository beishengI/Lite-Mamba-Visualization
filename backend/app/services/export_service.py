"""导出 Service"""

import csv
import io

from sqlalchemy.orm import Session

from app.models.experiment import Experiment


def export_csv(db: Session, experiment_ids: list[str]) -> str:
    """导出实验数据为 CSV 格式"""
    experiments = (
        db.query(Experiment)
        .filter(Experiment.exp_id.in_(experiment_ids))
        .order_by(Experiment.id)
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "exp_id", "model_name", "exp_group",
        "dice_tc", "dice_wt", "dice_et", "dice_avg",
        "hd95_tc", "hd95_wt", "hd95_et", "hd95_avg",
        "params_m", "flops_g", "inference_time_s", "fps", "gpu_memory_gb",
    ])

    for exp in experiments:
        m = exp.metric
        if m:
            writer.writerow([
                exp.exp_id, exp.model_name, exp.exp_group,
                m.dice_tc, m.dice_wt, m.dice_et, m.dice_avg,
                m.hd95_tc, m.hd95_wt, m.hd95_et, m.hd95_avg,
                m.params_m, m.flops_g, m.inference_time_s, m.fps, m.gpu_memory_gb,
            ])

    return output.getvalue()


def export_latex(db: Session, experiment_ids: list[str]) -> str:
    """导出实验数据为 LaTeX 表格格式"""
    experiments = (
        db.query(Experiment)
        .filter(Experiment.exp_id.in_(experiment_ids))
        .order_by(Experiment.id)
        .all()
    )

    lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        "\\caption{实验对比结果}",
        "\\begin{tabular}{l|c|c|c|c|c}",
        "\\hline",
        "实验编号 & Avg Dice & Avg HD95 & Params(M) & FLOPs(G) & Time(s) \\\\",
        "\\hline",
    ]

    for exp in experiments:
        m = exp.metric
        if m:
            lines.append(
                f"{exp.exp_id} & {m.dice_avg:.4f} & {m.hd95_avg:.4f} & "
                f"{m.params_m:.3f} & {m.flops_g:.3f} & {m.inference_time_s:.4f} \\\\"
            )

    lines.extend([
        "\\hline",
        "\\end{tabular}",
        "\\end{table}",
    ])

    return "\n".join(lines)
