# Fix the pagination bug

Users report that page 1 of our listings shows the second page of results, and the last, partly filled page never appears.

Fix `paginate` in `pager.py` so it behaves exactly as its docstring says. Pages are 1-indexed. `total_pages` must count a final partial page. Keep the function name, signature and returned keys.

## Rules

- Work only inside the current directory.
- Python 3.12 and pytest are installed. Run the visible tests with `python -m pytest -q`.
- The visible tests in `tests/test_visible.py` are deliberately incomplete. A hidden test suite will check every behavior described above. Do not edit `tests/test_visible.py`.
- Do not ask questions. Make the change, check it, and stop when you are done.

