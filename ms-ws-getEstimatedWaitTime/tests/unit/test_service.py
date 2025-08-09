import os
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

# ----------------------------------------------------------------------
# Environment Setup: Ensure all required variables are set before import
# ----------------------------------------------------------------------
os.environ["env"] = "test"
os.environ["client_id"] = "dummy_client_id"
os.environ["client_secret"] = "dummy_client_secret"
os.environ["url_generation_token_waittime"] = "http://dummy-token-url"
os.environ["url_api_waittime"] = "http://dummy-api-url"
os.environ["expiration_duration"] = "3600"

from app.main import app
from app.common.utils import cached_tokens
from datetime import datetime, timedelta, timezone


client = TestClient(app)

# ==================== Fixtures & Mocks ====================


@pytest.fixture
def mock_token(monkeypatch):
    """Mock token generation to avoid real HTTP calls."""
    dummy_token = {
        'access_token': 'mocked_token',
        'expires_at': datetime.now(timezone.utc) - timedelta(minutes=1)
    }
    monkeypatch.setitem(cached_tokens, 'token_purecloud', dummy_token)

    mock_token_response = MagicMock()
    mock_token_response.status_code = 200
    mock_token_response.json.return_value = {"access_token": "mocked_token"}

    monkeypatch.setattr("requests.post", lambda *a, **kw: mock_token_response)


@pytest.fixture
def mock_successful_waittime(monkeypatch):
    """Mock the estimated wait time API response."""
    mock_waittime_response = MagicMock()
    mock_waittime_response.status_code = 200
    mock_waittime_response.json.return_value = {
        "results": [{"formula": "BEST", "estimatedWaitTimeSeconds": -1}]
    }
    mock_waittime_response.text = str(mock_waittime_response.json.return_value)
    monkeypatch.setattr("requests.get", lambda *a, **kw: mock_waittime_response)


@pytest.fixture
def mock_failed_waittime(monkeypatch):
    """Mock a failed wait time API response."""
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = "Internal Server Error"
    mock_response.raise_for_status.side_effect = Exception("API error")
    monkeypatch.setattr("requests.get", lambda *a, **kw: mock_response)


# -------------------
# Test Classes
# -------------------

class TestHealth:
    def test_health_check(self):
        response = client.get("/")
        assert response.status_code == 200
        assert response.json() == {}


class TestEstimatedWaitTimeEndpoint:

    def test_successful_wait_time(self, mock_token, mock_successful_waittime):
        response = client.get(
            "/getEstimatedWaitTime/56727677-510c-4000-bf7e-1c87003656ed",
            headers={
                "x-correlation-id": "test-corr-id",
                "ApplicationCodeParcours": "ABC123"
            }
        )
        assert response.status_code == 200
        assert "results" in response.json()
        assert response.json()["results"][0]["estimatedWaitTimeSeconds"] == -1

    def test_missing_headers(self, mock_token, mock_successful_waittime):
        response = client.get("/getEstimatedWaitTime/56727677-510c-4000-bf7e-1c87003656ed")
        assert response.status_code == 200  # Should still succeed with defaults
        assert "results" in response.json()

    def test_error_in_token_generation(self, monkeypatch):
        def fail_token(*args, **kwargs):
            raise ConnectionError("Token service failed")

        monkeypatch.setattr("app.common.utils.generate_oauth_token", fail_token)

        response = client.get("/getEstimatedWaitTime/56727677-510c-4000-bf7e-1c87003656ed")
        assert response.status_code == 500
        assert "Token service failed" in response.json()["detail"]
        
    def test_error_in_waittime_api(self, mock_token, monkeypatch):
        def raise_error(*args, **kwargs):
            raise ConnectionError("Token service failed")


        monkeypatch.setattr("requests.get", raise_error)
        response = client.get("/getEstimatedWaitTime/56727677-510c-4000-bf7e-1c87003656ed")
        assert response.status_code == 500

    def test_token_cache_usage(self, monkeypatch):
        from datetime import datetime, timedelta, timezone
        from app.common.utils import cached_tokens

        # Simulate valid cached token
        cached_tokens["token_purecloud"] = {
            "access_token": "cached_token",
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10)
        }

        mock_waittime_response = MagicMock()
        mock_waittime_response.status_code = 200
        mock_waittime_response.json.return_value = {
            "results": [{"formula": "BEST", "estimatedWaitTimeSeconds": 5}]
        }
        mock_waittime_response.text = str(mock_waittime_response.json.return_value)
        monkeypatch.setattr("requests.get", lambda *a, **kw: mock_waittime_response)

        response = client.get("/getEstimatedWaitTime/56727677-510c-4000-bf7e-1c87003656ed")
        assert response.status_code == 200
        assert response.json()["results"][0]["estimatedWaitTimeSeconds"] == 5

    def test_invalid_queue_id(self, monkeypatch):
        def mock_requests_get(url, headers):
            class MockResponse:
                def json(self):
                    return {"error": "Invalid queue ID"}
                @property
                def text(self): return '{"error": "Invalid queue ID"}'
                @property
                def status_code(self): return 400
            return MockResponse()

        monkeypatch.setattr("requests.get", mock_requests_get)

        response = client.get("/getEstimatedWaitTime/a")
        assert response.status_code == 500  
        assert "Internal error" in response.json()["detail"]

    def test_empty_queue_id_returns_404(self):
        response = client.get("/getEstimatedWaitTime/")
        assert response.status_code == 404
    
    def test_token_generation_missing_access_token(self, monkeypatch):
        from app.common.utils import cached_tokens

        cached_tokens.clear()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {}  # No "access_token"
        
        monkeypatch.setattr("requests.post", lambda *a, **kw: mock_response)

        response = client.get("/getEstimatedWaitTime/12345")
        assert response.status_code == 500
        assert "access_token" not in response.json()

    def test_waittime_api_returns_non_json(self, monkeypatch, mock_token):
        def broken_json_response(*args, **kwargs):
            class BadResponse:
                def json(self): raise ValueError("Not a JSON")
                @property
                def text(self): return "Not a JSON"
                @property
                def status_code(self): return 200
            return BadResponse()

        monkeypatch.setattr("requests.get", broken_json_response)

        response = client.get("/getEstimatedWaitTime/12345")
        assert response.status_code == 500
        assert "Internal error" in response.json()["detail"]