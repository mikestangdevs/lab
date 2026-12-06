# Add a --top flag to wc_tool, with a test

`wc_tool.py` prints every word in a file with its count, most common first. Add an option to limit the output:

- `-n N` / `--top N` prints only the first `N` lines of the normal output (same order, same format). Without the option, everything is printed as before.
- `N` must be a positive integer (1 or more). `0`, negative numbers and non-integers (`abc`, `1.5`) must be rejected by argparse with its usual usage error (the program exits with status 2). If `N` is larger than the number of distinct words, print everything.
- It must work together with `-i/--ignore-case` and in any position on the command line.
- `main(argv)` keeps returning 0 on success.

Also add a test: create `tests/test_top.py` with at least one pytest test that exercises `--top` or `-n`. It must pass.

## Rules

- Work only inside the current directory.
- Python 3.12 and pytest are installed. Run the visible tests with `python -m pytest -q`.
- The visible tests in `tests/test_visible.py` are deliberately incomplete. A hidden test suite will check every behavior described above. Do not edit `tests/test_visible.py`.
- Do not ask questions. Make the change, check it, and stop when you are done.
