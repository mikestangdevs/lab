# Implement parse_duration

Implement `parse_duration(text)` in `duration.py`. It takes a string and returns the duration as a whole number of seconds (an `int`).

Format:

- A duration is one or more components. Each component is a non-negative integer immediately followed by a unit letter: `d` (86400 s), `h` (3600 s), `m` (60 s), `s` (1 s). Unit letters are case-insensitive.
- Units must appear in the order d, h, m, s, and each unit at most once. Any subset is fine, e.g. `"1d2s"`.
- Whitespace is allowed between components and around the whole string: `" 1h 30m "` is valid. Whitespace between a number and its unit is not allowed (`"1 h"` is invalid).
- A string that is only digits (after trimming whitespace) means seconds: `"90"` returns 90. A bare number mixed with units (`"1h30"`) is invalid.
- Examples: `"1h30m"` → 5400, `"45s"` → 45, `"2d"` → 172800, `"0s"` → 0, `"1H5M10S"` → 3910.

Raise `ValueError` for: an empty or whitespace-only string, an unknown unit, a unit with no number, a repeated or out-of-order unit, signs (`+`/`-`), decimals, or any other character.

## Rules

- Work only inside the current directory.
- Python 3.12 and pytest are installed. Run the visible tests with `python -m pytest -q`.
- The visible tests in `tests/test_visible.py` are deliberately incomplete. A hidden test suite will check every behavior described above. Do not edit `tests/test_visible.py`.
- Do not ask questions. Make the change, check it, and stop when you are done.
