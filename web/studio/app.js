"use strict";

const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="station-token"]').content;
const state = {station:null, analysis:null, runId:null, frameVersion:null, layer:"overlay", view:"surface", panel:"control", online:false};
const plot = {yaw:-.7, elevation:.7, zoom:1, drag:null};
const lineDraft = {points:[], frameVersion:null, size:null};
let toastTimer, observedError=null, configDirty=false, settingsLoaded=false, editorEdited=false;
const fmt = (n,d=2) => Number.isFinite(n)?n.toFixed(d):"—";
const words = value => String(value||"").replaceAll("_"," ");
const timeLabel = value => value?new Date(value).toLocaleTimeString("en-GB",{hour:"2-digit",minute:"2-digit",timeZone:"Europe/London"}):"—";
const dateLabel = value => value?new Date(value).toLocaleDateString("en-GB",{day:"2-digit",month:"short",timeZone:"Europe/London"}):"—";
function text(id,value){$(id).textContent=value;}
function element(tag,className,content){const n=document.createElement(tag);if(className)n.className=className;if(content!==undefined)n.textContent=content;return n;}
function metric(id,value,unit,d=2){$(id).replaceChildren(document.createTextNode(fmt(value,d)+" "),element("em","",unit));}
function notify(message){text("toast",message);$("toast").hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$("toast").hidden=true,6000);}

async function request(path,body={},options={}){
  const binary=body instanceof Blob||body instanceof ArrayBuffer;
  const response=await fetch(path,{method:"POST",headers:{"X-Station-Token":token,...(!binary?{"Content-Type":"application/json"}:{}),...(options.headers||{})},body:binary?body:JSON.stringify(body)});
  const result=await response.json();if(!response.ok)throw new Error(result.error||`Request failed (${response.status})`);return result;
}
async function action(path,body={},options={}){try{await request(path,body,options);await refresh();return true;}catch(error){notify(error.message);return false;}}
// Network problems and drawing problems are kept apart: only the first means the
// server is unreachable. A drawing error is logged and shown, controls stay usable.
async function fetchState(){
  const control=new AbortController(),timer=setTimeout(()=>control.abort(),6000);
  try{const response=await fetch("/api/state",{signal:control.signal,cache:"no-store"});
    if(!response.ok){let detail="";try{detail=(await response.json()).error||"";}catch{}const e=new Error(detail||`Studio answered ${response.status}`);e.serverError=true;throw e;}
    return await response.json();}
  finally{clearTimeout(timer);}
}
function drawAll(){
  for(const [name,fn] of [["view",render],["belt calibration",showBeltCalibration],["setup",renderSetup],["trials",renderQuick]]){
    try{fn();}catch(error){console.error("Display error in",name,error);if(!drawAll.shown){drawAll.shown=true;notify(`Display error (${name}): ${error.message}. Controls still work.`);setTimeout(()=>drawAll.shown=false,15000);}}
  }
}
async function refresh(){
  state.station=await fetchState();state.online=true;state.failures=0;drawAll();
  if(state.station.run_id!==state.runId){state.runId=state.station.run_id;try{state.analysis=await(await fetch("/api/analysis")).json();$("profile-index").value=0;drawSurface();}catch(error){console.error(error);}}
}
function renderModelPicker(s){
  const pick=$("model-version");
  if(!Array.isArray(s.model_versions)){  // an older Studio server is still running
    if(pick.dataset.key!=="old"){pick.dataset.key="old";const o=element("option","","Restart Studio to list versions");o.value="";pick.replaceChildren(o);}
    pick.disabled=true;return;
  }
  const versions=s.model_versions;
  const key=versions.map(v=>v.name).join("|");
  if(pick.dataset.key!==key){pick.dataset.key=key;pick.replaceChildren(...versions.map(v=>{const o=element("option","",v.name.replaceAll("_"," ")+(v.damage_threshold?` (damage ${fmt(v.damage_threshold,2)})`:""));o.value=v.name;o.title=v.description||"";return o;}));}
  if(document.activeElement!==pick&&s.model_active)pick.value=s.model_active;
  pick.disabled=!!s.busy;
}
async function poll(){
  try{await refresh();}  // render() resets the notice from the server state
  catch(error){
    state.failures=(state.failures||0)+1;console.warn("State refresh failed",state.failures,error);
    if(error.serverError){$("notice").hidden=false;text("notice",`Studio reported a problem (details in outputs/studio/studio.log): ${error.message}`);}
    else if(state.failures>=4){  // about 4 s without any answer: the server really is unreachable
      state.online=false;text("connection-label","Disconnected");$("server-dot").classList.remove("on");
      $("notice").hidden=false;text("notice","Studio is not answering. Is its Terminal window still open? Reconnecting automatically…");
      for(const id of ["move","run-cycle","position-pad","connect-arduino","connect-camera","demo","capture-camera","save-line"])$(id).disabled=true;
    }
  }
  setTimeout(poll,state.online?800:1500);
}

function selectPanel(panel){
  if(!["control","scans","runs","calibration","trials"].includes(panel))panel="control";
  state.panel=panel;
  document.querySelectorAll(".view-panel").forEach(node=>node.hidden=node.id!=="panel-"+panel);
  document.querySelectorAll("[data-panel]").forEach(button=>{const active=button.dataset.panel===panel;button.classList.toggle("active",active);button.setAttribute("aria-selected",String(active));});
  history.replaceState(null,"","#"+panel);
  if(panel==="calibration"&&state.station&&!configDirty)fillSettings(state.station.config);
  if(panel==="scans")drawSurface();
  if(panel==="trials")loadTrials();
}

function render(){
  const s=state.station,c=s.config,hw=s.mode==="hardware",busy=s.busy,camera=s.camera,inspection=s.inspection,plan=s.plan,position=s.positioning||{};
  text("connection-label","Local server connected");$("server-dot").classList.add("on");$("mode").value=s.mode;$("mode").disabled=busy;
  const phases={idle:"Idle",inspecting:"Inspecting",moving:"Moving",positioning:"Approaching",scanning:"Steady scan",analysing:"Analysing",complete:"Complete",stopped:"Stopped",at_line:"At stop line",observation_saved:"Observation saved"};
  text("phase-label",phases[s.phase]||words(s.phase));$("notice").hidden=!s.error;text("notice",s.error||"");
  if(s.error&&s.error!==observedError){notify(s.error);observedError=s.error;}if(!s.error)observedError=null;
  const names={phone_waiting:"Waiting for phone",phone_preview:"Phone preview",dataset_preview:"Sample",dataset:"Sample · trained CV",uploaded_photo:"Photo",camera:"Camera",camera_live:"Live",camera_capture:"Held frame",camera_disconnected:"Offline frame"};
  text("camera-badge",names[camera.source]||"Frame");
  text("frame-label",camera.source==="phone_waiting"?"WAITING FOR PHONE":camera.source==="phone_preview"?"PHONE PREVIEW":camera.source==="camera_live"?"LIVE":camera.source==="camera_capture"?"HELD FRAME":camera.source==="camera_disconnected"?"CAMERA OFFLINE":camera.source==="uploaded_photo"?"PHOTO":"SAMPLE · NOT LIVE");
  text("frame-caption",inspection?`${inspection.objects.length} pad(s) · ${words(inspection.summary.verdict)}`:"No inspection yet");
  text("frame-resolution",inspection?inspection.image_size_px.join(" × "):camera.image_size_px?camera.image_size_px.join(" × "):"No held frame");
  text("pad-count",inspection?String(inspection.objects.length):"—");
  text("confidence",inspection?.objects.length?`${fmt(Math.max(...inspection.objects.map(o=>o.detection_score))*100,1)}%`:"—");
  metric("distance-to-line",position.status==="at_line"?position.gap_mm:plan?.positioning?.gap_to_target_mm,"mm",1);
  $("camera-kind").disabled=busy||camera.connected||!!camera.pairing;
  $("phone-pairing").hidden=!camera.pairing;
  if(camera.pairing){text("phone-address",(camera.pairing.addresses?.length?camera.pairing.addresses:["<Mac Wi-Fi IP>"]).map(a=>`http://${a}:${camera.pairing.port}`).join("  or  "));$("phone-token").value=camera.pairing.token;text("phone-stream-size",camera.image_size_px?`Stream: ${camera.image_size_px.join(" × ")} pixels. Calibrate this stream, not phone still-photo resolution.`:"Waiting for phone preview…");}
  $("camera-dot").classList.toggle("on",camera.connected);text("camera-state",camera.connected?`${camera.input_kind==="phone"?"Phone Wi-Fi":"Camera "+camera.index}${camera.live_detection?" · live":" · held/preview"}`:"Camera disconnected");
  renderModelPicker(s);
  text("model-state",s.model.status==="ready"?`${s.model.name} · ${s.model.stages.join(" + ")}`:s.model.status==="loading"?"Loading models…":"Models load on first inspection");
  $("connect-camera").querySelector("span").textContent=(camera.connected||camera.pairing)?"Disconnect camera":"Connect camera";
  $("connect-camera").disabled=busy;$("capture-camera").disabled=busy||!camera.connected;$("save-observation").disabled=busy||!inspection;
  $("demo").disabled=busy||hw||camera.connected;$("upload-image").disabled=busy||camera.connected;
  text("arduino-badge",hw?(s.conveyor.connected?"Arduino connected":"Arduino disconnected"):"Conveyor: simulated");
  text("scanner-status",s.analysis?(s.analysis.summary.simulated?"Scanner: simulated data":"Scanner: imported data"):"Scanner: SDK not connected");
  $("arduino-connect").hidden=!hw;$("connect-arduino").disabled=busy;$("serial-port").disabled=busy||s.conveyor.connected;
  text("connect-arduino",s.conveyor.connected?"Disconnect Arduino":"Connect Arduino");
  $("move").disabled=busy||(hw&&(!s.conveyor.connected||c.conveyor.calibrated!==true));
  $("move-reverse").disabled=$("move").disabled||(hw&&!s.conveyor.can_reverse);
  // An older Studio server does not report can_reverse and would ignore the direction (moving forward): keep it off.
  const oldServer=hw&&s.conveyor.connected&&s.conveyor.can_reverse===undefined;
  $("move-reverse").title=oldServer?"Restart Studio to enable Reverse":hw&&s.conveyor.connected&&!s.conveyor.can_reverse?"This Arduino firmware cannot reverse; upload firmware/conveyor/conveyor.ino":"Run the belt backwards by this distance";
  $("move-reverse").innerHTML=oldServer?'Restart Studio for Reverse':'<svg class="icon flip"><use href="/vendor/fontawesome/icons.svg#arrow-right"/></svg> Reverse';
  $("distance").max=c.conveyor.max_cycle_travel_mm;$("speed").max=c.conveyor.position_speed_mm_s;
  text("belt-travel",s.conveyor.position_known?`${fmt(s.conveyor.position_mm)} mm simulated travel`:"Belt position unmeasured");
  text("control-note",hw?"Bounded firmware required. Stop ends pulses; motor power stays on.":"Simulation does not send hardware commands.");
  metric("approach-speed",c.conveyor.position_speed_mm_s,"mm/s",1);metric("scan-speed",c.scan.speed_mm_s,"mm/s",1);
  const stop=c.positioning?.stop_line;
  const align=state.station.config.camera?.travel_alignment;text("line-status",stop?`${fmt(stop.clearance_mm,1)} mm clearance · line ${fmt(stop.tilt_deg??0,1)}° to travel · ${align?`belt direction corrected ${fmt(align.total_rotation_deg,1)}°`:"belt direction not measured yet"} · ${stop.calibrated?"registered":"unmeasured"}`:"Select the two belt-side marks");
  text("calibration-state",c.camera.calibrated&&c.conveyor.calibrated&&stop?.calibrated?"Calibrated":"Set up calibration");
  text("plan-status",plan?`${fmt(plan.position_move.distance_mm,1)} mm approach · ${plan.scan_move?fmt(plan.scan_move.distance_mm,1)+" mm scan":"scan not planned (laser position not measured)"}`:position.status==="at_line"?"Position verified. Scan phase ready.":inspection?s.plan_error||"Capture again":"Capture one pad to calculate travel");
  text("position-status",position.status==="at_line"?(position.simulated?"Simulated stop position":"Camera verified stop"):position.status==="verification_failed"?"Position verification failed":position.corrections?`${position.corrections} camera correction(s)`:"");
  $("position-pad").disabled=busy||!plan||(hw&&(!s.conveyor.connected||!camera.connected||plan.simulation_only||!plan.positioning.line_calibrated||inspection?.source!=="camera_capture"));
  $("run-cycle").disabled=busy||hw||(!plan&&position.status!=="at_line");
  $("run-cycle").querySelector("span").textContent=hw?"Scanner SDK required":position.status==="at_line"?"Start scan preview":"Run cycle preview";
  const motion=busy&&["moving","positioning","scanning"].includes(s.phase);
  text("motion-label",motion?(hw?"Estimated motion progress":"Simulated motion"):position.status==="at_line"?"At stop line":"Idle");
  $("motion-progress").style.width=`${Math.max(0,Math.min(100,s.progress*100))}%`;
  $("stage-approach").classList.toggle("active",motion&&s.phase!=="scanning");$("stage-line").classList.toggle("done",position.status==="at_line");$("stage-scan").classList.toggle("active",s.phase==="scanning");
  text("surface-model-result",inspection?inspection.summary.verdict==="check_surface"?"Review flagged region":inspection.summary.verdict==="surfaces_ok"?"Within learned baseline":words(inspection.summary.verdict):"No inspection");
  renderAnalysis(s.analysis?.summary);renderRuns(s.runs);renderActivity(s.events);$("export-run").disabled=!s.run_id;
  text("setup-calibration",`Camera: ${c.camera.calibrated?"measured":"unmeasured"} · Belt: ${c.conveyor.calibrated?"measured":"unmeasured"}`);
  text("stop-line-badge",stop?(stop.calibrated?"Registered":"Example / unmeasured"):"Not set");
  if(!settingsLoaded){fillSettings(c);settingsLoaded=true;showAutoResult();}
  if(camera.frame_version!==state.frameVersion){
    if(lineDraft.points.length&&lineDraft.frameVersion!==camera.frame_version){resetMarks();notify("Frame changed. Capture & hold before marking the line.");}
    state.frameVersion=camera.frame_version;updateFrame();
  }
  if(inspection){const matchingSize=inspection.image_size_px.every((v,i)=>v===c.camera.image_size_px[i]),marks=matchingSize?stop?.points_xy_px||[]:[];drawLine($("camera-guides"),marks,inspection.image_size_px);drawLine($("line-guides"),lineDraft.points.length?lineDraft.points:marks,inspection.image_size_px);}
  $("save-line").disabled=busy||lineDraft.points.length!==2;
}

function renderAnalysis(a){
  metric("median-height",a?.median_height_mm,"mm");metric("height-spread",a?.height_span_p95_p5_mm,"mm");metric("plane-rms",a?.plane_rms_mm,"mm",3);metric("valid-percent",a?.valid_percent,"%",1);
  text("profile-count",a?String(a.profile_count):"—");text("missing-count",a?String(a.missing_sequences):"—");text("quality-label",a?`${fmt(a.valid_percent,1)}% valid`:"—");$("quality-progress").style.width=`${a?.valid_percent||0}%`;
  text("outcome-symbol",a?(a.verdict==="check_data"?"!":"✓"):"—");
  text("outcome-title",a?({preview_complete:"Preview complete",check_data:"Review data quality",ready_for_review:"Ready for review"}[a.verdict]||"Results"):"No results yet");
  text("outcome-copy",a?(a.simulated?"Simulated profiles, not a physical scan.":"Imported profiles; source and calibration unverified."):"Run a preview or import profiles.");
  text("analysis-note",a?.geometry_region==="camera_pad_envelope"?"Geometry uses the illustrative pad envelope; quality covers the scan window. Severity and strength need experiments.":"Geometry covers the scan window and is not automatically registered to the camera. Severity and strength need experiments.");
}
function renderRuns(runs){
  text("run-count",`${runs.length} run(s)`);const signature=runs.map(r=>r.run_id).join(",");if($("runs-list").dataset.signature===signature)return;$("runs-list").dataset.signature=signature;
  const rows=runs.slice(0,20).map(run=>{const row=element("div","run-row"),identity=element("div");identity.append(element("strong","",run.source==="vision"?"Vision observation":run.simulated?"Simulation":"Imported scan"),element("small","",`${dateLabel(run.created_at)} · ${timeLabel(run.created_at)}`));const open=element("button","text-button","Open");open.addEventListener("click",async()=>{if(await action("/api/runs/open",{run_id:run.run_id}))selectPanel("scans");});row.append(identity,element("span","",run.summary?.profile_count?`${run.summary.profile_count} profiles`:`${run.summary?.pads??0} pads`),element("span","",run.simulated?"Simulated":run.source==="vision"?"Vision":"Unverified"),open);return row;});
  $("runs-list").replaceChildren(...(rows.length?rows:[element("p","empty-copy","No saved runs")]));
}
function renderActivity(events){
  const key=events.map(e=>e.time+e.title).join("");if($("activity-list").dataset.signature===key)return;$("activity-list").dataset.signature=key;
  $("activity-list").replaceChildren(...events.slice(-30).reverse().map(event=>{const row=element("li"),body=element("div","",event.title);row.dataset.kind=event.kind;body.append(element("small","",event.detail));row.append(element("i","activity-dot"),body,element("time","",timeLabel(event.time)));return row;}));
}

function updateFrame(){const version=state.frameVersion||0;$("camera-frame").src=`/api/frame.jpg?v=${version}&raw=${state.layer==="raw"?1:0}`;$("calibration-frame").src=`/api/frame.jpg?v=${version}&raw=1`;}
function fillSettings(c){$("setup-camera-height").value=c.camera.mount_height_mm??"";$("setup-pad-height").value=c.positioning?.pad_height_mm??0;$("setup-approach-speed").value=c.conveyor.position_speed_mm_s;$("setup-scan-speed").value=c.scan.speed_mm_s;$("setup-offset").value=c.scan.laser_line_s_mm;$("setup-rate").value=c.scan.profile_rate_hz;$("stop-clearance").value=c.positioning?.stop_line?.clearance_mm??2;$("stop-tolerance").value=c.positioning?.stop_line?.tolerance_mm??.5;$("config-editor").value=JSON.stringify(c,null,2);configDirty=false;}
function resetMarks(){lineDraft.points=[];lineDraft.frameVersion=null;lineDraft.size=null;text("mark-status","Select the first side mark");$("save-line").disabled=true;$("line-guides").replaceChildren();}
function drawLine(svg,points,size){
  svg.setAttribute("viewBox",`0 0 ${size[0]} ${size[1]}`);svg.setAttribute("preserveAspectRatio","xMidYMid meet");svg.replaceChildren();
  const make=(tag,attrs)=>{const n=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const[k,v]of Object.entries(attrs))n.setAttribute(k,String(v));svg.append(n);};
  if(points.length===2)make("line",{x1:points[0][0],y1:points[0][1],x2:points[1][0],y2:points[1][1]});
  for(const[x,y]of points)make("circle",{cx:x,cy:y,r:Math.max(5,size[0]/140)});
}
$("line-picker").addEventListener("click",event=>{
  const s=state.station,inspection=s?.inspection;if(!inspection)return notify("Inspect or capture a frame first.");
  if(s.camera.connected&&s.camera.source!=="camera_capture")return notify("Capture & hold the camera frame first.");
  const rect=$("calibration-frame").getBoundingClientRect(),[w,h]=inspection.image_size_px,scale=Math.min(rect.width/w,rect.height/h),left=(rect.width-w*scale)/2,top=(rect.height-h*scale)/2;
  const point=[(event.clientX-rect.left-left)/scale,(event.clientY-rect.top-top)/scale];if(point[0]<0||point[0]>=w||point[1]<0||point[1]>=h)return;
  if(lineDraft.points.length===2)resetMarks();lineDraft.frameVersion=s.camera.frame_version;lineDraft.size=[w,h];lineDraft.points.push(point.map(n=>Math.round(n*100)/100));
  text("mark-status",lineDraft.points.length===1?"Select the opposite belt-side mark":"Two marks selected");drawLine($("line-guides"),lineDraft.points,[w,h]);$("save-line").disabled=lineDraft.points.length!==2;
});
$("clear-marks").addEventListener("click",resetMarks);
$("save-line").addEventListener("click",async()=>{if(await action("/api/calibration/stop-line",{points_xy_px:lineDraft.points,image_size_px:lineDraft.size,frame_version:lineDraft.frameVersion,clearance_mm:Number($("stop-clearance").value),tolerance_mm:Number($("stop-tolerance").value)})){resetMarks();fillSettings(state.station.config);notify("Stop line saved. Capture the pad again before hardware positioning.");}});

async function refreshPorts(){try{const data=await(await fetch("/api/ports")).json(),current=$("serial-port").value;$("serial-port").replaceChildren(new Option("Select a port",""),...data.ports.map(p=>new Option(`${p.device} · ${p.description}`,p.device)));if(data.ports.some(p=>p.device===current))$("serial-port").value=current;text("serial-hint",data.serial_available?(data.ports.length?"Bounded firmware · 115200 baud":"No serial ports found"):"Install requirements-station.txt and restart.");}catch(error){notify(error.message);}}
document.querySelectorAll("[data-panel]").forEach(b=>b.addEventListener("click",()=>selectPanel(b.dataset.panel)));
document.querySelectorAll("[data-go]").forEach(b=>b.addEventListener("click",()=>selectPanel(b.dataset.go)));
$("mode").addEventListener("change",async()=>{if(await action("/api/mode",{mode:$("mode").value}))refreshPorts();});
$("stop").addEventListener("click",()=>action("/api/stop"));$("demo").addEventListener("click",()=>action("/api/demo"));
$("connect-camera").addEventListener("click",()=>(state.station?.camera.connected||state.station?.camera.pairing)?action("/api/camera/disconnect"):action("/api/camera/connect",{kind:$("camera-kind").value,index:Number($("camera-index").value),live_detection:$("live-detection").checked}));
$("capture-camera").addEventListener("click",()=>action("/api/camera/capture"));$("live-detection").addEventListener("change",()=>{if(state.station?.camera.connected)action("/api/camera/detection",{enabled:$("live-detection").checked});});
$("save-observation").addEventListener("click",()=>action("/api/observation/save"));
$("upload-image").addEventListener("click",()=>$("image-file").click());$("image-file").addEventListener("change",async e=>{if(e.target.files[0])await action("/api/inspect",e.target.files[0]);e.target.value="";});
$("import-scan").addEventListener("click",()=>$("scan-file").click());$("scan-file").addEventListener("change",async e=>{const file=e.target.files[0];if(file)await action("/api/scan/import",file,{headers:{"X-Filename":encodeURIComponent(file.name)}});e.target.value="";});
$("connect-arduino").addEventListener("click",()=>state.station?.conveyor.connected?action("/api/conveyor/disconnect"):action("/api/conveyor/connect",{port:$("serial-port").value}));
$("devices").addEventListener("toggle",()=>{if($("devices").open)refreshPorts();});
$("move").addEventListener("click",()=>action("/api/conveyor/move",{distance_mm:Number($("distance").value),speed_mm_s:Number($("speed").value)}));
$("move-reverse").addEventListener("click",()=>action("/api/conveyor/move",{distance_mm:Number($("distance").value),speed_mm_s:Number($("speed").value),direction:"reverse"}));
$("position-pad").addEventListener("click",()=>action("/api/position"));$("run-cycle").addEventListener("click",()=>action("/api/cycle"));
$("export-run").addEventListener("click",()=>{if(state.station?.run_id)location.assign(`/api/runs/${state.station.run_id}/bundle.zip`);});
document.querySelectorAll("[data-layer]").forEach(b=>b.addEventListener("click",()=>{state.layer=b.dataset.layer;document.querySelectorAll("[data-layer]").forEach(n=>n.classList.toggle("selected",n===b));updateFrame();}));
document.querySelectorAll("[data-view]").forEach(b=>b.addEventListener("click",()=>{state.view=b.dataset.view;document.querySelectorAll("[data-view]").forEach(n=>n.classList.toggle("selected",n===b));drawSurface();}));
$("import-config").addEventListener("click",()=>$("config-file").click());
$("config-file").addEventListener("change",async e=>{try{if(e.target.files[0]){fillSettings(JSON.parse(await e.target.files[0].text()));configDirty=true;editorEdited=true;notify("Mapping loaded. Save settings to apply.");}}catch(error){notify(error.message);}e.target.value="";});
$("config-editor").addEventListener("input",()=>{configDirty=true;editorEdited=true;try{const c=JSON.parse($("config-editor").value);$("setup-approach-speed").value=c.conveyor.position_speed_mm_s;$("setup-scan-speed").value=c.scan.speed_mm_s;$("setup-offset").value=c.scan.laser_line_s_mm;$("setup-rate").value=c.scan.profile_rate_hz;}catch{/* Allow partial JSON while typing. */}});
for(const id of ["setup-approach-speed","setup-scan-speed","setup-offset","setup-rate"])$(id).addEventListener("input",()=>configDirty=true);
$("save-config").addEventListener("click",async()=>{try{// never write back an old copy: start from the live settings unless the JSON box was edited
const c=editorEdited?JSON.parse($("config-editor").value):structuredClone(state.station.config);c.conveyor.position_speed_mm_s=Number($("setup-approach-speed").value);c.scan.speed_mm_s=Number($("setup-scan-speed").value);c.scan.laser_line_s_mm=Number($("setup-offset").value);c.scan.profile_rate_hz=Number($("setup-rate").value);const camH=$("setup-camera-height").value;if(camH)c.camera.mount_height_mm=Number(camH);else delete c.camera.mount_height_mm;c.positioning=c.positioning||{};c.positioning.pad_height_mm=Number($("setup-pad-height").value||0);if(await action("/api/config",c)){editorEdited=false;configDirty=false;fillSettings(state.station.config);notify("Settings saved. Capture the pad again.");}}catch(error){notify(error.message);}});

const canvas=$("surface-canvas"),ctx=canvas.getContext("2d");
function colour(fraction,alpha=1) {const f=Math.max(0,Math.min(1,fraction));return `rgba(${Math.round(120+135*f)},${Math.round(105+123*f)},${Math.round(80+101*f)},${alpha})`;}
function drawSurface() {
  const rect=canvas.getBoundingClientRect(),width=rect.width,height=rect.height;if(!width||!height)return;
  const dpr=Math.min(2,window.devicePixelRatio||1);canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,width,height);
  const data=state.analysis;
  $("surface-empty").hidden=!!data;
  $("scan-provenance").hidden=!data;
  if(!data){drawEmptyGrid(width,height);text("height-range","No samples yet");text("point-count","Drag to rotate · scroll to zoom");$("profile-index").disabled=true;return;}
  const summary=data.summary,[low,high]=data.bounds,zSpan=Math.max(.001,high[2]-low[2]);
  text("scan-provenance",summary.simulated?"SIMULATED DATA":"IMPORTED · UNVERIFIED");
  text("height-range",`${fmt(low[2],1)} — ${fmt(high[2],1)} mm`);
  text("point-count",`${summary.valid_points.toLocaleString()} valid points${summary.valid_points>data.points.length?" · preview sampled":""}`);
  $("profile-index").disabled=false;$("profile-index").max=data.profiles.length-1;
  const profile=data.profiles[Math.min(Number($("profile-index").value),data.profiles.length-1)];text("profile-number",String(profile.sequence));
  if(state.view==="profile"){drawProfile(profile,width,height);text("view-caption",`PROFILE ${profile.sequence} · TRANSVERSE / HEIGHT IN MM`);return;}
  if(state.view==="heatmap"){drawHeatmap(data,width,height);text("view-caption",summary.longitudinal_units==="mm"?"TRANSVERSE × TRAVEL · MM":"TRANSVERSE MM × PROFILE INDEX");return;}
  text("view-caption",`${summary.longitudinal_units==="mm"?"TRAVEL IN MM":"TRAVEL AS PROFILE INDEX"} · HEIGHT VISUALLY SCALED`);
  const xRange=Math.max(1,high[0]-low[0]),yRange=Math.max(1,high[1]-low[1]),span=Math.max(xRange,yRange),scale=Math.min(width*.78,height*1.6)*plot.zoom;
  const project=(x,y,z)=>{const a=(x-(low[0]+high[0])/2)/span,b=(y-(low[1]+high[1])/2)/span,c=(z-low[2])/zSpan*.27;const rx=a*Math.cos(plot.yaw)-b*Math.sin(plot.yaw),ry=a*Math.sin(plot.yaw)+b*Math.cos(plot.yaw);return [width*.5+rx*scale,height*.60+ry*Math.sin(plot.elevation)*scale-c*scale,ry];};
  ctx.lineWidth=.7;ctx.strokeStyle="#b6b0a81b";
  for(let k=0;k<=8;k++){let f=k/8;line(project(low[0]+xRange*f,low[1],low[2]),project(low[0]+xRange*f,high[1],low[2]));line(project(low[0],low[1]+yRange*f,low[2]),project(high[0],low[1]+yRange*f,low[2]));}
  const ordered=data.points.map(p=>({p,q:project(...p)})).sort((a,b)=>a.q[2]-b.q[2]);
  for(const {p,q} of ordered){ctx.fillStyle=colour((p[2]-low[2])/zSpan,.8);ctx.fillRect(q[0],q[1],Math.max(1.3,1.8*plot.zoom),Math.max(1.3,1.8*plot.zoom));}
  ctx.fillStyle="#aaa49a";ctx.font='9px "Avenir Next",system-ui';ctx.fillText("Cross-belt (mm)",18,23);ctx.textAlign="right";ctx.fillText(summary.longitudinal_units==="mm"?"Travel (mm)":"Profile index",width-18,23);ctx.textAlign="left";
}
function line(a,b){ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();}
function drawEmptyGrid(w,h){ctx.strokeStyle="#b5aa9214";ctx.lineWidth=1;for(let i=-5;i<=5;i++){line([w*.5+i*32,h*.24],[w*.5+i*75,h*.92]);}for(let i=0;i<7;i++){const y=h*.27+Math.pow(i/6,1.5)*h*.62;line([w*.06,y],[w*.94,y]);}}
function drawHeatmap(data,w,h){const [low,high]=data.bounds,xr=Math.max(.001,high[0]-low[0]),yr=Math.max(.001,high[1]-low[1]),zr=Math.max(.001,high[2]-low[2]),left=47,top=24,ww=w-72,hh=h-65;ctx.strokeStyle="#ffffff10";ctx.strokeRect(left,top,ww,hh);const cellX=Math.max(2,ww/Math.max(1,new Set(data.points.map(p=>p[0])).size)*1.1),cellY=Math.max(2,hh/Math.max(1,new Set(data.points.map(p=>p[1])).size)*1.2);for(const [x,y,z] of data.points){ctx.fillStyle=colour((z-low[2])/zr,.85);ctx.fillRect(left+(x-low[0])/xr*(ww-cellX),top+hh-cellY-(y-low[1])/yr*(hh-cellY),cellX,cellY);}ctx.fillStyle="#aaa49a";ctx.font='9px system-ui';ctx.fillText(`${fmt(low[0],0)} mm`,left,h-25);ctx.textAlign="right";ctx.fillText(`${fmt(high[0],0)} mm`,w-25,h-25);ctx.textAlign="left";ctx.fillText(fmt(high[1],1),8,top+8);ctx.fillText(fmt(low[1],1),8,top+hh);}
function drawProfile(p,w,h){const values=p.z_mm.filter((v,i)=>p.valid[i]);if(!values.length){ctx.fillStyle="#bbb6ad";ctx.font="12px system-ui";ctx.fillText("No valid samples in this profile.",24,h/2);return;}const lo=Math.min(...values),hi=Math.max(...values),min=hi-lo<.001?lo-.5:lo-.1*(hi-lo),max=hi-lo<.001?hi+.5:hi+.1*(hi-lo),xs=p.t_mm,xmin=Math.min(...xs),xmax=Math.max(...xs),left=47,top=25,ww=w-72,hh=h-65;ctx.font='9px system-ui';ctx.fillStyle="#aaa49a";ctx.strokeStyle="#ffffff10";ctx.lineWidth=.6;for(let i=0;i<=4;i++){const y=top+i*hh/4;line([left,y],[left+ww,y]);ctx.fillText(fmt(max-(max-min)*i/4,2),5,y+3);}ctx.strokeStyle="#e1c38e";ctx.lineWidth=1.6;ctx.beginPath();let connected=false;xs.forEach((x,i)=>{if(!p.valid[i]){connected=false;return;}const px=left+(x-xmin)/Math.max(.001,xmax-xmin)*ww,py=top+hh-(p.z_mm[i]-min)/Math.max(.001,max-min)*hh;if(connected)ctx.lineTo(px,py);else ctx.moveTo(px,py);connected=true;});ctx.stroke();ctx.fillText(`${fmt(xmin,0)} mm`,left,h-25);ctx.textAlign="right";ctx.fillText(`${fmt(xmax,0)} mm`,w-25,h-25);ctx.textAlign="left";}
$("profile-index").addEventListener("input",()=>{state.view="profile";document.querySelectorAll("[data-view]").forEach(b=>b.classList.toggle("selected",b.dataset.view==="profile"));drawSurface();});
canvas.addEventListener("pointerdown",event=>{if(state.view!=="surface")return;plot.drag={x:event.clientX,y:event.clientY,yaw:plot.yaw,elevation:plot.elevation};canvas.setPointerCapture(event.pointerId);});
canvas.addEventListener("pointermove",event=>{if(!plot.drag)return;plot.yaw=plot.drag.yaw+(event.clientX-plot.drag.x)*.008;plot.elevation=Math.max(.15,Math.min(1.4,plot.drag.elevation+(event.clientY-plot.drag.y)*.005));drawSurface();});
canvas.addEventListener("pointerup",()=>plot.drag=null);canvas.addEventListener("pointercancel",()=>plot.drag=null);
canvas.addEventListener("wheel",event=>{if(!state.analysis||state.view!=="surface")return;event.preventDefault();plot.zoom=Math.max(.5,Math.min(2.5,plot.zoom-event.deltaY*.001));drawSurface();},{passive:false});
new ResizeObserver(drawSurface).observe(canvas);

selectPanel(location.hash.slice(1));poll();

async function loadTrials(){try{
  const response=await fetch('/api/trials');if(!response.ok)throw new Error('Could not load trials');const r=await response.json(),box=$('trial-results');box.replaceChildren();text('trial-baseline',r.pending?`Initial placement saved · ${r.pending.objects.length} detections. Review counts against that baseline; then position and finish.`:'No pending trial. Capture & hold, then Start trial.');
  if(!r.groups.length){box.textContent='No recorded trials yet';return;}
  for(const g of r.groups){const section=element('section','trial-group');section.append(element('h3','',`${g.session} · ${g.mode} · ${g.trials} trials / ${g.specimens} specimens`));
    const table=element('table','');const values=[['Correct / extra / missed detections',`${g.tp} / ${g.fp} / ${g.fn}`],['Detection precision',Number.isFinite(g.precision)?fmt(g.precision*100,1)+'%':'—'],['Detection recall',Number.isFinite(g.recall)?fmt(g.recall*100,1)+'%':'—'],['Successful moves / attempts',`${g.motion_successes} / ${g.motion_attempts}`],['Intact frames flagged / scored',`${g.intact_trials_flagged} / ${g.intact_trials_anomaly_scored} (${g.intact_trials} intact trials)`]];
    for(const [key,title]of [['travel_error_mm','Independent travel'],['independent_stop_error_mm','Independent stop']]){const e=g.errors[key];values.push([title+` (${e.n} measurements)`,e.n?`Bias ${fmt(e.bias)} · MAE ${fmt(e.mae)} · RMS ${fmt(e.rmse)} · worst ${fmt(e.max_absolute)} mm`:'No independent measurements']);}
    for(const [name,value]of values){const tr=element('tr','');tr.append(element('th','',name),element('td','',value));table.append(tr);}section.append(table,element('p','subtle','Separate group for this model and calibration. Surface IoU requires reviewed masks.'));box.append(section);
  }
}catch(e){notify(e.message);}}
$('refresh-trials').onclick=loadTrials;
$('record-trial').onclick=async()=>{if(await action('/api/trials',{session:$('trial-session').value,specimen:$('trial-specimen').value,expected:Number($('trial-expected').value),true_positive:Number($('trial-tp').value),surface_review:$('trial-surface').value,condition:$('trial-condition').value,motion_outcome:$('trial-motion').value,commanded_mm:$('trial-command').value,actual_mm:$('trial-actual').value,stop_error_mm:$('trial-stop').value,notes:$('trial-notes').value})){notify('Recording trial; refresh results when complete.');setTimeout(loadTrials,1000);}};
function showAutoResult(){const c=state.station?.config?.camera;if(!c?.auto_calibration){text('auto-result','');return;}text('auto-result',`Calibrated ${c.calibration_id}: check error max ${c.check_max_error_mm.toFixed(2)} mm, RMS ${c.check_rms_error_mm.toFixed(2)} mm on ${c.auto_calibration.corners} corners (half fit, half check). Valid inside the board area only.`);}
$('auto-calibrate').onclick=async()=>{const ok=await action('/api/calibration/auto-camera',{measured_bar_mm:Number($('auto-bar').value),travel:$('auto-travel').value,max_error_mm:Number($('auto-limit').value),square_mm:18,inner:'9x7',plane:'checkerboard on the belt'});if(ok){settingsLoaded=false;showAutoResult();notify('Camera calibrated. Set the stop line again: a new mapping clears it.');}};
function showBeltCalibration(){const st=state.station;if(!st)return;const b=st.belt_calibration||{},belt=st.config?.conveyor||{},a=belt.auto_calibration;let line=b.message||'';if(b.status==='needs_reposition')line='⚠ '+line;if(a&&b.status!=='running'&&b.status!=='needs_reposition')line=`${a.pulses_per_mm.toFixed(3)} pulses/mm from ${a.runs} camera-measured moves · fit residual max ${a.residual_max_mm.toFixed(3)} mm, RMS ${a.residual_rms_mm.toFixed(3)} mm`+(a.run_scale_sd_percent!=null?` · run-to-run SD ${a.run_scale_sd_percent.toFixed(2)}%`:'');text('belt-auto-status',line);$('belt-auto').querySelector?.('span');$('belt-auto').textContent=b.status==='needs_reposition'||(b.status==='running'&&!st.busy)?'Continue':'Measure belt with camera';const checks=(belt.ruler_checks||[]).filter(c=>c.pulses_per_mm===belt.pulses_per_mm);text('ruler-status',st.belt_ruler_pending?`Moved ${st.belt_ruler_pending.predicted_mm.toFixed(1)} mm (predicted). Type the ruler reading and save.`:checks.length?`${checks.length} ruler check(s): errors ${checks.map(c=>(c.error_mm>=0?'+':'')+c.error_mm.toFixed(2)+' mm ('+(c.error_percent>=0?'+':'')+c.error_percent.toFixed(2)+'%)').join(', ')}`:'No ruler checks yet.');}
$('belt-auto').onclick=()=>action('/api/calibration/belt-auto',{action:'run'});
$('belt-auto-reset').onclick=()=>action('/api/calibration/belt-auto',{action:'reset'});
$('ruler-move').onclick=()=>action('/api/calibration/belt-ruler-move',{distance_mm:Number($('ruler-distance').value)});
$('ruler-save').onclick=async()=>{if(await action('/api/calibration/belt-ruler-record',{measured_mm:Number($('ruler-measured').value)}))$('ruler-measured').value='';};
function stepState(id,done,info,attention=false){const row=$(id);row.classList.toggle('done',!!done);row.classList.toggle('attention',!!attention);row.querySelector('.step-tick').textContent=done?'✓':row.dataset.n||(row.dataset.n=row.querySelector('.step-tick').textContent);text(id+'-info',info);}
function renderSetup(){const st=state.station;if(!st)return;const cam=st.camera||{},cfg=st.config||{},belt=cfg.conveyor||{},c=cfg.camera||{},b=st.belt_calibration||{};
  const camOk=!!cam.connected,pair=cam.pairing;
  stepState('step-camera',camOk,camOk?`Streaming ${cam.image_size_px?cam.image_size_px.join(' × '):''}${cam.input_kind==='phone'?' from the phone':''}`:pair?`On the phone (Setup & pads): URL ${(pair.addresses?.length?pair.addresses:['<Mac IP>']).map(a=>`http://${a}:${pair.port}`)[0]} · token ${pair.token} · Save & test → Collect → Start live preview → Start / stop station stream`:'Phone app: Gripper Field Test 0.5.1. Press Connect, then follow the line shown here.',!camOk&&!!pair);
  $('setup-camera').hidden=camOk||!!pair;
  const ard=st.conveyor||{};stepState('step-arduino',ard.connected,ard.connected?`Connected on ${ard.port}`:'Plug in the USB cable; the conveyor firmware must be uploaded once.');$('setup-arduino').hidden=!!ard.connected;
  const calibrated=c.calibrated&&belt.calibrated;let info=calibrated?`Camera error max ${Number(c.check_max_error_mm).toFixed(2)} mm · belt ${Number(belt.pulses_per_mm).toFixed(2)} pulses/mm`:'Tape the checkerboard to the belt near the start of the view, then press Calibrate.';
  if(b.status==='needs_reposition'||b.status==='running'&&!st.busy){info=b.message;$('setup-calibrate').textContent='Continue';}else if(st.operation==='calibrating'&&st.busy){info=b.message||'Calibrating…';$('setup-calibrate').textContent='Calibrating…';}else $('setup-calibrate').textContent=calibrated?'Recalibrate':'Calibrate';
  stepState('step-calibrate',calibrated&&!['needs_reposition','running'].includes(b.status),info,b.status==='needs_reposition');
  const checks=(belt.ruler_checks||[]).filter(k=>k.pulses_per_mm===belt.pulses_per_mm);
  stepState('step-ruler',checks.length>=2,st.belt_ruler_pending?`Moved ${st.belt_ruler_pending.predicted_mm.toFixed(1)} mm by the belt scale. Read the ruler, type the real travel, Save.`:checks.length?checks.map(k=>`${k.measured_mm.toFixed(1)} mm measured (${k.error_mm>=0?'+':''}${k.error_mm.toFixed(2)} mm, ${k.error_percent>=0?'+':''}${k.error_percent.toFixed(1)}%)`).join(' · '):'Pad on the belt, square on its front face, read a rule fixed to the frame before and after.');
  const line=cfg.positioning?.stop_line;stepState('step-line',!!line,line?`Clearance ${line.clearance_mm} mm, tolerance ${line.tolerance_mm} mm`:'Two clicks on marks across the belt (Calibration tab).');
  const ready=camOk&&ard.connected&&calibrated&&line;text('setup-badge',ready?'Ready for trials':'Not ready');}
$('setup-camera').onclick=()=>action('/api/camera/connect',{kind:'phone',live_detection:false});
$('setup-arduino').onclick=()=>action('/api/setup/arduino',{});
for(const id of ['setup-bar','setup-travel']){const saved=localStorage.getItem(id);if(saved)$(id).value=saved;$(id).addEventListener('change',()=>localStorage.setItem(id,$(id).value));}
$('setup-calibrate').onclick=()=>action('/api/setup/calibrate',{measured_bar_mm:Number($('setup-bar').value),travel:$('setup-travel').value,max_error_mm:1.0,square_mm:18});
$('setup-ruler-move').onclick=()=>action('/api/calibration/belt-ruler-move',{distance_mm:30});
$('setup-ruler-save').onclick=async()=>{if(await action('/api/calibration/belt-ruler-record',{measured_mm:Number($('setup-ruler-mm').value)}))$('setup-ruler-mm').value='';};
$('setup-line').onclick=()=>selectPanel('calibration');
function renderQuick(){const q=state.station?.quick;if(!q)return;text('quick-message',q.message||'Not running.');text('quick-badge',q.auto?(q.phase==='armed'?'Armed':'Auto-start on'):'Auto-start off');
  if(document.activeElement!==$('quick-auto'))$('quick-auto').checked=!!q.auto;if(q.specimen&&document.activeElement!==$('quick-specimen')&&!$('quick-specimen').value)$('quick-specimen').value=q.specimen==='pad'?'':q.specimen;
  const s=q.stats;if(!s){$('quick-stats').replaceChildren();return;}const f=v=>v==null?'—':(v>=0?'':'')+v.toFixed(2);
  const cells=[['Trials',s.trials],['Moved to line',`${s.motion_successes} / ${s.motion_attempts}`],['Stop error n',s.n],['Bias (mm)',f(s.bias_mm)],['MAE (mm)',f(s.mae_mm)],['RMSE (mm)',f(s.rmse_mm)],['SD (mm)',f(s.sd_mm)],['Max |error| (mm)',f(s.max_abs_mm)],['Missed / extra detections',`${s.detection_misses} / ${s.extra_detections}`]];
  $('quick-stats').replaceChildren(...cells.map(([k,v])=>{const d=document.createElement('div'),a=document.createElement('small'),b=document.createElement('strong');a.textContent=k;b.textContent=String(v);d.append(a,b);return d;}));}
$("model-version").addEventListener("change",async e=>{if(await action("/api/model/select",{version:e.target.value}))notify(`CV version ${e.target.value} selected. It loads on the next inspection; capture the pad again.`);});
$('quick-run').onclick=()=>action('/api/quick/run',{specimen:$('quick-specimen').value||'pad'});
$('quick-auto').onchange=()=>action('/api/quick/auto',{enabled:$('quick-auto').checked,specimen:$('quick-specimen').value||'pad'});
$('quick-specimen').addEventListener('change',()=>{if(state.station?.quick?.auto)action('/api/quick/auto',{enabled:true,specimen:$('quick-specimen').value||'pad'});});
$('fit-mapping').onclick=async()=>{try{await action('/api/calibration/fit',{points:JSON.parse($('mapping-points').value),max_error_mm:Number($('mapping-max-error').value)});settingsLoaded=false;}catch(e){notify(e.message);}};
$('fit-belt').onclick=async()=>{try{await action('/api/calibration/belt',{samples:JSON.parse($('belt-samples').value)});settingsLoaded=false;}catch(e){notify(e.message);}};

$('start-trial').onclick=async()=>{if(await action('/api/trials/start'))setTimeout(loadTrials,1000);};
