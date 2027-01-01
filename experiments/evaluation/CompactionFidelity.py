"""Reconcile archived prompt scores and screen exploratory LongMemEval histories."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "weekly result/2026-12-31/fidelity"
DATA = ROOT / "data/longmemeval"
ARCHIVE = ROOT / "experiments/compaction_prompts/results"
ARMS = ("limit_recent_changes", "recent_b")
FACTS = ("commitment", "attribution", "correction", "date", "resolved", "unknown")


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     allow_nan=False).encode()).hexdigest()


def load(name):
    return list(map(json.loads, (ARCHIVE / (name + ".jsonl")).read_bytes().splitlines()))


def joined(split, histories, scores):
    plan, scoring = histories[0], scores[0]
    if scoring["input_digest"] != digest(histories):
        raise ValueError("Unlinked scores")
    for data, stage in ((histories, "history"), (scores, "score")):
        keys = [r["key"] for r in data[1:]]
        if (data[0]["stage"] != stage or data[0]["split"] != split or
                data[0]["jobs"] != keys or keys != plan["jobs"] or
                len(keys) != len(set(map(tuple, keys)))):
            raise ValueError("Invalid job schedule")
    index = {}
    for r, s in zip(histories[1:], scores[1:]):
        if r["status"] != s["status"] or r["metrics"] != s["metrics"]:
            raise ValueError("Score provenance mismatch")
        index[tuple(r["key"])] = (r, s)
    for qid in sorted({k[0] for k in index}):
        for pct in (75, 50, 25):
            pair = [index[qid, arm, pct] for arm in ARMS]
            if len({r["ingested_messages"] for r, _ in pair}) != 1:
                raise ValueError("Ingestion mismatch")
            yield dict(split=split, history=qid, retention=pct), pair


def compare(key, pair):
    for checkpoint in ("middle", "final"):
        for fact in FACTS + (("natural",) if checkpoint == "final" else ()):
            answers = [s["benchmark"] if fact == "natural" else s["scores"][checkpoint][fact]
                       for _, s in pair]
            if fact != "natural" and answers[0]["expected"] != answers[1]["expected"]:
                raise ValueError("Unpaired references")
            c, b = [int(a["correct"]) for a in answers]
            yield dict(**key, checkpoint=checkpoint, probe=fact, control=c, recent_b=b,
                       delta=b-c, control_answer=answers[0].get("answer", answers[0].get("prediction")),
                       b_answer=answers[1].get("answer", answers[1].get("prediction")))


def footprint(key, arm, row):
    attempts = [a for e in row["events"] for a in e["attempts"]]
    committed = [e for e in row["events"] if e["committed"]]
    return dict(**key, arm=arm, status=row["status"], rewrites=len(committed),
                retries=row["metrics"]["retries"], attempts=len(attempts),
                failed_attempts=sum(a["status"] != "accepted" for a in attempts),
                missing_usage=sum(a.get("tokens") is None for a in attempts),
                recorded_tokens=sum(a.get("tokens") or 0 for a in attempts),
                final_tokens=row["final_tokens"], final_bytes=len(row["snapshots"]["final"].encode()),
                before=sum(e["before_tokens"] for e in committed),
                after=sum(e["after_tokens"] for e in committed))


def screen(data, prior):
    def sessions(ids):
        return {s.removeprefix("answer_") for q in ids for s in data[q]["haystack_session_ids"]}
    seen = sessions(prior)
    selected = set()
    counts = Counter()
    for qid, row in sorted(data.items()):
        if qid in prior or qid.removesuffix("_abs") in prior or qid + "_abs" in prior:
            continue
        if qid.endswith("_abs"):
            group = "abstention"
        elif "not functioning" in str(row["answer"]).lower():
            group = "negation"
        elif row["question_type"] == "temporal-reasoning":
            group = "temporal"
        else:
            continue
        ids = sessions([qid])
        evidence = {s.removeprefix("answer_") for s in row["answer_session_ids"]}
        if counts[group] >= 4 or evidence & (seen | selected) or ids & selected:
            continue
        yield dict(history=qid, stratum=group, shared_prior_sessions=len(ids & seen),
                   evidence_sessions=len(evidence), case_sha256=digest(row))
        counts[group] += 1
        selected.update(ids)


def save(name, rows):
    with (OUT / name).open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    data = {r["question_id"]: r for r in json.loads(
        (DATA / "longmemeval_s_cleaned.json").read_bytes())}
    pairs, builds = [], []
    prior = {q for p in DATA.glob("*-ids.json") for q in json.loads(p.read_bytes())}
    prior.update(json.loads((OUT / "exposed.json").read_bytes()))
    for split in ("dev", "heldout"):
        for key, pair in joined(split, load(split), load(split + "-scores")):
            qid = key["history"]
            prior.add(qid)
            for arm, (r, _) in zip(ARMS, pair):
                if r["benchmark"] != {k: data[qid][k] for k in r["benchmark"]}:
                    raise ValueError("Benchmark drift")
                builds.append(footprint(key, arm, r))
            pairs.extend(compare(key, pair))
    OUT.mkdir(parents=True, exist_ok=True)
    save("pairs.csv", pairs)
    save("builds.csv", builds)
    save("candidates.csv", list(screen(data, prior)))


if __name__ == "__main__":
    main()
