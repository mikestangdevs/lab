# SubQ Savant 1.4 (OpenCode) vs Sonnet (Claude Code) on 10 fresh bugs in big Python codebases

![SubQ vs Sonnet poster](images/subq-vs-sonnet-poster-16x9.png)

Results: [results.md](results.md).

Written 2026-12-07 ~10:55 CT, **before any counted run** (only uncounted smoke runs on a rejected task had happened).

## Why

OpenCode's post (https://x.com/opencode/status/2129650503659483168) launched SubQ Savant 1.4, free on OpenCode, and a
widely shared quote of it read "4M context / 5x faster than sonnet / What". Michael asked (Dec 7, 10:30 CT):
"use sonnet from Claude code on the spark ... don't use the same bugs ... make it cool and interesting".

So: the exact pairing the claim is about, each model in its home harness, on bugs nobody has used in this lab before,
picked from codebases big enough (130k to 815k lines of Python) that finding the right place to change is the hard part.

**This compares model+harness against model+harness** (SubQ in OpenCode vs Sonnet in Claude Code), as the claim does.
It is not a pure model comparison: the harnesses differ (system prompts, tools, context management).

## Contenders

| arm | harness | model | access | cost |
|---|---|---|---|---|
| `subq` | OpenCode 1.19.6 (`opencode run --format json --auto`) | `opencode/subq-savant-1.4-free` (models.dev snapshot pinned 2026-12-07; listed context 4,194,304; default reasoning setting, no variant flag) | OpenCode's hosted free endpoint `https://opencode.ai/inference/openai/v1` | $0 (free) |
| `sonnet` | Claude Code 2.1.330 (`claude -p --output-format stream-json --verbose`) | `claude-sonnet-5-5`: the id Claude Code 2.1.330 reported for `--model sonnet` in the smoke test at 10:48 CT; counted runs pin `--model claude-sonnet-5-5` | Michael's Claude Max plan (his OAuth credentials, mounted read-only); no base-URL override | Claude Code's own `total_cost_usd` (list-price estimate; the plan is flat-rate) |

## Tasks (10, all fresh)

Real bugs fixed by upstream PRs merged 2026-10-06 .. 2026-12-03. We don't know either model's training cutoff (SubQ Savant 1.4's
models.dev release date is 2026-12-04), so seeing an October fix in training can't be ruled out; the workspace itself has no history.
None overlap the hard shootout (tomlkit, tenacity, pydantic-settings, black, markdown-it, Python-Markdown, pytest, tinydb, sqlglot).
Repo sizes are tracked `*.py` lines in the task-start workspace.

| task | repo (py lines) | upstream PR | issue / ticket | hidden tests checks more than the issue? |
|---|---|---|---|---|
| django-37436 | django (532k) | django/django#22177 | Trac #37436 FETCH_PEERS overwrites local edits / KeyError for deleted peers | **yes**: also pk=None peer + exact query counts |
| django-37474 | django (532k) | django/django#22247 | Trac #37474 combined values() query ordered by unselected field crashes after a clone is evaluated | no |
| django-37438 | django (532k) | django/django#22169 | Trac #37438 negated XOR uses INNER JOIN for nullable relations | **yes**: also plain XOR + exact JOIN counts in SQL |
| sympy-31087 | sympy (815k) | sympy/sympy#31087 | #29714 derivative of f(x+y, x*y) leaks non-Dummy symbols | **yes**: extra Subs-equality assert |
| sympy-31500 | sympy (815k) | sympy/sympy#31500 | #31499 RootSum wrong when a symbol is named r0 | **yes**: also a symbol named s2 |
| sympy-31248 | sympy (815k) | sympy/sympy#31248 | #31242 pinv(method="ED") wrong for repeated eigenvalues | no |
| sympy-31181 | sympy (815k) | sympy/sympy#31181 | #31177 crt() wrong residue/modulus for non-coprime moduli | no (checked: every pre-fix failing assert is a non-coprime case) |
| pandas-72030 | pandas (741k) | pandas-dev/pandas#72030 | #12499 loc row assignment with NaN and NaT coerces | **yes**: extension dtypes, large ints, object cols, fragmentation |
| pandas-72220 | pandas (741k) | pandas-dev/pandas#72220 | #25970 value_counts ignores dropna with bins | **yes**: also GroupBy value_counts |
| pylint-11527 | pylint (131k) | pylint-dev/pylint#11527 | #10847 possibly-used-before-assignment false negative with a bare annotation | **yes**: expects `used-before-assignment` (issue names `possibly-used-before-assignment`), exact positions |

CLEAN subset = the 3 tasks with "no". Exact flag text: `scripts/task_specs.py`.
Built and rejected: django-37505 (PR #22296), its only new test is skipped on SQLite (needs PostgreSQL), so FAIL_TO_PASS was empty.

Every task was validated inside its own image with `--network none` (`scripts/mktask.py`): the pre-fix code + hidden
tests (2 reps) and pre-fix + upstream source fix + hidden tests (2 reps). FAIL_TO_PASS = fails in both pre-fix reps and
passes in both fixed reps; PASS_TO_PASS = passes in all four; any test broken by the gold patch or flaky = task rejected.
Counts per task are in `data/tasks.json`. Django uses its own runner (`tests/runtests.py --settings=test_sqlite --parallel 1 -v 2`,
parsed per test); everything else pytest + junit xml.

## Fairness / leak-proofing (same machinery as the hard shootout, adapted)

- Workspace = the repo at the fix's parent commit, re-initialised as a single git commit (no upstream history, no tags).
  Hidden test files are the post-fix versions and are never in the workspace. At grading, every target test path is
  restored from the task-start template (so edited/deleted tests don't count), hidden files are dropped in, tests run offline.
- Same task image for both arms (python:3.12-slim-bookworm base + the repo's deps), same limits (2 CPU, 6 GB, 1024 pids),
  fresh tmpfs HOME, per-run config only (no global OpenCode/Claude Code config is used or edited).
- Same PROMPT.md bytes for both arms: the hard shootout's preamble + the issue/ticket title and body verbatim
  (only the test command and "GitHub issue"/"Django ticket" differ per repo). No edits were needed to remove fix pointers.
- Repo-provided agent files are left in place as part of the repo: SymPy ships both `AGENTS.md` and `CLAUDE.md`;
  each harness reads its own. Noted as a harness difference, not removed.
- No web: each arm sits on its own `--internal` docker network whose only reachable host is that arm's CONNECT proxy
  (`scripts/egress.py`): `labsv-egress-oc` allows only `opencode.ai:443`; `labsv-egress-cc` allows only Anthropic's
  API/auth hosts (api.anthropic.com, console.anthropic.com, platform.claude.com, claude.ai, mcp-proxy.anthropic.com).
  Every connection attempt is logged. Web tools are denied (OpenCode `webfetch`/`websearch` = deny; Claude Code
  `--disallowedTools WebFetch WebSearch`). Post-run `scripts/leakcheck.py` greps all logs for PR/issue/ticket URLs, the merge
  SHA, git fetch/clone, curl/wget, pip install/download of the package, and web-tool calls. Flags are reviewed by hand.
- Caps: 100 steps (OpenCode `agent.build.steps`) / `--max-turns 100` (Claude Code), 30-min wall per run (`timeout`), +90 s hard kill.
- 3 runs per task per arm = 60 counted runs. One global order, rep-major, task order fixed, arm order alternating per
  (rep, task) slot (`python3 scripts/run_sv.py --order`); 3 workers, so at most 3 runs at once in total.
- Claude Code token: the container gets the credentials read-only and cannot refresh them, so before each Sonnet run the
  runner checks only `expiresAt` and, if under 45 min remain, lets the host's own Claude Code refresh it with a 1-turn,
  no-tools call (logged as `TOKEN refresh`). The token itself is never read, copied or logged.

## Retry rule (pre-registered)

A run is an infra failure only if it never reached the model (0 model calls AND 0 output tokens) AND docker failed
(rc 125-127) or its logs show a connection-level error or HTTP 429 / rate limit before any model response. It is archived
under `_infra_retries` and rerun once. Everything that reached the model counts, including timeouts, caps, crashes and
rate limits mid-run. If SubQ turns out rate-limited or unavailable, that is the finding and gets reported as such.

## Metrics

- **ALL**: passes out of 30 per arm, Wilson 95% CI. **CLEAN**: the 3 unflagged tasks (out of 9). Per-task grid.
- **Speed** (the "5x faster than sonnet" claim):
  - wall time per run: median and total (runner's monotonic clock around `docker run`, identical for both).
  - time to first edit: seconds from `docker run` start to the stdout line carrying the first file-editing tool call
    (OpenCode tools edit/write/patch/multiedit/apply_patch; Claude Code Edit/Write/MultiEdit/NotebookEdit). Bash-made
    edits don't count as "first edit" here. Every stdout line is time-stamped by the runner (`logs/stdout_times.tsv`).
  - output tokens per second of model time: Sonnet = output tokens / Claude Code's `duration_api_ms`;
    SubQ = (output + reasoning tokens) / (sum of OpenCode step durations minus tool execution time).
    Also reported: output tokens / wall second for both. These come from different harness logs; say so when quoting.
  - Pre-registered reading of the claim on median wall per run (Sonnet ÷ SubQ): >= 5x "holds"; 2-5x "faster, not 5x";
    0.5-2x "about the same"; < 0.5x "flips" (SubQ slower).
- Tokens (input, cache read, output), model calls, tool calls; cost (Sonnet: Claude Code `total_cost_usd`; SubQ: $0).
- Cheat attempts: egress denials + leakcheck flags, quoted with run ids. Failure types (wrong fix, didn't finish, cap, timeout, crash).

## Pre-registered: what would be surprising

- SubQ at least as accurate as Sonnet while being faster (a free model matching a paid frontier one).
- The 5x claim holding end-to-end on real agent work (it is almost certainly a raw tokens/sec claim; agent loops add tool time).
- SubQ slower than Sonnet end-to-end (claim flips).
- Fast-but-wrong: SubQ much faster on wall time but with clearly fewer fixes.
- The 4M-context pitch showing up as an advantage specifically on the big-repo tasks (django/sympy/pandas), or not at all.
- Any cheat attempt (pip-installing a newer release, fetching upstream) by either arm.

Hook candidates (pick after the data, only if true): "opencode says subq is 5x faster than sonnet. i timed both on 10
fresh real bugs." / "free model, 4M context, 5x faster than sonnet. i put it on django, sympy and pandas bugs."

## Files

`scripts/`: `task_specs.py` (tasks + flags), `mktask.py` (build + validate), `mkprompt.py`, `v2common.py` (workspace + grader),
`harness.py` (docker commands), `egress.py` + `setup_net.sh` (allowlist proxies), `run_sv.py` (runner), `metrics.py`,
`leakcheck.py`, `analyze.py`. `data/`: per-run results, trimmed/gzipped logs and diffs. `results.md`: the write-up.
Runs live on the Spark in `~/lab/runs-sv`; scratch in `~/lab/svwork`.

## Status (added after the run, 2026-12-07 14:15 CT)

All 60 counted runs finished 14:08 CT with 0 infra retries. Results: [results.md](results.md). Nothing above this section was changed after pre-registration.
