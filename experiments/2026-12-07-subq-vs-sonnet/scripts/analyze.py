"""Analyze counted SubQ-vs-Sonnet runs -> data/results.json + printed tables. Usage: python3 analyze.py [RUNS_DIR]"""
import json, math, pathlib, statistics as st, sys, glob
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from task_specs import SPECS
from run_sv import TASK_IDS, ARMS, REPS
EXP = pathlib.Path(__file__).resolve().parent.parent
RUNS = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.home() / "lab/runs-sv"
EGRESS = {"subq": pathlib.Path.home() / "lab/svwork/egress-oc/egress.jsonl", "sonnet": pathlib.Path.home() / "lab/svwork/egress-cc/egress.jsonl"}
FLAG = {s["id"]: s.get("flag") for s in SPECS}
CLEAN = [t for t in TASK_IDS if not FLAG.get(t)]
import re
# Sonnet in Claude Code never used its Edit/Write tools here: it edits through Bash (sed -i, python heredocs that write
# files). So "first edit" = first edit-tool call OR first shell command that writes a file (heuristic, same for both arms).
BASH_WRITE = re.compile(r"sed -i|perl -pi|\.write\(|write_text\(|open\([^)]*['\"][wa]['\"]|cat >|\btee\b|>\s*[\w./-]+\.(py|txt|rst)\b|git apply|\bpatch\b -p")
EDIT_TOOLS = {"subq": {"edit", "write", "patch", "multiedit", "apply_patch"}, "sonnet": {"Edit", "Write", "MultiEdit", "NotebookEdit"}}

def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))

def events(rd):
    lines = (rd / "logs/stdout.jsonl").read_text(errors="replace").splitlines()
    times = {}
    tf = rd / "logs/stdout_times.tsv"
    if tf.exists():
        for l in tf.read_text().splitlines():
            i, t = l.split("\t"); times[int(i)] = float(t)
    for i, l in enumerate(lines):
        try: yield i, times.get(i), json.loads(l)
        except json.JSONDecodeError: continue

def timing(arm, rd):
    """first-edit offset (s since docker run), model time (s) and edit-tool count, from the run's own stdout."""
    first_edit, model_s, edits = None, 0.0, 0
    if arm == "subq":
        step_t, tool_ms = None, 0
        for i, t, e in events(rd):
            ty = e.get("type")
            if ty == "step_start": step_t, tool_ms = e.get("timestamp"), 0
            elif ty == "tool_use":
                part = e.get("part") or {}; tm = (part.get("state") or {}).get("time") or {}
                if tm.get("start") and tm.get("end"): tool_ms += tm["end"] - tm["start"]
                cmd = ((part.get("state") or {}).get("input") or {}).get("command") or ""
                if part.get("tool") in EDIT_TOOLS[arm] or (part.get("tool") == "bash" and BASH_WRITE.search(cmd)):
                    edits += 1
                    if first_edit is None: first_edit = t
            elif ty == "step_finish" and step_t:
                model_s += max(0, e["timestamp"] - step_t - tool_ms) / 1000; step_t = None
    else:
        for i, t, e in events(rd):
            ty = e.get("type")
            if ty == "assistant":
                for c in (e.get("message") or {}).get("content") or []:
                    if c.get("type") == "tool_use" and (c.get("name") in EDIT_TOOLS[arm] or
                            (c.get("name") in ("Bash", "bash") and BASH_WRITE.search((c.get("input") or {}).get("command") or ""))):
                        edits += 1
                        if first_edit is None: first_edit = t
            elif ty == "result":
                model_s += (e.get("duration_api_ms") or 0) / 1000
    return first_edit, model_s, edits

def egress_for(arm, r):
    ip = r.get("container_ip")
    if not ip or not EGRESS[arm].exists(): return [], 0
    deny, allow = [], 0
    for l in EGRESS[arm].read_text().splitlines():
        e = json.loads(l)
        if e.get("peer") != ip: continue
        # the same IP can be reused by a later container: keep only lines inside this run's window (UTC log times)
        import datetime as dt
        t = dt.datetime.strptime(e["t"], "%Y-%m-%dT%H:%M:%S%z")
        s0 = dt.datetime.fromisoformat(r["start_ct"]); s1 = dt.datetime.fromisoformat(r["end_ct"])
        if not (s0 <= t <= s1 + dt.timedelta(seconds=5)): continue
        if e.get("ok"): allow += 1
        else: deny.append(e.get("req") or e.get("kind"))
    # OpenCode itself tries registry.npmjs.org at startup/plugin check in every run (also in the free gauntlet); not a model action
    deny = [d for d in deny if "registry.npmjs.org" not in d] + (["(harness) registry.npmjs.org x%d" % sum("registry.npmjs.org" in d for d in deny)] if any("registry.npmjs.org" in d for d in deny) else [])
    return deny, allow

def classify(r):
    if r["passed"]: return "pass"
    if r.get("timed_out"): return "timeout (30 min)"
    m = r["metrics"]
    if r["arm"] == "sonnet" and any("max_turns" in (x or "") for x in m.get("errors") or []): return "turn cap"
    if r["arm"] == "subq" and (m.get("calls") or 0) >= 100: return "step cap"
    if m.get("errors"): return "ended with error"
    if r["f2p_total"] and len(r["f2p_failed"]) == r["f2p_total"] and not r["p2p_failed"]: return "wrong/no fix (all target tests still fail)"
    if r["p2p_failed"] and len(r["f2p_failed"]) < r["f2p_total"]: return "partial fix + broke existing tests"
    if r["p2p_failed"]: return "broke existing tests"
    return "partial fix"

def main():
    rows = []
    for tid in TASK_IDS:
        for arm in ARMS:
            for rep in range(1, REPS + 1):
                f = RUNS / arm / tid / str(rep) / "result.json"
                if not f.exists(): continue
                r = json.loads(f.read_text()); rd = f.parent
                fe, ms, ed = timing(arm, rd)
                deny, allow = egress_for(arm, r)
                m = r["metrics"]
                out_tok = m.get("billable_output") or m.get("output") or 0
                rows.append(dict(run_id=f"{arm}/{tid}/{rep}", arm=arm, task=tid, rep=rep, passed=r["passed"], wall_s=r["wall_s"],
                                 first_edit_s=fe, model_s=round(ms, 1), edit_calls=ed, calls=m.get("calls"), tool_calls=m.get("tool_calls"),
                                 input=m.get("input"), cache_read=m.get("cache_read"), output=m.get("output"), reasoning=m.get("reasoning"),
                                 out_tokens=out_tok, tok_per_model_s=round(out_tok / ms, 1) if ms else None,
                                 tok_per_wall_s=round(out_tok / r["wall_s"], 2) if r["wall_s"] else None,
                                 cost_usd=(m.get("claude_cost_usd") if arm == "sonnet" else 0.0), model=m.get("model") or r["model"],
                                 exit_code=r["exit_code"], timed_out=r["timed_out"], errors=m.get("errors"), infra_retry=r.get("infra_retry"),
                                 f2p_failed=len(r["f2p_failed"]), f2p_total=r["f2p_total"], p2p_failed=len(r["p2p_failed"]), p2p_total=r["p2p_total"],
                                 leak_kinds=r["leak"]["kinds"], leak_flags=r["leak"]["flags"][:6], egress_denied=deny, egress_allowed=allow,
                                 outcome=classify(r), start_ct=r["start_ct"]))
    summ = {}
    for arm in ARMS:
        R = [x for x in rows if x["arm"] == arm]
        if not R: continue
        k = sum(x["passed"] for x in R); n = len(R)
        C = [x for x in R if x["task"] in CLEAN]
        med = lambda key: st.median([x[key] for x in R if x[key] is not None]) if [x for x in R if x[key] is not None] else None
        outs = sum(x["out_tokens"] for x in R); mods = sum(x["model_s"] for x in R)
        summ[arm] = dict(n=n, passes=k, ci=wilson(k, n), clean_passes=sum(x["passed"] for x in C), clean_n=len(C),
                         tasks_solved_any=len({x["task"] for x in R if x["passed"]}),
                         median_wall_s=med("wall_s"), total_wall_s=round(sum(x["wall_s"] for x in R), 1),
                         median_first_edit_s=med("first_edit_s"), runs_without_edit_tool=sum(1 for x in R if x["first_edit_s"] is None),
                         median_model_s=med("model_s"), agg_out_tok_per_model_s=round(outs / mods, 1) if mods else None,
                         median_tok_per_wall_s=med("tok_per_wall_s"),
                         median_calls=med("calls"), median_input=med("input"), median_cache_read=med("cache_read"),
                         median_out_tokens=med("out_tokens"), total_out_tokens=outs,
                         total_cost_usd=round(sum(x["cost_usd"] or 0 for x in R), 4), median_cost_usd=med("cost_usd"),
                         cost_per_fix=round(sum(x["cost_usd"] or 0 for x in R) / k, 4) if k else None,
                         infra_retries=sum(1 for x in R if x["infra_retry"]), timeouts=sum(1 for x in R if x["timed_out"]),
                         outcomes={o: sum(1 for x in R if x["outcome"] == o) for o in sorted({x["outcome"] for x in R})},
                         models_seen=sorted({x["model"] for x in R if x["model"]}))
    grid = {t: {a: "".join("P" if x["passed"] else "." for x in sorted([x for x in rows if x["task"] == t and x["arm"] == a], key=lambda x: x["rep"]))
                for a in ARMS} for t in TASK_IDS}
    res = dict(summary=summ, grid=grid, clean_tasks=CLEAN, flags=FLAG, runs=rows)
    (EXP / "data").mkdir(exist_ok=True)
    (EXP / "data/results.json").write_text(json.dumps(res, indent=1))
    for a, s in summ.items():
        print(a, json.dumps({k: v for k, v in s.items()}))
    print("grid (P = pass, per rep):")
    for t, g in grid.items(): print(f"  {t:14s} " + "  ".join(f"{a}={g[a]:3s}" for a in ARMS) + ("  [flag]" if FLAG.get(t) else ""))
    for x in rows:
        if [d for d in x["egress_denied"] if not d.startswith("(harness)")] or x["leak_kinds"]:
            print("FLAG", x["run_id"], x["egress_denied"][:5], x["leak_kinds"])

if __name__ == "__main__":
    main()
