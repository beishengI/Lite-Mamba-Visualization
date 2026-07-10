"""推理服务 - 支持演示模式和真实推理模式"""

import asyncio
import random
import shutil
from pathlib import Path
from uuid import uuid4

import numpy as np

from app.core.config import settings
from app.utils.nifti_reader import load_nifti_label


class InferenceService:
    def __init__(self):
        self.temp_dir = settings.TEMP_PREDICTION_DIR
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.predictions = {}  # prediction_id -> {status, path, stats, ...}

        # 预计算结果目录
        self.prediction_results_dir = Path(settings.PREDICTION_RESULTS_DIR)

    async def run_inference(self, file_content: bytes, filename: str) -> str:
        """执行推理，返回 prediction_id"""
        prediction_id = str(uuid4())

        # 初始化状态
        self.predictions[prediction_id] = {
            "status": "pending",
            "progress": 0.0,
            "message": "推理任务已创建",
            "path": None,
            "stats": None,
            "filename": filename,
            "is_demo": False,
        }

        # 异步执行推理
        asyncio.create_task(self._run_inference_task(prediction_id, file_content, filename))

        return prediction_id

    async def _run_inference_task(self, prediction_id: str, file_content: bytes, filename: str):
        """执行推理任务（异步）"""
        try:
            self.predictions[prediction_id]["status"] = "processing"
            self.predictions[prediction_id]["progress"] = 0.1
            self.predictions[prediction_id]["message"] = "正在处理输入文件..."

            # 尝试真实推理，如果不可用则降级到演示模式
            if self._can_run_real_inference():
                await self._real_inference(prediction_id, file_content, filename)
            else:
                await self._demo_inference(prediction_id, file_content, filename)

        except Exception as e:
            self.predictions[prediction_id]["status"] = "failed"
            self.predictions[prediction_id]["message"] = f"推理失败: {str(e)}"
            self.predictions[prediction_id]["progress"] = 0.0

    async def _demo_inference(self, prediction_id: str, file_content: bytes, filename: str):
        """演示模式：使用预计算的结果"""
        self.predictions[prediction_id]["message"] = "演示模式：加载预计算结果..."
        self.predictions[prediction_id]["progress"] = 0.3

        # 查找可用的预计算 nii.gz 文件
        nii_files = list(self.prediction_results_dir.rglob("*.nii.gz"))
        if not nii_files:
            raise FileNotFoundError("未找到预计算结果文件")

        # 随机选择一个预计算文件
        selected_nii = random.choice(nii_files)

        # 加载标签图
        labelmap = load_nifti_label(selected_nii)

        self.predictions[prediction_id]["progress"] = 0.7
        self.predictions[prediction_id]["message"] = "计算分割统计信息..."

        # 计算统计信息
        stats = self._compute_stats(labelmap)

        # 复制结果到临时目录（保存为 .npy 用于临时处理）
        dest_path = self.temp_dir / f"{prediction_id}.npy"
        np.save(str(dest_path), labelmap)

        # 更新状态
        self.predictions[prediction_id]["status"] = "completed"
        self.predictions[prediction_id]["progress"] = 1.0
        self.predictions[prediction_id]["message"] = "推理完成（演示模式）"
        self.predictions[prediction_id]["path"] = str(dest_path)
        self.predictions[prediction_id]["stats"] = stats
        self.predictions[prediction_id]["is_demo"] = True

    async def _real_inference(self, prediction_id: str, file_content: bytes, filename: str):
        """真实推理模式（可选）"""
        # 真实推理逻辑（需要 torch 和 mamba_ssm）
        # 目前降级到演示模式
        await self._demo_inference(prediction_id, file_content, filename)

    def _can_run_real_inference(self) -> bool:
        """检查是否可以运行真实推理"""
        try:
            import torch
            import mamba_ssm  # noqa: F401
            return True
        except ImportError:
            return False

    def _compute_stats(self, labelmap: np.ndarray) -> dict:
        """计算分割统计信息"""
        total_voxels = labelmap.size

        tc_voxels = int(np.sum(labelmap == 1) + np.sum(labelmap == 3))
        wt_voxels = int(np.sum(labelmap == 1) + np.sum(labelmap == 2) + np.sum(labelmap == 3))
        et_voxels = int(np.sum(labelmap == 3))

        return {
            "tc_voxels": tc_voxels,
            "wt_voxels": wt_voxels,
            "et_voxels": et_voxels,
            "tc_ratio": tc_voxels / total_voxels if total_voxels > 0 else 0.0,
            "wt_ratio": wt_voxels / total_voxels if total_voxels > 0 else 0.0,
            "et_ratio": et_voxels / total_voxels if total_voxels > 0 else 0.0,
        }

    def get_status(self, prediction_id: str) -> dict:
        """获取推理状态"""
        if prediction_id not in self.predictions:
            return {
                "status": "not_found",
                "progress": 0.0,
                "message": "推理任务不存在",
                "stats": None,
                "is_demo": False,
            }

        pred = self.predictions[prediction_id]
        return {
            "status": pred["status"],
            "progress": pred["progress"],
            "message": pred["message"],
            "stats": pred["stats"],
            "is_demo": pred.get("is_demo", False),
        }

    def get_result_path(self, prediction_id: str) -> Path | None:
        """获取结果 npy 文件路径"""
        if prediction_id not in self.predictions:
            return None

        pred = self.predictions[prediction_id]
        if pred["path"] and Path(pred["path"]).exists():
            return Path(pred["path"])
        return None

    def get_demo_cases(self) -> list[dict]:
        """获取可用的预计算演示病例列表"""
        demo_cases = []

        if not self.prediction_results_dir.exists():
            return demo_cases

        # 查找所有 .nii.gz 文件
        nii_files = sorted(self.prediction_results_dir.rglob("*.nii.gz"))

        for nii_file in nii_files:
            # 获取相对路径作为标识
            relative_path = nii_file.relative_to(self.prediction_results_dir)
            # .nii.gz 有两层后缀，stem 去掉 .gz 再 stem 去掉 .nii
            case_name = nii_file.stem.replace(".nii", "")

            demo_cases.append({
                "name": case_name,
                "path": str(relative_path),
                "size_mb": round(nii_file.stat().st_size / 1024 / 1024, 2),
            })

        return demo_cases


# 全局实例
inference_service = InferenceService()
