"""Scheduling-only variant of run_cad.py (added mid-run 2026-12-07, see notes/concurrency-change.md).
Same jobs, same per-arm order (the pre-registered global order filtered per arm), same run()/attempt()/grader/caps,
same output paths (~/lab/runs-cad/<arm>/<spec>/<rep>/result.json) and log file. Only change: one queue + worker pool
per arm ("lane"), so a slow arm doesn't hold back a fast one. The DeepSeek lane is the only one that calls the gateway;
its worker count is the gateway concurrency bound and is refused above 3.
Usage: python run_cad_lanes.py --lane sonnet=3 --lane deepseek=3"""
import queue, sys, threading, time
import run_cad
from run_cad import order, worker, say

GATEWAY_ARMS, GATEWAY_CAP = {"deepseek"}, 3

if __name__ == "__main__":
    lanes = {}
    for i, a in enumerate(sys.argv):
        if a == "--lane":
            arm, n = sys.argv[i + 1].split("="); lanes[arm] = int(n)
    assert lanes, "give --lane ARM=N"
    gw = sum(n for arm, n in lanes.items() if arm in GATEWAY_ARMS)
    if gw > GATEWAY_CAP: sys.exit(f"refusing: {gw} gateway workers > cap {GATEWAY_CAP}")
    jobs = order()
    qs = {arm: queue.Queue() for arm in lanes}
    for j in jobs:
        if j[0] in qs: qs[j[0]].put(j)
    say(f"lanes runner start: " + ", ".join(f"{arm}: {qs[arm].qsize()} jobs listed, {n} workers" for arm, n in lanes.items())
        + " (jobs with result.json are skipped)")
    ts = []
    for arm, n in lanes.items():
        for _ in range(n):
            t = threading.Thread(target=worker, args=(qs[arm],)); t.start(); ts.append(t); time.sleep(5)
    for t in ts: t.join()
    say("runner finished")
