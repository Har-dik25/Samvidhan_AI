"""Boot the temporary, single-account Render demo. Never use a real workspace."""
import os
from pathlib import Path

import uvicorn

import auth_db
import config
from pilot_check import valid_private_settings

DEMO_DB = Path("/tmp/samvidhan-demo/users.db")

def bootstrap():
    secret = os.environ.pop("DEMO_PASSWORD", "")
    if (not valid_private_settings(config.CORS_ORIGINS)
            or os.getenv("PILOT_MODE") != "true"
            or os.getenv("ASSISTANT_PROVIDER") != "sources"
            or auth_db.DB_PATH != DEMO_DB
            or not 24 <= len(secret.encode()) <= 72):
        raise RuntimeError("Invalid private demo settings")
    auth_db.DB_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    auth_db.init_db()
    if not auth_db.create_user("pilot", secret) and not auth_db.authenticate_user("pilot", secret)[0]:
        raise RuntimeError("Demo account configuration mismatch")


if __name__ == "__main__":
    bootstrap()
    uvicorn.run("api:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), access_log=False)
