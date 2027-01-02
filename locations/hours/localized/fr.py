import re
from dataclasses import dataclass
from typing import Union

from locations.hours import DAYS, DAYS_FR, DAYS_t, day_range

_DAY_MAP: dict[str, DAYS_t] = {
    **{k.casefold(): v for k, v in DAYS_FR.items()},
    "lundis": "Mo",
    "mardis": "Tu",
    "mercredis": "We",
    "jeudis": "Th",
    "vendredis": "Fr",
    "samedis": "Sa",
    "dimanches": "Su",
}

_DAY_ALT = "|".join(re.escape(k) for k in sorted(_DAY_MAP, key=len, reverse=True))
_DAY_UNIT = rf"(?:(?:du|de|le|les|la|l['’])\s+)?({_DAY_ALT})\.?"
_DAY_RANGE_SEP = r"(?:-|–|—|―|‒|~|\bau\b|\bà\b|\ba\b)"
_DAY_ITEM = rf"{_DAY_UNIT}(?:\s*{_DAY_RANGE_SEP}\s*(?:le\s+)?({_DAY_ALT})\.?)?"
_HOLIDAY = r"(?:(?:tous\s+)?les\s+)?(?:jours?\s+)?f[ée]ri[ée]s?(?!\w)"
_HOLIDAY_RE = re.compile(rf"(?<!\w){_HOLIDAY}", re.IGNORECASE)
# Holiday mentions which don't have times of their own.
_HOLIDAY_ASIDE_RE = re.compile(
    rf",?\s*(?<!\w)(?:(?:ferm[ée]e?s?|sauf|hors|y\s+compris|inclus)\s+{_HOLIDAY}|{_HOLIDAY}\s+(?:inclus|compris|et(?!\w)))",
    re.IGNORECASE,
)
# "dimanche et jours fériés": the times belong to the day.
_DAY_AND_HOLIDAY_RE = re.compile(
    rf"(?<!\w)((?:{_DAY_ALT})\.?(?:\s*(?:&|\bet\b)|(?<=dimanche)\s*[,/]|(?<=dimanches)\s*[,/]))\s*{_HOLIDAY}",
    re.IGNORECASE,
)
_EXCEPT_RE = re.compile(r"(?<!\w)(?:sauf|except[ée]|hormis|exception)(?!\w)", re.IGNORECASE)
_ENTRE_RANGE_RE = re.compile(
    rf"(?<!\w)entre\s+(?:le\s+)?({_DAY_ALT})\.?\s+et\s+(?:le\s+)?({_DAY_ALT})\.?(?!\w)",
    re.IGNORECASE,
)
_DAY_LIST_RE = re.compile(
    rf"(?<!\w){_DAY_ITEM}(?:\s*(?:,|\bet\b)\s*{_DAY_ITEM})*(?!\w)",
    re.IGNORECASE,
)
_DAY_ITEM_RE = re.compile(_DAY_ITEM, re.IGNORECASE)

_24H_RE = re.compile(r"(?<!\d)24\s*h?\s*/\s*24\s*h?(?!\w)", re.IGNORECASE)
_ALL_DAYS_RE = re.compile(
    r"(?:(?<!\d)7\s*(?:j|jours?)?\s*(?:/|sur)\s*7\s*j?(?!\w)|(?<!\w)tous\s+les\s+jours(?!\w))",
    re.IGNORECASE,
)
_CLOSED_RE = re.compile(r"(?<!\w)(?:ferm[ée]e?s?|fermes?|clos|close)(?!\w)", re.IGNORECASE)

_TIME_EXPLICIT = r"(?:\d{1,2}\s*[hH:]\s*[0-5]\d(?!\d|\s*[hH:])|\d{1,2}\s*[hH](?![a-zA-Z0-9]))"
_TIME_BARE = r"\d{1,2}(?![:\dhH\w])"
_TIME_SEP = r"(?:-|–|—|―|‒|~|\bà\b|\ba\b|\bau\b|jusqu['’][àa])"
_TIME_PAIR_RE = re.compile(
    rf"(?<!\w)(?:(?:de|d['’])\s*)?(?:"
    rf"(?P<t1e>{_TIME_EXPLICIT})\s*{_TIME_SEP}\s*(?P<t2eb>{_TIME_EXPLICIT}|{_TIME_BARE})"
    rf"|(?P<t1b>{_TIME_BARE})\s*{_TIME_SEP}\s*(?P<t2e>{_TIME_EXPLICIT})"
    rf")",
    re.IGNORECASE,
)
_SINGLE_TIME_RE = re.compile(rf"(?<!\d)(?:(?:de|d['’])\s*)?({_TIME_EXPLICIT})", re.IGNORECASE)
_TIME_PARTS_RE = re.compile(r"^(\d{1,2})(?:\s*[hH:]\s*([0-5]\d)|\s*[hH])?$")
_NON_STOP_RE = re.compile(r"(?<!\w)non[- ]?stop(?!\w)", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class _Key:
    days: list[DAYS_t]


@dataclass(frozen=True, slots=True)
class _Pair:
    open_time: str
    close_time: str


@dataclass(frozen=True, slots=True)
class _Time:
    value: str


@dataclass(frozen=True, slots=True)
class _Val:
    pairs: list[tuple[str, str]]


@dataclass(frozen=True, slots=True)
class _Closed:
    pass


@dataclass(frozen=True, slots=True)
class _Sep:
    char: str


_RawToken = Union[_Key, _Pair, _Time, _Closed, _Sep]
_Token = Union[_Key, _Val, _Closed, _Sep]


def _clean_text(text: str) -> str:
    text = re.sub(r"<br\s*/?>", "; ", text, flags=re.IGNORECASE)
    text = text.replace("\xa0", " ").replace("\u202f", " ")
    text = _HOLIDAY_ASIDE_RE.sub("", text)
    text = _DAY_AND_HOLIDAY_RE.sub(r"\1", text)
    text = re.sub(r"\bmidi\b", "12h00", text, flags=re.IGNORECASE)
    text = re.sub(r"\bminuit\b", "00h00", text, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", text).strip()


def _parse_time(raw: str) -> str | None:
    m = _TIME_PARTS_RE.match(raw.strip())
    if not m:
        return None
    hour = int(m.group(1))
    if hour > 29:
        return None
    minute = m.group(2) or "00"
    return f"{hour:02d}:{minute}"


def _expand_day_items(segment: str) -> list[DAYS_t]:
    days: list[DAYS_t] = []
    for m in _DAY_ITEM_RE.finditer(segment):
        start = _DAY_MAP[m.group(1).casefold()]
        end_raw = m.group(2)
        chunk = day_range(start, _DAY_MAP[end_raw.casefold()]) if end_raw else [start]
        for d in chunk:
            if d not in days:
                days.append(d)
    return days


def _tokenize(text: str) -> list[_RawToken]:
    tokens: list[_RawToken] = []
    pos = 0
    n = len(text)

    while pos < n:
        ch = text[pos]
        if ch.isspace() or ch in ":.":
            pos += 1
            continue

        if m := _24H_RE.match(text, pos):
            tokens.append(_Pair("00:00", "24:00"))
            pos = m.end()
            continue

        # Any other holiday clause takes its times with it, as a key without days.
        if m := _HOLIDAY_RE.match(text, pos):
            tokens.append(_Key([]))
            pos = m.end()
            continue

        if m := _ALL_DAYS_RE.match(text, pos):
            tokens.append(_Key(list(DAYS)))
            pos = m.end()
            continue

        if m := _CLOSED_RE.match(text, pos):
            tokens.append(_Closed())
            pos = m.end()
            continue

        if m := _ENTRE_RANGE_RE.match(text, pos):
            d1 = _DAY_MAP[m.group(1).casefold()]
            d2 = _DAY_MAP[m.group(2).casefold()]
            tokens.append(_Key(day_range(d1, d2)))
            pos = m.end()
            continue

        if m := _DAY_LIST_RE.match(text, pos):
            tokens.append(_Key(_expand_day_items(m.group(0))))
            pos = m.end()
            continue

        if m := _TIME_PAIR_RE.match(text, pos):
            raw1 = m.group("t1e") or m.group("t1b")
            raw2 = m.group("t2eb") or m.group("t2e")
            t1 = _parse_time(raw1)
            t2 = _parse_time(raw2)
            if t1 is not None and t2 is not None:
                tokens.append(_Pair(t1, t2))
                pos = m.end()
                continue

        if m := _SINGLE_TIME_RE.match(text, pos):
            t = _parse_time(m.group(1))
            if t is not None:
                tokens.append(_Time(t))
                pos = m.end()
                continue

        if ch in (",", "/", ";"):
            tokens.append(_Sep(ch))
            pos += 1
            continue

        if word := re.match(r"\w+", text[pos:]):
            pos += word.end()
        else:
            pos += 1

    return tokens


def _resolve_time_tokens(raw: list[_RawToken]) -> list[_Token]:
    # Pair consecutive bare times inside each segment (e.g. "13h 14h 18h 19h").
    paired_runs: list[_RawToken] = []
    i = 0
    while i < len(raw):
        tok = raw[i]
        if isinstance(tok, _Time):
            run: list[str] = []
            while i < len(raw):
                cur = raw[i]
                if not isinstance(cur, _Time):
                    break
                run.append(cur.value)
                i += 1
            for j in range(0, len(run) - 1, 2):
                paired_runs.append(_Pair(run[j], run[j + 1]))
            if len(run) % 2 == 1:
                paired_runs.append(_Time(run[-1]))
        else:
            paired_runs.append(tok)
            i += 1

    # Pair "07h00 / 22h00" across "/" when lone times flank "/".
    merged_slashes: list[_Token] = []
    i = 0
    while i < len(paired_runs):
        tok = paired_runs[i]
        if (
            isinstance(tok, _Time)
            and i + 2 < len(paired_runs)
            and paired_runs[i + 1] == _Sep("/")
            and isinstance(paired_runs[i + 2], _Time)
        ):
            t2 = paired_runs[i + 2]
            assert isinstance(t2, _Time)
            merged_slashes.append(_Val([(tok.value, t2.value)]))
            i += 3
            continue
        if isinstance(tok, _Pair):
            merged_slashes.append(_Val([(tok.open_time, tok.close_time)]))
        elif isinstance(tok, (_Key, _Closed, _Sep)):
            merged_slashes.append(tok)
        i += 1

    # Collapse adjacent _Val tokens with no separator between them.
    resolved: list[_Token] = []
    for tok in merged_slashes:
        if isinstance(tok, _Val) and resolved and isinstance(resolved[-1], _Val):
            resolved[-1] = _Val(resolved[-1].pairs + tok.pairs)
        else:
            resolved.append(tok)
    return resolved


def _is_val_first_key(tokens: list[_Token], key_idx: int, pending: list[tuple[bool, Union[_Val, _Closed]]]) -> bool:
    if not pending:
        return False
    has_sep_before = pending[-1][0]
    next_tok = tokens[key_idx + 1] if key_idx + 1 < len(tokens) else None
    if next_tok is None or isinstance(next_tok, (_Key, _Sep)):
        return True
    # A holiday clause followed by its own value never claims the preceding one.
    return bool(tokens[key_idx].days) and not has_sep_before


def _pop_trailing_group(pending: list[tuple[bool, Union[_Val, _Closed]]]) -> list[Union[_Val, _Closed]]:
    last_type = type(pending[-1][1])
    group: list[Union[_Val, _Closed]] = []
    while pending and type(pending[-1][1]) is last_type:
        _, tok = pending.pop()
        group.append(tok)
    group.reverse()
    return group


def _pair_tokens(
    tokens: list[_Token],
) -> tuple[list[tuple[list[DAYS_t], list[tuple[str, str]]]], list[list[DAYS_t]], list[tuple[str, str]]]:
    explicit_open: list[tuple[list[DAYS_t], list[tuple[str, str]]]] = []
    explicit_closed: list[list[DAYS_t]] = []
    orphan_vals: list[tuple[str, str]] = []

    pending: list[tuple[bool, Union[_Val, _Closed]]] = []
    saw_sep = False
    i = 0
    n = len(tokens)

    while i < n:
        tok = tokens[i]
        if isinstance(tok, _Sep):
            saw_sep = True
            i += 1
            continue

        if isinstance(tok, (_Val, _Closed)):
            pending.append((saw_sep, tok))
            saw_sep = False
            i += 1
            continue

        # tok is _Key
        saw_sep = False
        days = tok.days
        if _is_val_first_key(tokens, i, pending):
            for val_tok in _pop_trailing_group(pending):
                if isinstance(val_tok, _Closed):
                    explicit_closed.append(days)
                else:
                    explicit_open.append((days, val_tok.pairs))
            i += 1
            continue

        # Key-first: flush any unrelated earlier pending values as orphans first.
        for _, p_tok in pending:
            if isinstance(p_tok, _Val):
                orphan_vals.extend(p_tok.pairs)
        pending.clear()

        j = i + 1
        consumed = False
        while j < n:
            nxt = tokens[j]
            if isinstance(nxt, _Closed) and not consumed:
                explicit_closed.append(days)
                consumed = True
                j += 1
                break
            if isinstance(nxt, _Sep) and not consumed:
                j += 1
                continue
            if isinstance(nxt, _Val):
                explicit_open.append((days, nxt.pairs))
                consumed = True
                j += 1
                continue
            if (
                isinstance(nxt, _Sep)
                and nxt.char in (",", "/")
                and consumed
                and j + 1 < n
                and isinstance(tokens[j + 1], _Val)
            ):
                # Absorb another time block for this key unless it is directly paired with the next key.
                after_idx = j + 2
                if (
                    after_idx < n
                    and isinstance(tokens[after_idx], _Key)
                    and (after_idx + 1 >= n or isinstance(tokens[after_idx + 1], (_Key, _Sep)))
                ):
                    break
                j += 1
                continue
            break
        i = j

    for _, p_tok in pending:
        if isinstance(p_tok, _Val):
            orphan_vals.extend(p_tok.pairs)

    return explicit_open, explicit_closed, orphan_vals


def extract_hours(ranges_string: str, closed_label: str = "closed") -> list[tuple[list[DAYS_t], str, str]]:
    """Extract opening hour tuples from a French free-text schedule string."""
    if not ranges_string or not ranges_string.strip():
        return []

    cleaned = _clean_text(ranges_string)
    # Exclusions aren't supported; return nothing rather than the inverse.
    if _EXCEPT_RE.search(cleaned):
        return []
    raw_tokens = _tokenize(cleaned)
    tokens = _resolve_time_tokens(raw_tokens)
    explicit_open, explicit_closed, orphan_vals = _pair_tokens(tokens)

    results: list[tuple[list[DAYS_t], str, str]] = []
    closed_days = {day for days in explicit_closed for day in days}

    # Unpaired times only cover the whole week if no open days are named.
    if all(day in closed_days for token in tokens if isinstance(token, _Key) for day in token.days):
        open_days = [day for day in DAYS if day not in closed_days]
        if open_days:
            results.extend((open_days, open_time, close_time) for open_time, close_time in orphan_vals)

    for days, pairs in explicit_open:
        for open_time, close_time in pairs:
            if days:
                results.append((days, open_time, close_time))

    for days in explicit_closed:
        if days:
            results.append((days, closed_label, closed_label))

    if not results and _NON_STOP_RE.search(cleaned):
        results.append((list(DAYS), "00:00", "24:00"))

    return results
