You are working in a checkout of the open-source repository tobymao/sqlglot, at /work. Its Python dependencies are already installed, and you can run its tests with `python -m pytest`.

Fix the bug described in the GitHub issue below. Change the library's source code so the reported behaviour is fixed; you may add or update tests. When you finish, the maintainers' tests for this issue (which you can't see) will be run against your code, together with the repository's existing tests.

Work only inside /work. Don't look up the upstream fix online.

---
Issue: INTERVAL '1 day ago' loses "ago" and becomes a positive interval

Thanks for SQLGlot! I found this while replaying DuckDB's sqllogictest suite (`test/sql/types/interval/test_interval.test`) through SQLGlot and comparing the results against a [formalization](https://github.com/AlexanderNenninger/substrait-lean) of parts of DuckDB's SQL semantics.

An interval string with a single unit followed by `ago` loses the `ago`: `INTERVAL '1 day ago'` becomes `INTERVAL '1' DAY`. DuckDB (and Postgres) read `ago` as a negation, so the transpiled query adds a day where the original subtracts one. An interval string with several units keeps its text, `ago` included, so only the one-unit form is affected.

**Fully reproducible code snippet**

Read and write dialect: `duckdb`. Reproduces on 30.35.0 and on main (cce8bd3bf7).

```python
import duckdb
import sqlglot

print("sqlglot", sqlglot.__version__, "duckdb", duckdb.__version__)
con = duckdb.connect()

for sql in [
    "SELECT INTERVAL '1 day ago'",
    "SELECT INTERVAL '2 days ago'",
    "SELECT DATE '2024-01-10' + INTERVAL '1 day ago'",
    "SELECT INTERVAL '2 days 3 hours ago'",
    "SELECT INTERVAL '1 day'",
]:
    out = sqlglot.transpile(sql, read="duckdb", write="duckdb")[0]
    print(sql)
    print("  DuckDB, original:   ", con.execute(sql).fetchall()[0][0])
    print("  transpiled:         ", out)
    print("  DuckDB, transpiled: ", con.execute(out).fetchall()[0][0])
```

Output with sqlglot 30.35.0 (the same on main at cce8bd3bf7), DuckDB 2.0.1, Python 3.13:

```
sqlglot 30.35.0 duckdb 2.0.1
SELECT INTERVAL '1 day ago'
  DuckDB, original:    -1 day, 0:00:00
  transpiled:          SELECT INTERVAL '1' DAY
  DuckDB, transpiled:  1 day, 0:00:00
SELECT INTERVAL '2 days ago'
  DuckDB, original:    -2 days, 0:00:00
  transpiled:          SELECT INTERVAL '2' DAYS
  DuckDB, transpiled:  2 days, 0:00:00
SELECT DATE '2024-01-10' + INTERVAL '1 day ago'
  DuckDB, original:    2024-01-09 00:00:00
  transpiled:          SELECT CAST('2024-01-10' AS DATE) + INTERVAL '1' DAY
  DuckDB, transpiled:  2024-01-11 00:00:00
SELECT INTERVAL '2 days 3 hours ago'
  DuckDB, original:    -3 days, 21:00:00
  transpiled:          SELECT INTERVAL '2 days 3 hours ago'
  DuckDB, transpiled:  -3 days, 21:00:00
SELECT INTERVAL '1 day'
  DuckDB, original:    1 day, 0:00:00
  transpiled:          SELECT INTERVAL '1' DAY
  DuckDB, transpiled:  1 day, 0:00:00
```

Expected: the first three keep `ago` (`INTERVAL '1 day ago'`) or write the negative value (`INTERVAL '-1' DAY`), so the transpiled query gives the same result as the original. Reading with `read="postgres"` drops it the same way: `SELECT INTERVAL '1 day ago'` becomes `SELECT INTERVAL '1 DAY'`.

**Official Documentation**

- DuckDB's interval type, which accepts `ago`: https://duckdb.org/docs/stable/sql/data_types/interval
- Postgres interval input (`@ 1 day ago`): https://www.postgresql.org/docs/current/datatype-datetime.html#DATATYPE-INTERVAL-INPUT
- The DuckDB test the case comes from: https://github.com/duckdb/duckdb/blob/main/test/sql/types/interval/test_interval.test

**Where it comes from**

`_parse_interval_span` in `sqlglot/parser.py` canonicalises a string literal with `exp.INTERVAL_STRING_RE.findall(this.name)`. `findall` skips text the pattern doesn't match, so `'1 day ago'` gives a single part `('1', 'day')`, and the `len(parts) == 1` branch rewrites the literal to `'1'` with unit `DAY`, dropping `ago`. With several parts the literal is left as written, which is why `'2 days 3 hours ago'` survives.

#3523 is related but different: there `ago` was kept and Postgres-to-MySQL needed type inference; here `ago` is dropped even from DuckDB to DuckDB.

I used Claude to help reproduce this and draft the report; I reviewed and edited it.
