"""tally.py RUN_DIR: one line of totals for a run (ours, from the run's result.json written by run_sv.py)."""
import json, sys, os
d = json.load(open(os.path.join(sys.argv[1], "result.json")))
m = d["metrics"]
out = m["output"] + m["reasoning"]   # OpenCode reports reasoning separately; Claude Code's output_tokens already include thinking
f2p_ok = d["f2p_total"] - len(d["f2p_failed"]); p2p_ok = d["p2p_total"] - len(d["p2p_failed"])
print(f"tally (ours): output_tokens={out:,}  model_calls={m['calls']}  tool_calls={m['tool_calls']}  "
      f"hidden_tests_passed={f2p_ok + p2p_ok}/{d['f2p_total'] + d['p2p_total']}  pass={d['passed']}")
