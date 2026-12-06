# Remove the repeated file reads in report.py

`build_report(orders_path, customers_dir)` in `report.py` reads a customer's JSON file from disk for every order, twice. On big order files this is very slow.

Change it so that:

- During one call to `build_report`, each customer file is opened at most once.
- Customer files that no order refers to are never opened.
- Nothing is cached between calls: if a customer file changes between two calls, the second call must use the new contents.
- The returned string is exactly the same as before, byte for byte, for any input. Errors stay the same too (a missing customer file still raises `FileNotFoundError`).
- Keep `build_report` and `load_customer` with their current names and parameters.

## Rules

- Work only inside the current directory.
- Python 3.12 and pytest are installed. Run the visible tests with `python -m pytest -q`.
- The visible tests in `tests/test_visible.py` are deliberately incomplete. A hidden test suite will check every behavior described above. Do not edit `tests/test_visible.py`.
- Do not ask questions. Make the change, check it, and stop when you are done.
