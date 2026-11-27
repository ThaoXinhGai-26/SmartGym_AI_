import json
from pathlib import Path
from unittest.mock import Mock, patch

from assistant.chat import answer_question
from assistant.knowledge import KnowledgeIndexNotReady
from tests.support import GymMasterTestCase


BENCHMARK_PATH = Path(__file__).resolve().parents[1] / "data" / "benchmark.json"


class AssistantBenchmarkChatTests(GymMasterTestCase):
    @classmethod
    def setUpClass(cls):
        document = json.loads(BENCHMARK_PATH.read_text(encoding="utf-8"))
        cls.test_cases = [item for item in document["items"] if item["split"] == "test"]

    def test_chat_test_split_matches_benchmark_cases(self):
        generator = Mock()
        with patch("assistant.chat.retrieve") as retrieve, patch(
            "assistant.chat.get_generator", return_value=generator
        ):
            for item in self.test_cases:
                with self.subTest(case=item["id"], question=item["question"]):
                    generator.generate.reset_mock()
                    expected = item["expected"]
                    evidence = item["evidence"]
                    retrieve.return_value = [
                        {
                            "source": source["source"],
                            "page": source.get("page"),
                            "part": 1,
                            "text": expected["answer"],
                            "score": 1.0,
                        }
                        for source in evidence
                    ]
                    generator.generate.return_value = json.dumps({
                        "type": expected["type"],
                        "reply": expected["answer"],
                        "route": expected.get("route"),
                        "evidence": evidence,
                    }, ensure_ascii=False)

                    result = answer_question(
                        item["question"],
                        "member" if item["role"] == "any" else item["role"],
                    )

                    self.assertEqual(result["type"], expected["type"])
                    self.assertEqual(result["route"], expected.get("route"))
                    self.assertTrue(result["reply"])
                    if generator.generate.called:
                        self.assertEqual(result["reply"], expected["answer"])
                    if expected["answerable"] and expected["type"] != "clarify":
                        self.assertTrue(result["evidence"], "answer must cite retrieved evidence")
                    if not expected["answerable"]:
                        self.assertEqual(result["type"], "abstain")
                        self.assertEqual(result["evidence"], [])

    def test_member_can_navigate_to_packages_without_index_or_generation(self):
        self.login("nguoitap@gym.vn")
        with patch("starter.app.answer_question", wraps=answer_question) as answer:
            response = self.client.post(
                "/api/assistant/chat",
                json={"message": "Tôi muốn đăng ký gói tập"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["type"], "navigate")
        self.assertEqual(response.json["route"], "packages")
        answer.assert_called_once_with("Tôi muốn đăng ký gói tập", "member")

    def test_chat_requires_login(self):
        response = self.client.post(
            "/api/assistant/chat", json={"message": "Tôi muốn đăng ký gói tập"}
        )
        self.assertEqual(response.status_code, 401)

    def test_chat_abstains_without_index_for_knowledge_questions(self):
        with patch("assistant.chat.retrieve", side_effect=KnowledgeIndexNotReady("missing")), patch(
            "assistant.chat.get_generator"
        ) as get_generator:
            result = answer_question("MET là gì?", "member")

        self.assertEqual(result["type"], "abstain")
        self.assertEqual(result["evidence"], [])
        get_generator.assert_not_called()
