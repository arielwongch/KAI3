"""A45. Evaluate decisions against the two unchanged A44 original-pool controls."""
from experiments.speaker_routing.ConditionalReplyScores import freeze, extra_inputs, policy, DEST, a44, a40, a5, lp
from experiments.speaker_routing.SpeakerShortlistAudit import pack_and_audit, read, export


def inputs(frozen, rewrites, old, tok):
    for item in a44.histories(frozen, tok):
        group, case, data, entries, pairs, original, variants, extra = item
        docs, digest = a44.missing(item)
        saved = lp.read(a44.OUT / (case["question_id"]+".json"))
        assert saved["identity"] == digest and docs.keys() == saved["scores"].keys()
        yield group, case, data, entries, pairs, original, variants["original"], {**extra, **saved["scores"]}
    for args in extra_inputs(frozen, rewrites, old, tok):
        group, case, data, entries, pairs, prior, pool, docs, digest, path = args
        saved = lp.read(path)
        assert saved["identity"] == digest and docs.keys() == saved["scores"].keys()
        yield group, case, data, entries, pairs, prior, pool, saved["scores"]


def evaluate(group, case, data, entries, pairs, prior, pool, scores, tok):
    turns = {**data["logits"], **scores}
    whole = {int(k): v for k,v in data["whole"].items()}
    priors = ({int(k): v for k,v in data["prior_scores"].items()} if "prior_scores" in data
              else {j: turns[f"p{j}"] for j in prior})
    ranked = a44.policy.rank(pairs, pool, whole, turns)
    choices, reasons = policy.route(case["question"], ranked)
    controls, marks = pack_and_audit(group, case, entries, pairs, prior, {"original":pool},
                                    whole, turns, priors, tok, rules=("user", "mixed"))
    by = {r["mode"]:r for r in controls}
    results, clues = [], []
    for mode in policy.MODES:
        route = "original_mixed" if choices[mode] else "original_user"
        results.append(dict(by[route], mode=mode, mixed=int(choices[mode])))
        clues.extend(dict(r, mode=mode) for r in marks if r["mode"] == route)
    trace = dict(group=group, key=case["question_id"], **reasons, **{k:int(v) for k,v in choices.items()})
    return results, clues, trace


def summarize(results, marks):
    summary, paired, changes = [], [], []
    for group in dict.fromkeys(r["group"] for r in results):
        batch = [r for r in results if r["group"] == group]
        for row in a40.a39.summarize(batch, policy.MODES):
            mode = row["mode"]
            selected = [r for r in batch if r["mode"] == mode]
            missing = [r for r in marks if r["group"] == group and r["mode"] == mode
                       and r["speaker"] == "assistant" and not r["prior"]]
            summary.append(dict(group=group, **row, routed=sum(r["mixed"] for r in selected),
                                replies=sum(r["packed_replies"] for r in selected),
                                absent=len(missing), restored=sum(r["selected"] for r in missing)))
            for base in ("user", "mixed"):
                if mode == base:
                    continue
                comparison, diffs = a40.compare(batch, base, mode)
                paired.append(dict(group=group, **comparison))
                changes.extend(dict(group=group, **d) for d in diffs)
    return summary, paired, changes


def main():
    frozen, rewrites, old, spec = freeze()
    tok = a5.get_provider_tokenizer()
    controls = {(r["group"],r["key"],r["mode"]):r for r in read(a44.DEST/"cases.csv")
                if r["mode"] in ("original_user", "original_mixed")}
    results, marks, traces = [], [], []
    for n, item in enumerate(inputs(frozen, rewrites, old, tok), 1):
        rows, clues, trace = evaluate(*item, tok)
        if trace["group"] not in ("ordinary", "rewrite"):
            for r in rows[:2]:
                prev = controls.pop((r["group"], r["key"], "original_"+r["mode"]))
                for k in ("context","found","complete","evicted","reader","incoming"):
                    assert str(r[k]) == prev[k], (r["key"], k)
        results.extend(rows)
        marks.extend(clues)
        traces.append(trace)
        if n % 20 == 0:
            print(n, flush=True)
    assert n == 170 and not controls
    matched = set(list(rewrites)[6:])
    for table in (results, marks):
        table.extend([dict(r, group="matched") for r in table if r["group"]=="stress" and r["key"] in matched])
    summary, paired, changes = summarize(results, marks)
    for name, table in (("summary",summary), ("paired",paired), ("changes",changes),
                        ("cases",results), ("marks",marks), ("routes",traces)):
        export(name+".csv", table, DEST)
    for mode in policy.MODES:
        groups = {r["group"]:r for r in summary if r["mode"] == mode}
        assert groups["stress"]["absent"] == 21
        assert groups["rewrite"]["absent"] == groups["matched"]["absent"] == 6
        scores = {g:r["complete"] for g,r in groups.items()}
        scores["stress"] = groups["stress"]["restored"]
        regressions = sum(r["complete_delta"]<0 for r in changes if r["group"]=="ordinary"
                          and r["mode"]==mode and r["control"]=="user")
        passed = all(scores[g] >= t for g,t in spec["thresholds"].items()) and not regressions
        print(mode, passed, scores)


if __name__ == "__main__":
    main()
