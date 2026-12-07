# Concurrency change mid-run (scheduling only)

**When:** 2026-12-07 15:52:37 CT (switch), lanes runner started 15:52:38 CT.
**Why:** Michael asked to speed up the counted runs (Spark has spare memory). Runner A ran Sonnet and DeepSeek in one
2-worker queue, so fast Sonnet jobs (~1 min) waited behind DeepSeek jobs (3-11 min).

## What changed
- Runner A (tmux `cadrunA`) now runs `scripts/run_cad_lanes.py --lane sonnet=3 --lane deepseek=3`: one queue and worker
  pool per arm. Each queue keeps the pre-registered order (`run_cad.order()` filtered per arm).
- DeepSeek lane = 3 workers = at most 3 concurrent gateway jobs (the gateway cap). This is within the README's original
  "3 workers total (keeps DeepSeek <= 3)" but above launch.sh's "DeepSeek <= 2". The lanes runner refuses > 3 gateway workers.
  SubQ (runner B, `cadrunB`, unchanged) does not use the gateway.
- Sonnet lane = 3, not 4: the Spark exposes 9 CPUs to Docker, host load was ~28-30 from other services and CPU pressure
  (PSI some) ~30-40% before the change. Sonnet is not the bottleneck (15 jobs x ~1-2 min), so a 4th worker would save ~2 min
  while adding CPU contention to every run's in-container OpenSCAD renders (which count toward wall time).
- Unchanged: run()/attempt()/grader/leakcheck code (imported from run_cad.py), prompts, 20-min wall (+90 s hard kill),
  100 steps, 2 CPU / 6 GB per container, egress, output paths (`~/lab/runs-cad/<arm>/<spec>/<rep>/result.json`), log files.
- Max concurrent containers is now 7 (3 + 3 + 1 SubQ), was 3. Wall times after 15:52 CT ran under more host contention;
  compare wall time before/after this point with that in mind.

## How the switch was done (`scripts/switch_lanes.py`, log `data/switch_log.txt`)
Waited for a moment with no job grading and no non-Sonnet job older than 120 s, then stopped the old runner and its
in-flight containers, checked no Sonnet/DeepSeek container was left (so the gateway never saw > 3), and started the lanes
runner. Completed runs (8 with result.json) were skipped. Two in-flight runs were stopped and moved to `_aborted/` by the
runner's existing half-done rule, then rerun from scratch:
- `deepseek duo-gameboy #1`: 2 s old, no model output.
- `sonnet duck-charger #1`: ~98 s old, 75 stream lines (still thinking), no model.scad/STL yet. Never graded.
Neither aborted attempt is counted or graded; the rerun is the counted run.
