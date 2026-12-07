// Handheld grips for a book-style foldable phone, unfolded flat. Print: grips on bed, phone opening faces up.
// ASSUMED phone size (no "iPhone Duo" spec available) - edit these three:
pw = 158;   // unfolded length (x)
ph = 122;   // unfolded height (y)
pt = 4.8;   // unfolded thickness
clr = 0.4;  // clearance per side
wall = 2.4; plate = 2.4; lip = 1.4; lipt = 1.6;
gh = 30;    // grip height under plate
$fn = 48;

iw = pw + 2*clr; ih = ph + 2*clr;
ow = iw + 2*wall; oh = ih + 2*wall;
pz = gh;                 // top of grips / underside of plate
fz = pz + plate;         // pocket floor
wz = fz + pt + 0.3;      // top of wall (pocket depth)
tz = wz + lipt;          // top of lip

module rr(w,h,r,t){ linear_extrude(t) offset(r) square([w-2*r,h-2*r],center=true); }

module grip(sx){ // sx = +1 / -1
  translate([sx*(ow/2-24),0,0]) intersection(){
    translate([-30,-60,0]) cube([60,120,pz+0.01]);
    hull(){
      translate([0,0,pz-6]) rr(44,96,10,6.01);          // merge with plate
      translate([sx*-1,0,gh*0.55]) scale([1,2.6,1.35]) sphere(r=16);
      translate([sx*4,-8,gh*0.5]) scale([1,2.2,1.3]) sphere(r=15);
    }
  }
}

module tab_walls(){
  difference(){
    translate([0,0,fz]) rr(ow,oh,5,wz-fz);
    translate([0,0,fz-1]) rr(iw,ih,3,wz-fz+2);
    // open gaps between tabs on long edges (button/port access, flex relief)
    for(sy=[-1,1]) for(x=[-ow/2+34, -12, 12, ow/2-34]) {}
    for(sy=[-1,1]) for(gx=[-48,48]) translate([gx,sy*oh/2,fz+1]) cube([28,10,20],center=true);
    for(sy=[-1,1]) translate([0,sy*oh/2,fz+1]) cube([20,10,20],center=true);
  }
}

module lips(){
  // lips only on tabs: long edges (3 tabs a side), and short ends
  intersection(){
    difference(){
      translate([0,0,wz]) rr(ow,oh,5,lipt);
      translate([0,0,wz-1]) rr(iw-2*lip,ih-2*lip,3,lipt+2);
    }
    union(){
      for(sy=[-1,1]) for(gx=[-24,24]) {}
      for(sy=[-1,1]) for(gx=[-70,-24,24,70]) translate([gx,sy*(oh/2-wall),wz+lipt/2]) cube([24,12,lipt*3],center=true);
      for(sx=[-1,1]) translate([sx*(ow/2-wall),0,wz+lipt/2]) cube([12,50,lipt*3],center=true);
    }
  }
}

difference(){
  union(){
    translate([0,0,pz]) rr(ow,oh,5,plate);
    tab_walls();
    lips();
    grip(1); grip(-1);
  }
  // pocket floor already solid; back windows: centre (hinge/camera area)
  translate([0,0,pz-1]) rr(ow-2*70,oh-30,6,plate+2);
  // 45deg lead-in chamfer on lip top edge
}
