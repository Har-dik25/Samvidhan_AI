"""Compile the original fixed-run outcomes and a separately labelled offline screening."""
import argparse
import csv
from html import escape
import json
from pathlib import Path
import statistics

from recheck_legal100 import replay, ReviewedCorpus
from generation.grounded_answer import reference_span


def build(select, direct, write, output, baseline=None):
    corpus=ReviewedCorpus.publications()
    checked=replay(write)
    if len(checked)!=100 or select["mode"]!="select" or direct["mode"]!="sources":
        raise ValueError("Expected three complete runs")
    lines=[]
    for match,source,draft,guard in zip(select["results"],direct["results"],write["results"],checked,strict=True):
        if not all(match[k]==source[k]==draft[k] for k in ["id","question","expected","citation_ids"]):
            raise ValueError("Sources differ between runs")
        passage=corpus.passages[draft["citation_ids"][0]]
        timings=draft.get("phase_seconds",{})
        stage=draft.get("stage","unknown")
        def seconds(field):
            if "inference" not in draft:
                return ""
            return sum(call[field] for call in draft["inference"]) / 1e9
        references=[corpus.passages[cid] for cid in draft["citation_ids"]]
        locked=[reference_span(p.citation(),p.summary) for p in references]
        lines.append({"ID":draft["id"],"Question":draft["question"],"Publication":passage.title,
                      "Provision":passage.section,"URL":passage.citation()["source_url"],
                      "Citations linked":all(r["citation_ok"] and r["linked"] for r in [match,source,draft]),
                      "Selection":match["outcome"],"Selection seconds":match["seconds"],
                      "Selection checks":match["passed"],"Source-only seconds":source["seconds"],
                      "Source-only checks":source["passed"],"Writing seconds":draft["seconds"],
                      "Stage":stage, "Writer seconds":timings.get("write",""),
                      "Reviewer seconds":timings.get("review",""),
                      "Outcome reason":draft.get("reason",draft["outcome"]),
                      "Cross-reference context":" / ".join(span for span in locked if span),
                      "Input seconds":seconds("prompt_eval_duration"),
                      "Generation seconds":seconds("eval_duration"),
                      "Load seconds":seconds("load_duration"),
                      "Returned text":"\n\n".join(draft["claims"]),
                      "PDF pages":"\n".join(dict.fromkeys(p.citation()["source_url"] for p in references)),
                      "Writing outcome":draft["outcome"],"Original unmatched words":" / ".join(draft["missing"]),
                      "Offline recheck":guard["guard"],"Remaining unmatched words":" / ".join(guard["missing"])})
    with output.with_suffix(".csv").open("w",newline="",encoding="utf-8-sig") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(lines[0]))
        writer.writeheader()
        writer.writerows(lines)
    rows=[]
    for row in lines:
        match="Check wording" if row["Original unmatched words"] else "Matched"
        timing=" · ".join(f"{label} {row[key]:.2f} s"
                          for label,key in [("Draft","Writer seconds"),("Audit","Reviewer seconds")]
                          if row[key]!="")
        if row["Stage"]=="lookup":
            timing="Source only, no rewrite call"
        pages=" ".join(f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">PDF {i}</a>'
                       for i,url in enumerate(row["PDF pages"].splitlines(),1))
        rows.append(f"""<tr data-ref="{int(bool(row['Cross-reference context']))}" data-stage="{escape(row['Stage'])}" data-outcome="{escape(row['Writing outcome'])}" data-missing="{int(bool(row['Original unmatched words']))}">
        <td>{row['ID']}</td><td>{escape(row['Question'])}<details><summary>Read returned text</summary>
        <p>{escape(row['Returned text'])}</p>{pages}</details></td>
        <td><a href="{escape(row['URL'])}" target="_blank" rel="noopener noreferrer">{escape(row['Provision'])}</a><small>{escape(row['Publication'])}</small><small>{escape(row['Cross-reference context'])}</small></td>
        <td>{escape(row['Selection'])}<small>{row['Selection seconds']:.2f} s</small></td>
        <td>{escape(row['Outcome reason'])}<small>{row['Writing seconds']:.2f} s</small><small>{timing}</small></td>
        <td>{match}<small>{escape(row['Original unmatched words'])}</small></td>
        <td>{escape(row['Offline recheck'])}<small>{escape(row['Remaining unmatched words'])}</small></td></tr>""")
    selected=sum(r["Selection checks"] and r["Selection"]=="selected" for r in lines)
    generated=sum(r["Writing outcome"]=="generated" for r in lines)
    anchored=sum(not r["Original unmatched words"] for r in lines)
    retained=sum(r["Offline recheck"]=="retained" for r in lines)
    med=statistics.median(r["Writing seconds"] for r in lines)
    verified=sum(r["rewritten"] and r["passed"] for r in write["results"])
    written_times=[r["seconds"] for r in write["results"] if r["rewritten"]]
    rewrite_time=f"{statistics.median(written_times):.2f} s" if written_times else "unavailable"
    published=sum(r["Source-only checks"] for r in lines)
    compare=""
    profile=""
    if all(r["Input seconds"]!="" for r in lines):
        profile=(f"<p>Across all writing and review calls, Ollama spent "
                 f"{sum(r['Input seconds'] for r in lines):.1f} s processing inputs, "
                 f"{sum(r['Generation seconds'] for r in lines):.1f} s generating tokens and "
                 f"{sum(r['Load seconds'] for r in lines):.1f} s loading the model.</p>")
    if baseline:
        if (baseline["mode"]!="write" or baseline["catalog"]!=write["catalog"] or
                [r["question"] for r in baseline["results"]]!=[r["question"] for r in write["results"]]):
            raise ValueError("Baseline must use the same questions and publication catalog")
        base=statistics.median(r["seconds"] for r in baseline["results"])
        compare=f"<p>The earlier baseline had a median of {base:.3f} seconds. This run took {med:.3f} seconds at the median. The sample includes fallbacks and the comparison was not controlled for machine load.</p>"
    counts={stage:sum(r["Stage"]==stage for r in lines) for stage in ["draft","review","lookup"]}
    output.with_suffix(".html").write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Samvidhan AI · 100-question evaluation</title>
<style>
*{{box-sizing:border-box}}body{{max-width:1240px;margin:auto;padding:3vw;color:#19352f;background:#fafbf9;font:16px/1.55 system-ui}}
h1{{font:clamp(32px,4vw,50px) Georgia;margin:14px 0}}header,small{{color:#526762}}p{{max-width:95ch}}
section{{display:flex;gap:12px;flex-wrap:wrap}}section div{{background:#e7f3ed;padding:18px;flex:1 1 210px;border-radius:12px}}
b{{display:block;font-size:30px}}nav{{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin:25px 0 12px}}
input,select{{font:inherit;padding:9px;border:1px solid #95a7a1;border-radius:7px;max-width:100%}}
table{{width:100%;min-width:900px;border-collapse:collapse;font-size:14px;background:white}}th,td{{padding:13px 10px;text-align:left;vertical-align:top;border-bottom:1px solid #d5dfda}}
th{{background:#19352f;color:white}}small{{display:block;font-size:12px}}a{{color:#086548}}tr[data-missing="1"]{{background:#fff4dc}}
summary{{cursor:pointer;color:#086548;margin-top:6px;font-size:13px}}details p{{white-space:pre-line;min-width:18em}}td small{{margin:4px 0}}
</style>
<header>SAMVIDHAN AI &nbsp; / &nbsp; LOCAL PILOT &nbsp; / &nbsp; {escape(write["model"]["model"])}</header>
<h1>100 legal questions</h1>
<p>Three runs on a Core i5-1235U. The questions include known regression cases and direct lookups. The source matches and text checks are automated. No legal reviewer scored these answers.</p>
{profile}
<section><div><b>{selected}/100</b>Source selection checks</div><div><b>{med:.2f} s</b>Median response with fallbacks</div>
<div><b>{retained}/100</b>AI rewrites retained after recheck</div><div><b>{anchored}/100</b>Wording checks including source notes</div></section>
<p><strong>{verified} of 100 answers were rewritten and passed the original live checks.</strong> The live run returned source notes for {100-generated} questions. The stricter offline checks flag {generated-retained} additional rewrites. Direct source lookup passed {published} checks. Median time for changed explanations was {rewrite_time}. The release target requires 100 checked rewrites.</p>
{compare}
<p>{counts['review']} drafts reached model review. {counts['draft']} stopped at the writing stage. {counts['lookup']} responses skipped rewriting. Expand a question to inspect the delivered wording and all linked pages. Rejected draft text is excluded.</p>
<p>The selection run used 107 excerpts. The lookup and writing runs used 130. The same citation IDs were returned across the runs. Click any provision to open the physical PDF page. Writing times include fallbacks. Rejected drafts were replaced with source notes.</p>
<p>Amber rows missed a required phrase. This can reflect different wording or a material omission. The offline recheck applies the installed rules to the saved outputs without a new model call. It would retain {retained} rewrites. A remaining unmatched phrase appears under the result. This report cannot establish legal accuracy.</p>
<nav><input type="search" id="search" aria-label="Search results" placeholder="Search results">
<select id="view" aria-label="Writing outcome"><option value="">All results</option><option value="generated">Original AI rewrites</option><option value="fallback">Original fallbacks</option><option value="check">Unmatched wording</option><option value="refs">Cross-references</option></select>
<select id="stage" aria-label="Last processing step"><option value="">All steps</option><option value="lookup">No writer call</option><option value="draft">Stopped at draft</option><option value="review">Reached reviewer</option></select>
<output id="count" aria-live="polite">100 questions</output></nav>
<div style="overflow:auto" tabindex="0" role="region" aria-label="Test results"><table><thead><tr><th>#</th><th>Question</th><th>Official source</th><th>Selection</th><th>Writing</th><th>Original wording check</th><th>Offline recheck</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<script>
const stage=document.querySelector('#stage'),search=document.querySelector('#search'),view=document.querySelector('#view');
function filter(){{let n=0;
for(const row of document.querySelectorAll('tbody tr')){{
const match=!view.value||(view.value==='refs'?row.dataset.ref==='1':view.value==='check'?row.dataset.missing==='1':view.value==='fallback'?row.dataset.outcome!=='generated':row.dataset.outcome===view.value);
row.hidden=!match||(stage.value&&stage.value!==row.dataset.stage)||!row.textContent.toLowerCase().includes(search.value.toLowerCase());if(!row.hidden)n++;
}}document.querySelector('#count').textContent=n+' questions';}}
search.oninput=filter;view.onchange=filter;stage.onchange=filter;
</script></html>""",encoding="utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ["selection","direct","writing","output"]:
        parser.add_argument(name,type=Path)
    parser.add_argument("--baseline",type=Path)
    args=parser.parse_args()
    build(*(json.loads(p.read_text("utf8")) for p in [args.selection,args.direct,args.writing]),args.output,json.loads(args.baseline.read_bytes()) if args.baseline else None)
