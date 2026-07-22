import time
from typing import List, AsyncGenerator
from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from backend.config import DEEPSEEK_API_KEY
from backend.rag.retriever import hybrid_retrieve
from backend.rag.reranker import rerank
from backend.rag.guardrails import input_guard, output_guard, ComplianceError
from backend.rag.prompts import medical_prompt


def get_llm():
    return ChatOpenAI(
        model="deepseek-chat",
        openai_api_key=DEEPSEEK_API_KEY,
        openai_api_base="https://api.deepseek.com/v1",
        temperature=0.3,
        streaming=True,
    )


def format_docs(docs: List[Document]) -> str:
    parts = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source", "未知来源")
        parts.append(f"[文档{i}] 来源：{source}\n{doc.page_content}")
    return "\n\n".join(parts)


def extract_sources(docs: List[Document]) -> List[dict]:
    return [
        {
            "content": doc.page_content[:200],
            "source": doc.metadata.get("source", "未知"),
            "score": round(doc.metadata.get("rerank_score", doc.metadata.get("score", 0)), 4),
        }
        for doc in docs
    ]


def run_rag(query: str) -> dict:
    """同步执行完整 RAG 流水线，返回答案和来源。"""
    start = time.time()

    # 1. 输入合规检查（会抛 ComplianceError）
    query = input_guard(query)

    # 2. 混合检索
    docs = hybrid_retrieve(query)

    # 3. BGE 重排序
    docs = rerank(query, docs)

    if not docs:
        answer = "暂未找到相关医学科普信息，建议咨询专业医生。"
    else:
        # 4. LLM 生成
        llm = get_llm()
        chain = medical_prompt | llm | StrOutputParser()
        answer = chain.invoke({
            "context": format_docs(docs),
            "question": query,
        })

    # 5. 输出合规（注入免责声明）
    answer = output_guard(answer)

    elapsed_ms = (time.time() - start) * 1000
    return {
        "answer": answer,
        "sources": extract_sources(docs),
        "response_time_ms": elapsed_ms,
    }


async def stream_rag(query: str, extra_context: str = "") -> AsyncGenerator[dict, None]:
    """流式执行 RAG，yield {"type": "chunk"|"sources"|"done", ...}"""
    query = input_guard(query)

    docs = hybrid_retrieve(query)
    docs = rerank(query, docs)

    context = format_docs(docs)
    # 将用户上传文件内容拼在知识库检索结果前面
    if extra_context and extra_context.strip():
        context = f"【用户上传文档内容】\n{extra_context.strip()}\n\n【知识库检索结果】\n{context}"

    if not docs and not extra_context:
        fallback = "暂未找到相关医学科普信息，建议咨询专业医生。"
        yield {"type": "chunk", "content": output_guard(fallback)}
        yield {"type": "sources", "content": []}
        return

    llm = get_llm()
    chain = medical_prompt | llm | StrOutputParser()

    async for chunk in chain.astream({
        "context": context,
        "question": query,
    }):
        yield {"type": "chunk", "content": chunk}

    yield {"type": "chunk", "content": output_guard("")}
    yield {"type": "sources", "content": extract_sources(docs)}
