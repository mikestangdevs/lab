// Handheld grips for an unfolded foldable iPhone (dimensions ASSUMED - edit below)
// Print as-is: flat bottom on the bed, pocket opening up. Phone pops in from the front.
$fn=48;
W=167;      // unfolded phone width (x)  <-- check against your phone
H=122;      // unfolded phone height (y)
T=5.0;      // unfolded thickness (z)
clr=0.5;    // clearance per side
G=26;       // grip depth behind the phone back
wall=2.4;   // long-wall thickness (flexes for snap-in)
endw=3;     // end-wall thickness
lipo=1.2;   // lip overhang over the screen
notch=35;   // half-width of the open middle on the long edges (ports/buttons/pop-in)

px=W/2+clr; py=H/2+clr;
zt=G+T+0.3;           // underside of lips

module rr(x0,x1,y0,y1,r,h){ // rounded rect slab
  hull() for(x=[x0+r,x1-r],y=[y0+r,y1-r]) translate([x,y,0]) cylinder(r=r,h=h);
}
module grip(){ // right-hand grip, flat bottom, widens upward (<=~30deg overhang)
  hull(){
    translate([0,0,0]) rr(px+endw-27, px+endw, -42, 42, 8, 0.01);
    translate([0,0,G-0.01]) rr(px+endw-46, px+endw, -52, 52, 10, 0.01);
  }
}
module lipseg(){ // one lip+wall profile extruded along x, for +y wall
  rotate([90,0,90]) linear_extrude(height=1,center=false) children();
}
module longwall(){ // +y wall, x in [-px-endw, px+endw]
  L=2*(px+endw);
  difference(){
    union(){
      translate([-L/2,py,0]) cube([L,wall,zt]);
      // lip segments over grip zones only
      for(s=[-1,1]) translate([s>0?notch:-px-endw,0,0])
        translate([0,0,0]) rotate([90,0,90]) linear_extrude(height=px+endw-notch)
          polygon([[py,zt-0.01],[py-lipo,zt-0.01],[py-lipo,zt+0.4],[py,zt+1.9]]);
    }
    translate([-notch,py-1,G+0.3]) cube([2*notch,wall+2,50]);
  }
}
union(){
  for(s=[-1,1]) mirror([s<0?1:0,0,0]) grip();
  longwall();
  mirror([0,1,0]) longwall();
  for(s=[-1,1]) mirror([s<0?1:0,0,0])
    translate([px,-py-wall,0]) cube([endw,2*(py+wall),zt-0.8]);
}
