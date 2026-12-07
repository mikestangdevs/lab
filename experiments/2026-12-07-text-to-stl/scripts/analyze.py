"""Collect ~/lab/runs-cad/*/*/*/result.json -> data/results.json + data/runs.csv + printed tables."""
import csv, json, math, pathlib, statistics, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from harness import ARMS
from specs import ORDER
RUNS = pathlib.Path.home() / "lab/runs-cad"
EXP = pathlib.Path(__file__).resolve().parent.parent
GATES = ["G1", "G2", "G3", "G4", "G5", "G6"]

def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - h) / d, 3), round((c + h) / d, 3))

def furthest(g):
    if g.get("FIT"): return 6
    fg = g.get("fail_gate")
    return GATES.index(fg) if fg in GATES else -1

def length_stop(rd):
    """steps that OpenCode ended with finish reason "length" (output cap hit). Claude Code logs no such field -> 0."""
    f = rd / "logs/stdout.jsonl"
    return f.read_text(errors="replace").count('"reason":"length"') if f.exists() else 0

def stats(R, k):
    v = [(r[k] or 0) for r in R]
    return dict(median=statistics.median(v), total=round(sum(v), 4), min=min(v), max=max(v)) if v else None

def load():
    rows = []
    for p in sorted(RUNS.glob("*/*/*/result.json")):
        r = json.loads(p.read_text()); g = r["grade"]; m = r["metrics"]
        rows.append(dict(arm=r["arm"], spec=r["spec"], rep=r["rep"], FIT=bool(g.get("FIT")), fail_gate=g.get("fail_gate"),
                         fail_text=g.get("fail_text"), wall_s=r["wall_s"], timed_out=r["timed_out"], exit_code=r["exit_code"],
                         calls=m.get("calls"), tool_calls=m.get("tool_calls"), input=m.get("input"), cache_read=m.get("cache_read"), output=m.get("output"),
                         reasoning=m.get("reasoning"), cost=m.get("list_cost_usd"), leak=",".join(r["leak"]["kinds"]),
                         infra_retry=bool(r.get("infra_retry")), files=",".join(r.get("files", [])),
                         stl_diff=g.get("agent_stl_volume_diff_pct"), extents=g.get("extents"),
                         gaps=(g.get("fit_detail") or {}).get("gaps_mm"), pose=(g.get("fit_detail") or {}).get("pose"),
                         C1=g.get("C1_wall_p1_mm"), C2=g.get("C2_overhang_pct"), C3=g.get("C3_stable"), C4=g.get("C4_pass"),
                         dir=str(p.parent), length_stop=length_stop(p.parent), has_stl="model.stl" in r.get("files", [])))
    return rows

if __name__ == "__main__":
    rows = load()
    out = {"n_runs": len(rows), "arms": {}}
    for a in ARMS:
        R = [r for r in rows if r["arm"] == a]
        k = sum(r["FIT"] for r in R); n = len(R)
        out["arms"][a] = dict(
            n=n, FIT=k, FIT_ci95=wilson(k, n),
            compiles=sum(r["fail_gate"] != "G1" for r in R),
            printable=sum(r["FIT"] or r["fail_gate"] not in ("G1", "G2", "G3") for r in R),
            compiles_but_no_fit=sum((not r["FIT"]) and r["fail_gate"] in ("G4", "G5", "G6") for r in R),
            fail_gates={gt: sum(r["fail_gate"] == gt for r in R) for gt in GATES + ["GRADER_ERROR"]},
            per_spec={s: [("FIT" if r["FIT"] else r["fail_gate"]) for r in sorted(R, key=lambda r: r["rep"]) if r["spec"] == s] for s in ORDER},
            median_wall_s=statistics.median([r["wall_s"] for r in R]) if R else None,
            timeouts=sum(r["timed_out"] for r in R),
            median_output_tokens=statistics.median([r["output"] or 0 for r in R]) if R else None,
            total_cost_usd=round(sum((r["cost"] or 0) for r in R), 3),
            leak_flags=sum(bool(r["leak"]) for r in R),
            agent_wrote_stl=sum(r["has_stl"] for r in R),
            runs_ended_by_output_cap=sum(r["length_stop"] > 0 for r in R),
            per_run={k: stats(R, k) for k in ("wall_s", "calls", "tool_calls", "input", "cache_read", "output", "reasoning", "cost")})
    (EXP / "data").mkdir(exist_ok=True)
    (EXP / "data/results.json").write_text(json.dumps(out, indent=1))
    with open(EXP / "data/runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[k for k in rows[0] if k != "dir"] if rows else ["arm"], extrasaction="ignore")
        w.writeheader(); [w.writerow(r) for r in rows]
    print(json.dumps(out, indent=1))
