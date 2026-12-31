"""B5. Treat field-scoped retirement and correction language separately from keyword hits."""
import re
from dataclasses import dataclass
from experiments.fact_memory.PersonalWiki import Change
from experiments.fact_memory import WriteVerification as b4


@dataclass(frozen=True)
class Plan:
    writes: tuple
    flag: bool
    reason: str


# Only an explicit current first-person state or clear imperative can retire a field.
REVOKE = (
    r"(?:please )?(?:erase|remove|delete|clear) (?:the (?:old )?(?:entry|record) for )?my FIELD"
    r"(?: from (?:the )?(?:file|records|your notes))?",
    r"(?:i(?: have|'ve)? (?:retired|discontinued|cancelled|canceled|abandoned|given up|deactivated)|"
    r"i (?:no longer (?:have|use|keep)|do not (?:have|use)|don't (?:have|use))) my FIELD"
    r"(?: anymore| any more)?",
    r"my FIELD (?:has (?:lapsed|expired|ended|been (?:revoked|cancelled|canceled|retired|deactivated))|"
    r"is (?:retired|inactive|invalid|revoked|discontinued|void|defunct|no longer (?:valid|in use|active)))"
)
AMEND = (
    r"(?:please )?(?:amend|correct|fix|revise|replace) my FIELD(?: (?:to|with)|:) ([\w'-]+(?: [\w'-]+)?)",
    r"(?:the replacement|the correct value) for my FIELD is ([\w'-]+(?: [\w'-]+)?)"
)
HEDGE = re.compile(r"\b(?:if|unless|might|maybe|could|would|may|possibly|considering|suppose|"
                   r"never|said|says|claims|claimed|told|wrote|please don't|asked|example|"
                   r"unsure|doubt|not sure|joking|pretend|plan to|intend to|thinking of)\b|[?\"“”]", re.I)
UNCLEAR = re.compile(r"\b(?:lapsed|ended|retir\w*|revok\w*|revo[ck]ation|withdraw\w*|"
                     r"stop\w*|no longer|anymore|invalid|deactivat\w*|dead|over|void|"
                     r"not in use|out of use|scrap\w*|outdated|out of date|closed|discontinu\w*|"
                     r"amend\w*|typo|wrong|read|replace\w*|revis\w*|correction|instead|"
                     r"should be|should say|should read)\b", re.I)


def decide(turn, fields):
    old = b4.decide(turn, fields)
    if turn.role != "user":
        return Plan((), False, "other")
    text = " ".join(turn.text.replace("’", "'").split()).rstrip(".!").strip()
    names = [f for f in fields if re.search(rf"\b{re.escape(f)}\b", text, re.I)]
    if not names:
        return Plan((), False, "no field")
    if len(names) > 1:
        return Plan(old.accepted, old.review, "multi field fallback")
    field = names[0]
    # Preserve supported backdates through the prior method.
    if b4.DATES.search(text):
        return Plan(old.accepted, old.review, "dated fallback")
    if HEDGE.search(text):
        return Plan((), False, "uncertain or attributed")
    for patterns, reason in ((REVOKE, "direct withdrawal"), (AMEND, "direct amendment")):
        for pattern in patterns:
            m = re.fullmatch(pattern.replace("FIELD", re.escape(field)), text, re.I)
            if m:
                value = m[1] if m.lastindex else None
                return Plan((Change(field, value, turn.day, turn.day),), False, reason)
    # Ask about unresolved change language. Do not store a status word as a value.
    if UNCLEAR.search(text) and not (old.accepted and not old.review and
                                     (b4.SIGNAL.search(text) or any(c.value is None for c in old.accepted))):
        return Plan((), True, "unresolved status")
    if old.accepted:
        return Plan(old.accepted, old.review, "verified fallback")
    if old.proposals and not b4.BLOCK.search(text):
        return Plan((), True, "weak proposal")
    # Generic verbs in unrelated sentences are too weak to consume review credit.
    return Plan((), False, "no assertion")


def allow(day, used):
    """One credit per eight-turn block, carried over, no borrowing."""
    return used < 1 + (day-1)//8
