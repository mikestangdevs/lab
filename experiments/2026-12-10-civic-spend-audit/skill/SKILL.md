---
name: civic-spend-audit
description: Audit a public city/government spending CSV (p-card, checkbook, vendor payments) for statistical anomalies - threshold-cliff bunching and split purchases, captive single-cardholder/single-department vendors, weekend/holiday/round-dollar/burst patterns. Zero-dependency Python. Names of individuals are redacted by default. Use when the user runs /civic-spend-audit <path-or-url-to-csv> or asks to audit, screen, or look for anomalies in public spending data.
argument-hint: <path-or-url-to-csv> [--name "..."] [--source-url URL]
allowed-tools: Bash, Read
---

# civic-spend-audit

Input: `$ARGUMENTS` - a path or http(s) URL to a spending CSV (`.csv` or `.csv.gz`), optionally followed by analyzer flags such as `--name "..."` and `--source-url <url>`; pass those flags straight through.

## Hard rule: anomaly is not fraud

Everything this skill produces is a **statistical anomaly in public data**. It is never evidence of wrongdoing. Never say or imply that a person, department or vendor committed fraud, theft or misconduct. Use words like "pattern", "flag", "worth a closer look". Always list an ordinary explanation next to a flag (bulk orders, one person buying for a whole team, event weekends, prepaid accounts). Never un-redact individuals: leave `--redact-individuals` on and never try to recover or guess a name behind `staffer #N`.

## Privacy rules for how you work

- Never print raw data rows. No `head -n 5`, `cat`, `sed -n`, `grep` or pandas-style dumps of the CSV: its rows contain individual cardholder and approver names. To check columns, print only the header line (`head -1 file.csv`).
- Never search the CSV or the outputs for a person's name. Verify with counts and totals from the analyzer's JSON, not by looking people up.
- Refer to individuals only as the anonymous `staffer #N` labels the analyzer prints.

## Steps

1. Run the analyzer (it lives next to this file; `python3` stdlib only):

   ```bash
   python3 ~/.claude/skills/civic-spend-audit/scripts/audit_spend.py $ARGUMENTS \
     --html civic-audit-report.html --json civic-audit.json
   ```

   Columns (amount, vendor, department, cardholder, date, transaction id) are auto-detected. If it stops with "could not detect columns", read the CSV header and re-run with `--amount-col`, `--vendor-col`, `--date-col`, `--dept-col`, `--actor-col`, `--txn-col`. Pass `--name "<dataset name>"` and `--source-url <public dataset url>` when you know them. `--thresholds 1000,2500,5000,10000` changes the approval limits.

2. Read the terminal summary. Sanity-check before you report anything:
   - the purchase count and dollar total are plausible against the file (`wc -l`, JSON `summary`),
   - the date range makes sense (a few stragglers dated long before the main window are normal, and are excluded from baselines),
   - the threshold table's `typical` column is the ratio at non-threshold amounts. A cliff only counts when `excess` is clearly above 1x.

3. Report back in plain words, three short sections:
   - **Threshold cliffs and split purchases**: which limit (if any) shows bunching just under it, and the biggest same-buyer same-vendor clusters.
   - **Captive vendors**: how many qualifying vendors are paid by exactly one cardholder / one department, and the largest.
   - **Weekend, holiday, round-dollar, bursts**: counts and the biggest items, noting what a normal weekday looks like.
   End with: "These are statistical patterns in public data, not allegations. anomaly != fraud." and the path to `civic-audit-report.html` (a self-contained dark report that opens in any browser).

4. Do not add per-person commentary. Departments and public vendor names may be shown as entries in a table.

## Files

- `scripts/audit_spend.py` - the analyzer (`--help` for all flags; `--json -` prints JSON only).
- `scripts/test_audit_spend.py` - unit tests (`python3 -m unittest discover -s scripts`).
