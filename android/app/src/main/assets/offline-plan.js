'use strict';
(function(root){
  const materials={PLA:'PLA',RESIN:'Grey resin',FLEX80:'Flexible 80A v2',FLEX:'Flexible 50A'};
  function create(){
    const rows=[];
    function add(prefix,n,source,repeat=1){const pad='P'+String(n).padStart(2,'0');rows.push({specimen_id:prefix+'-'+pad+'-A',pad_id:pad,material:materials[prefix],copy_id:'A',condition:prefix==='FLEX80'&&n<=3?'damaged':'intact',source_trial_index:source,repeat_index:repeat});}
    for(let n=4;n<=9;n++)add('PLA',n,n);
    for(let n=1;n<=10;n++)add('RESIN',n,9+n);
    for(let n=1;n<=8;n++)add('FLEX80',n,19+n);
    for(let n=1;n<=10;n++)add('FLEX',n,27+n);
    for(let n=1;n<=3;n++)for(let repeat=1;repeat<=2;repeat++)add('PLA',n,n,repeat);
    return rows;
  }
  root.OfflineFieldPlan={id:'lower_camera_40_v1',create};
  if(typeof module!=='undefined')module.exports=root.OfflineFieldPlan;
})(typeof window==='undefined'?globalThis:window);
