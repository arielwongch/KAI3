"""C4. A calendar index and bounded, query-conditioned lexical reranking."""
import calendar
from datetime import date, timedelta
import re

MODES = ("single", "always", "calendar", "diverse", "combined", "all_days")
MONTHS = {name.lower(): n for n, name in enumerate(calendar.month_name) if n}


def parse_day(value):
    return date.fromisoformat(value[:10].replace("/", "-"))


def month_range(y, m):
    return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])


def intent(question, now):
    q = question.lower()
    iso = re.search(r"\b(\d{4})[-/](\d{2})[-/](\d{2})\b", q)
    if iso:
        try:
            day = parse_day(iso[0])
            return "window", (day, day)
        except ValueError:
            pass
    if re.search(r"\b(today|yesterday)\b", q):
        day = now - timedelta(days=int("yesterday" in q))
        return "window", (day, day)
    if "last week" in q:
        end = now - timedelta(days=now.weekday()+1)
        return "window", (end-timedelta(days=6), end)
    if "last month" in q:
        end = now.replace(day=1) - timedelta(days=1)
        return "window", month_range(end.year, end.month)
    for name, m in MONTHS.items():
        hit = re.search(r"\b"+name+r"\b(?:\s+(\d{4})\b)?", q)
        if hit and (name != "may" or hit[1] or re.search(r"\b(?:in|since|during) may\b",q)):
            return "window", month_range(int(hit[1]) if hit[1] else now.year-int(m > now.month), m)
    if re.search(r"\b(recent|recently|latest|now|current|currently|last|newest)\b",q):
        return "recent", None
    if re.search(r"\b(first|earlier|later|before|after|between|when|since|date|dates|"
                 r"days?|weeks?|months?|years?|hours?|how long|ago|earliest)\b",q):
        return "spread", None
    return "none", None


def reorder(candidates, head, days, signal, mode):
    if mode not in MODES[1:]:
        raise ValueError(mode)
    kind, window = signal
    seen = {days[i] for i in head}
    pool = [i for i in candidates if i not in head]
    spread = mode == "all_days" or (mode in ("combined", "diverse") and kind == "spread")
    dated = mode in ("combined", "calendar")
    if not spread and not (dated and kind in ("window", "recent")):
        return pool
    result = []
    for start in range(0, len(pool), 6):
        block = pool[start:start+6]
        if spread:
            repeated = set()
            def key(i):
                return days[i] in seen, days[i] in repeated
            while block:
                i = min(block, key=key)
                repeated.add(days[i])
                result.append(i)
                block.remove(i)
        elif kind == "window":
            result.extend(sorted(block, key=lambda i: not (window[0] <= days[i] <= window[1])))
        else:
            result.extend(sorted(block, key=lambda i: days[i], reverse=True))
    return result
