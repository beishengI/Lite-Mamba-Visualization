from datetime import datetime
from typing import Optional, Union

from pydantic import BaseModel


# ===== Experiment =====
class ExperimentBase(BaseModel):
    exp_id: str
    model_name: str
    exp_group: str
    width_scale: Optional[float] = None
    norm_type: Optional[str] = None
    mamba_policy: Optional[str] = None
    has_mas: bool = False
    has_hlmcb: bool = False
    has_se: bool = False
    has_agd: bool = False
    config_json: Optional[str] = None


class ExperimentRead(ExperimentBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ===== Metric =====
class MetricBase(BaseModel):
    dice_tc: float
    dice_wt: float
    dice_et: float
    dice_avg: float
    hd95_tc: float
    hd95_wt: float
    hd95_et: float
    hd95_avg: float
    params_m: float
    flops_g: float
    inference_time_s: float
    fps: float
    gpu_memory_gb: float


class MetricRead(MetricBase):
    id: int
    experiment_id: int

    class Config:
        from_attributes = True


# ===== Experiment + Metric =====
class ExperimentWithMetric(ExperimentRead):
    metric: Optional[MetricRead] = None


# ===== Case =====
class CaseRead(BaseModel):
    id: int
    case_id: str
    split: str

    class Config:
        from_attributes = True


class PaginatedCaseResponse(BaseModel):
    items: list[CaseRead]
    total: int
    page: int
    page_size: int


# ===== Prediction =====
class PredictionRead(BaseModel):
    id: int
    experiment_id: int
    case_id: int
    dice_tc: Optional[float] = None
    dice_wt: Optional[float] = None
    dice_et: Optional[float] = None
    hd95_tc: Optional[float] = None
    hd95_wt: Optional[float] = None
    hd95_et: Optional[float] = None
    labelmap_path: Optional[str] = None

    class Config:
        from_attributes = True


# ===== Visualization =====
class AblationResult(BaseModel):
    step: str
    label: str
    delta_dice_avg: float
    delta_hd95_avg: float
    delta_params: float
    delta_flops: float
    cumulative_params: float
    cumulative_flops: float
    dice_avg: float
    hd95_avg: float


class ScatterPoint(BaseModel):
    exp_id: str
    model_name: str
    exp_group: str
    x: float
    y: float
    size: float


class RadarDataPoint(BaseModel):
    exp_id: str
    model_name: str
    dimensions: list[dict]


class DistributionData(BaseModel):
    region: str
    values: list[float]
    mean: float
    std: float
    median: float
    min_val: float
    max_val: float


class PerCaseMetric(BaseModel):
    case: str
    region: str
    dice: float
    hd95: float


# ===== Slice =====
class SliceResponse(BaseModel):
    case_id: str
    exp_id: str
    plane: str
    index: int
    total_slices: int
    prediction: list
    ground_truth: list
    mri: list = []


# ===== Prediction (推理模块) =====
class PredictionUploadResponse(BaseModel):
    prediction_id: str
    case_name: str
    status: str  # pending / processing / completed / failed
    message: str


class PredictionStatusResponse(BaseModel):
    prediction_id: str
    status: str
    progress: float  # 0.0 - 1.0
    message: str
    stats: Optional[dict] = None  # 分割统计（各区域体素占比）
    is_demo: bool = False  # 是否为演示模式结果


class PredictionSliceResponse(BaseModel):
    prediction_id: str
    plane: str
    index: int
    total_slices: int
    prediction: list  # 2D list
    ground_truth: list  # 2D list (如果有对应GT)
    mri: list = []  # 2D list (MRI 底图，归一化后 0-255)


# ===== AI 网关（qwen4-35b-a3b / BGE-M3 / TTS 代理）=====
class AiChatMessage(BaseModel):
    role: str  # system / user / assistant
    content: Union[str, list]  # 文本或多模态内容列表


class AiChatRequest(BaseModel):
    messages: list[AiChatMessage]
    temperature: float = 0.7
    max_tokens: int = 1024
    stream: bool = True  # 是否启用流式 SSE 输出


class AiChatResponse(BaseModel):
    content: str
    usage: Optional[dict] = None


class AiEmbedRequest(BaseModel):
    input: Union[str, list[str]]


class AiEmbedResponse(BaseModel):
    data: list
    model: str
    usage: Optional[dict] = None


class InterpretSliceRequest(BaseModel):
    prediction_id: str
    plane: str = "axial"  # axial / sagittal / coronal
    index: Optional[int] = None  # 默认中间切片
    modality: str = "t1c"  # MRI 模态: t1n/t1c/t2f/t2w
    question: Optional[str] = None  # 自定义提问，默认用内置解读提示词


class InterpretSliceResponse(BaseModel):
    prediction_id: str
    plane: str
    index: int
    content: str
    usage: Optional[dict] = None
    # 被解读切片的快照图（PNG 的 base64，不含 data: 前缀），供前端预览框展示；无则 None
    image_base64: Optional[str] = None
    # 该平面的总切片数，供前端翻页判断边界；无法确定时为 None
    total_slices: Optional[int] = None


class ExperimentSearchRequest(BaseModel):
    query: str
    top_k: int = 5


class AiTtsRequest(BaseModel):
    text: str  # 待朗读文本（自动截断至 600 字，避免单次合成过长）
    voice: Optional[str] = None  # 可选音色，默认取 settings.TTS_VOICE


class AiAsrResponse(BaseModel):
    text: str  # 识别文本
    duration_ms: int = 0  # 音频时长（毫秒）
    model: str  # 使用的 ASR 模型


class ExperimentSearchItem(BaseModel):
    exp_id: str
    model_name: str
    exp_group: str
    score: float
    summary: str
    dice_avg: Optional[float] = None
    hd95_avg: Optional[float] = None
    params_m: Optional[float] = None


class ExperimentSearchResponse(BaseModel):
    query: str
    items: list[ExperimentSearchItem]
