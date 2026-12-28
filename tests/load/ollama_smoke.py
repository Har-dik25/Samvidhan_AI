"""Run fixed public questions via an isolated API process and local Ollama."""
import os
from pathlib import Path
import sys
import tempfile

from fastapi.testclient import TestClient

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'server'))


def run():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(AUTH_DB_PATH=str(Path(folder)/"temporary.db"), ASSISTANT_PROVIDER="ollama",
                          SESSION_COOKIE_SECURE="false", ALLOW_REGISTRATION="true", PILOT_MODE="false")
        import api
        if "--trace" in sys.argv:
            generate = api.local_assistant.generate
            def trace(*args):
                payload = generate(*args)
                print("Synthetic probe only", repr(payload)[:520], flush=True)
                return payload
            api.local_assistant.generate = trace
        with TestClient(api.app,headers={"X-Requested-With":"SamvidhanAI"}) as client:
            status=api.local_assistant.model_status()
            print(status,flush=True)
            assert status["available"]
            client.post("/auth/register",json={"username":"smoke-user","password":"temporary-local-test"}).raise_for_status()
            count=0
            fast = "--extractive" in sys.argv
            for q,act,section in [
                ("Explain Article 21 in simple words","constitution","Article 21"),
                ("How much time does RTI Section 7 allow for a reply?","rti","Section 7"),
                ("What makes a contract valid?","ica","Section 10"),
                ("What is primary evidence?","bsa","Section 57"),
            ]:
                response=client.post("/query",json={"query":q,"extractive":fast})
                response.raise_for_status()
                answer=response.json()
                print(q,answer.get("composition"),round(answer["metrics"]["time"],1),
                      answer["answer"].splitlines()[0],flush=True)
                source=answer["citations"][0]
                assert source["act_id"]==act and source["section"]==section
                assert source["citation_id"] in answer["claims"][0]["citation_ids"]
                if act=="rti":
                    assert all(word in answer["answer"].lower() for word in ("life or liberty","48 hours","30 days"))
                if fast and answer.get("composition")=="selected":
                    assert source["text"] in answer["answer"]
                    assert answer["claims"][-1]["citation_ids"] == [source["citation_id"]]
                if not fast and answer.get("composition")=="generated":
                    claim=answer["claims"][0]
                    assert claim["kind"]=="model_explanation"
                    assert claim["text"] != answer["source_notes"][0]["text"]
                    assert claim["text"] in answer["answer"]
                count+=answer.get("composition")==("selected" if fast else "generated")
            print(count,"selected excerpts" if fast else "generated explanations","out of 4. This is a smoke test, not a quality score.")
            if count != 4:
                raise SystemExit("Smoke criteria not met")


if __name__=="__main__":
    run()
