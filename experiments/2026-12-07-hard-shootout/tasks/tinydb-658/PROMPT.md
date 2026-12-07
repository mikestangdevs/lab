You are working in a checkout of the open-source repository msiemens/tinydb, at /work. Its Python dependencies are already installed, and you can run its tests with `python -m pytest`.

Fix the bug described in the GitHub issue below. Change the library's source code so the reported behaviour is fixed; you may add or update tests. When you finish, the maintainers' tests for this issue (which you can't see) will be run against your code, together with the repository's existing tests.

Work only inside /work. Don't look up the upstream fix online.

---
Issue: Failed insert_multiple rolls back documents but leaves the document ID counter advanced (skipped IDs)

## Description

`insert_multiple` is atomic with respect to storage: if an exception is raised mid-batch (a generator that raises, a non-mapping document, or a `Document` with a duplicate ID), no documents are written. However, the internal document ID counter (`Table._next_id`) keeps the state from the *failed* batch, so subsequent inserts skip IDs. This contradicts the documented ID assignment rule in `Table._get_next_id` ("Determine the next document ID based on the maximum ID that's currently in use", or `1` for an empty table) and makes a fresh database behave differently from a reopened one after a failed batch.

## Reproduction

tinydb 4.9.0, Python 3.x:

```python
from tinydb import TinyDB
from tinydb.storages import MemoryStorage

db = TinyDB(storage=MemoryStorage)

def gen():
    yield {'a': 1}
    yield {'a': 2}
    raise ValueError('boom')

try:
    db.insert_multiple(gen())
except ValueError:
    pass

assert db.all() == []        # correctly rolled back
print(db.insert({'z': 0}))  # prints 3, expected 1
```

The same happens when the batch fails validation, no generator needed:

```python
from tinydb import TinyDB
from tinydb.table import Document
from tinydb.storages import MemoryStorage

db = TinyDB(storage=MemoryStorage)
try:
    db.insert_multiple([{'a': 1}, Document({'a': 2}, doc_id=1)])
except ValueError:
    pass  # ValueError: Document with ID 1 already exists

print(db.all())            # [] — correctly rolled back
print(db.insert({'z': 0}))  # 2, expected 1
```

## Expected behavior

If a batch insert fails, nothing was inserted, so the next auto-assigned ID should be computed from the actual table state (`max(existing IDs) + 1`, or `1` for an empty table) — exactly what happens after closing and reopening the database.

## Actual behavior

`Table._next_id` retains the values allocated during the failed batch, so the next insert returns a skipped/gap ID that does not reflect the table state. With a fresh in-memory table (no documents at all), inserting after a failed batch returns `3` or `2` instead of `1`; with `JSONStorage` these gaps persist to the file.

## Root cause

`insert_multiple` allocates IDs inside the updater passed to `Table._update_table`. When the updater raises, `_update_table` correctly aborts before writing to storage, but `self._next_id` — mutated during ID allocation — is never restored.
