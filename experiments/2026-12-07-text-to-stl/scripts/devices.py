"""Device proxies built only from Apple's published numbers (see README 'Device data').
Device frame: x = width, y = height (top = +y), z = thickness (screen = +z), origin at the body centre.
Every proxy is grown by `clr` mm on every side (minimum clearance)."""
import numpy as np
from shapely.geometry import Polygon
from manifold3d import Manifold

def _corner_outline(W, H, pts):
    """pts: one corner curve as (dx, dy) insets from the two edges (Apple's point table). Mirrored to all four
    corners; the outline is their convex hull (all these outlines are convex)."""
    P = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            P += [(sx * (W / 2 - dx), sy * (H / 2 - dy)) for dx, dy in pts]
    return Polygon(P).convex_hull

def _hull_of_slices(outline, profile, clr):
    """profile: (z, inset) pairs; z measured in the device frame. Hull of the inset outlines at each z."""
    P = []
    for z, ins in profile:
        o = outline.buffer(clr - ins, join_style=1, resolution=24)
        xy = np.asarray(o.exterior.coords)[:-1]
        P.extend([(x, y, z) for x, y in xy])
    return Manifold.hull_points(np.asarray(P, dtype=np.float64))

# ---------------- Apple Watch Series 12 46 mm (apple-watch-series-12-46mm.pdf p1) ----------------
W12 = dict(W=40.28, H=46.38, T=9.70, glass=(38.60, 44.84), crown_d=7.00, crown_protrude=42.55 - 40.28,
           crown_y=8.26, crown_z_from_back=5.07)
# D table (plan corner of the inner outline, inset 3.66 from both edges at its ends) -> the body outline is that
# curve offset outward by 3.66 mm (D-A and D-I sit exactly 3.66 in from the body edges).
D_TABLE = [(3.66, 17.97), (3.71, 12.95), (3.98, 9.95), (4.65, 7.83), (5.82, 6.12), (7.45, 4.84), (9.49, 4.07),
           (12.31, 3.73), (16.10, 3.66)]
# S table: side profile, Y = inset from the outermost edge, Z = height above the flat back (0 .. 9.70)
S_TABLE = [(6.83, 9.70), (5.61, 9.69), (4.32, 9.60), (3.05, 9.29), (1.86, 8.63), (0.88, 7.61), (0.23, 6.31),
           (0.00, 4.85), (0.23, 3.39), (0.88, 2.09), (1.86, 1.07), (3.05, 0.41), (4.32, 0.10), (5.61, 0.01),
           (6.83, 0.00)]

def watch_outline():
    inner = _corner_outline(W12["W"] - 2 * 3.66, W12["H"] - 2 * 3.66, [(x - 3.66, y - 3.66) for x, y in D_TABLE])
    return inner.buffer(3.66, join_style=1, resolution=32)

def watch_proxy(clr=0.15):
    T = W12["T"]
    prof = [(Z - T / 2 + (clr if Z >= T - 0.02 else -clr if Z <= 0.02 else 0.0), Y) for Y, Z in S_TABLE]
    return _hull_of_slices(watch_outline(), prof, clr)

# ---------------- iPhone 18 Pro (iphone-18-pro.pdf p2) ----------------
I18 = dict(W=71.85, H=150.01, T=8.75, glass=(69.45, 147.61), plateau_len=55.53, plateau_h=2.78, lens_h=2.11,
           lens_d=16.58, small_d=6.90,
           # detail D, measured from the top-left corner of the BACK view (x right, y down)
           lenses=[(14.37, 14.37), (14.37, 33.61), (32.49, 23.99)], small=[(56.03, 13.82), (56.03, 34.16)])
I18_CORNER = [(0.0, 13.90), (0.04, 8.46), (0.92, 3.80), (3.80, 0.92), (8.46, 0.04), (13.90, 0.0)]   # detail A
I18_EDGE = [(0.0, 0.0), (1.50, 0.01), (2.99, 0.15), (4.24, 0.90), (4.29, 1.20), (4.375, 2.61)]       # detail B (z from mid, inset)

def iphone_outline():
    return _corner_outline(I18["W"], I18["H"], I18_CORNER)

def iphone_proxy(clr=0.15):
    prof = []
    for z, ins in I18_EDGE:
        for s in (1, -1):
            zz = s * (z + (clr if z >= 4.3 else 0))
            prof.append((zz, ins))
    return _hull_of_slices(iphone_outline(), prof, clr)

# ---------------- iPhone Duo (iphone-duo.pdf p1-p2) ----------------
DUO_CORNER = [(0.0, 17.31), (0.02, 12.44), (1.00, 7.68), (3.63, 3.62), (7.68, 1.00), (12.44, 0.06), (17.30, 0.0)]  # detail A
DUO_CLOSED = dict(W=84.10, H=117.80, T=11.30)
DUO_OPEN = dict(W=164.60, H=117.80, T=5.48)   # drawing: 2x 5.48 product thickness per half (spec page says 5.2)

def _box_proxy(d, clr):
    o = _corner_outline(d["W"], d["H"], DUO_CORNER)
    return _hull_of_slices(o, [(-d["T"] / 2 - clr, 0.0), (d["T"] / 2 + clr, 0.0)], clr)

def duo_closed_proxy(clr=0.15): return _box_proxy(DUO_CLOSED, clr)
def duo_open_proxy(clr=0.15): return _box_proxy(DUO_OPEN, clr)

# ---------------- MagSafe Charger A2140 ----------------
MAGSAFE = dict(D=55.90, T=5.30, cable_d=2.74, relief_d=3.94)

def puck_proxy(clr=0.15):
    return Manifold.cylinder(MAGSAFE["T"] + 2 * clr, MAGSAFE["D"] / 2 + clr, circular_segments=128).translate(
        [0, 0, -(MAGSAFE["T"] / 2 + clr)])
