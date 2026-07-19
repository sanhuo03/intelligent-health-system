import httpx
import chainlit as cl
from chainlit.input_widget import TextInput

API_BASE = "http://localhost:8000"


@cl.on_chat_start
async def on_chat_start():
    cl.user_session.set("token", None)
    await cl.Message(
        content=(
            "欢迎使用**医疗科普合规问答系统** 🏥\n\n"
            "本系统基于权威医学知识库提供科普信息，**不提供诊断或用药建议**。\n\n"
            "请先使用 `/login 用户名 密码` 登录，或 `/register 用户名 邮箱 密码` 注册。"
        )
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    content = message.content.strip()

    # 命令处理
    if content.startswith("/register "):
        await handle_register(content)
        return
    if content.startswith("/login "):
        await handle_login(content)
        return

    # 检查登录状态
    token = cl.user_session.get("token")
    if not token:
        await cl.Message(content="请先登录：`/login 用户名 密码`").send()
        return

    # 流式 RAG 问答
    await handle_rag_query(content, token)


async def handle_register(content: str):
    parts = content.split()
    if len(parts) < 4:
        await cl.Message(content="用法：`/register 用户名 邮箱 密码`").send()
        return
    _, username, email, password = parts[0], parts[1], parts[2], parts[3]
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{API_BASE}/api/auth/register", json={
            "username": username, "email": email, "password": password
        })
    if resp.status_code == 200:
        await cl.Message(content=f"注册成功！请使用 `/login {username} {password}` 登录。").send()
    else:
        await cl.Message(content=f"注册失败：{resp.json().get('detail', '未知错误')}").send()


async def handle_login(content: str):
    parts = content.split()
    if len(parts) < 3:
        await cl.Message(content="用法：`/login 用户名 密码`").send()
        return
    _, username, password = parts[0], parts[1], parts[2]
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{API_BASE}/api/auth/login",
            data={"username": username, "password": password},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
    if resp.status_code == 200:
        data = resp.json()
        cl.user_session.set("token", data["access_token"])
        role = data["user"]["role"]
        role_label = "管理员" if role == "admin" else "普通用户"
        await cl.Message(content=f"登录成功！欢迎 **{username}**（{role_label}）\n\n现在可以直接提问了，例如：「糖尿病有哪些症状？」").send()
    else:
        await cl.Message(content=f"登录失败：{resp.json().get('detail', '用户名或密码错误')}").send()


async def handle_rag_query(query: str, token: str):
    msg = cl.Message(content="")
    await msg.send()

    full_answer = ""
    sources = []

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            async with client.stream(
                "POST",
                f"{API_BASE}/api/rag/stream",
                json={"query": query, "history": []},
                headers={"Authorization": f"Bearer {token}"},
            ) as resp:
                if resp.status_code == 400:
                    error_data = await resp.aread()
                    import json
                    detail = json.loads(error_data).get("detail", "合规拦截")
                    await cl.Message(
                        content=f"⚠️ **系统提示**：{detail}",
                        author="系统",
                    ).send()
                    await msg.remove()
                    return

                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        import json
                        try:
                            chunk_data = json.loads(line[6:])
                            chunk = chunk_data.get("chunk", "")
                            full_answer += chunk
                            await msg.stream_token(chunk)
                        except json.JSONDecodeError:
                            pass

        await msg.update()

    except httpx.ConnectError:
        await cl.Message(content="无法连接到后端服务，请确认后端已启动（`uvicorn backend.main:app --reload`）").send()
        await msg.remove()
