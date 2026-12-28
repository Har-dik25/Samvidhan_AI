from pathlib import Path
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import api
import auth_db


@pytest.fixture
def clients(tmp_path, monkeypatch):
    monkeypatch.setattr(auth_db, "DB_PATH", tmp_path / "workspace.db")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "true")
    with TestClient(api.app, base_url="https://testserver") as first, TestClient(api.app, base_url="https://testserver") as second:
        yield first, second


def signin(client, account):
    client.headers["X-Requested-With"] = "SamvidhanAI"
    response = client.post("/auth/register", json={"username": account, "password": "fixture-password"})
    assert response.status_code == 200
    cookie = response.headers["set-cookie"].lower()
    assert all(flag in cookie for flag in ("secure", "httponly", "samesite=strict"))
    return client.cookies[api.COOKIE]


def test_private_resources_and_revocation(clients):
    owner, other = clients
    for path in ("/matters", "/chats", "/stats"):
        assert owner.get(path).status_code == 401
    for path in ("/query", "/stream"):
        assert owner.post(path, headers={"X-Requested-With": "SamvidhanAI"}, json={"query": "fixture"}).status_code == 401
    token = signin(owner, "owner")
    signin(other, "other")
    matter_id = owner.post("/matters", json={"name": "Private fixture"}).json()["id"]
    path = "/matters/" + matter_id
    message = {"title": "Original", "messages": [{"role": "user", "content": "fixture"}]}
    chat_id = owner.post(path + "/chats", json=message).json()["id"]
    assert other.get(path).status_code == 404
    assert other.patch(path, json={"name": "Updated"}).status_code == 404
    assert other.delete(path).status_code == 404
    assert other.get(path + "/chats").status_code == 404
    assert other.get("/chats/" + chat_id).status_code == 404
    assert other.delete("/chats/" + chat_id).status_code == 404
    assert other.post("/chats", json={**message, "chat_id": chat_id}).status_code == 404
    assert other.post("/query", json={"query": "fixture", "matter_id": matter_id}).status_code == 404
    assert owner.get("/chats/" + chat_id).json()["title"] == "Original"
    assert owner.post("/auth/logout").status_code == 200
    assert owner.get("/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 401


def test_cookie_mutations_require_request_header_and_trusted_origin(clients):
    client, _ = clients
    signin(client, "csrf-fixture")
    assert client.post("/matters", headers={"Origin": "https://invalid.example"},
                       json={"name": "Fixture"}).status_code == 403
    del client.headers["X-Requested-With"]
    assert client.post("/matters", json={"name": "Fixture"}).status_code == 403
    assert client.get("/matters").json() == {"matters": []}


def test_upgrading_database_preserves_existing_chat(tmp_path, monkeypatch):
    db = tmp_path / "old.db"
    monkeypatch.setattr(auth_db, "DB_PATH", db)
    with sqlite3.connect(db) as conn:
        conn.executescript("""
          CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT, created_at TEXT);
          CREATE TABLE chats (id TEXT PRIMARY KEY, user_id INTEGER, title TEXT, messages TEXT, updated_at TEXT);
          INSERT INTO users VALUES (1,'owner','unused','2025-01-01');
          INSERT INTO chats VALUES ('old',1,'Earlier research','[]','2025-01-01');
        """)
    auth_db.init_db()
    auth_db.init_db()
    assert auth_db.get_user_chats(1)[0]["id"] == "old"
    assert auth_db.get_chat("old", 1)["matter_id"] is None

def test_task_and_memo_scope_and_version_conflicts(clients):
    owner, other = clients
    signin(owner, "notes-owner")
    signin(other, "notes-other")
    matter = owner.post("/matters", json={"name": "Notes"}).json()["id"]
    base = "/matters/" + matter
    task = owner.post(base + "/tasks", json={"title": "Review", "due_date": "2026-05-17"}).json()["id"]
    assert owner.get("/planner").json()["tasks"][0]["id"] == task
    assert other.get("/planner").json()["tasks"] == []
    assert owner.get("/planner?offset=-1").status_code == 422
    assert other.get(base + "/tasks").status_code == 404
    assert other.post(base + "/tasks", json={"title": "Invalid"}).status_code == 404
    assert other.patch(base + "/tasks/" + task, json={"completed": True}).status_code == 404
    chat = owner.post(base + "/chats", json={"title": "Memo", "messages": []}).json()["id"]
    memo = "/chats/" + chat + "/memo"
    first = {"content": "reviewed fixture", "expected_version": 0}
    assert owner.post(memo, json=first).status_code == 201
    assert owner.post(memo, json=first).status_code == 409
    assert owner.post(memo, json={"content": "revision two", "expected_version": 1}).status_code == 201
    assert other.post(memo, json=first).status_code == 404
    assert other.get(memo).status_code == 404
    assert owner.get(memo + "?version=1").json()["content"] == first["content"]
    assert owner.delete(base).status_code == 200
    assert owner.get(memo).status_code == 404


def test_session_guard_and_private_dashboard(clients):
    owner, other = clients
    signin(owner, "desk-owner")
    signin(other, "desk-other")
    me = owner.get("/auth/me").json()
    assert owner.get("/dashboard", headers={"X-Workspace-User": str(me["user_id"] + 10)}).status_code == 401
    session = owner.get("/auth/sessions").json()["sessions"][0]
    assert session["current"]
    assert other.delete("/auth/sessions/" + session["id"]).status_code == 404
    assert owner.get("/dashboard").json()["chats"] == []
    chat = owner.post("/chats", json={"chat_id":"local-fixture", "expected_revision":0,"title":"Test", "messages":[]})
    assert chat.status_code == 200
    assert owner.post("/chats", json={"chat_id":"local-fixture", "expected_revision":0,"title":"Changed", "messages":[]}).status_code == 409
    assert other.get("/dashboard").json()["chats"] == []
    assert owner.patch("/chats/local-fixture", json={"archived": True}).status_code == 200
    assert owner.get("/chats?archived=true").json()["chats"][0]["title"] == "Test"


def test_corrections_and_missing_source_data(clients):
    owner, other = clients
    signin(owner, "source-owner")
    signin(other, "source-other")
    assert owner.post("/corrections", json={"category":"coverage","comment":"fixture"}).status_code == 422
    assert owner.post("/corrections", json={"category":"coverage","comment":"fixture","consent":True}).status_code == 201
    assert other.get("/corrections").json()["corrections"] == []
    assert owner.get("/sources/unknown-fixture").status_code == 404
    assert owner.post("/saved", json={"citation_id":"unknown-fixture"}).status_code == 404


def test_closed_pilot_registration_and_source_canonicalization(clients, monkeypatch):
    owner, other = clients
    signin(owner, "pilot-user")
    monkeypatch.setenv("ALLOW_REGISTRATION", "false")
    assert other.get("/auth/registration").json() == {"open": False}
    denied = other.post("/auth/register", headers={"X-Requested-With":"SamvidhanAI"},
                        json={"username":"new","password":"test-password"})
    assert denied.status_code == 403
    fake = {"role":"assistant", "content":"No evidence",
            "sources":[{"citation_id":"missing","source_url":"https://example.com/invalid"}]}
    chat = owner.post("/chats",json={"title":"Source test","messages":[fake]}).json()
    saved = owner.get("/chats/" + chat["id"]).json()
    assert saved["messages"][0]["sources"] == []


def test_private_mode_rejects_insecure_origin(monkeypatch):
    monkeypatch.setenv("PILOT_MODE", "true")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "true")
    monkeypatch.setenv("ALLOW_REGISTRATION", "false")
    monkeypatch.setattr(api.config, "CORS_ORIGINS", ["http://pilot.example.org"])
    with pytest.raises(RuntimeError, match="HTTPS"):
        with TestClient(api.app):
            pass


def test_history_metadata_pagination_and_scope(clients):
    owner,other=clients
    path="/history/search"
    assert owner.post(path,json={}).status_code==403
    assert owner.post(path,json={},headers={"X-Requested-With":"SamvidhanAI"}).status_code==401
    signin(owner,"history-owner")
    signin(other,"history-other")
    case=owner.post("/matters",json={"name":"Private matter"}).json()["id"]
    for title in ("One","Two","Three"):
        created=owner.post("/chats",json={"title":title,"messages":[{"role":"assistant","content":"word %_ only"}]}).json()
        if title=="One":
            owner.patch("/chats/"+created["id"],json={"pinned":True}).raise_for_status()
    owner.post("/matters/"+case+"/chats",json={"title":"Scoped","messages":[]}).raise_for_status()
    first=owner.post(path,json={"query":"WORD %_","limit":2}).json()
    assert first["has_more"] and [r["title"] for r in first["chats"]]==["One","Three"]
    assert all("messages" not in row for row in first["chats"])
    last=owner.post(path,json={"limit":2,"offset":2}).json()
    assert not last["has_more"] and [r["title"] for r in last["chats"]]==["Two"]
    assert not owner.post(path,json={"query":"%unknown"}).json()["chats"]
    assert owner.post(path,json={"matter_id":case}).json()["chats"][0]["title"]=="Scoped"
    assert other.post(path,json={"matter_id":case}).status_code==404
    assert not other.post(path,json={"query":"word"}).json()["chats"]
    assert owner.post(path,json={"limit":500}).status_code==422
