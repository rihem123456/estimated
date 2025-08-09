import os
import pytest
from fastapi.testclient import TestClient
import httpx

# ==================== Environment Setup ====================
mockoon_url = os.getenv("MOCKOON_URL")
os.environ["env"] = "test"
os.environ["client_id"] = "dummy_client_id"
os.environ["client_secret"] = "dummy_client_secret"
os.environ["url_generation_token_waittime"] = f"{mockoon_url}/token"
os.environ["url_api_waittime"] = f"{mockoon_url}/api/v2"
os.environ["expiration_duration"] = "300"

from app.main import app


# ==================== Fixtures ====================

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture(autouse=True)
def reset_globals():
    import app.common.utils
    app.common.utils.cached_tokens.clear()
    os.environ["env"] = "test"


# ==================== Test Classes ====================

class TestHealthCheckIntegration:
    def test_health_check(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert response.json() == {}


class TestGetEstimatedWaitTimeIntegration:
    def test_success(self, client):
        # succes
        response = client.get("/getEstimatedWaitTime/56727677-510c-4000-bf7e-1c87003656ed")
        assert response.status_code == 200
        data = response.json()
        assert "estimatedWaitTimeSeconds" in data["results"][0]

    def test_invalid_queueid(self, client):
        response = client.get(
            "/getEstimatedWaitTime/a",
            headers={
                "x-correlation-id": "corr-123",
                "ApplicationCodeParcours": "my-app",
            },
        )

        print("Response status:", response.status_code)
        print("Response body:", response.text)
        print("Response headers:", response.headers)

        direct_response = httpx.get(
            f"{mockoon_url}/api/v2/routing/queues/a/estimatedwaittime",
            headers={
                "Authorization": "Bearer dummy_token",
                "Content-Type": "application/json"
            }
        )
        print("\nDirect Mockoon call:")
        print("Status:", direct_response.status_code)
        print("Body:", direct_response.text)

        assert response.status_code == 500
        data = response.json()
        assert "The specified queueId is not valid" in data["detail"]

    def test_missing_headers(self, client):
        """Test API behavior when optional headers are missing"""
        response = client.get("/getEstimatedWaitTime/56727677-510c-4000-bf7e-1c87003656ed")
        assert response.status_code == 200
        data = response.json()
        assert "estimatedWaitTimeSeconds" in data["results"][0]

class TestTokenGenerationIntegration:

    def test_token_success_integration(self):
        payload = {
            "grant_type": "refresh_token",
            "client_id": "dummy_client_id",
            "client_secret": "dummy_client_secret",
            "refresh_token": "dummy_refresh_token",
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        response = httpx.post(f"{mockoon_url}/token", data=payload, headers=headers)
        print("celuila2", response.text)
        assert response.status_code == 200
        assert "access_token" in response.text

    def test_token_failure_direct(self):
        payload = {
            "grant_type": "refresh_token",
            "client_id": "invalid_client_id",
            "client_secret": "dummy_client_secret",
            "refresh_token": "dummy_refresh_token",
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        response = httpx.post(f"{mockoon_url}/token", data=payload, headers=headers)
        assert response.status_code == 500
        assert "Error" in response.text
