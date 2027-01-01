"""Rebuild the second search, join blind labels, and measure paired changes."""
import csv
from random import Random
from statistics import mean, median
from types import SimpleNamespace

from experiments.evaluation import BlindPacket as packet
from experiments.reader.SecondSearch import ARMS, DEST, CACHE, archive, d1, d4, digest, inputs, lookup
from Benchmark import token_f1, exact_match, f1
from experiments.reader.BudgetAudit import contains_reference

MODES = (*ARMS, "selective")


def read_csv(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(name, rows):
    with (DEST/name).open("w", encoding="utf8",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def assess(qa, r):
    required = set(" ".join(qa["evidence"]).split())
    found = required.intersection(r["ids"])
    args = (r["answer"], qa["answer"], qa["category"])
    return dict(complete=int(required <= found), found=len(found), required=len(required),
                f1=token_f1(*args), whole=f1(*args[:2]), phrase=contains_reference(*args[:2]),
                exact=exact_match(*args), clipped=int(r["stop"]=="length"), tokens=r["tokens"],
                reader_tokens=r["prompt"]+r["output"], ms=r["ms"])


def replay():
    spec = packet.read(DEST/"freeze.json")
    old = packet.read(d4.DEST/"freeze.json")
    tok = archive.get_provider_tokenizer()
    assert old["tokenizer"] == tok.identity and spec["d4"] == digest(old)
    assert packet.sha256((DEST/"protocol.md").read_bytes()).hexdigest() == spec["protocol"]
    controls = {(r["key"],r["mode"]):r for r in read_csv(d4.DEST/"cases.csv") if r["mode"] in ARMS}
    for key,sid,qa,pairs,prior in inputs():
        raw = packet.read(CACHE/(key+".json"))
        assert raw["binding"] == digest([spec,key,prior])
        baseline = prior["contexts"]["3200"]
        rank = prior["ranking"]
        assert sorted(rank) == list(range(len(pairs)))
        checked = lookup(pairs, rank, baseline, qa["question"], tok)
        assert all(checked[k] == raw[k] for k in ("first","request","ids","tokens"))
        assert raw["request"] == prior["decision"]["rule"]
        index = SimpleNamespace(units=pairs, tokenizer=tok,
                                length=[tok.count(d1.render(pairs,[i])[1]) for i in range(len(pairs))])
        for arm in MODES:
            use = arm == "lookup" or (arm == "selective" and raw["request"])
            r = raw if use else prior["contexts"]["6000" if arm=="wide" else "3200"]
            if use:
                text = checked["text"]
            else:
                entries, count = d4.DialogueArchive.pack(index,rank,6000 if arm=="wide" else 3200)
                text = "\n\n".join(e.text for e in entries)
                assert count == r["tokens"] and [e.metadata["dialogue_id"] for e in entries] == r["ids"]
            assert r["input_hash"] == digest([old,qa["question"],text])
            assert tok.count(text) == r["tokens"] <= (6000 if arm=="wide" else 3200)
            metrics = assess(qa, r)
            if arm in ("small","wide"):
                ref = controls.pop((key,arm))
                assert int(ref["complete"]) == metrics["complete"]
                assert float(ref["token_f1"]) == metrics["f1"]
            yield dict(key=key,sid=sid,mode=arm,category=qa["category"],lookup=int(use),
                       changed=int(r["ids"] != baseline["ids"]), **metrics,
                       prefix_ms=raw["prefix_ms"] if arm in ("selective","lookup") else 0,
                       decision_ms=raw["decision_ms"] if arm=="selective" else 0,
                       search_ms=raw["search_ms"] if use else 0, pack_ms=raw["pack_ms"] if use else 0)
    assert not controls


def interval(gaps):
    rng = Random(527)
    draws = sorted(mean(rng.choices(gaps,k=len(gaps))) for _ in range(5000))
    return draws[124], draws[4874]


def summary(rows):
    base = {r["key"]:r for r in rows if r["mode"]=="small"}
    original = sum(r["reader_tokens"] for r in base.values())
    for mode in MODES:
        batch = [r for r in rows if r["mode"]==mode]
        def total(k):
            return sum(r[k] for r in batch)
        def delta(r):
            return r["f1"]-base[r["key"]]["f1"]
        gaps = [mean(delta(r) for r in batch if r["sid"]==sid)
                for sid in sorted({r["sid"] for r in batch})]
        lo, hi = interval(gaps)
        gain = mean(map(delta,batch))
        passed = gain>=.02 and lo>0 and total("complete")>=sum(r["complete"] for r in base.values()) and total("reader_tokens")<=original*1.05
        yield dict(mode=mode, n=len(batch), lookups=total("lookup"), changed=total("changed"),
                   complete=total("complete"), found=total("found"), required=total("required"),
                   mean_f1=round(total("f1")/len(batch),6), delta=round(gain,6),
                   ci_low=round(lo,6), ci_high=round(hi,6), wins=sum(delta(r)>0 for r in batch),
                   losses=sum(delta(r)<0 for r in batch), whole_f1=round(total("whole")/len(batch),6),
                   exact=int(total("exact")), phrase=total("phrase"), clipped=total("clipped"),
                   reader_tokens=total("reader_tokens"), median_reader_ms=round(median(r["ms"] for r in batch),3),
                   **{"mean_"+k:round(total(k)/len(batch),4) for k in
                      ("prefix_ms","decision_ms","search_ms","pack_ms")}, passed=int(passed))


def calibration(rows):
    prompts, mapping = packet.prepare()
    assert prompts == packet.read(CACHE/"blind.json")
    labels = read_csv(DEST/"labels.csv")
    grades = {r["code"]:r["grade"] for r in labels}
    assert len(grades)==len(labels) and set(grades)=={r["code"] for r in mapping}
    assert set(grades.values()) <= {"full","partial","wrong","ambiguous"}
    values = {(r["key"],r["mode"]):r for r in rows}
    for m in mapping:
        r = values[m["key"],m["mode"]]
        yield dict(**m, grade=grades[m["code"]], f1=r["f1"], complete=r["complete"], phrase=r["phrase"])


def main():
    rows = list(replay())
    assert len(rows)==len({(r["key"],r["mode"]) for r in rows})==320
    review = list(calibration(rows))
    assert len(review)==60
    write_csv("cases.csv", rows)
    write_csv("summary.csv", list(summary(rows)))
    write_csv("review.csv", review)
    print("Verified",len(rows),"cases and",len(review),"blind comparisons")


if __name__ == "__main__":
    main()
