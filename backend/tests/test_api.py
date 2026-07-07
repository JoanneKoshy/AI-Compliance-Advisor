from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_analyze_project():
    response = client.post(
        "/api/v1/analyze-project",
        json={
            "name": "TestApp",
            "description": "A SaaS platform collecting user emails in California with AI recommendations.",
            "regions": ["US-CA"],
            "uses_ai": True,
            "processes_personal_data": True,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"]
    assert data["project"]["name"] == "TestApp"
    assert len(data["recommendations"]) > 0
