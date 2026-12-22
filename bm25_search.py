import jieba
from rank_bm25 import BM25Okapi

from ingest import load_chunks


def tokenize(text):
    # 条款和问题都走这个函数。isalnum() 会滤掉空格和问号，保留汉字和数字。
    return [word for word in jieba.lcut(text) if word.isalnum()]


def build_bm25_retriever():
    chunks = load_chunks()
    corpus = [
        tokenize(f"{chunk['title']}\n{chunk['text']}")
        for chunk in chunks
    ]
    index = BM25Okapi(corpus) if any(corpus) else None

    def retrieve_ids(question, k=3):
        query_tokens = tokenize(question)
        if index is None or not query_tokens:
            return []

        scores = index.get_scores(query_tokens)
        query_terms = set(query_tokens)

        # 只保留至少有一个共用词的条款，再按 BM25 分数排序。过滤功能
        matched = [
            position
            for position, tokens in enumerate(corpus)
            if not query_terms.isdisjoint(tokens)
        ]
        matched.sort(key=lambda position: scores[position], reverse=True)

        return [chunks[position]["chunk_id"] for position in matched[:k]]

    return retrieve_ids


if __name__ == "__main__":
    retrieve_ids = build_bm25_retriever()
    for question in [
        "出差后多久要报销？",
        "出门办事回来最晚几天可以报账？",
    ]:
        print(f"{question} → {retrieve_ids(question)}")