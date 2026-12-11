# dataset

| | |
|---|---|
| name | City Purchasing Card Transactions (City of Austin, Financial Services Department) |
| dataset id | `qtgj-aaqy` |
| page | https://data.austintexas.gov/d/qtgj-aaqy |
| csv | https://data.austintexas.gov/api/views/qtgj-aaqy/rows.csv?accessType=DOWNLOAD |
| downloaded | 2026-12-10 19:01 CST (2026-12-11 01:01 UTC) |
| rows (line items) | 17,199 (the Socrata API `count(*)` agrees) |
| sha256 | `206fe586785e756398b479e2a020842bc9a2df73706b9639f630922008ac0593` |
| purchase dates | 2026-08-13 → 2026-11-10 (19 purchases are early stragglers, the main window is 2026-09-28 → 2026-11-10) |
| purchases (line items grouped by bank transaction id) | 14,311 (13,871 positive, 440 net credits) |
| total dollars | $8,176,726.69 net of credits; $8,305,481.78 gross (positive purchases only, what the audit analyzes) |

the file in this repo is `data/austin-pcard-qtgj-aaqy.csv.gz` (the unmodified CSV, gzipped). the publisher says the data updates on the 11th of each month and that some Austin Energy transactions are excluded under Texas Government Code 552.133. the CSV has cardholder and approver names; the audit never prints them.

re-run: `python3 skill/scripts/audit_spend.py data/austin-pcard-qtgj-aaqy.csv.gz --name "City of Austin P-Card" --source-url https://data.austintexas.gov/d/qtgj-aaqy --html report.html --json report.json`. a later download will have different rows.
