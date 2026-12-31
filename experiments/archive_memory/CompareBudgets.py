"""Offline evidence and answer analysis for the fixed-budget paired experiment."""
import csv
from collections import Counter
from hashlib import sha256
import json
from statistics import mean, median
from experiments.archive_memory.PairBudgets import BASE, OUT, CAPS, FILE, read
from experiments.archive_memory.PrepareHistories import ROOT

WEEK = ROOT / "weekly result/2026-12-21"
DEST = WEEK / "context-budgets"


def export(name, rows):
    with (DEST / name).open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def compare():
    DEST.mkdir(exist_ok=True)
    plan = read(OUT / FILE)
    with (WEEK / "paired-failures/retrieval-checks.csv").open(encoding="utf-8-sig") as f:
        focus = {(r["sample"], int(r["derived_index"])): r for r in csv.DictReader(f)}
    qa = {(s["sample_id"],j): q for s in read(BASE / "dataset.json") for j,q in enumerate(s["qa"])}
    assert len(focus) == 24 and focus.keys() <= qa.keys()
    assert {(r["sid"], r["j"]):r["question"] for r in plan["rankings"]} == {k:q["question"] for k,q in qa.items()}
    units = {}
    for s in read(BASE / "dataset.json"):
        sessions = sorted((int(k.split("_")[1]), v) for k,v in s["conversation"].items()
                          if k.startswith("session_") and isinstance(v, list))
        units[s["sample_id"]] = [[t["dia_id"] for t in turns[i:i+2]]
                                 for _,turns in sessions for i in range(0,len(turns),2)]
    rank = {}
    for r in plan["rankings"]:
        pairs = units[r["sid"]]
        assert sorted(r["ranking"]) == list(range(len(pairs)))
        rank[r["sid"], r["j"]] = {source: n for n,i in enumerate(r["ranking"],1) for source in pairs[i]}
    original = {(s,j):n for s,j,n in read(BASE / "indices.json")}
    cases = {cap:{} for cap in CAPS}
    for row in plan["rows"]:
        sid, j, cap = row["sid"], row["j"], row["budget"]
        key = sid,j
        q = qa[key]
        gold = set(" ".join(q["evidence"]).split()) if q["category"] != 5 else set()
        assert 0 < row["tokens"] <= cap and row["arm"] == f"pairs_{cap}"
        assert key not in cases[cap]
        ids = set(row["ids"])
        selected = [pair for pair in units[sid] if ids.intersection(pair)]
        assert [i for pair in selected for i in pair] == row["ids"]
        r = dict(sample=sid, derived_index=j, original_index=original[key], category=q["category"],
                 priority=int(key in focus), cap=cap, reader_tokens=row["tokens"], raw_turns=len(row["ids"]),
                 pair_count=len(selected), total_pairs=len(units[sid]),
                 last_cited_pair_rank=max((rank[key][i] for i in gold), default=None),
                 cited=len(gold), found=len(gold.intersection(row["ids"])),
                 missing=" ".join(sorted(gold.difference(row["ids"]))),
                 retrieval_ms=round(1000*(row["rank_seconds"]+row["pack_seconds"]), 3),
                 correct=None, answer_tokens=None, answer_seconds=None, reused=None)
        path = OUT / "cases" / f"{sid}-{j}-{row['arm']}.json"
        if path.exists():
            response = read(path)
            identity = sha256(json.dumps([plan["source"],row["texts"],q],sort_keys=True).encode()).hexdigest()
            assert identity == response["identity"]
            if "judge" in response:
                if response.get("reused_from"):
                    prior = read(OUT / "cases" / (response["reused_from"]+".json"))
                    assert all(response[f] == prior[f] for f in ("identity","prediction","judge"))
                r.update(correct=response["judge"]["correct"], answer_tokens=response["answer_tokens"],
                         answer_seconds=response["answer_seconds"], reused=int("reused_from" in response))
                assert r["correct"] in (0,1)
        cases[cap][key] = r
    assert all(rows.keys() == qa.keys() for rows in cases.values())
    groups = {"all": list(qa), "answerable":[k for k in qa if qa[k]["category"] != 5],
              "priority":list(focus)}
    for cat in range(1,6):
        groups[f"cat{cat}"] = [k for k in qa if qa[k]["category"] == cat]
    groups["single_source"] = [k for k,r in cases[1200].items() if r["cited"] == 1]
    groups["multi_source"] = [k for k,r in cases[1200].items() if r["cited"] > 1]
    for sid in sorted({k[0] for k in qa}):
        groups[sid] = [k for k in qa if k[0] == sid]
    summary = []
    ready = all(r["correct"] is not None for rows in cases.values() for r in rows.values())
    for group, keys in groups.items():
        for cap in CAPS:
            rows = [cases[cap][k] for k in keys]
            annotated = [r for r in rows if r["cited"]]
            complete = [r for r in annotated if not r["missing"]]
            r = dict(group=group, cap=cap, n=len(rows), annotated=len(annotated),
                     complete=len(complete), any_found=sum(bool(x["found"]) for x in annotated),
                     mean_reader=round(mean(x["reader_tokens"] for x in rows),1),
                     mean_retrieval_ms=round(mean(x["retrieval_ms"] for x in rows),2))
            if ready:
                r.update(correct=sum(x["correct"] for x in rows),
                         correct_complete=sum(x["correct"] for x in complete),
                         mean_api_tokens=round(mean(x["answer_tokens"] for x in rows),1),
                         mean_answer_s=round(mean(x["answer_seconds"] for x in rows),3),
                         median_answer_s=round(median(x["answer_seconds"] for x in rows),3),
                         reused=sum(x["reused"] for x in rows))
            summary.append(r)
            if group in ("all","priority","multi_source"):
                print(r)
    export("summary.csv", summary)
    export("cases.csv", [cases[c][k] for k in qa for c in CAPS])
    if not ready:
        print("Pending judgments")
        return
    pairs = []
    for lo, hi in ((1200,3200),(3200,6000),(1200,6000)):
        for group, keys in groups.items():
            delta = Counter(cases[hi][k]["correct"]-cases[lo][k]["correct"] for k in keys)
            gained = [k for k in keys if cases[lo][k]["missing"] and not cases[hi][k]["missing"]]
            lost = [k for k in keys if cases[hi][k]["missing"] and not cases[lo][k]["missing"]]
            pairs.append(dict(group=group, lower=lo, higher=hi, wins=delta[1], losses=delta[-1],
                              ties=delta[0], gained_all_ids=len(gained), lost_all_ids=len(lost),
                              gained_ids_and_win=sum(cases[hi][k]["correct"]>cases[lo][k]["correct"] for k in gained)))
    export("paired.csv", pairs)
    priority = []
    for k, old in focus.items():
        item = dict(sample=k[0], derived_index=k[1], question=old["question"], prior_cap=old["cap"])
        for cap in CAPS:
            r = cases[cap][k]
            item[f"missing_{cap}"] = r["missing"]
            item[f"correct_{cap}"] = r["correct"]
        item["last_cited_pair_rank"] = r["last_cited_pair_rank"]
        item["pairs_at_6000"] = r["pair_count"]
        item["total_pairs"] = r["total_pairs"]
        priority.append(item)
    export("priority.csv", priority)


if __name__ == "__main__":
    compare()
