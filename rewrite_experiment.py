import json
from pathlib import Path
from search import build_store
from bm25_search import build_bm25_retriever
from hybrid_search import rrf_fusion


# 你刚刚手动改写的三个问题
CASES = [
    {
        "id": "D9-01",
        "original": "这个月身体不舒服已经请了四天，需要给谁报备？",
        "rewritten": "本月累计请病假四天，询问向谁报备？",
        "expected_id": "leave-policy-03",
    },
    {
        "id": "D9-02",
        "original": "出门办事回来最晚几天可以报账？",
        "rewritten": "出差结束后报销申请的最晚提交期限？",
        "expected_id": "travel-policy-01",
    },
    {
        "id": "D9-03",
        "original": "我每个月能领多少饭补？",
        "rewritten": "每个月餐补金额？",
        "expected_id": None,
    },
]


# 一次执行三种检索方式
def search_all(question, store, bm25_retrieve, k=3):

    # 1. 向量检索
    docs = store.similarity_search(question, k=k)

    # 提取向量检索返回的条款编号
    vector_ids = [
        doc.metadata["chunk_id"]
        for doc in docs
    ]

    # 2. BM25 关键词检索
    bm25_ids = bm25_retrieve(question, k=k)

    # 3. RRF 混合检索
    hybrid_ids = rrf_fusion(
        vector_ids,
        bm25_ids,
        k=k
    )

    # 将三种检索结果统一保存到字典
    return {
        "Vector": vector_ids,
        "BM25": bm25_ids,
        "Hybrid": hybrid_ids,
    }


# 检查正确条款排在第几名
def get_rank(ids, expected_id):

    # 知识库中没有预期证据
    if expected_id is None:
        return "无预期证据"

    # 找到正确条款
    if expected_id in ids:
        return f"第 {ids.index(expected_id) + 1} 名"

    # 没有找到正确条款
    return "漏检"


def main():

    # 初始化索引，只执行一次
    store = build_store()
    bm25_retrieve = build_bm25_retriever()

    # 保存所有实验结果
    results = []

    # 遍历三个实验案例
    for case in CASES:

        print("\n" + "=" * 60)

        print("实验编号：", case["id"])
        print("原始问题：", case["original"])
        print("改写问题：", case["rewritten"])
        print("预期条款：", case["expected_id"])

        # 使用原始问题进行检索
        before = search_all(
            case["original"],
            store,
            bm25_retrieve
        )

        # 使用改写问题进行检索
        after = search_all(
            case["rewritten"],
            store,
            bm25_retrieve
        )

        # 保存当前问题的改写前后对照结果
        results.append({
            "id": case["id"],
            "original": case["original"],
            "rewritten": case["rewritten"],
            "expected_id": case["expected_id"],
            "before": before,
            "after": after,
        })

        # 分别对比三种检索方式
        for method in ["Vector", "BM25", "Hybrid"]:

            before_rank = get_rank(
                before[method],
                case["expected_id"]
            )

            after_rank = get_rank(
                after[method],
                case["expected_id"]
            )

            print(f"\n【{method}】")

            print("改写前：", before[method])
            print("改写后：", after[method])

            print(
                f"排名变化：{before_rank} → {after_rank}"
            )
    # 将全部实验结果保存到 JSON 文件
    output_path = Path("eval/day9-rewrite.json")

    output_path.write_text(
        json.dumps(
            results,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(f"\n实验结果已保存至：{output_path}")


if __name__ == "__main__":
    main()