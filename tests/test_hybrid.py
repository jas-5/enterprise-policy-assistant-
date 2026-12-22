import unittest
from unittest.mock import Mock, patch

from hybrid_search import (
    rrf_fusion,
    build_hybrid_retriever
)


class HybridSearchTests(unittest.TestCase):

    # 测试1：RRF 融合结果是否正确
    def test_rrf_fusion(self):

        vector_ids = [
            "travel-policy-01",
            "leave-policy-02",
            "travel-policy-02"
        ]

        bm25_ids = [
            "travel-policy-01",
            "travel-policy-02",
            "leave-policy-03"
        ]

        result = rrf_fusion(vector_ids, bm25_ids)

        self.assertEqual(result, [
            "travel-policy-01",
            "travel-policy-02",
            "leave-policy-02"
        ])

    # 测试2：一路没有检索结果
    def test_empty_channel(self):

        result = rrf_fusion(
            ["leave-policy-03", "leave-policy-02"],
            []
        )

        self.assertEqual(result, [
            "leave-policy-03",
            "leave-policy-02"
        ])

    # 测试3：BM25 检索执行失败
    def test_bm25_failure(self):

        # 创建一个模拟的向量检索器
        store = Mock()

        # 模拟向量检索正常返回一个 Document
        store.similarity_search.return_value = [
            Mock(metadata={"chunk_id": "travel-policy-01"})
        ]

        # 模拟 BM25 检索时发生异常
        bm25 = Mock(
            side_effect=RuntimeError("BM25 服务异常")
        )

        with patch(
            "hybrid_search.build_store",
            return_value=store
        ), patch(
            "hybrid_search.build_bm25_retriever",
            return_value=bm25
        ):

            retrieve_ids = build_hybrid_retriever()

            with self.assertLogs(level="ERROR"):
                result = retrieve_ids("出差多久报销？")

            self.assertEqual(result, ["travel-policy-01"])

    # 测试4：向量检索执行失败
    def test_vector_failure(self):

        store = Mock()

        store.similarity_search.side_effect = (
            RuntimeError("向量检索异常")
        )

        bm25 = Mock(
            return_value=["travel-policy-01"]
        )

        with patch(
            "hybrid_search.build_store",
            return_value=store
        ), patch(
            "hybrid_search.build_bm25_retriever",
            return_value=bm25
        ):

            retrieve_ids = build_hybrid_retriever()

            with self.assertLogs(level="ERROR"):
                result = retrieve_ids("出差多久报销？")

            self.assertEqual(result, ["travel-policy-01"])

    # 测试5：向量模型初始化失败
    def test_vector_initialization_failure(self):

        bm25 = Mock(
            return_value=["travel-policy-01"]
        )

        with patch(
            "hybrid_search.build_store",
            side_effect=RuntimeError("向量模型加载失败")
        ), patch(
            "hybrid_search.build_bm25_retriever",
            return_value=bm25
        ):

            with self.assertLogs(level="ERROR"):
                retrieve_ids = build_hybrid_retriever()

            result = retrieve_ids("出差多久报销？")

            self.assertEqual(result, ["travel-policy-01"])

    # 测试6：两路检索同时执行失败
    def test_both_channels_fail(self):

        store = Mock()

        store.similarity_search.side_effect = (
            RuntimeError("向量检索异常")
        )

        bm25 = Mock(
            side_effect=RuntimeError("BM25 检索异常")
        )

        with patch(
            "hybrid_search.build_store",
            return_value=store
        ), patch(
            "hybrid_search.build_bm25_retriever",
            return_value=bm25
        ):

            retrieve_ids = build_hybrid_retriever()

            with self.assertLogs(level="ERROR"):
                with self.assertRaisesRegex(
                    RuntimeError,
                    "所有检索通道均不可用"
                ):
                    retrieve_ids("出差多久报销？")

    # 测试7：两路正常执行但都没有结果
    def test_both_channels_empty(self):

        store = Mock()
        store.similarity_search.return_value = []

        bm25 = Mock(return_value=[])

        with patch(
            "hybrid_search.build_store",
            return_value=store
        ), patch(
            "hybrid_search.build_bm25_retriever",
            return_value=bm25
        ):

            retrieve_ids = build_hybrid_retriever()

            result = retrieve_ids("公司餐补多少？")

            self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()