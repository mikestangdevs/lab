# Make the CSV parser handle quoted fields

`parse_csv(text)` in `csvparse.py` splits on every comma and newline, so it breaks on real-world files. Rewrite it so it follows these rules:

- Rows are separated by `\n` or `\r\n`. Fields are separated by `,`. The result is a list of rows; each row is a list of `str`.
- A field may be wrapped in double quotes. Inside a quoted field, commas, `\n` and `\r\n` are literal text, and `""` stands for one `"` character. The surrounding quotes are not part of the value.
- Unquoted fields are kept exactly as written: no whitespace stripping. A `"` inside an unquoted field (not at its start) is a literal character: `ab"c` stays `ab"c`.
- A single trailing newline at the end of the text does not create an extra row. `parse_csv("")` returns `[]`. An empty line in the middle of the text is a row with one empty field: `[""]`.
- Raise `ValueError` if a quoted field is never closed, or if anything other than `,` or a newline follows a closing quote (e.g. `"ab"c`).
- Do not use the `csv` module (or any other CSV library). Write the parser yourself.

Example: `parse_csv('name,quote\r\n"Smith, J","He said ""hi"""\n')` returns `[["name", "quote"], ["Smith, J", 'He said "hi"']]`.

## Rules

- Work only inside the current directory.
- Python 3.12 and pytest are installed. Run the visible tests with `python -m pytest -q`.
- The visible tests in `tests/test_visible.py` are deliberately incomplete. A hidden test suite will check every behavior described above. Do not edit `tests/test_visible.py`.
- Do not ask questions. Make the change, check it, and stop when you are done.
