"""Time checked source previews and exact repeat selections on public inputs."""
import json
import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter

from fastapi.testclient import TestClient

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"server"))


def run():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(AUTH_DB_PATH=str(Path(folder)/"probe.db"),SESSION_COOKIE_SECURE="false",
                          ALLOW_REGISTRATION="true",PILOT_MODE="false",ASSISTANT_PROVIDER="ollama")
        import api
        with TestClient(api.app,headers={"X-Requested-With":"SamvidhanAI"}) as client:
            signup=client.post("/auth/register",json={"username":"timing","password":"disposable-example"})
            signup.raise_for_status()
            user=signup.json()["user_id"]
            for q,act,section in [("What is a temporary injunction?","sra","Section 37"),
                                  ("Sale by description","sga","Section 15"),
                                  ("What makes a contract valid?","ica","Section 10")]:
                body={"query":q,"extractive":True,"reuse_selection":True}
                query=api.QueryRequest(**body)
                start=perf_counter()
                stream=api.answer_events(api.research(query,user),query,user)
                preview=next(e for e in stream if e["type"]=="source_preview")
                elapsed=perf_counter()-start
                stream.close()
                assert preview["citations"][0]["act_id"]==act and preview["citations"][0]["section"]==section
                timings=[]
                first=None
                for repeat in (False,True):
                    start=perf_counter()
                    response=client.post("/query",json=body)
                    timings.append(round(perf_counter()-start,3))
                    response.raise_for_status()
                    answer=response.json()
                    assert answer.get("composition")=="selected",answer.get("composition")
                    assert answer["metrics"].get("reused_selection",False)==repeat
                    assert answer["citations"]==preview["citations"]
                    if repeat:
                        assert answer["answer"]==first["answer"] and answer["claims"]==first["claims"]
                    first=answer
                print(json.dumps(dict(question=q,preview_ms=round(1000*elapsed,2),
                                      first_s=timings[0],repeat_s=timings[1])),flush=True)


if __name__=="__main__":
    run()
