"""B4 offline writer. Route uncertain source turns for review without mutating history."""
from dataclasses import dataclass
import re

from experiments.fact_memory.PersonalWiki import Turn, Change
from experiments.fact_memory.FactUpdates import extract


@dataclass(frozen=True)
class Decision:
    proposals: tuple[Change, ...]
    accepted: tuple[Change, ...]
    review: bool
    reason: str


# Explicit negation of a request, attribution, uncertainty or a hypothetical.
BLOCK = re.compile(
    r"\b(?:never|please don't|do not|don't (?:drop|forget|remove|delete|cancel|erase)|"
    r"if|might|maybe|could|unless|perhaps|probably|suppose|guess|think|example|"
    r"wish|claims|said|wrote|asked|says|not sure|isn't|is not|was not|not yet)\b|"
    r'''[?"“”]''', re.I)
SIGNAL = re.compile(
    r"\b(?:cancel\w*|remov\w*|eras\w*|drop\w*|delet\w*|withdraw\w*|forget|"
    r"no longer|any more|anymore|expir\w*|strike|off|gone|inactive|stop\w*|"
    r"meant|instead|should|wrong|mistake|correct\w*|amend\w*|actually|typo|fix\w*)\b",
    re.I)
DATES = re.compile(r"\bday\s+(\d+)\b", re.I)
SPLIT = re.compile(r"\s*(?:[;.!]|,|\band\b|\bthen\b)\s+(?=(?:my |i |forget |remove |delete ))", re.I)


def propose(raw, day, fields):
    """Independently check a proposition against a direct first-person grammar."""
    for field in fields:
        f = re.escape(field)
        wipe = (rf"(?:please )?(?:(?:strike|take) my {f} (?:off the list|off file)|"
                rf"(?:remove|erase|delete|drop|forget|cancel) my {f}|"
                rf"i (?:don't|do not) (?:use|have) (?:my |a |an )?{f} (?:anymore|any more)|"
                rf"i no longer (?:use|have) (?:my |a |an )?{f}|"
                rf"my {f} (?:is no longer (?:active|valid)|has expired|is gone|is cancelled))")
        if re.fullmatch(wipe, raw, re.I):
            return Change(field, None, day, day)
        dates = DATES.findall(raw)
        if len(dates) > 1:
            continue
        when = int(dates[0]) if dates else day
        if not 1 <= when <= day:
            continue
        reduced = re.sub(r"\b(?:on|as of|since|for|from) day \d+\b", "", raw, flags=re.I)
        reduced = " ".join(reduced.strip(", ").split())
        amend = (rf"(?:(?:actually|correction|sorry|typo|update|i meant|i was wrong)[,:! ]+)?"
                 rf"(?:my |the |i changed my |i corrected my |i updated my |i set my )?{f} "
                 rf"(?:should (?:say|be|read)|is now|is back to|has changed to|was|is|to|=|became) "
                 rf"([\w'-]+(?: [\w'-]+){{0,2}})")
        m = re.fullmatch(amend, reduced, re.I)
        if m:
            return Change(field, m[1], when, day)


def decide(turn, fields):
    if turn.role != "user":
        return Decision((), (), False, "other speaker")
    text = " ".join(turn.text.replace("’", "'").split())
    candidates, verified, reasons = [], [], []
    for clause in SPLIT.split(text):
        raw = clause.rstrip(".!?").strip()
        if not any(re.search(rf"\b{re.escape(f)}\b", raw, re.I) for f in fields):
            continue
        item = Turn(turn.day, "user", clause)
        wide = extract(item, fields, "wide")
        direct = propose(raw, turn.day, fields)
        proposal = [direct] if direct else wide
        candidates.extend(proposal)
        if BLOCK.search(clause):
            continue
        guarded = extract(item, fields, "guarded")
        if direct and not re.search(r"\bshould\b", clause, re.I):
            verified.append(direct)
        elif direct and re.search(r"\b(?:correction|typo|meant|mistake)\b", clause, re.I):
            verified.append(direct)
        elif guarded == wide and guarded and all(c.value is not None for c in guarded) and not SIGNAL.search(raw):
            verified.extend(guarded)
        elif proposal or SIGNAL.search(raw):
            reasons.append("weak proposal" if proposal else "unparsed intent")
    # Keep confident clauses live, preserving the original turn for ambiguous clauses.
    return Decision(tuple(candidates), tuple(verified), bool(reasons),
                    " / ".join(reasons) if reasons else "accepted" if verified else "ignored")


def allow_review(requested, day, used):
    """One credit at start, another after each four turns. Carry unused credits forward."""
    return requested and used < 1 + (day - 1) // 4
