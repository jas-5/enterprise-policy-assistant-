import argparse
import json
from pathlib import Path

from pydantic import BaseModel, TypeAdapter

from search import EMBEDDING_MODEL, build_store
from bm25_search import build_bm25_retriever

TOP_K = 3
DEFAULT_DATASET = Path(__file__).with_name("eval") / "cases.json"


class EvalCase(BaseModel):
    id: str
    question: str
    expected_ids: list[str]


def evaluate(cases, retrieve_ids):
    """用检索函数评测题集。有答案题存在至少一条命中即得一分。"""
    rows = []
    for case in cases:
        candidates = list(retrieve_ids(case.question))[:TOP_K]
        hit = None
        if case.expected_ids:
            hit = any(chunk_id in candidates for chunk_id in case.expected_ids)
        rows.append({
            **case.model_dump(),
            "retrieved_ids": candidates,
            "hit_at_3": hit,
        })

    answerable_count = sum(row["hit_at_3"] is not None for row in rows)
    hit_count = sum(row["hit_at_3"] is True for row in rows)
    return {
        "total_count": len(rows),
        "answerable_count": answerable_count,
        "hit_count": hit_count,
        "hit_at_3": hit_count / answerable_count if answerable_count else None,
        "missed_ids": [row["id"] for row in rows if row["hit_at_3"] is False],
        "cases": rows,
    }


def main():
    parser = argparse.ArgumentParser(description="运行制度问答的检索评测")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET, help="题集 JSON 文件")
    parser.add_argument(
    "--retriever",
    choices=["vector", "bm25"],
    default="vector",
    help="检索方式"
)
    parser.add_argument("--output", type=Path, help="可选的结果 JSON 文件")
    args = parser.parse_args()

    cases = TypeAdapter(list[EvalCase]).validate_json(args.dataset.read_bytes())
    if len({case.id for case in cases}) != len(cases):
        parser.error("题集里有重复的题目 ID。")

        # 根据用户传入的参数选择检索方式
    if args.retriever == "vector":

        # 建立向量索引
        store = build_store()

        def retrieve_ids(question):
            # 使用向量检索找到最相关的条款
            docs = store.similarity_search(question, k=TOP_K)

            # 提取条款编号
            return [doc.metadata["chunk_id"] for doc in docs]

    else:
        # 建立 BM25 索引，获得检索函数
        bm25_retrieve = build_bm25_retriever()

        def retrieve_ids(question):
            # 使用 BM25 检索，返回条款编号
            return bm25_retrieve(question, k=TOP_K)

    result = {
        "retriever": args.retriever,
        "embedding_model": EMBEDDING_MODEL if args.retriever == "vector" else None,
        "top_k": TOP_K,
        **evaluate(cases, retrieve_ids),
    }
    labels = {None: "无预期证据", True: "命中", False: "漏检"}
    for row in result["cases"]:
        state = labels[row["hit_at_3"]]
        print(f"{row['id']} {state} | {', '.join(row['retrieved_ids'])}")
    print(f"Hit@3: {result['hit_count']}/{result['answerable_count']}")
    print(f"漏检题目: {', '.join(result['missed_ids']) or '无'}")

    if args.output:
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
