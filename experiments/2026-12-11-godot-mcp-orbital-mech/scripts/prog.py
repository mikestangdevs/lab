import json,sys
n=0;last=[]
for l in open(sys.argv[1]):
    try:d=json.loads(l)
    except:continue
    if d.get("type")=="assistant":
        for c in d["message"]["content"]:
            if c["type"]=="tool_use":
                n+=1; i=c["input"]; last.append(c["name"].replace("mcp__godot__","MCP:")+" "+str(i.get("command") or i.get("file_path") or i.get("scenePath") or "")[:110])
            if c["type"]=="text": last.append("TXT "+c["text"][:150].replace("\n"," "))
    if d.get("type")=="result": last.append("RESULT %s turns=%s cost=%s"%(d.get("subtype"),d.get("num_turns"),d.get("total_cost_usd")))
print("tool calls",n); print("\n".join(last[-12:]))
