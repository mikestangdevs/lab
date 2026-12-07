// Brick-phone case for an iPhone 18 Pro
// One-piece, printable back-down (case back on the bed, opening facing +Z).
// Units: millimetres.
//
// Phone envelope used for fit (approximate iPhone 18 Pro / 16 Pro class):
//   71.9 W x 150.2 H x 8.8 D
// Clearances: 0.55 mm per side, 0.60 mm per end, 1.00 mm behind screen.
// The screen is completely open; the camera plateau is cleared by a wide window.

$fn = 96;

// ------------------------- phone / case parameters -------------------------
phone_w = 71.9;
phone_h = 150.2;
phone_t = 8.8;

side_clear = 0.55;          // per side
end_clear  = 0.60;          // top and bottom
back_clear = 1.00;          // extra depth in front of screen

back_t      = 6.0;          // thick retro back
inner_w     = phone_w + 2 * side_clear;
inner_h     = phone_h + 2 * end_clear;
inner_r     = 10.5;
inner_depth = phone_t + back_clear;

outer_w     = 80.0;
outer_h     = 160.0;
outer_r     = 14.0;
outer_depth = back_t + inner_depth;

edge_chamfer = 0.8;         // outer front-edge chamfer
lead_in      = 1.2;         // funnel at front opening
lead_in_grow = 0.8;

// ------------------------------ camera window -------------------------------
cam_w  = 68.0;
cam_h  = 47.0;
cam_r  = 8.0;
cam_top = inner_h / 2 - 3.0;
cam_cy  = cam_top - cam_h / 2;

// -------------------------------- antenna -----------------------------------
ant_x = 27.0;
ant_t = 13.2;

// ------------------------------- utilities ----------------------------------
module rrect(w, h, r) {
    hull() {
        translate([-w/2 + r, -h/2 + r]) circle(r = r);
        translate([ w/2 - r, -h/2 + r]) circle(r = r);
        translate([-w/2 + r,  h/2 - r]) circle(r = r);
        translate([ w/2 - r,  h/2 - r]) circle(r = r);
    }
}

module ring_rrect(w, h, r, band) {
    difference() {
        rrect(w, h, r);
        rrect(w - 2*band, h - 2*band, max(0.1, r - band));
    }
}

module antenna_footprint() {
    hull() {
        translate([ant_x, 72]) rrect(22, 16, 6);
        translate([ant_x, 84]) rrect(14, 12, 4);
    }
    hull() {
        translate([ant_x, 82]) rrect(14, 12, 4);
        translate([ant_x, 94]) rrect(10, 10, 3);
    }
    hull() {
        translate([ant_x, 92]) rrect(10, 10, 3);
        translate([ant_x, 104]) rrect(7, 9, 3);
    }
    translate([ant_x, 106]) circle(r = 3.8);
}

module body_outer() {
    linear_extrude(height = outer_depth - edge_chamfer)
        rrect(outer_w, outer_h, outer_r);
    translate([0, 0, outer_depth - edge_chamfer])
        linear_extrude(
            height = edge_chamfer,
            scale = [(outer_w - 2*edge_chamfer)/outer_w,
                     (outer_h - 2*edge_chamfer)/outer_h]
        )
        rrect(outer_w, outer_h, outer_r);
}

module antenna() {
    linear_extrude(height = ant_t)
        antenna_footprint();
}

// Openings for the side buttons.  These are deliberately generous so the
// case works with normal button-position tolerances.
button_z0 = back_t;
button_z1 = outer_depth + 2;

module side_slot(side, yc, ylen) {
    x_in  = inner_w/2 - 0.5;
    x_out = outer_w/2 + 1.0;
    if (side < 0)
        translate([-x_out, yc - ylen/2, button_z0])
            cube([x_out - x_in, ylen, button_z1 - button_z0]);
    else
        translate([x_in, yc - ylen/2, button_z0])
            cube([x_out - x_in, ylen, button_z1 - button_z0]);
}

module bottom_opening(xc, w, z0, z1) {
    translate([xc - w/2, -outer_h/2 - 1, z0])
        cube([w, (outer_h - inner_h)/2 + 1.5, z1 - z0]);
}

// --------------------------- decorative brick back ---------------------------
module back_details() {
    // Recessed outline of the old phone's "screen".
    translate([0, 8, -0.1])
        linear_extrude(height = 0.7)
            ring_rrect(52, 18, 4, 1.5);

    // A shallow slot above it, like an earpiece.
    translate([0, 21.0, -0.1])
        linear_extrude(height = 0.7)
            rrect(16, 2.6, 1.2);

    // 3 x 4 keypad, recessed into the back.
    key_w = 13.0;
    key_h = 7.2;
    key_r = 1.6;
    key_depth = 0.6;
    for (row = [0 : 3]) {
        for (col = [-1 : 1]) {
            translate([col * 15.0, -20.0 - row * 10.0, -0.1])
                linear_extrude(height = key_depth + 0.1)
                    rrect(key_w, key_h, key_r);
        }
    }
}

// ---------------------------------- build ------------------------------------
difference() {
    union() {
        body_outer();
        antenna();
    }

    // Main phone cavity, open at the screen side.
    translate([0, 0, back_t])
        linear_extrude(height = outer_depth - back_t + 2)
            rrect(inner_w, inner_h, inner_r);

    // Chamfered lead-in around the screen opening.
    translate([0, 0, outer_depth - lead_in])
        linear_extrude(height = lead_in + 2)
            rrect(inner_w + 2*lead_in_grow,
                  inner_h + 2*lead_in_grow,
                  inner_r + lead_in_grow);

    // Wide camera window through the back (clears the full camera island).
    translate([0, cam_cy, -1])
        linear_extrude(height = back_t + 2)
            rrect(cam_w, cam_h, cam_r);

    // Side button openings.
    // left: action button + volume rocker
    side_slot(-1,  44, 12);
    side_slot(-1,  18, 32);
    // right: power + camera control
    side_slot( 1,  28, 20);
    side_slot( 1,  -9, 18);

    // USB-C opening.
    bottom_opening(0, 15, back_t - 0.5, back_t + 6.5);

    // Bottom speaker / microphone slots.
    for (x = [-22, -18, -14, 14, 18, 22])
        bottom_opening(x, 3.0, back_t + 1.0, back_t + 4.2);

    // Retro back decoration.
    back_details();
}
