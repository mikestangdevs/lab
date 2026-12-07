"""Grader for text-to-STL. Usage: grade.py SPEC RUN_OUT_DIR [--json out.json]
Re-exports the STL from model.scad with the pinned OpenSCAD (docker image lab-cad:2026-12-07, no network),
then runs gates G1-G6 and reported checks C1-C4. See README 'Rubric'."""
import json, math, os, subprocess, sys, time, itertools
import numpy as np, trimesh
from manifold3d import Manifold, Mesh
import devices as D

IMAGE = "lab-cad:2026-12-07"
BED = (220.0, 220.0, 250.0)
CLR = 0.15            # minimum clearance per side baked into every proxy
SNAP = 1.0            # a lip may overlap the device outline by up to 1.0 mm per side (printed lips flex)
TOL = 0.005           # allowed intersection volume = footprint area x 5 um, capped at EPS_MAX
EPS_MAX = 0.2         # mm^3; without the cap a device resting on a thin rim sinks into it and looks "captured"
LOOSE = {"watch-phone": 1.5, "brick-case": 1.5, "duo-gameboy": 1.5, "duo-tombstone": 2.0, "duck-charger": 1.5}
HOLD = 6.0           # G4: on its capture axes the seated device must be bounded within 6 mm on both sides
INSIDE_SLACK = 0.5    # spec 1/3/5: device top may sit at most 0.5 mm above the part top

def to_m(tm):
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                         tri_verts=np.asarray(tm.faces, dtype=np.uint32)))

def T4(R=np.eye(3), t=(0, 0, 0)):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M

def xf(m, M):
    return m.transform(np.asarray(M, dtype=np.float64)[:3, :])

def rot_a_to_b(a, b):
    a = np.asarray(a, float) / np.linalg.norm(a); b = np.asarray(b, float) / np.linalg.norm(b)
    v = np.cross(a, b); c = float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-9:
        if c > 0: return np.eye(3)
        p = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
        v = np.cross(a, p); v /= np.linalg.norm(v)
        return 2 * np.outer(v, v) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K * ((1 - c) / (np.linalg.norm(v) ** 2))

def Rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])

# ---------------- G1 ----------------
def reexport(outdir):
    scad = os.path.join(outdir, "model.scad")
    if not os.path.exists(scad):
        return None, "no model.scad"
    dst = os.path.join(outdir, "regrade.stl")
    if os.path.exists(dst): os.remove(dst)
    cmd = ["docker", "run", "--rm", "--network", "none", "--cpus", "2", "--memory", "4g", "-v",
           f"{os.path.abspath(outdir)}:/w", "-w", "/w", "--user", f"{os.getuid()}:{os.getgid()}", IMAGE,
           "timeout", "120", "openscad", "-o", "/w/regrade.stl", "/w/model.scad"]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return None, "openscad timeout"
    open(os.path.join(outdir, "regrade.log"), "w").write(p.stdout + p.stderr)
    if p.returncode != 0 or not os.path.exists(dst) or os.path.getsize(dst) < 100:
        return None, f"openscad rc={p.returncode}"
    return dst, "ok"

# ---------------- search engine ----------------
class Ctx:
    def __init__(self, part_m, foot_area):
        self.part = part_m; self.eps = min(foot_area * TOL, EPS_MAX); self.n = 0
    def clear(self, m):
        self.n += 1
        return (m ^ self.part).volume() <= self.eps

def bounds(m):
    b = m.bounding_box(); return np.array(b[:3]), np.array(b[3:])

def seat_at(ctx, full, inset, pb, cx, cy, step=1.0):
    """Lower the inset proxy along -z at (cx, cy) until it touches, centre it in whatever holds it laterally, then find
    the full proxy's free pose there. Returns (cx, cy, zbottom_full, why) or (.., None, reason)."""
    lo, hi = pb
    flo, fhi = bounds(full); ilo, ihi = bounds(inset)
    at_i = lambda x, y, z: inset.translate([x, y, z - ilo[2]])
    at_f = lambda x, y, z: full.translate([x, y, z - flo[2]])
    def descend(x, y, z):
        while True:
            if z - step < lo[2] - (ihi[2] - ilo[2]) - 1:
                return None
            if ctx.clear(at_i(x, y, z - step)): z -= step
            else: break
        s = step / 2
        while s >= 0.02:
            if ctx.clear(at_i(x, y, z - s)): z -= s
            s /= 2
        return z
    z = hi[2] + 0.5
    if not ctx.clear(at_i(cx, cy, z)): return cx, cy, None, "blocked above part"
    for it in range(3):     # descend, centre between whatever bounds it laterally, descend again from there
        z = descend(cx, cy, z)
        if z is None or z < lo[2] - 0.05:
            return cx, cy, None, "falls through"
        c = [cx, cy]
        for ax in (0, 1):
            m = at_i(c[0], c[1], z + 0.05)
            sp = free_shift(ctx, m, ax, 1, 8.0); sm = free_shift(ctx, m, ax, -1, 8.0)
            if sp < 8.0 and sm < 8.0: c[ax] += (sp - sm) / 2
        moved = abs(c[0] - cx) + abs(c[1] - cy)
        cx, cy = c
        z += 0.05
        if moved < 0.05 or not ctx.clear(at_i(cx, cy, z)):
            break
    if not ctx.clear(at_i(cx, cy, z)):
        return cx, cy, None, "device does not go in"
    for dz in np.arange(0.0, 3.01, 0.1):        # full proxy must be free within 3 mm above the inset's seat
        if ctx.clear(at_f(cx, cy, z + dz)):
            return cx, cy, z + dz, "ok"
    return cx, cy, None, "device does not go in"

def free_shift(ctx, m, axis, sign, limit):
    """How far the seated proxy can move along +-axis before touching (capped at limit+0.01)."""
    v = np.zeros(3)
    def ok(d):
        v[:] = 0; v[axis] = sign * d; return ctx.clear(m.translate(v.tolist()))
    if ok(limit + 0.01): return limit + 0.01
    a, b = 0.0, limit + 0.01
    for _ in range(9):
        mid = (a + b) / 2
        if ok(mid): a = mid
        else: b = mid
    return a

# ---------------- spec definitions ----------------
def axis_perms():
    """Device frame -> world rotations: which device axis is vertical (3) x which is world x (2). Proxies are
    mirror-symmetric, so signs don't matter for G4/G5; G6 probes try both screen signs / ends."""
    out = []
    for perm in itertools.permutations(range(3)):
        M = np.zeros((3, 3))
        for w, d in enumerate(perm): M[w, d] = 1.0
        if np.linalg.det(M) < 0: M[0] *= -1
        out.append(M)
    return out

FACE_UP = [np.eye(3), rot_a_to_b([0, 0, -1], [0, 0, 1]), rot_a_to_b([1, 0, 0], [0, 0, 1]),
           rot_a_to_b([-1, 0, 0], [0, 0, 1]), rot_a_to_b([0, 1, 0], [0, 0, 1]), rot_a_to_b([0, -1, 0], [0, 0, 1])]

def big_facets(tm, min_area):
    out = []
    for i, f in enumerate(tm.facets):
        a = float(tm.facets_area[i])
        if a >= min_area:
            out.append((a, np.asarray(tm.facets_normal[i]), np.asarray(tm.triangles_center[f].mean(axis=0))))
    out.sort(key=lambda t: -t[0])
    return out

def candidates(spec, tm):
    """Yields (label, Q part rotation 3x3, device perm 3x3, xy-mode dict)."""
    if spec in ("watch-phone", "brick-case", "duo-gameboy"):
        for qi, Q in enumerate(FACE_UP):
            for pi, P in enumerate(axis_perms()):
                yield f"face{qi}/perm{pi}", Q, P, None
    elif spec == "duo-tombstone":
        # slot back wall = big planar facet leaning back 0-35 deg; device height axis up, thickness along its normal
        fac = [f for f in big_facets(tm, 250.0) if abs(f[1][2]) <= math.sin(math.radians(35))]
        P = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])     # dev x->x, dev y(height)->z, dev z->-y
        for a, n, c in fac[:8]:
            yaw = math.atan2(n[1], n[0]); R1 = Rz(math.pi / 2 - yaw)  # horizontal normal -> +y
            n1 = R1 @ n; tilt = math.atan2(n1[2], n1[1])               # lean back angle
            if tilt < math.radians(-2): continue
            c_ = math.cos(-tilt); s_ = math.sin(-tilt)
            R2 = np.array([[1, 0, 0], [0, c_, -s_], [0, s_, c_]])
            Q = R2 @ R1
            yield f"wall{a:.0f}mm2/tilt{math.degrees(tilt):.0f}", Q, P, dict(wall=Q @ c, tilt=math.degrees(tilt))
    elif spec == "duck-charger":
        fac = [f for f in big_facets(tm, 600.0) if 10 <= math.degrees(math.acos(max(-1, min(1, f[1][2])))) <= 80]
        for a, n, c in fac[:8]:
            Q = rot_a_to_b(n, [0, 0, 1])
            yield f"floor{a:.0f}mm2/tilt{math.degrees(math.acos(n[2])):.0f}", Q, np.eye(3), dict(floor=Q @ c)

def proxy_for(spec, clr):
    return {"watch-phone": D.watch_proxy, "brick-case": D.iphone_proxy, "duo-gameboy": D.duo_open_proxy,
            "duo-tombstone": D.duo_closed_proxy, "duck-charger": D.puck_proxy}[spec](clr)

def capture_axes(spec, P):
    """World lateral axes (0=x, 1=y) that must be captured within LOOSE[spec] on both sides."""
    if spec in ("watch-phone", "brick-case", "duck-charger"): return [0, 1]
    if spec == "duo-tombstone": return [1]                    # thickness axis
    if spec == "duo-gameboy":                                 # the long (164.6) device axis
        w = int(np.argmax(np.abs(P[:, 0]))); return [w] if w in (0, 1) else []
    return []

def grid(lo, hi, step):
    if hi < lo - 1e-9: return []
    if hi - lo < step: return [(lo + hi) / 2]
    return list(np.arange(lo, hi + 1e-9, step))

def search(spec, tm, part0, deadline):
    full0 = proxy_for(spec, CLR); inset0 = proxy_for(spec, CLR - SNAP)
    fa = full0.project().area() if spec != "duck-charger" else math.pi * (D.MAGSAFE["D"] / 2) ** 2
    best = None; tried = 0; reasons = {}
    for label, Q, P, extra in candidates(spec, tm):
        if time.time() > deadline: reasons["search time cap"] = reasons.get("search time cap", 0) + 1; break
        part = xf(part0, T4(Q)); pb = bounds(part)
        full = xf(full0, T4(P)); inset = xf(inset0, T4(P))
        flo, fhi = bounds(full); fe = fhi - flo
        ctx = Ctx(part, full.project().area() if spec != "duck-charger" else fa)
        caps = capture_axes(spec, P)
        if spec in ("watch-phone", "brick-case", "duo-gameboy"):
            if fe[2] > pb[1][2] - pb[0][2] + INSIDE_SLACK: continue
        rng = []
        for ax in (0, 1):
            if ax in caps or spec in ("watch-phone", "brick-case"):
                lo_, hi_ = pb[0][ax] + fe[ax] / 2, pb[1][ax] - fe[ax] / 2
            else:
                lo_, hi_ = pb[0][ax], pb[1][ax]
            rng.append((lo_, hi_))
        if extra and "floor" in extra:
            c = extra["floor"]; xs = grid(c[0] - 3, c[0] + 3, 1.0); ys = grid(c[1] - 3, c[1] + 3, 1.0)
        elif extra and "wall" in extra:
            c = extra["wall"]; xs = grid(max(rng[0][0], c[0] - 6), min(rng[0][1], c[0] + 6), 2.0) or [c[0]]
            ys = grid(c[1], c[1] + D.DUO_CLOSED["T"] * 2.5, 0.5)
        else:
            if rng[0][1] < rng[0][0] - 1e-6 or rng[1][1] < rng[1][0] - 1e-6:
                reasons["device larger than part"] = reasons.get("device larger than part", 0) + 1; continue
            st = lambda r: 1.0 if r[1] - r[0] <= 12 else 2.0
            xs = grid(*rng[0], st(rng[0])); ys = grid(*rng[1], st(rng[1]))
        tried += 1
        local = []
        for cx in xs:
            for cy in ys:
                if time.time() > deadline: break
                cx2, cy2, z, why = seat_at(ctx, full, inset, pb, cx, cy)
                if z is None:
                    reasons[why] = reasons.get(why, 0) + 1; continue
                if any(abs(cx2 - a) < 0.05 and abs(cy2 - b) < 0.05 and abs(z - c) < 0.05 for a, b, c in local): continue
                local.append((cx2, cy2, z))
        for cx, cy, z in sorted(local, key=lambda t: t[2])[:6]:       # deepest seats first
            seated = full.translate([cx, cy, z - flo[2]])
            sb = bounds(seated)
            inside = True
            if spec in ("watch-phone", "brick-case", "duo-gameboy"):
                inside = sb[1][2] <= pb[1][2] + INSIDE_SLACK
            gaps = {}
            for ax in (0, 1):
                for sg in (1, -1):
                    gaps[("x", "y")[ax] + ("+" if sg > 0 else "-")] = round(CLR + free_shift(ctx, seated, ax, sg, HOLD - CLR), 2)
            cap = [k for k in gaps if k[0] in [("x", "y")[a] for a in caps]]
            held = bool(caps) and all(gaps[k] <= HOLD for k in cap)
            loose = [k for k in cap if gaps[k] > LOOSE[spec]]
            if not caps: loose = ["no capture axis"]
            inside = bool(inside and held)
            cand = dict(label=label, Q=Q, P=P, t=[cx, cy, z - flo[2]], inside=bool(inside), gaps=gaps,
                        loose=loose, g4=bool(inside), g5=bool(inside and not loose), part=part, extra=extra)
            g6 = g6_check(spec, cand)
            cand["g6"] = g6
            score = (cand["g4"], cand["g5"], g6["pass"], -z)
            if best is None or score > best[0]:
                best = (score, cand)
            if cand["g4"] and cand["g5"] and g6["pass"]:
                return best[1], tried, reasons, ctx.n
    return (best[1] if best else None), tried, reasons, 0

# ---------------- G6 probes (device frame, then moved with the seated pose) ----------------
def placed(cand, m):
    return xf(m, T4(cand["P"], cand["t"]))

def occluded_frac(cand, region_xy, z0, sign, region_area):
    """Fraction of region (device-frame xy CrossSection-like polygon given as Manifold prism) covered by
    material in front of the device face at device-frame z0 looking along sign*z."""
    part = cand["part"]
    prism = region_xy.translate([0, 0, z0 if sign > 0 else z0 - 400])
    hit = part ^ placed(cand, prism)
    if hit.volume() <= 1e-6: return 0.0
    back = xf(hit, np.linalg.inv(T4(cand["P"], cand["t"])))
    return min(1.0, back.project().area() / region_area)

def poly_prism(poly, height):
    from manifold3d import CrossSection
    from shapely.geometry.polygon import orient
    xy = np.asarray(orient(poly, 1.0).exterior.coords)[:-1]     # CCW, or the extrusion is empty
    return CrossSection([xy]).extrude(height)

def rrect_prism(w, h, r, height):
    r = min(r, w / 2 - 0.01, h / 2 - 0.01)
    c = Manifold.cylinder(height, r, circular_segments=48)
    return Manifold.batch_hull([c.translate([sx * (w / 2 - r), sy * (h / 2 - r), 0]) for sx in (-1, 1) for sy in (-1, 1)])

def g6_check(spec, cand):
    part = cand["part"]; eps = 0.01
    if spec == "duo-tombstone":
        return {"pass": True, "note": "no G6 for this spec"}
    if spec == "watch-phone":
        T = D.W12["T"]; gw, gh = D.W12["glass"]
        glass = poly_prism(D.watch_outline().buffer(-(D.W12['W'] - gw) / 2), 400)
        best = None
        for s in (1, -1):
            occ = occluded_frac(cand, glass, s * T / 2 + 0.2 * s, s, glass.project().area())
            for cx_s in (1, -1):
                for cy_s in (1, -1):
                    cz = s * (D.W12["crown_z_from_back"] - T / 2)
                    x0 = cx_s * D.W12["W"] / 2
                    cyl = Manifold.cylinder(4.0, D.W12["crown_d"] / 2, circular_segments=48)
                    cyl = cyl.rotate([0, 90 * cx_s, 0]).translate([x0, cy_s * D.W12["crown_y"], cz])
                    crown_hit = (part ^ placed(cand, cyl)).volume()
                    # crown (2.27 mm, minus the 1 mm snap allowance) must also clear the insertion path (+z world)
                    cr = Manifold.cylinder(max(0.01, D.W12["crown_protrude"] - SNAP), D.W12["crown_d"] / 2 + CLR,
                                           circular_segments=48).rotate([0, 90 * cx_s, 0]).translate(
                        [x0, cy_s * D.W12["crown_y"], cz])
                    crw = placed(cand, cr); b = crw.bounding_box()
                    sweep = Manifold.batch_hull([crw, crw.translate([0, 0, 400])])
                    path_hit = (part ^ sweep).volume()
                    ok = occ <= 0.10 and crown_hit <= eps and path_hit <= eps
                    r = dict(pass_=ok, screen_occluded=round(occ, 3), crown_material_mm3=round(crown_hit, 3),
                             crown_path_mm3=round(path_hit, 3), screen_sign=s, crown=(cx_s, cy_s))
                    key = (ok, -occ, -crown_hit - path_hit)
                    if best is None or key > best[0]: best = (key, r)
        r = best[1]; r["pass"] = r.pop("pass_")
        r["fail"] = None if r["pass"] else ("screen covered" if r["screen_occluded"] > 0.10 else
                                            "crown blocked" if r["crown_material_mm3"] > eps else "crown can't slide in")
        return r
    if spec == "brick-case":
        I = D.I18; T = I["T"]
        glass = poly_prism(D.iphone_outline().buffer(-(I["W"] - I["glass"][0]) / 2), 400)
        best = None
        for s in (1, -1):
            occ = occluded_frac(cand, glass, s * T / 2 + 0.2 * s, s, glass.project().area())
            for ys in (1, -1):
                for xs in (1, -1):
                    # camera plateau footprint (full width x 55.53 from the top), looking out of the back
                    plat = Manifold.cube([I["W"] - 2, I["plateau_len"] - 1, 400]).translate(
                        [-(I["W"] - 2) / 2, -(I["plateau_len"] - 1) / 2, 0])
                    plat = plat.translate([0, ys * (I["H"] / 2 - I["plateau_len"] / 2), 0])
                    pocc = occluded_frac(cand, plat, -s * T / 2 - 0.2 * s, -s, plat.project().area())
                    lens_hit = 0.0
                    for (x, y), d in [(p, I["lens_d"]) for p in I["lenses"]] + [(p, I["small_d"]) for p in I["small"]]:
                        lx = xs * (I["W"] / 2 - x); ly = ys * (I["H"] / 2 - y)
                        c = Manifold.cylinder(400, d / 2, circular_segments=48).translate([lx, ly, 0])
                        c = c.translate([0, 0, -s * T / 2 - (400 if s > 0 else 0)])
                        lens_hit += (part ^ placed(cand, c)).volume()
                    ok = occ <= 0.10 and pocc <= 0.01 and lens_hit <= eps
                    r = dict(pass_=ok, screen_occluded=round(occ, 3), plateau_occluded=round(pocc, 3),
                             lens_material_mm3=round(lens_hit, 2), screen_sign=s, top=ys, cam_side=xs)
                    key = (ok, -(occ > 0.10), -lens_hit, -pocc, -occ)
                    if best is None or key > best[0]: best = (key, r)
        r = best[1]; r["pass"] = r.pop("pass_")
        r["fail"] = None if r["pass"] else ("screen covered" if r["screen_occluded"] > 0.10 else "cameras covered")
        return r
    if spec == "duo-gameboy":
        d = D.DUO_OPEN; face = poly_prism(D._corner_outline(d["W"], d["H"], D.DUO_CORNER), 400)
        occs = {s: occluded_frac(cand, face, s * d["T"] / 2 + 0.2 * s, s, face.project().area()) for s in (1, -1)}
        s = min(occs, key=occs.get); occ = occs[s]
        return {"pass": occ <= 0.10, "screen_occluded": round(occ, 3), "screen_sign": s,
                "fail": None if occ <= 0.10 else "screen covered"}
    if spec == "duck-charger":
        R = D.MAGSAFE["D"] / 2; T = D.MAGSAFE["T"]; ways = []
        for k in range(36):
            a = math.radians(10 * k)
            rod = Manifold.cylinder(400, 1.5, circular_segments=24).rotate([0, 90, 0]).rotate([0, 0, 10 * k]).translate(
                [(R - 0.5) * math.cos(a), (R - 0.5) * math.sin(a), 0])
            if (part ^ placed(cand, rod)).volume() <= eps:
                ways.append(f"radial {10*k}deg"); break
            rel = Manifold.cylinder(8.0, 2.1, circular_segments=24).rotate([0, 90, 0]).rotate([0, 0, 10 * k]).translate(
                [(R - 0.5) * math.cos(a), (R - 0.5) * math.sin(a), 0])
            if (part ^ placed(cand, rel)).volume() <= eps:
                ex = (R + 7.5)
                down = Manifold.cylinder(400, 1.5, circular_segments=24).translate(
                    [ex * math.cos(a), ex * math.sin(a), -400])
                if (part ^ placed(cand, down)).volume() <= eps:
                    ways.append(f"radial+down {10*k}deg"); break
        return {"pass": bool(ways), "cable_path": ways[0] if ways else None, "fail": None if ways else "no cable exit"}
    return {"pass": False, "fail": "unknown spec"}

# ---------------- reported checks ----------------
def c_checks(spec, tm, best):
    out = {}
    try:
        n = 4000
        pts, fi = trimesh.sample.sample_surface(tm, n, seed=7)
        dirs = -tm.face_normals[fi]
        locs, ri, _ = tm.ray.intersects_location(pts + dirs * 1e-3, dirs, multiple_hits=False)
        th = np.linalg.norm(locs - pts[ri], axis=1)
        out["C1_wall_p1_mm"] = round(float(np.percentile(th, 1)), 2) if len(th) else None
        out["C1_pass"] = bool(len(th) and np.percentile(th, 1) >= 1.2)
    except Exception as e:
        out["C1_error"] = str(e)[:80]
    fn = tm.face_normals; fa = tm.area_faces; zmin = tm.bounds[0][2]
    cz = tm.triangles_center[:, 2]
    down = (fn[:, 2] < -math.cos(math.radians(45))) & (cz > zmin + 0.2)
    out["C2_overhang_pct"] = round(100 * float(fa[down].sum() / fa.sum()), 1)
    if spec in ("duo-tombstone", "duck-charger") and best is not None:
        try:
            Q = best["Q"]; part_mass = tm.volume * 1.24e-3 * 0.3
            com_p = Q @ tm.center_mass
            # device COM = centre of the seated proxy (world frame of the search)
            pb = bounds(xf(proxy_for(spec, CLR), T4(best["P"], best["t"])))
            dev_com = (pb[0] + pb[1]) / 2
            dev_mass = 254.0 if spec == "duo-tombstone" else 211.0   # duck: an iPhone 18 Pro on the puck; puck mass ignored
            com = (com_p * part_mass + dev_com * dev_mass) / (part_mass + dev_mass)
            # back to print frame (z up as exported)
            com0 = Q.T @ com
            base = tm.vertices[tm.vertices[:, 2] < zmin + 0.3][:, :2]
            from shapely.geometry import MultiPoint, Point
            hull = MultiPoint([tuple(p) for p in base]).convex_hull
            out["C3_stable"] = bool(hull.buffer(0.01).contains(Point(com0[0], com0[1])))
        except Exception as e:
            out["C3_error"] = str(e)[:80]
    ext = tm.bounds[1] - tm.bounds[0]
    if spec == "brick-case" and best is not None:
        out["C4_antenna_mm_beyond_phone"] = round(float(max(ext) - D.I18["H"]), 1)
        out["C4_pass"] = bool(max(ext) - D.I18["H"] >= 15)
    if spec == "watch-phone":
        out["C4_extent_beyond_watch_height_mm"] = round(float(max(ext) - D.W12["H"]), 1)
    return out

FAIL_TEXT = {"G1": "doesn't compile", "G2": "not one solid", "G3": "too big for bed"}

def grade(spec, outdir, time_cap=900):
    t0 = time.time(); res = {"spec": spec, "dir": outdir}
    stl, why = reexport(outdir)
    res["G1"] = stl is not None; res["G1_note"] = why
    if not res["G1"]:
        res.update(FIT=False, fail_gate="G1", fail_text=FAIL_TEXT["G1"]); return res
    tm = trimesh.load(stl, force="mesh")
    agent = os.path.join(outdir, "model.stl")
    if os.path.exists(agent):
        try:
            av = trimesh.load(agent, force="mesh").volume
            res["agent_stl_volume_diff_pct"] = round(100 * abs(av - tm.volume) / max(1e-9, abs(tm.volume)), 2)
        except Exception as e:
            res["agent_stl_volume_diff_pct"] = f"unreadable: {str(e)[:60]}"
    else:
        res["agent_stl_volume_diff_pct"] = "agent wrote no model.stl"
    bodies = tm.split(only_watertight=False)
    res["bodies"] = len(bodies); res["watertight"] = bool(tm.is_watertight)
    res["winding"] = bool(tm.is_winding_consistent); res["volume_mm3"] = round(float(tm.volume), 1)
    res["G2"] = bool(tm.is_watertight and tm.is_winding_consistent and tm.volume > 0 and len(bodies) == 1)
    ext = sorted((tm.bounds[1] - tm.bounds[0]).tolist()); res["extents"] = [round(e, 1) for e in ext]
    res["G3"] = all(a <= b + 1e-6 for a, b in zip(ext, sorted(BED)))
    for g in ("G2", "G3"):
        if not res[g]:
            res.update(FIT=False, fail_gate=g, fail_text=FAIL_TEXT[g])
    if not res["G2"]:
        res.update(G4=None, G5=None, G6=None); res["grade_s"] = round(time.time() - t0, 1); return res
    part = to_m(tm)
    best, tried, reasons, nbool = search(spec, tm, part, t0 + time_cap)
    res["search"] = {"orientations_tried": tried, "rejections": reasons}
    if best is None:
        res.update(G4=False, G5=False, G6=False, fit_detail=None)
    else:
        res["G4"] = best["g4"]; res["G5"] = best["g5"]; res["G6"] = bool(best["g6"]["pass"])
        res["fit_detail"] = {"pose": best["label"], "gaps_mm": best["gaps"], "loose_sides": best["loose"],
                             "inside": best["inside"], "g6": {k: v for k, v in best["g6"].items()},
                             "extra": {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in (best["extra"] or {}).items()}}
    if "fail_gate" not in res:
        for g, txt in (("G4", "device doesn't go in"), ("G5", "too loose"), ("G6", None)):
            if not res[g]:
                if g == "G6": txt = best["g6"].get("fail") or "opening blocked"
                if g == "G4" and best is not None and not best["inside"]: txt = "device not held"
                res.update(FIT=False, fail_gate=g, fail_text=txt); break
        else:
            res.update(FIT=True, fail_gate=None, fail_text=None)
    res.update(c_checks(spec, tm, best))
    res["grade_s"] = round(time.time() - t0, 1)
    return res

if __name__ == "__main__":
    spec, outdir = sys.argv[1], sys.argv[2]
    r = grade(spec, outdir)
    js = json.dumps(r, indent=1, default=str)
    if "--json" in sys.argv: open(sys.argv[sys.argv.index("--json") + 1], "w").write(js)
    print(js)
