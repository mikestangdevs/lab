# lab

Reproducible experiments on AI coding agents: models, harnesses and dev tools tested on real bugs from real repos. Answers are graded by the maintainers' own hidden tests, not by vibes. Each experiment lives in `experiments/<YYYY-MM-DD>-<slug>/`. Its `README.md` is the plan, pre-registered (committed before the first counted run) and naming the question, contenders, tasks, scoring rule and budgets. Alongside it are `results.md`, `scripts/` and `data/` with the raw per-run results and logs. Tool and model versions, commit SHAs and hardware are pinned so every run can be repeated. No secrets are ever committed here.

## Experiments

| Date | Question | Headline result | Link |
|---|---|---|---|
| 2026-12-07 | Same model, different harness: how close does DeepSeek V4.1 Flash get to Claude Opus 5.5 when run in OpenCode, Claude Code, Hermes and FreeHand? | 10 real bugs × 3 runs per arm (150 runs). Opus 14/30. DeepSeek 12/30 (OpenCode, Claude Code), 11/30 (Hermes), 10/30 (FreeHand). On the 7 cleanest tasks, OpenCode and Claude Code tie Opus at 11/21. Opus's whole lead comes from one bug (tinydb-658). | [experiments/2026-12-07-hard-shootout](experiments/2026-12-07-hard-shootout/) ([results](experiments/2026-12-07-hard-shootout/results.md)) |

## Layout

```
experiments/<date>-<slug>/
  README.md      plan, pre-registered before any counted run
  results.md     results, caveats, leak review
  scripts/       runner, grader, analysis
  tasks/         task packets (prompt, Dockerfile, hidden tests, gold patch)
  data/          per-run results and diffs, compressed logs
  images/ viz/   charts and the code that renders them
```
