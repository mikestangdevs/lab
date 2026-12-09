# Muse Ember 1.1 (ex "Tinsel Alpha") on 10 real bugs

Pre-registered 2026-12-09 ~10:10 CT (America/Chicago), before any counted run. Smoke runs never count.

## Question

Meta released Muse Ember 1.1 on Dec 8 2026 (https://x.com/AIatMeta/status/2130332900449001661), free in OpenCode until Dec 15.
Artificial Analysis puts it at 41 on its Intelligence Index (https://x.com/ArtificialAnlys/status/2130340799162560698),
and a circulating comparison has it 9 points over DeepSeek V4.1 Flash (32) at ~7.8x lower cost
(https://x.com/nawariokra/status/2130540705621934560). Vercel says it was the stealth model `tinsel-alpha`
(https://x.com/vercel_dev/status/2130345733324693953), which we ran on Dec 6 (24/24 on 8 easy tasks, tied with Opus)
and on Dec 7 (1/1 before the free gauntlet was paused).

**On the same 10 real merged-PR Python bugs from the hard shootout, with hidden maintainer tests, same harness, same caps:
does Muse Ember 1.1's AA lead over DeepSeek V4.1 Flash show up as more fixed bugs, and where does it land against Opus 5.5 (14/30)?**

## Contenders (2 counted arms, 10 tasks x 3 runs = 30 runs each)

Harness for both: **OpenCode 1.19.6** (`~/.opencode/bin/opencode`, sha256 `0dc19cfb…dee567`), `opencode run --format json --auto`,
`agent.build.steps: 100`, same permission block as the hard shootout and free gauntlet. Both models served by OpenCode's hosted free
endpoint (no key). Model metadata pinned by models.dev snapshot `configs/models-snapshot-2026-12-09.json`
(sha256 `f9e959c9…604477`, copied from OpenCode's cache after `opencode models --refresh` on 2026-12-09 ~10:00 CT).

| Arm | OpenCode model id | Snapshot metadata |
|---|---|---|
| muse-ember | `opencode/muse-ember-1.1-free` | release 2026-12-08 |
| deepseek-free | `opencode/deepseek-v4.1-flash-free` | release 2026-10-17, canonical `deepseek/deepseek-v4.1-flash-1017`, 200k ctx |

Same day, same harness, same provider, interleaved order, so the Ember-vs-DeepSeek comparison is apples to apples.
Reasoning effort: each model's OpenCode default (no `--variant`). Default temperature. Seeds not controllable (hosted).

**Planned third arm dropped at smoke:** `opencode/tinsel-alpha-free` (the stealth id). OpenCode's endpoint answered
HTTP 410: "Model tinsel-alpha-free has been deprecated. Use muse-ember-1.1-free instead." (smoke log `data/smoke/tinsel-alpha/`).
That is OpenCode itself confirming the rename; it also means a same-day "is it the same model" check is impossible.

**Version fingerprint caveat:** the free endpoint returns no model version to the client; model id + snapshot metadata is the pin.
Hosted free models can change server-side at any time.

## Reference rows (NOT rerun)

From experiments/2026-12-07-hard-shootout (counted 2026-12-06 evening): Opus 5.5 · Claude Code 14/30 (CLEAN-7 11/21);
DeepSeek V4.1 Flash on our own gateway (1M ctx) · OpenCode 12/30 (CLEAN-7 11/21). Different day/load/provider; 1–2 fixes = noise.

## Tasks (fixed, identical)

The same 10 tasks, read in place from `../2026-12-07-hard-shootout/tasks/` (identical PROMPT.md bytes), same docker images
`lab-v2-task:<id>`, same task-start templates: tomlkit-716, tomlkit-717, tenacity-653, pydsettings-1006, black-5533,
markdown-it-439, markdown-1648, pytest-15053 ⚑, tinydb-658 ⚑, sqlglot-9170 ⚑.

## Scoring (identical to hard shootout / free gauntlet)

Pass iff, after restoring target test paths and dropping in the hidden upstream tests, every FAIL_TO_PASS and PASS_TO_PASS test
passes (`--network none`, task image, `v2common.grade`). **ALL-10** headline = passes / 30; **CLEAN-7** excludes ⚑ tasks (/21).
Also Wilson 95% CIs, per-task grid, wall time, tokens, failure types, leak flags, retries. Cost $0 (free tier).

## Budgets, sandbox, retry rule

Unchanged from the free gauntlet README: 100-step cap, 30-min wall cap, 2 CPU / 6 GB / 1024 pids, fresh tmpfs HOME, per-run config
only (OpenCode global config never touched). Agents on `--internal` network `labfg-int`; only exit is `labme-egress`
(`scripts/egress.py`, CONNECT to opencode.ai:443 only, everything logged). No retries except infra failures that never reached the
model (incl. HTTP 429 before any model response), rerun once after 60 s.

## Scheduling and time budget

60 jobs, rep-major, interleaved by (rep, task) with arm order rotated per slot, 3 workers (≤3 concurrent). Estimate ~3–4 min/run →
~1–1.5 h. Hard stop: if not done by 18:00 CT, report what finished as incomplete. Runner: tmux `merun` on spark-61ed.

Hardware: spark-61ed (aarch64, 20 cores, 121 GB RAM), shared host. Models run on OpenCode's servers; agent loop + tests local.

## What would be surprising

- Muse Ember 1.1 ≥ 14/30 (matching/beating Opus 5.5 in Claude Code), for free.
- Muse Ember not beating DeepSeek V4.1 Flash (free) by more than 2 fixes despite the 9-point AA gap.
- Muse Ember < 8/30 (worse than its easy-task 24/24 suggested).

## Changes vs the free gauntlet

Same scripts with only: arms, run/log paths (`~/lab/runs-me`, `~/lab/mework`), container prefix `lab-me-`, proxy host name, models snapshot date.
