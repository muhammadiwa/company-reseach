from fastapi.testclient import TestClient

from src.api.app import app


client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "message": "Service is healthy.",
        "data": {"status": "ok"},
    }
