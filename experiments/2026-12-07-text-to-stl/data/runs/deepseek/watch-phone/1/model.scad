$fn = 48;
$fa = 2;
$fs = 0.4;

watch_w = 39.0;
watch_h = 46.0;
watch_d = 9.7;
watch_clear = 0.4;
front_recess = 3.2;
sensor_opening_d = 28.0;

body_w = 54.0;
body_h = 116.0;
body_d = 14.5;
body_r = 4.0;
body_edge = 1.2;

pocket_w = watch_w + 2*watch_clear;
pocket_r = 9.8;
pocket_bottom = body_h/2 - watch_h - watch_clear;
pocket_floor_z = body_d - front_recess - watch_d;
pocket_top = body_h/2 + 4.0;
watch_center_y = body_h/2 - watch_clear - watch_h/2;

pocket_relief_x0 = pocket_w/2 - 0.9;
pocket_relief_x1 = 22.6;
pocket_relief_bottom = 29.5;
pocket_relief_r = 3.0;

scoop_x0 = 22.2;
scoop_x1 = body_w/2 + 0.5;
scoop_bottom = 29.5;
scoop_top = 52.0;
scoop_z0 = 2.2;
scoop_z1 = body_d + 1.0;
scoop_r = 3.0;

key_w = 11.5;
key_h = 7.2;
key_gap_x = 3.0;
key_gap_y = 2.4;
key_r = 2.2;
key_rise = 0.8;
keypad_bottom = -49.0;
key_font = 3.5;
labels = [["*","0","#"],["7","8","9"],["4","5","6"],["1","2","3"]];

grille_y = 1.0;
grille_panel_w = 31.0;
grille_panel_h = 7.2;
grille_panel_r = 3.4;
grille_panel_depth = 0.55;
grille_hole_d = 1.25;
grille_hole_depth = 2.4;
grille_dx = 3.35;
grille_dy = 2.7;

antenna_x = -23.4;
antenna_thick = 6.0;

module rounded_rect_2d(w, h, r) {
  hull() {
    translate([-w/2+r, -h/2+r]) circle(r=r);
    translate([ w/2-r, -h/2+r]) circle(r=r);
    translate([-w/2+r,  h/2-r]) circle(r=r);
    translate([ w/2-r,  h/2-r]) circle(r=r);
  }
}

module u_slot_2d(w, h, r) {
  hull() {
    translate([-w/2+r, -h/2+r]) circle(r=r);
    translate([ w/2-r, -h/2+r]) circle(r=r);
    translate([-w/2, h/2]) square([w, 0.02]);
  }
}

module yz_slot(x0, yc, zc, dy, dz, r, dx) {
  translate([x0, yc, zc])
    rotate([0, -90, 0])
      linear_extrude(height=dx)
        rounded_rect_2d(dz, dy, r);
}

module body_solid() {
  union() {
    linear_extrude(height=body_d-body_edge+0.3)
      rounded_rect_2d(body_w, body_h, body_r);
    hull() {
      translate([0, 0, body_d-body_edge])
        linear_extrude(height=0.02)
          rounded_rect_2d(body_w, body_h, body_r);
      translate([0, 0, body_d])
        linear_extrude(height=0.02)
          rounded_rect_2d(body_w-2*body_edge, body_h-2*body_edge, body_r-body_edge);
    }
  }
}

module pocket_cut() {
  translate([0, (pocket_bottom+pocket_top)/2, pocket_floor_z])
    linear_extrude(height=body_d+1.0-pocket_floor_z)
      u_slot_2d(pocket_w, pocket_top-pocket_bottom, pocket_r);
}

module pocket_relief() {
  yz_slot(
    pocket_relief_x0,
    (pocket_relief_bottom+pocket_top)/2,
    (pocket_floor_z+scoop_z1)/2,
    pocket_top-pocket_relief_bottom,
    scoop_z1-pocket_floor_z,
    pocket_relief_r,
    pocket_relief_x1-pocket_relief_x0
  );
}

module control_scoop() {
  yz_slot(
    scoop_x0,
    (scoop_bottom+scoop_top)/2,
    (scoop_z0+scoop_z1)/2,
    scoop_top-scoop_bottom,
    scoop_z1-scoop_z0,
    scoop_r,
    scoop_x1-scoop_x0
  );
}

module sensor_opening() {
  translate([0, watch_center_y, -1.0])
    cylinder(h=pocket_floor_z+1.2, d=sensor_opening_d);
}

module keypad_positive() {
  for (r=[0:3]) {
    for (c=[0:2]) {
      key_x = (c-1)*(key_w+key_gap_x);
      key_y = keypad_bottom + key_h/2 + r*(key_h+key_gap_y);
      translate([key_x, key_y, body_d-0.4])
        linear_extrude(height=key_rise+0.4)
          rounded_rect_2d(key_w, key_h, key_r);
    }
  }
}

module keypad_labels() {
  for (r=[0:3]) {
    for (c=[0:2]) {
      key_x = (c-1)*(key_w+key_gap_x);
      key_y = keypad_bottom + key_h/2 + r*(key_h+key_gap_y);
      label_size = (r == 0 && c != 1) ? 4.2 : key_font;
      translate([key_x, key_y, body_d+key_rise-0.5])
        linear_extrude(height=0.52)
          text(labels[r][c], size=label_size, font="DejaVu Sans:style=Bold", halign="center", valign="center");
    }
  }
}

module speaker_grille() {
  translate([0, grille_y, body_d-grille_panel_depth])
    linear_extrude(height=grille_panel_depth+0.2)
      rounded_rect_2d(grille_panel_w, grille_panel_h, grille_panel_r);
  for (i=[-4:4]) {
    for (j=[-1:1]) {
      translate([i*grille_dx, grille_y+j*grille_dy, body_d-grille_hole_depth])
        cylinder(h=grille_hole_depth+0.3, d=grille_hole_d);
      translate([i*grille_dx, grille_y+j*grille_dy, body_d-grille_panel_depth-0.45])
        cylinder(h=0.5, d1=grille_hole_d, d2=grille_hole_d+0.85);
    }
  }
}

module antenna() {
  linear_extrude(height=antenna_thick) {
    hull() {
      translate([antenna_x, 56.0]) circle(r=3.0);
      translate([antenna_x, 63.0]) circle(r=2.7);
    }
    hull() {
      translate([antenna_x, 62.5]) circle(r=2.05);
      translate([antenna_x, 71.0]) circle(r=1.3);
    }
    translate([antenna_x, 72.0]) circle(r=1.8);
  }
}

difference() {
  union() {
    body_solid();
    keypad_positive();
    antenna();
  }
  pocket_cut();
  pocket_relief();
  control_scoop();
  sensor_opening();
  speaker_grille();
  keypad_labels();
  translate([0, -53.5, body_d-1.6])
    cylinder(h=1.9, d=1.3);
}
