import os
import sys
import json
import httpx
import chainlit as cl
from chainlit import data as cl_data
from data_layer import SQLiteDataLayer
from pathlib import Path

# 支持 Docker 环境变量覆盖，本地开发默认 localhost
API_BASE = os.environ.get("API_BASE", "http://localhost:8000")

# L-2 修复：sys.path 修改和 loader 导入移到文件顶层，避免每次请求重复执行
sys.path.insert(0, str(Path(__file__).parent.parent))
try:
    from backend.ingestion.loader import load_file as _load_file
except ImportError:
    _load_file = None

cl_data._data_layer = SQLiteDataLayer()

PROFILES = {
    "综合问答": {
        "icon": "🩺",
        "desc": "不确定选哪个？从这里开始，覆盖所有医疗科普话题",
        "starters": [
            "糖尿病有哪些早期症状？",
            "高血压如何控制饮食？",
            "感冒和流感有什么区别？",
            "遇到有人突然晕倒怎么处理？",
        ],
    },
    "常见病科普": {
        "icon": "🏥",
        "desc": "日常常见疾病的科普知识，适合大众健康咨询",
        "starters": [
            "糖尿病有哪些早期症状？",
            "高血压应该如何控制饮食？",
            "感冒和流感有什么区别？",
            "如何预防心脏病？",
        ],
    },
    "慢性病管理": {
        "icon": "💊",
        "desc": "慢性疾病日常管理、生活方式调整建议",
        "starters": [
            "糖尿病患者每天应该怎么吃？",
            "高血压患者运动有什么注意事项？",
            "慢性肾病患者饮食上需要注意什么？",
            "冠心病患者日常生活中要注意什么？",
        ],
    },
    "急救知识": {
        "icon": "🚑",
        "desc": "常见急症的识别与急救处理方法",
        "starters": [
            "遇到有人突然晕倒怎么处理？",
            "心肌梗死发作有哪些表现？",
            "烫伤后应该怎么紧急处理？",
            "哮喘急性发作时怎么办？",
        ],
    },
}


@cl.password_auth_callback
async def auth_callback(username: str, password: str):
    """通过后端 JWT 接口校验账号密码，登录成功后把 access_token 存进 Chainlit 用户元数据。"""
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{API_BASE}/api/auth/login",
                data={"username": username, "password": password},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
        except httpx.ConnectError:
            return None

    if resp.status_code != 200:
        return None

    data = resp.json()
    return cl.User(
        identifier=username,
        metadata={"token": data["access_token"], "role": data["user"]["role"]},
    )


@cl.set_chat_profiles
async def set_profiles(current_user: cl.User):
    return [
        cl.ChatProfile(
            name=name,
            markdown_description=f"**{info['icon']} {name}**\n\n{info['desc']}",
        )
        for name, info in PROFILES.items()
    ]


def _restore_token():
    user = cl.user_session.get("user")
    cl.user_session.set("token", user.metadata.get("token") if user else None)


async def _send_starters():
    profile = cl.user_session.get("chat_profile") or "综合问答"
    info = PROFILES.get(profile, PROFILES["综合问答"])
    starters = info["starters"]

    actions = [
        cl.Action(name="send_question", payload={"question": q}, label=q)
        for q in starters
    ]

    await cl.Message(
        content=(
            f"### {info['icon']} {profile}模式\n\n"
            f"{info['desc']}\n\n"
            "**💡 热门问题（点击直接提问）：**"
        ),
        author="系统",
        actions=actions,
    ).send()

    if profile == "综合问答":
        await cl.Message(
            content=(
                "📋 **模式说明**\n\n"
                "左上角可切换不同模式，根据需求选择：\n\n"
                "| 模式 | 适合场景 |\n"
                "|------|----------|\n"
                "| 🩺 综合问答 | 不确定选哪个，日常健康咨询 |\n"
                "| 🏥 常见病科普 | 了解某种疾病的症状、预防、治疗 |\n"
                "| 💊 慢性病管理 | 已有慢性病（糖尿病/高血压等），想了解日常管理方法 |\n"
                "| 🚑 急救知识 | 遇到紧急情况，需要了解急救处理步骤 |"
            ),
            author="系统",
        ).send()


@cl.on_chat_start
async def on_chat_start():
    _restore_token()
    await _send_starters()


@cl.on_chat_resume
async def on_chat_resume(thread):
    """恢复历史对话时，重新取回登录令牌，使继续提问依然可用。"""
    _restore_token()


@cl.action_callback("send_question")
async def on_starter_click(action: cl.Action):
    question = action.payload.get("question", "")
    if not question:
        return
    token = cl.user_session.get("token")
    if not token:
        await cl.Message(content="登录状态异常，请刷新页面重新登录。", author="系统").send()
        return
    await cl.Message(content=question, author=cl.user_session.get("user").identifier).send()
    await handle_rag_query(question, token)


@cl.action_callback("feedback")
async def on_feedback(action: cl.Action):
    value = action.payload.get("value", 1)
    step_id = action.payload.get("step_id", "")
    label = "👍 有帮助" if value == 1 else "👎 没帮助"
    await cl.Message(content=f"感谢反馈：{label}", author="系统").send()
    if cl_data._data_layer and step_id:
        from chainlit.types import Feedback
        await cl_data._data_layer.upsert_feedback(
            Feedback(forId=step_id, value=value, comment="")
        )


@cl.on_message
async def on_message(message: cl.Message):
    token = cl.user_session.get("token")
    if not token:
        await cl.Message(content="登录状态异常，请刷新页面重新登录。", author="系统").send()
        return

    # 有附件则提取文本内容
    extra_context = ""
    if message.elements:
        for el in message.elements:
            if hasattr(el, "path") and el.path:
                try:
                    if _load_file is None:
                        raise ImportError("文件解析模块不可用")
                    docs = _load_file(el.path)
                    texts = [d.page_content for d in docs[:10]]
                    extra_context = "\n\n".join(texts)[:3000]
                    await cl.Message(
                        content=f"📄 已读取文件 **{el.name}**，将基于其内容回答。",
                        author="系统",
                    ).send()
                except Exception as e:
                    await cl.Message(content=f"⚠️ 文件解析失败：{e}", author="系统").send()

    await handle_rag_query(message.content.strip(), token, extra_context=extra_context)


async def handle_rag_query(query: str, token: str, extra_context: str = ""):
    """
    向后端 /api/rag/stream 发起 SSE 流式请求，实时将 AI 回答推送到界面。

    参数：
        query: 用户输入的问题
        token: 登录凭证（JWT token）
        extra_context: 用户上传文件后提取的文本内容，拼入请求体辅助 RAG 检索

    处理流程：
        1. 创建空消息占位，开始流式输出
        2. 逐 chunk 解析 SSE 事件（每行以 "data: " 开头的 JSON）
        3. 遇到 400 状态码（合规拦截）时显示系统提示
        4. 完成后显示反馈按钮（"有帮助" / "没帮助"）
    """
    msg = cl.Message(content="", author="医疗科普助手")
    await msg.send()

    full_answer = ""
    sources_data = []

    try:
        async with httpx.AsyncClient(timeout=90) as client:
            async with client.stream(
                "POST",
                f"{API_BASE}/api/rag/stream",
                json={"query": query, "history": [], "extra_context": extra_context},
                headers={"Authorization": f"Bearer {token}"},
            ) as resp:
                if resp.status_code == 400:
                    raw = await resp.aread()
                    detail = json.loads(raw).get("detail", "合规拦截")
                    await msg.remove()
                    await cl.Message(
                        content=f"⚠️ **系统提示**\n\n{detail}",
                        author="系统",
                    ).send()
                    return

                async for line in resp.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    try:
                        # SSE 格式每行以 "data: " 开头（6个字符），切掉前缀才能解析 JSON
                        event = json.loads(line[6:])
                        if event["type"] == "chunk":
                            full_answer += event["content"]
                            await msg.stream_token(event["content"])
                        elif event["type"] == "sources":
                            sources_data = event["content"]
                    except json.JSONDecodeError:
                        pass

        await msg.update()

        # 反馈按钮
        await cl.Message(
            content="这条回答对你有帮助吗？",
            author="系统",
            actions=[
                cl.Action(
                    name="feedback",
                    payload={"value": 1, "step_id": msg.id or ""},
                    label="👍 有帮助",
                ),
                cl.Action(
                    name="feedback",
                    payload={"value": 0, "step_id": msg.id or ""},
                    label="👎 没帮助",
                ),
            ],
        ).send()

    except httpx.ConnectError:
        await msg.remove()
        await cl.Message(
            content="❌ 无法连接后端，请确认后端已启动（端口 8000）。",
            author="系统",
        ).send()
    except Exception as e:
        await msg.remove()
        await cl.Message(content=f"❌ 错误：{e}", author="系统").send()
