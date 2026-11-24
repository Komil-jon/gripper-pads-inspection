'use strict';
(function(root){
  const el=id=>document.getElementById(id);
  let sessions=[],rows=[],current=null,selected=null,working=false,pendingSave=null,overlay=false,preparedKey=null;
  function offline(){return current&&current.capture_mode==='offline_40';}
  function preparePlanned(trials){
    el('fieldPlanned').classList.toggle('hidden',!offline());
    el('fieldCount').disabled=!!offline();
    if(!offline())return;
    const next=current.capture_plan[trials.length];
    el('fieldPlanned').textContent=next?'Photo '+(trials.length+1)+' / 40 · '+next.specimen_id+' · '+next.material+' · '+next.condition+(trials.length>=34?' · end repeat '+next.repeat_index+' / 2':''):'All 40 photos saved. Export this test ZIP.';
    const key=current.session_id+':'+trials.length;
    if(!working&&!pendingSave&&next&&preparedKey!==key){
      el('fieldCount').value='1';renderItems([next]);el('fieldSceneNotes').value='';preparedKey=key;
    }
  }
  function api(){return root.AndroidCapture;}
  function all(){try{return JSON.parse(api().savedCaptures()).filter(r=>r.collection_role==='field_evaluation');}catch(_){return [];}}
  function refresh(){
    sessions=JSON.parse(api().fieldSessions());rows=all();
    const previous=current&&current.session_id;
    current=sessions.find(s=>s.session_id===(state.field_session_id||previous))||sessions[sessions.length-1]||null;
    el('fieldSession').replaceChildren();
    for(const s of sessions)el('fieldSession').add(new Option(s.name+' · '+s.created_at_utc.slice(0,10),s.session_id));
    if(current)el('fieldSession').value=current.session_id;
    const trials=rows.filter(r=>current&&r.evaluation_session_id===current.session_id).sort((a,b)=>a.trial_index-b.trial_index);
    preparePlanned(trials);
    const scored=trials.filter(r=>r.inspection_status==='ok').length,excluded=trials.filter(r=>r.inclusion==='exclude').length;
    el('fieldProgress').textContent=current?trials.length+' / '+current.target_trials+' captured · '+scored+' analysed · '+(trials.length-scored)+' awaiting analysis · '+excluded+' excluded':'No field test started yet.';
    el('fieldModel').textContent=current&&current.inspection_profile_id?'Locked model profile '+current.inspection_profile_id.slice(0,16)+' · '+current.inspection_profile.model_folder+' · detector threshold '+current.inspection_profile.detector_confidence:'Model versions and thresholds lock on the first successful three-stage inspection.';
    if(offline())el('fieldModel').textContent='Offline photos only · no pairing, live detection or server needed. Original 12 MP JPEGs and confirmed labels go into the ZIP; analysis happens later.';
    el('fieldCaptureCard').classList.toggle('hidden',!current);
    el('fieldCapture').disabled=working||!!pendingSave||!current||trials.length>=current.target_trials;
    el('fieldExport').disabled=!current||working;el('fieldStart').disabled=working;el('fieldSession').disabled=working;
    el('fieldHistory').replaceChildren();
    for(const r of trials){
      const row=document.createElement('div');row.className='queueRow';
      const text=document.createElement('span');text.textContent='#'+r.trial_index+' · '+(r.actual_items.map(i=>i.specimen_id).join(', ')||'Empty scene')+' · '+r.inspection_status+(r.inclusion==='exclude'?' · excluded':'');
      const button=document.createElement('button');button.textContent='Review';button.disabled=working;button.onclick=()=>open(r);
      row.append(text,button);el('fieldHistory').append(row);
    }
  }
  function setWorking(value,message){working=value;busy=value;if(message)el('fieldStatus').textContent=message;refresh();if(!value)renderTask();}
  function items(){return root.FieldPicker.read();}
  function renderItems(defaults){root.FieldPicker.render(defaults);}
  async function capture(){
    if(working||pendingSave||!current)return;
    if(rows.filter(r=>r.evaluation_session_id===current.session_id).length>=current.target_trials)return show('All planned photos are saved. Export this test ZIP.');
    if(review)return show('Save or retake the collection photo before starting a field trial.');
    const actual=items();
    if(!el('fieldConfirmed').checked||actual.some(i=>!i.specimen_id||i.specimen_id.length>80||!i.pad_id||i.pad_id.length>80||!i.material||!i.condition||!/^[-_a-zA-Z0-9]{1,16}$/.test(i.copy_id||''))||new Set(actual.map(i=>i.specimen_id)).size!==actual.length)return show('Choose the actual pads and materials once, keep copy letters tied to physical pads, then confirm.');
    if(!el('fieldLighting').value.trim())return show('Record the lighting actually used.');
    if(offline()){
      const expected=current.capture_plan[rows.filter(r=>r.evaluation_session_id===current.session_id).length];
      if(actual.length!==1||['specimen_id','pad_id','material','copy_id'].some(k=>actual[0][k]!==expected[k]))return show('Use the specimen shown for this planned trial. Correct its condition if necessary.');
    }
    root.FieldPicker.remember(actual);
    const session=current,trial=rows.filter(r=>r.evaluation_session_id===session.session_id).length+1;
    setWorking(true,'Taking trial '+trial+'…');
    try{
      const image=await stillPhoto({field_test:true,task_id:session.name+' / trial '+trial,camera_tilt_degrees:0,items:[]});
      const metadata={schema_version:2,collection_role:'field_evaluation',evaluation_session_id:session.session_id,
        session_id:session.session_id,sequence_id:session.session_id,task_id:'FIELD-'+trial,actual_items:actual,actual_target_count:actual.length,actual_items_confirmed:true,
        captured_at_utc:image.captured_at,saved_at_utc:new Date().toISOString(),width:image.width,height:image.height,camera_settings:image.settings,
        camera_stream_width:null,camera_stream_height:null,phone_torch_enabled:image.settings.torch_enabled,
        phone_tilt_from_horizontal_degrees:image.phone_tilt,actual_lighting:el('fieldLighting').value.trim(),belt_position:el('fieldPosition').value,
        background:'conveyor',notes:el('fieldSceneNotes').value.trim(),annotation_status:'unlabelled',prediction_status:'not_requested',
        capture_format:'Native Camera2 12 MP JPEG; no upscaling',device_user_agent:navigator.userAgent};
      pendingSave={image,metadata};setWorking(true,offline()?'Saving original photo offline…':'Saving original photo before model analysis…');api().saveCapture(image.jpeg,JSON.stringify(metadata));
    }catch(e){setWorking(false,e.message);show(e.message);}
  }
  function acceptSaved(result){
    if(!pendingSave)return false;
    if(result.error){setWorking(false,'Photo not yet saved: '+result.error);el('fieldRetrySave').classList.remove('hidden');show(result.error);return true;}
    pendingSave=null;el('fieldRetrySave').classList.add('hidden');selected=result;el('fieldConfirmed').checked=false;
    if(offline()){
      setWorking(false,'Photo '+result.trial_index+' saved offline. '+(result.trial_index===40?'All 40 complete—export the ZIP above.':'Next specimen is ready above.'));
      display(result);return true;
    }
    display(result);analyse(result.capture_id);return true;
  }
  function analyse(captureId){if(offline())return show('Export this offline test ZIP for later analysis.');setWorking(true,'Original saved. Running all three stages on that exact photo…');api().inspectFieldCapture(captureId);}
  function open(record){if(working)return;selected=record;display(record);if(record.inspection_status==='ok')analyse(record.capture_id);}
  function photoURL(kind){return '/captures/'+selected.capture_id+'/'+kind+'.jpg?v='+encodeURIComponent(selected.saved_at_utc||'');}
  function display(record,result){
    selected=record;overlay=false;el('fieldReview').classList.remove('hidden');el('fieldReviewTitle').textContent='Trial '+record.trial_index+' · '+(record.inspection_status==='ok'?'three-stage result':record.inspection_status);
    el('fieldPhoto').src=photoURL('image');el('fieldToggle').disabled=record.inspection_status!=='ok';el('fieldToggle').textContent='Show model overlay';
    const summary=record.inspection_summary;
    el('fieldResult').textContent=summary?summary.pads+' detected · '+summary.surfaces_flagged+' surfaces flagged · '+summary.surfaces_not_scored+' not scored · '+summary.verdict+' · '+Number(record.inspection_seconds||0).toFixed(2)+' s inference':record.inspection_error||'Original saved; awaiting model analysis.';
    el('fieldStageControls').classList.toggle('hidden',!!offline());el('fieldRetry').classList.toggle('hidden',!!offline());
    el('fieldNext').textContent=offline()?'Next photo · show planned specimen':'Next trial · keep these pads';
    if(offline())el('fieldResult').textContent='Original 12 MP photo saved offline. No model has analysed it. Export the ZIP when the 40 photos are complete.';
    el('fieldObjects').replaceChildren();
    if(result)for(const [i,obj] of result.objects.entries()){
      const p=document.createElement('p'),damage=obj.surface_damage||{};
      p.textContent='Prediction '+(i+1)+': detector '+Number(obj.detection_score).toFixed(3)+'; body '+((obj.body||{}).area_px||0)+' px; contact '+((obj.contact_surface||{}).area_px||0)+' px; surface '+(damage.status||'not_scored')+(Number.isFinite(damage.score)?' (score '+damage.score.toFixed(3)+', threshold '+damage.threshold+')':'');el('fieldObjects').append(p);
    }
    for(const [key,id] of [['detection','fieldDetection'],['segmentation','fieldSegmentation'],['damage','fieldDamage']]){
      const value=(record.stage_review||{})[key];el(id).value=record.inspection_status!=='ok'?'not_evaluated':value==='not_reviewed'?'':value||'';
    }
    el('fieldInclusion').value=record.inclusion||'include';el('fieldExclusion').value=record.exclusion_reason||'';el('fieldReviewNotes').value=record.review_notes||'';
    el('fieldRetry').textContent=record.inspection_status==='ok'?'Reopen saved result':'Retry analysis of saved photo';el('fieldSaveReview').disabled=working;el('fieldRetry').disabled=working;
  }
  root.nativeFieldSession=result=>{
    if(result.error){setWorking(false,result.error);return show(result.error);}
    state.field_session_id=result.session_id;persist();current=result;setWorking(false,'Test started. Prepare the first scene.');el('fieldNewSession').open=false;
  };
  root.nativeFieldInspection=result=>{
    setWorking(false,result.error||'Photo and model result saved. Review each stage below.');
    if(result.error){show(result.error);return;}
    display(result.capture,result.inspection);el('fieldReview').scrollIntoView({behavior:'smooth',block:'start'});
  };
  root.nativeFieldReviewed=result=>{
    setWorking(false,result.error||'Visual review saved. Prepare the next trial above.');
    if(result.error)return show(result.error);display(result);show('Saved review; original photo and predictions preserved.');
  };
  function init(){
    preparedKey=null;
    if(typeof api().createFieldSession!=='function'){el('fieldStatus').textContent='Install version 0.4.0 for field tests.';return;}
    state.field_specimens=state.field_specimens||[];
    for(const record of all())for(const p of record.actual_items||[])if(!state.field_specimens.some(v=>v.specimen_id===p.specimen_id))state.field_specimens.push({...p});
    el('fieldLighting').value=state.field_lighting||state.lighting||'normal_lab';
    const draft=state.field_draft||[];if(Array.isArray(state.field_draft))el('fieldCount').value=String(draft.length);renderItems(draft);refresh();
    if(!el('fieldName').value)el('fieldName').value='Conveyor test · '+new Date().toISOString().slice(0,10);
    el('fieldCount').onchange=renderItems;el('fieldItems').oninput=()=>el('fieldConfirmed').checked=false;
    el('fieldSession').onchange=()=>{state.field_session_id=el('fieldSession').value;persist();selected=null;preparedKey=null;el('fieldReview').classList.add('hidden');refresh();};
    el('fieldMode').onchange=()=>{const enabled=el('fieldMode').value==='offline_40';el('fieldOfflineDetails').classList.toggle('hidden',!enabled);el('fieldTarget').disabled=enabled;if(enabled)el('fieldTarget').value='40';};
    el('fieldMode').onchange();
    el('fieldStart').onclick=()=>{
      if(working||pendingSave||review)return show('Finish the current capture first.');
      const mode=el('fieldMode').value||'connected',isOffline=mode==='offline_40';
      const target=isOffline?40:Number(el('fieldTarget').value),name=el('fieldName').value.trim()||'Conveyor test · '+new Date().toISOString().slice(0,10),setup=el('fieldSetup').value.trim()||'Phone fixed above conveyor at intended camera position (confirmed by operator).';
      if(!Number.isInteger(target)||target<1||target>500||!el('fieldMounted').checked)return show('Confirm the fixed phone position and choose a target from 1 to 500 photos.');
      if(isOffline&&!el('fieldPlanConfirmed').checked)return show('Confirm the 40-photo order and which specimens are damaged before starting.');
      preparedKey=null;setWorking(true,'Creating test session…');api().createFieldSession(JSON.stringify({name,target_trials:target,setup_notes:setup,fixed_mount_confirmed:true,capture_mode:mode,plan_conditions_confirmed:isOffline&&el('fieldPlanConfirmed').checked}));
    };
    el('fieldCapture').onclick=capture;
    el('fieldNext').onclick=()=>{el('fieldReview').classList.add('hidden');el('fieldConfirmed').checked=false;el('fieldSceneNotes').value='';if(offline()){preparedKey=null;refresh();}else renderItems(state.field_draft||items());el('fieldCaptureCard').scrollIntoView({behavior:'smooth',block:'start'});};
    el('fieldRetrySave').onclick=()=>{if(pendingSave){setWorking(true,'Retrying original photo save…');api().saveCapture(pendingSave.image.jpeg,JSON.stringify(pendingSave.metadata));}};
    el('fieldToggle').onclick=()=>{overlay=!overlay;el('fieldPhoto').src=photoURL(overlay?'overlay':'image');el('fieldToggle').textContent=overlay?'Show original photo':'Show model overlay';};
    el('fieldRetry').onclick=()=>{if(selected&&!working)analyse(selected.capture_id);};
    el('fieldSaveReview').onclick=()=>{
      if(!selected||working)return;
      const labels={detection:el('fieldDetection').value,segmentation:el('fieldSegmentation').value,damage:el('fieldDamage').value};
      if(Object.values(labels).some(v=>!v))return show('Choose a review for each stage, including Unsure or Not evaluated where appropriate.');
      if(el('fieldInclusion').value==='exclude'&&!el('fieldExclusion').value.trim())return show('Give an exclusion reason; the photo will stay in the export.');
      setWorking(true,'Saving visual review…');api().reviewFieldCapture(selected.capture_id,JSON.stringify({stage_review:labels,inclusion:el('fieldInclusion').value,exclusion_reason:el('fieldExclusion').value.trim(),notes:el('fieldReviewNotes').value.trim()}));
    };
    el('fieldExport').onclick=()=>{if(current&&!working)api().exportFieldSession(current.session_id);};
  }
  root.FieldTest={init,acceptSaved,refresh};
})(window);
