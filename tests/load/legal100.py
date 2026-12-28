"""Run a public, fixed regression set through the authenticated API without using the user's database."""
import argparse
import json
import os
from pathlib import Path
import statistics
import sys
import tempfile
from time import perf_counter

from fastapi.testclient import TestClient

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "server"))


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["sources", "select", "write"], default="select")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    cases = json.loads((HERE / "legal100.json").read_text("utf8"))
    assert len(cases) == len({row[0] for row in cases}) == 100
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(AUTH_DB_PATH=str(Path(folder)/"test.db"), ASSISTANT_PROVIDER="ollama",
                          SESSION_COOKIE_SECURE="false", ALLOW_REGISTRATION="true", PILOT_MODE="false")
        import api
        results = []
        # Record timings only, without retaining rejected content. This wrapper is
        # confined to the single-request benchmark and delegates every call.
        calls=[]
        failures=[]
        model_times=[]
        if args.mode=="write":
            from generation import grounded_answer
            transport=api.local_assistant.request
            def profile_request(host,path,payload=None):
                result=transport(host,path,payload)
                if payload is not None:
                    model_times.append({k:result.get(k,0) for k in (
                        "prompt_eval_count","eval_count","prompt_eval_duration","eval_duration","load_duration")})
                return result
            api.local_assistant.request=profile_request
            verify=grounded_answer.safe_paragraph
            def record_guard(text,source,note):
                accepted=verify(text,source,note)
                if not accepted:
                    if not isinstance(text,str) or not 16<=len(text.strip())<=610:
                        reason="shape or clause boundary"
                    elif grounded_answer.UNSAFE.search(text):
                        reason="unsafe assertion or reference"
                    elif grounded_answer.numbers(text)!=grounded_answer.numbers(note):
                        reason="quantity changed"
                    elif not grounded_answer.retains_scope(text,source,note):
                        reason="legal scope changed"
                    else:
                        reason="evidence or provision check"
                    failures.append(reason)
                return accepted
            grounded_answer.safe_paragraph=record_guard
            generate=api.local_assistant.generate
            def measured(instructions,data,schema):
                start=perf_counter()
                response=generate(instructions,data,schema)
                phase="review" if "items" in data else "write" if "notes" in data else "match"
                calls.append((phase,round(perf_counter()-start,3)))
                return response
            api.local_assistant.generate=measured
        with TestClient(api.app, headers={"X-Requested-With":"SamvidhanAI"}) as client:
            model = api.local_assistant.model_status() if args.mode!="sources" else None
            if model and not model["available"]:
                raise SystemExit("Local model unavailable")
            for i,(question,act,number,required) in enumerate(cases):
                if i%50==0:
                    client.cookies.clear()
                    client.post("/auth/register",json={"username":f"bench-{i}","password":"disposable-test-user"}).raise_for_status()
                calls.clear()
                failures.clear()
                model_times.clear()
                start = perf_counter()
                response = client.post("/query", json={"query":question, "compose":args.mode!="sources",
                                                       "extractive":args.mode=="select"})
                elapsed = round(perf_counter()-start,3)
                response.raise_for_status()
                answer = response.json()
                citations = answer["citations"]
                expected = ("Article " if act=="constitution" else "Section ") + number
                ids = {c["citation_id"] for c in citations}
                citation_ok = bool(ids) and all(c["act_id"]==act and c["section"]==expected
                    and c==api.rag.corpus.passages[c["citation_id"]].citation() for c in citations)
                claims = [c for c in answer["claims"] if c.get("kind")!="quotation"]
                linked = bool(claims) and all(c["text"] in answer["answer"] and c["citation_ids"]
                    and set(c["citation_ids"])<=ids for c in claims) and "[1]" in answer["answer"]
                text = " ".join(c["text"] for c in claims).casefold()
                missing = [w for w in required.split(";") if w.casefold() not in text]
                row = dict(id=i+1,question=question,expected=act+" "+number,citation_ok=citation_ok,
                           linked=linked,missing=missing,seconds=elapsed,outcome=answer.get("composition","lookup"),
                           citation_ids=sorted(ids),passed=bool(citation_ok and linked and not missing))
                if args.mode=="write":
                    row["phase_seconds"]=dict(calls)
                    row["stage"]=("review" if "review" in dict(calls) else "draft" if "write" in dict(calls) else "lookup")
                    row["inference"]=model_times.copy()
                    if row["outcome"]=="rejected":
                        row["reason"]=failures[0] if failures else {
                            "lookup":"protected cross-reference","draft":"invalid protected edit",
                            "review":"review rejected"}[row["stage"]]
                    else:
                        row["reason"]=row["outcome"]
                    row["claims"]=[c["text"] for c in claims]
                    row["rewritten"]=answer.get("composition")=="generated" and any(
                        c["kind"]=="model_explanation" for c in claims)
                results.append(row)
                if not row["passed"] or (i+1)%10==0:
                    print(i+1,row["outcome"],elapsed,missing,question,flush=True)
                if args.output:
                    report=dict(mode=args.mode, model=model, catalog=answer["corpus_version"],results=results,
                                threads=os.getenv("OLLAMA_NUM_THREAD","0") if model else None)
                    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
        times = sorted(r["seconds"] for r in results)
        passed=sum(r["passed"] for r in results)
        if args.mode=="write":
            print("Generated and passed",sum(r["passed"] and r["rewritten"] for r in results),
                  "Fallbacks",sum(not r["rewritten"] for r in results))
        print("Checks including source notes",passed,"median",statistics.median(times),"p95",times[94],
              {v:sum(r["outcome"]==v for r in results) for v in {r["outcome"] for r in results}})
        if passed!=100 or (args.mode=="select" and any(r["outcome"]!="selected" for r in results)) or (
                args.mode=="write" and not all(r["rewritten"] for r in results)):
            raise SystemExit(1)


if __name__ == "__main__":
    run()
