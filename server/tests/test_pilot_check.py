"""Private deployment diagnostics run against disposable data only."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import auth_db
import config
import pilot_check
from generation import local_assistant
from retrieval.reviewed_corpus import ReviewedCorpus


@pytest.mark.parametrize("origin",["http://example.org","https://*.example.org","https://a:b@example.org",
    "https://example.org:invalid","https://example.org/","https://example.org?query","https://example.org#frag",
    "https://example.org:0","https://a b.org","https:///bad"])
def test_invalid_origins(monkeypatch,origin):
    monkeypatch.setenv("ALLOW_REGISTRATION","false")
    monkeypatch.setenv("SESSION_COOKIE_SECURE","true")
    assert not pilot_check.valid_private_settings([origin])


def test_pilot_check(monkeypatch,tmp_path,capsys):
    path=tmp_path/"workspace.db"
    monkeypatch.setattr(auth_db,"DB_PATH",path)
    monkeypatch.setenv("PILOT_MODE","true")
    monkeypatch.setenv("ALLOW_REGISTRATION","false")
    monkeypatch.setenv("SESSION_COOKIE_SECURE","true")
    monkeypatch.setattr(config,"CORS_ORIGINS",["https://example.org:8443"])
    for key in ["SOURCE_REGISTER_PATH","DATASET_PATH","HUMAN_REVIEW_ONLY"]:
        monkeypatch.delenv(key,raising=False)
    mock={"/health/ready":(200,{"status":"ready",**ReviewedCorpus.for_workspace().coverage}),
          "/auth/registration":(200,{"open":False}),"/chats":(401,{"detail":"unauthorized"})}
    monkeypatch.setattr(pilot_check,"read_local",mock.__getitem__)
    monkeypatch.setattr(local_assistant,"current_digest",lambda:"local-test")
    assert not pilot_check.inspect_pilot()
    assert not path.exists()
    auth_db.init_db()
    assert pilot_check.inspect_pilot()
    mock["/chats"]=(200,{"chats":["private-example"]})
    assert not pilot_check.inspect_pilot()
    assert "private-example" not in capsys.readouterr().out
    mock["/chats"]=(401,{})
    monkeypatch.setenv("ALLOW_REGISTRATION","true")
    assert not pilot_check.inspect_pilot()
