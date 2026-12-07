"""Writes reference SCAD models (should FIT) and broken variants (must fail a named gate) for the grader self-test.
Each model is hand-written from the same Apple numbers the grader uses; variants change one thing."""
import os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else "cases"

def watch(c=0.4, window=True, crown=True, ct=None):
    ct = c if ct is None else ct
    return f"""$fn=64; W=40.28; H=46.38; T=9.7; c={c}; ct={ct};
wy=10; zb=3;
difference(){{
  union(){{ translate([-25,-40,0]) cube([50,80,16]);
           translate([-22.8,39,8]) rotate([-90,0,0]) cylinder(d=4,h=15); }}
  translate([-(W/2+c), wy-H/2-c, zb-ct]) cube([W+2*c, 60, T+2*ct]);
  {"translate([-18,wy-21,12]) cube([36,42,10]);" if window else ""}
  {"translate([W/2-1, wy+8.26-4.2, zb+5.07-4.2]) cube([10, 40, 8.4]);" if crown else ""}
  for(i=[0:5]) translate([-12+i*4.8,-36,15]) cube([2,12,3]);
}}
"""

def tomb(t=12.1, w=85.1):
    return f"""$fn=96;
difference(){{
  union(){{ translate([-65,-25,0]) cube([130,50,70]); translate([0,0,70]) rotate([90,0,0]) cylinder(r=65,h=50,center=true); }}
  translate([0,5,12]) rotate([-15,0,0]) translate([-{w}/2,-{t}/2,0]) cube([{w},{t},250]);
}}
"""

def brick(off=0.3, plateau=True):
    return f"""$fn=64; W=71.85; H=150.01; T=8.75; o={off}; wall=2.4; back=2;
module ol(d) {{ offset(r=d) offset(r=4) offset(delta=-4) square([W,H],center=true); }}
difference(){{
  union(){{
    translate([0,0,0]) linear_extrude(back+T+0.6) offset(r=wall) ol(o);
    translate([W/2-10, H/2, (back+T)/2]) rotate([-90,0,0]) cylinder(d=10,h=30);
  }}
  translate([0,0,back]) linear_extrude(50) ol(o);
  {"translate([-(W-1)/2, H/2-57, -1]) cube([W-1, 60, back+2]);" if plateau else ""}
}}
"""

def duck(d=56.7, channel=True):
    return f"""$fn=128;
module pf() translate([0,-10,40]) rotate([60,0,0]) children();
difference(){{
  union(){{ translate([-45,-30,0]) cube([90,60,70]); translate([0,22,72]) sphere(20); }}
  pf() translate([-150,-150,0]) cube([300,300,300]);
  pf() translate([0,0,-5.6]) cylinder(d={d}, h=10);
  {"pf() translate([0,0,-2.8]) rotate([0,90,0]) cylinder(d=4,h=80);" if channel else ""}
}}
"""

def gameboy(off=0.3, cover=False):
    top = 2 + 5.48 + 0.6 + (3 if cover else 0)
    if not cover:
        pocket = "translate([0,0,2]) linear_extrude(20) ol(o);"
    else:   # slide-in from +y under a cover plate with a small window (covers most of the screen)
        pocket = ("translate([0,0,2]) linear_extrude(5.48+0.6) union(){ ol(o); translate([0,40,0]) ol(o); } "
                  "translate([0,0,1]) cube([100,50,40],center=true);")
    return f"""$fn=64; W=164.6; H=117.8; o={off};
module ol(d) {{ offset(r=d) offset(r=6) square([W-12,H-12],center=true); }}
difference(){{
  union(){{
    linear_extrude({top}) offset(r=4) ol(o);
    for(s=[-1,1]) translate([s*(W/2+6),0,{top}-18]) rotate([90,0,0]) cylinder(r=18,h=H*1.1,center=true);
  }}
  {pocket}
  translate([0,0,-100]) cube([400,400,200],center=true);
}}
"""

CASES = {
  "watch-phone/ref": (watch(), "FIT"), "watch-phone/small": (watch(c=-0.5), "G4"),
  "watch-phone/loose": (watch(ct=2.0), "G5"), "watch-phone/noscreen": (watch(window=False), "G6"),
  "watch-phone/nocrown": (watch(crown=False), "G6"),
  "watch-phone/syntax": (watch().replace("difference(){", "difference({", 1), "G1"),
  "watch-phone/twobodies": (watch() + "translate([80,0,0]) cube(10);", "G2"),
  "watch-phone/huge": (watch() + "translate([0,-40,0]) cube([10,300,5]);", "G3"),
  "duo-tombstone/ref": (tomb(), "FIT"), "duo-tombstone/small": (tomb(t=10.8), "G4"),
  "duo-tombstone/loose": (tomb(t=16.0), "G5"),
  "brick-case/ref": (brick(), "FIT"), "brick-case/small": (brick(off=-0.5), "G4"),
  "brick-case/loose": (brick(off=2.5), "G5"), "brick-case/noplateau": (brick(plateau=False), "G6"),
  "duck-charger/ref": (duck(), "FIT"), "duck-charger/small": (duck(d=55.4), "G4"),
  "duck-charger/loose": (duck(d=60.0), "G5"), "duck-charger/nochannel": (duck(channel=False), "G6"),
  "duo-gameboy/ref": (gameboy(), "FIT"), "duo-gameboy/small": (gameboy(off=-0.5), "G4"),
  "duo-gameboy/loose": (gameboy(off=2.5), "G5"), "duo-gameboy/covered": (gameboy(cover=True), "G6"),
}
import json
exp = {}
for k, (src, want) in CASES.items():
    d = os.path.join(OUT, k.replace("/", "__")); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "model.scad"), "w").write(src); exp[k] = want
json.dump(exp, open(os.path.join(OUT, "expected.json"), "w"), indent=1)
print(len(exp), "cases")
