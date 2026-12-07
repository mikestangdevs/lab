$fn=64;
// phone (closed) assumed size + clearance -- edit to fit
ph_w=80; ph_t=16; lean=15;
W=130; H=220; T=14;       // tombstone slab
SY=50; PD=30; PH=32;             // plinth depth (toward front) / height
module slab(){
  hull(){ translate([-W/2,0,0]) cube([W,T,H-W/2]);
    translate([0,0,H-W/2]) rotate([-90,0,0]) cylinder(d=W,h=T); }
}
module txt(s,z,sz){ translate([0,SY+1.2,z]) rotate([90,0,0]) linear_extrude(2)
  text(s,size=sz,font="Liberation Sans:style=Bold",halign="center",valign="center"); }
difference(){
  union(){
    translate([0,SY,0]) slab();
    hull(){ translate([-W/2-4,-PD,0]) cube([W+8,PD+SY+T,PH-6]);
            translate([-W/2+2,-PD+6,0]) cube([W-4,PD+SY+T-6,PH]); }
  }
  // phone slot leaning back
  translate([0,-6,10]) rotate([-lean,0,0]) translate([-ph_w/2,-ph_t/2,0]) cube([ph_w,ph_t,60]);
  txt("RIP",198,26);
  txt("SCREEN",176,9.5);
  txt("TIME",164,9.5);
}
