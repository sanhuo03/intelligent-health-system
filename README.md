# 面向电子病历的医疗科普合规 RAG 问答系统

> 基于 LangChain + RAG + DeepSeek 构建的医疗科普智能问答平台，具备合规拦截、知识库管理、多角色用户系统与管理统计仪表盘。

---

## 项目简介

本系统是一个医疗科普领域的智能问答平台，通过 RAG（检索增强生成）技术，将权威医疗知识库与大语言模型结合，为用户提供准确、可溯源的医学科普信息。系统内置合规守卫，自动拦截诊断/处方类敏感问题，确保回答内容合法合规。

**核心特性：**
- 基于向量检索的知识库问答（华佗数据集，5万+医疗语料）
- "小护"护士风格 AI 助手，提供温暖亲切的对话体验
- 四种专属问答模式：综合问答 / 常见病科普 / 慢性病管理 / 急救知识
- 输入/输出双层合规守卫，自动拦截危险诊疗建议
- JWT 多角色鉴权（普通用户 / 管理员）
- 流式输出对话界面，支持打字机效果
- 管理员仪表盘：实时统计指标卡片 + 近14天问答趋势折线图

---

## 系统架构

```
┌─────────────────────────── 用户浏览器 ───────────────────────────┐
│  Chainlit 对话界面（:8080）      /admin 管理后台（:8000）         │
└──────────────────────────────┬───────────────────────────────────┘
                               │ HTTP / SSE
┌──────────────────────────────▼───────────────────────────────────┐
│                    FastAPI 后端（:8000）                           │
│  输入合规检查 → 向量检索 → 分数排序 → DeepSeek生成 → 输出守卫    │
│  JWT 鉴权  │  用户管理 API  │  知识库管理 API  │  日志 API        │
└───┬─────────────────────────────────────────────┬────────────────┘
    │                                             │
    ▼                                             ▼
Qdrant 向量数据库                          SQLite 数据库
（存文档向量，供检索）               （用户/问答日志/拦截记录/文档元数据）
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
- 独立注册页（http://localhost:8000/register），登录页底部提供入口链接
- 四种专属问答模式，左上角一键切换：
  - 🩺 综合问答：日常健康咨询起点
  - 🏥 常见病科普：了解疾病症状与预防
  - 💊 慢性病管理：糖尿病、高血压等日常管理
  - 🚑 急救知识：紧急情况处理步骤
- 每种模式预设热门问题，点击直接提问
- 合规问题友好提示（如"帮我开药"会被拦截）
- 支持上传 PDF/Word/TXT 文件作为补充参考资料

### 管理后台（:8000/admin）
- **统计仪表盘**：总用户数、问答量、合规拦截率、平均响应时间四项指标卡片，近14天问答/拦截趋势折线图
- 用户管理：查看/停用用户账号
- 问答日志：查看所有历史问答记录
- 合规拦截记录：查看被拦截的问题及原因
- 文档管理：上传知识库文档（PDF/Word/Excel/PPT/TXT 等8种格式），异步自动向量化

### 合规设计
**输入守卫**（到达LLM之前）：拦截含"帮我开药"、"我得了什么病"、"剂量多少"等诊疗类词汇，返回友好提示并记录日志。

**输出守卫**（LLM生成后）：强制追加免责声明：
> ⚠️ 以上内容仅供医学科普参考，不构成诊断、治疗或用药建议。具体医疗问题请咨询执业医生或前往正规医疗机构就诊。

---

## 项目结构

```
healthy/
├── backend/                    # FastAPI 后端
│   ├── main.py                 # 应用入口
│   ├── config.py               # 配置（API Keys、数据库URL等）
│   ├── auth.py                 # JWT 鉴权工具
│   ├── models/                 # SQLAlchemy 数据模型
│   ├── routers/                # API 路由
│   │   ├── auth.py             # 注册/登录
│   │   ├── rag.py              # 问答接口（同步+流式）
│   │   ├── admin.py            # 管理员接口
│   │   └── knowledge.py        # 文档上传接口
│   ├── rag/                    # RAG 核心引擎
│   │   ├── chain.py            # LCEL 主链
│   │   ├── retriever.py        # 向量检索
│   │   ├── guardrails.py       # 合规守卫
│   │   └── prompts.py          # 系统提示词
│   └── ingestion/              # 知识库构建
│       ├── loader.py           # 多格式文档加载
│       ├── chunker.py          # 文本分块
│       ├── embedder.py         # 向量化 + 写入Qdrant
│       └── build_index.py      # CLI 构建入口
├── frontend/
│   ├── app.py                  # Chainlit 对话界面主逻辑
│   ├── data_layer.py           # 自定义 SQLite 数据层（对话历史持久化）
│   └── public/
│       ├── theme.js            # 深浅色主题切换、登录页定制
│       └── assets/             # 背景图、图标等静态资源
├── evaluation/
│   ├── test_dataset.json       # 评测问题集
│   └── evaluate.py             # RAGAS 评估脚本
├── docker-compose.yml          # 一键启动
├── requirements.txt
└── .env.example                # 环境变量模板
```

---

## 快速开始

### 前置要求
- Python 3.11+
- Docker Desktop（用于运行 Qdrant）
- 阿里云百炼平台 API Key（DashScope）
- DeepSeek API Key

### 1. 克隆并安装依赖

```bash
git clone https://github.com/sanhuo03/intelligent-health-system.git
cd intelligent-health-system

python -m venv healthy
healthy\Scripts\activate      # Windows
# source healthy/bin/activate  # macOS/Linux

pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，填入你的 API Key：

```env
DASHSCOPE_API_KEY=sk-你的百炼API密钥
DEEPSEEK_API_KEY=sk-你的DeepSeek密钥
SECRET_KEY=随机字符串（用于JWT签名）
DATABASE_URL=sqlite:///./healthy.db
QDRANT_URL=http://localhost:6333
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
from backend.models import User
from backend.auth import hash_password
db = SessionLocal()
db.add(User(username='admin', email='admin@example.com',
            hashed_password=hash_password('your_password'),
            role='admin', is_active=True))
db.commit(); db.close()
print('管理员创建成功')
"
```

### 5. 构建知识库（可选，使用示例数据快速体验）

```bash
python -c "
import sys; sys.path.insert(0, '.')
from dotenv import load_dotenv; load_dotenv()
from backend.ingestion.loader import load_huatuo_jsonl
from backend.ingestion.chunker import split_documents
from backend.ingestion.embedder import embed_and_store
docs = load_huatuo_jsonl('data/sample/medical_sample.jsonl')
embed_and_store(split_documents(docs), 'huatuo')
print('知识库构建完成')
"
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

## API 接口

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/auth/register` | 用户注册 |
| POST | `/api/auth/login` | 用户登录，返回 JWT Token |
| GET | `/api/auth/me` | 获取当前用户信息 |
| POST | `/api/rag/query` | 医疗科普问答（同步） |
| POST | `/api/rag/stream` | 医疗科普问答（流式SSE） |
| POST | `/api/knowledge/upload` | 上传知识库文档（管理员） |
| GET | `/api/admin/stats` | 系统统计数据（管理员） |
| GET | `/api/admin/users` | 用户列表（管理员） |
| GET | `/api/admin/compliance-logs` | 合规拦截记录（管理员） |

---

## 支持的文档格式

上传知识库文档时，系统支持以下格式自动解析：

| 格式 | 扩展名 |
|------|--------|
| PDF | `.pdf` |
| Word | `.docx` / `.doc` |
| Excel | `.xlsx` / `.xls` |
| PowerPoint | `.pptx` |
| 文本/Markdown | `.txt` / `.md` |
| CSV | `.csv` |
| JSON/JSONL | `.json` / `.jsonl` |
| HTML | `.html` |

---

## Docker 部署

```bash
docker compose up -d
```

服务启动后访问：http://localhost:8080

---

## 评估

使用 RAGAS 框架自动评估 RAG 质量（需先构建知识库）：

```bash
python evaluation/evaluate.py
```

实测指标（华佗数据集，5万+语料，DashScope qwen-plus 评委）：

| 指标 | 分值 | 说明 |
|------|------|------|
| `answer_relevancy` | 0.93 | 回答与问题的相关程度 |
| `faithfulness` | 0.78 | 回答对检索文档的忠实程度 |

---

## 压力测试

使用 Locust 对后端接口进行并发压测：

```bash
pip install locust
locust -f locustfile.py --host=http://localhost:8000
# 浏览器打开 http://localhost:8089 配置并发数
```

实测结果（100并发用户，60秒）：

| 接口 | 请求数 | 失败率 | 平均响应 |
|------|--------|--------|---------|
| POST /api/auth/login | 81 | **0%** | 7.2s |
| GET /api/admin/stats | 40 | **0%** | 4.8s |
| GET /api/auth/me | 8 | **0%** | 2.7s |
| POST /api/rag/stream | 15 | **0%** | 268ms |

系统在100并发下保持稳定，无请求失败。登录接口在高并发下响应较慢（SQLite单文件并发写入限制），生产环境建议替换为 PostgreSQL。

---

## 注意事项

- `.env` 文件包含 API Key，**不要提交到 git**（已在 `.gitignore` 中排除）
- 本系统仅提供医学**科普**信息，不构成诊断或治疗建议
- 生产部署时请更换 `SECRET_KEY` 为足够随机的字符串

---

## License

MIT
