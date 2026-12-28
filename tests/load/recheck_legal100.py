"""Replay public benchmark results through current local guards, without rerunning inference."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"server"))
from generation.grounded_answer import checked_rendering
from retrieval.reviewed_corpus import ReviewedCorpus


def replay(report):
    if report["mode"]!="write":
        raise ValueError("A write-mode report is required")
    corpus=ReviewedCorpus.publications()
    if corpus.version!=report["catalog"]:
        raise ValueError("The report belongs to a different source edition")
    cases=json.loads((HERE/"legal100.json").read_text("utf8"))
    output=[]
    for i,row in enumerate(report["results"]):
        question,act,section,words=cases[i]
        if row["id"]!=i+1 or row["question"]!=question:
            raise ValueError("Changed question or ordering")
        refs=[corpus.passages[k] for k in row["citation_ids"]]
        if not row["linked"] or not refs or any(p.act_id!=act or p.section.split()[-1]!=section for p in refs):
            raise ValueError(f"Invalid evidence for case {i+1}")
        proposed=row["claims"]
        if len(proposed)!=len(refs):
            raise ValueError("Claim count mismatch")
        if row["outcome"]=="generated":
            accept=all(checked_rendering(text,p.citation(),p.summary) for text,p in zip(proposed,refs))
            outcome="retained" if accept else "would fall back"
        else:
            outcome="original fallback"
        screened=proposed if outcome=="retained" else [p.summary for p in refs]
        missing=[w for w in words.split(";") if w.lower() not in " ".join(screened).lower()]
        output.append(dict(id=i+1,guard=outcome,missing=missing))
    return output


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("report",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    rows=replay(json.loads(args.report.read_text("utf8")))
    print(len(rows),dict(Counter(r["guard"] for r in rows)))
    print("Unmatched anchors",[(r["id"],r["missing"]) for r in rows if r["missing"]])
    if args.output:
        args.output.write_text(json.dumps(rows,indent=2),encoding="utf8")
    if len(rows)!=100 or any(r["missing"] for r in rows):
        raise SystemExit(1)
