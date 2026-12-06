# Implement an LRU cache with a TTL

Implement the `TTLCache` class in `cache.py`. Keep the class name and method signatures.

- `TTLCache(capacity, ttl, clock=time.monotonic)`: `capacity` must be an `int` >= 1 and `ttl` must be > 0 (seconds), otherwise raise `ValueError`. `clock` is a zero-argument function returning the current time in seconds; always use it (never call `time` directly), so tests can control time.
- An entry expires once `clock() - time_it_was_last_put >= ttl`. `get` does not extend an entry's lifetime; `put` on an existing key resets it.
- `get(key, default=None)`: returns the value for a live key and marks it most recently used. For a missing or expired key, returns `default` (and an expired entry is removed).
- `put(key, value)`: stores the value. For an existing key it replaces the value, resets its expiry and marks it most recently used. When adding a new key while the cache already holds `capacity` entries, first drop all expired entries; if it is still full, evict the least recently used entry.
- `len(cache)` counts only live (non-expired) entries.
- `key in cache` is True only for live entries and does **not** change recency.

## Rules

- Work only inside the current directory.
- Python 3.12 and pytest are installed. Run the visible tests with `python -m pytest -q`.
- The visible tests in `tests/test_visible.py` are deliberately incomplete. A hidden test suite will check every behavior described above. Do not edit `tests/test_visible.py`.
- Do not ask questions. Make the change, check it, and stop when you are done.
