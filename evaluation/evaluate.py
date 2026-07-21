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
sys.stdout.reconfigure(encoding="utf-8")

from dotenv import load_dotenv
load_dotenv()

from datasets import Dataset
from langchain_openai import ChatOpenAI
from langchain_community.embeddings import DashScopeEmbeddings
from ragas import evaluate
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.metrics import faithfulness, answer_relevancy, context_precision, context_recall
from backend.rag.chain import run_rag
from backend.config import DASHSCOPE_API_KEY

# RAGAS 默认用 OpenAI 模型做评委，国内网络访问不了，改用阿里云百炼（DashScope）
# 兼容 OpenAI 接口的 qwen-plus 做评委 LLM
# embedding 用 text-embedding-v4（v3 额度已用完，仅本评估脚本切换，
# 线上检索/索引仍用 backend/config.py 里配置的 v3，避免向量空间不兼容）
judge_llm = LangchainLLMWrapper(ChatOpenAI(
    model="qwen-plus",
    openai_api_key=DASHSCOPE_API_KEY,
    openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
    temperature=0,
))
judge_embeddings = LangchainEmbeddingsWrapper(DashScopeEmbeddings(
    model="text-embedding-v4",
    dashscope_api_key=DASHSCOPE_API_KEY,
))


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
        llm=judge_llm,
        embeddings=judge_embeddings,
    )

    print("\n===== RAGAS 评估结果 =====")
    df = results.to_pandas()
    metric_names = ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]
    scores = {}
    for metric in metric_names:
        score = df[metric].mean()
        scores[metric] = score
        status = "✓" if score >= 0.80 else "✗"
        print(f"  {status} {metric}: {score:.4f}")

    df.to_csv(os.path.join(os.path.dirname(__file__), "eval_results.csv"), index=False)
    print(f"\n[Eval] 明细已保存到 evaluation/eval_results.csv")

    faithfulness_score = scores.get("faithfulness", 0)
    if faithfulness_score >= 0.85:
        print("\n✅ 忠实度达标（>= 0.85），RAG 质量良好。")
    else:
        print(f"\n⚠️  忠实度不达标（{faithfulness_score:.4f} < 0.85），需要优化检索或提示词。")
