"""
RAGAS 评估脚本

使用方法：
  python evaluation/evaluate.py

前提：
  1. 后端和 Qdrant 已启动
  2. 已完成知识库索引构建
  3. 已在 .env 中配置 API Keys
"""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_precision, context_recall
from backend.rag.chain import run_rag


def build_eval_dataset(test_file: str) -> Dataset:
    with open(test_file, "r", encoding="utf-8") as f:
        test_data = json.load(f)

    rows = {"question": [], "answer": [], "contexts": [], "ground_truth": []}

    for item in test_data:
        question = item["question"]
        print(f"[Eval] 运行问题：{question}")
        try:
            result = run_rag(question)
            rows["question"].append(question)
            rows["answer"].append(result["answer"])
            rows["contexts"].append([s["content"] for s in result["sources"]])
            rows["ground_truth"].append(item.get("ground_truth", ""))
        except Exception as e:
            print(f"[Eval] 跳过（错误）：{e}")

    return Dataset.from_dict(rows)


if __name__ == "__main__":
    test_file = os.path.join(os.path.dirname(__file__), "test_dataset.json")
    print("[Eval] 构建评估数据集...")
    dataset = build_eval_dataset(test_file)

    print("[Eval] 运行 RAGAS 评估...")
    results = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
    )

    print("\n===== RAGAS 评估结果 =====")
    for metric, score in results.items():
        status = "✓" if score >= 0.80 else "✗"
        print(f"  {status} {metric}: {score:.4f}")

    faithfulness_score = results.get("faithfulness", 0)
    if faithfulness_score >= 0.85:
        print("\n✅ 忠实度达标（>= 0.85），RAG 质量良好。")
    else:
        print(f"\n⚠️  忠实度不达标（{faithfulness_score:.4f} < 0.85），需要优化检索或提示词。")
