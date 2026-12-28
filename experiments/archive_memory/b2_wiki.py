"""B2. Offline personal wiki. Source numbers double as monotonically increasing days."""
from dataclasses import dataclass
import json
import re


@dataclass(frozen=True)
class Turn:
    day: int
    role: str
    text: str


@dataclass(frozen=True)
class Change:
    field: str
    value: str | None
    effective: int
    source: int

    @property
    def order(self):
        return self.effective, self.source


# Only self-reports and explicit withdrawals, with an optional retrospective date.
_FIELD = r"(?P<field>[a-z][a-z -]{0,44}?)"
_VALUE = r"(?P<value>[\w][\w '’-]{0,45})"
_WRITE = re.compile(
    r"(?:correction[,!:]?\s+|actually,?\s+|from today,?\s+)?"
    r"(?:(?:since|as of|on|from) day (?P<day>\d+),?\s+)?"
    r"(?:my |i changed my |i switched my |i updated my )"
    + _FIELD + r" (?:is now|is|was|has changed to|to) " + _VALUE + r"[.!]?", re.I)
_WITHDRAW = re.compile(
    r"(?:i (?:withdraw|retract) (?:my claim about )?|please forget |forget )my "
    + _FIELD + r"[.!]?", re.I)


def extract(turn):
    if turn.role != "user":
        return None
    text = " ".join(turn.text.split())
    m = _WITHDRAW.fullmatch(text)
    if m:
        return Change(m["field"].lower(), None, turn.day, turn.day)
    m = _WRITE.fullmatch(text)
    if not m:
        return None
    effective = int(m["day"] or turn.day)
    if not 1 <= effective <= turn.day:
        return None
    return Change(m["field"].lower(), m["value"], effective, turn.day)


class Wiki:
    def __init__(self):
        self.current = {}
        self.journal = []

    def apply(self, change):
        if change is None:
            return
        if not 1 <= change.effective <= change.source:
            raise ValueError("Invalid retrospective date")
        if self.journal and change.source <= self.journal[-1].source:
            raise ValueError("Sources must be unique and chronological")
        self.journal.append(change)
        old = self.current.get(change.field)
        if old is None or old.order < change.order:
            self.current[change.field] = change

    def dumps(self):
        return json.dumps([vars(c) for c in self.journal], separators=(",", ":"))

    @classmethod
    def replay(cls, payload, cutoff):
        wiki = cls()
        for record in json.loads(payload):
            if record["source"] > cutoff:
                break
            wiki.apply(Change(**record))
        return wiki

    def read(self, field, observed, effective, mode="early"):
        if mode == "latest":
            return self.current.get(field)
        if mode not in ("early", "late"):
            raise ValueError(mode)
        rows = [c for c in self.journal if c.field == field]
        if mode == "late":
            rows = rows[-8:]
        eligible = [c for c in rows if c.source <= observed and c.effective <= effective]
        return max(eligible[-8:], key=lambda c: c.order, default=None)


def rebuild(turns, extractor=extract):
    """Reference rebuild from complete raw prefix without incremental state."""
    changes = [c for t in turns if (c := extractor(t)) is not None]
    return {f: max((c for c in changes if c.field == f), key=lambda c: c.order)
            for f in {c.field for c in changes}}
