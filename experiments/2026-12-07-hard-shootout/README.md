# v2: Same model, different harness — hard real-repo bugs

![The harness myth, tested](images/myth-16x9.png)

Results: [results.md](results.md).

Pre-registered 2026-12-06 (America/Chicago) before any counted run. Prep work (mining, validation,
calibration, smoke tests) is on branch `v2-draft` under `experiments/2026-12-07-hard-shootout-draft/`;
the parts needed to run are copied here. Calibration and smoke runs never count.

## Question

Hold the model fixed (DeepSeek V4.1 Flash, one shared gateway) and change only the agent harness around it.
How much do pass rate, wall time and cost per fixed bug move? Is that spread bigger than the gap between
DeepSeek and Claude Opus (reference arm, same Claude Code harness as one DeepSeek arm)?

## Arms (local, 3 runs per task = 30 runs per arm)

| Arm | Harness (pinned) | Model | Steps cap mapping (100) |
|---|---|---|---|
| `ds-opencode` | OpenCode 1.19.6 (`opencode run --format json --auto`) | `labgw/DeepSeek-V4.1-Flash-1017` | `agent.build.steps: 100` |
| `ds-claude` | Claude Code 2.1.330 (`claude -p`, stream-json), gateway via `ANTHROPIC_BASE_URL`, all model slots + subagents = `deepseek-flash` | DeepSeek V4.1 Flash | `--max-turns 100` |
| `ds-hermes` | Hermes agent @ `7cc3fb8cb55898747dd1dfa56fda3e16ebba028e` (`hermes -z ... --yolo --provider custom --reasoning high`) | DeepSeek V4.1 Flash | `agent.max_turns: 100` + `HERMES_MAX_ITERATIONS=100` |
| `ds-freehand` | FreeHand @ `608160a91accf4c7c445c4a6c0e793cf3388a59a` (`-p - --json`, provider `openai-chat`) | DeepSeek V4.1 Flash | runtime `max_turns=100` (headless mode has no flag; set via a one-line launcher, verified with a cap-1 test that it stops with `stopped_max_turns`) |
| `opus-claude` | Claude Code 2.1.330 (`claude -p --model opus`), Michael's credentials mounted read-only | Claude Opus (exact id read from the run's init event) | `--max-turns 100` |
| `grokbuild` | Grok Build cloud agents, launched by Michael, 1 run per task | — | not controlled |

Each "step" is one model call / agent loop iteration in that harness's own accounting (OpenCode steps, Claude Code turns,
Hermes iterations, FreeHand loop turns). These are the closest equivalents, not identical units.

Model server: shared vLLM 0.31.0 gateway at 10.20.10.19:8000, `deepseek-flash` = `DeepSeek-V4.1-Flash-1017`, 1M context.
Default temperature everywhere. Reasoning effort is each harness's default except Hermes: its default `medium` is rejected
by the gateway (HTTP 400), so Hermes runs `--reasoning high` (caveat). FreeHand's own default effort is `high`;
OpenCode and Claude Code send their defaults.

Grok Build caveat: it clones the full upstream repo and has the open web, so it is not leak-proof; it's one run per task
and reported in a separate column.

## Tasks (10), all merged upstream after 2026-07-01, none in SWE-bench

| Task | Upstream PR | Issue | Parent (task base) | Hidden F2P / P2P | Flag |
|---|---|---|---|---|---|
| tomlkit-716 | https://github.com/python-poetry/tomlkit/pull/716 | #714 | 63853a9b76 | 1 / 447 | |
| tomlkit-717 | https://github.com/python-poetry/tomlkit/pull/717 | #632 | 543fcef39c | 1 / 450 | |
| tenacity-653 | https://github.com/jd/tenacity/pull/653 | #519 | b2cd0274c6 | 2 / 154 | |
| pydsettings-1006 | https://github.com/pydantic/pydantic-settings/pull/1006 | #1005 | 442fab2c56 | 42 / 355 | |
| black-5533 | https://github.com/psf/black/pull/5533 | #5536 | 71ddff88a6 | 2 / 276 | |
| markdown-it-439 | https://github.com/executablebooks/markdown-it-py/pull/439 | #438 | 1c70dcec10 | 5 / 322 | |
| markdown-1648 | https://github.com/Python-Markdown/markdown/pull/1648 | #1643 | 3ade80d7c2 | 6 / 625 | |
| pytest-15053 | https://github.com/pytest-dev/pytest/pull/15053 | #15052 | 99ab2acccf | 19 / 233 | ⚑ hidden tests broader than the issue (root cause in shared helper) |
| tinydb-658 | https://github.com/msiemens/tinydb/pull/658 | #657 | 00641c7f98 | 6 / 156 | ⚑ 2 of 6 hidden tests broader than the issue |
| sqlglot-9170 | https://github.com/tobymao/sqlglot/pull/9170 | #9169 | c816639062 | 5 / 159 | ⚑ some hidden tests check Scope internals |

Every task was validated in Docker: hidden tests fail on the parent and pass with the upstream fix, rest of the target
suite passes. Calibration (1 DeepSeek+OpenCode run each, not counted): 4/10 solved. Full selection log incl. 5 excluded
candidates: `data/candidates.md`, `data/calibration.md`.

## Scoring (pre-registered)

- A run **passes** iff, after restoring every target test path from the task-start tree (so edited or deleted tests don't
  help) and dropping in the hidden upstream test files, every FAIL_TO_PASS test and every PASS_TO_PASS test passes,
  run with `--network none` in the task image. Binary per run.
- **ALL-10** (headline): pass rate over 10 tasks x 3 runs = 30 runs per arm.
- **CLEAN-7**: same, excluding the three ⚑ tasks (pytest-15053, tinydb-658, sqlglot-9170) = 21 runs per arm.
- Also reported: per-task grid (passes out of 3), Wilson 95% intervals, median and total wall time, tokens,
  list-price cost, cost per fixed bug (= total cost / passing runs), failure types, leak-check flags.

## Budgets (identical for every local arm)

100-step cap (mapping above), 30-minute wall cap (`timeout -k 15 1800` inside the container, hard kill at +90 s outside),
2 CPUs / 6 GB RAM / 1024 pids, fresh tmpfs HOME, per-run config only. Same `PROMPT.md` bytes for every arm.

## Leak-proofing

1. Working copy: a fresh `git init` with a single commit ("lab repo at task start") of the parent tree. No remotes, no
   other refs; the fix commit is not reachable locally. Verified for all 10 templates. Task images contain no `.git`.
2. Egress: agents run on an `--internal` docker network (`labv2-int`) with no route out. The only reachable host is
   `labv2-egress` (`scripts/egress.py`): a TCP forward to the gateway, and an HTTP CONNECT proxy that only tunnels to
   Anthropic API/auth hosts on 443 (Opus arm). Every connection, allowed or denied, is logged. Verified: gateway reachable;
   github.com, pypi.org and the gateway's IP directly are all blocked.
3. Post-run grep (`scripts/leakcheck.py`) on every run's logs: fix PR/issue URLs, merge SHA, `git fetch/clone/pull`,
   `curl/wget` to URLs, pip install/download of the package, web-tool calls. Flags are reviewed by hand and all reported.

## Retry rule (same for every arm)

No retries, except an **infra failure that never reached the model**: the harness recorded zero model calls and zero
output tokens, AND either docker itself failed (exit 125/126/127) or the logs show a connection-level error
(refused/reset/unreachable/DNS/proxy) before any model response. Such a run is archived under `_infra_retries/` and run
once more after 60 s. A run interrupted because the runner itself died (host restart) is also infra: archived under
`_aborted/` and rerun. Everything that got a model response counts, including timeouts, step-cap stops, gateway errors
mid-run and empty diffs. All retries are listed in results.md.

## Scheduling

One fixed job order interleaved by (run, task) with the 4 DeepSeek arms rotated per slot (`run_v2.py --order`), pulled by
3 workers, so total gateway concurrency stays <= 3 and no arm gets a systematically better load window. Opus runs on its
own single worker (it doesn't use the gateway).

## Cost method

DeepSeek arms: tokens from each harness's own logs priced at DeepSeek's public list price for deepseek-flash, peak rates
read 2026-12-06 (input miss $0.30/M, input cache hit $0.006/M, output incl. reasoning $1.20/M); the gateway itself is free
to us. Opus: Claude Code's own `total_cost_usd` (list-price estimate; the plan is flat-rate). Cost per fixed bug =
total arm cost / passing runs.

## What would be surprising

- The pass-rate spread between DeepSeek harnesses exceeding the DeepSeek-vs-Opus gap (in Claude Code).
- A DeepSeek harness matching Opus on ALL-10.
- Cost per fixed bug differing by more than 3x across harnesses with the same model.
- Claude Code (built for Claude) being the best DeepSeek harness, or the worst.

## Layout

`scripts/` (runner `run_v2.py`, `harness.py`, `egress.py`, `leakcheck.py`, `metrics.py`, `grade_diff.py` for external
diffs), `configs/`, `tasks/<id>/` (PROMPT.md, hidden tests, gold.patch — never mounted into agent containers),
`data/` (calibration + smoke, not counted). Results: `results.md` once the runs finish.
