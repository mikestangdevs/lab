// Retro phone case for Apple Watch (46mm class). Units: mm.
// Print flat: back on the bed, screen side up. Watch (band removed) slides in
// from the bottom end; crown/button slot is on the right-hand side.
$fn = 48;

// ---- watch dimensions (Series 10/11 46mm class; adjust if yours differs) ----
w_len = 46.0;  w_wid = 39.0;  w_thk = 9.7;
clr   = 0.3;                     // clearance per side
// ---- case ----
wall = 2.4;  back = 2.0;  lip = 1.6;
cw = w_wid + 2*clr;  cl = w_len + 2*clr;  ch = w_thk + 0.9;
W  = cw + 2*wall;
H  = back + ch + lip;
head = 19;  L = cl + head;
rt = 8; rb = 3;                  // top / bottom corner radii
win_w = 35.5; win_h = 42; win_r = 6;
win_cy = cl - clr - w_len/2;

module outline(i=0) {
  hull() {
    for (s=[-1,1]) {
      translate([s*(W/2-rt), L-rt]) circle(r=rt-i);
      translate([s*(W/2-rb), rb])   circle(r=rb-i>0.1 ? rb-i : 0.1);
    }
  }
}
module rrect(w,h,r) { hull() for(sx=[-1,1],sy=[-1,1]) translate([sx*(w/2-r),sy*(h/2-r)]) circle(r=r); }

module body() {
  ch_ = 1.4;
  hull() {
    linear_extrude(H-ch_) outline(0);
    translate([0,0,H-ch_]) linear_extrude(ch_) outline(ch_);
  }
}
module cavity() {
  translate([0,0,back]) linear_extrude(ch)
    hull() {
      translate([-cw/2,-1]) square([cw,1]);
      for (s=[-1,1]) translate([s*(cw/2-4), cl-4]) circle(r=4);
    }
}
module window() {
  translate([0,win_cy,back+ch-0.01]) linear_extrude(lip+2) rrect(win_w,win_h,win_r);
}
module crown_slot() {   // right wall, crown + side button
  y0 = cl - clr - 36; y1 = cl - clr - 4;
  translate([cw/2-1, y0, back+1.2]) cube([wall+3, y1-y0, ch-1.2]);
}
module grille() {
  for (i=[0:4]) translate([0, cl + 9 + i*2.6, H-3.5])
    linear_extrude(5) hull() for(s=[-1,1]) translate([s*7,0]) circle(d=1.4,$fn=16);
}
module ribs() {  // tiny crush ribs to hold the watch in
  for (s=[-1,1]) translate([s*(cw/2+0.55-0.45+0.0), 6, back+1]) cylinder(r=1, h=ch-2, $fn=16);
}
module antenna() {
  ax = W/2 - rt;
  translate([ax, L-4, 3]) rotate([-90,0,0]) cylinder(r1=3.2, r2=2.0, h=26);
  translate([ax, L+22, 3]) sphere(r=2.9);
}

intersection() {
  union() {
    difference() {
      body();
      cavity(); window(); crown_slot(); grille();
    }
    ribs();
    antenna();
  }
  translate([-100,-100,0]) cube([200,300,100]);   // flat bottom
}
