// RIP SCREEN TIME tombstone phone stand (mm)
$fn=96;
W=130; T=64; Hs=105; R=W/2;      // body width, thickness, straight height
slotW=86; slotT=20; tilt=15;     // phone slot (closed foldable ~75x15)
slotZ=100; slotY=12;              // slot bottom front corner
baseW=W+20; baseD=T+30; baseH=8;
dep=1.2;
module body(){
  rotate([90,0,0]) translate([0,0,-T]) linear_extrude(T)
    union(){ translate([-W/2,0]) square([W,Hs]); translate([0,Hs]) circle(R); }
}
module slot(){
  translate([-slotW/2,slotY,slotZ]) rotate([-tilt,0,0]) translate([0,0,0])
    cube([slotW,slotT,120]);
}
module label(){
  translate([0,0.01,0]) rotate([90,0,0]) linear_extrude(dep+0.01){
    translate([0,70]) text("RIP",size=20,halign="center",font="Liberation Sans:style=Bold");
    translate([0,48]) text("SCREEN",size=11,halign="center",font="Liberation Sans:style=Bold");
    translate([0,32]) text("TIME",size=11,halign="center",font="Liberation Sans:style=Bold");
  }
}
difference(){
  union(){
    translate([0,0,baseH-0.01]) body();
    translate([-baseW/2,-(baseD-T)/2,0]) cube([baseW,baseD,baseH]);
  }
  slot();
  translate([0,0,baseH]) label();
}
