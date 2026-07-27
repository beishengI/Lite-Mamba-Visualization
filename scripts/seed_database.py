"""
数据库种子脚本

从论文 final_ex.md 中的实验表格提取 E001–E016 共 16 组实验数据，
以及从 context/data_split.json 和 labelmap.csv 导入病例和预测数据。

用法: python scripts/seed_database.py
"""

import csv
import json
import sys
from pathlib import Path

# 确保 backend 在路径中
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.core.database import Base, SessionLocal, engine
from app.models.experiment import Experiment
from app.models.metric import Metric
from app.models.case import Case, Prediction


# ===== 实验数据（来自论文 final_ex.md 表格） =====

EXPERIMENTS_DATA = [
    # ===== baseline =====
    {
        "exp_id": "E001",
        "model_name": "SegMamba",
        "exp_group": "baseline",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": "always_conv",
        "has_mas": False,
        "has_hlmcb": False,
        "has_se": False,
        "has_agd": False,
        "metric": {
            "dice_tc": 0.8896, "dice_wt": 0.9290, "dice_et": 0.8470, "dice_avg": 0.8885,
            "hd95_tc": 4.7965, "hd95_wt": 5.0165, "hd95_et": 4.9344, "hd95_avg": 4.9158,
            "params_m": 67.416, "flops_g": 1575.358, "inference_time_s": 0.1652, "fps": 6.04, "gpu_memory_gb": 2.8547,
        },
    },
    # ===== width =====
    {
        "exp_id": "E002",
        "model_name": "Lite-Mamba(GN)",
        "exp_group": "width",
        "width_scale": 0.75,
        "norm_type": "GN",
        "mamba_policy": "always_conv",
        "has_mas": False,
        "has_hlmcb": False,
        "has_se": False,
        "has_agd": False,
        "metric": {
            "dice_tc": 0.8803, "dice_wt": 0.9232, "dice_et": 0.8328, "dice_avg": 0.8788,
            "hd95_tc": 4.6769, "hd95_wt": 4.2007, "hd95_et": 5.3138, "hd95_avg": 4.7305,
            "params_m": 10.887, "flops_g": 212.069, "inference_time_s": 0.3444, "fps": 2.90, "gpu_memory_gb": 2.7585,
        },
    },
    {
        "exp_id": "E003",
        "model_name": "Lite-Mamba",
        "exp_group": "width",
        "width_scale": 1.00,
        "norm_type": "GN",
        "mamba_policy": "always_conv",
        "has_mas": False,
        "has_hlmcb": False,
        "has_se": False,
        "has_agd": False,
        "metric": {
            "dice_tc": 0.8712, "dice_wt": 0.9150, "dice_et": 0.8045, "dice_avg": 0.8636,
            "hd95_tc": 5.1638, "hd95_wt": 4.6395, "hd95_et": 6.1749, "hd95_avg": 5.3261,
            "params_m": 19.286, "flops_g": 338.379, "inference_time_s": 0.4147, "fps": 2.41, "gpu_memory_gb": 3.3511,
        },
    },
    {
        "exp_id": "E004",
        "model_name": "Lite-Mamba",
        "exp_group": "width",
        "width_scale": 0.50,
        "norm_type": "GN",
        "mamba_policy": "always_conv",
        "has_mas": False,
        "has_hlmcb": False,
        "has_se": False,
        "has_agd": False,
        "metric": {
            "dice_tc": 0.8530, "dice_wt": 0.9207, "dice_et": 0.7815, "dice_avg": 0.8518,
            "hd95_tc": 6.1066, "hd95_wt": 4.5629, "hd95_et": 7.3119, "hd95_avg": 5.9938,
            "params_m": 4.853, "flops_g": 91.213, "inference_time_s": 0.4676, "fps": 2.14, "gpu_memory_gb": 1.6732,
        },
    },
    # ===== ablation =====
    {
        "exp_id": "E005",
        "model_name": "Lite-Base",
        "exp_group": "ablation",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": "always_conv",
        "has_mas": False, "has_hlmcb": False, "has_se": False, "has_agd": False,
        "metric": {
            "dice_tc": 0.8860, "dice_wt": 0.8860, "dice_et": 0.8860, "dice_avg": 0.8860,
            "hd95_tc": 4.3938, "hd95_wt": 4.3938, "hd95_et": 4.3938, "hd95_avg": 4.3938,
            "params_m": 10.0375, "flops_g": 198.8077, "inference_time_s": 0.2468, "fps": 4.05, "gpu_memory_gb": 2.4427,
        },
    },
    {
        "exp_id": "E006",
        "model_name": "Base + MAS",
        "exp_group": "ablation",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": "always_conv",
        "has_mas": True, "has_hlmcb": False, "has_se": False, "has_agd": False,
        "metric": {
            "dice_tc": 0.8944, "dice_wt": 0.8944, "dice_et": 0.8944, "dice_avg": 0.8944,
            "hd95_tc": 4.1118, "hd95_wt": 4.1118, "hd95_et": 4.1118, "hd95_avg": 4.1118,
            "params_m": 10.0376, "flops_g": 199.0594, "inference_time_s": 0.2516, "fps": 3.97, "gpu_memory_gb": 2.4428,
        },
    },
    {
        "exp_id": "E007",
        "model_name": "Base + MAS + HLMCB",
        "exp_group": "ablation",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": "always_conv",
        "has_mas": True, "has_hlmcb": True, "has_se": False, "has_agd": False,
        "metric": {
            "dice_tc": 0.8856, "dice_wt": 0.8856, "dice_et": 0.8856, "dice_avg": 0.8856,
            "hd95_tc": 4.4943, "hd95_wt": 4.4943, "hd95_et": 4.4943, "hd95_avg": 4.4943,
            "params_m": 10.5804, "flops_g": 206.0876, "inference_time_s": 0.3404, "fps": 2.94, "gpu_memory_gb": 2.4448,
        },
    },
    {
        "exp_id": "E008",
        "model_name": "Base + MAS + HLMCB + SE",
        "exp_group": "ablation",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": "always_conv",
        "has_mas": True, "has_hlmcb": True, "has_se": True, "has_agd": False,
        "metric": {
            "dice_tc": 0.8845, "dice_wt": 0.8845, "dice_et": 0.8845, "dice_avg": 0.8845,
            "hd95_tc": 4.5251, "hd95_wt": 4.5251, "hd95_et": 4.5251, "hd95_avg": 4.5251,
            "params_m": 10.7763, "flops_g": 206.2810, "inference_time_s": 0.3420, "fps": 2.92, "gpu_memory_gb": 2.4456,
        },
    },
    {
        "exp_id": "E009",
        "model_name": "Base + MAS + HLMCB + SE + AGD",
        "exp_group": "ablation",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": "always_conv",
        "has_mas": True, "has_hlmcb": True, "has_se": True, "has_agd": True,
        "metric": {
            "dice_tc": 0.8566, "dice_wt": 0.8566, "dice_et": 0.8566, "dice_avg": 0.8566,
            "hd95_tc": 5.3617, "hd95_wt": 5.3617, "hd95_et": 5.3617, "hd95_avg": 5.3617,
            "params_m": 10.8870, "flops_g": 212.0689, "inference_time_s": 0.3443, "fps": 2.90, "gpu_memory_gb": 2.7585,
        },
    },
    {
        "exp_id": "E010",
        "model_name": "Full selective Mamba",
        "exp_group": "ablation",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": "selective",
        "has_mas": True, "has_hlmcb": True, "has_se": True, "has_agd": True,
        "metric": {
            "dice_tc": 0.8824, "dice_wt": 0.8824, "dice_et": 0.8824, "dice_avg": 0.8824,
            "hd95_tc": 4.8822, "hd95_wt": 4.8822, "hd95_et": 4.8822, "hd95_avg": 4.8822,
            "params_m": 10.8870, "flops_g": 212.0689, "inference_time_s": 0.3444, "fps": 2.90, "gpu_memory_gb": 2.7585,
        },
    },
    # ===== comparison =====
    {
        "exp_id": "E011",
        "model_name": "UNetLite",
        "exp_group": "comparison",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": None,
        "has_mas": False, "has_hlmcb": False, "has_se": False, "has_agd": False,
        "metric": {
            "dice_tc": 0.8937, "dice_wt": 0.9259, "dice_et": 0.8462, "dice_avg": 0.8886,
            "hd95_tc": 4.4071, "hd95_wt": 4.0309, "hd95_et": 4.8483, "hd95_avg": 4.4288,
            "params_m": 5.0, "flops_g": 100.0, "inference_time_s": 0.15, "fps": 6.67, "gpu_memory_gb": 2.0,
        },
    },
    {
        "exp_id": "E012",
        "model_name": "SegResNetLite",
        "exp_group": "comparison",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": None,
        "has_mas": False, "has_hlmcb": False, "has_se": False, "has_agd": False,
        "metric": {
            "dice_tc": 0.8951, "dice_wt": 0.9281, "dice_et": 0.8481, "dice_avg": 0.8905,
            "hd95_tc": 4.1144, "hd95_wt": 3.9513, "hd95_et": 4.6532, "hd95_avg": 4.2396,
            "params_m": 7.0, "flops_g": 150.0, "inference_time_s": 0.18, "fps": 5.56, "gpu_memory_gb": 2.5,
        },
    },
    {
        "exp_id": "E013",
        "model_name": "MONAI UNet",
        "exp_group": "comparison",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": None,
        "has_mas": False, "has_hlmcb": False, "has_se": False, "has_agd": False,
        "metric": {
            "dice_tc": 0.8681, "dice_wt": 0.9200, "dice_et": 0.8220, "dice_avg": 0.8700,
            "hd95_tc": 5.1492, "hd95_wt": 5.0818, "hd95_et": 5.6084, "hd95_avg": 5.2798,
            "params_m": 15.0, "flops_g": 300.0, "inference_time_s": 0.25, "fps": 4.00, "gpu_memory_gb": 3.0,
        },
    },
    {
        "exp_id": "E014",
        "model_name": "UNETR",
        "exp_group": "comparison",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": None,
        "has_mas": False, "has_hlmcb": False, "has_se": False, "has_agd": False,
        "metric": {
            "dice_tc": 0.8563, "dice_wt": 0.9102, "dice_et": 0.8134, "dice_avg": 0.8600,
            "hd95_tc": 5.4860, "hd95_wt": 6.7460, "hd95_et": 6.3973, "hd95_avg": 6.2098,
            "params_m": 90.0, "flops_g": 2000.0, "inference_time_s": 0.50, "fps": 2.00, "gpu_memory_gb": 8.0,
        },
    },
    {
        "exp_id": "E015",
        "model_name": "SwinUNETR",
        "exp_group": "comparison",
        "width_scale": None,
        "norm_type": None,
        "mamba_policy": None,
        "has_mas": False, "has_hlmcb": False, "has_se": False, "has_agd": False,
        "metric": {
            "dice_tc": 0.8869, "dice_wt": 0.9272, "dice_et": 0.8492, "dice_avg": 0.8878,
            "hd95_tc": 4.0102, "hd95_wt": 3.9508, "hd95_et": 4.2618, "hd95_avg": 4.0743,
            "params_m": 60.0, "flops_g": 1500.0, "inference_time_s": 0.40, "fps": 2.50, "gpu_memory_gb": 6.0,
        },
    },
    # ===== final =====
    {
        "exp_id": "E016",
        "model_name": "Lite-Mamba(Sparse BN)",
        "exp_group": "final",
        "width_scale": 0.75,
        "norm_type": "SparseBN",
        "mamba_policy": "selective",
        "has_mas": True, "has_hlmcb": True, "has_se": True, "has_agd": True,
        "metric": {
            "dice_tc": 0.892280101776123, "dice_wt": 0.9210168719291687, "dice_et": 0.8336962461471558, "dice_avg": 0.882331132888794,
            "hd95_tc": 4.090701580047607, "hd95_wt": 4.358851909637451, "hd95_et": 5.233124256134033, "hd95_avg": 4.560892581939697,
            "params_m": 10.887, "flops_g": 212.069, "inference_time_s": 0.1647, "fps": 6.07, "gpu_memory_gb": 2.7585,
        },
    },
]


def seed():
    print("=" * 60)
    print("论文实验模型可视化系统 - 数据库初始化")
    print("=" * 60)

    # 创建表
    Base.metadata.create_all(bind=engine)
    print("[OK] 数据库表创建完成")

    db = SessionLocal()
    try:
        # 清空现有数据
        db.query(Prediction).delete()
        db.query(Metric).delete()
        db.query(Case).delete()
        db.query(Experiment).delete()
        db.commit()

        # 导入实验和指标
        for exp_data in EXPERIMENTS_DATA:
            metric_data = exp_data.pop("metric")

            exp = Experiment(**exp_data)
            db.add(exp)
            db.flush()  # 获取 exp.id

            metric = Metric(experiment_id=exp.id, **metric_data)
            db.add(metric)

        db.commit()
        print(f"[OK] 已导入 {len(EXPERIMENTS_DATA)} 组实验数据")

        # 导入病例数据（从 data_split.json）
        context_dir = Path(__file__).parent.parent / "context"
        split_file = context_dir / "data_split.json"

        if split_file.exists():
            with open(split_file, "r", encoding="utf-8") as f:
                data_split = json.load(f)

            case_count = 0
            for split_name in ["train", "validation", "test"]:
                for case_name in data_split.get(split_name, []):
                    case_id = case_name.replace(".npz", "")
                    case = Case(case_id=case_id, split=split_name if split_name != "validation" else "val")
                    db.add(case)
                    case_count += 1

            db.commit()
            print(f"[OK] 已导入 {case_count} 个病例数据")
        else:
            print(f"[WARN] 未找到 {split_file}，跳过病例导入")

        # 导入所有实验的 per-case 预测数据（从 data/prediction_results/ 扫描）
        pred_results_dir = Path(__file__).parent.parent / "data" / "prediction_results"
        if pred_results_dir.exists():
            # 预加载字典以避免逐行查询数据库
            case_dict = {c.case_id: c for c in db.query(Case).all()}
            exp_dict = {e.exp_id: e for e in db.query(Experiment).all()}
            pred_dict = {(p.experiment_id, p.case_id): p for p in db.query(Prediction).all()}

            scan_count = 0
            for labelmap_dir in sorted(pred_results_dir.glob("*_labelmap")):
                # 从目录名提取实验 ID（如 E001_baseline_segmamba_ep200_labelmap → E001）
                dir_name = labelmap_dir.name
                exp_id = dir_name.split("_")[0]  # E001, E002, etc.

                exp_obj = exp_dict.get(exp_id)
                if not exp_obj:
                    continue

                for nii_file in sorted(labelmap_dir.glob("*.nii.gz")):
                    case_name = nii_file.stem.replace(".nii", "")  # BraTS-GLI-00002-000
                    case_obj = case_dict.get(case_name)
                    if not case_obj:
                        continue

                    key = (exp_obj.id, case_obj.id)
                    existing = pred_dict.get(key)

                    if not existing:
                        # labelmap_path 相对于 PREDICTION_RESULTS_DIR
                        relative_path = f"{dir_name}/{nii_file.name}"
                        pred = Prediction(
                            experiment_id=exp_obj.id,
                            case_id=case_obj.id,
                            labelmap_path=relative_path,
                        )
                        db.add(pred)
                        db.flush()
                        pred_dict[key] = pred
                        scan_count += 1

            db.commit()
            print(f"[OK] 已导入 {scan_count} 条所有实验 per-case 预测数据")
        else:
            print(f"[WARN] 未找到 {pred_results_dir}，跳过 per-case 预测扫描")

        # 从 result_metrics CSV 导入所有实验的 per-case dice/hd95 指标（泛化版）
        metrics_dir = pred_results_dir / "result_metrics"
        if metrics_dir.exists():
            # 重新预加载字典（上面的扫描可能新增了 Prediction 记录）
            case_dict = {c.case_id: c for c in db.query(Case).all()}
            exp_dict = {e.exp_id: e for e in db.query(Experiment).all()}
            pred_dict = {(p.experiment_id, p.case_id): p for p in db.query(Prediction).all()}

            metric_count = 0
            csv_count = 0
            for csv_file in sorted(metrics_dir.glob("*_labelmap.csv")):
                # 跳过 smoke 测试文件
                if "smoke" in csv_file.name:
                    continue

                # 从文件名提取实验 ID（如 E001_baseline_segmamba_ep200_labelmap.csv → E001）
                exp_id = csv_file.name.split("_")[0]
                exp_obj = exp_dict.get(exp_id)
                if not exp_obj:
                    print(f"[WARN] 未找到实验 {exp_id}，跳过 {csv_file.name}")
                    continue

                csv_count += 1
                with open(csv_file, "r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        case_name = row.get("case", "").replace(".npz", "")
                        region = row.get("region", "")
                        dice = float(row.get("dice", 0))
                        hd95 = float(row.get("hd95", 0))

                        case_obj = case_dict.get(case_name)
                        if not case_obj:
                            continue

                        key = (exp_obj.id, case_obj.id)
                        pred = pred_dict.get(key)

                        if not pred:
                            # 如果 Prediction 记录不存在，创建一个
                            pred = Prediction(
                                experiment_id=exp_obj.id,
                                case_id=case_obj.id,
                            )
                            db.add(pred)
                            db.flush()
                            pred_dict[key] = pred

                        # 根据 region 设置对应指标
                        if region == "TC":
                            pred.dice_tc = dice
                            pred.hd95_tc = hd95
                        elif region == "WT":
                            pred.dice_wt = dice
                            pred.hd95_wt = hd95
                        elif region == "ET":
                            pred.dice_et = dice
                            pred.hd95_et = hd95

                        metric_count += 1

            db.commit()
            print(f"[OK] 已从 {csv_count} 个 CSV 文件导入 {metric_count} 条 per-case dice/hd95 指标")
        else:
            print(f"[WARN] 未找到 {metrics_dir}，跳过 per-case 指标导入")

        print("=" * 60)
        print("数据库初始化完成！")
        print("=" * 60)

    except Exception as e:
        db.rollback()
        print(f"[ERROR] 数据库初始化失败: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
