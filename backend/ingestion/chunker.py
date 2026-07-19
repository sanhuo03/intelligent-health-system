from typing import List
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.config import CHUNK_SIZE, CHUNK_OVERLAP

_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""],
)

SHORT_DOC_THRESHOLD = 600  # 字符数，低于此值不切分


def split_documents(docs: List[Document]) -> List[Document]:
    """对文档列表进行分块。短文档直接保留，长文档用 RecursiveCharacterTextSplitter 分块。"""
    short_docs = [d for d in docs if len(d.page_content) <= SHORT_DOC_THRESHOLD]
    long_docs = [d for d in docs if len(d.page_content) > SHORT_DOC_THRESHOLD]

    chunked = _splitter.split_documents(long_docs)
    return short_docs + chunked
