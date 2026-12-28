"""Read-only private pilot checks. Run inside the API container after startup."""
import http.client
import json
import os
import sqlite3
from urllib.parse import urlsplit


def valid_private_settings(origins):
    if len(origins) != 1 or os.getenv("SESSION_COOKIE_SECURE") != "true" or os.getenv("ALLOW_REGISTRATION") != "false":
        return False
    try:
        value = origins[0]
        parts = urlsplit(value)
        return (parts.scheme == "https" and bool(parts.hostname) and parts.username is None
                and parts.port != 0 and not any(c.isspace() for c in value)
                and not any(c in value for c in "*?#\\") and not parts.path)
    except ValueError:
        return False


def read_local(path):
    conn = http.client.HTTPConnection("127.0.0.1",8000,timeout=6)
    try:
        conn.request("GET",path)
        response=conn.getresponse()
        return response.status,json.loads(response.read(32768))
    finally:
        conn.close()


def check_storage(path):
    with_ro = path.resolve().as_uri()+"?mode=ro"
    db=sqlite3.connect(with_ro,uri=True,timeout=5)
    try:
        return (db.execute("PRAGMA quick_check").fetchall()==[("ok",)]
                and not db.execute("PRAGMA foreign_key_check").fetchone()
                and {"user_id","matter_id","pinned","revision","messages"}.issubset(
                    row[1] for row in db.execute("PRAGMA table_info(chats)")))
    finally:
        db.close()


def inspect_pilot():
    import config
    import auth_db
    from generation import local_assistant
    from retrieval.reviewed_corpus import ReviewedCorpus
    def readiness():
        status,value=read_local("/health/ready")
        corpus=ReviewedCorpus.for_workspace()
        return (status==200 and value.get("status")=="ready" and bool(corpus.passages)
                and all(value.get(k)==v for k,v in corpus.coverage.items()))
    checks={
        "Private configuration":lambda: os.getenv("PILOT_MODE")=="true" and valid_private_settings(config.CORS_ORIGINS),
        "API and local catalog":readiness,
        "Closed registration":lambda: read_local("/auth/registration")== (200,{"open":False}),
        "Anonymous history blocked":lambda: read_local("/chats")[0]==401,
        "Database integrity and schema":lambda: check_storage(auth_db.DB_PATH),
        "Local Ollama model installed":lambda: bool(local_assistant.current_digest()),
    }
    passed=True
    for name,check in checks.items():
        try:
            ok=check()
        except (OSError, http.client.HTTPException, sqlite3.Error, ValueError, TypeError, KeyError, AttributeError):
            ok=False
        print("PASS" if ok else "FAIL",name)
        passed=passed and ok
    print("Private pilot only. External TLS, inference quality and legal review require separate checks.")
    return passed


if __name__=="__main__":
    raise SystemExit(0 if inspect_pilot() else 1)
