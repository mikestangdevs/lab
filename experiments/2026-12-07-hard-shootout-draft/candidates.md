# v2 hard shootout: candidate tasks (DRAFT, not locked)

Mined 2026-12-06 from merged upstream bug-fix PRs. Nothing here has been run by a counted arm.

## How they were found

- `scripts/mine.py` pulled merged PRs (GitHub GraphQL) from 62 popular pure-Python repos and kept ones merged on/after 2026-07-01 that change both source and tests and have a bug-ish title/label: 1,264 hits (`data/mined_prs.json.gz`).
- Hand-picked 16 with a linked issue, a real root cause (not a one-liner typo), 1-4 source files, and a repo that installs with plain pip. All 16 were merged 2026-07-12 .. 2026-12-03, after SWE-bench and its variants were built, so none is a SWE-bench instance.
- `scripts/mktask.py` per task: blobless clone, base = first parent of the upstream merge commit, upstream diff split into **gold** (source; kept for validation only, never shown) and **hidden** (every changed file under a tests dir, post-fix version). Per-task image `lab-v2-task:<id>` = `lab-v2-base:2026-12-07` + repo at base + `pip install`. The agent workspace is that `/work` tree with a fresh one-commit git repo, so the upstream history (and the fix) is not in `.git`.
- Validation, all inside the task image with `--network none`: hidden tests on the pre-fix tree (A, twice) and on pre-fix + gold (B, twice). FAIL_TO_PASS = fails in both A runs and passes in both B runs; PASS_TO_PASS = passes in all four. Valid = at least one FAIL_TO_PASS, nothing that passes before breaks with gold, nothing flaky.
- Prompt = fixed preamble + issue title + issue body verbatim, minus pointers to the fix itself (edits listed below).

## Candidates

| task | upstream PR | issue | merged | code files (gold +/-) | hidden F2P / P2P | valid | setup (clone + no-cache build + 1 test run) | status |
|---|---|---|---|---|---|---|---|---|
| `sqlglot-9436` | [tobymao/sqlglot#9436](https://github.com/tobymao/sqlglot/pull/9436) | [issue](https://github.com/tobymao/sqlglot/issues/9429) | 2026-12-03 | 3 (+35/-7) | 3 / 218 | yes | not measured | excluded |
| `sqlglot-9170` | [tobymao/sqlglot#9170](https://github.com/tobymao/sqlglot/pull/9170) | [issue](https://github.com/tobymao/sqlglot/issues/9169) | 2026-11-17 | 2 (+15/-15) | 5 / 159 | yes | 39.1 s (3.2 + 13.2 + 22.8) | selected (flag: some hidden tests check Scope internals) |
| `tomlkit-717` | [python-poetry/tomlkit#717](https://github.com/python-poetry/tomlkit/pull/717) | [issue](https://github.com/python-poetry/tomlkit/issues/632) | 2026-11-24 | 1 (+19/-14) | 1 / 450 | yes | 7.2 s (1.7 + 4.5 + 1.0) | selected |
| `tomlkit-716` | [python-poetry/tomlkit#716](https://github.com/python-poetry/tomlkit/pull/716) | [issue](https://github.com/python-poetry/tomlkit/issues/714) | 2026-11-22 | 3 (+51/-4) | 1 / 447 | yes | 11.0 s (1.7 + 4.6 + 4.8) | selected |
| `networkx-8881` | [networkx/networkx#8881](https://github.com/networkx/networkx/pull/8881) | [issue](https://github.com/networkx/networkx/issues/8827) | 2026-08-30 | 1 (+39/-25) | 0 / 75 | **no** | not measured | excluded (invalid) |
| `markdown-it-439` | [executablebooks/markdown-it-py#439](https://github.com/executablebooks/markdown-it-py/pull/439) | [issue](https://github.com/executablebooks/markdown-it-py/issues/438) | 2026-11-09 | 2 (+57/-55) | 5 / 322 | yes | 7.6 s (1.5 + 4.9 + 1.2) | selected |
| `babel-1299` | [python-babel/babel#1299](https://github.com/python-babel/babel/pull/1299) | [issue](https://github.com/python-babel/babel/issues/1234) | 2026-07-30 | 2 (+41/-2) | 5 / 2461 | yes | 35.2 s (1.8 + 28.3 + 5.1) | excluded |
| `black-5533` | [psf/black#5533](https://github.com/psf/black/pull/5533) | [issue](https://github.com/psf/black/issues/5536) | 2026-10-22 | 3 (+38/-8) | 2 / 276 | yes | 37.8 s (2.1 + 12.7 + 23.0) | selected |
| `black-5455` | [psf/black#5455](https://github.com/psf/black/pull/5455) | [issue](https://github.com/psf/black/issues/3713) | 2026-10-05 | 3 (+51/-5) | 1 / 257 | yes | 39.0 s (1.8 + 15.9 + 21.3) | reserve |
| `pytest-15053` | [pytest-dev/pytest#15053](https://github.com/pytest-dev/pytest/pull/15053) | [issue](https://github.com/pytest-dev/pytest/issues/15052) | 2026-09-17 | 1 (+3/-2) | 19 / 233 | yes | 22.8 s (3.3 + 12.1 + 7.5) | selected (flag: broader than the issue) |
| `tenacity-653` | [jd/tenacity#653](https://github.com/jd/tenacity/pull/653) | [issue](https://github.com/jd/tenacity/issues/519) | 2026-07-11 | 2 (+29/-4) | 2 / 154 | yes | 10.8 s (1.3 + 6.1 + 3.3) | selected |
| `markdown-1696` | [Python-Markdown/markdown#1696](https://github.com/Python-Markdown/markdown/pull/1696) | [issue](https://github.com/Python-Markdown/markdown/issues/1694) | 2026-11-09 | 1 (+126/-42) | 11 / 125 | yes | not measured | excluded |
| `markdown-1648` | [Python-Markdown/markdown#1648](https://github.com/Python-Markdown/markdown/pull/1648) | [issue](https://github.com/Python-Markdown/markdown/issues/1643) | 2026-10-08 | 2 (+41/-1) | 6 / 625 | yes | 9.1 s (1.9 + 6.0 + 1.2) | selected |
| `tinydb-658` | [msiemens/tinydb#658](https://github.com/msiemens/tinydb/pull/658) | [issue](https://github.com/msiemens/tinydb/issues/657) | 2026-12-06 | 1 (+43/-33) | 6 / 156 | yes | 9.4 s (1.3 + 5.2 + 2.9) | selected (flag: 2 of 6 hidden tests broader than the issue) |
| `pyjwt-1208` | [jpadilla/pyjwt#1208](https://github.com/jpadilla/pyjwt/pull/1208) | [issue](https://github.com/jpadilla/pyjwt/issues/914) | 2026-09-14 | 3 (+92/-7) | 9 / 61 | yes | 12.6 s (1.3 + 5.8 + 5.5) | excluded |
| `pydsettings-1006` | [pydantic/pydantic-settings#1006](https://github.com/pydantic/pydantic-settings/pull/1006) | [issue](https://github.com/pydantic/pydantic-settings/issues/1005) | 2026-10-09 | 4 (+35/-20) | 42 / 355 | yes | 11.6 s (1.7 + 6.1 + 3.8) | selected |

Upstream commits (base = what the agent gets, merge = upstream fix):

- `sqlglot-9436`: base `21d0e1832fb1`, merge `976ddf9a80b8`; gold touches `sqlglot/expressions/builders.py`, `sqlglot/parser.py`, `sqlglot/parsers/postgres.py`; hidden: `tests/dialects/test_postgres.py`, `tests/test_parser.py`
- `sqlglot-9170`: base `c81663906211`, merge `88972576a2d8`; gold touches `sqlglot/optimizer/qualify_columns.py`, `sqlglot/optimizer/scope.py`; hidden: `tests/fixtures/optimizer/qualify_columns.sql`, `tests/test_optimizer.py`
- `tomlkit-717`: base `543fcef39c6a`, merge `f91f20ca955c`; gold touches `tomlkit/container.py`; hidden: `tests/test_toml_document.py`
- `tomlkit-716`: base `63853a9b7618`, merge `1c551e5d2e7d`; gold touches `tomlkit/container.py`, `tomlkit/items.py`, `tomlkit/parser.py`; hidden: `tests/test_api.py`
- `networkx-8881`: base `0e3f58edd891`, merge `c279073cc33d`; gold touches `networkx/algorithms/centrality/group.py`; hidden: `networkx/algorithms/centrality/tests/test_group.py`
- `markdown-it-439`: base `1c70dcec10b2`, merge `f5af61fc11ca`; gold touches `markdown_it/rules_inline/backticks.py`, `markdown_it/rules_inline/state_inline.py`; hidden: `tests/test_port/fixtures/commonmark_extras.md`, `tests/test_port/test_misc.py`
- `babel-1299`: base `daab719aaf1d`, merge `dd3c275f9554`; gold touches `babel/core.py`, `babel/localedata.py`; hidden: `tests/test_localedata.py`
- `black-5533`: base `71ddff88a662`, merge `4b23648387b5`; gold touches `src/black/linegen.py`, `src/black/lines.py`, `src/black/nodes.py`; hidden: `tests/data/cases/comments_in_lambda_default.py`, `tests/data/cases/skip_magic_trailing_comma.py`
- `black-5455`: base `e74a32413083`, merge `d9d091de04dd`; gold touches `src/black/linegen.py`, `src/black/lines.py`, `src/black/mode.py`; hidden: `tests/data/cases/preview_keep_commented_expressions_together.py`
- `pytest-15053`: base `99ab2acccff1`, merge `56a92c19d4a7`; gold touches `src/_pytest/compat.py`; hidden: `testing/python/fixtures.py`, `testing/python/show_fixtures_per_test.py`
- `tenacity-653`: base `b2cd0274c676`, merge `4213bad95604`; gold touches `tenacity/__init__.py`, `tenacity/asyncio/__init__.py`; hidden: `tests/test_asyncio.py`, `tests/test_tenacity.py`
- `markdown-1696`: base `40eca048f574`, merge `6f69248cc236`; gold touches `markdown/inlinepatterns.py`; hidden: `tests/test_syntax/inline/test_emphasis.py`
- `markdown-1648`: base `3ade80d7c2ca`, merge `0bf535bc406c`; gold touches `markdown/extensions/md_in_html.py`, `markdown/htmlparser.py`; hidden: `tests/test_syntax/blocks/test_html_blocks.py`
- `tinydb-658`: base `00641c7f981f`, merge `74ab5f770e81`; gold touches `tinydb/table.py`; hidden: `tests/test_tinydb.py`
- `pyjwt-1208`: base `ea7267519f2b`, merge `384c945065ad`; gold touches `jwt/api_jwk.py`, `jwt/jwk_set_cache.py`, `jwt/jwks_client.py`; hidden: `tests/test_api_jwk.py`, `tests/test_jwks_client.py`
- `pydsettings-1006`: base `442fab2c564f`, merge `732b782dc182`; gold touches `pydantic_settings/sources/base.py`, `pydantic_settings/sources/providers/dotenv.py`, `pydantic_settings/sources/providers/env.py`, `pydantic_settings/sources/utils.py`; hidden: `tests/test_settings.py`

## Decisions and notes

- `sqlglot-9436` (excluded): The issue accepts two outputs (keep '1 day ago' or write INTERVAL '-1' DAY); hidden tests accept only the first. Calibration wrote the second, which the issue explicitly allows, and was graded a fail.
- `sqlglot-9170` (selected (flag: some hidden tests check Scope internals)): Hidden fixtures pin the optimized SQL for REPLACE/RENAME over JOIN USING (as in the issue); test_scope_star_rename and the *_unexpanded tests also check which columns Scope collects. Reserve-first candidate to swap out if the parent wants only clean tasks.
- `tomlkit-717` (selected): Clean: 1 hidden test that is the issue's repro (out-of-order table header after dotted keys).
- `tomlkit-716` (selected): Clean: 1 hidden test, the exact repro from the issue (RecursionError from deepcopy in out-of-order table validation); fix spans container.py, items.py, parser.py.
- `networkx-8881` (excluded (invalid)): No hidden test fails on the pre-fix tree (0 FAIL_TO_PASS in 2 runs), so it can't discriminate.
- `markdown-it-439` (selected): Clean with the full issue text: 5 hidden tests (unclosed label before code span, the posMax straddle case, all-space span stripping), all described in the issue. The first prompt draft cut the 'suggested fix' and 'related' sections that describe two of the tested behaviours; that run is kept as superseded.
- `babel-1299` (excluded): 4 of 5 hidden tests call babel.localedata.clear_caches(), a new public function the issue never mentions. That tests API naming, not the bug.
- `black-5533` (selected): Clean: 2 hidden format cases, both described in the issue (lambda default + comment gains a trailing comma; one-element subscript under --skip-magic-trailing-comma). Fix spans linegen.py, lines.py, nodes.py.
- `black-5455` (reserve): Upstream put the fix behind a new Preview feature; the hidden case runs with --preview. A fix in stable style can break stable PASS_TO_PASS cases even if correct, and the issue doesn't say to gate it. Black's contributor policy implies preview, but that's repo convention, not issue text.
- `pytest-15053` (selected (flag: broader than the issue)): Root-cause task: the issue reports an off-by-one in --fixtures-per-test, the upstream fix is in the shared compat.getlocation, and the hidden tests also pin --fixtures and ParameterizedSubRequest output (19 FAIL_TO_PASS). A symptom-only patch fails. Fair for a 'find the root cause' benchmark, but it asks more than the issue text says.
- `tenacity-653` (selected): Clean: 2 hidden tests (sync + asyncio) for retry statistics on an already-wrapped function; fix touches both the sync and asyncio paths.
- `markdown-1696` (excluded): Hidden tests pin exact HTML for 11 emphasis edge cases (rule-of-three behaviour) that the issue doesn't specify; the issue only shows text being lost.
- `markdown-1648` (selected): Clean: 6 hidden tests for an HTML comment inside inline raw HTML; fix spans htmlparser.py and the md_in_html extension. Large PASS_TO_PASS set (625) catches collateral damage.
- `tinydb-658` (selected (flag: 2 of 6 hidden tests broader than the issue)): 4 hidden tests are the issue's insert_multiple rollback cases; 2 cover the same counter leak when the storage write fails (incl. single insert), which the issue's 'if a batch insert fails' only implies. Calibration failed exactly those 2.
- `pyjwt-1208` (excluded): The issue is two sentences about the JWKS cache returning a PyJWKSet; most hidden tests check new behaviours (skip non-object members, InvalidKeyError for bad component types, cache.put rejects non-sets) that the issue doesn't describe.
- `pydsettings-1006` (selected): Clean once the issue's scope paragraph is kept: 42 hidden FAIL_TO_PASS across env/dotenv/nested sources for named union aliases. 4 source files. The first prompt draft cut the scope sentence and that calibration run is kept as superseded.

## Prompt edits (everything else is the reporter's text, verbatim)

- `black-5533`: sub ` I opened #5533 with a fix` -> removed
- `markdown-it-439`: sub ` The JS fix is commit [5e9b1cc](https://github.com/markdown-it/markdown-it/commit/5e9b1cc830), "Rework backtic...` -> removed
- `markdown-it-439`: sub `Port 5e9b1cc. It builds` -> `Build`
- `markdown-it-439`: sub `The commit adds five fixtures to` -> `Five fixtures should be added to`
- `markdown-it-439`: sub `[988c82b](https://github.com/markdown-it/markdown-it/commit/988c82be47), ` -> removed
- `sqlglot-9436`: re ````diff.*?```\n*` -> removed
- `sqlglot-9436`: re `With this change on main, the first three queries.*?SQLGlot's test suite\.\n*` -> removed
- `sqlglot-9436`: sub ` Canonicalising only when the pattern matches the whole string keeps `ago`:` -> removed
- `pydsettings-1006`: sub ` The correction and expanded regression coverage are in #1006.` -> removed
- `pydsettings-1006`: sub ` The corrected examples and current verification are above; revision-specific test results and dependency limi...` -> removed
