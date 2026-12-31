"""Audit the A26 freeze, validate contexts, then score evidence offline."""
import csv
from statistics import mean

from experiments.transfer.FreshUserTransfer import OUT, DEST, cohort, family, lp, lm, a5, mp, render


def answers(s):
    return {lm.sha([(t["role"], t["content"]) for t in turns])
            for sid, turns in zip(s["haystack_session_ids"], s["haystack_sessions"])
            if sid in s["answer_session_ids"]}


def shared_sessions(samples, manifest):
    excluded = set(map(family, manifest["excluded"]))
    past = set()
    selected = {}
    for s in samples:
        key = s["question_id"]
        if family(key) in excluded:
            past.update(answers(s))
        elif key in manifest["selected"]:
            selected[key] = answers(s)
    seen, duplicates = set(), set()
    for key in manifest["selected"]:
        assert not past.intersection(selected[key])
        if seen.intersection(selected[key]):
            duplicates.add(key)
        seen.update(selected[key])
    return duplicates


def audit(case, data, tok):
    entries = list(lm.history_entries(case))
    pairs = a5.group(entries, "session_index")
    positions = {mp.ident(e): i for i, e in enumerate(entries)}
    speaker = {mp.ident(e): e.metadata["speaker"] for e in entries}
    rows = data["rows"]
    prior = set(rows["prior"]["ids"])
    original = [{mp.ident(e) for e in pairs[j]} for j in data["original"]]
    assert set.union(*original) == prior
    owner = {mp.ident(e): j for j in data["pool"] for e in pairs[j]}
    assert prior.isdisjoint(owner)
    gold = a5.marked_ids(case)
    assert gold and gold <= positions.keys()
    baseline = set(rows["pair_keyword"]["ids"])
    results, traces = [], []
    for mode, row in rows.items():
        ids = set(row["ids"])
        new = ids - prior
        assert len(new) == len(row.get("added", [])) <= 2
        assert {owner[i] for i in new} == set(row.get("added", []))
        assert all(not p & ids or p <= ids for p in original)
        if mode == "user_first":
            for i in new:
                assert speaker[i] == "user" or all(
                    e.metadata["speaker"] != "user" for e in pairs[owner[i]])
        assert 0 < tok.count(render(entries, row["ids"])) == row["reader"] <= 3200
        raw = "\n\n".join(entries[positions[i]].text for i in row["ids"])
        assert tok.count(raw) == row["tokens"] <= 3200
        incoming = sum(tok.count(entries[positions[i]].text)+1 for i in new)
        assert incoming == row.get("incoming", 0) <= 800
        results.append(dict(key=case["question_id"], kind=case["question_type"], mode=mode,
                            required=len(gold), found=len(gold & ids), complete=int(gold <= ids),
                            gained=int(gold <= ids and not gold <= baseline),
                            lost=int(gold <= baseline and not gold <= ids),
                            recovered=len(gold & new), evicted=len((gold & prior) - ids),
                            incoming=incoming, reader=row["reader"], context=lm.sha(row["ids"])))
    for i in sorted(gold, key=positions.get):
        traces.append(dict(key=case["question_id"], position=positions[i], speaker=speaker[i],
                           in_pool=int(i in owner), **{name: int(i in row["ids"]) for name, row in rows.items()}))
    return results, traces


def summarize(rows, group, mode):
    group_rows = [r for r in rows if r["mode"] == mode]
    totals = {k: sum(r[k] for r in group_rows) for k in
              ("required", "found", "complete", "gained", "lost", "recovered", "evicted")}
    return dict(group=group, mode=mode, n=len(group_rows), **totals,
                mean_incoming=round(mean(r["incoming"] for r in group_rows), 2),
                mean_reader=round(mean(r["reader"] for r in group_rows), 2))


def write(name, rows):
    with (DEST / name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    cases, manifest = cohort()
    assert manifest == lp.read(DEST / "cohort.json")
    duplicates = shared_sessions(lp.read(lp.DATA / "longmemeval_s_cleaned.json"), manifest)
    tok = a5.get_provider_tokenizer()
    rows, clues = [], []
    for key in manifest["selected"]:
        data = lp.read(OUT / f"{key}.json")
        assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
        results, trace = audit(cases[key], data, tok)
        rows.extend(results)
        clues.extend(trace)
    assert len(rows) == 126
    groups = {"all": rows, "unique_answer_sessions": [r for r in rows if r["key"] not in duplicates]}
    for kind in manifest["quotas"]:
        groups[kind] = [r for r in rows if r["kind"] == kind]
        assert len(groups[kind]) == 3 * manifest["quotas"][kind]
    summary = [summarize(batch, group, mode) for group, batch in groups.items()
               for mode in ["prior"] + manifest["arms"]]
    roles = []
    for speaker in ("user", "assistant"):
        batch = [r for r in clues if r["speaker"] == speaker]
        for mode in manifest["arms"]:
            roles.append(dict(speaker=speaker, mode=mode, required=len(batch),
                              prior=sum(r["prior"] for r in batch), in_pool=sum(r["in_pool"] for r in batch),
                              found=sum(r[mode] for r in batch),
                              recovered=sum(r[mode] and not r["prior"] for r in batch),
                              evicted=sum(r["prior"] and not r[mode] for r in batch)))
    write("summary.csv", summary)
    write("cases.csv", rows)
    write("clues.csv", clues)
    write("speakers.csv", roles)
    print("Duplicate sensitivity exclusions", sorted(duplicates))


if __name__ == "__main__":
    main()
