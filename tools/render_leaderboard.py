"""Build compact presentation tables from the offline memory leaderboard."""
import csv
from collections import defaultdict
from html import escape
import json
from memory_leaderboard import DEST, PROMPTS, write


def prompt_tables():
    rows = []
    for stage in ("dev-scores", "heldout-scores", "prompt-screen", "prompt-repeated",
                  "prompt-tolerance10", "replay"):
        by_name = defaultdict(list)
        with (PROMPTS / (stage + ".jsonl")).open(encoding="utf8") as f:
            next(f)
            for line in f:
                d = json.loads(line)
                if d.get("type") == "summary":
                    continue
                name = d["key"][1] if "key" in d else d["variant"]
                by_name[name].append(d)
        for name, records in by_name.items():
            if stage.endswith("scores"):
                scores = [s["correct"] for d in records for block in d["scores"].values()
                          for k,s in block.items() if k != "unknown"]
                scores.extend(d["benchmark"]["correct"] for d in records)
                metric = "Scored answers excluding unknown probes"
            elif stage == "prompt-screen":
                scores = [d["complete"] and d["within_target"] for d in records]
                metric = "Complete within strict target"
            else:
                scores = [d["status"] == "passed" for d in records]
                metric = "Passed conditions"
            rows.append(dict(study=stage, variant=name, metric=metric, passed=sum(scores), n=len(scores)))
    write("prompts.csv", rows)


def render():
    prompt_tables()
    with (DEST / "leaderboard.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    write("diagnostic.csv", [r for r in rows if r["cohort"] == "LoCoMo diagnostic"])
    columns = [("method","Method"),("success_pct","Correct %"),("judged","Judged"),
               ("reader_tokens","Context"),("answer_api_tokens","API tokens"),
               ("answer_seconds","Seconds"),("text_bytes_per_history","Text KiB"),
               ("vector_bytes_per_history","Vectors KiB"),("extra_matrix_bytes_per_history","Matrix KiB"),
               ("build_api_tokens","Write tokens"),("reused","Reused")]
    def cell(key, value):
        if not value:
            return '<td data-v="">–</td>'
        if key == "method":
            return "<td>"+escape(value)+"</td>"
        n = float(value)/(1024 if "bytes" in key else 1)
        formatted = f"{n:,.2f}".rstrip("0").rstrip(".")
        style = f' style="--pct:{n}%" class="bar"' if key == "success_pct" else ""
        return f'<td data-v="{n}"{style}>{formatted}</td>'
    panels = []
    for cohort in ("LoCoMo diagnostic", "LongMemEval S", "LoCoMo historical"):
        group = [r for r in rows if r["cohort"] == cohort]
        headers = "".join(f'<th><button>{title}</button></th>' for _,title in columns)
        body = "".join('<tr title="'+escape(r["notes"])+'">' +
                       "".join(cell(k,r[k]) for k,_ in columns)+"</tr>" for r in group)
        panels.append(f'<section><h2>{cohort} &nbsp; / &nbsp; {group[0]["n"]} questions</h2>'
                      f'<div><table><thead><tr>{headers}</tr></thead><tbody>{body}</tbody></table></div></section>')
    html = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KAI3 | Memory leaderboard</title>
<style>
body{background:#f4f6fa;color:#152c43;font:15px/1.55 system-ui;margin:3vw auto;width:94%;max-width:1550px}
h1{font-size:clamp(25px,4vw,44px);letter-spacing:-.04em;margin:0}h2{font-size:19px;margin:28px 0 10px}
p{max-width:100ch}div{overflow:auto;border-radius:10px;border:1px solid #dce3eb}
table{width:100%;border-collapse:collapse;background:white;white-space:nowrap;text-align:right;font:14px system-ui;font-variant-numeric:tabular-nums}
td,th{padding:10px;border-bottom:1px solid #e6ebf0}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:inherit}
tr{background:white}tbody tr:hover{background:#edf5ff}thead tr{background:#162f49}
button{font:600 13px system-ui;color:white;background:none;border:0;cursor:pointer;padding:2px}
.bar{background:linear-gradient(to right,#b6eadb var(--pct),transparent var(--pct));font-weight:650}
a{color:#135f80}strong{color:#006950}
</style>
<main><h1>KAI3 memory leaderboard</h1>
<p><strong>Paired retrieval scored 130/200</strong> on the diagnostic set, compared with 81/200 for repeated compaction and 153/200 for unrestricted history. No paired run is available on LongMemEval.</p>
<p>Select a heading to sort within its group. Correct % uses all selected questions. A dash means unavailable. Hover over a row for run notes. <a href="leaderboard.csv">Download CSV</a></p>
""" + "".join(panels) + """
<h2>Reading the figures</h2>
<p>Context, answer API tokens and answer time are means per question. Tokenizers differ. API tokens include output. Seconds exclude retrieval and judging. Historical timing varies with provider load. Reused answers carry their original measurements.</p>
<p>Storage is per history. Components exclude runtime, lexical index and audit files. Full context reads source history directly. Its zero reflects no module storage. Write tokens cover the cohort. Profile, episode and mixed builds share one extraction. Tiered reuses the repeated summary. Avoid summing these costs.</p>
<p>Two historical reranker runs have 99 judgments. See <a href="leaderboard.csv">judged accuracy and source paths</a>, <a href="retrieval.csv">retrieval coverage</a> and <a href="prompts.csv">prompt studies</a>.</p></main>
<script>
document.querySelectorAll('table').forEach(t=>{
 const body=t.tBodies[0];
 t.querySelectorAll('button').forEach((b,i)=>b.onclick=()=>{
 const sign=b.dataset.sort==='desc'?1:-1;
 t.querySelectorAll('button').forEach(h=>{delete h.dataset.sort;h.parentNode.removeAttribute('aria-sort')});
 b.dataset.sort=sign===1?'asc':'desc';
 b.parentNode.setAttribute('aria-sort',sign===1?'ascending':'descending');
 const rows=Array.from(body.rows);
 rows.sort((x,y)=>{
 const a=x.cells[i],c=y.cells[i];
 if(!i)return sign*a.textContent.localeCompare(c.textContent);
 if(a.dataset.v===''||c.dataset.v==='')return Number(a.dataset.v==='')-Number(c.dataset.v==='');
 return sign*(Number(a.dataset.v)-Number(c.dataset.v))});
 rows.forEach(r=>body.appendChild(r))})});
</script></html>"""
    (DEST/"index.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    render()

