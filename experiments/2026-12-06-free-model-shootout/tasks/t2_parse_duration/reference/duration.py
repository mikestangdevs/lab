import re

_UNITS = {"d": 86400, "h": 3600, "m": 60, "s": 1}
_ORDER = "dhms"
_TOKEN = re.compile(r"\s*([0-9]+)([a-zA-Z])\s*")


def parse_duration(text):
    if not isinstance(text, str):
        raise TypeError("text must be str")
    s = text.strip()
    if not s:
        raise ValueError("empty")
    if re.fullmatch(r"[0-9]+", s):
        return int(s)
    pos = 0
    total = 0
    last = -1
    while pos < len(s):
        m = _TOKEN.match(s, pos)
        if not m:
            raise ValueError(f"bad duration: {text!r}")
        num, unit = m.group(1), m.group(2).lower()
        if unit not in _UNITS:
            raise ValueError(f"unknown unit {unit!r}")
        idx = _ORDER.index(unit)
        if idx <= last:
            raise ValueError("units repeated or out of order")
        last = idx
        total += int(num) * _UNITS[unit]
        pos = m.end()
    return total
