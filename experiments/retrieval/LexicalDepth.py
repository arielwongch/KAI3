"""Post-hoc lexical depth diagnostic. No changes to A52's frozen replay."""
from experiments.retrieval.LexicalDiscovery import a5, lp, lm, a39, a47, search, export, read, DEST


def main():
    index = {r["key"]:r for r in read(a47.DEST.parent/"packing-ceiling/misses.csv")
             if r["group"]=="multi-session" and r["reason"]=="pool"}
    assert len(index)==9
    rows = []
    for case in lp.read(lp.DATA/"longmemeval_s_cleaned.json"):
        key = case["question_id"]
        if key not in index:
            continue
        data = lp.read(a39.source.OUT/f"multi-{key}.json")
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries, "session_index")
        order = a5.search([[e] for e in entries], [], case["question"], "lexical", "session_index")
        blocked = {search.mp.ident(e) for j in data["original"] + data["pool"] for e in pairs[j]}
        hits = [i for i in order if search.mp.ident(entries[i]) not in blocked]
        sessions = {}
        for i, entry in enumerate(entries):
            sessions.setdefault(entry.metadata["session_index"], []).append(i)
        blocked_sessions = {e.metadata["session_index"] for e in entries if search.mp.ident(e) in blocked}
        gold = a5.marked_ids(case) - blocked
        assert len(gold)==int(index[key]["outside_pool"])
        for i,e in enumerate(entries):
            if search.mp.ident(e) in gold:
                common = set(a5.terms(a5.clean(e))) & set(a5.terms(case["question"]))
                assert (i in hits) == bool(common)
                session = e.metadata["session_index"]
                distances = [abs(i-j) for j in sessions[session] if j in order and j!=i]
                rows.append(dict(key=key, position=i, speaker=e.metadata["speaker"],
                                 common_terms=len(common), unseen_rank=hits.index(i)+1 if common else "",
                                 session_seen=int(session in blocked_sessions),
                                 closest_other_hit=min(distances) if distances else ""))
    assert len(rows)==sum(int(r["outside_pool"]) for r in index.values())
    export("depth.csv", rows, DEST)
    print(len(rows), "outside-pool marks")


if __name__ == "__main__":
    main()
