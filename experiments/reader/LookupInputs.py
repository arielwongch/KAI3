"""Rebuild D1's visible pages and pair each decision with both possible outcomes."""
from collections import Counter
import math
from time import perf_counter

from experiments.reader.ControllerAudit import read
from experiments.reader.LocalController import archive, d1, first_page, followup

DEST = d1.DEST.parent / "d3"
CACHE = archive.ROOT / "instance/d3"
FEATURES = ("terms", "missing", "best", "repeated", "density", "log_turns")


def visible_turns(page, pairs, ids, ranking):
    # User and assistant messages can themselves contain blank paragraphs.
    wanted = set(ids)
    n, head = 0, []
    for j in ranking:
        if n == len(page):
            break
        if pairs[j][0].metadata["dialogue_id"] in wanted:
            n += len(d1.render(pairs, [j])[1]) + (2 if head else 0)
            head.append(j)
    texts = [e.text for j in sorted(head) for e in pairs[j]]
    assert "\n\n".join(texts) == page
    return texts


def features(question, texts):
    query = set(archive.terms(question))
    turns = [t.partition("] ")[-1] if t.startswith("[") and "] " in t else t
             for t in texts if t.strip()]
    matches = [query.intersection(archive.terms(t)) for t in turns]
    counts = Counter(t for match in matches for t in match)
    n = max(len(query), 1)
    return dict(terms=len(query), missing=len(query-counts.keys())/n,
                best=max(map(len, matches), default=0)/n,
                repeated=sum(v >= 2 for v in counts.values())/n,
                density=sum(bool(m) for m in matches)/max(len(turns), 1),
                log_turns=math.log1p(len(turns)))


def transfer():
    lp = archive.lp
    keys = lp.read(DEST.parent/"c3/cohort.json")["selected"]
    source = {s["question_id"]:s for s in lp.read(lp.DATA/"longmemeval_s_cleaned.json")
              if s["question_id"] in keys}
    assert len(keys) == len(source) == 36
    for key in keys:
        sample = source[key]
        r = lp.read(archive.ROOT/"instance/c3"/(key+".json"))
        pairs = archive.group(lp.lm.history_entries(sample), "session_index")
        yield key, pairs, r["ranking"], r, sample, None, 0


def records(name, jobs, tok, refs=None):
    output = []
    for job in jobs:
        key = job[0]
        page = first_page(job, tok)
        texts = visible_turns(page, job[1], job[3]["ids"], job[2])
        start = perf_counter()
        x = features(job[4]["question"], texts)
        elapsed = (perf_counter()-start)*1000
        if refs is None:
            controls = {r["mode"]:r for r in d1.evaluate(job, tok)}
        else:
            controls = {m:refs.pop((key, m)) for m in ("single", "always", "selective")}
        base, action = controls["single"], controls["always"]
        assert int(base["first_tokens"]) == tok.count(page) <= d1.FIRST
        assert int(base["tokens"]) == job[3]["tokens"] <= d1.CAP and int(action["tokens"]) <= d1.CAP
        assert int(action["calls"]) == 1 and int(base["calls"]) == 0
        rule = int(controls["selective"]["calls"])
        chosen = action if rule else base
        assert all(chosen[f] == controls["selective"][f] for f in ("found","complete","tokens"))
        dataset = str(base["dataset"]) if name == "original" else name
        output.append(dict(dataset=dataset, key=key, group=key.rsplit("-",1)[0] if dataset.startswith("LoCoMo") else "",
                           features=x, feature_ms=elapsed, rule=rule, required=int(base["required"]),
                           first=int(base["prefix_found"]), single=int(base["found"]), always=int(action["found"]),
                           search_ms=float(action["search_ms"])))
    if refs is not None:
        assert not refs
    return output


def prepare(new):
    tok = archive.get_provider_tokenizer()
    CACHE.mkdir(exist_ok=True)
    if new:
        rows = records("C3", transfer(), tok)
    else:
        rows = []
        for name, path, jobs in (("original", d1.DEST/"cases.csv", archive.jobs(tok)),
                                ("LoCoMo-C2", DEST.parent/"d2/fresh-controls.csv", followup())):
            refs = {(r["key"],r["mode"]):r for r in read(path) if r["mode"] != "targeted"}
            rows.extend(records(name, jobs, tok, refs))
        assert len(rows) == 450
    assert len({(r["dataset"],r["key"]) for r in rows}) == len(rows)
    archive.lp.save(CACHE/("transfer.json" if new else "previous.json"), rows)
    print("Verified", len(rows), "controls")


if __name__ == "__main__":
    import sys
    prepare("--transfer" in sys.argv)
