// Rubber-duck MagSafe stand. Duck faces +X, phone leans on its back.
$fn=64;
b=60;            // slope leans back 30 deg from vertical
H=100;           // height of puck centre
puck_d=57.5; puck_depth=5.0;   // MagSafe puck 56 x ~5.5
cable_d=12;

module E(c,r){ translate(c) scale(r) sphere(1,$fn=48); }
module slope(){ translate([0,0,H]) rotate([0,b,0]) children(); }  // local x=down slope, z=normal

module body(){
  difference(){
    union(){
      hull(){
        E([8,0,34],[78,64,48]);          // belly
        E([-28,0,100],[28,50,62]);        // tall tail/back
        E([-45,0,140],[14,26,22]);         // tail tip
      }
      // wings
      for(s=[-1,1]) E([0,s*52,52],[40,10,26]);
    }
    // flat phone-rest plane
    slope() translate([-200,-200,0]) cube([400,400,200]);
    // below floor
    translate([-300,-300,-200]) cube([600,600,200]);
    // puck pocket
    slope() translate([0,0,-puck_depth]) cylinder(d=puck_d,h=20);
    // cable: short shaft from pocket edge, then horizontal tunnel out the back
    slope() translate([-31,0,-5]) cylinder(d=cable_d,h=30);
    slope() translate([-31,0,-5]) rotate([0,-b,0]) /* undo to world */ 
        translate([0,0,0]) rotate([0,-90,0]) cylinder(d=cable_d,h=150);
  }
}

module lip(){ slope() translate([87,-34,-14]) cube([10,68,24]); }
// lip top edge slightly rounded look via hull of cylinders not needed; keep simple

module head(){
  hull(){
    E([92,0,62],[36,36,34]);
    E([74,0,11],[36,46,11]);
  }
  // beak
  E([130,0,56],[20,24,7]);
  // eyes
  for(s=[-1,1]) E([116,s*18,76],[5,4,6]);
  // tail flip
  hull(){ E([-46,0,146],[10,18,10]); E([-62,0,170],[4,10,8]); }
}

difference(){
  union(){ body(); lip(); head(); }
  translate([-300,-300,-200]) cube([600,600,200]);
}
