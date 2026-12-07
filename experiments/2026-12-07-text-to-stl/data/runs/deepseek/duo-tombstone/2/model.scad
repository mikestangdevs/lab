$fn = 96;

theta       = 15;
W           = 150;
H           = 150;
t           = 40;
R           = W / 2;

base_w      = 176;
base_d      = 100;
base_h      = 16;
base_r      = 16;
base_cy     = 38;

slot_w      = 100;
slot_gap    = 16.5;
slot_y0     = 18;
slot_z0     = 90;
slot_depth  = 110;

engrave_d   = 2.2;

module tombstone_profile() {
    translate([-W / 2, 0]) square([W, H - R]);
    translate([0, H - R]) circle(r = R);
}

module tombstone_solid() {
    translate([0, t, 0])
        rotate([90, 0, 0])
            linear_extrude(height = t)
                tombstone_profile();
}

module base_solid() {
    translate([0, base_cy, 0])
        linear_extrude(height = base_h)
            offset(r = base_r)
                square([base_w - 2 * base_r, base_d - 2 * base_r], center = true);
}

module slot_cutter() {
    translate([0, slot_y0, slot_z0])
        rotate([-theta, 0, 0])
            translate([0, -slot_gap / 2, 0])
                cube([slot_w, slot_gap, slot_depth]);
}

module engraving(txt, sz, zc, sp = 1) {
    translate([0, engrave_d, 0])
        rotate([90, 0, 0])
            linear_extrude(height = engrave_d + 0.4)
                translate([0, zc])
                    text(txt, size = sz, font = "DejaVu Sans:style=Bold",
                         halign = "center", valign = "center", spacing = sp);
}

difference() {
    union() {
        tombstone_solid();
        base_solid();
    }

    slot_cutter();

    engraving("RIP", 34, 112, 1.06);
    engraving("SCREEN", 17.5, 80, 1.04);
    engraving("TIME", 17.5, 57.5, 1.04);
}
