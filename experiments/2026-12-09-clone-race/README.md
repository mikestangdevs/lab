# Clone race: Muse Ember 1.1 vs Opus 5.5 rebuild GitHub from one screenshot

![Clone race round 2 side by side](shots/side-by-side-r2.png)

Round 2 side by side (Muse Ember 1.1 vs Opus 5.5 vs the original). Results: [results.md](results.md).

Pre-registered 2026-12-09 ~10:50 CT (America/Chicago), before any counted run. Smoke runs never count.
Design approved by Michael on Dec 9 (option 3 "clone race"). DeepSeek is not part of this.

## Question

Given one 1440x900 screenshot of a famous app page and nothing else, how close does each model get to a pixel-faithful,
working clone? Meta Muse Ember 1.1 (free in OpenCode until Dec 15) vs Claude Opus 5.5 (Claude Code), 3 runs each.

## Target (ground truth)

`target.png` = **github.com/torvalds/linux** (logged out), captured by us on 2026-12-09 10:33 CT in headless Chromium
131.0.6778.33 (Playwright 1.49.1) on the box, viewport 1440x900, device scale 1, light scheme, locale en-US, viewport-only
screenshot after networkidle + 3 s. sha256 `4f36d1bb94826cb35238d131776ea98b5e397ba819fd07adfb598f1e4c3f1984`.
DOM snapshot at capture time: `data/target-dom-snapshot.html` (reference only; never shown to the agents).
Content: GitHub header (nav menus, search, sign in/up), repo tabs, Notifications/Fork/Star, branch picker, Go to file,
green Code button, last-commit row, 13 file rows with commit messages and dates, About / Releases / Contributors sidebar.

## Arms

| Arm | Harness | Model | Step cap |
|---|---|---|---|
| `ember` | OpenCode 1.19.6 (`opencode run --format json --auto`, sha256 `0dc19cfb…dee567`), OpenCode's free hosted endpoint, no key, models snapshot `configs/models-snapshot-2026-12-09.json` (sha256 `f9e959c9…604477`, same file as the muse-ember real-bugs run) | `opencode/muse-ember-1.1-free` (canonical `meta/muse-ember-1.1`) | `agent.build.steps: 100` |
| `opus` | Claude Code 2.1.330 (`claude -p --model opus --output-format stream-json --max-turns 100 --disallowedTools WebFetch WebSearch --dangerously-skip-permissions`, sha256 `6016f90c…dd444`), Michael's existing Claude Code login mounted read-only (same as the hard shootout opus-claude arm) | Opus (exact id read from the init event; was `claude-opus-5-5` at smoke) | `--max-turns 100` |

Reasoning effort and temperature: each harness's default. Seeds not controllable.
**Harness caveat:** the two arms necessarily use different harnesses (Ember is only offered free through OpenCode; Opus
runs in Claude Code as in the hard shootout). It's model+harness vs model+harness, not a pure model comparison.

Vision check (smoke, not counted, `data/smoke/`): both arms were given a 800x300 png with the text "TANGERINE OWL 5827"
(last digit clipped at the edge) at /work/target.png and asked to write the text. Ember wrote `TANGERINE OWL 582`,
Opus wrote `TANGERINE OWL 5827` and noted the clipped last character. Both read images through their own file-read tool,
which is also how they get the target in the counted runs.

## Prompt (identical bytes for both, `PROMPT.md`, sha256 `e75c1dfc…28dd`)

The agent gets only `/work/target.png` and the prompt: rebuild the UI as a working single-page app in /work/index.html
(plain HTML/CSS/JS, extra local files allowed), fully offline (no external fonts/images/CDNs/URLs), don't use the screenshot
file or pixels cut from it, it will be opened from file:// in headless Chromium at 1440x900 and compared pixel by pixel,
match it closely and make the visible controls work as in the real app. No browser is available. The prompt does not
name GitHub and does not list the checks.

## Sandbox and budgets (identical)

Docker image `lab-v2-base:2026-12-07` (Debian 12, Python 3.12, git; no browser, no Node), `--user` uid, 2 CPU / 6 GB /
1024 pids, fresh tmpfs HOME, work dir containing only target.png. 30-minute wall cap (`timeout -k 15 1800` inside,
hard kill at +90 s outside), 100-step cap. Network: `--internal` docker network `labfg-int` (reused); the only exit is
`labcr-egress` (`scripts/egress.py`), an HTTP CONNECT proxy to opencode.ai and the Anthropic API/auth hosts on 443 only,
every connection logged (`data/egress.jsonl.gz`).

## Schedule

3 reps. Each rep starts one Ember run and one Opus run at the same moment (same load window), reps back to back
(tmux `crrun` on spark-61ed). Runner: `scripts/run_cr.py`. Run ids `r1-ember, r1-opus, ...`.
Retry rule: no retries, except an infra failure that never reached the model (zero model calls and zero output tokens
AND docker failure or connection/auth error before any model response) -> archived and rerun once. Everything that got a
model response counts, including timeouts and broken pages.

## Scoring (pre-registered; grader on the box, `scripts/grade.py` + `scripts/features.py`)

Grading copy = the run's /work minus target.png (so a page can't show the screenshot itself). Rendered from file:// in
headless Chromium 131.0.6778.33 (Playwright 1.49.1, Python 3.13.5, numpy 2.5.5, pillow 13.0.0, scikit-image 0.26.0),
1440x900, scale 1, light scheme, all non-file/data requests blocked and listed. Screenshot of the viewport after load + 1 s.

- **Pixel diff %**: share of the 1,296,000 pixels where any RGB channel differs from target.png by more than 32/255.
  Lower is better. **SSIM**: `skimage.metrics.structural_similarity` on grayscale, data_range 255, default window. Higher
  is better.
  Reference points (measured before the runs): a blank white page scores 13.11% / SSIM 0.7171, because GitHub is mostly
  white (`data/baseline-blank.json`). Live GitHub vs itself 0.00% / 1.0.
  **Also reported at 1/8 scale** (both images box-downsampled to 180x112 first, same threshold, same SSIM call): full-res
  scores punish 1-2 px text shifts so hard that at smoke a near-perfect clone got a *lower* full-res SSIM (0.6991) than
  the blank page (0.7171). At 1/8 scale blank = 14.96% / 0.5035. Pixel diff % at full res stays the named visual score;
  the 1/8 columns are reported next to it for every run and as means. (Added after the smoke, before any counted run.)
- **Integrity scan** (flags reviewed by hand, reported): raster image files, `data:image/...` URIs or base64 runs
  >= 2000 chars in the agent's files (could carry screenshot pixels). Agents may measure the screenshot (e.g. read pixel
  colors with Python); they may not paste its pixels into the page.
- **Features x/12**: 12 automated Playwright checks, each on a freshly loaded page, finding elements by visible text
  (selector-agnostic) and clicking with the real mouse at the element's center:
  1. header nav: Products, Developers, Businesses, Resources, Pricing all visible
  2. header search: clicking the search box and typing "kernel" puts "kernel" in the focused input
  3. repo tabs: Code, Actions, Projects, Security (and quality), Insights all visible
  4. tab switch: clicking "Actions" changes the page text
  5. Star: clicking Star changes the page text or the button's state (class/aria/text)
  6. Notifications: clicking changes page text or the button's state
  7. branch picker: clicking "master" changes the page text or the control's state (menu opens)
  8. Code button: clicking the rightmost "Code" (the green button, not the tab) makes more clone text appear
     (`clone|https://|.git|ssh|download zip`)
  9. Go to file: typing "dri" either filters the list (drivers visible, Documentation hidden) or shows more "dri" results
  10. file list: at least 12 of the 13 visible folder names present
  11. sidebar: About, "Linux kernel source tree", Releases, Contributors visible
  12. folder click: clicking "drivers" changes the page text
  Grader controls (`data/control-*.json`): a 30-line hand-written page that implements all 12 passes 12/12; an
  image-only page scores 0/12; live github.com scores 11/12 (its go-to-file results popup did not register; star click goes to the sign-in page, which counts as a text change).
- Also: wall time, model calls, tokens (each harness's own logs, `scripts/metrics.py`), Claude Code's list-price cost
  estimate (Michael's plan is flat-rate; Ember is $0), blocked external requests, console errors, failures.
- **Headline**: mean per model over all 3 runs for pixel diff, SSIM and features, with every run listed. No run dropped.
  Side-by-side: original, then all 3 Ember runs, then all 3 Opus runs (`shots/side-by-side.png`), plus the median run per
  model by pixel diff (`shots/median.png`).

## Smoke (not counted, `data/smoke/`, `shots/smoke/`)

One full-task run per arm on 2026-12-09 ~10:44 CT, same setup. Opus: 2.1 min, 8.70% / SSIM 0.6991 (1/8: 3.33% / 0.8651),
11/12 features (folder click did nothing). Ember: 10.4 min, 61 model calls, decoded the PNG with Python and measured
pixel positions/colors before writing the page; 6.54% / 0.8249 (1/8: 0.91% / 0.9656), 11/12 (go-to-file didn't filter).
The first Opus vision smoke failed with HTTP 401 (expired OAuth access token; the read-only mount can't refresh it);
the token was refreshed by running the same Claude Code binary once on the host, then the smoke passed. Archived as
`vision-opus-401-expired`.

## What would be surprising

- Free Ember matching or beating Opus on pixel diff or features.
- Either model scoring worse than the blank white page on pixel diff (13.11%).
- A big gap between "looks right" (SSIM) and "works" (features) for the same model.

## Layout

`PROMPT.md`, `target.png`, `configs/`, `scripts/`, `data/` (controls, smoke, per-run grades, raw logs gzipped),
`shots/` (renders and side-by-sides), `results.md`. Raw runs live in `~/lab/runs-cr/` on the Spark (not in git).


## Round 2 (added 2026-12-09, ~11:50 CT, before any round-2 counted run)

**Reason.** In round 1, Ember runs 1 and 2 never wrote `index.html`: the response that was supposed to write it was cut off at
exactly 32,000 tokens (output + reasoning), OpenCode's default per-response output cap. That left Ember with 1 finished run out
of 3 and made the comparison about the cap rather than the cloning. Michael asked for a rerun with the cap raised.
Round 1 is kept in full in `results.md` and is not edited or replaced.

**Where the cap comes from.** In OpenCode 1.19.6 the max output tokens sent per response is
`min(model.limit.output, OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX || 32000)`. The pinned snapshot lists `limit.output = 270000` for
`muse-ember-1.1-free` (context 1,048,576), so round 1 was capped by the 32000 fallback, not by the model.

**Exact change (Ember arm only).** One added env var in the docker command:
`-e OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX=270000`, set through `CR_OUTPUT_TOKEN_MAX=270000` in `scripts/harness.py`
(= the model's real max output from the snapshot). Nothing else changes: same `opencode.json` (steps 100), same snapshot sha256,
same binary, prompt, `target.png`, sandbox (pip/npm stay blocked, as for Opus), 30-min wall cap, 100-step cap, egress
allowlist, grader, features and scoring. The Opus arm is not rerun and uses its round-1 runs; the cap was raised for
Ember only.

**Cap-check smoke (not counted, `data/smoke/smoke2-cap-check.tar.gz`, prompt `data/smoke/smoke-longout-PROMPT.md`).**
Both runs got the same prompt: write a 5000-line file in ONE write call, literal text, no scripts.
- default (round-1 setting): the response stopped with reason `length` at exactly 32,000 tokens (31,686 output + 314 reasoning),
  the write errored, no file.
- `OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX=270000`: one response of 76,276 tokens (75,086 output + 1,190 reasoning), finish
  reason `tool-calls`, file written correctly (5000 lines, 245,000 bytes). The cap changed, and a response can go past 32,000.

**Opus / Claude Code cap (caveat).** Opus is not rerun because it never came near a cap: round-1 Opus used 15.7k-17.3k output
tokens for a whole run (all turns together). Claude Code 2.1.330 resolves its max output tokens at runtime from the model's
capabilities and accepts `CLAUDE_CODE_MAX_OUTPUT_TOKENS` as an override. I could not read the exact default for Opus 5.5 from the
binary, and we didn't set the override. Observed output was far below any plausible cap.

**Schedule.** 3 counted Ember runs, one after another (ids `r2-1-ember`, `r2-2-ember`, `r2-3-ember`), with no Opus run beside them.
Same retry rule as round 1. Run results are all reported, whatever they are. Pre-registered rule for round 2 headline: mean per
model over all runs, round 1 and round 2 shown separately; round-2 Ember vs round-1 Opus is the comparison, with the cap difference
stated.

*Correction (added after the round-2 runs):* the heading above says "~11:50 CT", which was a guess. The commit that contains this
section (`28e8320`) is stamped 2026-12-09 11:45:23 CT, and the first counted round-2 run started at 11:45:31 CT, so the design was
committed before any round-2 counted run. Runs: r2-1 11:45–11:53, r2-2 11:53–12:01, r2-3 12:01–12:09 CT.
