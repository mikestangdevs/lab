# buzzcheck results (2026-12-07)

source post: https://x.com/poteto/status/2130046873268334977
michael's post (self-own, quoting it): https://x.com/aideployer/status/2130117727171780652

all runs: `scripts/buzzcheck https://github.com/<repo> --png shots/<owner>_<repo>.png --json`, shallow clones of the default branch HEAD on 2026-12-07. before committing i re-ran every row with the final committed `buzzcheck.py` and got byte-identical JSON.

| repo | sha | buzz | checks | ratio | verdict |
|---|---|---|---|---|---|
| github.com/strongdm/attractor | fb57a55 | 34 | 0 | ∞ | software factory detected (no machines inside) |
| github.com/the-open-engine/zeroshot | 866eb87 | 275 | 13 | 21.2 | the factory mostly produces buzzwords. |
| github.com/Runfusion/Fusion | eaa4917 | 1843 | 12 | 153.6 | the factory mostly produces buzzwords. |
| github.com/Yeachan-Heo/oh-my-claudecode | a1ae209 | 938 | 11 | 85.3 | the factory mostly produces buzzwords. |
| github.com/orbi-build/orbi | 9429b3f | 24 | 4 | 6.0 | more press release than pipeline. |
| github.com/pallets/click | 08b803c | 1 | 10 | 0.1 | mostly machinery, a little marketing. |
| github.com/python-attrs/attrs | 024bf01 | 3 | 10 | 0.3 | mostly machinery, a little marketing. |
| github.com/mikestangdevs/lab (default) | 5be154a | 69 | 1 | 69.0 | the factory mostly produces buzzwords. |
| github.com/mikestangdevs/lab `--exclude 'experiments/*/tasks/*' --exclude 'experiments/*/smoke-task/*'` | 5be154a | 69 | 0 | ∞ | software factory detected (no machines inside) |

test files found: attractor 0, zeroshot 715, Fusion 3845, oh-my-claudecode 1154, orbi 186, click 43, attrs 26, lab 20 (default) / 0 (excluded). per-term hits, lint/type tools and the CI jobs counted for each run are in `shots/*.json`.

## by-hand verification

- **strongdm/attractor:** the whole repo is README.md, three `*-spec.md` files and LICENSE. no CI, no tests, no lint config. "software factory" is on README line 3 ("...to create your own software factory"). the "agentic" hits are things like "agentic loop" in the specs.
- **pallets/click:** its one buzzword is "paradigms" in `docs/why.md` line 95. the CI jobs it counted (tests, typing, pre-commit, nightly) really run tests, mypy/pyright and pre-commit.
- **python-attrs/attrs:** all 3 hits are real but ironic. "agentic" and "vibe coding" come from `.github/AI_POLICY.md`, in sentences banning unsupervised agentic tools and vibe-coded PRs. "next-gen" is the "next-generation APIs" name in `docs/names.md`.
- **the-open-engine/zeroshot:** the "harness" hits are about its Claude Code/Codex harness adapters (e.g. `docs/project/harness-adapters.md`, AGENTS.md, ui/README.md), the exact usage being mocked. I checked its CI jobs: the README job runs `prettier --check` and `node --test`.
- **Yeachan-Heo/oh-my-claudecode:** the "Create GitHub Release" job counts as a test gate, and that's right: it runs `npm test -- --run` and vitest before publishing.
- **mikestangdevs/lab:** the 20 test files in the default run are hidden tests copied from other projects (tomlkit, tenacity, sympy, django, pandas, ...) into `experiments/*/tasks/` as benchmark fixtures, plus one smoke-task test. lab has no tests, lint, type config, CI or pre-commit of its own, so the excluded run shows 0 checks.

## detector fixes made before reporting (none chosen for the punchline)

- **CI jobs:** at first a job counted as a gate if the word "test" showed up anywhere in it, which caught release jobs, artifact paths, `test "$x" = y` shell checks and `tox -e docset`. now it has to run an actual lint/test/typecheck command or carry a lint/test/typecheck name.
- **changelogs:** CHANGELOG/HISTORY files are skipped because they repeat feature names in every release (`packages/cli/CHANGELOG.md` in Fusion alone has 188 lines mentioning "self-healing").
- **non-buzz phrases:** "test harness", "end-to-end tests/testing" and "docker swarm" are excluded.
- **`--exclude`:** added for copied fixtures. the card prints the excluded paths when it's used.

## caveats

- **raw counts:** the ratio uses raw counts, not density. huge doc trees (Fusion scans 595 markdown files) push it up. Fusion and oh-my-claudecode are actually heavily tested (3845 and 1154 test files) and "lose" on doc volume.
- **feature names:** many hits are product feature names: "self-healing" ×619 in Fusion, "autopilot" ×437 in oh-my-claudecode. some of Fusion's "harness" hits are test-harness wording the filter misses ("shared harnesses, and targeted assertions").
- **attractor is a spec, not code:** it's an NLSpec repo, so it has nothing to lint or test by design.
- **compiled languages:** compile-time type checking in Go/Rust doesn't count as "types" (no row here was affected).
- **yaml parsing:** CI is read with a small hand-rolled parser, not a YAML library.
- **default-branch heads only:** each row is a single shallow clone at the SHA shown.
