from src.app import create_app
from src.utils import estimate_effort, normalize_slug


def test_health_endpoint():
    app = create_app()
    client = app.test_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "service": "sdlc-agent-governance"}


def test_estimate_endpoint():
    app = create_app()
    client = app.test_client()

    response = client.post(
        "/api/estimate",
        json={"project": "Copilot Demo", "items": ["plan", "build", "review"]},
    )

    body = response.get_json()
    assert response.status_code == 200
    assert body["project_slug"] == "copilot-demo"
    assert body["effort"] == {"items": 3, "story_points": 9, "hours": 12}
    assert "Estimated 9 story points" in body["summary"]


def test_root_endpoint():
    app = create_app()
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert "SDLC agent governance" in response.get_json()["message"]


def test_utils_helpers():
    assert normalize_slug("  SDLC Agent Governance!  ") == "sdlc-agent-governance"
    assert estimate_effort([]) == {"items": 0, "story_points": 1, "hours": 2}
