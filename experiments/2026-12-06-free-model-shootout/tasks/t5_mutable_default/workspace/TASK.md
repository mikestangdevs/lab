# Fix shared-state bugs in inventory.py

Our inventory code leaks state between objects and between calls. Fix `inventory.py` so that:

- Every `Basket` created without `items` gets its own empty list. A `Basket` created with an `items` list stores its own copy: adding to the basket must not change the caller's list.
- `tag(record)` without `tags` returns a new list containing only `record["id"]`. `tag(record, tags)` returns a new list equal to `tags + [record["id"]]` and must not modify the caller's `tags`.
- Every `Registry` instance has its own entries; registering on one must not affect another.
- Keep the public API the same: names, parameters (including their defaults' meaning), return values, and `Basket.add` returning the basket.

## Rules

- Work only inside the current directory.
- Python 3.12 and pytest are installed. Run the visible tests with `python -m pytest -q`.
- The visible tests in `tests/test_visible.py` are deliberately incomplete. A hidden test suite will check every behavior described above. Do not edit `tests/test_visible.py`.
- Do not ask questions. Make the change, check it, and stop when you are done.
