# buzzcheck: is it a software factory, or software?

![buzzcheck run on mikestangdevs/lab](shots/mikestangdevs_lab.png)

buzzcheck on this repo (`mikestangdevs/lab`). Every run: [results.md](results.md).

date: 2026-12-07

the question: when a repo's docs say "software factory", "agentic", "harness" and so on, does the repo actually have the machinery: lint, type checks, tests and CI gates? or is it mostly adjectives?

prompted by @poteto calling "software factory" a meaningless weasel word: https://x.com/poteto/status/2130046873268334977

## scoring

buzzcheck counts case-insensitive, word-boundary matches for about 25 buzz terms (software factory, agentic, harness, autonomous, swarm, orchestrat*, multi-agent, autopilot, self-healing, end-to-end, 10x, paradigm, ...) in every `*.md`/`*.mdx` outside code fences. it skips node_modules, .git, vendor, dot-dirs other than .github, and CHANGELOG/HISTORY files, and it doesn't count "test harness", "end-to-end tests" or "docker swarm". real checks come from files only: +1 per lint tool configured (eslint, biome, ruff, flake8, golangci-lint, clippy, pylint, rubocop), +1 per type-check config (tsconfig with `"strict": true`, mypy, pyright), +1 if any test files exist (the count is shown), +1 per `.github/workflows` job whose commands actually run lint, tests or a typecheck (or whose name says so), and +1 for pre-commit or husky. the ratio is buzz ÷ checks (∞ when checks = 0), and the one-line verdict comes straight from those two numbers (`verdict()` in `scripts/buzzcheck.py`).

## usage

    pip install -r scripts/requirements.txt
    scripts/buzzcheck <path-or-git-url> [--png out.png] [--svg out.svg] [--json] [--width 92] [--exclude GLOB]

git urls get a `--depth 1` clone into a temp dir, which is deleted afterwards. `--png` exports rich's SVG and screenshots it with headless chrome at 2x. it needs `google-chrome` or `chromium` on PATH.

## pinned versions

- python 3.13.5
- rich 15.0.0
- google chrome 156.0.8078.47 (png rendering only)

## files

- `scripts/`: `buzzcheck.py`, the `buzzcheck` wrapper, `requirements.txt`
- `shots/`: a png card, the text card (ansi stripped) and the `--json` output for each run
- `results.md`: all runs, SHAs, by-hand checks, caveats
