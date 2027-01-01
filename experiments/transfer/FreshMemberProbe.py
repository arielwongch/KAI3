"""Conditional diagnostic. Given a marked pair, which member is offered?"""
from experiments.transfer.FreshUserTransfer import cohort, DEST, a5, lm, lp, mp, a10
from experiments.transfer.FreshUserAudit import write
from experiments.speaker_routing.UserFirst import user_first


def proposed(pair, question):
    terms = set(a5.terms(question))
    keyword = max(pair, key=lambda e: len(terms.intersection(a5.terms(a10.a9.spoken([e])))))
    return keyword, user_first(pair, keyword)


def main():
    cases, manifest = cohort()
    assert manifest == lp.read(DEST / "cohort.json")
    rows = []
    for group in ("selected", "assistant_reserve"):
        for key in manifest[group]:
            case = cases[key]
            gold = a5.marked_ids(case)
            pairs = a5.group(lm.history_entries(case), "session_index")
            for j, pair in enumerate(pairs):
                keyword, first = proposed(pair, case["question"])
                for entry in pair:
                    if mp.ident(entry) not in gold:
                        continue
                    rows.append(dict(group=group, key=key, pair_index=j, speaker=entry.metadata["speaker"],
                                     mixed=int(len({e.metadata["speaker"] for e in pair}) == 2),
                                     keyword=int(keyword is entry), user_first=int(first is entry)))
    write("member-probe.csv", rows)
    for group in ("selected", "assistant_reserve"):
        for speaker in ("assistant", "user"):
            batch = [r for r in rows if r["group"] == group and r["speaker"] == speaker]
            print(group, speaker, len(batch), {k: sum(r[k] for r in batch)
                                               for k in ("mixed", "keyword", "user_first")})


if __name__ == "__main__":
    main()
