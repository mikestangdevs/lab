"""verify.py results.json : the tally lines shown in the receipt must match results.json for rep 1 of django-37474."""
import json, sys, re
R = {x["run_id"]: x for x in json.load(open(sys.argv[1]))["runs"]}
for a in ("subq", "sonnet"):
    x = R[f"{a}/django-37474/1"]; t = open(f"receipt-{a}.txt").read()
    m = re.search(r"output_tokens=([\d,]+)  model_calls=(\d+)  tool_calls=(\d+)  hidden_tests_passed=(\d+)/(\d+)  pass=True", t)
    got = (int(m[1].replace(",", "")), int(m[2]), int(m[3]), int(m[4]), int(m[5]))
    want = (x["out_tokens"], x["calls"], x["tool_calls"], x["f2p_total"] - x["f2p_failed"] + x["p2p_total"] - x["p2p_failed"], x["f2p_total"] + x["p2p_total"])
    assert got == want and x["passed"], (a, got, want)
    assert not re.search(r"wall|duration|_ms\b|timestamp", t), a
    print(a, got)
