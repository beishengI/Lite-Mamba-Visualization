# AGENTS.md

> 本文件是「论文实验模型可视化系统」(Lite-Mamba 子项目) 的 Agent 上下文说明。
> 面向论文 *Lite-Mamba: Lightweight Mamba for Multimodal MRI Brain Tumor Segmentation*，
> 展示 E001–E016 实验在 BraTS2023 脑肿瘤分割上的指标对比、切片浏览与在线推理。
> 保持少而准；与 README 冲突时以代码和本文件为准。

## 技术栈

- 后端：Python 3.10+ · FastAPI · SQLAlchemy + SQLite · Pydantic Settings · httpx（入口 `backend/main.py`）
- 前端：Vue 3.5 + TypeScript · Vite 8 · Element Plus · ECharts(vue-echarts) · Pinia · Vue Router
- 部署：Docker Compose + Nginx（`docker/`，服务名 viz-backend / viz-frontend）
- 环境：Windows 开发机 + Git Bash；LLM 走云端 API Key（qwen4-35b-a3b），BGE-M3 仍由远程 HPC GPU 节点承载

## 端口与外部服务契约（最易踩坑处）

| 端口 | 用途 | 说明 |
|------|------|------|
| 5173 | Vite 前端开发服务器 | `/api` 代理转发至 8200 |
| 8200 | FastAPI 后端 | **固定端口** |
| 8000 | （已停用）原 Qwen3-VL-32B 本地服务 | LLM 已改走云端 API，端口保留不再占用 |
| 8001 | BGE-M3 Embedding（OpenAI 兼容 /v1/embeddings） | HPC 经 SSH 反向隧道映射，勿占用 |

- **LLM**：`qwen4-35b-a3b`（OpenAI 兼容 `/chat/completions`，默认阿里云百炼端点），配置在 `backend/.env`：`LLM_BASE_URL / LLM_MODEL / LLM_ENABLE_THINKING / AI_API_KEY`；`ai_service.py` 已将内部 `image` 多模态项归一化为 `image_url`。
- **TTS**：`qwen-audio-3.1-tts-flash`（DashScope TTS v2，`TTS_BASE_WS_URL / TTS_MODEL / TTS_VOICE`），端点 `POST /api/ai/tts`，依赖 `dashscope`。
- **ASR**：`qwen-audio-3.1-asr-flash`（Qwen-Audio ASR HTTP API，`ASR_URL / ASR_MODEL`，非 OpenAI 兼容路径 `.../multimodal-generation/generation`），端点 `POST /api/ai/asr`（multipart 上传 wav）；前端 `utils/voiceRecorder.ts` 用 Web Audio 录 16kHz 单声道 WAV，识别后回填追问输入框，与文字输入并存，内置医学热词。
- **Embedding**：BGE-M3 仍在 HPC，经 SSH 反向隧道映射本机 8001（隧道命令见 `Agent/API_KEY.md`）。
- 后端绝不能监听 8000/8001；前端**禁止直连**任何模型服务，所有 AI 请求统一走后端 `/api/ai/*` 代理网关。

## 开发命令

后端（在 `backend/` 下执行）：
- 安装依赖：`pip install -r requirements.txt`
- 启动开发：`python main.py`（uvicorn reload，端口 8200；Swagger 在 /docs）
- 初始化数据库：在**项目根目录**执行 `python scripts/seed_database.py`
- 接口冒烟测试（需后端已启动）：根目录执行 `python scripts/test_api.py`

前端（在 `frontend/` 下执行）：
- 安装依赖：`npm install`
- 启动开发：`npm run dev`
- 构建即类型检查门禁：`npm run build`（= `vue-tsc -b && vite build`），提交前必须通过
- 无独立 ESLint/Prettier；`vue-tsc` 是唯一静态检查手段

## 项目结构与分层规则

- `backend/app/api/` — 路由层：只做参数校验与转发，业务逻辑下沉 services
- `backend/app/services/` — 业务层；`ai_service.py` 是模型服务网关（统一认证/超时/错误归一化/多模态消息适配，抛 `AiUpstreamError`），LLM 为云端 API Key 模式
- `backend/app/models/`(SQLAlchemy) 与 `backend/app/schemas/schemas.py`(Pydantic 集中定义)
- `backend/app/core/config.py` — 所有路径/端口/AI 配置的**唯一来源**（pydantic-settings 读 `backend/.env`，有默认值可零配置运行）
- `frontend/src/api/*.ts` — 与后端路由模块一一对应（cases/experiments/metrics/predict/export/ai/mesh）
- `frontend/src/views/` 页面；`components/` 按 ai/charts/common/illustrations/primitives/viewer 分类
- 路径别名 `@` → `frontend/src/`
- 新增后端接口流程：api 路由 → `main.py` include_router → 前端 `src/api/` 补封装

### 3D 网格子系统
- `backend/app/services/mesh_service.py` + `utils/mesh_builder.py`（marching cubes，依赖 scikit-image）→ LMESH 自定义二进制载荷；线格式版本号 `_FORMAT_VERSION` 变更时联动磁盘缓存键失效
- 端点对：`GET /api/cases/{id}/mesh?exp_id=` 与 `GET /api/predict/result/{id}/mesh`（octet-stream）
- 前端 `src/api/mesh.ts` 解析器要求二进制段基址按 4 字节对齐——改载荷布局必须同步改协议两端并递增版本号
- 磁盘缓存写入 `data/mesh_cache/`（已 gitignore）；demo 目录的多通道分割输出经 `ensure_label_volume` 归一化为 3D 后才进入切片/统计/网格三条链路
- `Tumor3DViewer.vue` 参考面用显式四角几何（绝对世界坐标）+ MRI CanvasTexture；朝向约定记录在 `planeCorners()` 注释，改动需与 2D 视图截图比对校准；hints 由 WT 质心推导

## 数据目录（体量大，勿移动/勿入库）

- `data/extracted/ASNR-MICCAI-BraTS2023-GLI-Challenge-TrainingData/` — BraTS2023 原始数据（切片与 Ground Truth 来源）
- `data/prediction_results/` — 各实验 per-case 预测 labelmap；`data/E016_*/` — 最优实验权重与配置
- `context/` — 实验元数据、数据划分、labelmap 信息
- SQLite 库位置由 `settings.DATABASE_URL` 决定（默认 `<根>/data/visualization.db`）

## 编码约定

- 注释、文档、提交信息均用中文，延续现有风格；标识符用英文
- 前端组件 PascalCase、函数 camelCase；样式随组件内 scoped style，遵循 Element Plus 视觉体系
- `vite.config.ts` 的 `manualChunks` 手动分包（echarts/element-plus/vue/axios vendor）是刻意的性能优化，改动需谨慎
- 上传推理的临时文件写入 `TEMP_PREDICTION_DIR`，勿散落到别处

## 边界

- ✅ Always：前端改动后跑 `npm run build` 过类型检查；后端接口变更同步更新 `src/api/` 封装与 Swagger 描述
- ⚠️ Ask first：修改端口约定、数据库 schema、新增依赖、AI 网关的超时/鉴权参数、Docker 配置
- 🚫 Never：占用 8000/8001；前端直连模型服务；把 API Key 写进前端代码或共享文档；增删 `data/` 目录结构；未经用户要求主动 git push

## 参考文档（注意时效，细节一律以代码为准）

- `论文实验模型可视化系统-工程实现文档.md` — 核心可视化系统的架构决策与数据流仍可参考；
  **成文早于 AI 网关**：未涵盖 `/api/ai/*`、`ai_service.py`、`Agent/` 目录；
  且宣称 ESLint（实际仅有 vue-tsc）、引用的依赖清单缺 httpx、CORS 描述不全。
  PDF 导出的 weasyprint/reportlab 是函数内懒加载的可选依赖，不在 requirements.txt 属正常现象
- `论文实验模型可视化系统-开发规划方案.md` — 历史规划稿，功能已全部落地，一般无需查阅
- `Agent/` — HPC 侧历史模型服务源码（原 Qwen3-VL Transformers 服务、BGE-M3、推理与监控脚本）；LLM 现已切云端，仅 BGE-M3 仍在用，属部署工件一般不在本仓库迭代
- Agent 方法论知识库（仓库外）：`D:\Knowlege\LLM_Wiki_INDEX.md`（按主题索引入口）、`D:\Knowlege\harness讲义.pdf`（harness/工具调用原理）

## Git 工作流

- 个人研究仓库，历史上均直接提交 main；commit message 用中文概述式（如 `ui_v3: 全面 UI 增强 + 性能优化`）
- 未经用户明确要求不执行 push
