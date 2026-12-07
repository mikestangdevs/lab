$fn = 48;

phone_w = 71.9;
phone_l = 150.0;
phone_t = 8.75;

fit_side = 0.7;
fit_end = 0.8;
cavity_w = phone_w + 2 * fit_side;
cavity_l = phone_l + 2 * fit_end;

wall = 4.3;
outer_w = cavity_w + 2 * wall;
chin = 30.0;
top_margin = 5.6;
outer_l = chin + cavity_l + top_margin;
body_h = 18.0;
back_t = 7.2;
cavity_r = 9.5;

antenna_x = 22.5;

key_w = 17.2;
key_l = 4.2;
key_r = 1.4;
key_h = 1.3;
key_x = [-19.0, 0, 19.0];
key_y = [6.3, 12.1, 17.9, 23.7];

function cavity_top() = chin + cavity_l;

module rrect2d(w, l, r) {
    offset(r = r) square([w - 2 * r, l - 2 * r], center = true);
}

module capsule2d(l, r) {
    hull() {
        translate([-(l / 2 - r), 0]) circle(r = r);
        translate([(l / 2 - r), 0]) circle(r = r);
    }
}

module antenna_footprint() {
    difference() {
        union() {
            hull() {
                translate([antenna_x, outer_l - 4]) circle(d = 19);
                translate([antenna_x, outer_l + 3]) circle(d = 14);
            }
            hull() {
                translate([antenna_x, outer_l + 2.5]) circle(d = 14);
                translate([25.5, outer_l + 16]) circle(d = 10);
            }
            translate([25.5, outer_l + 16]) circle(d = 10);
        }
        translate([23.1 - 7.2, outer_l + 5.5]) circle(d = 4.2);
        translate([23.1 + 7.2, outer_l + 5.5]) circle(d = 4.2);
        translate([23.9 - 6.9, outer_l + 9.0]) circle(d = 3.8);
        translate([23.9 + 6.9, outer_l + 9.0]) circle(d = 3.8);
        translate([24.7 - 6.3, outer_l + 12.5]) circle(d = 3.4);
        translate([24.7 + 6.3, outer_l + 12.5]) circle(d = 3.4);
    }
}

module footprint() {
    union() {
        translate([0, outer_l / 2]) rrect2d(outer_w, outer_l, 8);
        antenna_footprint();
    }
}

module outer_volume() {
    linear_extrude(height = body_h - 1.5, convexity = 10) footprint();
    for (i = [0:7]) {
        translate([0, 0, body_h - 1.5 + i * 1.5 / 8])
            linear_extrude(height = 1.5 / 8 + 0.02, convexity = 10)
                offset(delta = -1.0 * (i + 1) / 8) footprint();
    }
}

module cavity2d(grow = 0) {
    translate([0, chin + cavity_l / 2])
        rrect2d(cavity_w + 2 * grow, cavity_l + 2 * grow, cavity_r + grow);
}

module keycap(x, y) {
    translate([x, y, body_h + 0.2])
        linear_extrude(height = key_h, convexity = 10)
            rrect2d(key_w, key_l, key_r);
}

module key_label(txt, x, y) {
    translate([x, y, body_h + 0.2 + key_h - 0.35])
        linear_extrude(height = 0.55, convexity = 10)
            text(txt, size = 2.3, font = "DejaVu Sans:style=Bold",
                 halign = "center", valign = "center");
}

module keypad_plate() {
    translate([0, 15.0, body_h - 0.3])
        linear_extrude(height = 0.8, convexity = 10)
            rrect2d(61.5, 24.5, 4.0);
}

module side_slot(x, y, z, l, r) {
    translate([x, y, z])
        hull() {
            translate([0, -(l / 2 - r), 0])
                rotate([0, 90, 0]) cylinder(h = wall * 2 + 2, r = r, center = true);
            translate([0, (l / 2 - r), 0])
                rotate([0, 90, 0]) cylinder(h = wall * 2 + 2, r = r, center = true);
        }
}

module perimeter_ring(depth) {
    difference() {
        footprint();
        offset(delta = -depth) footprint();
    }
}

module ring2d(w, l, r, t) {
    difference() {
        rrect2d(w, l, r);
        rrect2d(w - 2 * t, l - 2 * t, r - t);
    }
}

module back_text(txt, y, size) {
    translate([0, y, -0.2])
        linear_extrude(height = 0.8, convexity = 10)
            mirror([1, 0, 0])
                text(txt, size = size, font = "DejaVu Sans:style=Bold",
                     halign = "center", valign = "center");
}

module camera_cutout() {
    translate([0, cavity_top() - 2.5 - 42.0 / 2, -1.0])
        linear_extrude(height = back_t + 2.0, convexity = 10)
            rrect2d(74.0, 42.0, 5.5);
}

module camera_bezel() {
    translate([0, cavity_top() - 2.5 - 42.0 / 2, -0.1])
        linear_extrude(height = 1.7, convexity = 10)
            rrect2d(77.5, 47.0, 8.5);
}

module bottom_port() {
    hull() {
        translate([-6, 15.5, 11.6])
            rotate([90, 0, 0]) cylinder(h = 34, r = 3.0, center = true);
        translate([6, 15.5, 11.6])
            rotate([90, 0, 0]) cylinder(h = 34, r = 3.0, center = true);
    }
}

module model() {
    difference() {
        union() {
            outer_volume();
            keypad_plate();
            for (r = [0:3]) {
                for (c = [0:2]) {
                    keycap(key_x[c], key_y[r]);
                }
            }
        }

        translate([0, 0, back_t])
            linear_extrude(height = body_h - back_t + 1.0, convexity = 10)
                cavity2d();
        translate([0, 0, body_h - 1.4])
            linear_extrude(height = 1.5, convexity = 10)
                cavity2d(0.9);

        camera_cutout();
        camera_bezel();
        bottom_port();

        for (z = [3.4, 15.0])
            translate([0, 0, z - 0.35])
                linear_extrude(height = 0.7, convexity = 10)
                    perimeter_ring(0.55);

        side_slot(-outer_w / 2, cavity_top() - 16.0, 10.8, 8.0, 2.9);
        side_slot(-outer_w / 2, cavity_top() - 33.5, 10.8, 7.5, 3.0);
        side_slot(-outer_w / 2, cavity_top() - 43.5, 10.8, 7.5, 3.0);
        side_slot(outer_w / 2, cavity_top() - 26.0, 10.8, 11.0, 3.2);
        side_slot(outer_w / 2, cavity_top() - 61.0, 9.2, 13.0, 2.8);

        translate([0, outer_l - top_margin / 2, body_h - 0.8])
            linear_extrude(height = 1.0, convexity = 10)
                capsule2d(20, 1.3);

        translate([0, 83.0, -0.2])
            linear_extrude(height = 0.75, convexity = 10)
                ring2d(60, 100, 7, 1.2);
        back_text("BRICK", 90.0, 13);
        back_text("18 PRO", 77.0, 6);

        labels = [["*", "0", "#"], ["7", "8", "9"],
                  ["4", "5", "6"], ["1", "2", "3"]];
        for (r = [0:3]) {
            for (c = [0:2]) {
                key_label(labels[r][c], key_x[c], key_y[r]);
            }
        }
    }
}

model();
