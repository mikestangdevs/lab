# Results: 2026-12-06 free-model shootout

Plan commit (pushed before any counted run): [`32435b9`](https://github.com/mikestangdevs/lab/commit/32435b9444de49fd75e2c252c5b0473766c53e29). Protocol in `README.md`. All 72 counted runs graded by one script (`scripts/common.py:grade`). Pilot runs (run 0, one per arm on `t1_paginate`, all three passed) are excluded.

Runs: 2026-12-06, 17:20:13 to 17:58:33 CT (all three arms started 17:20:13; Opus finished 17:27:40, DeepSeek 17:33:41, Tinsel 17:58:33). Graded ~18:00 CT.

## Headline

| arm | harness | passed | pass % | median wall / run | total wall | median steps | median tool calls | wrong | timeout | rate limit | crash |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Tinsel Alpha (`opencode/tinsel-alpha-free`) | OpenCode 1.19.6 | **24/24** | 100.0% | 85.3 s | 2300.6 s | 7 | 8 | 0 | 0 | 0 | 0 |
| DeepSeek V4.1 Flash (`DeepSeek-V4.1-Flash-1017`, shared vLLM gateway) | OpenCode 1.19.6 | **20/24** | 83.3% | 50.8 s | 808.6 s | 5 | 6 | 4 | 0 | 0 | 0 |
| Claude Opus (`claude-opus-5-5`) | Claude Code 2.1.330 | **24/24** | 100.0% | 17.9 s | 447.3 s | 3 | 2 | 0 | 0 | 0 | 0 |

Tokens (as each harness reports them; not directly comparable across harnesses because Claude Code counts cached prompt reads):

| arm | median tokens in (incl. cache reads/writes) | median tokens out (incl. reasoning) | total in | total out |
|---|---|---|---|---|
| Tinsel | 20,198 | 1,116 | 565,380 | 29,598 |
| DeepSeek | 44,024 | 1,846 | 1,212,568 | 55,653 |
| Opus | 60,424 | 1,506 | 1,553,907 | 37,988 |

Cost: Tinsel $0 (free tier). DeepSeek $0 (self-hosted gateway). Opus ran on Michael's Claude plan; Claude Code's own list-price estimate for the 24 runs was $1.96 (not an actual charge).

## Per task (runs passed of 3)

| task | Tinsel | DeepSeek | Opus |
|---|---|---|---|
| t1_paginate | 3/3 | 3/3 | 3/3 |
| t2_parse_duration | 3/3 | 3/3 | 3/3 |
| t3_csv_quotes | 3/3 | 2/3 | 3/3 |
| t4_lru_ttl | 3/3 | 3/3 | 3/3 |
| t5_mutable_default | 3/3 | **0/3** | 3/3 |
| t6_slugify | 3/3 | 3/3 | 3/3 |
| t7_n_plus_one | 3/3 | 3/3 | 3/3 |
| t8_argparse_flag | 3/3 | 3/3 | 3/3 |

## Every failure

- **deepseek t3_csv_quotes #2:** wrong answer, hidden 15/16. Failed `test_only_escaped_quotes` (`'""""'` should parse to one field containing `"`). A real miss of a stated rule.
- **deepseek t5_mutable_default #1, #2, #3:** wrong answer, hidden 4/6 each. All three changed `tag()` to return a bare list instead of the original `{"record": ..., "tags": [...]}` dict, so `out["tags"]` raised `TypeError`.
  **This is partly our task's fault.** `TASK.md` says "`tag(record)` without `tags` returns a new list containing only `record["id"]`", and later "Keep the public API the same: ... return values". DeepSeek took the first sentence literally; Tinsel and Opus kept the dict all 6 times. The grading rule was fixed before the runs, so the official score stays 20/24. Read leniently (counting those 3 as passes), DeepSeek would be 23/24. Either way it is the only arm that failed anything.

No timeouts, no rate limits, no crashes, no infra retries in any arm. Max steps used: Tinsel 14, DeepSeek 12, Opus 4 (cap 40).

## What surprised us

1. **The free stealth model tied Opus on correctness: 24/24 each.** We expected the free model to drop a few strict-spec tasks (CSV escaping, TTL boundary, byte-identical output). It didn't drop any.
2. **But it was the slowest by far:** median 85.3 s per run vs 17.9 s for Opus (4.8x) and 50.8 s for DeepSeek. Its slowest run took 232.0 s (t7). Tinsel's whole arm took 38 min; Opus finished all 24 in 7.5 min.
3. **The free tier never throttled us:** 0 rate-limit errors over 24 serial runs (plus 1 pilot and 2 smoke prompts).
4. Opus solved most tasks in 2 tool calls (median 3 turns), because Claude Code batches reading, editing and testing into single shell commands. The OpenCode arms used 6–8 smaller tool calls.

## Caveats

- **n is small.** 8 tasks × 3 runs. The tasks are small and self-contained; two arms hit the ceiling, so this can't rank Tinsel vs Opus. It only says neither failed these.
- **Harness difference.** Opus ran in Claude Code; Tinsel and DeepSeek ran in OpenCode. Opus wasn't reachable through OpenCode with existing auth, and we don't add keys. Tinsel vs DeepSeek is same-harness; Opus vs either is model+harness.
- **Task-wording ambiguity in t5** (above) cost DeepSeek 3 runs.
- **Wall time is not model speed alone.** It includes provider queueing (free tier for Tinsel, a shared 8-GPU vLLM server for DeepSeek with other users on it, Anthropic for Opus), network, and ~1 s container start. The Spark itself was busy (load ~17–25, ~48 users).
- **Catalog pinning.** A fresh OpenCode catalog fetch in the sandbox no longer listed `tinsel-alpha-free`, but the Zen API still served it. Both OpenCode arms used the same pinned catalog snapshot (2026-12-05). Stealth models can disappear or change without notice; this result is for the model as served on 2026-12-06 17:20–17:58 CT.
- **Defaults only.** No temperature or seed set for any arm (Claude Code doesn't expose them).
- Single machine, single evening.

## Versions

OpenCode 1.19.6 · Claude Code 2.1.330 (model resolved to `claude-opus-5-5`) · vLLM 0.31.0 TP8 serving `/models/DeepSeek-V4.1-Flash-1017` · sandbox image `lab-sbx:2026-12-06` (`sha256:ce7f6bf9…9200`, python 3.12 slim bookworm + pytest 9.2.0) · Docker 29.6.2 · NVIDIA DGX Spark, aarch64, kernel 7.0.0-1019-nvidia.

## Files

- `data/grades.json` (every run: outcome, wall, steps, tokens, hidden counts, failing test names), `data/results.json`, `data/summary.txt`, `data/scoreboard.txt`, `data/*.progress` (runner logs with real timestamps).
- `logs/<arm>-runs.tar.gz`: per run `stdout.jsonl` (raw harness event stream), `stderr.txt`, `meta.json`, `grade.json`, and the agent's final `work/` dir. Includes the pilot (run 0).
- `images/`: `dashboard.png`, `card.png` (renders from `data/results.json`), `term-pass.png`, `term-fail.png`, `term-scoreboard.png` (renders of real log lines, trimmed; not live screenshots). Built with TUFFUI components (shadcn registry) + shadcn/ui card/table/badge, rendered with headless Chrome; source in `viz/`.
