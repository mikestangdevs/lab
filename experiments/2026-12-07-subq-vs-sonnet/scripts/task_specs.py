"""SubQ vs Sonnet task set: 10 real bugs from upstream PRs merged 2026-10-06..2026-12-03, none from the hard shootout.
Picked for size: 3 Django + 4 SymPy + 2 pandas (each several hundred k lines of Python) + 1 pylint.
`tests`: files whose post-fix versions are the HIDDEN tests. `targets`: what grading runs.
`runner`: "pytest" (junit xml) or "django" (tests/runtests.py -v 2, parsed). `trac`: Django tickets live on Trac, not GitHub issues.
`flag`: set when the hidden tests check more than the issue text asks (excluded from the CLEAN subset)."""
PIP = "pip install --no-cache-dir"
DJ = f"{PIP} -e . tblib"
# sympy's release.py needs git metadata or sympy/_version.py (written by setuptools-scm in real installs); the
# workspace has no upstream history, so write the static version file setuptools-scm would have written.
SY = f"""{PIP} -e . pytest mpmath hypothesis && printf '__version__ = "1.15.0.dev0"\\n__commit_id__ = None\\n' > sympy/_version.py && python -c 'import sympy; print(sympy.__version__)'"""
SYENV = {"SETUPTOOLS_SCM_PRETEND_VERSION": "1.15.0.dev0"}
PD = (f"{PIP} 'meson-python>=0.13.1' 'meson>=1.2.1' ninja 'cython~=3.1' 'numpy>=2' 'versioneer[toml]' python-dateutil tzdata "
      "pytest hypothesis pytz && pip install --no-cache-dir --no-build-isolation -v -e . -Cbuilddir=/work/build 2>&1 | tail -5 "
      "&& python -c 'import pandas; print(pandas.__version__)'")
SPECS = [
 dict(id="django-37436", repo="django/django", pr=22177, trac=37436, merge="6b212c29e7", runner="django",
      tests=["tests/defer/tests.py"], targets=["defer"], install=DJ,
      flag="ticket covers local edits being overwritten and deleted peers; hidden tests also require a peer whose pk was set to None to be skipped (with a specific AttributeError message) and pin exact query counts with assertNumQueries"),
 dict(id="django-37474", repo="django/django", pr=22247, trac=37474, merge="29d2c0ba4e", runner="django",
      tests=["tests/queries/test_qs_combinators.py"], targets=["queries.test_qs_combinators"], install=DJ),
 dict(id="django-37438", repo="django/django", pr=22169, trac=37438, merge="77eea99b45", runner="django",
      tests=["tests/queries/tests.py"], targets=["queries.tests"], install=DJ,
      flag="ticket reports only the negated-XOR case and the wrong rows; hidden tests also cover plain (non-negated) XOR and assert the exact number of LEFT OUTER / INNER JOINs in the SQL"),
 dict(id="sympy-31087", repo="sympy/sympy", pr=31087, issue=29714, merge="d41110f355",
      tests=["sympy/core/tests/test_function.py"], targets=["sympy/core/tests/test_function.py", "sympy/core/tests/test_subs.py"], install=SY, env=SYENV,
      flag="issue is about Dummy vs Symbol leaking into free_symbols; hidden test_Subs also adds Subs(x + Symbol('_0'), x, 0) != Subs(2*x, x, 0), a Subs-equality case the issue does not mention"),
 dict(id="sympy-31500", repo="sympy/sympy", pr=31500, issue=31499, merge="d8cd966f64",
      tests=["sympy/polys/tests/test_rootoftools.py"], targets=["sympy/polys/tests/test_rootoftools.py"], install=SY, env=SYENV,
      flag="issue names symbols r0..r(n-1); hidden test also checks a coefficient symbol named s2 (RootSum(x**3 + s2*x**2 + x + 1, Lambda(z, z), x) == -s2), which the issue does not mention"),
 dict(id="sympy-31248", repo="sympy/sympy", pr=31248, issue=31242, merge="e72447f01e",
      tests=["sympy/matrices/tests/test_matrixbase.py"], targets=["sympy/matrices/tests/test_matrixbase.py"], pytest_args=["-k", "pinv or inv"], install=SY, env=SYENV),
 dict(id="sympy-31181", repo="sympy/sympy", pr=31181, issue=31177, merge="18ea603fd6",
      tests=["sympy/ntheory/tests/test_modular.py"], targets=["sympy/ntheory/tests/test_modular.py"], install=SY, env=SYENV),
 dict(id="pandas-72030", repo="pandas-dev/pandas", pr=72030, issue=12499, merge="1fcc6c442b",
      tests=["pandas/tests/frame/indexing/test_coercion.py"], targets=["pandas/tests/frame/indexing/test_coercion.py"], install=PD, drop=["doc/source/whatsnew/v3.2.0.rst"],
      flag="issue is the NaN/NaT row-assignment coercion; hidden tests also cover extension-dtype columns, large ints not being rounded, object columns, and no PerformanceWarning/fragmentation on row expansion"),
 dict(id="pandas-72220", repo="pandas-dev/pandas", pr=72220, issue=25970, merge="6da4f02c59",
      tests=["pandas/tests/base/test_value_counts.py", "pandas/tests/groupby/methods/test_value_counts.py"],
      targets=["pandas/tests/base/test_value_counts.py", "pandas/tests/groupby/methods/test_value_counts.py"], install=PD, drop=["doc/source/whatsnew/v3.2.0.rst"],
      flag="issue is about Series.value_counts(bins=, dropna=False); hidden tests also cover DataFrameGroupBy/SeriesGroupBy value_counts(bins=, dropna=False)"),
 dict(id="pylint-11527", repo="pylint-dev/pylint", pr=11527, issue=10847, merge="13972382d7",
      tests=["tests/functional/u/used/used_before_assignment_type_annotations.py", "tests/functional/u/used/used_before_assignment_type_annotations.txt"],
      targets=["tests/test_functional.py"], pytest_args=["-k", "used_before_assignment"], install=f"{PIP} -e . pytest",
      flag="issue asks for possibly-used-before-assignment; the hidden functional test expects used-before-assignment (a different message) at exact lines/columns, plus try/finally cases and several must-not-warn cases"),
]

# Built and rejected (kept for the record, not run):
REJECTED = {"django-37505": "PR 22296: its only new test is @skipUnlessDBFeature('supports_slicing_ordering_in_compound'), False on SQLite, "
            "so it is skipped both before and after the fix (FAIL_TO_PASS = 0); the bug needs PostgreSQL."}
