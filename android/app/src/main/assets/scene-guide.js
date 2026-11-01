(function(root){
 'use strict';
 function reference(element,guide){
  if(!guide){element.style.display='none';return;}element.style.display='block';const r=guide.rect;
  element.style.backgroundImage='url("'+guide.asset+'")';element.style.backgroundSize=(r.atlas_width/r.width*100)+'% '+(r.atlas_height/r.height*100)+'%';
  element.style.backgroundPosition=(r.x/(r.atlas_width-r.width)*100)+'% '+(r.y/(r.atlas_height-r.height)*100)+'%';
 }
 function draw(canvas,guide,enabled){
  canvas.width=600;canvas.height=800;const ctx=canvas.getContext('2d');ctx.clearRect(0,0,600,800);if(!guide||!enabled)return;
  ctx.strokeStyle='#a1efd0';ctx.fillStyle='#a1efd0';ctx.lineWidth=3;ctx.setLineDash([9,6]);ctx.font='bold 20px sans-serif';
  (guide.items||[]).forEach((item,index)=>{const points=item.outline_uv||[];if(!points.length)return;ctx.beginPath();points.forEach((p,i)=>i?ctx.lineTo(p[0]*600,p[1]*800):ctx.moveTo(p[0]*600,p[1]*800));ctx.closePath();ctx.stroke();const p=item.centre_uv;ctx.fillText((index+1)+' · '+(item.pad_id||'hardware'),p[0]*600-30,p[1]*800);});
 }
 root.SceneGuide={reference,draw};if(typeof module!=='undefined')module.exports={reference,draw};
})(typeof window==='undefined'?globalThis:window);
