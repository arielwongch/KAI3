"""A47. Replay A45 and A46 with matched original-pool controls."""
from collections import defaultdict
from experiments.evidence_selection import SoftShortlist as policy
from experiments.speaker_routing import IndirectWording as a46
from experiments.speaker_routing import ConditionalReplyAudit as a45
from experiments.speaker_routing.ConditionalReplyAudit import a40, a5, lp, pack_and_audit, read, export
from experiments.transfer.FreshRecoveryStress import relocate
from experiments.speaker_routing.ParaphraseTransfer import fingerprint
from experiments.speaker_routing.IndirectWording import lm

DEST = a46.DEST.parent / "soft-shortlist"


def freeze():
    cases, manifest = a46.freeze()
    frozen, queries, old, base = a46.a45.freeze()
    assert lm.sha(base) == manifest["base"]
    spec = dict(base=lm.sha(manifest), policy=fingerprint(policy), modes=list(policy.MODES),
                primary="bonus", bonus=policy.BONUS, places=policy.PLACES, pool="original",
                targets={"multi-session":48, "stress":18, "temporal-reasoning":18,
                         "knowledge-update":20, "matched_original":7, "matched_indirect":7},
                ordinary="no completion lost against mixed")
    DEST.mkdir(exist_ok=True)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    return cases, manifest, (frozen, queries, old), spec


def histories(cases, manifest, previous, tok):
    yield from a45.inputs(*previous, tok)
    for key, case in cases.items():
        data = lp.read(a46.OUT / f"{key}.json")
        assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries, "session_index")
        groups = ("ordinary","stress") if key in manifest["groups"]["assistant"] else ("multi-session",)
        for group in groups:
            prior, pool = data["original"], data["pool"]
            if group == "stress":
                prior, pool = relocate(prior, pool)
            yield "indirect_"+group, case, data, entries, pairs, prior, pool, data["extra"]


def evaluate(group, case, data, entries, pairs, prior, pool, scores, tok):
    turns = {**data["logits"], **scores}
    whole = {int(k): v for k,v in data["whole"].items()}
    priors = ({int(k): v for k,v in data["prior_scores"].items()} if "prior_scores" in data
              else {j: turns[f"p{j}"] for j in prior})
    rows, clues = pack_and_audit(group, case, entries, pairs, prior, {"original":pool},
                                 whole, turns, priors, tok, rules=policy.MODES, shortlist=policy.shortlist)
    for r in rows + clues:
        r["mode"] = r["mode"].removeprefix("original_")
    return rows, clues


def references():
    refs = {}
    for prefix, source in (("",a46.a45.DEST), ("indirect_",a46.DEST)):
        for r in read(source/"cases.csv"):
            if r["group"] == "matched" or r["mode"] not in ("mixed","conditional","user"):
                continue
            record = {k: v if k in ("group","key","context","positions","mode") else int(v)
                      for k,v in r.items()}
            record["group"] = prefix + record["group"]
            refs[record["group"],r["key"],r["mode"]] = record
    return refs


def main():
    cases, manifest, previous, spec = freeze()
    tok = a5.get_provider_tokenizer()
    refs = references()
    results, marks = [], []
    for n, item in enumerate(histories(cases, manifest, previous, tok), 1):
        rows, clues = evaluate(*item, tok)
        r = rows[0]
        control = refs.pop((r["group"], r["key"], "mixed"))
        assert all(v == control[k] for k,v in r.items()), (r["group"],r["key"])
        results.extend(rows)
        marks.extend(clues)
        if n % 20 == 0:
            print(n, flush=True)
    assert n == 206 and len(refs) == 2*n
    for name, rows in (("cases",results),("marks",marks)):
        export(name+".csv",rows,DEST)
    summarize(results, marks, refs, spec, manifest)


def summarize(results, marks, refs, spec, manifest):
    summary, comparisons, changes, matched = [], [], [], []
    veto = set()
    counts = defaultdict(dict)
    modes = ("user","conditional",*policy.MODES)
    for group in dict.fromkeys(r["group"] for r in results):
        batch = [r for r in [*results,*refs.values()] if r["group"]==group]
        for row in a40.a39.summarize(batch, modes):
            mode = row["mode"]
            subset = [r for r in batch if r["mode"] == mode]
            summary.append(dict(group=group, **row, offered=sum(r["offered_replies"] for r in subset),
                                packed=sum(r["packed_replies"] for r in subset)))
            counts[mode][group] = row["complete"]
            if mode not in policy.MODES:
                continue
            for base in ("mixed","conditional","user"):
                if mode == base:
                    continue
                out, diffs = a40.compare(batch, base, mode)
                if group == "ordinary" and base == "mixed" and out["losses"]:
                    veto.add(mode)
                comparisons.append(dict(group=group, **out))
                changes.extend(dict(group=group, **d) for d in diffs)
    for mode in policy.MODES:
        original = {(d["key"], d["position"]):d for d in marks if d["mode"]==mode
                    and d["group"]=="stress" and d["speaker"]=="assistant" and not d["prior"]}
        assert len(original)==21
        counts[mode]["stress"] = sum(d["selected"] for d in original.values())
        rewritten = {(d["key"], d["position"]):d for d in marks if d["mode"]==mode
                     and d["group"]=="indirect_stress" and d["speaker"]=="assistant" and not d["prior"]}
        both = original.keys() & rewritten.keys()
        assert len(both)==9 and len(rewritten)==11
        for label, source in (("matched_original",original), ("matched_indirect",rewritten)):
            counts[mode][label] = sum(source[i]["selected"] for i in both)
        for key, pos in sorted(both):
            matched.append(dict(key=key,position=pos,mode=mode,original=original[key,pos]["status"],
                                indirect=rewritten[key,pos]["status"]))
    gates = []
    for mode in policy.MODES:
        scores = {k:counts[mode][k] for k in spec["targets"]}
        passed = all(scores[k]>=t for k,t in spec["targets"].items()) and mode not in veto
        gates.append(dict(mode=mode, **scores, ordinary_loss=int(mode in veto), passed=int(passed)))
    for name, rows in (("summary",summary),("paired",comparisons),("changes",changes),
                       ("matched",matched),("gates",gates)):
        export(name+".csv",rows,DEST)
    print(gates)


if __name__ == "__main__":
    main()
