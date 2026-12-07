// Handheld-console grips for an unfolded foldable phone (landscape).
// PRINT FRONT-FACE DOWN (as exported: z=0 is the screen side, grips rise in +z).
// All dimensions in mm. ASSUMED phone size -- measure yours and edit these 3:
W = 165;    // unfolded width  (landscape, long side)
H = 122;    // unfolded height (landscape, short side)
T = 5.0;    // unfolded thickness

clr   = 0.3;   // fit clearance per side
t     = 2.2;   // snap-tab wall thickness
lipT  = 1.6;   // lip thickness (first layers on the bed)
lipO  = 1.0;   // how far the lip overlaps the screen edge
Zp    = lipT + T + 0.4;  // pocket height (front plane to rear ledge)
tabL  = 48;    // flexing tab length along the long edges
ledge = 4;     // rear ledge overlap at the short ends
G     = 30;    // total grip height (z)
out   = 22;    // grip width beyond the phone end
$fn   = 48;

Y  = H/2 + clr + t;          // half-depth of grip plan
xi = W/2 - ledge;            // inner face of the grip above the pocket
xo = W/2 + clr + out;        // outer face

module profile2d() {
  hull() {
    translate([xi,0]) square([xo-xi, 0.01]);
    translate([xo-12,12]) circle(12);
    translate([xi+10,G-10]) circle(10);
  }
}
module plan2d() {
  R = 14;
  hull() {
    translate([xi,-Y]) square([1,2*Y]);
    for (s=[-1,1]) translate([xo-R, s*(Y-R)]) circle(R);
  }
}
module handle() {
  difference() {
    intersection() {
      rotate([90,0,0]) linear_extrude(height=2*Y+2, center=true) profile2d();
      translate([0,0,-1]) linear_extrude(height=G+2) plan2d();
    }
    translate([-(W/2+clr), -(H/2+clr), -1]) cube([W+2*clr, H+2*clr, Zp+1]);
  }
}
// snap tab with lip + 45deg lead-in, for the +y long edge
module tab() {
  x0 = W/2 + clr - tabL;
  translate([x0,0,0]) rotate([90,0,90]) linear_extrude(height=tabL+8)
    polygon([[H/2+clr+t,0],[H/2+clr+t,Zp],[H/2+clr,Zp],[H/2+clr,lipT],
             [H/2-lipO,lipT],[H/2-lipO+lipT,0]]);
}
module end_half() {
  handle();
  tab();
  mirror([0,1,0]) tab();
}
end_half();
mirror([1,0,0]) end_half();

// low straps joining the two grips along the long edges (outside the phone edge,
// below the buttons/ports, so everything stays one printed piece)
for (s=[-1,1]) translate([-(W/2+clr), s>0 ? H/2+clr : -(H/2+clr)-6, 0])
  cube([W+2*clr, 6, 2.4]);
