// ===== 实验相关 =====
export interface Experiment {
  id: number
  exp_id: string
  model_name: string
  exp_group: string
  width_scale: number | null
  norm_type: string | null
  mamba_policy: string | null
  has_mas: boolean
  has_hlmcb: boolean
  has_se: boolean
  has_agd: boolean
  config_json: string | null
  created_at: string
}

export interface Metric {
  id: number
  experiment_id: number
  dice_tc: number
  dice_wt: number
  dice_et: number
  dice_avg: number
  hd95_tc: number
  hd95_wt: number
  hd95_et: number
  hd95_avg: number
  params_m: number
  flops_g: number
  inference_time_s: number
  fps: number
  gpu_memory_gb: number
}

export interface ExperimentWithMetric extends Experiment {
  metric: Metric
}

// ===== 病例相关 =====
export interface Case {
  id: number
  case_id: string
  split: string
}

export interface Prediction {
  id: number
  experiment_id: number
  case_id: number
  dice_tc: number
  dice_wt: number
  dice_et: number
  hd95_tc: number
  hd95_wt: number
  hd95_et: number
  labelmap_path: string | null
}

export interface CaseWithPrediction extends Case {
  predictions: Prediction[]
}

// ===== 可视化相关 =====
export interface AblationResult {
  step: string
  label: string
  delta_dice_avg: number
  delta_hd95_avg: number
  delta_params: number
  delta_flops: number
  cumulative_params: number
  cumulative_flops: number
  dice_avg: number
  hd95_avg: number
}

export interface ScatterPoint {
  exp_id: string
  model_name: string
  exp_group: string
  x: number
  y: number
  size: number
}

export interface RadarData {
  exp_id: string
  model_name: string
  dimensions: { name: string; value: number }[]
}

export interface DistributionData {
  region: string
  values: number[]
  mean: number
  std: number
  median: number
  min: number
  max: number
}

export interface PerCaseMetric {
  case: string
  region: string
  dice: number
  hd95: number
}

// ===== 3D 查看器 =====
export interface SliceData {
  case_id: string
  exp_id: string
  plane: string
  index: number
  total_slices: number
  prediction: number[][]  // 2D 标签图
  ground_truth: number[][]  // 2D 标签图
  mri?: number[][]  // 2D MRI 灰度图 (0-255 uint8)
}

export interface ViewerState {
  currentCase: Case | null
  currentSlice: number
  plane: 'axial' | 'sagittal' | 'coronal'
  opacity: number
  leftExpId: string | null
  rightExpId: string | null
}

// ===== 通用 =====
export interface ApiResponse<T> {
  data: T
  message?: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

// ===== 样例测试/推理相关 =====
export interface PredictionUploadResponse {
  prediction_id: string
  case_name: string
  status: string
  message: string
}

export interface PredictionStatusResponse {
  prediction_id: string
  status: string
  progress: number
  message: string
  stats?: {
    tc_ratio: number
    wt_ratio: number
    et_ratio: number
    tc_voxels: number
    wt_voxels: number
    et_voxels: number
  }
}

export interface PredictionSliceResponse {
  prediction_id: string
  plane: string
  index: number
  total_slices: number
  prediction: number[][]
  ground_truth: number[][]
  mri?: number[][]  // 2D MRI 灰度图 (0-255 uint8)
}
