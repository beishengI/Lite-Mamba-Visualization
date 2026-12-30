# 论文实验模型可视化系统

> 📌 **说明**：本 README 属于可视化系统子项目（`可视化系统/`），而非 Lite-Mamba 主仓库。主仓库的使用说明请参阅根目录 README。

> 配套论文：*Lite-Mamba: Lightweight Mamba for Multimodal MRI Brain Tumor Segmentation*

---

## 目录

- [1. 项目简介](#1-项目简介)
- [2. 项目结构](#2-项目结构)
- [3. 环境准备](#3-环境准备)
- [4. 快速启动](#4-快速启动)
- [5. 功能使用指南](#5-功能使用指南)
- [6. 配置说明](#6-配置说明)
- [7. Docker 部署](#7-Docker 部署)
- [8. 常见问题排查](#8-常见问题排查)
- [9. 开发说明](#9-开发说明)
- [10. 安全与隐私](#10-安全与隐私)

---

## 1. 项目简介

本平台是一个面向论文实验结果的**交互式可视化系统**，用于展示和对比 Lite-Mamba 及多种基线模型在 BraTS2023 脑肿瘤分割任务上的实验结果，并提供在线推理与多格式报告导出能力。

### 核心功能

| 功能模块 | 说明 |
|---------|------|
| 📊 实验对比总览 | 以表格和图表形式对比 E001–E016 各项实验的 Dice、HD95、复杂度、推理效率等指标 |
| 🧠 病例切片浏览 | 选择任意病例，三视图（轴/冠/矢）逐切片浏览 MRI 影像，支持控制台切片工具栏与快捷键 |
| 🎨 真实标签叠加 | 在切片上叠加 Ground Truth 与预测标签，支持透明度与模态切换 |
| 🧪 在线推理 | 上传 `.nii.gz / .npz` 文件，调用训练好的 Lite-Mamba 模型完成在线分割推理，三视图查看结果与体积统计 |
| 🧊 3D 肿瘤表面 | 基于 LMESH 协议的真实 3D 网格（颅骨/脑组织/WT/TC/ET 分区），支持透明度、MRI 参考面、拖拽剖切、**全屏查看**与网格精度切换；按需渲染，静止时不占用 GPU |
| 🤖 湖小医 · AI 智能助手 | 右下角常驻的卡通助手（湖北医药学院 VI 官方“湖小医” IP，男生版/女生版可切换）：回答 E001–E016 实验数据追问、解读当前切片（含三视图/对比/在线推理）、语音输入实时转写与回复朗读 |
| 🎙️ 语音交互 | 麦克风语音输入（16kHz 流式 ASR，边说边出字）与 AI 回复朗读（TTS），文字输入始终保留 |
| 📤 报告导出 | 所选实验一键导出 CSV / LaTeX / Markdown / PDF 多种格式 |
| ⭐ 实验收藏与筛选 | 支持按分组筛选、关键字搜索（自动建议）、收藏标记 |

### 技术栈

- **后端**：FastAPI · SQLite · SQLAlchemy · NumPy · nibabel · httpx · scikit-image · dashscope（TTS/ASR）· ReportLab · WeasyPrint
- **前端**：Vue 3 · TypeScript · Vite · Element Plus · ECharts · Three.js · Pinia · Vue Router
- **AI 能力**：`qwen4-35b-a3b`（OpenAI 兼容云端 API，默认阿里云百炼）· `qwen-audio-3.1-tts-flash`（TTS）· `qwen-audio-3.1-asr-flash / qwen-audio-3.0-asr-flash-streaming`（ASR）· BGE-M3（本地/隧道 Embedding）
- **部署**：Docker · Nginx

> ⚠️ **数据与研究用途声明**：本平台使用的影像为 **BraTS2023 已预处理研究队列 NIfTI**（经去标识化、配准、去颅骨与 1mm³ 重采样，**不是医院 PACS 原始 DICOM**）。平台用于科研与论文实验展示，AI 输出**不构成临床诊断依据**。

---

## 2. 项目结构

```
可视化系统/
├── backend/            # 后端服务
│   ├── app/
│   │   ├── api/        # 路由接口
│   │   ├── core/       # 配置、数据库连接
│   │   ├── models/     # SQLAlchemy 数据模型
│   │   ├── schemas/    # Pydantic 请求/响应模型
│   │   ├── services/   # 业务逻辑层
│   │   └── utils/      # 工具函数
│   ├── data/           # 数据库 & 预测结果数据
│   ├── main.py         # 后端入口
│   └── requirements.txt
├── frontend/           # 前端应用
│   ├── src/
│   │   ├── api/        # 接口请求封装（含 mesh.ts LMESH 解码、ai.ts）
│   │   ├── assets/ai/  # 湖小医官方 VI 素材（男女全身像 + 表情包）
│   │   ├── components/ # 公共组件（viewer/ 切片与 Tumor3DViewer、ai/ 助手与吉祥物）
│   │   ├── router/     # 路由配置
│   │   ├── stores/     # Pinia 状态管理（含 assistant.ts 助手全局状态）
│   │   ├── utils/      # voiceRecorder.ts（浏览器录音/流式转写）等
│   │   └── views/      # 页面视图
│   ├── package.json
│   └── vite.config.ts
├── data/               # 实验数据（BraTS2023 数据集、预测结果、网格缓存）
├── context/            # 实验配置、数据划分、labelmap 元信息
├── docker/             # Docker 部署配置
├── scripts/            # 数据库初始化脚本、API 测试脚本
├── 项目复盘报告.md      # 工程复盘（含性能/临床实用性审计）
└── README.md           # 本文件
```

---

## 3. 环境准备

在开始之前，请确保你的开发环境满足以下条件：

| 依赖 | 最低版本 | 推荐版本 | 说明 |
|------|---------|---------|------|
| Python | 3.10+ | 3.11 | 后端运行环境 |
| Node.js | 18+ | 20 LTS | 前端构建环境 |
| npm | 9+ | 10+ | 随 Node.js 一起安装 |
| pip | 23+ | 最新 | Python 包管理器 |

> 💡 **提示**：推荐使用 [conda](https://docs.conda.io/) 或 [venv](https://docs.python.org/3/library/venv.html) 创建虚拟环境。

---

## 4. 快速启动

请按照以下步骤依次操作。每一步都提供了可直接复制运行的命令。

### 4.1 获取项目代码

```bash
# 将项目克隆到本地
git clone <你的仓库地址>
cd 可视化系统
```

### 4.2 准备数据文件

项目的数据存放在 `data/` 目录下，需要以下目录结构：

```
data/
├── extracted/
│   └── ASNR-MICCAI-BraTS2023-GLI-Challenge-TrainingData/
│       ├── BraTS-GLI-00000-000/
│       │   ├── BraTS-GLI-00000-000-seg.nii.gz      # 真实标签
│       │   ├── BraTS-GLI-00000-000-t1n.nii.gz       # T1 模态
│       │   ├── BraTS-GLI-00000-000-t1c.nii.gz       # T1c 模态
│       │   ├── BraTS-GLI-00000-000-t2w.nii.gz       # T2 模态
│       │   └── BraTS-GLI-00000-000-t2f.nii.gz       # FLAIR 模态
│       ├── BraTS-GLI-00002-000/
│       └── ...
├── E016_sparsebn_lite_v2_ws075_adamw_lr1e4/         # 实验数据目录
│   ├── model/
│   └── config.json
└── prediction_results/                                # 各实验的预测结果
```

**如果你有 BraTS2023 数据集的 zip 压缩包**，请将其解压到指定位置：

```bash
# Windows（PowerShell）
# 假设 zip 文件在项目根目录下
Expand-Archive -Path "BraTS2023.zip" -DestinationPath "data\extracted\ASNR-MICCAI-BraTS2023-GLI-Challenge-TrainingData" -Force

# Linux / macOS
unzip BraTS2023.zip -d data/extracted/ASNR-MICCAI-BraTS2023-GLI-Challenge-TrainingData/
```

> ⚠️ **注意**：解压后的目录层级应为 `data/extracted/ASNR-MICCAI-BraTS2023-GLI-Challenge-TrainingData/BraTS-GLI-xxxxx-xxx/`，请确保没有多余的嵌套层级。

### 4.3 安装后端依赖

```bash
# 进入后端目录
cd backend

# （推荐）创建并激活虚拟环境
# Windows:
python -m venv venv
venv\Scripts\activate
# Linux/macOS:
# python3 -m venv venv
# source venv/bin/activate

# 安装 Python 依赖
pip install -r requirements.txt

# 返回项目根目录
cd ..
```

### 4.4 配置环境变量（可选）

```bash
# 进入后端目录
cd backend

# 复制环境变量模板
copy .env.example .env        # Windows
# cp .env.example .env        # Linux/macOS

# 根据需要编辑 .env 文件（大多数情况下默认值即可）
cd ..
```

### 4.5 初始化数据库

```bash
# 在项目根目录下执行（注意：不是 backend/ 目录）
python scripts/seed_database.py
```

> 该脚本会创建 `backend/data/visualization.db` 数据库文件，并导入实验元数据。
> 如果看到 "Database initialized successfully" 类似的提示，说明初始化成功。

### 4.6 启动后端服务

```bash
# 进入后端目录
cd backend

# 启动开发服务器（支持热重载）
python main.py
# 或：uvicorn main:app --reload --host 0.0.0.0 --port 8200
```

启动成功后，你会看到类似输出：

```
INFO:     Uvicorn running on http://0.0.0.0:8200 (Press CTRL+C to quit)
INFO:     Started reloader, pid: xxxxx
```

> 💡 后端 API 文档可访问：http://localhost:8200/docs
>
> ⚠️ 后端端口固定为 **8200**：8001 留给 BGE-M3 Embedding 服务的 SSH 隧道映射；8000 为历史 LLM 服务端口，现已停用。两者均不可被后端占用。

**保持此终端窗口打开**，新开一个终端继续下一步。

### 4.7 启动前端

```bash
# 进入前端目录
cd frontend

# 安装前端依赖
npm install

# 启动开发服务器
npm run dev
```

启动成功后会看到：

```
  VITE v8.x.x  ready in xxx ms
  ➜  Local:   http://localhost:5173/
```

### 4.8 打开浏览器访问

在浏览器中打开 **http://localhost:5173** ，即可看到可视化系统首页 🎉

---

## 5. 功能使用指南

### 5.1 实验对比总览

进入首页后，你可以看到所有实验（E001–E016）的指标对比：

- **表格视图**：展示每个实验的 Dice Score、HD95、WT/TC/ET 等细分指标
- **图表视图**：以柱状图 / 折线图直观对比各实验表现
- 支持按指标排序，快速找到最优实验

### 5.2 病例切片浏览

1. 在导航栏选择「病例浏览」
2. 从下拉列表中选择一个病例（如 `BraTS-GLI-00000-000`）
3. 系统会加载该病例的 MRI 切片数据
4. 使用滑块或左右箭头逐切片浏览

### 5.3 切片可视化与标签叠加

在病例浏览页面中：

- **切换切面**：在 Axial（轴状面）、Coronal（冠状面）、Sagittal（矢状面）之间切换
- **调整切片索引**：拖动滑块或输入数值跳转到指定切片
- **叠加真实标签**：勾选「显示真实标签」复选框，系统会将 Ground Truth 标签以半透明彩色叠加在影像上
  - 不同标签值对应不同颜色（如 WT=红色、TC=绿色、ET=蓝色）
- **调整透明度**：通过滑块调整标签叠加的透明度

### 5.4 样例测试（在线推理）

1. 在导航栏选择「样例测试」
2. 点击上传区域，选择一个 `.nii.gz` 格式的 MRI 文件
3. 点击「开始推理」按钮，等待后端处理
4. 推理完成后，系统会展示预测结果的切片可视化
5. 可以同时查看原始影像和预测标签的叠加效果

> ⏱️ 推理时间取决于文件大小和服务器性能，通常需要几秒到几十秒。

### 5.5 3D 肿瘤表面（全屏与性能）

「三维切片浏览」与「在线推理」页勾选 **肿瘤 3D** 后，会加载真实 3D 表面网格（颅骨、脑组织、WT/TC/ET 肿瘤分区）：

- **区域控制**：右上角面板可逐区显隐与调整透明度（脑外壳可切「实体 / 透视」）；支持 MRI 参考面、沿参考面剖开与拖拽彩色平面剖切，并与三视图滑块双向联动。
- **全屏查看**：右侧控制面板底部的 **「全屏」** 按钮（或直接按 Esc 退出）将 3D 画面铺满屏幕，便于观察肿瘤与颅骨的空间关系。
- **网格精度**：左上角信息条「降采样×2」可点击在 **标准 ×2（默认，流畅）** 与 **精细 ×1（更细腻，较吃显卡）** 间切换。
- **渲染策略**：按需渲染（相机/参数变化时才画一帧），静止时 GPU 空闲；3D 面板滚出视野或页面切到后台时自动暂停。

### 5.6 湖小医 · AI 智能助手

页面右下角常驻 **湖小医** 卡通助手（湖北医药学院 VI 官方吉祥物，面板内可切换 **男生版 / 女生版**）：

- **实验数据问答**：自动读取平台 E001–E016 实验库，可连续追问、对比差值（如“E016 相比 E001 提升了多少？”），多组数据用 Markdown 表格展示。
- **切片解读**：三视图任一「AI 解读」按钮、在线推理页的「✨ AI 解读当前切片」会打开同一助手面板，顶部显示切片缩略图与翻页器，解读在同一会话中流式输出并可继续追问。
- **回复朗读**：输入栏「朗读」按钮调用 TTS 播放最新回复。
- **界面提示**：面板底部固定显示“科研辅助，非诊断依据”。

> 说明：AI 对话能力依赖 `backend/.env` 中的云端 API Key（见 [6.3 AI 能力配置](#63-ai-能力配置可选)），未配置 Key 时 AI 功能会明确提示不可用，不影响其余模块。

### 5.7 语音输入

在 AI 助手输入框点击 **麦克风按钮**：

1. 首次使用需允许浏览器访问麦克风（请使用 Chrome / Edge，并通过 `http://localhost:5173` 等安全上下文访问）；
2. 开始说话后识别文字会**实时逐字填入输入框**（16kHz 流式 ASR），说完再点一次麦克风结束；
3. 识别结果会保留在输入框中，可先修改错别字再发送，**文字输入方式始终可用**。

### 6.1 环境变量文件

后端使用 `.env` 文件管理配置。复制模板并根据需要修改：

```bash
cd backend
copy .env.example .env        # Windows
cp .env.example .env          # Linux/macOS
```

### 6.2 主要配置项

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `DATA_DIR` | 后端数据目录（数据库、预测结果等） | `backend/data/` |
| `CONTEXT_DIR` | 上下文目录（实验配置、labelmap 元信息） | `context/` |
| `GROUND_TRUTH_DIR` | 真实标签数据目录（BraTS2023 原始训练数据） | `data/extracted/...` |
| `PREDICTION_RESULTS_DIR` | 预测结果目录（各实验的 per-case 预测 labelmap） | `data/prediction_results/` |
| `TEMP_PREDICTIONS_DIR` | 临时预测文件目录（用户上传推理的临时存放） | `backend/data/temp_predictions/` |
| `DATABASE_URL` | 数据库连接 URL | `sqlite:///./data/visualization.db` |

> 💡 大多数情况下，使用默认值即可正常运行。只有当你的数据存放在非标准路径时才需要修改。

### 6.3 AI 能力配置（可选）

AI 对话、切片解读、语音输入与朗读依赖云端 OpenAI 兼容接口，配置全部位于 `backend/.env`（**不要提交到仓库**）：

| 配置项 | 说明 |
|--------|------|
| `LLM_BASE_URL` | LLM 的 OpenAI 兼容端点（默认阿里云百炼兼容模式地址） |
| `LLM_MODEL` | 模型名（默认 `qwen4-35b-a3b`） |
| `LLM_ENABLE_THINKING` | 是否启用思考模式（更慢、更耗 token） |
| `AI_API_KEY` | **模型服务 API Key（密钥）**，仅填写在本地 `.env`，`.env.example` 留空 |
| `AI_TIMEOUT` | 模型请求超时（秒） |
| `TTS_BASE_WS_URL` / `TTS_MODEL` / `TTS_VOICE` | 语音合成 WebSocket 端点、模型（`qwen-audio-3.1-tts-flash`）与音色 |
| `ASR_URL` / `ASR_MODEL` / `ASR_STREAM_MODEL` | 语音识别端点、离线模型（`qwen-audio-3.1-asr-flash`）与流式模型（`qwen-audio-3.0-asr-flash-streaming`） |
| `EMBEDDING_BASE_URL` | BGE-M3 Embedding 服务地址（默认本机 8001，经 SSH 隧道） |

配置步骤：

```bash
cd backend
copy .env.example .env   # Windows；Linux/macOS 用 cp
# 编辑 .env，把 AI_API_KEY= 后面填上你的 Key
```

> 🔐 Key 只会由后端读取并随请求发往模型服务，**不会出现在前端代码与响应中**。如果 Key 曾被粘贴到聊天记录、截图或提交历史里，请立即到控制台**轮换/吊销**，再更新 `.env`。

### 6.4 数据形态与使用边界

- 平台影像为 **BraTS2023 已预处理研究队列 NIfTI**（多中心常规临床采集，经去标识化、配准、去颅骨、1 mm³ 重采样），**不接入医院 PACS 原始 DICOM**；
- 在线推理上传接口接收 `.nii.gz / .npz`，演示病例为预计算研究结果；
- AI 解读与助手输出均属**科研辅助**，不能作为临床诊断依据；界面已固定标注“科研辅助，非诊断依据”与“已预处理研究队列”口径。

---

## 7. Docker 部署

如果你希望使用 Docker 一键部署，请按以下步骤操作：

### 7.1 前置要求

- 已安装 [Docker](https://docs.docker.com/get-docker/) 和 [Docker Compose](https://docs.docker.com/compose/install/)

### 7.2 启动服务

```bash
# 进入 docker 目录
cd docker

# 构建并启动所有服务（后台运行）
docker-compose up -d
```

### 7.3 访问服务

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端页面 | http://localhost | Nginx 托管的前端应用 |
| 后端 API | http://localhost:8200 | FastAPI 后端服务 |
| API 文档 | http://localhost:8200/docs | Swagger 交互式文档 |

### 7.4 停止服务

```bash
cd docker
docker-compose down
```

> 💡 首次启动时 Docker 需要构建镜像，可能需要几分钟时间。后续启动会快很多。

---

## 8. 常见问题排查

### 8.1 后端启动失败

**现象**：运行 `uvicorn` 后报错退出

**排查步骤**：

```bash
# 1. 检查端口是否被占用（后端端口固定为 8200）
netstat -ano | findstr :8200    # Windows
# lsof -i :8200                 # Linux/macOS

# 2. 检查依赖是否安装完整
pip install -r requirements.txt

# 3. 检查数据库是否已初始化
python scripts/seed_database.py
```

**常见原因**：
- 端口 8200 被占用 → 结束占用进程，或临时改用其他端口（如 `uvicorn main:app --port 8202`，同时修改前端代理目标）；**不要**使用 8000/8001（分别留给已停用的 LLM 端口与 BGE-M3 隧道）
- 缺少 Python 依赖 → 重新执行 `pip install -r requirements.txt`
- 数据库未初始化 → 执行 `python scripts/seed_database.py`
- AI 功能报错 `AiUpstreamError` / 401 / 403 → 检查 `backend/.env` 的 `AI_API_KEY` 是否有效、额度是否充足、`LLM_BASE_URL` 是否可访问

### 8.2 前端页面空白

**现象**：浏览器打开 http://localhost:5173 显示空白页

**排查步骤**：

1. 打开浏览器开发者工具（F12），查看 Console 是否有报错
2. 确认后端服务正在运行（前端需要调用后端 API）
3. 检查 `npm install` 是否成功完成

```bash
# 重新安装依赖
rm -rf node_modules
npm install
```

### 8.3 切片数据加载失败

**现象**：选择病例后切片区域显示加载失败或空白

**排查步骤**：

1. 确认 `data/extracted/` 目录下存在 BraTS2023 数据文件
2. 检查 `.env` 中 `GROUND_TRUTH_DIR` 路径是否正确
3. 确认 NIfTI 文件（`.nii.gz`）格式正确且未损坏

### 8.4 真实标签不显示

**现象**：勾选「显示真实标签」后没有反应

**排查步骤**：

1. 确认对应病例的 `-seg.nii.gz` 文件存在于数据目录中
2. 检查后端日志是否有报错信息
3. 确认 `GROUND_TRUTH_DIR` 配置指向正确的目录

### 8.5 演示模式返回空结果

**现象**：实验对比页面没有数据显示

**排查步骤**：

1. 确认数据库已初始化：`python scripts/seed_database.py`
2. 检查 `context/` 目录下是否存在实验配置文件
3. 检查 `data/prediction_results/` 目录下是否有预测结果文件

---

## 9. 开发说明

### 9.1 后端 API 文档

后端启动后，访问自动生成的 Swagger 文档：

- **Swagger UI**：http://localhost:8200/docs
- **ReDoc**：http://localhost:8200/redoc

在文档页面中可以直接测试各个 API 接口。

### 9.2 前端热重载

前端开发服务器支持热重载（Hot Module Replacement），修改代码后浏览器会自动刷新，无需手动重启。

```bash
cd frontend
npm run dev
```

### 9.3 构建生产版本

```bash
# 前端构建
cd frontend
npm run build
# 构建产物输出到 dist/ 目录

# 后端无需构建，直接运行即可
```

### 9.4 项目测试

```bash
# 运行 API 测试脚本
python scripts/test_api.py
```

### 9.5 前端质量门禁

```bash
cd frontend
npm run build     # = vue-tsc -b && vite build，类型检查不通过视为失败
```

---

## 10. 安全与隐私

### 10.1 密钥与本地敏感文件（不入库）

以下内容已写入 `.gitignore`，**切勿强制提交**：

| 路径 | 内容 | 说明 |
|------|------|------|
| `backend/.env` | 云端模型 API Key、端点等环境变量 | 唯一允许保存真实 Key 的位置；模板见 `backend/.env.example`（Key 留空） |
| `Agent/API_KEY.md`、`Agent/test.jpg` | HPC 隧道 Key、测试图片 | 仅本地参考 |
| `qwen3-VL-32B.txt` | HPC 集群地址/账号/隧道笔记 | 含集群信息，已停止跟踪，本地保留 |
| `data/`、`context/`、`backend/data/*.db` | 数据集、数据库、预测与缓存 | 体积大或含研究数据，不入库 |
| `_diag_*.py`、`node-v*.tar.*`、`*.pdf`（根目录参考论文） | 临时诊断脚本与下载物 | 不入库 |
| `.workbuddy/` | 本地工作记录 | 不入库 |

### 10.2 提交前自检清单

```bash
# 1. 确认待提交清单中没有 .env / 密钥文件
git status --short
# 2. 扫描暂存区是否含明文 Key（应无输出）
git diff --cached | grep -nE "sk-ws-|sk-[A-Za-z0-9]{16,}|DASHSCOPE_API_KEY=.*[A-Za-z0-9]"
# 3. 确认 .env 被忽略
git check-ignore -v backend/.env
```

### 10.3 若密钥疑似泄漏

1. **先轮换**：到云控制台吊销/重建 API Key（这是唯一彻底有效的操作）；
2. 更新本地 `backend/.env` 的 `AI_API_KEY` 并重启后端，无需改代码；
3. 若已进入 git 历史：普通 commit 无法清除历史记录，需要评估后用专用工具改写历史并通知协作者（谨慎操作）；本项目已将 `qwen3-VL-32B.txt` 移出跟踪，如历史中仍含集群地址/账号，建议一并评估清理。

### 10.4 研究数据与临床边界

- 平台仅演示 **已预处理研究队列（BraTS2023）**，不含真实患者原始 DICOM 与可识别信息；
- 上传推理的临时文件写入 `TEMP_PREDICTION_DIR`；如需对外部署，请补最小鉴权、审计日志、临时文件过期清理，并保持“科研辅助，非诊断依据”的显著声明（详见 `项目复盘报告.md` 第十一～十四章）。

---

> 📝 如有其他问题，欢迎提 Issue 交流！
