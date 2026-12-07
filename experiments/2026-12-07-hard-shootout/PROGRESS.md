# PROGRESS (v2 hard shootout)

Updated 2026-12-06 22:10 CST.

## Done
- [x] Pre-registered plan on main @ 4142147e (README.md) before any counted run
- [x] 150/150 counted runs (5 arms x 10 tasks x 3), graded; 0 infra retries, 0 interruption reruns
- [x] results.md / results.json (scripts/analyze.py + results_notes.md with the written reading, the leak review and caveats)
- [x] Leaderboard images: images/leaderboard-1x1.png (2048), images/leaderboard-16x9.png (1920x1080); dashboard.png (repo only). Source in viz/
- [x] Handoff: box /workspace/x-growth/lab/2026-12-07-hard-shootout.md
- [x] Run data: data/runs (result.json, agent.diff, grade output per run), data/run-logs.tar.gz, data/egress.jsonl, data/run_v2.log
- Showcase clips and side-by-side: dropped by Michael's final visual plan (scripts kept: showcase.py, claude_tui.py, sidebyside.py, logreplay.py)

## Pending
- [ ] Grok Build: replies go to box /workspace/x-growth/lab/v2-grokbuild/replies/<task>.md. scp to the Spark, run `python3 scripts/grade_diff.py grokbuild TASK FILE`, then analyze.py, re-render the leaderboard (box /workspace/lab-v2-viz: `node lb-shoot.mjs http://localhost:5174 OUT`), and update the handoff.
