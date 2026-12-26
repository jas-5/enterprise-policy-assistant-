import json
from pathlib import Path

from langchain_core.documents import Document

from ingest import load_chunks
from ask import build_llm, answer_question


# 三次实验使用同一个问题
QUESTION = "单程飞行5小时可以坐什么舱位？一线城市住宿每晚标准是多少？"


# 设置三种不同的证据条件
SCENARIOS = [
    {
        "name": "完整证据",
        "ids": [
            "travel-policy-02",
            "travel-policy-03"
        ],
        "expected_citations": [
            "travel-policy-02",
            "travel-policy-03"
        ]
    },
    {
        "name": "部分证据",
        "ids": [
            "travel-policy-02"
        ],
        "expected_citations": [
            "travel-policy-02"
        ]
    },
    {
        "name": "无关证据",
        "ids": [
            "leave-policy-01"
        ],
        "expected_citations": []
    }
]


def main():

    # 初始化 DeepSeek 模型
    llm = build_llm()

    # 加载我们自己的制度条款
    chunks = load_chunks()

    # 建立条款编号与文档之间的映射
    doc_map = {}

    for chunk in chunks:

        chunk_id = chunk["chunk_id"]

        doc_map[chunk_id] = Document(
            page_content=(
                chunk["title"] + "\n" + chunk["text"]
            ),
            metadata={
                "chunk_id": chunk_id,
                "source": chunk["source"]
            }
        )

    # 保存实验结果
    results = []

    # 遍历三种实验场景
    for scenario in SCENARIOS:

        print("\n" + "=" * 60)
        print("实验场景：", scenario["name"])
        print("用户问题：", QUESTION)

        # 根据指定的条款编号选择资料
        docs = [
            doc_map[chunk_id]
            for chunk_id in scenario["ids"]
        ]

        print("提供证据：", scenario["ids"])

        # 调用 Day 3 编写的回答生成函数
        result = answer_question(
            QUESTION,
            docs,
            llm
        )

        # 对比实际引用和预期引用
        citation_match = (
            set(result.citations)
            == set(scenario["expected_citations"])
        )

        print("模型回答：", result.answer)
        print("模型引用：", result.citations)
        print("引用是否符合预期：", citation_match)

        # 保存当前场景结果
        results.append({
            "scenario": scenario["name"],
            "question": QUESTION,
            "provided_ids": scenario["ids"],
            "expected_citations": scenario["expected_citations"],
            "answer": result.answer,
            "citations": result.citations,
            "citation_match": citation_match
        })

    # 保存优化前的生成实验记录
    output_path = Path("eval/day10-answer-before.json")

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