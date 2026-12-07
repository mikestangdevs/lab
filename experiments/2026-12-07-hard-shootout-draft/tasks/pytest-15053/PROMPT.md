You are working in a checkout of the open-source repository pytest-dev/pytest, at /work. Its Python dependencies are already installed, and you can run its tests with `python -m pytest`.

Fix the bug described in the GitHub issue below. Change the library's source code so the reported behaviour is fixed; you may add or update tests. When you finish, the maintainers' tests for this issue (which you can't see) will be run against your code, together with the repository's existing tests.

Work only inside /work. Don't look up the upstream fix online.

---
Issue: fixtures: `--fixtures-per-test` has an off-by-one on item's lineno

In the `--fixtures-per-test` output e.g. this part:

```
---- fixtures used by test_callspec2_renamed ----
---- (testing/deprecated_test.py:357) ---
monkeypatch -- src/_pytest/monkeypatch.py:36
    A convenient fixture for monkey-patching.
```

the 357 should be 356.
