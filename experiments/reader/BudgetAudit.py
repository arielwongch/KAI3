"""Score and verify both fixed budgets before replaying the two frozen routing policies."""
import csv
from random import Random
from statistics import mean
from types import SimpleNamespace

from experiments.reader.ContextBudgets import CACHE, DEST, SOURCE, DialogueArchive, archive, digest, fit, norm, route, sha256
from Benchmark import exact_match, f1, normalize, token_f1

MODES = ("small", "wide", "rule", "learned")


def contains_reference(prediction, answer):
    """Post-hoc literal check. A negated answer can still contain the phrase."""
    words = normalize(prediction)
    target = normalize(answer)
    return int(bool(target) and any(words[i:i+len(target)] == target
                                   for i in range(len(words)-len(target)+1)))


def selected_cap(mode, decision):
    if mode == "small":
        return 3200
    if mode == "wide":
        return 6000
    if mode not in ("rule", "learned"):
        raise ValueError(mode)
    return 6000 if decision[mode] else 3200


def verify(spec, data, tok):
    assert spec["source"] == sha256(SOURCE.read_bytes()).hexdigest()
    assert spec["tokenizer"] == tok.identity
    train = archive.read(CACHE.parent/"d3/previous.json")
    assert spec["training"] == digest([{k:r[k] for k in ("group","features","first","required","key")}
                                       for r in train if r["dataset"]=="LoCoMo"])
    seen = set()
    for sid, indices in spec["selected"].items():
        sample = data[sid]
        pairs = archive.group(archive.conversation_entries(sample["conversation"]), "session")
        index = SimpleNamespace(units=pairs, tokenizer=tok,
                                length=[tok.count("\n\n".join(e.text for e in p)) for p in pairs])
        model = fit(train, sid)
        for j in indices:
            qa = sample["qa"][j]
            key = f"{sid}-{j}"
            assert norm(qa["question"]) not in seen
            seen.add(norm(qa["question"]))
            result = archive.read(CACHE/(key+".json"))
            assert result["key"] == [sid,j]
            assert result["order"] == spec["caps"][::1 if len(seen)%2 else -1]
            rank = result["ranking"]
            assert sorted(rank) == list(range(len(pairs)))
            contexts = result["contexts"]
            check = route((key,pairs,rank,contexts["3200"],qa),tok,model)
            assert check == result["decision"]
            gold = set(" ".join(qa["evidence"]).split())
            assert gold and qa["category"] != 5
            outcomes = {}
            for cap in spec["caps"]:
                entries, tokens = DialogueArchive.pack(index,rank,cap)
                ids = [e.metadata["dialogue_id"] for e in entries]
                text = "\n\n".join(e.text for e in entries)
                r = contexts[str(cap)]
                assert ids == r["ids"] and tokens == r["tokens"] <= cap
                assert r["input_hash"] == digest([spec,qa["question"],text])
                assert 0 < r["prompt"] < spec["options"]["num_ctx"] - spec["options"]["num_predict"]
                out = r["answer"]
                answers = (out,qa["answer"],qa["category"])
                outcomes[cap] = dict(cap=cap, tokens=tokens, prompt=r["prompt"], output=r["output"],
                                     clipped=int(r["stop"]=="length"), ms=r["ms"],
                                     em=int(exact_match(*answers)), token_f1=token_f1(*answers),
                                     phrase=contains_reference(out, qa["answer"]),
                                     whole_f1=f1(out,str(qa["answer"])), complete=int(gold<=set(ids)),
                                     required=len(gold), found=len(gold.intersection(ids)))
            for mode in MODES:
                yield dict(key=key, sid=sid, index=j, category=qa["category"], mode=mode,
                           first=check["first"], p_gap=round(check["score"],7),
                           **outcomes[selected_cap(mode,check)])
    assert len(seen) == 80


def paired_interval(rows, metric):
    # Each conversation contributes the same number of questions.
    groups = sorted({r["sid"] for r in rows})
    by_key = {(r["key"],r["mode"]):r for r in rows}
    gaps = [mean(r[metric]-by_key[r["key"],"wide"][metric] for r in rows
                 if r["mode"]=="rule" and r["sid"]==sid) for sid in groups]
    rng = Random(418)
    draws = sorted(mean(rng.choices(gaps,k=len(gaps))) for _ in range(5000))
    return tuple(round(x,6) for x in (mean(gaps), draws[124], draws[4874]))


def summarize(rows):
    for category in ["all", *sorted({r["category"] for r in rows})]:
        batch = [r for r in rows if category == "all" or r["category"] == category]
        wide = [r for r in batch if r["mode"] == "wide"]
        for mode in MODES:
            group = [r for r in batch if r["mode"] == mode]
            assert [r["key"] for r in group] == [r["key"] for r in wide]
            def total(k):
                return sum(r[k] for r in group)
            reader = total("prompt") + total("output")
            savings = 1-reader/sum(r["prompt"]+r["output"] for r in wide)
            delta = mean(r["token_f1"]-b["token_f1"] for r,b in zip(group,wide))
            yield dict(category=category, mode=mode, n=len(group),
                       wide=sum(r["cap"]==6000 for r in group), complete=total("complete"),
                       em=total("em"), mean_f1=round(total("token_f1")/len(group),6),
                       whole_f1=round(total("whole_f1")/len(group),6), clipped=total("clipped"),
                       prompt=total("prompt"), output=total("output"), reader_tokens=reader,
                       mean_ms=round(total("ms")/len(group),2), saved=round(savings,6),
                       delta_f1=round(delta,6), passed=int(delta>=-0.02 and savings>=0.15))


def main():
    spec = archive.read(DEST/"freeze.json")
    data = {s["sample_id"]:s for s in archive.read(SOURCE)}
    rows = list(verify(spec,data,archive.get_provider_tokenizer()))
    assert len(rows)==320
    clipped = {r["key"] for r in rows if r["clipped"]}
    checks = []
    for mode in MODES:
        batch = [r for r in rows if r["mode"] == mode]
        common = [r for r in batch if r["key"] not in clipped]
        checks.append(dict(mode=mode, n=len(batch), phrase=sum(r["phrase"] for r in batch),
                           both_unclipped=len(common),
                           unclipped_mean_f1=round(mean(r["token_f1"] for r in common),6) if common else ""))
    for name, results in (("cases",rows),("summary",list(summarize(rows))),("sensitivity",checks)):
        with (DEST/(name+".csv")).open("w",encoding="utf8",newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(results[0]))
            writer.writeheader()
            writer.writerows(results)
    print("Rule vs wide, conversation bootstrap", paired_interval(rows,"token_f1"))


if __name__ == "__main__":
    main()
