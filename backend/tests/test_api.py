"""Smoke-test the scaffold through its FastAPI entry point."""

from fastapi.testclient import TestClient

from app.main import app


def test_openapi_declares_project_title() -> None:
    with TestClient(app) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "FixMyBlock Philly"
