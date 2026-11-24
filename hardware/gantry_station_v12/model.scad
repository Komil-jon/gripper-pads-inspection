// V12, 17 November 2026. Millimetres. One 290 mm bottom per original column.
// Set side, render with F6, then export STL. The two sides are mirrored.
$fn=96;
side="LEFT";
height=290;
rod_y=30;
pin_diameter=4.4;
module left_bottom(){
 difference(){
  union(){
   translate([-70,-46,0])cube([94,92,30]);
   translate([-70,-46,278])cube([94,92,12]);
   for(x=[-70,-6])for(y=[-46,22])
    translate([x,y,30])cube([30,24,248]);
   for(pair=[[30,40],[140,160],[260,278]])
    difference(){
     translate([-70,-46,pair[0]])cube([94,92,pair[1]-pair[0]]);
     translate([-56,-32,pair[0]-1])cube([66,64,pair[1]-pair[0]+2]);
    }
  }
  for(x=[-50,0])for(y=[-29,29])
   translate([x,y,-1])cylinder(h=height+2,d=5.8);
  for(y=[-rod_y,rod_y])
   translate([10,y-10.2,3.8])cube([16,20.4,18.4]);
  translate([20,0,13])rotate([90,0,0])
   cylinder(h=100,d=pin_diameter,center=true);
 }
}
if(side=="LEFT")left_bottom();
else mirror([1,0,0])left_bottom();
