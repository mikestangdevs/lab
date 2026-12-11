# results: civic-spend-audit on City of Austin p-card data

anomaly ≠ fraud. every row is a statistical pattern in public data.

## the run

- dataset `qtgj-aaqy` City Purchasing Card Transactions, 17,199 rows → 14,311 purchases, $8,305,481.78 gross, $8,176,726.69 net. see [DATASET.md](DATASET.md).
- skill + analyzer: `skill/`, python 3.12 on the Spark. Claude Code 2.1.345 (Opus 5.5 high). the claude run took 28s on camera ("Brewed for 28s") and the numbers it reported match the analyzer JSON.
- analyzer runtime: <1s on the full file.

## numbers (from [examples/austin-pcard-report.json](examples/austin-pcard-report.json))

| limit | $0.9T–T | T–1.1T | ratio | typical ratio | excess | exactly T |
|---|---|---|---|---|---|---|
| $1,000 | 151 | 179 | 0.84x | 1.08x | 0.78x | 27 |
| $2,500 | 102 | 116 | 0.88x | 1.19x | 0.74x | 9 |
| $5,000 | 33 | 15 | 2.20x | 1.09x | 2.02x | 3 |
| $10,000 | 11 | 10 | 1.10x | 1.47x | 0.75x | 2 |

- split clusters: 221, $832,715.60, 154 buyers, 105 same-day ($348,059.41). by limit crossed: $1k 114, $2.5k 61, $5k 36, $10k 10.
- captive vendors: 75 qualify (≥$10k, ≥5 purchases, $5,183,128 combined). 10 single-cardholder, 20 single-department. largest single-cardholder: $269,618.29 over 65 purchases (Austin Water). next: $71,322 / 10, $69,572.50 / 5, $69,125 / 6, $51,600 / 6.
- weekend: 1,250 purchases (9.0% of purchases, 5.3% of dollars, $436,772). holiday: Columbus Day 2026-10-12, 439 purchases, $426,105, 1.08x a normal weekday (406 per weekday in the main window). round-dollar: 182 of 2,973 purchases ≥$500 (6.1%, $571,600); the biggest vendor is one hardware retailer: $198,500 over 3 round purchases (two $99,000 charges on 2026-09-29, 35% of all round-dollar dollars).
- bursts (busiest 7 days vs the vendor's average week): $285,675 hardware retailer (122 purchases, 4.6x), $125,969 pipe/supply (5.1x), $110,008 telecom (6.8x), $98,651 pipe/supply (4.5x).

## what surprised

- only 1 of 4 approval limits shows a cliff, and it is the $5,000 one. the other three sit below their typical ratio.
- three charges on 2026-09-29 (2 × $99,000 + $56,313 = $254,313, all Parks & Recreation at one hardware retailer) are 89% of the biggest vendor-week "burst", and the $99,000 pair is 35% of the round-dollar dollars. a handful of rows explains two separate flags, which is how it usually goes with flags.
- a "federal holiday" flag on Columbus Day is noise here: the city works it. the baseline-vs-weekday column is there for this.

## honest caveats

see the README. short version: small sample (6 weeks), heuristics not tests, 1 of 4 limits flagged with no multiple-comparison correction, i did not verify the city's actual p-card limits or any underlying invoice. nothing here says any purchase was improper.

## files

[README.md](README.md) · [DATASET.md](DATASET.md) · [skill/](skill/) · [demo.mp4](demo.mp4) · [summary-card.png](summary-card.png) · [logs/](logs/) · [scripts/](scripts/)
