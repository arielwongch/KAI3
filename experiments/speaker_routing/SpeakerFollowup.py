"""Exploratory A27 follow-up after inspecting the frozen router's errors."""
import re

from experiments.speaker_routing.SpeakerRouteEval import read, write, compare, summarize, DEST, A26, lp, router


def followup(question):
    mode, reason = router.route(question)
    if mode == "pair_keyword":
        return mode, reason
    text = " ".join(question.casefold().replace("’", "'").split())
    previous = re.search(r"\b(?:our|the) (?:prior|previous|earlier|last) (?:conversation|chat|discussion)\b", text)
    recall = re.search(r"\b(?:remind me|recall|remember|confirm)\b", text)
    personal = re.search(r"\b(?:i|my|we)\b", text[recall.end():]) if recall else False
    if previous and recall and not personal:
        return "pair_keyword", "shared_context"
    return mode, reason


def main():
    router.main()
    frozen = read(DEST / "routes.csv")
    queries = {s["question_id"]: s["question"] for s in lp.read(lp.DATA / "longmemeval_s_cleaned.json")}
    decisions = {}
    for r in frozen:
        key = r["key"]
        question = queries[key]
        assert router.lm.sha(question) == r["query_hash"]
        mode, reason = followup(question)
        decisions[key] = dict(key=key, route=mode, reason=reason, original=r["route"])
    write("exploratory-routes.csv", list(decisions.values()))
    results, summary = [], []
    for group, cases, clues in (("primary", "cases", "clues"), ("reserve", "assistant-reserve", "assistant-clues"),
                                ("stress", "stress-cases", "stress-clues")):
        rows = compare(group, read(A26 / (cases+".csv")), read(A26 / (clues+".csv")), decisions)
        results.extend(r for r in rows if r["policy"] == "routed")
        summary.extend(r for r in summarize(group, rows) if r["policy"] == "routed")
    write("exploratory-summary.csv", summary)
    write("exploratory-cases.csv", results)


if __name__ == "__main__":
    main()
