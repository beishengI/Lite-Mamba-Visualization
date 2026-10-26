"""推理服务 - 支持演示模式和真实推理模式"""

import asyncio
import random
import re
import shutil
from pathlib import Path
from uuid import uuid4

import numpy as np

from app.core.config import settings
from app.utils.mesh_builder import ensure_label_volume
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

        # 加载标签图（多通道输出归一化为 3D 0-3 标签，保证切片/统计/网格三条链路一致）
        labelmap = ensure_label_volume(load_nifti_label(selected_nii))

        # 记录来源病例 ID（文件名中提取），供 3D 网格端点查找对应 MRI 生成脑外壳
        case_match = re.search(r"(BraTS-GLI-\d+-\d+)", selected_nii.name)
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
        if case_match:
            self.predictions[prediction_id]["case_id"] = case_match.group(1)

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

    def _ensure_demo_case_registered(self, prediction_id: str) -> bool:
        """演示病例懒加载：若 prediction_id 匹配某个预计算病例名，
        则把它的真实路径、stats 登记进 self.predictions，使后续 status/slice
        接口能像普通推理任务一样返回结果。

        Returns:
            True  — 已注册或本就存在
            False — 不是已知的演示病例
        """
        if prediction_id in self.predictions:
            return True

        # 懒构建 name -> case 索引
        if not hasattr(self, "_demo_cache") or self._demo_cache is None:
            self._demo_cache = self._scan_demo_files()
        if not hasattr(self, "_demo_index") or self._demo_index is None:
            # 同名病例保留第一个出现的（已按路径排序）
            self._demo_index: dict[str, dict] = {}
            for c in self._demo_cache:
                self._demo_index.setdefault(c["name"], c)

        case = self._demo_index.get(prediction_id)
        if case is None:
            return False

        full_path = self.prediction_results_dir / case["path"]
        if not full_path.exists():
            return False

        try:
            # 与 _demo_inference 保持一致：多通道输出（5D one-hot）必须先归一化为
            # 3D 0-3 标签体，否则 stats 按通道值比较会完全错乱（tc==wt、et=0）。
            labelmap = ensure_label_volume(load_nifti_label(full_path))
            stats = self._compute_stats(labelmap)
        except Exception:
            return False

        self.predictions[prediction_id] = {
            "status": "completed",
            "progress": 1.0,
            "message": "演示病例（预计算结果）",
            "path": str(full_path),
            "stats": stats,
            "filename": f"{prediction_id}.nii.gz",
            "is_demo": True,
            # 演示病例的 prediction_id 即病例名，供 mesh 端点查找 MRI
            "case_id": prediction_id,
        }
        return True

    def get_status(self, prediction_id: str) -> dict:
        """获取推理状态"""
        # 演示病例懒加载
        self._ensure_demo_case_registered(prediction_id)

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
        # 演示病例懒加载
        self._ensure_demo_case_registered(prediction_id)

        if prediction_id not in self.predictions:
            return None

        pred = self.predictions[prediction_id]
        if pred["path"] and Path(pred["path"]).exists():
            return Path(pred["path"])
        return None

    def get_demo_cases(
        self,
        keyword: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict:
        """获取可用的预计算演示病例列表（支持分页与搜索）。

        Args:
            keyword: 按病例名搜索的关键字（大小写不敏感，子串匹配）
            page: 页码，从 1 开始
            page_size: 每页条数，默认 50，最大 200

        Returns:
            {
                "count": int,        # 筛选后总数
                "page": int,          # 当前页码
                "page_size": int,     # 每页大小
                "total_pages": int,   # 总页数
                "cases": [...],       # 当前页数据
            }
        """
        page = max(1, page)
        page_size = max(1, min(200, page_size))

        # 用缓存避免每次都递归扫描 8000+ 文件
        if not hasattr(self, "_demo_cache") or self._demo_cache is None:
            self._demo_cache = self._scan_demo_files()

        all_cases = self._demo_cache
        if not all_cases:
            return {
                "count": 0,
                "page": page,
                "page_size": page_size,
                "total_pages": 0,
                "cases": [],
            }

        # 应用关键字过滤
        if keyword:
            kw = keyword.strip().lower()
            if kw:
                all_cases = [c for c in all_cases if kw in c["name"].lower()]

        total = len(all_cases)
        total_pages = (total + page_size - 1) // page_size
        start = (page - 1) * page_size
        end = start + page_size
        page_cases = all_cases[start:end]

        return {
            "count": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "cases": page_cases,
        }

    def _scan_demo_files(self) -> list[dict]:
        """扫描整个 prediction_results 目录，缓存结果。

        同一病例名（如 BraTS-GLI-00241-000）在多个实验子目录下会重复出现，
        这里按 case_name 去重，保留排序最靠前的一条，避免下拉框出现重复项。
        """
        if not self.prediction_results_dir.exists():
            return []

        nii_files = sorted(self.prediction_results_dir.rglob("*.nii.gz"))
        seen: set[str] = set()
        demo_cases: list[dict] = []
        for nii_file in nii_files:
            relative_path = nii_file.relative_to(self.prediction_results_dir)
            # .nii.gz 有两层后缀，stem 去掉 .gz 再 stem 去掉 .nii
            case_name = nii_file.stem.replace(".nii", "")
            if case_name in seen:
                continue
            seen.add(case_name)
            demo_cases.append({
                "name": case_name,
                "path": str(relative_path),
                "size_mb": round(nii_file.stat().st_size / 1024 / 1024, 2),
            })
        return demo_cases


# 全局实例
inference_service = InferenceService()
