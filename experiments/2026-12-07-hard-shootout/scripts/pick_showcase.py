"""Pick the reply-clip task from COUNTED results: the clearest split between the 4 DeepSeek harnesses
(max passes - min passes out of 3; tie-break: a 3/3 vs 0/3 split, then Opus passes, then task order).
Prints: TASK BEST_ARM WORST_ARM (best/worst ties broken toward OpenCode/FreeHand, which record cleanest)."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from run_v2 import TASK_IDS, RUNS
DS = ["ds-opencode", "ds-freehand", "ds-claude", "ds-hermes"]
P = lambda a, t: sum(json.loads(f.read_text())["passed"] for f in (RUNS / a / t).glob("*/result.json"))
def key(t):
    ps = [P(a, t) for a in DS]
    return (max(ps) - min(ps), max(ps) == 3 and min(ps) == 0, P("opus-claude", t), -TASK_IDS.index(t))
t = max(TASK_IDS, key=key)
ps = {a: P(a, t) for a in DS}
best = max(DS, key=lambda a: (ps[a], -DS.index(a))); worst = min(DS, key=lambda a: (ps[a], DS.index(a)))
print(t, best, worst)
