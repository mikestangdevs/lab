"""Ghost overlay: the agent's part (neutral grey) + the grader's device proxy at the exact pose the grader tested
(translucent red; solid dark red where the device passes through part material). Software GL (OSMesa llvmpipe).
Renders: combined colour+depth, both-hidden depth (nearest surface of either), device segmentation.
Usage: ghost2.py ARM SPEC REP POSE.npz OUT.png [--cam ex,ey,ez] [--size N] [--alpha A] [--dist D] [--section ax,val]"""
import os
os.environ["PYOPENGL_PLATFORM"] = "osmesa"; os.environ["CUDA_VISIBLE_DEVICES"] = ""
import sys, pathlib
import numpy as np, trimesh, pyrender
from OpenGL import GL
from PIL import Image
a = sys.argv
arm, spec, rep, pose, out = a[1:6]
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
cam_dir = np.array([float(x) for x in opt("--cam", "0.9,-1.25,0.95").split(",")])
size = int(opt("--size", "900")); alpha = float(opt("--alpha", "0.38"))
runs = pathlib.Path.home() / "lab/runs-cad"
tm = trimesh.load(runs / arm / spec / rep / "out/regrade.stl", force="mesh")
z = np.load(pose); M = np.eye(4); M[:3, :3] = z["Q"]
part = tm.copy(); part.apply_transform(M)
dev = trimesh.Trimesh(vertices=z["dev_v"], faces=z["dev_f"], process=False)
if "--section" in a:
    ax, val = opt("--section", "").split(","); ax = "xyz".index(ax); val = float(val)
    n = np.zeros(3); n[ax] = -1; o = np.zeros(3); o[ax] = val
    part = trimesh.intersections.slice_mesh_plane(part, n, o, cap=True)
    dev = trimesh.intersections.slice_mesh_plane(dev, n, o, cap=True)
BG = (0.055, 0.058, 0.07)
sc = pyrender.Scene(bg_color=(*BG, 1.0), ambient_light=(0.42, 0.42, 0.44))
pnode = sc.add(pyrender.Mesh.from_trimesh(part, material=pyrender.MetallicRoughnessMaterial(
    baseColorFactor=(0.90, 0.89, 0.85, 1.0), metallicFactor=0.0, roughnessFactor=0.8), smooth=False))
dnode = sc.add(pyrender.Mesh.from_trimesh(dev, material=pyrender.MetallicRoughnessMaterial(
    baseColorFactor=(1.0, 0.12, 0.12, 1.0), metallicFactor=0.0, roughnessFactor=0.6), smooth=False))
allv = np.vstack([part.vertices, dev.vertices]); c = (allv.max(0) + allv.min(0)) / 2
ext = float(np.max(allv.max(0) - allv.min(0)))
def look_at(eye, target, up=(0, 0, 1)):
    f = np.asarray(target, float) - eye; f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    Mm = np.eye(4); Mm[:3, 0] = r; Mm[:3, 1] = u; Mm[:3, 2] = -f; Mm[:3, 3] = eye; return Mm
sc.add(pyrender.PerspectiveCamera(yfov=np.radians(30)),
       pose=look_at(c + cam_dir / np.linalg.norm(cam_dir) * ext * float(opt("--dist", "1.9")), c))
for d, i in (((1, -1, 2), 3.0), ((-1.5, -0.5, 1), 1.4), ((0.3, 1.5, 0.6), 1.0)):
    sc.add(pyrender.DirectionalLight(intensity=i), pose=look_at(c + np.array(d, float) * ext, c))
r = pyrender.OffscreenRenderer(size, size)
assert "llvmpipe" in GL.glGetString(GL.GL_RENDERER).decode().lower()
col, dep = r.render(sc)
seg, _ = r.render(sc, flags=pyrender.RenderFlags.SEG, seg_node_map={pnode: (1, 1, 1), dnode: (2, 2, 2)})
# hide both meshes: depth of the nearest surface of either = min over surfaces, use opposite: hide none is both.
# device visible on top: segmentation says device
dev_top = seg[..., 0] == 2
part_top = seg[..., 0] == 1
# Is the device behind the part? Compare combined depth with device-only depth: render device alone.
pnode.mesh.is_visible = False
_, dep_dev = r.render(sc)
pnode.mesh.is_visible = True; dnode.mesh.is_visible = False
_, dep_part = r.render(sc)
dnode.mesh.is_visible = True
eps = 0.05
# pixels where the device exists AND the part is in front of the device surface -> device is inside/behind the part
dev_exists = dep_dev > 0
occluded = dev_exists & part_top & (dep_part < dep_dev - eps)
img = col[..., :3].astype(float); red = np.array([255, 40, 40.]); dark = np.array([120, 0, 0.])
o = img.copy()
o[dev_top] = (1 - alpha) * img[dev_top] + alpha * red          # device in front: light translucent red
o[occluded] = 0.45 * img[occluded] + 0.55 * dark                 # device hidden inside part material: dark red through the wall
Image.fromarray(o.astype(np.uint8)).save(out)
print(out, "dev_top", int(dev_top.sum()), "occluded", int(occluded.sum()))
