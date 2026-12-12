import unittest
from unittest.mock import patch
from redis.exceptions import ConnectionError as RedisConnectionError
from src.app import app

class VisitCounterApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    @patch("src.app.redis_client.get", return_value="7")
    def test_root_returns_service_and_count(self, mock_get):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["total_visits"], 7)

    @patch("src.app.redis_client.ping", return_value=True)
    def test_health_is_healthy_when_redis_responds(self, mock_ping):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "healthy")

    @patch("src.app.redis_client.incr", return_value=8)
    def test_visits_increments_counter(self, mock_incr):
        response = self.client.get("/visits")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["visits"], 8)
        mock_incr.assert_called_once()

    @patch("src.app.redis_client.incr", side_effect=RedisConnectionError("offline"))
    def test_visits_returns_503_when_redis_is_unavailable(self, mock_incr):
        response = self.client.get("/visits")
        self.assertEqual(response.status_code, 503)
        self.assertIn("error", response.get_json())

    @patch("src.app.redis_client.ping", side_effect=RedisConnectionError("offline"))
    def test_health_returns_503_when_redis_is_unavailable(self, mock_ping):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["status"], "unhealthy")

if __name__ == "__main__":
    unittest.main()
