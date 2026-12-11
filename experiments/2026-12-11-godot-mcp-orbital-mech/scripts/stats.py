#!/usr/bin/env python3
"""Exact stats from Claude Code stream-json logs (gz). usage: stats.py logs/stream.jsonl.gz logs/stream2.jsonl.gz"""
import gzip, json, sys, collections
tot=collections.Counter(); tools_all=collections.Counter()
for f in sys.argv[1:]:
    res=None; tools=collections.Counter()
    for l in gzip.open(f,"rt"):
        try: o=json.loads(l)
        except Exception: continue
        if o.get("type")=="result": res=o
        if o.get("type")=="assistant":
            for c in o["message"]["content"]:
                if c.get("type")=="tool_use": tools[c["name"]]+=1
    u=res["usage"]
    print(f, "duration_s=%.1f api_s=%.1f turns=%d total_cost_usd(result)=%.4f" % (res["duration_ms"]/1000,res["duration_api_ms"]/1000,res["num_turns"],res["total_cost_usd"]))
    print("  usage: out=%d think=%d cache_read=%d cache_create=%d input=%d" % (u["output_tokens"],u["output_tokens_details"]["thinking_tokens"],u["cache_read_input_tokens"],u["cache_creation_input_tokens"],u["input_tokens"]))
    mu=list(res["modelUsage"].values())[0]
    print("  modelUsage(cumulative?): out=%d cache_read=%d cache_create=%d costUSD=%.4f" % (mu["outputTokens"],mu["cacheReadInputTokens"],mu["cacheCreationInputTokens"],mu["costUSD"]))
    print("  tool calls: total=%d mcp__godot__=%d" % (sum(tools.values()), sum(v for k,v in tools.items() if k.startswith("mcp__godot__"))), dict(tools))
    tools_all.update(tools)
    for k in ["output_tokens","cache_read_input_tokens","cache_creation_input_tokens","input_tokens"]: tot[k]+=u[k]
    tot["think"]+=u["output_tokens_details"]["thinking_tokens"]; tot["turns"]+=res["num_turns"]; tot["dur"]+=res["duration_ms"]
print("SUM passes:", dict(tot), "tools total", sum(tools_all.values()), "mcp godot", sum(v for k,v in tools_all.items() if k.startswith("mcp__godot__")))
