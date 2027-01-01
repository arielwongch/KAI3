"""Adapt the public Schema-Guided Dialogue test set to linked address recall."""
from datetime import date, timedelta
from hashlib import sha256
from experiments.transfer.IndependentTransfer import OUT, DEST, lp, lm, prepare, fingerprint, policy, A32

URL = "https://raw.githubusercontent.com/google-research-datasets/dstc8-schema-guided-dialogue/master/test/"
DOMAINS = {"Hotels_4": ("place_name", "street_address"), "Events_3": ("venue", "venue_address")}
TEMPLATES = ("What street address did you give me for {}?",
             "Can you remind me of the address of {}?",
             "What was the street address for {} in our earlier conversation?",
             "Where exactly is {}? Please give the street address.")


def actions(turn, service, act, slot):
    return [a for f in turn["frames"] if f["service"] == service
            for a in f["actions"] if a["act"] == act and a["slot"] == slot]


def target(dialogue, service):
    entity, slot = DOMAINS[service]
    turns = dialogue["turns"]
    offer = None
    for i, t in enumerate(turns):
        if t["speaker"] != "SYSTEM":
            continue
        names = actions(t, service, "OFFER", entity)
        if names:
            name = names[0]["values"][0]
            offer = (i, name) if name.casefold() in t["utterance"].casefold() else None
        info = actions(t, service, "INFORM", slot)
        if (not offer or not info or offer[0] >= i or not i or
                not actions(turns[i-1], service, "REQUEST", slot)):
            continue
        address = info[0]["values"][0]
        if address.casefold() not in t["utterance"].casefold():
            continue
        if sum(address.casefold() in x["utterance"].casefold() for x in turns) == 1:
            return offer[0], i, offer[1], address


def history(key, group, answer_id, answer_index, question):
    sessions, dates = [], []
    for n, dialogue in enumerate(group):
        messages = []
        for i, turn in enumerate(dialogue["turns"]):
            role = {"USER": "user", "SYSTEM": "assistant"}[turn["speaker"]]
            assert role == ("assistant" if i % 2 else "user")
            messages.append(dict(role=role, content=turn["utterance"],
                                 has_answer=dialogue["dialogue_id"] == answer_id and i == answer_index))
        sessions.append(messages)
        dates.append(str(date(2020, 1, 1) + timedelta(days=n)))
    return dict(question_id=key, question=question, question_type="single-session-assistant",
                haystack_session_ids=[d["dialogue_id"] for d in group], haystack_sessions=sessions,
                haystack_dates=dates, answer_session_ids=[answer_id])


def cohort():
    files = [OUT / f"dialogues_{i:03d}.json" for i in range(1, 4)]
    digests = {p.name: sha256(p.read_bytes()).hexdigest() for p in files}
    rows = [r for p in files for r in lp.read(p)]
    assert len({r["dialogue_id"] for r in rows}) == len(rows)
    rows.sort(key=lambda d: lm.sha(["a33-sgd-v1", d["dialogue_id"]]))
    targets, used, names, values = [], set(), set(), set()
    for service in DOMAINS:
        count = 0
        for d in rows:
            if d["dialogue_id"] in used:
                continue
            result = target(d, service)
            if not result:
                continue
            offer, answer, name, address = result
            if name.casefold() in names or address.casefold() in values:
                continue
            names.add(name.casefold())
            values.add(address.casefold())
            used.add(d["dialogue_id"])
            targets.append((d, service, offer, answer, name, address))
            count += 1
            if count == 12:
                break
        assert count == 12
    groups = [[r[0]] for r in targets]
    texts = {d["dialogue_id"]: "\n".join(t["utterance"] for t in d["turns"]).casefold() for d in rows}
    for same_domain, size in ((True, 5), (False, 15)):
        for group, (_, service, _, _, name, address) in zip(groups, targets):
            for d in rows:
                sid = d["dialogue_id"]
                if sid in used or (same_domain and service not in d["services"]):
                    continue
                if name.casefold() in texts[sid] or address.casefold() in texts[sid]:
                    continue
                group.append(d)
                used.add(sid)
                if len(group) == size:
                    break
            assert len(group) == size
    cases, links = [], {}
    for i, (group, (d, service, offer, answer, name, _)) in enumerate(zip(groups, targets)):
        key = "sgd-" + d["dialogue_id"]
        group.sort(key=lambda x: lm.sha([key, x["dialogue_id"]]))
        q = TEMPLATES[i % len(TEMPLATES)].format(name)
        case = history(key, group, d["dialogue_id"], answer, q)
        cases.append(case)
        links[key] = dict(domain=service, offer=offer, answer=answer, template=i % len(TEMPLATES),
                          sessions=case["haystack_session_ids"], query_hash=lm.sha(q))
    assert fingerprint(policy) == lp.read(A32 / "freeze.json")["policy"]
    return cases, dict(source=URL, files=digests, links=links, policy=fingerprint(policy),
                       primary="guarded", version="a33-sgd-v1")


if __name__ == "__main__":
    prepare(*cohort(), "sgd")
