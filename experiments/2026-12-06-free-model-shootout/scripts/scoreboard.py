"""Print a compact terminal scoreboard from runs/grades.json (pilots excluded)."""
import json
import statistics

from common import RUNS

rows = [r for r in json.loads((RUNS / "grades.json").read_text()) if r["n"] != 0]
print(f"{'arm':<10}{'harness':<13}{'passed':>8}{'pass %':>9}{'median s':>10}{'wrong':>7}{'t/o':>5}{'429':>5}{'crash':>7}")
for arm in ["tinsel", "deepseek", "opus"]:
    rs = [r for r in rows if r["arm"] == arm]
    p = sum(r["passed"] for r in rs)
    oc = lambda o: sum(r["outcome"] == o for r in rs)
    print(f"{arm:<10}{rs[0]['harness']:<13}{p:>5}/{len(rs):<2}{100*p/len(rs):>8.1f}%{statistics.median(r['wall_s'] for r in rs):>10.1f}"
          f"{oc('wrong'):>7}{oc('timeout'):>5}{oc('rate_limit'):>5}{oc('crash'):>7}")
