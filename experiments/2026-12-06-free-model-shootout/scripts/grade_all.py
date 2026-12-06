"""Grade every finished run with the shared grader and extract harness metrics.

Writes runs/grades.json and prints one line per run.
"""
import json
import re
import sys

from common import RUNS, grade, is_pass

RATE = re.compile(r"\b429\b|rate.?limit|too many requests|quota|RateLimit", re.I)


def opencode_metrics(path):
    m = {"steps": 0, "tool_calls": 0, "input_tokens": 0, "output_tokens": 0,
         "reasoning_tokens": 0, "cache_read_tokens": 0, "errors": []}
    for line in path.read_text(errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        t = ev.get("type")
        part = ev.get("part") or {}
        if t == "step_finish":
            m["steps"] += 1
            tok = part.get("tokens") or {}
            m["input_tokens"] += tok.get("input", 0) or 0
            m["output_tokens"] += tok.get("output", 0) or 0
            m["reasoning_tokens"] += tok.get("reasoning", 0) or 0
            m["cache_read_tokens"] += (tok.get("cache") or {}).get("read", 0) or 0
        elif t == "tool_use":
            m["tool_calls"] += 1
        elif t == "error":
            m["errors"].append(json.dumps(ev.get("error"))[:500])
    return m


def claude_metrics(path):
    m = {"steps": 0, "tool_calls": 0, "input_tokens": 0, "output_tokens": 0,
         "reasoning_tokens": 0, "cache_read_tokens": 0, "cache_write_tokens": 0,
         "errors": [], "model": None, "result_subtype": None, "cost_usd_list": None}
    for line in path.read_text(errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        t = ev.get("type")
        if t == "system" and ev.get("subtype") == "init":
            m["model"] = ev.get("model")
        elif t == "assistant":
            for c in (ev.get("message") or {}).get("content") or []:
                if c.get("type") == "tool_use":
                    m["tool_calls"] += 1
        elif t == "result":
            m["steps"] = ev.get("num_turns") or 0
            m["result_subtype"] = ev.get("subtype")
            u = ev.get("usage") or {}
            m["input_tokens"] = u.get("input_tokens", 0) or 0
            m["output_tokens"] = u.get("output_tokens", 0) or 0
            m["cache_read_tokens"] = u.get("cache_read_input_tokens", 0) or 0
            m["cache_write_tokens"] = u.get("cache_creation_input_tokens", 0) or 0
            m["cost_usd_list"] = ev.get("total_cost_usd")
            if ev.get("is_error"):
                m["errors"].append(f"{ev.get('subtype')} api_error_status={ev.get('api_error_status')} {str(ev.get('result'))[:300]}")
    return m


def classify(meta, metrics, passed, stderr):
    if passed:
        return "pass"
    if meta["timed_out"]:
        return "timeout"
    blob = " ".join(metrics["errors"]) + " " + stderr[-5000:]
    if metrics["errors"] and RATE.search(blob):
        return "rate_limit"
    if metrics["errors"] or (meta["exit_code"] not in (0, None)):
        return "crash"
    return "wrong"


def main():
    grades = []
    for meta_path in sorted(RUNS.glob("*/*/*/meta.json")):
        rd = meta_path.parent
        meta = json.loads(meta_path.read_text())
        g = grade(meta["task"], rd / "work")
        (rd / "grade.json").write_text(json.dumps(g, indent=2) + "\n")
        out = rd / "stdout.jsonl"
        metrics = opencode_metrics(out) if meta["harness"] == "opencode" else claude_metrics(out)
        stderr = (rd / "stderr.txt").read_text(errors="replace")
        passed = is_pass(meta["task"], g)
        outcome = classify(meta, metrics, passed, stderr)
        row = {**meta, **{k: v for k, v in metrics.items()}, "passed": passed, "outcome": outcome,
               "hidden": g["counts"]["hidden"], "other": g["counts"]["other"],
               "not_passed": g["not_passed"][:20]}
        grades.append(row)
        print(f'{meta["arm"]:9} {meta["task"]:18} #{meta["n"]} {outcome:10} wall={meta["wall_s"]:7.1f}s '
              f'steps={metrics["steps"]} hidden={g["counts"]["hidden"]["passed"]}/{sum(g["counts"]["hidden"].values())}',
              flush=True)
    (RUNS / "grades.json").write_text(json.dumps(grades, indent=2) + "\n")


if __name__ == "__main__":
    main()
