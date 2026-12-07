"""List-price cost for SubQ Savant 1.4 from per-run token records in data/results.json.
Prices from the launch post: $0.10/M input, $0.50/M output. Cache-read price is unpublished -> two bounds."""
import json, statistics as st, sys
R = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "results.json"))
IN, OUT = 0.10 / 1e6, 0.50 / 1e6
sub = [x for x in R["runs"] if x["arm"] == "subq"]; son = [x for x in R["runs"] if x["arm"] == "sonnet"]
assert len(sub) == 30 and len(son) == 30
def cost(x, cache_price):  # OpenCode reports uncached input and cache reads separately; reasoning billed as output
    return x["input"] * IN + x["cache_read"] * cache_price + x["out_tokens"] * OUT
assert all(x["out_tokens"] == x["output"] + x["reasoning"] for x in sub)
fixes = sum(x["passed"] for x in sub); assert fixes == 13
no_tok = [x["run_id"] for x in sub if x["input"] == 0 and x["out_tokens"] == 0]
res = {}
for name, cp in (("upper_cache_at_input_price", IN), ("lower_cache_free", 0.0)):
    c = [cost(x, cp) for x in sub]
    res[name] = dict(total=sum(c), median_run=st.median(c), per_fix=sum(c) / fixes)
son_total = sum(x["cost_usd"] or 0 for x in son); son_fix = son_total / sum(x["passed"] for x in son)
assert f"{son_total:.2f}" == "3.78" and f"{son_fix:.4f}" == "0.3153"
for k in res: res[k]["ratio_sonnet_over_subq_per_fix"] = son_fix / res[k]["per_fix"]
out = dict(prices=dict(input_per_M=0.10, output_per_M=0.50, cache_read="unpublished"),
           tokens=dict(input=sum(x["input"] for x in sub), cache_read=sum(x["cache_read"] for x in sub),
                       output=sum(x["output"] for x in sub), reasoning=sum(x["reasoning"] for x in sub), billed_output=sum(x["out_tokens"] for x in sub)),
           runs_without_token_record=no_tok, subq=res,
           sonnet=dict(total=son_total, per_fix=son_fix, median_run=st.median(x["cost_usd"] or 0 for x in son),
                       runs_without_cost=[x["run_id"] for x in son if not x["cost_usd"]]))
print(json.dumps(out, indent=1))
json.dump(out, open("cost_subq.json", "w"), indent=1)
