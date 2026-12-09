"""Run on the Spark: collect meta.json + harness token metrics for every run in RUNS_ROOT/SUB into OUT json."""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import metrics
root, out = pathlib.Path(sys.argv[1]), sys.argv[2]
res = {}
for d in sorted(root.iterdir()):
    mf = d / "logs" / "meta.json"
    if not mf.exists(): continue
    meta = json.loads(mf.read_text()); m = metrics.collect(meta["arm"], d / "logs")
    files = sorted(str(p.relative_to(d / "work")) for p in (d / "work").rglob("*") if p.is_file())
    res[d.name] = {**meta, **m, "work_files": files,
                   "index_bytes": (d / "work/index.html").stat().st_size if (d / "work/index.html").exists() else None}
pathlib.Path(out).write_text(json.dumps(res, indent=1)); print(json.dumps({k: (v["wall_s"], v["calls"], v["output"]) for k, v in res.items()}))
