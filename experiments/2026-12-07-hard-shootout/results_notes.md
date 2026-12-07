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
