You are working in a checkout of the open-source repository tobymao/sqlglot, at /work. Its Python dependencies are already installed, and you can run its tests with `python -m pytest`.

Fix the bug described in the GitHub issue below. Change the library's source code so the reported behaviour is fixed; you may add or update tests. When you finish, the maintainers' tests for this issue (which you can't see) will be run against your code, together with the repository's existing tests.

Work only inside /work. Don't look up the upstream fix online.

---
Issue: qualify_columns: star REPLACE / RENAME is dropped for a JOIN ... USING column

When a star with `REPLACE` or `RENAME` is expanded over a `JOIN ... USING`, the modifier is dropped for the USING column.

```python
from sqlglot.optimizer import optimize

schema = {"x": {"a": "int", "b": "int"}, "y": {"b": "int", "c": "int"}}

optimize("SELECT * REPLACE (b * 2 AS b) FROM x JOIN y USING (b)", schema=schema, dialect="duckdb").sql("duckdb")
# SELECT "x"."a" AS "a", COALESCE("x"."b", "y"."b") AS "b", "y"."c" AS "c" FROM ...

optimize("SELECT * RENAME (b AS new_b) FROM x FULL JOIN y USING (b)", schema=schema, dialect="duckdb").sql("duckdb")
# SELECT "x"."a" AS "a", COALESCE("x"."b", "y"."b") AS "b", "y"."c" AS "c" FROM ...
```

With `x = (1, 10)` and `y = (10, 100)`, DuckDB returns `b = 20` for the first query, but the optimized one returns `b = 10`. For the second, the column should be called `new_b` but comes out as `b`.

Version: main (30.32.0)
