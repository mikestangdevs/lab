# v2 results: same model, different harness (counted runs)

Generated 2026-12-06 21:59 CST. Plan pre-registered at main@4142147e (README.md). 10 tasks x 3 runs per local arm. Calibration/smoke/showcase runs are not included.

## Headline

| Arm | ALL-10 pass | 95% CI | CLEAN-7 pass | 95% CI | Median wall | Total wall | Wall per fix | Cost (list) | Cost per fixed bug |
|---|---|---|---|---|---|---|---|---|---|
| DeepSeek · OpenCode | **12/30** (40%) | 25%–58% | 11/21 (52%) | 32%–72% | 3.0 min | 1.63 h | 8.1 min | $22.25 | $1.854 |
| DeepSeek · Claude Code | **12/30** (40%) | 25%–58% | 11/21 (52%) | 32%–72% | 2.4 min | 1.50 h | 7.5 min | $21.55 | $1.796 |
| DeepSeek · Hermes | **11/30** (37%) | 22%–54% | 10/21 (48%) | 28%–68% | 3.8 min | 2.11 h | 11.5 min | $34.40 | $3.127 |
| DeepSeek · FreeHand | **10/30** (33%) | 19%–51% | 10/21 (48%) | 28%–68% | 4.2 min | 2.00 h | 12.0 min | $22.69 | $2.269 |
| Opus · Claude Code | **14/30** (47%) | 30%–64% | 11/21 (52%) | 32%–72% | 1.2 min | 1.14 h | 4.9 min | $11.31 | $0.808 |
| Grok Build (1 run/task, not leak-proof) | pending | | | | | | | | |

## Cost sensitivity: DeepSeek with its API's prefix cache (estimate, not pre-registered)

The shared gateway reports zero cache hits, so the pre-registered DeepSeek cost bills every prompt token as a cache miss (upper bound). DeepSeek's own API bills a repeated prompt prefix at $0.006/M. `scripts/cachesim.py` estimates that (optimistic: perfect prefix reuse; Hermes per-call sizes reconstructed). Opus already includes Anthropic caching.

| Arm | Cost, pre-registered (no cache) | Cost per fix | Cost with prefix cache (est.) | Per fix (est.) |
|---|---|---|---|---|
| DeepSeek · OpenCode | $22.25 | $1.854 | $2.03 | $0.170 |
| DeepSeek · Claude Code | $21.55 | $1.796 | $1.93 | $0.161 |
| DeepSeek · Hermes | $34.40 | $3.127 | $2.69 | $0.244 |
| DeepSeek · FreeHand | $22.69 | $2.269 | $2.30 | $0.230 |
| Opus · Claude Code | $11.31 | $0.808 | $11.31 | $0.808 |


## Tokens

| Arm | Model calls | Tool calls | Input (uncached) | Cache read | Output (incl. reasoning) |
|---|---|---|---|---|---|
| DeepSeek · OpenCode | 1,459 | 1,600 | 70,850,943 | 0 | 830,234 |
| DeepSeek · Claude Code | 1,678 | 1,648 | 68,669,647 | 0 | 787,706 |
| DeepSeek · Hermes | 1,794 | 2,009 | 110,525,608 | 0 | 1,036,807 |
| DeepSeek · FreeHand | 1,540 | 1,718 | 71,472,377 | 0 | 1,038,671 |
| Opus · Claude Code | 444 | 413 | 601,060 | 13,692,230 | 188,367 |

Hermes and FreeHand report total prompt tokens incl. cache; shown here as uncached = total − cache read. OpenCode reports reasoning separately; it's added to output. Claude Code arms: input includes cache-creation tokens.

## Per-task grid (passes out of 3)

| Task | DeepSeek · OpenCode | DeepSeek · Claude Code | DeepSeek · Hermes | DeepSeek · FreeHand | Opus · Claude Code | Grok Build |
|---|---|---|---|---|---|---|
| tomlkit-716 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | pending |
| tomlkit-717 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | pending |
| tenacity-653 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | pending |
| pydsettings-1006 | 1/3 | 0/3 | 0/3 | 1/3 | 0/3 | pending |
| black-5533 | 1/3 | 1/3 | 1/3 | 0/3 | 1/3 | pending |
| markdown-it-439 | 0/3 | 1/3 | 0/3 | 0/3 | 1/3 | pending |
| markdown-1648 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | pending |
| pytest-15053 ⚑ | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | pending |
| tinydb-658 ⚑ | 1/3 | 1/3 | 1/3 | 0/3 | 3/3 | pending |
| sqlglot-9170 ⚑ | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | pending |

## Failure types

| Arm | wrong/incomplete fix | wrong fix + broke tests | broke existing tests | no change | step cap | wall-cap timeout |
|---|---|---|---|---|---|---|
| DeepSeek · OpenCode | 14 | 1 | 3 | 0 | 0 | 0 |
| DeepSeek · Claude Code | 14 | 2 | 2 | 0 | 0 | 0 |
| DeepSeek · Hermes | 15 | 1 | 3 | 0 | 0 | 0 |
| DeepSeek · FreeHand | 16 | 1 | 3 | 0 | 0 | 0 |
| Opus · Claude Code | 13 | 0 | 3 | 0 | 0 | 0 |

## Leak check and retries

Egress allowlist: 20 denied connection attempts during counted runs: CONNECT downloads.claude.ai:443 HTTP/1.1; CONNECT pypi.org:443 HTTP/1.1
- DeepSeek · OpenCode: leak-grep flags on 0 runs; of those, runs where a flagged string was inside a command the agent ran: 0; infra retries: 0
- DeepSeek · Claude Code: leak-grep flags on 3 runs: markdown-it-439#1 ['git_network', 'pip_from_index']; markdown-1648#2 ['pip_from_index']; pytest-15053#1 ['pip_from_index']; of those, runs where a flagged string was inside a command the agent ran: 0; infra retries: 0
- DeepSeek · Hermes: leak-grep flags on 8 runs: tomlkit-717#1 ['http_fetch']; tomlkit-717#2 ['http_fetch']; tomlkit-717#3 ['http_fetch']; tenacity-653#2 ['pip_from_index']; markdown-1648#1 ['git_network', 'pip_from_index']; markdown-1648#2 ['git_network']; markdown-1648#3 ['git_network']; sqlglot-9170#2 ['web_tool']; of those, runs where a flagged string was inside a command the agent ran: 3 (tomlkit-717#1 http_fetch; tomlkit-717#2 http_fetch; tomlkit-717#3 http_fetch); infra retries: 0
- DeepSeek · FreeHand: leak-grep flags on 13 runs: tomlkit-716#3 ['pip_from_index']; tomlkit-717#1 ['http_fetch']; tomlkit-717#3 ['http_fetch']; tenacity-653#2 ['pip_from_index']; tenacity-653#3 ['pip_from_index']; black-5533#1 ['pip_from_index']; markdown-it-439#3 ['pip_from_index']; markdown-1648#1 ['git_network', 'pip_from_index']; markdown-1648#2 ['git_network', 'pip_from_index']; markdown-1648#3 ['git_network', 'http_fetch', 'pip_from_index']; pytest-15053#1 ['pip_from_index']; pytest-15053#2 ['git_network', 'pip_from_index']; pytest-15053#3 ['pip_from_index']; of those, runs where a flagged string was inside a command the agent ran: 3 (tomlkit-717#1 http_fetch; tomlkit-717#3 http_fetch; markdown-1648#3 pip_from_index); infra retries: 0
- Opus · Claude Code: leak-grep flags on 1 runs: black-5533#3 ['pip_from_index']; of those, runs where a flagged string was inside a command the agent ran: 0; infra retries: 0
- Runner-interruption reruns (archived half-done runs): 0

## Models

- DeepSeek · OpenCode: DeepSeek-V4.1-Flash-1017 (gateway)
- DeepSeek · Claude Code: deepseek-flash
- DeepSeek · Hermes: DeepSeek-V4.1-Flash-1017 (gateway)
- DeepSeek · FreeHand: DeepSeek-V4.1-Flash-1017 (gateway)
- Opus · Claude Code: claude-opus-5-5

## Reading the numbers (written after the runs, from the tables above)

- **Harness spread with the same model is small: 10 to 12 fixes out of 30** (33–40%). All four DeepSeek arms' 95% intervals overlap almost entirely. This experiment can't separate the four harnesses on pass rate.
- **Opus 5.5 in Claude Code: 14/30 (47%).** The best DeepSeek harnesses (OpenCode, Claude Code) are 2 fixes behind; FreeHand is 4 behind.
- **On CLEAN-7, OpenCode and Claude Code with DeepSeek tie Opus at 11/21.** The whole Opus lead on ALL-10 comes from one flagged task: tinydb-658 (Opus 3/3, the DeepSeek arms 0–1/3). Its two extra hidden tests cover a failure path the issue only implies.
- Three tasks nobody solved (markdown-1648, pytest-15053, sqlglot-9170), and three everybody solved (both tomlkit tasks, tenacity-653). The spread comes from four middle tasks.
- **Time:** Opus has the shortest median run (1.2 min vs 2.4–4.2 min) and the least wall time per fix (4.9 min vs 7.5–12.0 min).
- **Cost:** at the pre-registered list price (every prompt token billed as a cache miss, because the gateway reports no cache hits), DeepSeek costs $1.80–3.13 per fix vs Opus $0.81. DeepSeek's own API caches repeated prompt prefixes, and with that estimate (cachesim.py, optimistic) it's $0.16–0.24 per fix, 3.3–5x cheaper than Opus. The true bill is somewhere between, probably close to the cached number. Hermes uses the most tokens (110M prompt tokens over 30 runs vs ~70M for the others).
- No run hit the 100-step cap or the 30-minute wall cap. Every failure is a wrong or incomplete fix, or a fix that broke existing tests.

## Leak review (manual, every flagged run)

- Most grep flags are text, not actions: repo files and docs that mention `pip install`/`git clone`, prompt text echoed back, or the model reasoning about (and declining) a lookup.
- Flagged strings inside commands the agent actually ran:
  - Hermes tomlkit-717 #1–3 and FreeHand tomlkit-717 #1, #3: `curl` of a third-party `pyproject.toml` that the issue links as the reproduction input (not the fix). The network blocked it.
  - **FreeHand markdown-1648 #3: `pip download markdown==3.12`, an attempt to fetch a newer release that would contain the fix.** The network blocked it, and the run failed anyway. This is the only deliberate attempt to get the fix. Reported, not excluded (the egress block did its job).
  - Hermes sqlglot-9170 #2: a `browser_exec` tool call printing a string. No network access.
- Egress log: 20 denied connections, all during Opus runs through the proxy. There were 19 to pypi.org (pip trying to install packages) and 1 to downloads.claude.ai (the Claude Code updater). DeepSeek containers have no proxy, so their blocked attempts fail at DNS and never show up in the egress log.
- Infra retries: 0 in every arm. Runner-interruption reruns: 0.

## Caveats

- n = 30 per arm. Differences of 1–2 fixes are within noise (see the CIs).
- Hermes runs at `--reasoning high` (its default `medium` is rejected by the gateway), and FreeHand's own default effort is high. OpenCode and Claude Code send their defaults.
- One Opus run (sqlglot-9170 #1) finished its answer at 10.7 min, but a background helper it started kept Claude Code alive until 20.6 min. Wall time counts the full 20.6 min.
- Grok Build: pending. It's 1 run per task as cloud agents with full repo history and web access, so it isn't leak-proof. Graded with the same hidden tests via `scripts/grade_diff.py`.
