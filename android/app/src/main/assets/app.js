'use strict';
const $=id=>document.getElementById(id);
const bridge=window.AndroidCapture;
let sceneGuides=null,plan,state={},records=[],task=null,stream=null,review=null,busy=false,liveBusy=false;
const pending=new Map();
let stillPending=null;
const hasStillCamera=()=>typeof bridge.captureStill==='function';
const id=()=>Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,10);
const show=(message)=>{ $('notice').textContent=message;$('notice').style.display='block';clearTimeout(show.timer);show.timer=setTimeout(()=>$('notice').style.display='none',6500); };
function persist(){if(bridge)bridge.saveState(JSON.stringify(state));}
function tab(name){document.querySelectorAll('.tab').forEach(e=>e.classList.toggle('active',e.id===name));document.querySelectorAll('nav button').forEach(e=>e.classList.toggle('active',e.dataset.tab===name));if(name==='coverage')renderCoverage();}
function label(padId){return plan.catalog.find(p=>p.pad_id===padId)||{name:padId,reference:''};}
function refreshRecords(){try{records=JSON.parse(bridge.savedCaptures()).filter(r=>r.collection_role!=='field_evaluation');}catch(_){records=[];}}
function renderTask(){
  const c=CapturePlanner.coverage(plan,records);
  $('progress').textContent=c.completed+' / 200';$('progressBar').style.width=(c.completed/2)+'%';
  $('sessionLabel').textContent='Session '+state.session_id.slice(-7)+' · '+c.extras+' extra';
  if(!task){task=CapturePlanner.nextTask(plan,state,records);}
  if(!task){$('taskTitle').textContent=c.completed===200?'Your 200 tasks are complete':'Only skipped tasks remain';$('instruction').textContent='Review coverage and export the ZIP. Skipped tasks can be reopened in Coverage.';$('taskPads').replaceChildren();$('capture').disabled=true;$('extra').disabled=true;return;}
  $('taskId').textContent=task.task_id+' / '+task.background+' · '+(state.backgrounds[task.background]||task.background);
  $('taskKind').textContent=task.kind.replaceAll('_',' ');
  $('taskTitle').textContent=task.items.length?task.items.length+' pad'+(task.items.length===1?'':'s')+' · contact faces up':'No target pads';
  $('instruction').textContent=task.instruction;
  $('angle').textContent=task.camera_angle;
  $('yaw').textContent='Suggested in-plane rotation: '+task.suggested_yaw_degrees+'°; choose positions yourself.';
  $('lightHint').textContent='Suggested: '+task.lighting+'. '+task.scale_hint;
  $('taskPads').replaceChildren();for(const [itemIndex,item] of task.items.entries()){const p=label(item.pad_id),div=document.createElement('div');div.className='pad';const img=document.createElement('img');img.src=p.reference;img.alt=p.name;img.onerror=()=>img.style.display='none';const b=document.createElement('b');b.textContent=(itemIndex+1)+' · '+item.pad_id+' · '+item.material;const s=document.createElement('span');s.textContent=p.name;div.append(img,b,s);$('taskPads').append(div);}
  const guide=sceneGuides&&sceneGuides.tasks[task.task_id];if(guide){$('angle').textContent='Suggested camera tilt: about '+guide.camera_tilt_degrees+'° from overhead';$('yaw').textContent='Rotate and position the parts to resemble the guide; small natural differences are welcome.';$('lightHint').textContent='Suggested: '+task.lighting+'. Match the approximate part size in the guide; leave a border around every component.';}SceneGuide.reference($('sceneReference'),guide);$('guideHint').textContent=guide?'Match the approximate size, position and view; colours are illustrative. Target camera tilt '+guide.camera_tilt_degrees+'° from overhead; contact faces up. Small natural variations are welcome.':task.camera_angle;SceneGuide.draw($('liveGuide'),guide,$('showGuide').checked);
  $('capture').disabled=(!stream&&!hasStillCamera())||busy;$('extra').disabled=(!stream&&!hasStillCamera())||busy;
}
function renderCoverage(){
  const c=CapturePlanner.coverage(plan,records);$('coverageSummary').textContent=c.completed+' of 200 planned scenes saved, '+c.extras+' extra examples, '+Object.keys(state.skipped||{}).length+' skipped.';
  $('coverageGrid').replaceChildren();
  const lines=[...plan.backgrounds.map(b=>[b+' · '+(state.backgrounds[b]||b), (c.backgrounds[b]||0)+' / 50']),...plan.materials.map(m=>[m+' (scenes containing it)',c.materials[m]||0]),...Object.entries(c.outcomes).map(([k,v])=>[k.replaceAll('_',' '),v])];
  for(const [a,b] of lines){const d=document.createElement('div');d.className='coverageRow';const x=document.createElement('span'),y=document.createElement('b');x.textContent=a;y.textContent=b;d.append(x,y);$('coverageGrid').append(d);}
  const done=new Set(records.filter(r=>!r.extra_capture).map(r=>r.task_id));$('queue').replaceChildren();
  for(const t of plan.tasks){const row=document.createElement('div');row.className='queueRow';const txt=document.createElement('span');txt.textContent=t.task_id+' · '+t.background+' · '+t.kind.replaceAll('_',' ');const status=document.createElement('span');status.className=done.has(t.task_id)?'done':state.skipped[t.task_id]?'skipped':'';status.textContent=done.has(t.task_id)?'Saved':state.skipped[t.task_id]?'Skipped':'To do';row.append(txt,status);
    if(!done.has(t.task_id)){const b=document.createElement('button');b.textContent='Open';b.onclick=()=>{if(review)return show('Save or retake the current frame first.');delete state.skipped[t.task_id];persist();task=t;renderTask();tab('collect');};row.append(b);} $('queue').append(row);}
}
async function startCamera(){
  try{stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1440},height:{ideal:1920},aspectRatio:{ideal:0.75}},audio:false});$('video').srcObject=stream;await $('video').play();$('cameraEmpty').style.display='none';$('cameraState').textContent='PREVIEW · 3:4';$('startCamera').textContent='Restart camera';renderTask();}
  catch(e){show('Camera unavailable. Allow Android camera permission, update Android System WebView, then tap Start camera again.');}
}
window.pauseCamera=()=>{if(stream){stream.getTracks().forEach(t=>t.stop());stream=null;}$('live').checked=false;$('cameraState').textContent='CAMERA PAUSED';$('capture').disabled=!hasStillCamera()||busy;$('extra').disabled=!hasStillCamera()||busy;};
function frame(maxSide){
  const v=$('video');if(!v.videoWidth||!v.videoHeight)throw Error('Camera is not ready');
  const crop=CapturePlanner.portraitCrop(v.videoWidth,v.videoHeight,maxSide),canvas=document.createElement('canvas');
  canvas.width=crop.width;canvas.height=crop.height;canvas.getContext('2d').drawImage(v,crop.x,crop.y,crop.cropWidth,crop.cropHeight,0,0,canvas.width,canvas.height);
  let phoneTilt=null;try{const t=bridge.getTilt();if(Number.isFinite(t))phoneTilt=t;}catch(_){}
  return {jpeg:canvas.toDataURL('image/jpeg',0.94),width:canvas.width,height:canvas.height,captured_at:new Date().toISOString(),phone_tilt:phoneTilt,stream_width:v.videoWidth,stream_height:v.videoHeight,settings:{...stream.getVideoTracks()[0].getSettings(),preview_crop:crop,aspect_ratio:'3:4 portrait'}};
}
function stillPhoto(guide){
  return new Promise((resolve,reject)=>{const requestId='still-'+id();stillPending={requestId,resolve,reject};bridge.captureStill(requestId,JSON.stringify(guide||(sceneGuides&&task&&sceneGuides.tasks[task.task_id])||{}));});
}
window.nativeStill=async result=>{
  if(!stillPending||stillPending.requestId!==result.request_id)return;const pending=stillPending;stillPending=null;
  if(result.error){pending.reject(Error(result.error));return;}
  try{
    if(result.width!==3000||result.height!==4000)throw Error('Expected a 3000 × 4000 native still');
    const response=await fetch(result.photo_url,{cache:'no-store'});if(!response.ok)throw Error('Could not read captured JPEG');
    const blob=await response.blob();const jpeg=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsDataURL(blob);});
    pending.resolve({...result,jpeg,stream_width:null,stream_height:null});
  }catch(e){pending.reject(e);}
};
function predict(image,kind){
  const requestId=kind+'-'+id();return new Promise(resolve=>{
    const timer=setTimeout(()=>{pending.delete(requestId);resolve({error:'Prediction timed out',request_id:requestId});},35000);
    pending.set(requestId,{resolve,timer,width:image.width,height:image.height});bridge.predict(requestId,image.jpeg);
  });
}
window.nativePrediction=result=>{const p=pending.get(result.request_id);if(p){clearTimeout(p.timer);pending.delete(result.request_id);p.resolve(CapturePlanner.validatePrediction(result,p.width,p.height));}};
function countVisible(result){return (result.predictions||[]).filter(p=>p.confidence>=Number($('confidence').value)).length;}
function predictionText(result){return CapturePlanner.predictionSummary(result,Number($('confidence').value));}
function renderDiagnostics(result){
  const parts=[];if(review)parts.push(review.image.width+' × '+review.image.height+' px · width 3 : height 4');
  if(review&&review.image.settings&&typeof review.image.settings.torch_enabled==='boolean')parts.push('Phone torch '+(review.image.settings.torch_enabled?'ON':'OFF'));
  if(result.model){parts.push('Model '+(result.model.name||'detector')+' · SHA '+String(result.model.sha256||'unknown').slice(0,12));}
  $('reviewDiagnostics').textContent=parts.join(' · ');
}
function drawBoxes(result){const c=$('boxes');if(!review)return;c.width=review.image.width;c.height=review.image.height;const ctx=c.getContext('2d');ctx.clearRect(0,0,c.width,c.height);ctx.lineWidth=Math.max(2,c.width/350);ctx.font=Math.max(16,c.width/45)+'px sans-serif';
  for(const p of result.predictions||[]){if(p.confidence<Number($('confidence').value))continue;const [x1,y1,x2,y2]=p.bbox_xyxy;ctx.strokeStyle='#9ce6c0';ctx.fillStyle='#9ce6c0';ctx.strokeRect(x1,y1,x2-x1,y2-y1);ctx.fillText(p.confidence.toFixed(2),x1,Math.max(22,y1-7));}
}
async function capture(extra){
  if(!task||busy||review)return;
  busy=true;$('live').checked=false;renderTask();
  try{
    // Native 12 MP stills are independent of the low-resolution live preview.
    if(!hasStillCamera())throw Error('Install Gripper Capture 0.2.0 for native 12 MP still capture.');
    const image=await stillPhoto();review={image,extra,guide:sceneGuides&&sceneGuides.tasks[task.task_id],task:JSON.parse(JSON.stringify(task)),prediction:{error:'Not evaluated'}};
    $('frozen').src=image.jpeg;$('frozen').style.display='block';$('video').style.visibility='hidden';$('boxes').width=image.width;$('boxes').height=image.height;
    $('predictionStatus').textContent='Analysing this captured frame…';
    review.prediction=await predict(image,'capture');
    if(!review.prediction.error&&(review.prediction.width!==image.width||review.prediction.height!==image.height))review.prediction={error:'Prediction dimensions do not match this photo. Save as Not evaluated and retry the connection.'};
    $('predictionStatus').textContent=predictionText(review.prediction);
    $('lastFrame').src=image.jpeg;$('lastFrame').style.display='block';
    $('reviewPrediction').textContent=predictionText(review.prediction);renderDiagnostics(review.prediction);$('reviewTask').textContent=task.task_id+' · '+task.background+' · '+(extra?'Extra example':task.kind.replaceAll('_',' '));$('reviewConfidence').value=$('confidence').value;$('reviewConfText').textContent=Number($('confidence').value).toFixed(2);$('cameraCard').classList.add('hidden');$('taskCard').classList.add('hidden');$('review').classList.remove('hidden');$('outcome').value=review.prediction.error?'not_evaluated':'';
    $('actualCount').value=String(task.items.length);$('confirmed').checked=false;$('lowConfidence').checked=false;$('notes').value='';renderActualItems(task.items);drawBoxes(review.prediction);
    $('save').textContent=extra?'Save extra example':'Save & next';$('review').scrollIntoView({behavior:'smooth',block:'start'});
  }catch(e){show(e.message);review=null;}
  finally{busy=false;renderTask();}
}
function renderActualItems(defaults){
  const values=CapturePlanner.actualItems(Number($('actualCount').value),defaults||[],plan.materials,plan.catalog);$('actualItems').replaceChildren();
  values.forEach((item,i)=>{const row=document.createElement('div');row.className='itemrow';const m=document.createElement('select');m.dataset.field='material';for(const v of plan.materials)m.add(new Option(v,v));m.value=item.material;const p=document.createElement('select');p.dataset.field='pad';for(const v of plan.catalog)p.add(new Option(v.pad_id+' · '+v.name,v.pad_id));p.value=item.pad_id;const copy=document.createElement('input');copy.dataset.field='copy';copy.value=item.copy_id||'A';copy.placeholder='Copy ID: A, B…';copy.maxLength=16;copy.setAttribute('aria-label','Physical specimen copy identifier');row.append(m,p,copy);$('actualItems').append(row);});
}
function actualItems(){return Array.from($('actualItems').children).map(row=>{const material=row.querySelector('[data-field=material]').value,pad_id=row.querySelector('[data-field=pad]').value,copy_id=row.querySelector('[data-field=copy]').value.trim();return {material,pad_id,copy_id,specimen_id:['PLA','RESIN','FLEX'][plan.materials.indexOf(material)]+'-'+pad_id+'-'+copy_id};});}
function clearReview(){review=null;$('cameraCard').classList.remove('hidden');$('taskCard').classList.remove('hidden');$('review').classList.add('hidden');$('frozen').style.display='none';$('video').style.visibility='visible';const c=$('boxes');c.getContext('2d').clearRect(0,0,c.width,c.height);busy=false;renderTask();}
function save(){
  if(!review||busy)return;
  const outcome=$('outcome').value;if(!outcome)return show('Choose an outcome for this exact frame.');
  if(!$('confirmed').checked)return show('Check the actual items/materials before saving.');
  if(review.prediction.error&&outcome!=='not_evaluated')return show('No model result is available for this frame. Use Not evaluated.');
  const items=actualItems();if(items.some(i=>!/^[-_a-zA-Z0-9]{1,16}$/.test(i.copy_id)))return show('Use a short copy identifier such as A or B.');const keys=items.map(i=>i.specimen_id);if(new Set(keys).size!==keys.length)return show('The same physical specimen is listed twice. Use different copy IDs for two real copies of the same design/material.');
  const measuredTilt=review.image.phone_tilt;
  const metadata={schema_version:1,plan_id:plan.plan_id,plan_sha256:plan.plan_sha256,task_id:review.task.task_id,
    session_id:state.session_id,sequence_id:state.session_id+'-'+review.task.background,collection_role:'development',
    captured_at_utc:review.image.captured_at,saved_at_utc:new Date().toISOString(),background:review.task.background,
    background_description:state.backgrounds[review.task.background]||review.task.background,planned_task:review.task,
    scene_guide:review.guide,guide_manifest_sha256:sceneGuides&&sceneGuides.guide_sha256,actual_items:items,actual_target_count:items.length,actual_lighting:state.lighting||'normal_lab',
    phone_torch_enabled:typeof review.image.settings.torch_enabled==='boolean'?review.image.settings.torch_enabled:null,
    contact_faces_up_expected:true,phone_tilt_from_horizontal_degrees:measuredTilt,tilt_reference:'gravity; assumes a horizontal specimen table; approximate, uncalibrated',
    width:review.image.width,height:review.image.height,camera_stream_width:review.image.stream_width,camera_stream_height:review.image.stream_height,
    camera_settings:review.image.settings,outcome,low_confidence:$('lowConfidence').checked,notes:$('notes').value.trim(),
    extra_capture:review.extra,no_failure_found:review.task.kind==='failure_search'&&outcome==='success',
    prediction_status:review.prediction.error?'unavailable':'ok',prediction:review.prediction,display_confidence:Number($('confidence').value),
    device_user_agent:navigator.userAgent,annotation_status:'unlabelled',capture_format:'Native Camera2 JPEG still; upright 3000 × 4000 pixels (12 MP), portrait 3:4; no upscaling; not RAW'};
  busy=true;$('save').disabled=true;bridge.saveCapture(review.image.jpeg,JSON.stringify(metadata));
}
window.nativeSaved=result=>{
  if(window.FieldTest&&window.FieldTest.acceptSaved(result))return;
  busy=false;$('save').disabled=false;if(result.error)return show(result.error);
  const wasExtra=result.extra_capture;refreshRecords();state.last_capture_id=result.capture_id;persist();clearReview();
  if(!wasExtra)task=CapturePlanner.nextTask(plan,state,records);renderTask();
  show('Saved original photo + metadata.'+(result.outcome==='success'?'':' A clearer ordinary reference of the same items can be useful too.'));
  window.scrollTo({top:0,behavior:'smooth'});
};
window.nativeNotice=result=>show(result.error||result.message||'Updated');
window.nativeExported=result=>show(result.error||('Exported '+result.exported+' photos with JSON, CSV and the capture plan.'));
async function liveTick(){
  if(!stream||!$('live').checked||review||busy||liveBusy)return;
  liveBusy=true;
  try{const image=frame(1280),result=await predict(image,'live');if(!review){$('predictionStatus').textContent='Last analysed preview: '+predictionText(result);$('lastFrame').src=image.jpeg;$('lastFrame').style.display='block';}}
  catch(e){$('predictionStatus').textContent=e.message;}finally{liveBusy=false;}
}
async function init(){
  if(!bridge){show('Android bridge unavailable. This page is the bundled Android UI, not a standalone browser app.');return;}
  plan=await (await fetch('capture_plan.json')).json();
  sceneGuides=await (await fetch('scene_guides.json')).json();if(sceneGuides.plan_sha256!==plan.plan_sha256)throw Error('Scene guide version does not match the capture plan');
  try{state=JSON.parse(bridge.getState());}catch(_){state={};}
  state.session_id=state.session_id||'session-'+id();state.skipped=state.skipped||{};state.backgrounds=state.backgrounds||{};state.lighting=state.lighting||'normal_lab';
  refreshRecords();const config=JSON.parse(bridge.getConfig());$('server').value=config.server||'';$('token').value=config.token||'';
  for(const b of plan.backgrounds){const l=document.createElement('label');l.textContent=b;const input=document.createElement('input');input.id='bg-'+b;input.value=state.backgrounds[b]||'';input.placeholder='For example: light lab bench';l.append(input);$('backgroundNames').append(l);}
  $('lighting').value=state.lighting;
  for(const p of plan.catalog){const d=document.createElement('div');d.className='entry';const img=document.createElement('img');img.src=p.reference;img.alt=p.name;const info=document.createElement('div'),b=document.createElement('b'),span=document.createElement('span'),code=document.createElement('code');b.textContent=p.pad_id;span.textContent=p.name;code.textContent=p.filename;info.append(b,span,document.createElement('br'),code);d.append(img,info);$('catalog').append(d);}
  document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>tab(b.dataset.tab));
  $('pair').onclick=()=>{bridge.setConfig($('server').value,$('token').value);show('Connection saved. Start the camera and try a capture.');};
  $('saveSetup').onclick=()=>{for(const b of plan.backgrounds)state.backgrounds[b]=$('bg-'+b).value.trim();state.lighting=$('lighting').value;persist();renderTask();show('Collection setup saved.');};
  $('showGuide').onchange=()=>renderTask();
  $('lighting').onchange=()=>{state.lighting=$('lighting').value;persist();};
  $('startCamera').onclick=()=>{if(stream)pauseCamera();startCamera();};$('capture').onclick=()=>capture(false);$('extra').onclick=()=>capture(true);$('retake').onclick=clearReview;$('save').onclick=save;
  $('actualCount').onchange=()=>{renderActualItems(actualItems());$('confirmed').checked=false;};
  $('actualItems').onchange=()=>$('confirmed').checked=false;
  $('confidence').oninput=()=>{$('confText').textContent=Number($('confidence').value).toFixed(2);if(review){drawBoxes(review.prediction);$('predictionStatus').textContent=predictionText(review.prediction);$('reviewPrediction').textContent=predictionText(review.prediction);}};
  $('reviewConfidence').oninput=()=>{$('confidence').value=$('reviewConfidence').value;$('reviewConfText').textContent=Number($('confidence').value).toFixed(2);$('confidence').oninput();};
  $('skip').onclick=()=>{if(review||busy)return show('Save or retake the current frame first.');if(!task)return;const reason=prompt('Why skip '+task.task_id+'? Missing specimen, unavailable background, etc.');if(!reason||!reason.trim())return;state.skipped[task.task_id]={reason:reason.trim(),at:new Date().toISOString()};persist();task=null;renderTask();};
  $('newSession').onclick=()=>{if(review)return show('Save or retake the current frame first.');state.session_id='session-'+id();persist();renderTask();show('New session started. Existing photos remain saved.');};
  $('export').onclick=()=>{persist();bridge.exportDataset();};
  if(window.FieldTest)window.FieldTest.init();
  persist();renderTask();setInterval(liveTick,1200);setInterval(()=>{try{const t=bridge.getTilt();$('tilt').textContent=Number.isFinite(t)?'Approx. tilt '+Math.round(t)+'°':'Tilt unavailable';}catch(_){}},1000);
}
init().catch(e=>show('Setup failed: '+e.message));
