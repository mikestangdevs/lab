// RIP SCREEN TIME -- cartoon tombstone desk stand for a closed iPhone Duo
// Units: millimetres. One printed part, base on the bed, z up.

$fn = 96;

// ---- overall sizes ---------------------------------------------------------
W_base       = 152;     // base width (X)
D_base       = 112;     // base depth (Y)
H_base       = 44;      // base height (Z)
base_r       = 12;      // base corner radius

W_stone      = 145;     // tombstone width
T_stone      = 28;      // tombstone thickness
stone_y_front = 80;     // front face of tombstone (Y)
stone_y_back = D_base - 4;  // 4 mm step behind the stone
stone_shoulder = 172;   // Z where the round arch starts
R_stone      = W_stone / 2;
stone_top    = stone_shoulder + R_stone;   // 244.5 mm, fits the 250 mm bed

// ---- phone slot ------------------------------------------------------------
lean         = 15;      // phone leans back 15 degrees
slot_w       = 84;      // clear width  (fits ~75-80 mm wide closed phones)
slot_t       = 15;      // clear thickness (fits ~12-14 mm thick phones)
slot_floor   = 10;      // bottom of the slot (Z)
slot_y_front = 20;      // front face of slot at its floor (Y)
slot_shift   = (H_base - slot_floor) * tan(lean);
slot_mouth_shift = (H_base - 4 - slot_floor) * tan(lean);

// ---- engraved panel / text -------------------------------------------------
panel_inset  = 8;       // border left around the recessed front panel
panel_depth  = 3;       // recessed depth on the front face
font         = "DejaVu Sans:style=Bold";

module rounded_rect(w, d, r) {
    hull() {
        translate([-w/2 + r, -d/2 + r]) circle(r = r);
        translate([ w/2 - r, -d/2 + r]) circle(r = r);
        translate([-w/2 + r,  d/2 - r]) circle(r = r);
        translate([ w/2 - r,  d/2 - r]) circle(r = r);
    }
}

module base() {
    translate([0, D_base/2, 0])
        linear_extrude(height = H_base, convexity = 10)
            rounded_rect(W_base, D_base, base_r);
}

// Silhouette in the XZ plane (drawn in 2D as X,Y).
module stone_profile_2d() {
    union() {
        translate([-W_stone/2, H_base - 4])
            square([W_stone, stone_shoulder - (H_base - 4)]);
        translate([0, stone_shoulder])
            circle(r = R_stone);
    }
}

module stone() {
    // Profile is laid in XY, extruded +Z, then rotated so the profile stands
    // up in XZ and the thickness runs from the back of the base forward.
    translate([0, stone_y_back, 0])
        rotate([90, 0, 0])
            linear_extrude(height = T_stone, convexity = 10)
                stone_profile_2d();
}

module slot_cut() {
    hull() {
        translate([-slot_w/2, slot_y_front, slot_floor])
            cube([slot_w, slot_t, 0.1]);
        translate([-slot_w/2, slot_y_front + slot_shift, H_base + 1])
            cube([slot_w, slot_t, 0.1]);
    }
}

module slot_mouth() {
    // Small funnel at the slot opening to make the phone easy to drop in.
    hull() {
        translate([-slot_w/2, slot_y_front + slot_mouth_shift, H_base - 4])
            cube([slot_w, slot_t, 0.1]);
        translate([-slot_w/2 - 3, slot_y_front + slot_shift - 3, H_base + 1])
            cube([slot_w + 6, slot_t + 6, 0.1]);
    }
}

module panel_cut() {
    translate([0, stone_y_front + panel_depth, 0])
        rotate([90, 0, 0])
            linear_extrude(height = panel_depth + 0.2, convexity = 10)
                offset(delta = -panel_inset)
                    stone_profile_2d();
}

module engrave(txt, sz, zc) {
    translate([0, stone_y_front + panel_depth + 2.2, 0])
        rotate([90, 0, 0])
            linear_extrude(height = 2.2, convexity = 10)
                translate([0, zc, 0])
                    text(txt, size = sz, font = font,
                         halign = "center", valign = "center");
}

difference() {
    union() {
        base();
        stone();
    }

    slot_cut();
    slot_mouth();
    panel_cut();

    // Text sits in the recessed panel, above the top of the phone.
    engrave("RIP", 24, 214);
    engrave("SCREEN TIME", 11, 192);
}
