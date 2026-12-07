"""PROTOTYPE fit-check core for text-to-STL (plan only, not the final grader).
Checks whether a device proxy (rounded box from official Apple dimensions) can be lowered straight down (-z)
into the part, over all 24 axis-aligned part rotations x 6 device axis assignments.
Uses manifold3d booleans; a position is 'clear' if intersection volume <= footprint_area * 0.005 mm (≈5 µm).
"""
import itertools, time
import numpy as np, trimesh
from manifold3d import Manifold, Mesh

TOL_MM = 0.005

def to_manifold(tm):
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                         tri_verts=np.asarray(tm.faces, dtype=np.uint32)))

def box(dims, center):
    return Manifold.cube([float(x) for x in dims], center=True).translate([float(x) for x in center])

def rrect_prism(dims, bottom_center, r=0.0, seg=96):
    """Extruded rounded rectangle; bottom face at bottom_center.z. r = corner radius in the x-y plane."""
    dx, dy, dz = [float(v) for v in dims]
    if r <= 0:
        m = Manifold.cube([dx, dy, dz], center=False).translate([-dx / 2, -dy / 2, 0])
    else:
        r = min(r, dx / 2 - 0.01, dy / 2 - 0.01)
        c = Manifold.cylinder(dz, r, circular_segments=seg)
        m = Manifold.batch_hull([c.translate([sx * (dx / 2 - r), sy * (dy / 2 - r), 0]) for sx in (-1, 1) for sy in (-1, 1)])
    return m.translate([float(bottom_center[0]), float(bottom_center[1]), float(bottom_center[2])])

def rot24():
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product([1, -1], repeat=3):
            M = np.zeros((3, 3))
            for i, p in enumerate(perm):
                M[i, p] = signs[i]
            if np.linalg.det(M) > 0:
                T = np.eye(4); T[:3, :3] = M; out.append(T)
    return out

class Proxy:
    def __init__(self, dims, r):
        self.dims = tuple(float(v) for v in dims); self.r = r
        self.area = rrect_prism(dims, (0, 0, 0), r).slice(dims[2] / 2).area()
    def at(self, cx, cy, zbottom):
        return rrect_prism(self.dims, (cx, cy, zbottom), self.r)

def descend(part, proxy, pbounds, cx, cy, eps):
    lo, hi = pbounds
    clear = lambda z: (proxy.at(cx, cy, z) ^ part).volume() <= eps
    z = hi[2] + 0.01
    if not clear(z):
        return None
    step = 1.0
    while z - step >= lo[2] - 0.01 and clear(z - step):
        z -= step
    s = step / 2
    while s > 0.02:
        if z - s >= lo[2] - 0.01 and clear(z - s):
            z -= s
        s /= 2
    return z

def side_gaps(part, proxy, cx, cy, z, clearance, eps, max_extra=8.0):
    """Grow the proxy toward each of the 4 horizontal sides until it touches the part."""
    gaps = {}
    for axis, nm in ((0, "x"), (1, "y")):
        for sign, sn in ((1, "+"), (-1, "-")):
            lo_, hi_ = 0.0, max_extra
            for _ in range(8):
                mid = (lo_ + hi_) / 2
                dd = list(proxy.dims); dd[axis] += mid
                c = [cx, cy]; c[axis] += sign * mid / 2
                p2 = Proxy(dd, proxy.r)
                if (p2.at(c[0], c[1], z) ^ part).volume() <= eps:
                    lo_ = mid
                else:
                    hi_ = mid
            gaps[nm + sn] = round(clearance + lo_, 2)
    return gaps

def search(stl, device, clearance=0.4, coarse=2.0, keep=2, upright_only=True):
    m = trimesh.load(stl, force="mesh")
    d0 = np.array(device["dims"], float)
    out = []
    for T in ([np.eye(4)] if upright_only else rot24()):
        mm = m.copy(); mm.apply_transform(T); mm.apply_translation(-mm.bounds[0])
        part = to_manifold(mm)
        for perm in itertools.permutations(range(3)):
            dev = np.array([d0[perm[i]] for i in range(3)])
            # corner radius applies in the plane perpendicular to the device's thickness axis
            r = device.get("corner_r", 0.0) if perm[2] == 2 else device.get("edge_r", 0.0)
            proxy = Proxy(dev + 2 * clearance, (r + clearance) if r > 0 else 0.0)
            eps = proxy.area * TOL_MM
            lo, hi = mm.bounds
            xs = np.arange(lo[0] + proxy.dims[0] / 2 - 1.0, hi[0] - proxy.dims[0] / 2 + 1.0 + 1e-9, coarse)
            ys = np.arange(lo[1] + proxy.dims[1] / 2 - 1.0, hi[1] - proxy.dims[1] / 2 + 1.0 + 1e-9, coarse)
            cands = [(z, x, y) for x in xs for y in ys if (z := descend(part, proxy, mm.bounds, x, y, eps)) is not None]
            if cands:
                cands.sort()
                fine = []
                for z, x, y in cands[:keep]:
                    fine += [(zz, xx, yy) for xx in np.arange(x - coarse, x + coarse + 1e-9, 0.5)
                             for yy in np.arange(y - coarse, y + coarse + 1e-9, 0.5)
                             if (zz := descend(part, proxy, mm.bounds, xx, yy, eps)) is not None]
                cands = fine or cands
                zmin = min(c[0] for c in cands)
                deep = [c for c in cands if c[0] <= zmin + 0.05]
                zz, cx, cy = max(deep, key=lambda c: min(c[1] - lo[0], hi[0] - c[1], c[2] - lo[1], hi[1] - c[2]))
                gaps = side_gaps(part, proxy, cx, cy, zz, clearance, eps)
                depth_inside = hi[2] - (zz + dev[2])
                out.append(dict(fits=True, seat_z=round(float(zz), 2), part_top=round(float(hi[2]), 2),
                                inside_depth=round(float(depth_inside), 2), gaps=gaps,
                                dev_world=np.round(dev, 2).tolist(), part_rot=np.round(T[:3, :3]).astype(int).tolist(),
                                proxy_r=r))
            else:
                out.append(dict(fits=False, inside_depth=-1e9))
    out.sort(key=lambda r: r["inside_depth"], reverse=True)
    return m, out
