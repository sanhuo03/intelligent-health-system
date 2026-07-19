import os
from typing import List
from langchain_core.documents import Document


def load_file(filepath: str) -> List[Document]:
    """根据文件扩展名自动选择 Loader，统一返回 Document 列表。"""
    ext = os.path.splitext(filepath)[1].lower()
    loader = _get_loader(filepath, ext)
    return loader.load()


def _get_loader(filepath: str, ext: str):
    if ext == ".pdf":
        from langchain_community.document_loaders import PyPDFLoader
        return PyPDFLoader(filepath)

    elif ext in (".docx", ".doc"):
        from langchain_community.document_loaders import Docx2txtLoader
        return Docx2txtLoader(filepath)

    elif ext in (".txt", ".md"):
        from langchain_community.document_loaders import TextLoader
        return TextLoader(filepath, encoding="utf-8")

    elif ext == ".csv":
        from langchain_community.document_loaders import CSVLoader
        return CSVLoader(filepath, encoding="utf-8")

    elif ext in (".json", ".jsonl"):
        from langchain_community.document_loaders import JSONLoader
        # 默认读取 .text 字段，如不存在则读整条 JSON
        return JSONLoader(filepath, jq_schema=".", text_content=False)

    elif ext in (".xlsx", ".xls"):
        return _ExcelLoader(filepath)

    elif ext == ".html":
        from langchain_community.document_loaders import BSHTMLLoader
        return BSHTMLLoader(filepath, open_encoding="utf-8")

    elif ext == ".pptx":
        return _PptxLoader(filepath)

    else:
        raise ValueError(f"不支持的文件格式: {ext}")


class _ExcelLoader:
    def __init__(self, filepath: str):
        self.filepath = filepath

    def load(self) -> List[Document]:
        import openpyxl
        wb = openpyxl.load_workbook(self.filepath, data_only=True)
        docs = []
        for sheet in wb.worksheets:
            rows = []
            for row in sheet.iter_rows(values_only=True):
                cells = [str(c) for c in row if c is not None]
                if cells:
                    rows.append("\t".join(cells))
            if rows:
                docs.append(Document(
                    page_content="\n".join(rows),
                    metadata={"source": self.filepath, "sheet": sheet.title},
                ))
        return docs


class _PptxLoader:
    def __init__(self, filepath: str):
        self.filepath = filepath

    def load(self) -> List[Document]:
        from pptx import Presentation
        prs = Presentation(self.filepath)
        docs = []
        for i, slide in enumerate(prs.slides, 1):
            texts = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        line = "".join(r.text for r in para.runs).strip()
                        if line:
                            texts.append(line)
            if texts:
                docs.append(Document(
                    page_content="\n".join(texts),
                    metadata={"source": self.filepath, "slide": i},
                ))
        return docs


def load_huatuo_jsonl(filepath: str) -> List[Document]:
    """专用：加载 Huatuo-26M JSONL，每条 QA 对拼成一个 Document。"""
    import json
    docs = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                q = item.get("input", item.get("question", ""))
                a = item.get("output", item.get("answer", ""))
                if q and a:
                    docs.append(Document(
                        page_content=f"问题：{q}\n答案：{a}",
                        metadata={"source": "Huatuo-26M", "dataset": "huatuo"},
                    ))
            except json.JSONDecodeError:
                continue
    return docs


def load_cmb_json(filepath: str) -> List[Document]:
    """专用：加载 CMB 临床题目 JSON。"""
    import json
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    docs = []
    items = data if isinstance(data, list) else data.get("data", [])
    for item in items:
        question = item.get("question", "")
        answer = item.get("answer", "")
        explanation = item.get("explanation", "")
        subject = item.get("subject", "")
        text = f"题目：{question}\n答案：{answer}"
        if explanation:
            text += f"\n解析：{explanation}"
        docs.append(Document(
            page_content=text,
            metadata={"source": "CMB", "dataset": "cmb", "subject": subject},
        ))
    return docs


def load_cmexam_json(filepath: str) -> List[Document]:
    """专用：加载 CMExam 执业医师考试题。"""
    import json
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    docs = []
    items = data if isinstance(data, list) else data.get("data", [])
    for item in items:
        question = item.get("question", "")
        answer = item.get("answer", "")
        department = item.get("department", "")
        text = f"考题：{question}\n答案：{answer}"
        docs.append(Document(
            page_content=text,
            metadata={"source": "CMExam", "dataset": "cmexam", "department": department},
        ))
    return docs
