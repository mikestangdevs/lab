"""Turn runs/grades.json into results tables (markdown) and results.json for charts.

Pilot runs (n == 0) are excluded. Nothing is rounded before it's computed;
display rounding happens only in the printed strings.
"""
import json
import statistics
import sys

from common import EXP, RUNS, TASK_IDS

ARM_ORDER = ["tinsel", "deepseek", "opus"]
LABELS = {
    "tinsel": "Tinsel Alpha (free) · OpenCode",
    "deepseek": "DeepSeek V4.1 Flash · OpenCode",
    "opus": "Claude Opus · Claude Code",
}
OUTCOMES = ["pass", "wrong", "timeout", "rate_limit", "crash"]


def main():
    rows = [r for r in json.loads((RUNS / "grades.json").read_text()) if r["n"] != 0]
    out = {"tasks": TASK_IDS, "arms": []}
    md = []
    md.append("| arm | passes | pass % | median wall (s) | total wall (s) | median steps | median tool calls | median tokens in (incl. cache) | median tokens out | wrong | timeout | rate limit | crash |")
    md.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    per_task_md = ["| task | " + " | ".join(ARM_ORDER) + " |", "|---|" + "---|" * len(ARM_ORDER)]
    per_task = {}
    for arm in ARM_ORDER:
        rs = sorted([r for r in rows if r["arm"] == arm], key=lambda r: (r["n"], r["task"]))
        if not rs:
            continue
        total = len(rs)
        passes = sum(r["passed"] for r in rs)
        walls = [r["wall_s"] for r in rs]
        steps = [r["steps"] for r in rs]
        tools = [r["tool_calls"] for r in rs]
        tin = [r["input_tokens"] + r.get("cache_read_tokens", 0) + r.get("cache_write_tokens", 0) for r in rs]
        tout = [r["output_tokens"] + r.get("reasoning_tokens", 0) for r in rs]
        oc = {o: sum(r["outcome"] == o for r in rs) for o in OUTCOMES}
        pt = {t: sum(r["passed"] for r in rs if r["task"] == t) for t in TASK_IDS}
        pt_n = {t: sum(1 for r in rs if r["task"] == t) for t in TASK_IDS}
        per_task[arm] = (pt, pt_n)
        model_ids = sorted({str(r.get("model")) for r in rs})
        a = {
            "id": arm, "label": LABELS[arm], "harness": rs[0]["harness"], "model_ids": model_ids,
            "total": total, "passes": passes, "pass_rate": passes / total,
            "median_wall_s": statistics.median(walls), "total_wall_s": sum(walls),
            "median_steps": statistics.median(steps), "median_tool_calls": statistics.median(tools),
            "median_tokens_in": statistics.median(tin), "median_tokens_out": statistics.median(tout),
            "total_tokens_in": sum(tin), "total_tokens_out": sum(tout),
            "outcomes": oc, "per_task": pt, "per_task_n": pt_n,
            "first_start_ct": min(r["start_ct"] for r in rs), "last_end_ct": max(r["end_ct"] for r in rs),
            "runs": [{"task": r["task"], "n": r["n"], "outcome": r["outcome"], "wall_s": r["wall_s"],
                      "steps": r["steps"], "hidden": r["hidden"], "not_passed": r["not_passed"][:6]} for r in rs],
        }
        out["arms"].append(a)
        md.append(f"| {LABELS[arm]} | {passes}/{total} | {100*passes/total:.1f}% | {a['median_wall_s']:.1f} | {a['total_wall_s']:.1f} | "
                  f"{a['median_steps']:g} | {a['median_tool_calls']:g} | {a['median_tokens_in']:,.0f} | {a['median_tokens_out']:,.0f} | "
                  f"{oc['wrong']} | {oc['timeout']} | {oc['rate_limit']} | {oc['crash']} |")
    for t in TASK_IDS:
        per_task_md.append(f"| {t} | " + " | ".join(f"{per_task[a][0][t]}/{per_task[a][1][t]}" for a in ARM_ORDER if a in per_task) + " |")
    (RUNS / "results.json").write_text(json.dumps(out, indent=2) + "\n")
    print("\n".join(md))
    print()
    print("\n".join(per_task_md))
    print()
    print("Failed runs (arm, task, run, outcome, hidden passed/total, wall s, first failing tests):")
    for r in sorted(rows, key=lambda r: (ARM_ORDER.index(r["arm"]), r["task"], r["n"])):
        if not r["passed"]:
            h = r["hidden"]
            print(f"- {r['arm']} {r['task']} #{r['n']}: {r['outcome']}, hidden {h['passed']}/{sum(h.values())}, "
                  f"wall {r['wall_s']:.1f}, failing: {', '.join(x.split('::')[-1] for x in r['not_passed'][:4]) or '-'}"
                  + (f", errors: {r['errors'][0][:160]}" if r.get('errors') else ""))


if __name__ == "__main__":
    main()
