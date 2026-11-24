// V12 pins, 20 November 2026. Millimetres, no attached feet/heads.
// selector: ALL20, A, B, C, D, E (E is an optional seam dowel).
$fn=96;
selector="ALL20";
row_y=[0,30,48,66];
profiles=[
 [[0,2.4],[.3,2.7],[17.75,2.7],[18,2.45],[29.2,2.45],[29.5,2.15]],
 [[0,1.7],[.3,2],[29.7,2],[30,1.7]],
 [[0,2.2],[.3,2.5],[51.7,2.5],[52,2.2]],
 [[0,2.55],[.3,2.85],[61.7,2.85],[62,2.55]],
 [[0,1.65],[.3,1.95],[23.7,1.95],[24,1.65]]
];
module pin(i){
 p=profiles[i];
 rotate_extrude()polygon(concat([[0,0]],[for(v=p)[v[1],v[0]]],[[0,p[len(p)-1][0]]]));
}
if(selector=="ALL20"){
 for(n=[0:7])translate([(n%4)*12,floor(n/4)*12,0])pin(0);
 for(i=[1:3])for(n=[0:3])translate([n*12,row_y[i],0])pin(i);
}else if(selector=="A")pin(0);
else if(selector=="B")pin(1);
else if(selector=="C")pin(2);
else if(selector=="D")pin(3);
else if(selector=="E")pin(4);
