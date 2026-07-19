"""
知识库构建主入口。

用法示例：
  python -m backend.ingestion.build_index --dataset huatuo --limit 50000
  python -m backend.ingestion.build_index --dataset cmb
  python -m backend.ingestion.build_index --dataset cmexam
  python -m backend.ingestion.build_index --file path/to/doc.pdf --collection custom
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from backend.ingestion.loader import load_huatuo_jsonl, load_cmb_json, load_cmexam_json, load_file
from backend.ingestion.chunker import split_documents
from backend.ingestion.embedder import embed_and_store


def build_huatuo(data_dir: str = "data/huatuo", limit: int = None):
    print("[Builder] 加载 Huatuo-26M-Lite 数据...")
    docs = []
    for fname in os.listdir(data_dir):
        if fname.endswith((".jsonl", ".json")):
            docs.extend(load_huatuo_jsonl(os.path.join(data_dir, fname)))
    if limit:
        docs = docs[:limit]
    print(f"[Builder] 共加载 {len(docs)} 条 QA 对")
    chunks = split_documents(docs)
    print(f"[Builder] 分块后共 {len(chunks)} 条")
    embed_and_store(chunks, collection="huatuo")


def build_cmb(data_dir: str = "data/cmb"):
    print("[Builder] 加载 CMB 数据...")
    docs = []
    for fname in os.listdir(data_dir):
        if fname.endswith(".json"):
            docs.extend(load_cmb_json(os.path.join(data_dir, fname)))
    print(f"[Builder] 共加载 {len(docs)} 条题目")
    chunks = split_documents(docs)
    embed_and_store(chunks, collection="cmb")


def build_cmexam(data_dir: str = "data/cmexam"):
    print("[Builder] 加载 CMExam 数据...")
    docs = []
    for fname in os.listdir(data_dir):
        if fname.endswith(".json"):
            docs.extend(load_cmexam_json(os.path.join(data_dir, fname)))
    print(f"[Builder] 共加载 {len(docs)} 条题目")
    chunks = split_documents(docs)
    embed_and_store(chunks, collection="cmexam")


def build_from_file(filepath: str, collection: str = "custom"):
    print(f"[Builder] 加载文件: {filepath}")
    docs = load_file(filepath)
    chunks = split_documents(docs)
    print(f"[Builder] 分块后共 {len(chunks)} 条")
    embed_and_store(chunks, collection=collection)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="构建 Qdrant 知识库索引")
    parser.add_argument("--dataset", choices=["huatuo", "cmb", "cmexam"], help="预置数据集")
    parser.add_argument("--limit", type=int, help="限制加载条数（用于快速验证）")
    parser.add_argument("--file", help="单个文件路径（支持PDF/DOCX/TXT等）")
    parser.add_argument("--collection", default="custom", help="写入的 collection 名称")
    args = parser.parse_args()

    if args.dataset == "huatuo":
        build_huatuo(limit=args.limit)
    elif args.dataset == "cmb":
        build_cmb()
    elif args.dataset == "cmexam":
        build_cmexam()
    elif args.file:
        build_from_file(args.file, args.collection)
    else:
        parser.print_help()
