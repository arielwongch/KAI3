"""Independent rank, mark, adjacency and capacity checks on C3's cached inputs."""
from collections import Counter
import csv

from experiments.event_retrieval.LinkTransfer import a5, CACHE, DATA, DEST, lm, normalize, read


def follow(ranking, sessions):
    """Derive the rule directly from its definition, without the C1 code."""
    offered = []
    for seed in ranking[:4]:
        for delta in (-1, 1, -2, 2):
            j = seed + delta
            if j < 0 or j >= len(sessions) or sessions[j] != sessions[seed]:
                continue
            if j not in ranking[:10] and j not in offered:
                offered.append(j)
                break
    return offered, ranking[:10] + offered + [i for i in ranking[10:] if i not in offered]


def pack(order, pairs, cost, tok):
    available, selected = 3200, []
    for j in order:
        if cost[j] <= available:
            selected.append(j)
            available -= cost[j] + 1
    while selected:
        turns = [e for j in sorted(selected) for e in pairs[j]]
        count = tok.count("\n\n".join(e.text for e in turns))
        if count <= 3200:
            return selected, [e.metadata["dialogue_id"] for e in turns], count
        selected.pop()
    raise AssertionError("No valid context")


def main():
    manifest = read(DEST / "cohort.json")
    tok = a5.get_provider_tokenizer()
    samples = read(DATA / "longmemeval_s_cleaned.json")
    cases = {s["question_id"]:s for s in samples}
    with (DEST / "cases.csv").open(encoding="utf8") as f:
        refs = {(r["key"],r["mode"]):r for r in csv.DictReader(f)}
    blocked = {k.split("_abs")[0] for k in manifest["excluded"]}
    # Check for verbatim marked-message reuse, including in previous distractor sessions.
    messages = set()
    previous_ids = set()
    previous_signatures = set()
    def signature(turns):
        return tuple((m["role"], normalize(m["content"])) for m in turns)
    for s in samples:
        if s["question_id"].split("_abs")[0] in blocked:
            previous_ids.update(s["haystack_session_ids"])
            for turns in s["haystack_sessions"]:
                sig = signature(turns)
                messages.update(sig)
                previous_signatures.add(sig)
    records = []
    for key in manifest["selected"]:
        case = cases[key]
        assert key.split("_abs")[0] not in blocked
        assert not previous_ids.intersection(case["answer_session_ids"])
        for sid, turns in zip(case["haystack_session_ids"], case["haystack_sessions"]):
            if sid in case["answer_session_ids"] or any(t.get("has_answer") for t in turns):
                assert sid not in previous_ids and signature(turns) not in previous_signatures
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries, "session_index")
        sessions = [p[0].metadata["session_index"] for p in pairs]
        costs = [tok.count("\n\n".join(e.text for e in p)) for p in pairs]
        raw = read(CACHE / f"{key}.json")
        order = raw["ranking"]
        assert raw["identity"] == lm.sha([manifest, key, tok.identity])
        assert sorted(order) == list(range(len(pairs)))
        promoted, adjacent = follow(order, sessions)
        original, ids, n = pack(order,pairs,costs,tok)
        revised, ids2, n2 = pack(adjacent,pairs,costs,tok)
        assert ids == raw["ids"] and n == raw["tokens"]
        marks = a5.marked_ids(case)
        for name, outcome, size in [("unlinked",ids,n), ("adjacent",ids2,n2)]:
            r = refs.pop((key,name))
            assert len(marks)==int(r["required"]) and len(marks.intersection(outcome))==int(r["found"])
            assert int(marks <= set(outcome)) == int(r["complete"]) and int(r["tokens"]) == size
            assert len(marks.intersection(set(outcome)-set(ids)))==int(r["gained"])
            assert len(marks.intersection(set(ids)-set(outcome)))==int(r["lost"])
        extra = set(promoted) - set(original)
        through = set(revised) & extra
        def count_marks(indices):
            return sum(e.metadata["dialogue_id"] in marks for i in indices for e in pairs[i])
        duplicate = sum((m["role"],normalize(m["content"])) in messages
                        for turns in case["haystack_sessions"] for m in turns if m.get("has_answer") is True)
        records.append(dict(key=key,group=case["question_type"],promoted=len(promoted),
                            outside_original=len(extra),new_packed=len(through),
                            offered_missing_marks=count_marks(extra),
                            gained_by_promotion=count_marks(through),
                            shared_message_text=duplicate,
                            original_pairs=len(original),adjacent_pairs=len(revised),
                            room_after_ten=max(0,3200-sum(costs[i]+1 for i in original if i in order[:10])),
                            promoted_positions=" ".join(map(str,promoted)),
                            added_positions=" ".join(map(str,sorted(set(revised)-set(original)))),
                            removed_positions=" ".join(map(str,sorted(set(original)-set(revised))))))
    assert not refs and len(records)==36
    with (DEST/"capacity.csv").open("w",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    print("Verified",len(records)*2,"packed contexts")
    for field in ("promoted","outside_original","new_packed","offered_missing_marks",
                  "gained_by_promotion","shared_message_text","original_pairs"):
        print(field,sum(r[field] for r in records),Counter(r[field] for r in records))


if __name__ == "__main__":
    main()
