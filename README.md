# AI 电商图片处理 SaaS 平台

一个可扩展的全栈项目骨架：

- 前端：Next.js + TailwindCSS + TypeScript
- 后端：FastAPI + SQLAlchemy + Celery + Redis
- AI 处理：OpenCV 检测、SAM2 分割接口、Rembg 抠图、RealESRGAN 4x 超分、1000x1000 自动补边
- 商业化：JWT 登录、积分系统、Stripe 支付、批量任务、ZIP 下载

## 目录结构

```text
.
├─ backend/
│  ├─ app/
│  │  ├─ api/v1/
│  │  ├─ core/
│  │  ├─ db/
│  │  ├─ models/
│  │  ├─ schemas/
│  │  ├─ services/
│  │  │  └─ ai/
│  │  ├─ utils/
│  │  ├─ worker/
│  │  └─ main.py
│  ├─ Dockerfile
│  └─ requirements.txt
├─ frontend/
│  ├─ components/
│  ├─ lib/
│  ├─ pages/
│  ├─ styles/
│  ├─ Dockerfile
│  └─ package.json
├─ docker-compose.yml
└─ .env.example
```

## 启动

```bash
cp .env.example .env
docker-compose up --build
```

服务：

- 前端：http://localhost:3000
- 后端文档：http://localhost:8000/docs

## GPU 说明

当前代码支持：

- worker 与后端拆分，方便单独给推理容器挂 GPU
- RealESRGAN 通过外部命令调用，可切换为 CUDA 版本
- SAM2 与 ComfyUI 走 HTTP API，可部署为独立 GPU 服务

生产环境建议：

- 将 `worker` 部署到有 GPU 的机器
- 使用 `--gpus all` 启动 worker 容器
- 将 SAM2 / ComfyUI 作为独立推理服务横向扩容

## 当前实现范围

- 已完成项目核心代码与模块化目录
- OpenCV 商品检测、Rembg 抠图、补边、ZIP 打包可直接运行
- SAM2 / RealESRGAN / ComfyUI 为可接入适配层，已预留接口与回退逻辑
- 未来 AI 模特图功能可复用 `backend/app/services/ai/comfy_client.py`
