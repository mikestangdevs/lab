# civic-spend-audit

![civic-spend-audit live demo](demo.gif)

Full recording: [demo.mp4](demo.mp4) (1920×1080, 22.4s, 30 fps, H.264, silent, real screen capture: real Claude Code in a real terminal, then the real report in real Chrome. the Claude wait is sped up 9x and labelled on screen.)

![Austin audit summary](summary-card.png)

**statistical anomalies in public data. anomaly ≠ fraud.** nothing here accuses a person, department or vendor of anything. every flag has ordinary explanations and is only a pattern worth a closer look. individual cardholders are redacted by default (`staffer #N`).

a claude code skill. `/civic-spend-audit <csv-path-or-url>` runs a zero-dependency python 3 script over any city/government spending CSV and flags three classic audit patterns, then writes a terminal summary, JSON, and a self-contained dark HTML report (no CDN, phone-readable).

## run on the real City of Austin p-card data

dataset: **City Purchasing Card Transactions**, `qtgj-aaqy`, https://data.austintexas.gov/d/qtgj-aaqy · **17,199 rows** (14,311 purchases after grouping lines by bank transaction id) · purchase dates 2026-08-13 → 2026-11-10 (main window 2026-09-28 → 2026-11-10) · **$8,305,482** gross / $8,176,727 net of credits. downloaded 2026-12-10, sha256 and details in [DATASET.md](DATASET.md). reports: [html](examples/austin-pcard-report.html) · [json](examples/austin-pcard-report.json).

| pattern | what it found | ordinary explanations |
|---|---|---|
| threshold cliffs (each limit: 0.9T–T vs T–1.1T) | $5,000: **33 under vs 15 over = 2.20x** (typical ratio at non-limit amounts: 1.09x). $1,000 / $2,500 / $10,000: no cliff (0.74x–0.78x of typical) | small counts (48 purchases total), 1 of 4 limits tested, no multiple-comparison correction. i did not look up the city's real p-card limits |
| split-purchase clusters (same buyer + same vendor ≤7 days, every charge under a limit, sum over it) | **221 clusters, $832,716** (154 distinct buyers). 105 are same-day ($348,059). by limit: 114 at $1k, 61 at $2.5k, 36 at $5k, 10 at $10k | hotel room blocks (the biggest is 15 hotel charges in one day), parts runs, multi-line invoices |
| captive vendors (≥$10k and ≥5 purchases) | **10 of 75** qualifying vendors are paid by exactly 1 cardholder, **20 of 75** by exactly 1 department. biggest: $269,618 over 65 purchases, 1 cardholder | a designated buyer for a recurring supplier or service |
| weekend / holiday / round-dollar / bursts | 1,250 weekend purchases (9.0%, $436,772). Columbus Day (a federal holiday): 439 purchases = 1.08x a normal weekday (the city works it). 182 of 2,973 purchases ≥$500 (6.1%, $571,600) are exact multiples of $100. busiest vendor-week: $285,675 at one hardware retailer, 4.6x its average week | event weekends, prepaid accounts, fiscal-year start |

an independent re-count (plain `csv` + `collections`, no shared code) matches the headline numbers: 14,311 purchases, $8,305,481.78 gross, 33 vs 15 around $5,000, 1,250 weekend purchases, 182 of 2,973 round-dollar, 439 on Columbus Day.

## install (one command)

```bash
git clone https://github.com/mikestangdevs/lab && sh lab/experiments/2026-12-10-civic-spend-audit/install.sh
```

copies `skill/` into `~/.claude/skills/civic-spend-audit/` (set `CLAUDE_HOME` to change the root). then in claude code:

```
/civic-spend-audit https://data.austintexas.gov/api/views/qtgj-aaqy/rows.csv?accessType=DOWNLOAD --name "City of Austin P-Card" --source-url https://data.austintexas.gov/d/qtgj-aaqy
```

or without claude: `python3 skill/scripts/audit_spend.py <csv-or-url> --html report.html` (`--json out.json`, `--thresholds 1000,2500,5000,10000`, `--no-redact-individuals` to opt out of redaction). columns are auto-detected (amount, vendor, department, cardholder, date, transaction id) and can be overridden with `--amount-col`, `--vendor-col`, `--dept-col`, `--actor-col`, `--date-col`, `--txn-col`. tests: `python3 -m unittest discover -s skill/scripts` (15 tests: all three detectors, column auto-detection, redaction never leaks a name).

## how it works

1. **threshold cliffs**: count purchases in [0.9T, T) vs [T, 1.1T] for T in $1k/$2.5k/$5k/$10k, and compare against the same ratio around non-limit amounts (0.6T, 0.7T, 0.8T, 1.25T, 1.4T, 1.6T) so a naturally decaying spend distribution does not look like a cliff. **split clusters**: same actor (department if no cardholder column) and same normalized vendor, within 7 days, each charge ≥25% of the limit and under it, sum at or over it.
2. **captive vendors**: vendors with ≥$10k and ≥5 purchases paid by exactly one cardholder (or one department).
3. **calendar and bursts**: weekend and federal-holiday share (holidays computed, with observed dates), exact multiples of $100 at ≥$500, and each vendor's busiest 7 days against its own average week over the weeks that actually carry volume.

lines that share a bank transaction id are one purchase (a card swipe can be allocated to several lines). card-descriptor noise (store numbers, reference codes) is stripped so one merchant is one row.

## the demo

one take, nothing synthetic: xfce4-terminal in Xvfb → Claude Code 2.1.345 (Opus 5.5, high effort) on a Spark → `/civic-spend-audit austin-pcard.csv ...`. claude ran the analyzer, sanity-checked the JSON and wrote the summary (its words, not scripted; [pane log](logs/claude-code-session-pane.txt)). then the html report claude generated, opened in real Chrome with real clicks. the skill tells claude to never print raw CSV rows, because the rows contain cardholder names. `scripts/video/check_names.py` confirmed no cardholder or approver name from the CSV appears in the recorded terminal text or the report. how it was shot: [scripts/video](scripts/video).

## caveats

- the file holds about 6 weeks of purchases (main window 2026-09-28 → 2026-11-10), 14,311 purchases. small samples, so the $5,000 cliff (33 vs 15) is a hint, not a finding.
- a flag is a heuristic. the split-cluster rule is deliberately broad (221 hits) and most hits will have a boring story. the ranking is by dollars, not by suspicion.
- vendor names are bank descriptors (e.g. truncated at ~22 chars), so some merchants are split or merged imperfectly. national chains are collapsed by prefix (`AMAZON`, `HOME DEPOT`, ...).
- captive-vendor analysis says nothing about whether a purchase was proper.
- federal holidays are generic: the city works Columbus Day, which is why the script reports each holiday against a normal weekday.
- the summary text in the video is claude's own wording and varies per run; the numbers come from the script.
- earlier takes were thrown away. in the first one claude printed raw CSV rows (which include cardholder names) while checking the file, so the skill now forbids printing rows or searching for names. the footage here is the final take.
- an unrelated `claude` usage note ("used 79% of weekly limit") is visible in some terminal frames.
