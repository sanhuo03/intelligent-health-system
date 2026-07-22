# 面向电子病历的医疗科普合规 RAG 问答系统

> 基于 LangChain + RAG + DeepSeek 构建的医疗科普智能问答平台，具备双层合规守卫、知识库管理、多角色鉴权与管理统计仪表盘。

---

## 目录

- [项目简介](#项目简介)
- [系统架构](#系统架构)
- [技术栈](#技术栈)
- [功能模块](#功能模块)
- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [Docker 部署](#docker-部署)
- [API 接口](#api-接口)
- [RAG 质量评估](#rag-质量评估)
- [压力测试](#压力测试)
- [安全设计](#安全设计)
- [注意事项](#注意事项)

---

## 项目简介

本系统是面向医疗科普场景的智能问答平台，通过 RAG（检索增强生成）将华佗医学语料库（5万+条目）与 DeepSeek 大语言模型结合，为用户提供可溯源的医学科普信息。系统以"小护"护士角色为核心，提供温暖亲切的对话体验，并内置双层合规守卫，自动拦截诊疗类敏感问题。

**核心特性：**
- 基于向量检索的知识库问答（华佗数据集，5万+医疗语料）
- "小护"护士风格 AI 助手，语气温暖、通俗易懂
- 四种专属问答模式：综合问答 / 常见病科普 / 慢性病管理 / 急救知识
- 输入/输出双层合规守卫，自动拦截危险诊疗建议
- 支持上传 PDF/Word/TXT 文件作为补充参考资料
- JWT 多角色鉴权（普通用户 / 管理员）
- 流式打字机输出，支持实时 SSE 推送
- 管理员仪表盘：4项指标卡片 + 近14天趋势折线图

---

## 系统架构

```
┌─────────────────────────── 用户浏览器 ───────────────────────────┐
│     Chainlit 对话界面（:8080）      /admin 管理后台（:8000）      │
└──────────────────────────────┬───────────────────────────────────┘
                               │ HTTP / SSE（JWT 鉴权）
┌──────────────────────────────▼───────────────────────────────────┐
│                      FastAPI 后端（:8000）                        │
│                                                                   │
│   ┌─────────────┐   ┌──────────────┐   ┌─────────────────────┐  │
│   │  输入合规检查 │→│  向量检索+重排 │→│  DeepSeek LLM 生成  │  │
│   └─────────────┘   └──────────────┘   └──────────┬──────────┘  │
│                                                    ↓             │
│                                             输出守卫（免责声明）  │
│                                                                   │
│   JWT 鉴权  │  用户管理  │  知识库上传  │  合规日志  │  统计 API  │
└───┬──────────────────────────────────────────────┬───────────────┘
    │                                              │
    ▼                                              ▼
Qdrant 向量数据库                          SQLite 业务数据库
（文档向量，供 RAG 检索）         （用户/问答日志/拦截记录/文档元数据）
```

---

## 技术栈

| 技术 | 版本 | 职责 |
|------|------|------|
| **FastAPI** | 0.115 | HTTP API 服务、路由、中间件 |
| **LangChain** | 0.3 | RAG 流水线编排（LCEL） |
| **DeepSeek-Chat** | - | 核心 LLM，基于检索内容生成回答 |
| **DashScope Embedding** | text-embedding-v4 | 文档/问题向量化（1024维） |
| **Qdrant** | 1.12 | 向量数据库，存储文档向量 |
| **SQLAlchemy + SQLite** | 2.0 | ORM，存储用户/日志/文档元数据 |
| **SQLAdmin** | 0.20 | 管理后台，挂载于 `/admin` |
| **Chainlit** | 2.3 | 用户端流式对话界面 |
| **JWT (python-jose)** | - | 用户身份鉴权，区分普通用户/管理员 |
| **Docker Compose** | - | 一键编排 Qdrant + 后端 + 前端 |

---

## 功能模块

### 用户端（:8080）

- Chainlit 原生登录页，接入后端 JWT 鉴权，登录状态随历史对话持久化
- 独立注册页，登录页底部提供跳转链接
- 四种专属问答模式，左上角一键切换：

  | 模式 | 图标 | 适合场景 |
  |------|------|---------|
  | 综合问答 | 🩺 | 日常健康咨询，不确定选哪个时的起点 |
  | 常见病科普 | 🏥 | 了解疾病症状、预防与治疗 |
  | 慢性病管理 | 💊 | 糖尿病、高血压等日常管理指导 |
  | 急救知识 | 🚑 | 遇到紧急情况的快速处理步骤 |

- 每种模式预设4个热门问题，点击直接提问
- 支持上传 PDF/Word/TXT 等文件，内容作为补充上下文影响 RAG 回答
- 合规问题友好拦截（如"帮我开药"会被拒绝并提示就医）

### 管理后台（:8000/admin）

- **统计仪表盘**（首页）：
  - 总用户数、累计问答量、合规拦截率、平均响应时间四项指标卡片
  - 近14天问答量 + 拦截量趋势双折线图（Chart.js 本地渲染，不依赖网络）
- **用户管理**：查看所有用户，支持停用账号
- **问答日志**：查看全部历史问答记录与响应时间
- **合规拦截记录**：查看被拦截的问题及拦截原因
- **文档管理**：上传知识库文档，后台异步向量化写入 Qdrant

### 合规设计

**输入守卫**（到达 LLM 之前）：
关键词匹配拦截"帮我开药"、"我得了什么病"、"剂量多少"等诊疗类词汇，返回友好提示并写入合规日志。

**输出守卫**（LLM 生成后）：
强制在每条回答结尾追加免责声明：
> ⚠️ 以上内容仅供医学科普参考，不构成诊断、治疗或用药建议。具体医疗问题请咨询执业医生或前往正规医疗机构就诊。

---

## 项目结构

```
intelligent-health-system/
├── backend/                        # FastAPI 后端
│   ├── main.py                     # 应用入口，注册路由和中间件
│   ├── config.py                   # 配置项（API Keys、数据库 URL、JWT 参数）
│   ├── auth.py                     # JWT 鉴权工具（签发/验证/权限检查）
│   ├── database.py                 # SQLAlchemy 引擎与会话工厂
│   ├── models/                     # 数据模型（User/QALog/ComplianceLog/Document）
│   ├── schemas/                    # Pydantic 请求/响应 Schema
│   ├── routers/                    # API 路由
│   │   ├── auth.py                 # 注册 / 登录
│   │   ├── rag.py                  # 问答接口（同步 + 流式 SSE）
│   │   ├── admin.py                # 管理员数据接口
│   │   └── knowledge.py            # 文档上传接口（含路径安全校验）
│   ├── rag/                        # RAG 核心引擎
│   │   ├── chain.py                # LCEL 主链（同步 + 流式）
│   │   ├── retriever.py            # 向量检索 + 混合检索
│   │   ├── reranker.py             # 结果重排序
│   │   ├── guardrails.py           # 双层合规守卫
│   │   └── prompts.py              # "小护"系统提示词
│   ├── admin_panel/                # SQLAdmin 管理后台
│   │   ├── views.py                # 仪表盘视图 + JWT 鉴权后端
│   │   └── stats.py                # 统计查询逻辑
│   ├── ingestion/                  # 知识库构建工具
│   │   ├── loader.py               # 多格式文档加载
│   │   ├── chunker.py              # 文本分块
│   │   ├── embedder.py             # 向量化 + 写入 Qdrant
│   │   └── build_index.py          # CLI 构建入口
│   ├── static/                     # 注册页等静态文件
│   └── Dockerfile
├── frontend/                       # Chainlit 前端
│   ├── app.py                      # 对话主逻辑（模式切换/文件上传/流式问答）
│   ├── data_layer.py               # 自定义 SQLite 数据层（对话历史持久化）
│   ├── requirements.txt            # 前端独立依赖
│   ├── public/
│   │   ├── theme.js                # 深浅色主题切换、登录页 UI 定制
│   │   ├── custom.css              # 补充样式
│   │   └── assets/                 # 背景图、图标等静态资源
│   ├── .chainlit/config.toml       # Chainlit 配置（主题/功能开关）
│   ├── chainlit.md                 # 对话说明页内容
│   └── Dockerfile
├── templates/
│   └── sqladmin/dashboard.html    # 管理后台仪表盘模板
├── evaluation/
│   ├── test_dataset.json           # RAGAS 评测问题集
│   ├── evaluate.py                 # RAGAS 评估脚本
│   └── eval_results.csv            # 评估结果数据
├── locustfile.py                   # Locust 压力测试脚本
├── docker-compose.yml              # 一键启动（Qdrant + 后端 + 前端）
├── requirements.txt                # 后端依赖
└── .env.example                    # 环境变量模板
```

---

## 快速开始

### 前置要求

- Python 3.11+
- Docker Desktop（运行 Qdrant 和容器部署）
- 阿里云百炼平台 API Key（DashScope，用于 Embedding）
- DeepSeek API Key

### 1. 克隆并安装依赖

```bash
git clone https://github.com/sanhuo03/intelligent-health-system.git
cd intelligent-health-system

python -m venv healthy
healthy\Scripts\activate      # Windows
# source healthy/bin/activate  # macOS/Linux

pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，填入你的 API Key（SECRET_KEY 必须设置，否则启动报错）：

```env
DASHSCOPE_API_KEY=sk-你的百炼API密钥
DEEPSEEK_API_KEY=sk-你的DeepSeek密钥
SECRET_KEY=使用下面命令生成随机字符串
DATABASE_URL=sqlite:///./healthy.db
QDRANT_URL=http://localhost:6333
```

生成 SECRET_KEY：
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 3. 启动 Qdrant

```bash
docker run -d --name qdrant-healthy -p 6333:6333 \
  -v $(pwd)/qdrant_data:/qdrant/storage qdrant/qdrant
```

### 4. 初始化数据库并创建管理员

```bash
python -c "
import sys; sys.path.insert(0, '.')
from dotenv import load_dotenv; load_dotenv()
from backend.database import init_db; init_db()
from backend.database import SessionLocal
from backend.models.user import User
from backend.auth import hash_password
db = SessionLocal()
db.add(User(username='admin', email='admin@example.com',
            hashed_password=hash_password('your_password'),
            role='admin', is_active=True))
db.commit(); db.close()
print('管理员创建成功')
"
```

### 5. 构建知识库

```bash
# 使用华佗数据集（需提前下载到 data/ 目录）
python -m backend.ingestion.build_index --dataset huatuo
```

### 6. 启动服务

```bash
# 终端1：启动后端
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000

# 终端2：启动前端
cd frontend
chainlit run app.py --host 0.0.0.0 --port 8080
```

访问地址：
- **用户对话界面**：http://localhost:8080
- **管理后台**：http://localhost:8000/admin
- **API 文档**：http://localhost:8000/docs

---

## Docker 部署

**前置：** 确保 `.env` 文件已配置（参考上方步骤2）。

```bash
docker compose up --build
```

首次启动完成后，初始化数据库：

```bash
docker exec healthy-backend python -c "
import sys; sys.path.insert(0, '.')
from dotenv import load_dotenv; load_dotenv()
from backend.database import init_db; init_db()
from backend.database import SessionLocal
from backend.models.user import User
from backend.auth import hash_password
db = SessionLocal()
db.add(User(username='admin', email='admin@example.com',
            hashed_password=hash_password('your_password'),
            role='admin', is_active=True))
db.commit(); db.close()
"
```

服务启动后访问：
- **用户界面**：http://localhost:8080
- **管理后台**：http://localhost:8000/admin

> 容器编排说明：前端等待后端健康检查通过后才启动；Qdrant 数据持久化到 `./qdrant_data`，对话历史持久化到 `./frontend/.chainlit`。

---

## API 接口

| 方法 | 路径 | 权限 | 描述 |
|------|------|------|------|
| POST | `/api/auth/register` | 公开 | 用户注册 |
| POST | `/api/auth/login` | 公开 | 登录，返回 JWT Token |
| GET | `/api/auth/me` | 用户 | 获取当前用户信息 |
| POST | `/api/rag/query` | 用户 | 医疗科普问答（同步） |
| POST | `/api/rag/stream` | 用户 | 医疗科普问答（流式 SSE） |
| POST | `/api/knowledge/upload` | 管理员 | 上传知识库文档 |
| GET | `/api/admin/stats` | 管理员 | 系统统计数据 |
| GET | `/api/admin/users` | 管理员 | 用户列表 |
| GET | `/api/admin/compliance-logs` | 管理员 | 合规拦截记录 |

**支持的上传格式：** `.pdf` `.docx` `.doc` `.txt` `.md` `.csv` `.json` `.jsonl` `.xlsx` `.html` `.pptx`（单文件最大 50MB）

---

## RAG 质量评估

使用 RAGAS 框架评估 RAG 质量：

```bash
python evaluation/evaluate.py
```

实测指标（华佗数据集，DashScope qwen-plus 作为评委 LLM）：

| 指标 | 分值 | 说明 |
|------|------|------|
| `answer_relevancy` | **0.93** | 回答与问题的相关程度 |
| `faithfulness` | **0.78** | 回答对检索文档的忠实程度 |

---

## 压力测试

使用 Locust 对后端接口进行并发压测：

```bash
pip install locust
locust -f locustfile.py --host=http://localhost:8000
# 浏览器打开 http://localhost:8089 设置并发数后启动
```

实测结果（100 并发用户，60 秒，0% 失败率）：

| 接口 | 请求数 | 失败率 | 平均响应时间 |
|------|--------|--------|------------|
| POST `/api/auth/login` | 81 | **0%** | 7.2s |
| GET `/api/admin/stats` | 40 | **0%** | 4.8s |
| GET `/api/auth/me` | 8 | **0%** | 2.7s |
| POST `/api/rag/stream` | 15 | **0%** | 268ms |

系统在100并发下保持稳定，无请求失败。登录接口高并发下响应较慢（SQLite 写入锁限制），生产环境建议替换为 PostgreSQL。

---

## 安全设计

| 类别 | 措施 |
|------|------|
| **JWT 签名密钥** | 启动时检测 `SECRET_KEY`，未配置或使用默认值直接拒绝启动 |
| **管理后台鉴权** | 每次请求解码并验签 JWT，检查 role=admin，过期 token 自动失效 |
| **文件上传安全** | 路径穿越防护（`Path.name` 提取纯文件名）、50MB 大小限制、扩展名白名单 |
| **合规拦截** | 流式接口在 SSE 开始前前置检查，确保违规请求返回 400 并记录日志 |
| **CORS** | 仅允许前端域名跨域，不使用 `allow_origins=["*"]` |

---

## 注意事项

- `.env` 文件含 API Key，**不要提交到 git**（已在 `.gitignore` 中排除）
- 本系统仅提供医学**科普**信息，不构成诊断或治疗建议
- 生产部署前请确认 `SECRET_KEY` 已设置为足够随机的字符串
- 首次 Docker 部署后需手动执行数据库初始化命令创建管理员账号

---

## License

MIT
