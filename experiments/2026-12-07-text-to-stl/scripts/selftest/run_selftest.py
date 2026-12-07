import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from concurrent.futures import ProcessPoolExecutor
import grade
root = sys.argv[1]
exp = json.load(open(os.path.join(root, "expected.json")))
only = sys.argv[2:] if len(sys.argv) > 2 else None
def one(k):
    r = grade.grade(k.split("/")[0], os.path.join(root, k.replace("/", "__")))
    got = "FIT" if r.get("FIT") else r.get("fail_gate")
    return k, exp[k], got, r
ok = True
with ProcessPoolExecutor(4) as ex:
    for k, want, got, r in ex.map(one, [k for k in exp if not only or any(o in k for o in only)]):
        good = want == got; ok &= good
        print(f"{'PASS' if good else 'FAIL'}  {k:28s} want={want:4s} got={str(got):5s} {r.get('fail_text') or ''} "
              f"gaps={((r.get('fit_detail') or {}).get('gaps_mm'))} g6={((r.get('fit_detail') or {}).get('g6'))} t={r.get('grade_s')}s", flush=True)
        json.dump(r, open(os.path.join(root, k.replace('/', '__'), "grade.json"), "w"), indent=1, default=str)
print("SELFTEST", "ALL PASS" if ok else "FAILURES")
