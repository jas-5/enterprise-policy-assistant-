import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
from langchain_core.documents import Document


class ChatApiTests(unittest.TestCase):
    def test_chat_returns_answer_and_source_id(self):
        from main import app

        document = Document(
            page_content="出差结束后 7 天内提交报销申请。",
            metadata={"chunk_id": "travel-policy-01"},
        )
        store = SimpleNamespace(similarity_search=lambda question, k: [document])
        llm = SimpleNamespace(invoke=lambda prompt: SimpleNamespace(
            content='{"answer":"7 天内","citations":["travel-policy-01"]}',
        ))
        with patch("main.build_store", return_value=store), patch("main.build_llm", return_value=llm):
            with TestClient(app) as client:
                self.assertEqual(client.get("/health").json(), {"status": "ok"})
                response = client.post("/chat", json={"question": "出差后多久要报销？"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"answer": "7 天内", "citations": ["travel-policy-01"]})

    def test_chat_rejects_blank_and_overlong_questions(self):
        from main import app

        with patch("main.build_store", return_value=None), patch("main.build_llm", return_value=None), TestClient(app) as client:
            for question in ("   ", "问" * 501):
                with self.subTest(length=len(question)):
                    response = client.post("/chat", json={"question": question})
                    self.assertEqual(response.status_code, 422)
                    self.assertEqual(response.json()["detail"][0]["loc"], ["body", "question"])


class RetrievalEvaluationTests(unittest.TestCase):
    def test_hit_at_three_excludes_unanswerable_and_ignores_fourth_candidate(self):
        from evaluate import EvalCase, evaluate

        cases = [
            EvalCase(id="hit", question="A", expected_ids=["evidence"]),
            EvalCase(id="miss", question="B", expected_ids=["evidence"]),
            EvalCase(id="unanswerable", question="C", expected_ids=[]),
        ]
        retrieved = {
            "A": ["other", "evidence"],
            "B": ["one", "two", "three", "evidence"],
            "C": ["one", "two"],
        }
        result = evaluate(cases, retrieved.__getitem__)

        self.assertEqual(result["hit_count"], 1)
        self.assertEqual(result["answerable_count"], 2)
        self.assertEqual(result["hit_at_3"], 0.5)
        self.assertEqual(result["missed_ids"], ["miss"])
        self.assertIsNone(result["cases"][2]["hit_at_3"])
