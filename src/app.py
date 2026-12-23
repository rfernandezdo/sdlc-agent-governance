"""Flask application used in the SDLC agent governance."""

from __future__ import annotations

from flask import Flask, request

from .utils import estimate_effort, normalize_slug


def create_app() -> Flask:
    """Application factory for the demo service."""
    app = Flask(__name__)

    @app.get("/")
    def index() -> tuple[dict[str, str], int]:
        return {
            "message": "SDLC agent governance is running.",
            "purpose": "Show planning, development, review, CI/CD and security with agent governance controls.",
        }, 200

    @app.get("/health")
    def health() -> tuple[dict[str, str], int]:
        return {"status": "ok", "service": "sdlc-agent-governance"}, 200

    @app.post("/api/estimate")
    def estimate() -> tuple[dict[str, object], int]:
        payload = request.get_json(silent=True) or {}
        items = payload.get("items", [])
        project_name = payload.get("project", "SDLC Agent Governance")
        effort = estimate_effort(items)

        response = {
            "project": project_name,
            "project_slug": normalize_slug(project_name),
            "effort": effort,
            "summary": f"Estimated {effort['story_points']} story points for {effort['items']} items.",
        }
        return response, 200

    @app.get("/api/stories")
    def stories() -> tuple[dict[str, list[dict[str, object]]], int]:
        return {
            "stories": [
                {
                    "id": "US-001",
                    "title": "As a presenter, I want a demo repo with governance so that I can explain SDLC practices.",
                    "acceptance": [
                        "The repository includes PR templates and CODEOWNERS.",
                        "The CI workflow runs lint, tests and build.",
                        "The demo script covers planning, development, review, CI/CD, security and agent mode.",
                    ],
                }
            ]
        }, 200

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
