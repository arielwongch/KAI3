"""A46. Paired A45 replays and crossed route/packing counterfactuals."""
from collections import defaultdict
from experiments.speaker_routing.IndirectWording import freeze, DEST, OUT, lm, lp, a5, a45
from experiments.transfer.FreshRecoveryStress import relocate
from experiments.speaker_routing.ConditionalReplyAudit import evaluate, policy, export, read

GROUPS = ("ordinary", "stress", "multi-session")


def compare(original, rewrite, mode):
    """Cross the two routing decisions with the old and rebuilt packs."""
    before, after = original[mode], rewrite[mode]
    old_route = "mixed" if int(before["mixed"]) else "user"
    new_route = "mixed" if int(after["mixed"]) else "user"
    assert before["context"] == original[old_route]["context"]
    assert after["context"] == rewrite[new_route]["context"]
    old, new = int(before["complete"]), int(after["complete"])
    held = int(rewrite[old_route]["complete"])
    switched = int(original[new_route]["complete"])
    return dict(old_route=old_route, new_route=new_route, flipped=int(old_route != new_route),
                original=old, old_pack_new_route=switched, new_pack_old_route=held, rewritten=new,
                pack_delta=held-old, route_delta=new-held, wins=int(new>old), losses=int(new<old),
                mark_delta=int(after["found"])-int(before["found"]),
                prior_lost_before=int(before["evicted"]), prior_lost_after=int(after["evicted"]),
                incoming_delta=int(after["incoming"])-int(before["incoming"]),
                reader_delta=int(after["reader"])-int(before["reader"]))


def summarize(rows):
    fields = ("flipped original old_pack_new_route new_pack_old_route rewritten pack_delta route_delta "
              "wins losses mark_delta prior_lost_before prior_lost_after incoming_delta reader_delta").split()
    for group in GROUPS:
        for mode in policy.MODES:
            batch = [r for r in rows if r["group"] == group and r["mode"] == mode]
            assert len(batch) == len({r["key"] for r in batch}) == 12
            yield dict(group=group, mode=mode, n=len(batch),
                       old_mixed=sum(r["old_route"]=="mixed" for r in batch),
                       new_mixed=sum(r["new_route"]=="mixed" for r in batch),
                       **{f:sum(r[f] for r in batch) for f in fields})


def main():
    cases, manifest = freeze()
    tok = a5.get_provider_tokenizer()
    original = defaultdict(dict)
    for r in read(a45.DEST/"cases.csv"):
        original[r["group"],r["key"]][r["mode"]] = r
    marked = {(r["group"],r["key"],r["mode"],int(r["position"])):r
              for r in read(a45.DEST/"marks.csv")}
    results, marks, routes, pairs_table, aligned = [], [], [], [], []
    for key, case in cases.items():
        data = lp.read(OUT / f"{key}.json")
        assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries, "session_index")
        groups = GROUPS[:2] if key in manifest["groups"]["assistant"] else GROUPS[2:]
        for group in groups:
            prior, pool = data["original"], data["pool"]
            if group == "stress":
                prior, pool = relocate(prior, pool)
            rows, clues, trace = evaluate(group, case, data, entries, pairs, prior, pool, data["extra"], tok)
            results.extend(rows)
            marks.extend(clues)
            routes.append(trace)
            before = original[group,key]
            after = {r["mode"]:r for r in rows}
            for mode in policy.MODES:
                assert int(before[mode]["required"]) == after[mode]["required"]
                pairs_table.append(dict(group=group, key=key, mode=mode, **compare(before, after, mode)))
            for d in clues:
                old = marked[group,key,d["mode"],d["position"]]
                assert d["speaker"] == old["speaker"]
                if group == "stress" and d["speaker"] == "assistant":
                    aligned.append(dict(key=key, mode=d["mode"], position=d["position"],
                                        old_missing=1-int(old["prior"]), new_missing=1-d["prior"],
                                        old_found=int(old["selected"]), new_found=d["selected"],
                                        old_status=old["status"], new_status=d["status"]))
    assert len(results) == 180 and len(routes) == 36
    summary = list(summarize(pairs_table))
    stress = []
    for mode in policy.MODES:
        batch = [r for r in aligned if r["mode"] == mode]
        both = [r for r in batch if r["old_missing"] and r["new_missing"]]
        stress.append(dict(mode=mode, **{side+"_"+metric:sum(r[side+"_missing"] *
                        (r[side+"_found"] if metric=="recovered" else 1) for r in batch)
                        for side in ("old","new") for metric in ("absent","recovered")},
                        matched=len(both), matched_old=sum(r["old_found"] for r in both),
                        matched_new=sum(r["new_found"] for r in both)))
    for name, rows in (("summary",summary), ("paired",pairs_table), ("stress",stress),
                       ("aligned",aligned), ("cases",results), ("marks",marks), ("routes",routes)):
        export(name+".csv", rows, DEST)


if __name__ == "__main__":
    main()
