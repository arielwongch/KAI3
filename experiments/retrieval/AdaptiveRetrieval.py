"""A6 offline. Gate whole 400-token proposals, keeping A5 retrieval unchanged."""
import csv
import re
from functools import lru_cache
from time import perf_counter
from experiments.retrieval import Iterative as a5

DEST = a5.DEST.parent / "adaptive-replacement"
CACHE = a5.CACHE.parent / "adaptive"
MODES = ("lexical","neighbors","feedback","deeper")
DATES = re.compile(r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
                   r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|"
                   r"dec(?:ember)?)\s+\d{1,2}\b|\b(?:19|20)\d\d\b|\b\d{1,4}[-/]\d{1,2}[-/]\d{1,4}\b",re.I)
NAMES = re.compile(r"\b[A-Z][a-z]+(?: [A-Z][a-z]+)+\b")
TIME = re.compile(r"\b(when|date|year|month|day|long|before|after|first|last|since|time)\b",re.I)


def features(pair):
    # Use the spoken content only. Archive timestamps and speaker labels would
    # otherwise make almost every additional session appear relevant.
    text = "\n".join(e.text.partition("] ")[2].partition(": ")[-1] for e in pair)
    return set(a5.terms(text)),set(DATES.findall(text.lower())),set(NAMES.findall(text))


def gate(question, original, proposal, feats):
    if set(original)==set(proposal):
        return "unchanged"
    def union(indices,k):
        return set().union(*(feats[i][k] for i in indices))
    query = set(a5.terms(question))
    known = union(original,0)
    if (query & known) - union(proposal,0):
        return "lost_term"
    anchors = query & union(original[:5],0)
    for i in proposal:
        if i in original:
            continue
        terms,dates,names = feats[i]
        if not (anchors & terms):
            continue
        if (terms & query) - known:
            return "term"
        if TIME.search(question) and dates - union(original,1):
            return "date"
        if names - union(original,2):
            return "name"
    return "no_linked_gain"


class Counts:
    def __init__(self,tok):
        self.count = lru_cache(maxsize=4096)(tok.count)


def run(job,tok):
    key,pairs,ranking,base,qa,wide,i = job
    frozen = a5.read(a5.CACHE/(key+".json"))
    def indices(row):
        ids = set(row["ids"])
        return [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in ids]
    original = indices(base)
    assert len(set(ranking))==len(pairs)==len(ranking)
    field = "session" if i is None else "session_index"
    contexts = {"pairs3200":frozen["pairs3200"],"pairs6000":frozen["pairs6000"]}
    for arm,row in zip(contexts,(base,wide)):
        assert contexts[arm]==dict(ids=row["ids"],tokens=row["tokens"])
    reasons,delays = {},{}
    for mode in MODES:
        candidates = indices(wide) if mode=="deeper" else a5.search(
            pairs,original[:5],qa["question"],mode,field)
        fixed = a5.merge(pairs,original,candidates,tok,reserve=800)
        if mode!="deeper":
            assert frozen[mode]==fixed,(key,mode)
        small = a5.merge(pairs,original,candidates,tok,reserve=400)
        start = perf_counter()
        proposed = indices(small)
        feats = {j:features(pairs[j]) for j in set(original+proposed)}
        reason = gate(qa["question"],original,proposed,feats)
        delays[mode+"_gate"] = round(1000*(perf_counter()-start),4)
        reasons[mode+"_gate"] = reason
        contexts[mode+"_800"] = fixed
        contexts[mode+"_400"] = small
        contexts[mode+"_gate"] = small if reason in ("term","date","name") else contexts["pairs3200"]
    a5.lr.save(CACHE/(key+".json"),contexts)
    if i is None:
        gold = set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else a5.marked_ids(qa)
    prior = set(base["ids"])
    for arm,r in contexts.items():
        ids = set(r["ids"])
        assert len(ids)==len(r["ids"]) and 0<r["tokens"]<=(6000 if arm=="pairs6000" else 3200)
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,arm=arm,
                   reason=reasons.get(arm,""),gate_ms=delays.get(arm,0),tokens=r["tokens"],
                   changed=int(ids!=prior),required=len(gold),found=len(ids & gold),
                   complete=int(gold<=ids) if gold else "",gained=len((ids-prior)&gold),
                   lost=len((prior-ids)&gold))


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    DEST.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    tok = a5.get_provider_tokenizer()
    counts = Counts(tok)
    rows = []
    for n,job in enumerate(a5.jobs(tok),1):
        rows.extend(run(job,counts))
        if n%50==0:
            print(n,flush=True)
    assert len({r["key"] for r in rows})==250 and len(rows)==3500
    export("cases.csv",rows)


if __name__=="__main__":
    main()
