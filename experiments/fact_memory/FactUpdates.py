"""B3. Expand the B2 write grammar and evaluate conservative clause filtering."""
import re
from experiments.fact_memory.PersonalWiki import Change, extract as b2_extract

MODES = ("b2", "wide", "guarded")
_BOUNDARY = re.compile(
    r"(?:\s*[;.!]\s+|\s*,?\s+(?:and|but|then)\s+(?=(?:my |i |forget |please |actually|drop |remove )))", re.I)
_UNSAFE = re.compile(
    r"\b(?:if|unless|maybe|perhaps|might|may|could|would|should|probably|possibly|"
    r"think|guess|assuming|pretend|imagine|hypothetically|suppose|supposing|example|"
    r"suggested|asked|said|says|told|wrote|quoted|claims|joking|unsure|"
    r"don't|didn't|never|not|isn't|wasn't|no change|still deciding)\b|[?\"“”]", re.I)
_LEAD = re.compile(
    r"^(?:correction|actually|sorry|update|to clarify|i made a mistake|i was wrong|"
    r"i meant|to correct that|please|from today)[,!: ]+\s*", re.I)
_DATE = re.compile(r"\b(?:since|as of|on|from|effective(?: from)?|starting) day (\d+)\b", re.I)
_REMOVE = re.compile(
    r"(?:i (?:withdraw|retract)(?: my claim about)?|forget|remove|drop|delete|"
    r"i (?:no longer have|no longer use|gave up|stopped using|cancelled|dropped)) "
    r"(?:a |an |my )?$", re.I)
_VALUE = re.compile(
    r"(?:is now|is back to|is|was|became|has changed to|has switched to|changed to|"
    r"should be|to|=|:)\s*([\w][\w '\-]{0,45})$", re.I)
_POST_REMOVE = re.compile(r"(?:is |was )?(?:cancelled|withdrawn|no longer active|no longer valid|gone)$", re.I)


def parse_clause(clause, day, fields, guarded):
    raw = clause.strip().replace("’", "'")
    if guarded and _UNSAFE.search(raw):
        return None
    text = raw.rstrip(".!?").strip()
    matches = _DATE.findall(text)
    if len(matches) > 1:
        return None
    when = int(matches[0]) if matches else day
    if not 1 <= when <= day:
        return None
    text = _DATE.sub("", text).strip(", ")
    text = " ".join(_LEAD.sub("", text).split())
    for field in fields:
        marker = re.search(r"\b" + re.escape(field) + r"\b", text, flags=re.I)
        if not marker:
            continue
        before = text[:marker.start()].lower()
        after = text[marker.end():].strip()
        if guarded and before not in ("", "my ", "i now use ", "i changed my ", "i updated my ",
                                      "i switched my ", "i corrected my ", "i set my "):
            if not _REMOVE.fullmatch(before):
                return None
        if (_REMOVE.search(before) and not after) or _POST_REMOVE.fullmatch(after):
            return Change(field, None, when, day)
        value = _VALUE.fullmatch(after)
        if value:
            return Change(field, value[1], when, day)
    return None


def extract(turn, fields, mode):
    if mode == "b2":
        one = b2_extract(turn)
        return [one] if one else []
    if mode not in MODES:
        raise ValueError(mode)
    if turn.role != "user":
        return []
    guarded = mode == "guarded"
    clauses = _BOUNDARY.split(" ".join(turn.text.split()))
    return [c for clause in clauses if (c := parse_clause(clause, turn.day, fields, guarded))]


def read(journal, field, observed, effective):
    # Same source may contribute more than one event. Preserve turn order for ties.
    eligible = [(c.order, index, c) for index, c in enumerate(journal)
                if c.field == field and c.source <= observed and c.effective <= effective]
    return max(eligible)[2] if eligible else None
