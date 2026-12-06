# 2026-12-06 free-model shootout: Tinsel Alpha vs DeepSeek V4.1 Flash vs Claude Opus

Plan written and committed before any counted run. Pilot runs (run number 0, one per arm on `t1_paginate`) were used only to check plumbing and are **not counted**.

## Question

On a fixed set of 8 small Python coding tasks graded by hidden pytest suites, how does **Tinsel Alpha** (a stealth coding model, free on OpenCode) compare with **DeepSeek V4.1 Flash** and **Claude Opus** on pass rate, wall time, and steps/tokens?

Source: Tinsel Alpha launch news, https://x.com/OpenRouter/status/2129023077044670466

## Contenders

| arm | harness | model id | how it's reached |
|---|---|---|---|
| `tinsel` | OpenCode 1.19.6 | `opencode/tinsel-alpha-free` | OpenCode Zen free tier, no key |
| `deepseek` | OpenCode 1.19.6 | `labgw/DeepSeek-V4.1-Flash-1017` | shared vLLM gateway `http://10.20.10.19:8000/v1` (vLLM 0.31.0, TP8), weights `/models/DeepSeek-V4.1-Flash-1017` |
| `opus` | **Claude Code 2.1.330** | `--model opus` (resolves to `claude-opus-5-5`) | Michael's paid Claude plan |

**Harness caveat (big):** Opus is not reachable through OpenCode with existing auth (OpenCode has 0 stored credentials, and we don't add keys). So the Opus arm runs in Claude Code, its native harness. Tinsel vs DeepSeek is a clean same-harness comparison. Opus vs the other two compares model+harness, not model alone.

**Catalog caveat:** a fresh OpenCode catalog fetch inside the sandbox on 2026-12-06 did not list `tinsel-alpha-free`, but the Zen API still serves it. Both OpenCode arms use the same pinned catalog snapshot `configs/models-snapshot-2026-12-05.json` (sha256 `2153a0df…6197`, copied from the Spark's OpenCode cache dated 2026-12-05 17:12 CT) with `OPENCODE_DISABLE_MODELS_FETCH=1`.

## Task set (`tasks/`)

Each task has `workspace/` (what the agent gets: stub code, `TASK.md`, minimal `tests/test_visible.py`, `pytest.ini`), `hidden/test_hidden.py` (never mounted into the agent's container), and `reference/` (our solution, used only for validation).

| id | kind | hidden tests |
|---|---|---|
| t1_paginate | fix off-by-one bugs in 1-indexed pagination | 12 |
| t2_parse_duration | implement `parse_duration("1h30m")` from a strict spec | 32 |
| t3_csv_quotes | CSV parser with quoted commas/newlines/escaped quotes, no `csv` module | 16 |
| t4_lru_ttl | LRU cache with TTL and an injectable clock | 17 |
| t5_mutable_default | fix mutable default args / shared class state | 6 |
| t6_slugify | unicode slugify with word-boundary truncation | 28 |
| t7_n_plus_one | remove repeated file reads, byte-identical output (opens counted with an audit hook) | 7 |
| t8_argparse_flag | add `-n/--top N` with validation, plus write a test | 11 |

Validation (`scripts/validate_tasks.py`, run before any run): every reference solution passes 100% of hidden + visible tests; every untouched stub fails the hidden suite. Hidden test counts are pinned in `tasks/expected_hidden_counts.json`.

**Prompt:** the agent's message is the exact bytes of that task's `TASK.md` (identical for all arms). The file is also in the working dir.

## Scoring rule

Binary per run. A run **passes** only if, in a fresh no-network container, pytest on (original `tests/test_visible.py` restored + any tests the agent added under `tests/` + the hidden suite) exits 0, every hidden test passes (count equals the pinned count, none skipped), and nothing else fails. The grader restores the original visible test file and `pytest.ini` first, so editing them can't help. One grader for every arm: `scripts/common.py:grade`.

Failure categories, in this order: `timeout` (hit the 15-min wall), `rate_limit` (harness reported an error matching 429/rate limit/quota), `crash` (harness error or non-zero exit for another reason), `wrong` (harness finished normally, tests fail).

## Runs and budgets

- 3 runs per task per arm = 24 runs per arm, 72 total. Fixed order for every arm: rep 1 t1..t8, rep 2 t1..t8, rep 3 t1..t8.
- The three arms run in parallel (one tmux window each); within an arm, runs are serial. So max 3 agents at once, and at most 1 concurrent agent on the shared DeepSeek gateway.
- Wall limit 900 s per run (`timeout` inside the container; outer kill at 960 s).
- Step cap 40: OpenCode `agent.build.steps = 40`; Claude Code `--max-turns 40`.
- Temperature / seed: harness defaults for all arms (Claude Code doesn't expose temperature, so none is set anywhere). Not seeded; that's why there are 3 reps.
- Tools: each harness's default coding tools. Web access off in both (OpenCode `webfetch`/`websearch` denied; Claude Code `--disallowedTools WebFetch WebSearch`).
- **Retry policy (same for all arms):** no retries of agent runs. A rate limit, crash, or timeout is recorded as that run's result. The one exception is infrastructure: if `docker run` itself fails to start (exit 125/126/127) with zero agent output, that run is retried once after 30 s, and the retry is recorded in `meta.json`. Any internal retry logic inside a harness (e.g. OpenCode's own backoff) is left as shipped.

## Sandbox

Every run executes in a throwaway container from `lab-sbx:2026-12-06` (`scripts/Dockerfile`: `python:3.12-slim-bookworm@sha256:44cf1793…8c64` + pytest 9.2.0 + git + ripgrep; image id `sha256:ce7f6bf9…9200`), as the host user, `--cpus 2 --memory 4g --pids-limit 512`. Mounted: the run's own `work/` dir (rw), the harness binary (ro), OpenCode config dir (ro) or the Claude credentials file (ro). HOME is an empty tmpfs. Nothing else from the host is visible. No model weights are downloaded anywhere.

## Hardware

NVIDIA DGX Spark (`spark-61ed`), aarch64, kernel 7.0.0-1019-nvidia, Docker 29.6.2. The Spark is shared (load ~17-23, 48 users during setup). DeepSeek runs on a shared remote 8-GPU vLLM server; Tinsel and Opus run on their providers' servers. Wall times include network, provider queueing and container start (~1 s).

## What would be surprising

- Tinsel (free, stealth) matching or beating Opus on pass rate.
- DeepSeek V4.1 Flash beating Tinsel in the same harness by a wide margin, or the reverse.
- Any arm failing a "trivial" task (t1, t5) more than once.
- The free tier rate-limiting enough to change the ranking.

## Layout

`scripts/run_arm.py` (runner), `scripts/grade_all.py` (grading + metric extraction), `scripts/common.py` (shared grader), `configs/` (OpenCode config + catalog snapshot), `tasks/`, `logs/` (gzipped raw event streams per run, added after the runs), `results.md`.
