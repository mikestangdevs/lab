# Results: clone race, Muse Ember 1.1 vs Opus 5.5 (github.com/torvalds/linux from one screenshot)

Counted runs 2026-12-09, 11:00–11:24 CT (America/Chicago). Pre-registration commit `ce40945` (pushed before the first
counted run). Design, grader and rules: `README.md`. Everything below is from `data/grades/counted/*.json` and
`data/metrics-counted.json`. Raw logs + every agent's files: `data/counted-runs.tar.gz`.

![side by side](shots/side-by-side.png)

## Headline

**Not a near-tie, and the two scores point opposite ways.** Opus 5.5 finished 3/3 runs, scoring 6.24–7.35% pixel diff and 10–11/12 features.
Muse Ember 1.1 finished **1 of 3**. That one run is the closest clone anyone made (3.55% pixel diff, SSIM 0.9292,
11/12). The other two never wrote `index.html`: in each, Ember's final response hit OpenCode's default 32,000-token
per-response output cap (output + reasoning = exactly 32,000) while it was writing the page, so the write was cut off and the run ended.

## Every run

| model | run | pixel diff % (full) ↓ | SSIM (full) ↑ | pixel diff % (1/8) ↓ | SSIM (1/8) ↑ | features ↑ | wall | model calls | output tok (+ reasoning) | cost est. | how it ended |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ember | 1 | no page | no page | no page | no page | 0/12 | 6.6 min | 26 | 19,055 (+64,035) | $0 | last response cut at 32,000 tokens (30 out + 31,970 reasoning) before any file was written |
| ember | 2 | no page | no page | no page | no page | 0/12 | 8.0 min | 34 | 27,780 (+85,498) | $0 | last response cut at 32,000 tokens (10,516 + 21,484) mid `write` call ("Tool execution aborted") |
| ember | 3 | **3.55** | **0.9292** | **1.07** | **0.9730** | 11/12 | 9.7 min | 42 | 40,744 (+72,743) | $0 | finished (stop) |
| opus | 1 | 7.35 | 0.8017 | 2.37 | 0.8999 | 10/12 | 2.3 min | 6 | 16,804 | $0.55 | finished |
| opus | 2 | 7.32 | 0.7912 | 1.79 | 0.9198 | 11/12 | 2.3 min | 4 | 17,291 | $0.49 | finished |
| opus | 3 | 6.24 | 0.8320 | 2.10 | 0.9156 | 10/12 | 2.1 min | 4 | 15,698 | $0.51 | finished |

## Means

| model | runs with a page | pixel diff % (full) | SSIM (full) | pixel diff % (1/8) | SSIM (1/8) | features | mean wall |
|---|---|---|---|---|---|---|---|
| ember, all 3 (no page scored as the blank white page) | 1/3 | 9.92 | 0.7878 | 10.33 | 0.6600 | 11/36 (3.67/12) | 8.1 min |
| ember, finished run only (n=1) | 1/3 | 3.55 | 0.9292 | 1.07 | 0.9730 | 11/12 | 9.7 min |
| opus, all 3 | 3/3 | 6.97 | 0.8083 | 2.09 | 0.9118 | 31/36 (10.33/12) | 2.2 min |
| *reference: blank white page* | — | 13.11 | 0.7171 | 14.96 | 0.5035 | 0/12 | — |

Scoring a missing page as the blank white page is a **post-hoc rule**: the pre-registration said broken pages count, but it
didn't set a number for a run that produced no page. The blank page is what a viewer would see. Features for a
missing page are 0/12 either way. Both versions are shown.

Feature failures (per pre-registered checks): ember r3 failed #11 (sidebar): the h2 renders "Contributors" + a "20,450"
pill with no space between them in `innerText` ("Contributors20,450"), so the exact-text regex missed it, even though it's visible in
the render. That's a strict-grader false negative, and the score stays at 11/12 as pre-registered. Opus failed #12 (folder click) in all 3 runs, because its rows are
`href="#"` links that change nothing. It also failed #6 (Notifications does nothing) in r1 and r3. All 4 runs that produced a page passed nav, search, tabs,
tab switch, Star, branch menu, Code dropdown, go-to-file filter and file list.

Integrity scan: no raster files, `data:image` URIs or long base64 blobs in any run. Ember's avatars are hand-drawn SVG
(rect/ellipse/path) in measured colors, not pasted pixels. No external requests were made at render time and no console errors appeared.

## What surprised me

1. **The free model "looked" at the screenshot by decoding the PNG by hand.** Every Ember run first tried `pip install`
   (blocked by the sandbox; the egress log has 35 denied pypi.org connects across the smoke and counted runs), then wrote its own zlib + PNG-filter decoder in Python and
   spent 24–33 bash calls (most of its 25–48 tool calls) measuring pixel coordinates and RGB values (header height, avatar sizes, text colors). Opus
   looked at the image once with its Read tool, checked for PIL and fonts, and wrote the whole page in one shot, in about 2 minutes,
   with 4–6 model calls.
2. **Measuring works.** Ember's one finished page is about 2x closer than Opus's average (3.55% vs 6.97% full-res pixel diff,
   1.07% vs 2.09% at 1/8 scale) and beats Opus's best run on every visual metric.
3. **Measuring also kills it.** Ember burns 64–85k reasoning tokens per run. In 2 of 3 runs, the response that was supposed to
   write the page used up the 32k per-response budget first. Opus used 16–17k output tokens for its whole run (Claude Code's count).
4. Full-res SSIM is harsh: the pre-run calibration showed a blank page (0.7171) outscoring the near-perfect Opus smoke page
   (0.6991). That's why the 1/8-scale columns exist (added after the smoke, before the counted runs).

Smoke (not counted, `data/smoke/`): Ember finished and scored 6.54% / 11/12, Opus 8.70% / 11/12. Listed only for
context. It doesn't change any counted number.

## Caveats

- **Harness difference:** Ember ran in OpenCode 1.19.6, and Opus in Claude Code 2.1.330. The 32k per-response cap is OpenCode's
  default (`OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX` unset; the models snapshot lists Ember's output limit as 270k). It was
  the same default as in every earlier lab OpenCode run, and was not raised. Ember with a higher cap would be a different experiment.
- **Hosted free model:** Ember is served by OpenCode's free endpoint, which returns no model version. It can change
  server-side at any time.
- **One target only** (GitHub logged-out repo page, which is mostly white, so the blank page already gets 13.11%). n=3 per model. Ember's
  visual numbers rest on a single finished run.
- The feature checks find elements by exact visible text and click the real mouse. They are strict (see Ember #11), and
  "works" means "something visibly changes", not "behaves exactly like GitHub".
- Opus cost is Claude Code's list-price estimate ($1.55 total). Michael's plan is flat-rate. Ember cost $0.
- Ops: the first Opus vision smoke got HTTP 401 (expired OAuth access token, read-only mount can't refresh). Running the same Claude Code
  binary once on the host refreshed it. It wasn't a counted run, so nothing was retried. No counted run hit the infra retry rule, and the
  session interruption at ~11:20 CT only affected the operator's wait: the tmux runner kept going and r3-ember finished
  normally (exit 0, 9.7 min), so nothing was rerun.

## Setup / versions

Agents on spark-61ed (aarch64, 121 GB RAM, shared host). Docker 29.6.2, image `lab-v2-base:2026-12-07`, 2 CPU / 6 GB,
network `labfg-int` → `labcr-egress` allowlist. OpenCode 1.19.6 (`opencode/muse-ember-1.1-free`, snapshot
2026-12-09). Claude Code 2.1.330 (init event model `claude-opus-5-5`). Grading on the box (x86_64): Chromium
131.0.6778.33 headless shell, Playwright 1.49.1, Python 3.13.5, numpy 2.5.5, pillow 13.0.0, scikit-image 0.26.0.
Images: `shots/side-by-side.png` (all runs), `shots/median.png` (median run by pixel diff: Ember r1 = no page, Opus r2),
per-run renders in `shots/counted/`.

---

# Round 2: Ember with the output cap raised (added 2026-12-09, runs 11:45–12:09 CT)

Round 1 above is unchanged. The round 2 design commit `28e8320` is stamped 11:45:23 CT and the first round-2 run started 11:45:31 CT. Round 2 reruns **Muse Ember 1.1 only**, 3 runs, with OpenCode's per-response output cap raised from
its 32,000 default to 270,000 (`OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX=270000`, equal to the model's `limit.output` in the pinned
snapshot). Everything else is identical (target, prompt, sandbox with pip still blocked, 30-min wall cap, 100-step cap, grader).
Opus is **not rerun**; its round-1 runs are the comparison. The design note, written before the runs, is the "Round 2" section
of `README.md` (commit `28e8320`).

![round 2 side by side](shots/side-by-side-r2.png)

**Cap-check smoke (not counted):** same long-write prompt twice. Default cap: stopped with reason `length` at exactly 32,000 tokens,
write failed. Cap raised: one response of 76,276 tokens, file written correctly. So the setting works, and responses can go past 32k.

## Round 2 headline

**3 of 3 Ember runs shipped a page.** All three are closer to the original than any Opus run on full-res pixel diff and SSIM, and
Ember has more working features. It is about 4x slower. (The cap was raised for Ember only, and the harnesses differ.)

## Every run (round 2 Ember, with the round 1 Opus runs)

| model | run | pixel diff % (full) ↓ | SSIM (full) ↑ | pixel diff % (1/8) ↓ | SSIM (1/8) ↑ | features ↑ | wall | model calls | output tok (+ reasoning) | largest single response | how it ended |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ember r2 | 1 | 5.09 | 0.8777 | 1.37 | 0.9579 | 11/12 | 7.5 min | 46 | 43,034 (+53,502) | 23,991 | finished (stop) |
| ember r2 | 2 | 5.49 | 0.8718 | 2.44 | 0.9177 | 12/12 | 8.9 min | 56 | 47,645 (+68,579) | 38,310 | finished (stop) |
| ember r2 | 3 | 5.78 | 0.8497 | 0.96 | 0.9704 | 12/12 | 7.9 min | 57 | 53,130 (+62,142) | 38,592 | finished (stop) |
| **ember r2 mean** | 1-3 | **5.45** | **0.8664** | **1.59** | **0.9487** | **11.67/12** (35/36) | 8.1 min | 53.0 | 47,936 (+61,408) | | |
| opus (round 1) | 1 | 7.35 | 0.8017 | 2.37 | 0.8999 | 10/12 | 2.3 min | 6 | 16,804 | | |
| opus (round 1) | 2 | 7.32 | 0.7912 | 1.79 | 0.9198 | 11/12 | 2.3 min | 4 | 17,291 | | |
| opus (round 1) | 3 | 6.24 | 0.8320 | 2.10 | 0.9156 | 10/12 | 2.1 min | 4 | 15,698 | | |
| **opus mean** | 1-3 | **6.97** | **0.8083** | **2.09** | **0.9118** | **10.33/12** (31/36) | 2.2 min | 4.7 | 16,598 | | |

("Largest single response" = max of output + reasoning tokens in one model response; round 1's cut-off responses were exactly 32,000.)
Cost: Ember $0. Opus $1.55 total at Claude Code's list-price estimate (flat-rate plan).

Ember r2 feature failures: run 1 failed #9 (go-to-file filter: typing "dri" didn't filter or show more results). Runs 2 and 3 passed all 12.
Integrity scan: no raster files, `data:image` URIs or base64 blobs; no blocked render-time requests; no console errors. Every
r2 run again tried `pip install` (blocked) and decoded the PNG by hand with zlib.

## Did the cap matter?

Yes, in 2 of 3 runs. Runs 2 and 3 each had one response of ~38.3k tokens (38,310 and 38,592), which would have been cut off at
32,000 in round 1. Run 1 never went over 24k. So with the old cap, runs 2 and 3 would have hit the same wall as round-1 runs 1
and 2 (that's an inference; it wasn't rerun with the old cap).

## What surprised me

1. **The failure was the setting, not the model.** With the cap raised, the same free model went from 1 of 3 shipped to 3 of 3.
2. **Its round-2 pages are not as close as round 1's one lucky page.** Round 1 run 3 scored 3.55%; the round 2 pages are 5.09–5.78%.
   All four finished Ember pages: mean 4.98%. So "~2x closer than Opus" from round 1 was a one-run result; the round-2 gap is 5.45% vs 6.97%.
3. Ember's pixel and SSIM lead is small at coarse scale: at 1/8 scale its run 2 (2.44%) is worse than every Opus run (1.79–2.37%).
   Ember's mean is still better (1.59% vs 2.09%).
4. The price is time and tokens: ~8.1 min vs 2.2 min per run (3.7x), ~48k output + ~61k reasoning tokens vs ~16.6k.

## Round 2 caveats

- **The cap was raised for Ember only.** Opus was not rerun, because it never came near a cap (15.7–17.3k output tokens for a whole
  run). Claude Code 2.1.330 resolves its max output tokens from the model's capabilities and accepts `CLAUDE_CODE_MAX_OUTPUT_TOKENS`;
  I couldn't read the default for Opus 5.5 from the binary and didn't set it.
- Round 2 Ember ran alone, one run at a time; round 1 ran in pairs with Opus. Different time of day on a hosted free endpoint (it can
  change server-side).
- Still: different harnesses (OpenCode vs Claude Code), one target, n=3 per model. Ember's three runs differ by 0.7 points, Opus's by 1.1; the
  gap between means (1.5 points) is bigger than each model's spread, but this is 3 vs 3 on one page.
- Ember raised its cap only after round 1 looked bad. That's the order things happened in, and round 1 is still reported in full above.
- Round 1 is not replaced: Ember's round-1 means (all 3 / finished-only) remain in the tables above.

Raw logs for round 2 and the cap-check smoke: `data/counted-r2-runs.tar.gz`. Per-run renders: `shots/counted-r2/`.
