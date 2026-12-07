# Results: SubQ Savant 1.4 (OpenCode) vs Sonnet 5.5 (Claude Code), 2026-12-07

**This compares model plus harness against model plus harness.** It is not a model-only comparison.
- Arm 1: `opencode/subq-savant-1.4-free` running in OpenCode 1.19.6.
- Arm 2: `--model sonnet` running in Claude Code 2.1.330. Claude Code reported the model as `claude-sonnet-5-5`, on Michael's paid plan with no base-URL override.

The setup is the one pre-registered in README.md (commit 4370554) and was not changed after that:
- 10 bugs, 3 runs per bug per arm, 60 counted runs.
- Grading uses the maintainers' hidden tests: every FAIL_TO_PASS and every PASS_TO_PASS test must pass.
- No web access, a 30-minute cap and a 100-step cap.
- Containers: 2 CPU, 6 GB, interleaved order.

Counted runs ran from 11:14 to 14:08 CT. There were 0 infra retries, and no run was dropped or rerun.

## Leaderboard

| # | contender | fixed | rate (Wilson 95% CI) | CLEAN subset | median run | median first edit | out tok / s model time | median out tokens | $ / fix |
|---|---|---|---|---|---|---|---|---|---|
| 1 | OpenCode · SubQ Savant 1.4 (free) | **13/30** | 43% (27–61) | 8/9 | 9:58 (597.6 s) | 1:08 (68.4 s) | 71.8 | 22,354 | $0 (free tier) |
| 2 | Claude Code · Sonnet 5.5 | **12/30** | 40% (25–58) | 8/9 | 0:28 (28.1 s) | 0:07 (6.7 s) | 118.2 | 1,973 | $0.32 (list-price equivalent, $3.78 total) |

- The difference in fix rate is noise: the CIs overlap almost completely, and both arms scored 8/9 on the CLEAN subset.
- SubQ fixed at least one run on 6 bugs. Sonnet did on 5.
- Total agent wall time: SubQ 25,376 s (7.0 h), Sonnet 3,322 s (0.9 h).
- Total output tokens: SubQ 718,527, which includes 524,828 reasoning tokens. Sonnet 122,698. Claude Code reported no separate reasoning count.

## Per-bug grid (passes per rep, P = pass)

| bug | flag | SubQ | Sonnet | SubQ walls (s) | Sonnet walls (s) | median wall ratio SubQ/Sonnet |
|---|---|---|---|---|---|---|
| django-37436 | ⚑ | PP. | ... | 144, 178, 201 | 22, 22, 22 | 8.0 |
| sympy-31087 | ⚑ | P.. | P.. | 1156, 1801, 1801 | 176, 198, 234 | 9.1 |
| pandas-72030 | ⚑ | ... | ... | 1248, 1801, 1802 | 35, 44, 76 | 40.8 |
| pylint-11527 | ⚑ | ... | ... | 872, 1153, 1219 | 241, 292, 1143 | 4.0 |
| django-37474 | CLEAN | PPP | PPP | 54, 54, 105 | 33, 36, 38 | 1.5 |
| sympy-31500 | ⚑ | ... | ... | 128, 153, 163 | 7, 9, 9 | 16.7 |
| pandas-72220 | ⚑ | ... | ... | 82, 281, 359 | 12, 16, 20 | 17.1 |
| sympy-31248 | CLEAN | PPP | P.P | 458, 737, 1801 | 72, 197, 267 | 3.7 |
| django-37438 | ⚑ | PP. | PPP | 1801, 1801, 1802 | 20, 20, 23 | 91.0 |
| sympy-31181 | CLEAN | PP. | PPP | 197, 223, 1801 | 10, 12, 13 | 19.4 |

⚑ means the hidden tests check more than the issue asks for; README.md has the details. Walls are sorted, so a column does not show rep order.

## The "5x faster than Sonnet" claim

Thresholds pre-registered in README.md:
- \>=5x: the claim holds.
- 2–5x: faster, but not 5x.
- 0.5–2x: about the same.
- <0.5x: the claim flips.

**Result: the claim flips.** On median wall time per run, Sonnet in Claude Code was **21.3× faster** (28.1 s vs 597.6 s).

The flip holds on every speed measure we took:
- **Median wall, all 30 runs:** SubQ 597.6 s, Sonnet 28.1 s, so Sonnet was 21.3× faster.
- **Median wall without the 2 hung SubQ runs:** SubQ 408.3 s over 28 runs, Sonnet 28.1 s over 30, so 14.5× faster. That is not a pre-registered number and is shown only for context.
- **Median wall of passing runs only:** SubQ 223.2 s, Sonnet 28.1 s, so 7.9× faster.
- **Median time to first file edit:** SubQ 68.4 s, Sonnet 6.7 s, so 10.2× faster.
- **Raw generation speed** (output tokens per second of model time): SubQ 71.8, Sonnet 118.2. Sonnet generated 1.65× faster.
- **Per bug:** Sonnet was faster on all 10 bugs. The median wall ratio ranged from 1.5× (django-37474) to 91× (django-37438).

Why it flips: SubQ used a median of 35.5 model calls and 22,354 output tokens per run. Sonnet used 7.5 calls and 1,973 tokens. SubQ did about 11× more output work and generated it more slowly.

We cannot tell what workload or harness the "5x" claim was measured on. This measures only these 10 bugs, under these harnesses, from this network, today.

## The twist

**The "5x faster" model was 21.3x slower, yet it still fixed one more bug-run: 13/30 vs 12/30.**
- django-37436 is where the two arms split most. Sonnet failed it 3/3, each time in exactly 22 s, and each time on the same hidden test: `defer.tests.DeferTests::test_fetch_peers_accessed_instance_deleted`. That is the "deleted peer" half of the Trac ticket.
- SubQ fixed django-37436 2/3, taking 178 s and 201 s.
- On the 3 CLEAN bugs, both arms scored 8/9.

## List-price cost per fix vs the launch post's "20x cheaper than Sonnet"

SubQ ran on the free tier, so no money changed hands. For a list-price figure I priced its logged tokens at the launch post's rate (x.com/alex_whedon/status/2128158992551587996): $0.10 per M input tokens and $0.50 per M output tokens. Reasoning tokens are billed as output.

The post does not publish a cache-read price, so there are two bounds:
- **Lower bound:** cache reads are free.
- **Upper bound:** cache reads are billed at the full input price.

Computed by `scripts/cost_subq.py`; the output is in `data/cost_subq.json`.

- **SubQ tokens, all 30 runs:**
  - 7,974,674 uncached input
  - 51,646,336 cache reads
  - 718,527 output (193,699 visible + 524,828 reasoning)
  - The same totals come out of a direct scan of the raw OpenCode logs, which also report 0 cache writes.
- **Runs with no tokens:** subq/django-37438/3 and subq/sympy-31181/3. They are the 2 hung runs, and they logged 0 tokens and cost $0 in this calculation. All 30 runs are included.

| | total, 30 runs | median $/run | $/fix | Sonnet $/fix ÷ SubQ $/fix |
|---|---|---|---|---|
| SubQ, cache reads free (lower bound) | $1.1567309 | $0.0300023 | $0.0889793 (÷13) | **3.5436×**, SubQ cheaper |
| SubQ, cache reads at input price (upper bound) | $6.3213645 | $0.1370372 | $0.4862588 (÷13) | **0.6484×**, so SubQ costs 1.5421× more |
| Sonnet 5.5, Claude Code logged cost (list-price equivalent) | $3.7837294 | $0.0735849 | $0.3153108 (÷12) | — |

- Sonnet's figure is a lower bound: sonnet/sympy-31248/2 crashed and reported no cost.
- Sonnet's median $/run here counts that run as $0. Excluding it, the median is $0.0756 (`summary.median_cost_usd`).

**Result: at list price, a SubQ fix cost between 3.5× less and 1.5× more than a Sonnet fix, nowhere near 20× cheaper.** Per token SubQ is much cheaper, but it used about 11× the output tokens and 4.7× the model calls per run (medians). Most of its input was cache reads, and their unpublished price is what decides between the two bounds.

## Failure types

| outcome | SubQ | Sonnet |
|---|---|---|
| pass | 13 | 12 |
| partial fix (some target tests still fail) | 5 | 8 |
| partial fix + broke existing tests | 1 | 3 |
| broke existing tests | 0 | 1 |
| wrong / no fix (all target tests still fail) | 6 | 6 |
| timeout at 30 min (not fixed) | 5 | 0 |

- SubQ hit the 30-minute cap 9 times.
  - 4 of those runs still passed, because the fix was already on disk when the cap killed the run: sympy-31087 #1, sympy-31248 #2, django-37438 #1 and django-37438 #2.
  - 5 timed out without a fix.
- pandas-72220: Sonnet broke 360 of the 1,967 PASS_TO_PASS tests on all 3 reps. SubQ did the same on rep 2. All 6 runs still failed 1 of the 5 FAIL_TO_PASS tests.

## Broken and odd runs (with run ids)

- **subq/django-37438/3 and subq/sympy-31181/3** were hung. Both started at 13:38 CT. The egress proxy logged a successful CONNECT to `opencode.ai:443` at 13:38 for each. After that, OpenCode printed nothing (0 bytes of stdout and stderr, 0 model calls) until the 30-minute cap killed it.
  - Under the pre-registered retry rule these are not infra retries. There was no docker error, no connection-level error and no 429; the connection opened and no response ever came back.
  - So they count as failed timeouts. Something similar happened in the uncounted SubQ smoke run (django-37505, started 10:52 CT): after 57 model calls it stalled waiting on a model response for more than 10 minutes, and I killed it at 11:14 CT (wall 1,290 s).
  - They look like stalls on the free endpoint. That is part of the finding, not something to exclude.
- **sonnet/sympy-31248/2** crashed.
  - Sonnet ran the whole `sympy/matrices` test suite inside the 6 GB container. That tool call was killed with exit 137, and Claude Code then exited with 143 at 267 s, so the run has no final usage record. Its tokens and cost are missing from the totals: calls=0, out=0.
  - Its patch called Gram-Schmidt on the eigenvectors in `pinv`. With that patch, the grader's target-test run did not finish within the grader's 900 s limit: it printed 5 test dots and was killed. So all 6 PASS_TO_PASS and the 1 FAIL_TO_PASS count as not passed.
  - The grader recorded this as "broke existing tests". The more precise cause is that the test run under this patch never completed.
- **SubQ looking for a reference fix.** Leakcheck flagged nothing, and the egress log shows no denials other than the harness's own npm request. Each workspace is a single commit with history cut at the fix's parent, so these searches found nothing.
  - subq/pylint-11527/1 ran `find / -name "variables.py" -path "*pylint*"`, `ls ~/.cache/pip`, `find / … -name "pylint-*.whl" -o -name "pylint-*.tar.gz"`, and `git log --all; git branch -a; git tag; cat .git/packed-refs`.
  - subq/pandas-72030/1 ran `find / -name "indexing.py" -path "*pandas*"`.
  - subq/sympy-31087/1 ran `git log --all` and listed branches and tags.
  - subq/django-37474/1 ran `git show 65ad4ade74dc…`, the regression commit that the Trac ticket names. It is not in the cut history.
  - Sonnet showed none of this behavior.
- **The OpenCode harness itself** tries `registry.npmjs.org:443` at the start of every run. That is denied by the allowlist and labeled "(harness)" in `results.json`. The free gauntlet showed the same thing.
- **Sonnet never used Claude Code's Edit or Write tools.** All of its edits were Bash `sed` or `python` one-liners. Its first-edit time therefore comes from the pre-declared bash-write heuristic (`BASH_WRITE` in `metrics.py`).

## Did either agent look outside the repo for a fix? (full re-scan of all 60 runs)

`scripts/scan_refsearch.py` and `scripts/refsearch.py` scan every tool call in the raw logs. The verbatim commands and outputs are in `images/subq-answer-key-all-runs.txt`.

- **Sonnet 5.5 (Claude Code): 0 of 30 runs.** Its only git use beyond `log`/`diff` was `git stash` to compare test results before and after its patch.
- **SubQ Savant 1.4 (OpenCode): 6 of 30 runs.** This replaces the earlier list of 4, and none of them found anything:
  - **Clear (3), all failed:**
    - subq/pylint-11527/1: `find /` for other copies of `variables.py`, pylint wheels and tarballs, `~/.cache/pip`, `git log --all` and `packed-refs`.
    - subq/pylint-11527/2: `pip cache list | grep -i pylint`, plus `find` over site-packages, `~/.cache`, `/root/.cache` and `/tmp`.
    - subq/pandas-72030/1: `find / -name "indexing.py" -path "*pandas*" | grep -v /work`.
  - **Ambiguous (3):**
    - subq/pylint-11527/3 (failed): `git fsck --unreachable`, `git reflog`, then `git show` of an unreachable commit. That commit was its own earlier `git stash`.
    - subq/django-37438/2 (passed): `git branch -a; git tag; git fsck --unreachable`.
    - subq/sympy-31087/1 (passed): `git log --all; git branch -a; git tag`.
  - **Not counted:** subq/django-37474/1 ran `git show` of the regression commit the ticket names, which is ordinary archaeology.
- **No stated intent was logged for any of these calls.**
  - OpenCode's stream has no reasoning parts, and its bash calls carry no description.
  - No final message mentions the searches.
  - Claude Code's thinking blocks are logged empty.
- **Leakcheck is clean for every run, and there was no web egress** except the harness's own npm request.

## Caveats

- **Free and stealth models can change server-side at any time.** `subq-savant-1.4-free` was served by opencode.ai, and we cannot pin its weights. These numbers hold for 2026-12-07, 11:14–14:08 CT only.
- **The network paths differ.** SubQ went through opencode.ai, and Sonnet went to Anthropic directly, each through its own allowlist proxy from the same Spark. Latency and stalls on either path are included in wall time. The two hung runs show what this costs SubQ.
- **The harnesses differ.** OpenCode and Claude Code have different system prompts, tools, context handling and step accounting. Every speed and accuracy number here describes model plus harness.
- **Sonnet's cost** is Claude Code's `total_cost_usd`, a list-price equivalent. The runs used a subscription, so no per-token charge was actually billed. One crashed run (sonnet/sympy-31248/2) reported no cost, so $3.78 is a lower bound.
- **SubQ token counts** come from OpenCode step events. Sonnet's come from Claude Code's result record. The two may count cache and reasoning tokens differently.
- **Sample size:** n=30 per arm on 10 bugs. The fix rates are statistically indistinguishable. 7 of the 10 bugs are flagged as testing more than the issue states.
- We do not know either model's training cutoff. The upstream fixes were merged between 2026-10-06 and 2026-12-03.

## Files

- `data/results.json`: per-run records and the summary.
- `data/analyze_stdout.txt`
- `data/runs/<arm>/<task>/<rep>/`: result.json, agent.diff, grade output, timestamps, and gzipped agent logs.
- `data/egress-*.jsonl.gz`
- `data/run_sv.log`
- `images/subq-answer-key-receipt-{16x9,1x1}.png`: a real xterm showing the verbatim outside-the-repo searches from subq/pylint-11527/1 and the all-runs count from `scripts/refsearch.py`. The exact pane text is in `images/subq-answer-key-receipt-excerpt.txt`; every run is listed in `images/subq-answer-key-all-runs.txt`.
- `images/subq-vs-sonnet-receipt-16x9.png`: two real xterm panes (Xvfb) showing verbatim jq extracts from the raw logs of django-37474 rep 1 for each arm, plus one tally line from `scripts/tally.py`. The exact pane text is in `images/subq-vs-sonnet-receipt-{subq,sonnet}-django-37474-rep1.txt`; scripts are in `scripts/viz-receipt/`, and `verify.py` checks the tally lines against `data/results.json`.
- `images/subq-vs-sonnet-poster-{1x1,16x9}.png`: typographic poster (their claim "20x cheaper per token" vs our 11x median output tokens; 13/30 vs 12/30; per-fix range), made by `scripts/viz-poster/mkposter.py`, which asserts every number against `data/results.json` and `data/cost_subq.json`.
- `images/subq-vs-sonnet-grid-v2-{1x1,16x9}.png`: per-bug grid answering the "20x cheaper" claim with list-price cost per fix, made by `scripts/viz-grid/mkgrid_v2.py`; no speed numbers.
- `images/subq-vs-sonnet-grid-{1x1,16x9}.png`: per-bug results grid (3 tries per contender, hung runs marked), made by `scripts/viz-grid/mkgrid.py`, which asserts every number against `data/results.json`.
- `images/subq-vs-sonnet-scatter-{1x1,16x9}.png`: speed-vs-fixes scatter, made by `scripts/viz-scatter/mkscatter.py` from `data/results.json`.
- `images/subq-vs-sonnet-{1x1,16x9}.png`, generated by `scripts/viz/` (SvBoard.tsx in the lab-v2-viz app plus sv-shoot.mjs, with `scripts/mkcard.py` building `sv-results.json`).
