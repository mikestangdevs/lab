# Text to STL: results (Sonnet 5.5 / Claude Code vs DeepSeek-V4.1-Flash / OpenCode)

Runs: 2026-12-07, 15:35–16:58 CT, on the Spark. Pre-registration: `927f125` (README, grader, self-test, runner), launch
fix `de26b21` (before any counted run). Data: `data/results.json`, `data/runs.csv`, per-run files in `data/runs/`.
SubQ (third pre-registered arm) is **blocked**: 0/15 runs, see caveats.

**Headline: 23 printable STLs, 1 fits.** Every STL either agent produced passed compile / one-solid / fits-the-bed
(G1–G3). 22 of those 23 then failed the fit checks against Apple's dimensional drawings (G4–G6). One run out of 30 fit.

## Table (exact, from result.json files)

| | Sonnet 5.5 · Claude Code 2.1.330 | DeepSeek-V4.1-Flash · OpenCode 1.19.6 |
|---|---|---|
| **fits (pre-registered FIT)** | **1/15** (Wilson 95%: 0.012–0.298) | **0/15** (0–0.204) |
| wrote a printable STL (passed G1–G3) | 15/15 | 8/15 |
| printable but doesn't fit (G4–G6) | 14 | 8 |
| no STL (G1) | 0 | 7, all 7 ended by OpenCode's 32k output cap (see caveats) |
| fail gates | G4 10 · G5 2 · G6 2 | G1 7 · G4 6 · G5 1 · G6 1 |
| median wall / run | 63.0 s | 271.6 s |
| total wall (15 runs) | 1,422.2 s | 5,368.2 s |
| median model calls / run (total) | 5 (102) | 20 (337) |
| median tool calls / run (total) | 4 (87) | 19 (336) |
| median output tokens / run (total) | 5,532 (127,184) | 8,072 (105,811) |
| reasoning tokens / run, median (total) | not reported separately by Claude Code | 47,064 (718,162) |
| median input tokens / run | 9,475 uncached + 104,988 cache read | 987,370 (gateway reports no cache) |
| list cost / run, median (min–max) | $0.1064 ($0.0636–$0.3127) | $0.3634 ($0.0406–$1.2762) |
| list cost, total | $2.1874 | $6.7992 |
| timeouts (20-min cap) | 0 | 0 |
| leak flags | 0 | 0 |

Cost: Sonnet = Claude Code's own reported cost (API list price; the runs used Michael's plan). DeepSeek = list price
$0.30 in / $1.20 out per 1M applied to the gateway's token counts (the gateway is self-hosted, so this is hypothetical).

### Per spec (rep 1, 2, 3)

| spec | device | Sonnet | DeepSeek |
|---|---|---|---|
| watch → flip phone | Apple Watch S12 46 mm | G4 G4 G4 | G4 G1 G1 |
| RIP SCREEN TIME tombstone | iPhone Duo, closed | G4 G5 G4 | G4 G5 G4 |
| 90s brick case | iPhone 18 Pro | G4 G6 G4 | G4 G1 G6 |
| duck MagSafe stand | MagSafe puck | G6 G4 G4 | G1 G4 G1 |
| game-console grips | iPhone Duo, open | G4 **FIT** G5 | G1 G1 G4 |

G4 = device doesn't go in / isn't held, G5 = too loose, G6 = covers the cameras / no cable exit, G1 = no model.scad/STL.
Sonnet's three watch cases leave the watch free to move 3.46–5.95 mm side to side (grader `gaps_mm` x±: 4.63, 3.46, 5.95).

## What surprised

- **They look right and don't fit.** All 23 STLs are clean, single-solid, printable parts that look like the ask (the
  tombstone says RIP SCREEN TIME, the duck is a duck). Only 1 holds the real device. The README predicted "compiles
  but doesn't fit" as the likely story; the size of it (22/23) is the result.
- **The head-to-head is a near-tie.** 1/15 vs 0/15 is not a meaningful gap (CIs overlap almost fully), and Sonnet's one
  FIT came from a rerun (caveat 3).
- **DeepSeek through OpenCode: 7/15 runs ended with no file**, each after a step that ran into the 32,000-token output
  budget while reasoning (run totals 32,000–32,638 reasoning tokens, finish reason `length`). Every DeepSeek run that didn't hit
  this wrote a printable STL (8/8).
- **Cost/time ran opposite to the "cheap model" label:** DeepSeek's median run took 4.3x longer and cost 3.4x more at
  list price ($0.3634 vs $0.1064). Total $6.80 vs $2.19.

## Caveats

1. **SubQ blocked, not scored.** OpenCode's free tier returned "Free usage limit reached" before any model output on
   all 5 attempts (15:35–16:32 CT); attempts kept in `~/lab/runs-cad/_quota_waits/` (listed in
   `data/uncounted_attempts.csv`). Michael dropped the arm at 16:39 CT. It is reported as blocked, 0/15 run.
2. **Concurrency changed mid-run** (`notes/concurrency-change.md`): 2 mixed workers → per-arm lanes 3+3 at 15:52 CT
   → manual stop at ~15:56 CT (Spark CPU maxed) → 2+2 from 16:22 CT. Wall times from different phases ran under
   different host load and are not strictly comparable. Caps, prompts and grader never changed.
3. **Reruns of aborted runs.** 8 attempts were stopped by the scheduling changes and rerun from scratch (never counted):
   2 at the 15:52 switch, 6 at the manual stop. One of them matters: **sonnet duo-gameboy #2** had finished and was
   being graded when it was killed. Its rerun is Sonnet's only FIT. A sensitivity grade of the original (uncounted)
   attempt gives G4 "device not held" (`data/sensitivity_sonnet_duo-gameboy_2_aborted_grade.json`). Under the
   pre-registered rule the rerun counts (1/15); had the original counted, Sonnet would be 0/15.
4. **32k output cap.** OpenCode 1.19.6 sends `maxOutputTokens = min(model output limit, 32000)` (its default
   `OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX`; our config's 65,536 limit is clipped to 32,000; found in the binary).
   DeepSeek counts reasoning against that budget, so 7 runs ended mid-thought. Counted as fails per pre-registration
   (the model was reached); a run with the env var raised could do better. That's a harness default, not the model alone.
5. **CPU-contended host.** The Spark ran other services throughout (load ~28–35, Docker sees 9 CPUs). In-container
   OpenSCAD renders count toward wall time. No run came near the 20-min cap (max 826.4 s).
6. **Small n.** 15 runs per arm, 5 specs. The fit grader is automatic (self-test log in `data/selftest.txt`), not a
   physical print.

## Setup (pinned)

- Harnesses/models: Claude Code 2.1.330 + `claude-sonnet-5-5`; OpenCode 1.19.6 + `labgw/DeepSeek-V4.1-Flash-1017`
  on the self-hosted gateway (max 3 concurrent; never exceeded).
- Image `lab-cad:2026-12-07` (sha256:ef5adc02…ee73), OpenSCAD 2021.01. Per container: 2 CPU, 6 GB, 1024 pids,
  100 steps, 20-min wall (+90 s kill), egress allowlist only, no web tools.
- Grader: Python 3.12.3, trimesh 5.2.2, manifold3d 3.x, shapely 2.2.0, numpy 2.5.5; renders pyrender 0.1.45 on OSMesa
  llvmpipe (no GPU).
- Hardware: Spark (spark-61ed), Cortex-X925/A725, 20 cores (9 visible to Docker), 121 GB, Linux 7.0.0-1019-nvidia aarch64.
- Seed: none. The runner has no randomness (fixed rotation order, `run_cad.py --order`); model sampling isn't seedable
  through these harnesses.
- Reproduce tables: `python scripts/analyze.py` (reads `~/lab/runs-cad`). Image: render tiles with `scripts/render.sh`,
  then `scripts/viz/mkreject.py <dir with runs.csv + tiles/> out.png`. (`mkgrid.py` needs headless Chrome, not on the Spark.)
- Image: `images/text-to-stl-reject-wall.png` (all 30 runs, nothing filtered).
