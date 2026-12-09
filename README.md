# lab

Reproducible experiments on AI coding agents, models, harnesses and dev tools. Each experiment lives in `experiments/<YYYY-MM-DD>-<slug>/`. Its `README.md` is the pre-registered plan (committed before counted runs) naming the question, contenders, tasks, scoring rule and budgets. Alongside it are `results.md`, `scripts/`, `data/` (per-run outputs and compressed logs), and `shots/` or `images/`. Tool and model versions, commit SHAs and hardware are pinned so every run can be repeated. No secrets are ever committed here.

## Latest: xqc-proof — Claude Code Burn-Alert Statusline & Hook

Single-file Python 3 statusline + hook that watches live Claude Code session `$` burn and fast-mode / extra-credit usage, firing a flashing red terminal takeover when tripped.

Full setup, script, and notes: [experiments/2026-12-09-xqc-proof](experiments/2026-12-09-xqc-proof/) · Full MP4: [demo.mp4](experiments/2026-12-09-xqc-proof/demo.mp4)

![xqc-proof live demo](experiments/2026-12-09-xqc-proof/demo.gif)

## Recent: Clone Race — Muse Ember 1.1 vs Claude Opus 5.5 (Round 2)

Given one screenshot of `github.com/torvalds/linux` (1440×900, logged out), build a working single-file clone from scratch.

- **Round 2 (OpenCode output cap raised from 32k default to 270k for Ember; Opus untouched):** Muse Ember 1.1 shipped **3/3** runs, averaging **5.45% pixels off** (0.8664 SSIM, **35/36** features, 8.1 min/run) vs Claude Opus 5.5 at **6.97% pixels off** (0.8083 SSIM, **31/36** features, 2.2 min/run). Every Ember run landed closer to the original than every Opus run.
- **Round 1 (out-of-the-box defaults):** 2 of 3 Ember runs died mid-write at OpenCode's default 32k per-response output cap; the 1 run that finished scored 3.55% pixels off (11/12 features). Opus shipped 3/3.

Full write-up, caveats, and raw logs: [experiments/2026-12-09-clone-race/results.md](experiments/2026-12-09-clone-race/results.md)

![Clone Race Round 2 side-by-side](experiments/2026-12-09-clone-race/shots/side-by-side-r2.png)

## Experiments

| Date | Experiment | Summary | Link |
|---|---|---|---|
| 2026-12-09 | xqc-proof: Claude Code burn-alert statusline & hook | Single-file Python 3 statusline + hook that tracks live session `$` burn and fast-mode/extra-credit usage, firing a flashing red terminal takeover when tripped. | [experiments/2026-12-09-xqc-proof](experiments/2026-12-09-xqc-proof/) ([demo](experiments/2026-12-09-xqc-proof/demo.mp4)) |
| 2026-12-09 | Clone race: Muse Ember 1.1 vs Claude Opus 5.5 | Screenshot-to-working-clone of `github.com/torvalds/linux` (3 runs each). Round 2 (Ember cap raised to 270k): Ember 3/3 shipped, 5.45% mean px diff (35/36 features, 8.1 min) vs Opus 6.97% (31/36 features, 2.2 min). | [experiments/2026-12-09-clone-race](experiments/2026-12-09-clone-race/) ([results](experiments/2026-12-09-clone-race/results.md)) |
| 2026-12-08 | Claude Code Wrapped | Local Claude Code session stats and shareable wrapped card generator. | [experiments/2026-12-08-claude-code-wrapped](experiments/2026-12-08-claude-code-wrapped/) ([results](experiments/2026-12-08-claude-code-wrapped/results.md)) |
| 2026-12-07 | Hard shootout: DeepSeek V4.1 Flash across 4 harnesses vs Claude Opus 5.5 | 10 real bugs × 3 runs per arm (150 runs). Opus 14/30. DeepSeek 12/30 (OpenCode, Claude Code), 11/30 (Hermes), 10/30 (FreeHand). On the 7 cleanest tasks, OpenCode and Claude Code tie Opus at 11/21. Opus's whole lead comes from one bug (`tinydb-658`). | [experiments/2026-12-07-hard-shootout](experiments/2026-12-07-hard-shootout/) ([results](experiments/2026-12-07-hard-shootout/results.md)) |
| 2026-12-07 | SubQ vs Sonnet | Head-to-head on real repo bugs. | [experiments/2026-12-07-subq-vs-sonnet](experiments/2026-12-07-subq-vs-sonnet/) ([results](experiments/2026-12-07-subq-vs-sonnet/results.md)) |
| 2026-12-07 | Text-to-STL | Generating printable 3D models from text prompts and checking physical fit. | [experiments/2026-12-07-text-to-stl](experiments/2026-12-07-text-to-stl/) ([results](experiments/2026-12-07-text-to-stl/results.md)) |
| 2026-12-07 | Buzzcheck | Prompt/benchmark check experiment. | [experiments/2026-12-07-buzzcheck](experiments/2026-12-07-buzzcheck/) ([results](experiments/2026-12-07-buzzcheck/results.md)) |

## Layout

```
experiments/<date>-<slug>/
  README.md      plan, pre-registered before any counted run
  results.md     results, caveats, leak review
  scripts/       runner, grader, analysis
  tasks/         task packets (prompt, Dockerfile, hidden tests, gold patch)
  data/          per-run results and diffs, compressed logs
  shots/ images/ rendered screenshots, charts and the code that produces them
```
