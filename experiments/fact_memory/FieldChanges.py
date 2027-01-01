"""B6. Require that a status or action targets the field before routing review."""
import re

from experiments.fact_memory.PersonalWiki import Change
from experiments.fact_memory import WriteVerification as b4
from experiments.fact_memory import WithdrawalReview as b5

# These patterns match the entire assertion, including its argument boundaries.
DIRECT = (
    r"i(?: have|'ve)? (?:parted ways with|stopped using|relinquished|handed in|surrendered) my FIELD",
    r"my FIELD (?:is (?:no more|out of use|no longer usable|no longer mine)|"
    r"has been (?:withdrawn|decommissioned|disabled))",
    r"(?:please )?(?:revoke|withdraw|retire|deactivate) my FIELD",
)
# Weaker first-person evidence can request review, never a deletion.
POSSIBLE = (
    r"my FIELD (?:is|was|has been|went|turned) (?:dead|over|closed|scrapped|"
    r"outdated|out of date|unusable|disabled|withdrawn|expired|voided|terminated|"
    r"decommissioned|shut down|returned|wrong|no longer \w+)(?: .*)?",
    r"(?:i(?:'ve| have)? )?(?:scrapped|returned|turned in|wiped|ditched|dropped|"
    r"gave up|revoked|withdrew|quit using|stopped using|retired|deactivated) my FIELD",
    r"my FIELD (?:should (?:say|be|read)|needs? (?:changing|correcting)|has expired)\b.*",
    r"i (?:got|entered|wrote|spelled) my FIELD wrong\b.*",
    r"(?:please )?(?:replace|revise|amend|correct|change|fix) (?:the (?:entry|value) for )?my FIELD"
    r"(?: (?:with|to) .*)?",
)


def decide(turn, fields):
    prior = b5.decide(turn, fields)
    text = " ".join(turn.text.replace("’", "'").split()).rstrip(".!")
    matches = [f for f in fields if re.search(rf"\b{re.escape(f)}\b", text, re.I)]
    if turn.role != "user" or len(matches) != 1 or b4.DATES.search(text):
        return prior
    if b5.HEDGE.search(text) or b4.BLOCK.search(text):
        return prior

    def attached(patterns):
        return any(re.fullmatch(p.replace("FIELD", re.escape(matches[0])), text, re.I) for p in patterns)

    if attached(DIRECT):
        field = matches[0]
        return b5.Plan((Change(field, None, turn.day, turn.day),), False, "field withdrawal")
    if not prior.writes or any(c.value is not None for c in prior.writes):
        if attached(POSSIBLE):
            return b5.Plan((), True, "possible field change")
    if prior.flag and not prior.writes:
        return b5.Plan((), False, "no attached change")
    return prior
