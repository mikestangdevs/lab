# Free gauntlet: every free OpenCode model vs the 10 real bugs from the hard shootout

> **Paused 2026-12-07 at Michael's request for the SubQ vs Sonnet run** (`experiments/2026-12-07-subq-vs-sonnet`).
> Stopped scheduling at ~10:45 CT; the 3 in-flight runs were left to finish (graded, result.json written), last at 11:00 CT.
> State at pause: 10 of 300 counted runs done = rep 1 of tomlkit-716 for all 10 models; nothing aborted, nothing deleted,
> no half-done run dirs. Resume with `python3 scripts/run_fg.py` (resumable; it skips runs with result.json).
> How it was stopped: run_fg.py has no stop switch, so `fgwork/logs/run_fg.log` was swapped for a directory; `say()` then
> raised on open, so each worker thread exited right after its in-flight run wrote result.json, and the runner exited.
> (A first attempt with a FIFO let 3 more runs start, because something read the FIFO; those 3 ran to completion normally.)
> The live log lines from 10:36 on were reconstructed from result.json into run_fg.log (marked "reconstructed");
> the gate dir is kept as `fgwork/logs/run_fg.log.pause-gate/`. Before resuming, nothing needs undoing.

Pre-registered 2026-12-07 (America/Chicago) before any counted run. Smoke runs (trivial task) never count.

## Question

On the exact same 10 real merged-PR Python bugs from [the hard shootout](../2026-12-07-hard-shootout/README.md)
(Opus 5.5 in Claude Code: 14/30; DeepSeek V4.1 Flash in OpenCode via our gateway: 12/30), does any **free** model
served by OpenCode match or beat them, in the same harness, with the same prompt bytes, caps, sandbox and hidden-test grader?

Sources that prompted it: https://x.com/opencode/status/2129650503659483168 (SubQ Savant free on OpenCode, Dec 6),
https://x.com/OpenRouter/status/2129023077044670466 (Tinsel Alpha).

## Contenders (10 counted arms, 3 runs per task = 30 runs each)

Harness for every arm: **OpenCode 1.19.6** (`~/.opencode/bin/opencode`, sha256 `0dc19cfb…dee567`),
`opencode run --format json --auto`, `agent.build.steps: 100`, same permissions block as the hard shootout
(webfetch/websearch/external_directory denied). Every model is served by OpenCode's hosted endpoint
`https://opencode.ai/inference/openai/v1` (no API key; OpenCode's free tier). Model metadata pinned by the models.dev
snapshot `configs/models-snapshot-2026-12-07.json` (sha256 `47a86075…be816`, copied from OpenCode's cache on 2026-12-07 10:06 CST).

| Arm | OpenCode model id | Snapshot metadata (release date, status, context) | Priority |
|---|---|---|---|
| subq-savant | `opencode/subq-savant-1.4-free` | 2026-12-04, beta, 4M ctx, canonical `subquadratic/subq-savant-1.4` | 1 |
| tinsel-alpha | `opencode/tinsel-alpha-free` | 2026-12-04, stealth, 1M ctx | 2 |
| seaglass-alpha | `opencode/seaglass-alpha-free` | 2026-11-26, stealth, 1M ctx | 2 |
| iceman | `opencode/iceman-free` | 2026-11-06, stealth, 262k ctx | 3 |
| flint-40b | `opencode/flint-40b-free` | 2026-10-21, canonical `recursive/flint`, 262k ctx | 4 |
| hy4-flash | `opencode/hy4-flash-free` | 2026-11-16, canonical `tencent/hy4-flash`, 1M ctx | 4 |
| mimo-v2.6-flash | `opencode/mimo-v2.6-flash-free` | 2026-09-22, canonical `xiaomi/mimo-v2.6-flash`, 200k ctx | 4 |
| nemotron-lightning | `opencode/nemotron-3.5-lightning-free` | 2026-08-11, canonical `nvidia/nemotron-3.5-lightning`, 262k ctx | 4 |
| nemotron-super-vl | `opencode/nemotron-3.5-super-vl-free` | 2026-10-15, canonical `nvidia/nemotron-3.5-super-vl-120b-a12b`, 1M ctx | 4 |
| deepseek-free | `opencode/deepseek-v4.1-flash-free` | 2026-10-17, canonical `deepseek/deepseek-v4.1-flash-1017`, 200k ctx | 5 (control) |

`deepseek-free` is a control: the same model id as our gateway's DeepSeek-V4.1-Flash-1017, but hosted by OpenCode
(200k context vs our gateway's 1M), so it shows "free hosted vs our own gateway" for the same weights.

**Version fingerprint:** the endpoint returns no model version or system fingerprint to the OpenCode client (the JSON
events carry only tokens and cost=0). Direct calls outside the OpenCode client are refused (HTTP 429
`FreeUsageLimitError`, "Free models work in OpenCode"), so the model id + snapshot metadata above is the most exact pin available.
Stealth/free models can be swapped or changed server-side at any time; this is a caveat for every arm.

**Dropped at smoke test:** `opencode/tidepool-alpha-free`: both smoke attempts (16:12 and 16:13 UTC) got HTTP 400
"Upstream request failed: Model is unavailable." before any model output. Not run.

**Smoke results (not counted, same clamp() smoke task as the hard shootout):** the other 10 models all responded,
edited `mathy.py`, and the task's 3 tests passed; walls 11.6–31.7 s. Logs: `data/smoke/`.

Reasoning effort: each model's OpenCode default (no `--variant`), same as the hard shootout's OpenCode arm. Default temperature.

## Reference arms (NOT rerun)

From experiments/2026-12-07-hard-shootout (counted runs 2026-12-06 19:23 – ~21:59 CST), reused as-is:
Opus 5.5 · Claude Code 14/30 (CLEAN-7 11/21), DeepSeek V4.1 Flash (our gateway) · OpenCode 12/30 (CLEAN-7 11/21).
They ran ~half a day earlier, under different load and a different network path; differences of 1–2 fixes are noise anyway.

## Tasks (fixed, identical)

The same 10 tasks, read in place from `../2026-12-07-hard-shootout/tasks/` (PROMPT.md bytes identical, sha256s listed in
`data/prompt_sha256.txt`), same per-task docker images `lab-v2-task:<id>` and the same task-start workspace templates
(`~/lab/v2work/ws/<id>/template`): tomlkit-716, tomlkit-717, tenacity-653, pydsettings-1006, black-5533, markdown-it-439,
markdown-1648, pytest-15053 ⚑, tinydb-658 ⚑, sqlglot-9170 ⚑. See the hard shootout README for PRs, issues and flags.

## Scoring (identical to the hard shootout)

- A run passes iff, after restoring every target test path from the task-start tree and dropping in the hidden upstream
  test files, every FAIL_TO_PASS and every PASS_TO_PASS test passes (`--network none`, task image). Same grader code (`v2common.grade`).
- **ALL-10** (headline): passes over 10 tasks x 3 runs = 30 per arm. **CLEAN-7**: excluding the three ⚑ tasks = 21 per arm.
- Also: Wilson 95% intervals, per-task grid, median/total wall, tokens (input, cache read, output incl. reasoning), failure
  types, leak flags, retries. Cost: $0 for every free arm (OpenCode reports cost 0); list-price equivalents are not estimated.
- Ranking by ALL-10 passes; ties broken by CLEAN-7, then listed together (no further tiebreak claimed).

## Budgets (identical)

100-step cap, 30-minute wall cap (`timeout -k 15 1800` in the container, hard kill at +90 s outside),
2 CPUs / 6 GB RAM / 1024 pids, fresh tmpfs HOME, per-run config only (`OPENCODE_CONFIG`, models snapshot,
`OPENCODE_DISABLE_MODELS_FETCH=1`, `OPENCODE_DISABLE_AUTOUPDATE=1`). OpenCode's global config is never touched.

## Sandbox / leak-proofing

Same as the hard shootout except the exit: agents run on a new `--internal` docker network `labfg-int` whose only
reachable host is `labfg-egress` (`scripts/egress.py`), an HTTP CONNECT proxy (via `HTTPS_PROXY`) that only tunnels to
`opencode.ai:443`. Everything else is denied and logged (verified before counted runs: github.com, pypi.org via proxy → 403;
direct internet and the DeepSeek gateway → unreachable). OpenCode itself also tries `registry.npmjs.org` (denied; models work without it).
Caveat: allowing `opencode.ai:443` lets an agent reach opencode.ai web pages too; the leak grep covers `curl/wget` to any URL.
Unlike the hard shootout's OpenCode arm (no proxy, blocked attempts failed at DNS), the agents' shell commands here inherit
`HTTPS_PROXY`, so their blocked attempts show up in the egress log. Post-run leak grep (`scripts/leakcheck.py`), unchanged.

## Retry rule (unchanged, plus the 429 clarification)

No retries, except an infra failure that never reached the model: zero model calls and zero output tokens, AND docker
failed (125/126/127) or the logs show a connection-level error before any model response. **HTTP 429 / free-usage-limit
before any model response is treated as infra** (archived under `_infra_retries/`, rerun once after 60 s). If the retry
also fails that way, the run counts as a failure (tagged "rate-limited, no model response") and is listed. A rate limit
after the model has responded counts as it happened. Runner-interruption reruns as before (`_aborted/`).

## Scheduling and time budget

One fixed job order, rep-major (all of run 1, then run 2, then run 3), interleaved by (run, task) with the 10 arms rotated per
slot (`scripts/run_fg.py --order`), pulled by **3 workers (≤ 3 concurrent runs total)**. Estimate: the hard shootout's
OpenCode arm averaged 3.3 min/run → 300 runs / 3 workers ≈ 5.5 h. **Pre-registered cut:** if, when run 1 is complete
(100 runs), the projected total exceeds 10 h, stop scheduling runs 2–3 for the lowest-priority arms (priority column above:
5 first, then 4 in reverse table order) until the projection fits. Cut arms are reported with their run-1 results only
(n=10), unranked. Runner: tmux session `fgrun` on the Spark (`python3 scripts/run_fg.py`, resumable).

Hardware: spark-61ed (aarch64, 20 cores Cortex-X925/A725, 121 GB RAM), shared host (other services running; load ~11 at start).
The models run on OpenCode's servers; only the agent loop and tests run locally. Seeds: not controllable (hosted endpoints,
default temperature); 3 runs per task is the replication.

## What would be surprising

- Any free model ≥ 14/30 (matching or beating Opus 5.5 in Claude Code).
- A stealth `-alpha` model topping the free tier.
- `deepseek-free` (same weights, OpenCode-hosted) landing more than 3 fixes away from our gateway's 12/30.
- The whole free tier collapsing (every free model < 5/30).

## Same vs different from the hard shootout

Same: tasks, prompt bytes, images, workspace templates, grader, OpenCode version and CLI flags, steps/wall caps, resource limits,
leak grep, retry rule, 3 runs per task, ≤3 concurrent model-bound runs, rotated interleaved order.
Different: model + provider (OpenCode hosted free endpoint instead of our vLLM gateway), egress exit (CONNECT proxy to opencode.ai
instead of a TCP forward to the gateway), models snapshot date (12-07 vs 12-05), opencode.json without the unused labgw provider,
the 429 clarification in the retry rule, run date/time (Dec 7 daytime vs Dec 6 evening), reference arms not rerun.

## Layout

`scripts/` (runner `run_fg.py`, `harness.py`, `egress.py`, `smoke.py`, plus `v2common.py`/`mktask.py`/`task_specs.py`/
`leakcheck.py`/`metrics.py` copied from the hard shootout; `v2common.TASKS` points at the hard shootout's tasks), `configs/`,
`data/` (smoke, per-run results, compressed logs). Results: `results.md` once the runs finish.
