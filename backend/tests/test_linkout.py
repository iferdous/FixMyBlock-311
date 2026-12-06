"""Verify official Philly311 link-out config, non-filing URL behavior, and portal labels."""

from io import BytesIO
from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.classify import Classifier
from app.config import Settings
from app.main import create_app, get_classifier
from app.routing import PORTAL_CATEGORY_NAMES, official_report_url, resident_routes


def test_official_311_form_url_config_is_https_and_rejects_http():
    settings = Settings()
    assert settings.official_311_form_url.startswith("https://")
    assert urlsplit(settings.official_311_form_url).hostname == "iframe.publicstuff.com"

    with pytest.raises(ValueError, match="HTTPS"):
        Settings(official_311_form_url="http://iframe.publicstuff.com/#?client_id=242")


def test_all_eight_routes_have_verified_portal_labels_and_what_happens_next():
    routes = resident_routes()
    assert set(routes) == set(PORTAL_CATEGORY_NAMES)
    for category_id, route in routes.items():
        assert route.portal_category == PORTAL_CATEGORY_NAMES[category_id]
        assert route.what_happens_next
        assert route.source_url.startswith("https://www.phila.gov/")


def test_classify_returns_verified_report_url_and_portal_category(monkeypatch):
    monkeypatch.setattr("app.main.load_classifier", lambda settings: None)
    settings = Settings()
    application = create_app(settings)
    application.dependency_overrides[get_classifier] = lambda: Classifier(
        lambda _image: [("abandoned_vehicle", 0.88), ("pothole", 0.08), ("sidewalk", 0.04)],
        "test note",
        30,
    )

    buf = BytesIO()
    Image.new("RGB", (32, 32), "grey").save(buf, "JPEG")
    with TestClient(application) as client:
        response = client.post(
            "/classify",
            files={"photo": ("demo.jpg", buf.getvalue(), "image/jpeg")},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["report_url"] == official_report_url(settings.official_311_form_url)
    assert urlsplit(payload["report_url"]).hostname == "iframe.publicstuff.com"
    assert payload["portal_category"] == "Abandoned Automobile"
    assert payload["predictions"][0]["portal_category"] == "Abandoned Automobile"
    assert payload["predictions"][1]["portal_category"] == "Pothole Repair"
