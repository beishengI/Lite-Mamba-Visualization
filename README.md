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

---

## 1. 项目简介

本平台是一个面向论文实验结果的**交互式可视化系统**，用于展示和对比 Lite-Mamba 及多种基线模型在 BraTS2023 脑肿瘤分割任务上的实验结果，并提供在线推理与多格式报告导出能力。

### 核心功能

| 功能模块 | 说明 |
|---------|------|
| 📊 实验对比总览 | 以表格和图表形式对比 E001–E016 各项实验的 Dice、HD95、复杂度、推理效率等指标 |
| 🧠 病例切片浏览 | 选择任意病例，三视图（轴/冠/矢）逐切片浏览 MRI 影像 |
| 🎨 真实标签叠加 | 在切片上叠加 Ground Truth 与预测标签，支持透明度与模态切换 |
| 🧪 在线推理 | 上传 `.nii.gz / .npz` 文件，调用训练好的 Lite-Mamba 模型完成在线分割推理，三视图查看结果与体积统计 |
| 📤 报告导出 | 所选实验一键导出 CSV / LaTeX / Markdown / PDF 多种格式 |
| ⭐ 实验收藏与筛选 | 支持按分组筛选、关键字搜索（自动建议）、收藏标记 |

### 技术栈

- **后端**：FastAPI · SQLite · SQLAlchemy · NumPy · nibabel · ReportLab · WeasyPrint
- **前端**：Vue 3 · TypeScript · Vite · Element Plus · ECharts · Pinia · Vue Router
- **部署**：Docker · Nginx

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
│   │   ├── api/        # 接口请求封装
│   │   ├── components/ # 公共组件
│   │   ├── router/     # 路由配置
│   │   ├── stores/     # Pinia 状态管理
│   │   └── views/      # 页面视图
│   ├── package.json
│   └── vite.config.ts
├── data/               # 实验数据（BraTS2023 数据集、预测结果）
├── context/            # 实验配置、数据划分、labelmap 元信息
├── docker/             # Docker 部署配置
├── scripts/            # 数据库初始化脚本、API 测试脚本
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
> ⚠️ 后端端口固定为 **8200**：8000/8001 留给 Qwen3-VL / BGE-M3 模型服务的 SSH 隧道映射，不可占用。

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

---

## 6. 配置说明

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
# 1. 检查端口是否被占用
netstat -ano | findstr :8000    # Windows
# lsof -i :8000                 # Linux/macOS

# 2. 检查依赖是否安装完整
pip install -r requirements.txt

# 3. 检查数据库是否已初始化
python scripts/seed_database.py
```

**常见原因**：
- 端口 8000 被占用 → 换一个端口：`uvicorn main:app --port 8001`
- 缺少 Python 依赖 → 重新执行 `pip install -r requirements.txt`
- 数据库未初始化 → 执行 `python scripts/seed_database.py`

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

---

> 📝 如有其他问题，欢迎提 Issue 交流！
