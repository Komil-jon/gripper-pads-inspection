(function(root){
  'use strict';
  function nextTask(plan,state,records){
    const done=new Set(records.filter(r=>!r.extra_capture).map(r=>r.task_id));
    return plan.tasks.find(t=>!done.has(t.task_id)&&!(state.skipped||{})[t.task_id])||null;
  }
  function coverage(plan,records){
    const unique=new Map(); for(const r of records)if(!r.extra_capture)unique.set(r.task_id,r);
    const backgrounds={};const materials={};const outcomes={};
    for(const r of unique.values()){
      backgrounds[r.background]=(backgrounds[r.background]||0)+1;
      for(const m of new Set((r.actual_items||[]).map(i=>i.material)))materials[m]=(materials[m]||0)+1;
      outcomes[r.outcome]=(outcomes[r.outcome]||0)+1;
    }
    return {completed:unique.size,extras:records.filter(r=>r.extra_capture).length,backgrounds,materials,outcomes};
  }
  function actualItems(count,defaults,materials,catalog){
    return Array.from({length:count},(_,i)=>defaults[i]||{material:materials[i%materials.length],pad_id:catalog[i%catalog.length].pad_id});
  }
  function portraitCrop(width,height,maxSide){
    if(!(width>0&&height>0&&maxSide>=4))throw Error('Invalid preview dimensions');
    let cropWidth=width,cropHeight=height;
    if(width/height>3/4)cropWidth=height*3/4;else cropHeight=width*4/3;
    const unit=Math.floor(Math.min(maxSide/4,cropWidth/3,cropHeight/4));
    if(unit<1)throw Error('Preview too small');
    return {x:(width-cropWidth)/2,y:(height-cropHeight)/2,cropWidth,cropHeight,width:3*unit,height:4*unit};
  }
  function predictionSummary(result,threshold){
    if(result.error)return 'No prediction: '+result.error;
    const rows=result.predictions||[],shown=rows.filter(p=>p.confidence>=threshold).length;
    const floor=result.settings&&result.settings.minimum_confidence;
    const cutoff=Number.isFinite(floor)?' (server minimum '+floor.toFixed(2)+')':'';
    if(!rows.length)return '0 boxes returned by the model'+cutoff+'. The display slider cannot recover boxes the server did not return.';
    const peak=Math.max(...rows.map(p=>p.confidence));
    return shown+' shown at '+threshold.toFixed(2)+' · '+rows.length+' returned · highest score '+peak.toFixed(2)+' · '+Math.round(result.inference_ms)+' ms';
  }
  function validatePrediction(result,width,height){
    if(result.error)return result;
    if(!Array.isArray(result.predictions)||!result.model||!result.model.sha256||!result.settings||!Number.isFinite(result.settings.minimum_confidence)||typeof result.image_sha256!=='string')return {error:'Incompatible detector response. Start this project’s capture server; this is not a zero-detection result.'};
    if(result.width!==width||result.height!==height)return {error:'Prediction dimensions do not match this photo. Check the capture server.'};
    return result;
  }
  const api={nextTask,coverage,actualItems,portraitCrop,predictionSummary,validatePrediction};root.CapturePlanner=api;if(typeof module!=='undefined')module.exports=api;
})(typeof window==='undefined'?globalThis:window);
