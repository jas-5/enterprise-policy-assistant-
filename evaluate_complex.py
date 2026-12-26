"""Day 11：用同一套制度比较单次 Hybrid 检索的证据覆盖率。"""
import json
from pathlib import Path

from pydantic import TypeAdapter

from evaluate import EvalCase
from hybrid_search import build_hybrid_retriever
from ingest import load_chunks
from search import EMBEDDING_MODEL


class ComplexCase(EvalCase):
    category: str


def score(expected_ids, candidates):
    # 无答案题保留候选，跳过召回指标。缺少标准证据时无法计算召回率。
    if not expected_ids:
        return dict(hit=None, recall=None, complete_hit=None, matched_ids=[], missing_ids=[])

    expected = set(expected_ids)
    matched = expected.intersection(candidates)
    missing = expected.difference(candidates)
    return {
        "hit": bool(matched),
        "recall": len(matched) / len(expected),
        "complete_hit": not missing,
        "matched_ids": sorted(matched),
        "missing_ids": sorted(missing),
    }


def summarize(rows):
    scored = [row for row in rows if row["hit"] is not None]
    n = len(scored)
    return {
        "total_count": len(rows),
        "answerable_count": n,
        "hit_count": sum(row["hit"] for row in scored),
        "average_recall": sum(row["recall"] for row in scored) / n if n else None,
        "complete_count": sum(row["complete_hit"] for row in scored),
    }


def main():
    dataset = Path("eval/complex_cases.json")
    cases = TypeAdapter(list[ComplexCase]).validate_json(dataset.read_bytes())
    known = {chunk["chunk_id"] for chunk in load_chunks()}
    for case in cases:
        if not set(case.expected_ids) <= known:
            raise ValueError(f"{case.id} 含未知条款编号")

    retrieve_ids = build_hybrid_retriever()
    groups = {"hybrid_k3": [], "hybrid_k6_first3": [], "hybrid_k6": []}
    for case in cases:
        # 检索器只能看到原问题和 k。每组独立检索一次，均不调用生成模型。
        top3 = retrieve_ids(case.question, k=3)
        top6 = retrieve_ids(case.question, k=6)
        # k 也会影响两路进入 RRF 的候选数。额外保留同一排名的前三名作对照。
        for name, ids in zip(groups, [top3, top6[:3], top6], strict=True):
            groups[name].append({
                **case.model_dump(),
                "retrieved_ids": ids,
                **score(case.expected_ids, ids),
            })

    report = {"embedding_model": EMBEDDING_MODEL, "chunk_count": len(known), "groups": {}}
    for name, rows in groups.items():
        summary = summarize(rows)
        by_category = {
            category: summarize([row for row in rows if row["category"] == category])
            for category in sorted({row["category"] for row in rows})
        }
        report["groups"][name] = {"summary": summary, "by_category": by_category, "cases": rows}
        n = summary["answerable_count"]
        print(f"\n{name}  计分 {n}/{len(rows)}")
        if n:
            print(f"命中 {summary['hit_count']}/{n}  平均召回 {summary['average_recall']:.2%}"
                  f"  完整命中 {summary['complete_count']}/{n}")
        for row in rows:
            if row["missing_ids"]:
                print(row["id"], "缺失", ", ".join(row["missing_ids"]))

    output = Path("eval/day11-baseline.json")
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("已保存", output)


if __name__ == "__main__":
    main()
