"""fail if any real cardholder/approver name string from the CSV appears in the captured terminal text or report files."""
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1])))
names = {r["Cardholder Name"].strip() for r in rows} | {r["Transaction Approver"].strip() for r in rows}
names = {n for n in names if len(n) > 5}
bad = 0
for f in sys.argv[2:]:
    t = open(f, errors="replace").read()
    hits = sorted(n for n in names if n in t)
    print(f, "name hits:", hits[:10] if hits else 0)
    bad += bool(hits)
sys.exit(1 if bad else 0)
