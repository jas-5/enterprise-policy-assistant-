import json
from pathlib import Path

from pydantic import TypeAdapter

from evaluate import EvalCase, TOP_K
from hybrid_search import build_hybrid_retriever


# 计算单道题的证据完整性
def evaluate_evidence(expected_ids, candidates):

    # 将预期条款编号转换为集合，去除重复编号
    expected = set(expected_ids)

    # 跨条款评测必须有预期证据
    if not expected:
        raise ValueError("预期证据不能为空")

    # 只取排名前 TOP_K 的候选条款
    retrieved = set(candidates[:TOP_K])

    # 计算交集：实际找到的正确条款
    matched = expected & retrieved

    # 计算差集：应该找到但没有找到的条款
    missing = expected - retrieved

    # 至少命中一条正确证据
    hit = any(
        chunk_id in retrieved
        for chunk_id in expected
    )

    # 正确证据的召回比例
    recall = len(matched) / len(expected)

    # 是否找齐全部必要证据
    complete_hit = all(
        chunk_id in retrieved
        for chunk_id in expected
    )

    # 返回本题的评测结果
    return {
        "hit_at_3": hit,
        "recall_at_3": recall,
        "complete_hit_at_3": complete_hit,
        "matched_ids": sorted(matched),
        "missing_ids": sorted(missing),
    }


def main():

    # 读取跨条款评测题集
    dataset = Path("eval/multi_cases.json")

    # 复用 Day 5 的数据结构进行校验
    cases = TypeAdapter(
        list[EvalCase]
    ).validate_json(dataset.read_bytes())

    if not cases:
        raise ValueError("评测题集不能为空")

    # 初始化混合检索器
    retrieve_ids = build_hybrid_retriever()

    # 保存所有题目的评测结果
    results = []

    for case in cases:

        # 使用用户原始问题进行一次混合检索
        candidates = retrieve_ids(
            case.question,
            k=TOP_K
        )

        # 计算证据完整性指标
        metrics = evaluate_evidence(
            case.expected_ids,
            candidates
        )

        # 记录当前问题的详细结果
        results.append({
            **case.model_dump(),
            "retrieved_ids": candidates,
            **metrics,
        })

        # 打印本题结果
        print("\n" + "=" * 50)

        print("题目编号：", case.id)
        print("用户问题：", case.question)

        print("预期证据：", case.expected_ids)
        print("实际召回：", candidates)

        print("命中证据：", metrics["matched_ids"])
        print("缺失证据：", metrics["missing_ids"])

        print("Hit@3：", metrics["hit_at_3"])

        print(
            f"Recall@3：{metrics['recall_at_3']:.2%}"
        )

        print(
            "完整命中：",
            metrics["complete_hit_at_3"]
        )

    # 统计全部题目的评测指标
    total = len(results)

    hit_count = sum(
        row["hit_at_3"]
        for row in results
    )

    complete_count = sum(
        row["complete_hit_at_3"]
        for row in results
    )

    avg_recall = sum(
        row["recall_at_3"]
        for row in results
    ) / total

    print("\n" + "=" * 50)

    print("跨条款评测汇总")

    print(f"Hit@3：{hit_count}/{total}")
    print(f"平均 Recall@3：{avg_recall:.2%}")
    print(f"完整命中：{complete_count}/{total}")

    # 保存评测结果
    report = {
        "retriever": "hybrid",
        "top_k": TOP_K,
        "total_count": total,
        "hit_at_3": hit_count / total,
        "average_recall_at_3": avg_recall,
        "complete_hit_at_3": complete_count / total,
        "cases": results,
    }

    output_path = Path("eval/day10-multi.json")

    output_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(f"评测结果已保存至：{output_path}")


if __name__ == "__main__":
    main()