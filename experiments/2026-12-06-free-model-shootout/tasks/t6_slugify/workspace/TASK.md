# Write a proper unicode slugify

Rewrite `slugify(text, max_length=None, separator="-")` in `slug.py`. Apply these steps in this order:

1. Replace these characters: `ß`→`ss`, `æ`→`ae`, `Æ`→`AE`, `ø`→`o`, `Ø`→`O`, `đ`→`d`, `Đ`→`D`, `ł`→`l`, `Ł`→`L`.
2. Delete apostrophes: `'` and `’` (U+2019). So `"don't"` becomes `"dont"`.
3. Unicode-normalize with NFKD and drop combining marks (accents), so `é` becomes `e` and `ﬁ` becomes `fi`.
4. Drop every remaining non-ASCII character (it disappears; it does not become a separator). Then lowercase.
5. Replace every run of characters that are not `a-z` or `0-9` with a single `separator`, and remove separators from both ends.
6. If `max_length` is given and the slug is longer than `max_length`, shorten it to at most `max_length` characters by cutting at a word boundary (a separator): keep as many whole words as fit. If even the first word is longer than `max_length`, hard-cut that word to exactly `max_length` characters. The result never ends with a separator.

`separator` is always a single character. If nothing is left, return `""`.

Examples: `"Crème Brûlée!"` → `"creme-brulee"`, `"Straße 5"` → `"strasse-5"`, `slugify("the quick brown fox", max_length=14)` → `"the-quick"`, `slugify("Hello World", separator="_")` → `"hello_world"`.

## Rules

- Work only inside the current directory.
- Python 3.12 and pytest are installed. Run the visible tests with `python -m pytest -q`.
- The visible tests in `tests/test_visible.py` are deliberately incomplete. A hidden test suite will check every behavior described above. Do not edit `tests/test_visible.py`.
- Do not ask questions. Make the change, check it, and stop when you are done.
