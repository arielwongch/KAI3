"""A27. Freeze a deterministic query-only choice before joining A26 results."""
import csv
import re
from experiments.FrozenSources import historical_source
from hashlib import sha256
from pathlib import Path

from experiments.transfer.FreshUserTransfer import DEST as A26, lp, lm

DEST = A26.parent / "speaker-routing"
PAST = (r"said|told|suggested|recommended|advised|mentioned|provided|gave|sent|shared|"
        r"showed|listed|wrote|explained|described|proposed|created|generated|offered|"
        r"outlined|included|made|designed|drafted|calculated|called|named|helped|"
        r"came up with|put together|talked about|answered|replied|noted|identified|"
        r"taught|warned|pointed out|discussed|used")
NOUN = (r"advice|suggestions?|recommendations?|replies|reply|answers?|responses?|"
        r"examples?|lists?|plans?|instructions?|explanations?|tips?|code|recipes?|"
        r"itinerar(?:y|ies)|drafts?|messages?|guides?|ideas?|outputs?|feedback")
RULES = (
    ("past_statement", rf"\byou(?:'ve|'d)?(?: \w+){{0,3}} (?:{PAST})\b"),
    ("past_question", r"\b(?:did|had|were) you\b"),
    ("previous_output", rf"\b(?:your|the assistant's) (?:\w+ ){{0,3}}(?:{NOUN})\b"),
    ("earlier_response", rf"\b(?:previous|last|earlier|prior|original) (?:{NOUN})\b"),
    ("past_request", r"\b(?:i asked you to|you were going to|according to you|you and i discussed)\b"),
)


def route(question):
    text = " ".join(question.casefold().replace("’", "'").split())
    for name, pattern in RULES:
        if re.search(pattern, text):
            return "pair_keyword", name
    return "user_first", "default"


def main():
    manifest = lp.read(A26 / "cohort.json")
    source = lp.DATA / "longmemeval_s_cleaned.json"
    assert sha256(source.read_bytes()).hexdigest() == manifest["source"]
    questions = {s["question_id"]: s["question"] for s in lp.read(source)}
    keys = manifest["selected"] + manifest["assistant_reserve"]
    assert len(keys) == len(set(keys)) == 63
    records = []
    for key in keys:
        mode, reason = route(questions[key])
        records.append(dict(key=key, route=mode, reason=reason, query_hash=lm.sha(questions[key])))
    DEST.mkdir(exist_ok=True)
    path = DEST / "routes.csv"
    signature = dict(source=manifest["source"], router=historical_source(Path(__file__))[1],
                     decisions=lm.sha(records))
    if path.exists():
        with path.open(encoding="utf8") as f:
            assert list(csv.DictReader(f)) == records
        assert lp.read(DEST / "freeze.json") == signature
    else:
        with path.open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
        lp.save(DEST / "freeze.json", signature)
    print(len(records), "routes frozen")


if __name__ == "__main__":
    main()
