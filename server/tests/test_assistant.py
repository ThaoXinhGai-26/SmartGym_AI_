from unittest.mock import Mock, patch

from tests.support import GymMasterTestCase

class AssistantApiTests(GymMasterTestCase):

    def test_embedding_model_check_is_manager_only(self):
        self.login("nguoitap@gym.vn")
        response = self.client.post("/api/assistant/model-check")
        self.assertEqual(response.status_code, 403)

    @patch("starter.app.get_embedding_provider")
    def test_manager_can_check_embedding_model(self, get_provider):
        provider = Mock()
        provider.check.return_value = {
            "provider": "embeddinggemma2",
            "status": "ready",
            "dimension": 768,
        }
        get_provider.return_value = provider
        self.login("quanly@gym.vn")

        response = self.client.post("/api/assistant/model-check")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "ready")
        provider.check.assert_called_once_with()

    @patch("starter.app.get_embedding_provider")
    def test_embedding_endpoint_returns_query_vector(self, get_provider):
        provider = Mock()
        provider.embed_query.return_value = [0.25, 0.75]
        get_provider.return_value = provider
        self.login("nguoitap@gym.vn")

        response = self.client.post(
            "/api/assistant/embeddings",
            json={"text": "Tôi muốn xem lịch tập", "mode": "query"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["dimension"], 2)
        self.assertEqual(response.json["embedding"], [0.25, 0.75])
        provider.embed_query.assert_called_once_with("Tôi muốn xem lịch tập")

    def test_embedding_endpoint_rejects_oversized_input(self):
        self.login("quanly@gym.vn")
        response = self.client.post(
            "/api/assistant/embeddings",
            json={"text": "x" * 12001},
        )
        self.assertEqual(response.status_code, 413)

