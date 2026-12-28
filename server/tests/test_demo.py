import secrets
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import api
import demo


def test_private_demo(tmp_path, monkeypatch):
    origin = "https://demo.example.org"
    db = tmp_path / "demo" / "users.db"
    monkeypatch.setattr(demo, "DEMO_DB", db)
    monkeypatch.setattr(demo.auth_db, "DB_PATH", db)
    monkeypatch.setattr(demo.config, "CORS_ORIGINS", [origin])
    for key, value in dict(ALLOW_REGISTRATION="false", PILOT_MODE="true",
                           SESSION_COOKIE_SECURE="true", ASSISTANT_PROVIDER="sources").items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("DEMO_PASSWORD", raising=False)
    with pytest.raises(RuntimeError):
        demo.bootstrap()
    password = secrets.token_urlsafe(32)
    for _ in range(2):
        monkeypatch.setenv("DEMO_PASSWORD", password)
        demo.bootstrap()
    with TestClient(api.app, base_url=origin, headers={"X-Requested-With":"SamvidhanAI"}) as client:
        assert client.get("/auth/registration").json() == {"open": False}
        data = {"username":"pilot", "password":password}
        assert client.post("/auth/register", json=data).status_code == 403
        login = client.post("/auth/login", json=data)
        assert login.is_success and "secure" in login.headers["set-cookie"].lower()
        answer = client.post("/query", json={"query":"Article 14","compose":False})
        assert answer.json()["citations"][0]["section"] == "Article 14"
