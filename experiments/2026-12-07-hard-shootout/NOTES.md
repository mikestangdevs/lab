# v2 run notes (resume guide)

- Pre-registration commit on main: 4142147e80e1cb926458c123d7b303dc5d860393 (pushed before any counted run)
- Counted runner: tmux session v2run: python3 run_v2.py  (log ~/lab/v2work/logs/run_v2.log). Resumable: rerun the same command; done = runs-v2/ARM/TASK/REP/result.json; half-done dirs get archived to runs-v2/_aborted.
- Egress container labv2-egress (restart unless-stopped) on network labv2-int; log ~/lab/v2work/egress/egress.jsonl
- Smoke under egress (not counted): all 5 arms passed, ~/lab/v2work/smoke-egress
- Grok Build packets: ~/lab/v2work/grokbuild (copied to box /workspace/x-growth/lab/v2-grokbuild); grade with scripts/grade_diff.py grokbuild TASK FILE

## Progress log
- 19:23 CST counted runner started (tmux v2run). DO NOT restart while it is alive; if it died, rerun `python3 run_v2.py` in tmux (resumes).
- 19:57 metrics.py fix: Claude Code can emit >1 result event (background task) -> sum usage/turns, cost = last cumulative total_cost_usd. analyze.py re-parses metrics from logs, so stored result.json metrics may be stale; trust analyze output.
- 20:05 cachesim.py added: SENSITIVITY estimate of DeepSeek cost with DeepSeek-API prefix cache (gateway reports 0 cache hits, so pre-registered $ is an upper bound). Pre-registered number stays the headline cost.
- Showcase tools ready: scripts/showcase.py (OpenCode/FreeHand live GIF), scripts/claude_tui.py (Claude Code interactive TUI, tested on smoke w/ Opus: works via Stop hook), scripts/logreplay.py (Opus/Hermes log replays), ffmpeg via mwader/static-ffmpeg:7.1 (arm64).
- Viz app on the box: /workspace/lab-v2-viz (vite, port 5174), `node shoot.mjs http://localhost:5174 OUT dashboard card`.
- Grok Build replies arrive at box /workspace/x-growth/lab/v2-grokbuild/replies/<task>.md -> scp to Spark, grade_diff.py grokbuild TASK FILE.
- NEXT after runner finishes: showcase (not counted) -> analyze.py -> dashboard/card -> handoff /workspace/x-growth/lab/2026-12-07-hard-shootout.md -> commit results to main.
