"""Verify Stage 12 deployment config invariants without making live cloud requests."""

import json
import re
import tomllib
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from app.classify import load_classifier
from app.config import Settings
from ml.clip import CHECKPOINT_REVISION, CHECKPOINT_SHA256

ROOT = Path(__file__).resolve().parents[2]


def test_prod_deploy_configs_reject_wildcard_allowed_origins():
    fly_config = tomllib.loads((ROOT / "fly.toml").read_text(encoding="utf-8"))
    origins = fly_config["env"]["ALLOWED_ORIGINS"]
    assert "*" not in origins
    assert "vercel.app" in origins

    env_example = (ROOT / ".env.example").read_text(encoding="utf-8")
    for line in env_example.splitlines():
        if line.startswith("ALLOWED_ORIGINS="):
            assert "*" not in line

    compose = (ROOT / "deploy/docker-compose.yml").read_text(encoding="utf-8")
    assert "ALLOWED_ORIGINS" in compose
    assert "ALLOWED_ORIGINS: *" not in compose

    for bad_origins in ("*", "https://*.vercel.app"):
        with pytest.raises(ValidationError):
            Settings(allowed_origins=bad_origins)


def test_dockerfile_exposes_8000_uses_cpu_wheels_and_excludes_local_weights_and_data():
    dockerfile = ROOT / "backend/Dockerfile"
    assert dockerfile.is_file()
    text = dockerfile.read_text(encoding="utf-8")

    assert "EXPOSE 8000" in text
    assert "https://download.pytorch.org/whl/cpu" in text
    assert "USER appuser" in text
    assert f"ADD --checksum=sha256:{CHECKPOINT_SHA256}" in text
    assert f"/resolve/{CHECKPOINT_REVISION}/" in text

    copy_lines = [
        line.strip() for line in text.splitlines() if line.strip().upper().startswith("COPY ")
    ]
    public_checkpoint = (
        "COPY --from=checkpoint --chmod=0444 "
        "/open_clip_model.safetensors /opt/open_clip_model.safetensors"
    )
    assert public_checkpoint in copy_lines
    copy_lines.remove(public_checkpoint)
    for line in copy_lines:
        lowered = line.lower()
        assert "data/" not in lowered
        assert "models/" not in lowered
        for ext in (".safetensors", ".pt", ".pth", ".bin"):
            assert ext not in lowered

    dockerignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")
    for ignored in ("data/", "models/", "*.safetensors", "*.pilot.jsonl", ".env"):
        assert ignored in dockerignore


def test_weekly_refresh_workflow_uses_cron_and_database_url_secret():
    workflow_path = ROOT / ".github/workflows/weekly-refresh.yml"
    assert workflow_path.is_file()
    raw = workflow_path.read_text(encoding="utf-8")
    parsed = yaml.safe_load(raw)

    # PyYAML parses bare `on:` as boolean True unless quoted.
    triggers = parsed.get(True) or parsed.get("on")
    assert "schedule" in triggers
    assert triggers["schedule"][0]["cron"] == "0 6 * * 0"

    assert "secrets.DATABASE_URL" in raw
    assert not re.search(r"postgresql://\S+", raw)
    assert "pipeline.refresh_311" in raw


def test_frontend_and_fly_deploy_configs_match_stage12_plan():
    fly_config = tomllib.loads((ROOT / "fly.toml").read_text(encoding="utf-8"))
    assert fly_config["build"]["dockerfile"] == "backend/Dockerfile"
    assert fly_config["http_service"]["internal_port"] == 8000
    assert fly_config["vm"][0]["memory"] == "1gb"
    assert fly_config["swap_size_mb"] == 512
    assert fly_config["env"]["ALLOW_MODEL_DOWNLOAD"] == "true"

    vercel = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    frontend = vercel["services"]["frontend"]
    assert (frontend["root"], frontend["outputDirectory"]) == ("frontend", "dist")
    assert frontend["buildCommand"] == "VITE_API_BASE_URL=/api npm run build"
    api = vercel["services"]["api"]
    assert (api["runtime"], api["entrypoint"]) == ("container", "backend/Dockerfile#vercel")
    assert vercel["rewrites"][0] == {"source": "/api/(.*)", "destination": {"service": "api"}}

    pages_text = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
    assert "VITE_BASE_PATH" in pages_text
    assert "frontend/dist" in pages_text


def test_allow_model_download_flag_triggers_hub_load_without_local_checkpoint(monkeypatch):
    seen = {}

    class FakeModel:
        def requires_grad_(self, _flag):
            return self

    def fake_load_model(model_id, pretrained, *, checkpoint=None):
        seen["checkpoint"] = checkpoint
        return FakeModel(), lambda img: img, lambda texts: texts

    monkeypatch.setattr("app.classify.load_model", fake_load_model)
    monkeypatch.setattr(
        "app.classify.encode_prompts", lambda _m, _t, prompts: dict.fromkeys(prompts)
    )

    # Disabled cleanly when local checkpoint is absent and download is off
    offline = Settings(allow_model_download=False, model_path=None, fixmyblock_root=None)
    assert load_classifier(offline) is None

    # Enabled cleanly when allow_model_download=True
    online = Settings(allow_model_download=True, model_path=None, fixmyblock_root=None)
    clf = load_classifier(online)
    assert clf is not None
    assert seen["checkpoint"] is None


def test_vercel_neon_binding_uses_direct_database_url_as_fallback(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_URL_NON_POOLING", "postgresql://neon.invalid/db")
    assert (
        Settings(_env_file=None).database_url.get_secret_value() == "postgresql://neon.invalid/db"
    )
    monkeypatch.setenv("DATABASE_URL", "postgresql://custom.invalid/db")
    assert (
        Settings(_env_file=None).database_url.get_secret_value() == "postgresql://custom.invalid/db"
    )
    assert Settings(database_url=None).database_url is None
