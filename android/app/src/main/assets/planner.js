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
  const api={nextTask,coverage,actualItems};root.CapturePlanner=api;if(typeof module!=='undefined')module.exports=api;
})(typeof window==='undefined'?globalThis:window);
