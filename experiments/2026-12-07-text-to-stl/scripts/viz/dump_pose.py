"""Re-run the pre-registered grader search (grade.search, unchanged) on a counted run's regrade.stl and save the best
candidate's pose (Q part rotation, P device rotation, t translation) plus the device proxy mesh. Does not re-grade or
change any result. Usage: dump_pose.py ARM SPEC REP OUT.json"""
import json, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import grade, time
from manifold3d import Manifold
arm, spec, rep, out = sys.argv[1:5]
d = pathlib.Path.home() / "lab/runs-cad" / arm / spec / rep
stl = d / "out/regrade.stl"
import trimesh
tm = trimesh.load(stl, force="mesh")
part0 = grade.to_m(tm)
best, tried, reasons, n = grade.search(spec, tm, part0, time.time() + 900)
res = json.loads((d / "result.json").read_text())
fd = (res["grade"].get("fit_detail") or {})
full0 = grade.proxy_for(spec, grade.CLR)
if best is None:
    json.dump({"none": True, "reasons": reasons}, open(out, "w")); print("no best"); sys.exit()
dev = grade.xf(full0, grade.T4(best["P"])).translate(list(best["t"]))
mesh = dev.to_mesh()
np.savez(out.replace(".json", ".npz"), Q=best["Q"], P=best["P"], t=np.asarray(best["t"], float),
         dev_v=np.asarray(mesh.vert_properties)[:, :3], dev_f=np.asarray(mesh.tri_verts))
info = dict(label=best["label"], recorded_label=fd.get("pose"), gaps=best["gaps"], recorded_gaps=fd.get("gaps_mm"),
            inside=best["inside"], loose=best["loose"], g4=best["g4"], g5=best["g5"], g6=best["g6"].get("pass"))
json.dump(info, open(out, "w"), indent=1, default=str)
print(json.dumps(info, default=str))
