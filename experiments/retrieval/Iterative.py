"""A5. Local second-pass retrieval over A3/A4 frozen rankings."""
import csv
from collections import Counter
from functools import lru_cache
from math import log
from statistics import mean
from time import perf_counter

from experiments.archive_memory.PrepareHistories import ROOT, BASE, OUT, read, conversation_entries, get_provider_tokenizer
from experiments.archive_memory.CompareLongMemEval import marked_ids, paired
from DialogueArchive import words
from experiments.archive_memory import LongMemEvalPairs as lp
from experiments.archive_memory import RunBenchmark as lr

DEST = ROOT / "weekly result/2026-12-21/iterative-retrieval"
CACHE = ROOT / "instance/iterative"
STOP = set(words("the and for did what who how which when does with where why are was have "
                 "has you they their she her him his from about that this had were can would "
                 "could should any into been there will all more than some most many our your"))

def group(entries, field):
    pairs = []
    for e in entries:
        if not pairs or len(pairs[-1]) == 2 or pairs[-1][0].metadata[field] != e.metadata[field]:
            pairs.append([])
        pairs[-1].append(e)
    return pairs


def clean(e):
    return str(e.metadata["timestamp"]) + " " + e.text.partition("] ")[2]


def jobs(tok):
    plan = read(OUT / "pair_budgets.json")
    control = read(BASE / "repeated.json")
    assert control["run_id"] == plan["source"] and tok.identity == plan["tokenizer"]
    assert control["answer_prompt_hash"] == lr.sha256(lr.ANSWER_SYSTEM.encode()).hexdigest()
    assert control["judge_prompt_hash"] == lr.sha256(lr.JUDGE_SYSTEM.encode()).hexdigest()
    data = {s["sample_id"]: s for s in read(BASE / "dataset.json")}
    units = {k: group(conversation_entries(s["conversation"]), "session") for k,s in data.items()}
    rows = {(r["sid"],r["j"],r["budget"]):r for r in plan["rows"]}
    for r in plan["rankings"]:
        sid, j = r["sid"], r["j"]
        qa = data[sid]["qa"][j]
        assert qa["question"] == r["question"]
        yield (f"{sid}-{j}", units[sid], r["ranking"], rows[sid,j,3200],
               qa, rows[sid,j,6000], None)
    samples, ref = lp.cohort()
    assert tok.identity == ref["tokenizer"]
    for i,s in enumerate(samples):
        assert (lp.OUT / f"history-{i:02d}.json").exists()
        frozen = lp.build(s,ref,tok,i)
        yield (f"long-{i:02d}", group(lp.lm.history_entries(s),"session_index"),
               frozen["ranking"], frozen["rows"][0], s, frozen["rows"][1], i)



def terms(s):
    return [t for t in words(s) if (len(t)>2 or t.isdigit()) and t not in STOP]


def search(pairs, head, question, mode, field):
    if mode == "neighbors":
        return list(dict.fromkeys(j for i in head for j in (i+1,i-1)
                    if 0 <= j < len(pairs) and
                    pairs[i][0].metadata[field] == pairs[j][0].metadata[field]))
    docs = [Counter(terms(" ".join(map(clean,p)))) for p in pairs]
    df = Counter(w for doc in docs for w in doc)
    seen = Counter(w for i in head for w in docs[i])
    weights = {w:1.0 for w in terms(question)}
    if mode == "feedback":
        # Emphasize underrepresented query terms and repeated distinctive clues.
        weights = {w:2.0 if seen[w] < 2 else 1.0 for w in weights}
        clues = [w for w,n in seen.items() if n >= 2 and w not in weights and not w.isdigit()]
        for w in sorted(clues,key=lambda w:-seen[w]/df[w])[:4]:
            weights[w] = 0.55
    n = len(docs)
    avg = max(1,mean(d.total() for d in docs))
    def score(d):
        norm = 0.3 + 0.9*d.total()/avg
        return sum(v*log((n+1)/(df[w]+0.5))*d[w]/(d[w]+norm)
                   for w,v in weights.items() if d[w])
    scores = list(map(score,docs))
    return sorted((i for i,s in enumerate(scores) if s),key=lambda i:-scores[i])


def merge(pairs, original, candidates, tok, cap=3200, reserve=800):
    """Keep the best prefix, add novel pairs, then backfill from the original tail."""
    @lru_cache(None)
    def cost(i):
        return tok.count("\n\n".join(e.text for e in pairs[i]))+1
    selected, used = [], 0
    for i in original:
        if selected and used+cost(i)>cap-reserve:
            break
        selected.append(i)
        used += cost(i)
    blocked = set(original)
    added = 0
    for i in candidates:
        if i not in blocked and added+cost(i)<=reserve and used+cost(i)<=cap:
            selected.append(i)
            blocked.add(i)
            used += cost(i)
            added += cost(i)
    if not added:
        selected = original.copy()
    else:
        for i in original:
            if i not in selected and used+cost(i)<=cap+1:
                selected.append(i)
                used += cost(i)
    while selected:
        entries = [e for i in sorted(selected) for e in pairs[i]]
        tokens = tok.count("\n\n".join(e.text for e in entries))
        if tokens<=cap:
            return dict(ids=[e.metadata["dialogue_id"] for e in entries],tokens=tokens)
        selected.pop()
    raise ValueError("No fitting pair")


def run(job,tok):
    key,pairs,ranking,base,qa,wide,i = job
    assert sorted(ranking)==list(range(len(pairs)))
    ids = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in ids]
    assert merge(pairs,original,[],tok)==dict(ids=base["ids"],tokens=base["tokens"])
    field = "session" if i is None else "session_index"
    contexts = {"pairs3200":base,"pairs6000":wide}
    timings = {}
    for mode in ("lexical","neighbors","feedback"):
        start = perf_counter()
        candidates = search(pairs,original[:5],qa["question"],mode,field)
        contexts[mode] = merge(pairs,original,candidates,tok)
        timings[mode] = round(1000*(perf_counter()-start),3)
    lr.save(CACHE/(key+".json"),{m:dict(ids=r["ids"],tokens=r["tokens"]) for m,r in contexts.items()})
    gold = (set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()) if i is None else (
        set() if "_abs" in qa["question_id"] else marked_ids(qa))
    for mode,r in contexts.items():
        retrieved = set(r["ids"])
        assert len(retrieved)==len(r["ids"])
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,
                   kind=qa.get("category",qa.get("question_type")),mode=mode,tokens=r["tokens"],
                   extra_ms=timings.get(mode,0),changed=int(ids!=retrieved),
                   required=len(gold),found=len(gold & retrieved),complete=int(gold<=retrieved) if gold else "",
                   gained=len(gold & (retrieved-ids)),lost=len(gold & (ids-retrieved)))


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    CACHE.mkdir(exist_ok=True)
    DEST.mkdir(exist_ok=True)
    tok = get_provider_tokenizer()
    rows = []
    for n,job in enumerate(jobs(tok),1):
        rows.extend(run(job,tok))
        if n%50==0:
            print(n,flush=True)
    assert len({r["key"] for r in rows})==250
    export("cases.csv",rows)
    with (DEST.parent/"paired-failures/retrieval-checks.csv").open(encoding="utf-8-sig") as f:
        focus = {r["sample"]+"-"+r["derived_index"] for r in csv.DictReader(f)}
    summary = []
    for dataset in ("LoCoMo","LongMemEval"):
        cohort = [r for r in rows if r["dataset"]==dataset]
        for label,condition in [("all",lambda r:True),("multiple",lambda r:r["required"]>1),
                                ("focused",lambda r:r["key"] in focus)]:
            group_rows = [r for r in cohort if condition(r)]
            if not group_rows:
                continue
            for mode in dict.fromkeys(r["mode"] for r in group_rows):
                batch = [r for r in group_rows if r["mode"]==mode]
                scores = [r["complete"] for r in batch if r["required"]]
                if mode=="pairs3200":
                    baseline = scores
                def total(k):
                    return sum(r[k] for r in batch)
                summary.append(dict(dataset=dataset,subset=label,mode=mode,n=len(batch),
                                    annotated=len(scores),complete=sum(scores),found=total("found"),
                                    required=total("required"),gained=total("gained"),lost=total("lost"),
                                    changed=total("changed"),tokens=total("tokens"),
                                    mean_extra_ms=round(total("extra_ms")/len(batch),2),
                                    **paired(scores,baseline)))
    export("summary.csv",summary)


if __name__ == "__main__":
    main()
