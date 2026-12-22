from search import build_store
from bm25_search import build_bm25_retriever
import logging  #python日志


def rrf_fusion(vector_ids, bm25_ids, k=3, c=60):
    # 创建一个字典，存储每个条款的融合得分
    scores = {}

    # 依次遍历向量检索结果和 BM25 检索结果
    for ranking in [vector_ids, bm25_ids]:

        # rank 表示当前排名，从第 1 名开始
        # chunk_id 表示当前条款编号
        for rank, chunk_id in enumerate(ranking, start=1):

            # 如果这个条款之前没有出现过，初始得分为 0
            if chunk_id not in scores:
                scores[chunk_id] = 0

            # 累加当前条款在这一路检索中的 RRF 得分
            scores[chunk_id] += 1 / (c + rank)

    # 按照融合分数从高到低排序
    ranked_ids = sorted(
        scores,
        key=scores.get,
        reverse=True
    )

    # 返回排名前三的条款编号
    return ranked_ids[:k]


def build_hybrid_retriever():

    # 尝试初始化向量索引
    try:
        store = build_store()
    except Exception:
        logging.exception("向量索引初始化失败")
        store = None

    # 尝试初始化 BM25 索引
    try:
        bm25_retrieve = build_bm25_retriever()
    except Exception:
        logging.exception("BM25 索引初始化失败")
        bm25_retrieve = None

    # 两个索引都初始化失败时，明确报告故障
    if store is None and bm25_retrieve is None:
        raise RuntimeError("两路检索器均初始化失败")

    def retrieve_ids(question, k=3, debug=False):

        # None 代表当前检索通道不可用
        vector_ids = None
        bm25_ids = None

        # 第一条通道：向量检索
        if store is not None:
            try:
                docs = store.similarity_search(
                    question, k=k
                )

                vector_ids = [
                    doc.metadata["chunk_id"]
                    for doc in docs
                ]

            except Exception:
                logging.exception("向量检索失败")

        # 第二条通道：BM25 检索
        if bm25_retrieve is not None:
            try:
                bm25_ids = bm25_retrieve(
                    question, k=k
                )

            except Exception:
                logging.exception("BM25 检索失败")

        # 两路均不可用，不能伪装成正常的空结果
        if vector_ids is None and bm25_ids is None:
            raise RuntimeError("所有检索通道均不可用")

        # 将不可用的通道转换为空列表，交给 RRF 融合
        result = rrf_fusion(
            vector_ids or [],
            bm25_ids or [],
            k=k
        )

        # 调试模式
        if debug:
            print("向量检索：", vector_ids)
            print("BM25检索：", bm25_ids)
            print("融合结果：", result)

        return result

    return retrieve_ids


if __name__ == "__main__":

    # 初始化混合检索器
    retrieve_ids = build_hybrid_retriever()

    # 准备三个测试问题
    questions = [
        "公务出行结束后，费用申请的截止时间是多久？",
        "这个月身体不舒服已经请了四天，需要给谁报备？",
        "公司餐补每天多少？"
    ]

    # 依次执行三个问题
    for question in questions:
        print(f"\n问题：{question}")
        retrieve_ids(question, debug=True)