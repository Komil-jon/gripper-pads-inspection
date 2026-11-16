"use strict";

const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="station-token"]').content;
const state = {station: null, analysis: null, runId: null, frameVersion: null, layer: "overlay", view: "surface", online: false};
const plot = {yaw: -.7, elevation: .7, zoom: 1, drag: null};
let toastTimer, settingsReturnFocus, configEdited = false, observedError = null;
const fmt = (value, decimals = 2) => Number.isFinite(value) ? value.toFixed(decimals) : "—";
const words = value => String(value || "").replaceAll("_", " ");
const timeLabel = value => value ? new Date(value).toLocaleTimeString("en-GB", {hour:"2-digit", minute:"2-digit", timeZone:"Europe/London"}) : "—";
const dateLabel = value => value ? new Date(value).toLocaleDateString("en-GB", {day:"2-digit", month:"short", timeZone:"Europe/London"}) : "—";
function text(id, value) { $(id).textContent = value; }
function metric(id, value, unit, decimals=2) { $(id).replaceChildren(document.createTextNode(fmt(value, decimals)+" "), Object.assign(document.createElement("em"),{textContent:unit})); }
function element(tag, className, content) { const node=document.createElement(tag); if(className)node.className=className; if(content!==undefined)node.textContent=content; return node; }
function notify(message) { text("toast",message); $("toast").hidden=false; clearTimeout(toastTimer); toastTimer=setTimeout(()=>$("toast").hidden=true,6500); }

async function request(path, body={}, options={}) {
  const raw = body instanceof Blob || body instanceof ArrayBuffer;
  const response = await fetch(path,{method:"POST",headers:{"X-Station-Token":token,...(!raw?{"Content-Type":"application/json"}:{}),...(options.headers||{})},body:raw?body:JSON.stringify(body)});
  const data = await response.json();
  if(!response.ok)throw new Error(data.error||`Request failed (${response.status})`);
  return data;
}
async function action(path, body={}, options={}) {
  try { await request(path,body,options); await refresh(); }
  catch(error) { notify(error.message); }
}
async function refresh() {
  const response=await fetch("/api/state");
  if(!response.ok)throw new Error("Station connection lost");
  state.station=await response.json();state.online=true;render();
  if(state.station.run_id!==state.runId) {
    state.runId=state.station.run_id;
    state.analysis=await (await fetch("/api/analysis")).json();
    $("profile-index").value=0;
    drawSurface();
  }
}
async function poll() {
  try { await refresh(); }
  catch(error) {
    state.online=false;text("connection-label","Connection lost");
    $("notice").hidden=false;$("notice").className="notice";text("notice","The local server is unreachable. Controls are unavailable until it reconnects.");
    for(const id of ["move","run-cycle","position-pad","connect-arduino","connect-camera","demo","capture-camera"])$(id).disabled=true;
  }
  setTimeout(poll,state.online?800:1800);
}

function render() {
  const s=state.station, busy=s.busy, hardware=s.mode==="hardware", inspection=s.inspection, plan=s.plan, camera=s.camera;
  text("connection-label","Local server online");$("mode").value=s.mode;$("mode").disabled=busy;
  const phaseNames={idle:"Ready for your next inspection",inspecting:"Inspecting the source frame",moving:"Conveyor in motion",positioning:"Positioning the pad",scanning:"Collecting profile preview",analysing:"Reading the surface",complete:"Inspection ready to review",stopped:"Station stopped",error:"An action needs attention",saving:"Saving the observation",observation_saved:"Observation saved"};
  text("phase-label",phaseNames[s.phase]||words(s.phase));
  const notice=s.error;
  $("notice").hidden=!notice;$("notice").className="notice";text("notice",notice||"");
  if(notice&&notice!==observedError) {notify(notice);observedError=notice;}
  if(!notice)observedError=null;
  const sourceNames={dataset_preview:"Dataset preview",dataset:"Dataset frame",camera:"Camera connected",camera_live:"Live detection",camera_disconnected:"Camera offline",camera_capture:"Held capture",uploaded_photo:"Uploaded photo"};
  const badge=$("camera-badge");badge.classList.toggle("live",camera.connected);badge.lastChild.textContent=sourceNames[camera.source]||"Source frame";
  text("frame-label",camera.source==="camera_live"?"LIVE CAMERA · DETECTION":camera.source==="camera_disconnected"?"LAST CAMERA FRAME · OFFLINE":camera.source==="camera_capture"?"HELD CAMERA FRAME":camera.source==="uploaded_photo"?"UPLOADED PHOTO":camera.source==="dataset"?"DATASET FRAME · TRAINED CV":"SAMPLE FRAME · NOT LIVE");
  text("frame-caption",inspection?`${inspection.objects.length} pad${inspection.objects.length===1?"":"s"} · ${words(inspection.summary.verdict)}`:"Your trained models are one click away.");
  text("frame-resolution",inspection?inspection.image_size_px.join(" × "):"1024 × 768");
  if(camera.frame_version!==state.frameVersion) {state.frameVersion=camera.frame_version;updateFrame();}
  text("pad-count",inspection?String(inspection.objects.length):"—");
  text("confidence",inspection?.objects.length?`${fmt(Math.max(...inspection.objects.map(o=>o.detection_score))*100,1)}%`:"—");
  metric("pad-length",plan?.geometry.length_along_belt_mm,"mm",1);
  metric("inference",inspection?.inference_seconds?inspection.inference_seconds*1000:null,"ms",0);
  $("camera-dot").classList.toggle("on",camera.connected);
  text("camera-state",camera.connected?`Camera ${camera.index} ${camera.live_detection?"· detecting":"· preview"}`:"Camera disconnected");
  text("model-state",s.model.status==="loading"?"Loading your trained models…":s.model.status==="ready"?`${s.model.name} · ${s.model.stages.join(" + ")}`:"Existing CV pipeline · loads on first inspection");
  text("connect-camera",camera.connected?"Disconnect ↗":"Connect camera ↗");
  $("capture-camera").hidden=!camera.connected;$("capture-camera").disabled=busy;
  $("connect-camera").disabled=busy;$("demo").disabled=busy||hardware||camera.connected;
  $("upload-image").disabled=busy||camera.connected;$("save-observation").disabled=busy||!inspection;
  text("arduino-badge",hardware?(s.conveyor.connected?"Arduino connected":"Disconnected"):"Simulated");
  $("arduino-badge").classList.toggle("live",s.conveyor.connected);
  $("arduino-connect").hidden=!hardware;
  text("connect-arduino",s.conveyor.connected?"Disconnect":"Connect");
  $("connect-arduino").disabled=busy;
  $("serial-port").disabled=busy||s.conveyor.connected;
  $("move").disabled=busy||(hardware&&(!s.conveyor.connected||s.config.conveyor.calibrated!==true));
  $("speed").max=s.config.conveyor.position_speed_mm_s;$("distance").max=s.config.conveyor.max_cycle_travel_mm;
  const motion=["moving","positioning","scanning"].includes(s.phase)&&busy;
  document.body.classList.toggle("is-moving",motion);document.body.classList.toggle("is-scanning",s.phase==="scanning"&&busy);
  text("motion-label",motion?(hardware?"ESTIMATED PROGRESS":"PREVIEW MOTION"):"IDLE");
  $("motion-progress").style.width=`${Math.max(0,Math.min(100,s.progress*100))}%`;
  $("pad-schematic").style.transform=`translateX(${motion?Math.min(150,s.progress*150):s.phase==="complete"?150:0}px)`;
  const travel=s.conveyor.position_known?`${fmt(s.conveyor.position_mm)} mm` : "Unmeasured";
  $("belt-travel").replaceChildren(document.createTextNode(travel+" "),element("small","",hardware?"belt position":"simulated travel"));
  const calibrated=s.config.camera.calibrated===true&&s.config.conveyor.calibrated===true;
  text("calibration-state",calibrated?"Measured mapping loaded":"Calibration needed");
  text("offset-label",`${fmt(s.config.scan.laser_line_s_mm,0)} mm · ${calibrated?"configured":"provisional"}`);
  text("station-caption",hardware?"Commanded pulses ≠ measured belt position.":"Fixed camera. Controlled forward travel.");
  text("plan-status",plan?`${fmt(plan.position_move.distance_mm,1)} mm to position · ${fmt(plan.scan_move.speed_mm_s,1)} mm/s scan`:(inspection?s.plan_error||"New capture needed":"Inspect a pad to calculate its position"));
  $("position-pad").disabled=busy||!plan||(hardware&&(!s.conveyor.connected||plan.simulation_only||inspection?.source!=="camera_capture"));
  $("run-cycle").disabled=busy||!plan||hardware;
  $("run-cycle").querySelector("span").textContent=hardware?"Scanner SDK connection required":"Run inspection preview";
  $("run-cycle").querySelector("small").textContent=hardware?"NOT CONNECTED":"SIMULATION";
  text("control-note",hardware?"Forward bounded moves · calibrated belt required · no encoder feedback":"No hardware commands. Preview motion plays at up to 4× speed.");
  text("scanner-status",s.analysis?(s.analysis.summary.simulated?"Simulated profiles":"Imported · provenance unverified"):"SDK not connected");
  text("surface-model-result",inspection?inspection.summary.verdict==="check_surface"?"Review flagged surface":inspection.summary.verdict==="surfaces_ok"?"Within learned baseline":inspection.summary.verdict==="no_pads"?"No pad detected":"Not scored / model unavailable":"Awaiting inspection");
  renderAnalysis(s.analysis?.summary);
  renderRuns(s.runs);renderActivity(s.events);
  $("export-run").disabled=!s.run_id;
  const stage=s.phase==="positioning"||s.phase==="moving"?"position":s.phase==="scanning"?"scan":s.phase==="analysing"||s.phase==="complete"?"review":"observe";
  let before=true;document.querySelectorAll("[data-step]").forEach(node=>{node.classList.toggle("current",node.dataset.step===stage);node.classList.toggle("done",before&&node.dataset.step!==stage);if(node.dataset.step===stage)before=false;});
}

function renderAnalysis(a) {
  metric("median-height",a?.median_height_mm,"mm");metric("height-spread",a?.height_span_p95_p5_mm,"mm");metric("plane-rms",a?.plane_rms_mm,"mm",3);metric("valid-percent",a?.valid_percent,"%",1);
  text("profile-count",a?String(a.profile_count):"—");text("missing-count",a?String(a.missing_sequences):"—");
  text("quality-label",a?`${fmt(a.valid_percent,1)}% valid`:"—");$("quality-progress").style.width=`${a?.valid_percent||0}%`;
  text("outcome-symbol",a?(a.verdict==="check_data"?"!":"✓"):"○");
  const titles={preview_complete:"Preview complete",check_data:"Review capture quality",ready_for_review:"Ready for your review"};
  text("outcome-title",a?titles[a.verdict]||"Ready for review":"Waiting for a scan");
  text("outcome-copy",a?(a.simulated?"Synthetic profiles. No physical inspection was performed.":"Imported geometry. Confirm calibration and source before drawing conclusions."):"Your measurements and data quality will appear here.");
  text("analysis-note",a?(a.geometry_region==="camera_pad_envelope"?"Geometry uses the illustrative camera pad envelope. Capture quality covers the scan window. Severity and strength need experiments.":a.simulated?"Geometry covers the full simulated scan window. Severity and strength need experiments.":"Geometry covers the imported scan window; it is not registered to the camera frame. Severity and strength need experiments."):"Geometry and data quality guide your review. Crack severity and holding strength need experimental validation.");
}

function renderRuns(runs) {
  text("run-count",`${runs.length} RUN${runs.length===1?"":"S"}`);
  const signature=runs.map(r=>r.run_id).join(",");if($("runs-list").dataset.signature===signature)return;$("runs-list").dataset.signature=signature;
  const nodes=runs.slice(0,6).map(run=>{
    const row=element("div","run-row"),identity=element("div");
    identity.append(element("strong","",run.source==="vision"?"Vision observation":run.simulated?"Inspection preview":"Imported scan"),element("small","",`${dateLabel(run.created_at)} · ${timeLabel(run.created_at)}`));
    const count=element("span","",run.summary?.profile_count?`${run.summary.profile_count} profiles`:`${run.summary?.pads??0} pads`);
    const badge=element("span","",run.source==="vision"?"Vision only":run.simulated?"Simulated":"Unverified import");
    const open=element("button","text-button","Open ↗");open.addEventListener("click",()=>action("/api/runs/open",{run_id:run.run_id}));
    row.append(identity,count,badge,open);return row;
  });
  $("runs-list").replaceChildren(...(nodes.length?nodes:[element("p","empty-copy","Completed previews and imported scans are saved here automatically.")]));
}
function renderActivity(events) {
  const signature=events.map(e=>e.time+e.title).join("");if($("activity-list").dataset.signature===signature)return;$("activity-list").dataset.signature=signature;
  $("activity-list").replaceChildren(...events.slice(-8).reverse().map(event=>{
    const row=element("li"),body=element("div","",event.title);row.dataset.kind=event.kind;body.append(element("small","",event.detail));
    row.append(element("i","activity-dot"),body,element("time","",timeLabel(event.time)));return row;
  }));
}
function updateFrame() {$("camera-frame").src=`/api/frame.jpg?v=${state.frameVersion||0}&raw=${state.layer==="raw"?1:0}`;}

function openSettings() {
  if(!state.station)return;settingsReturnFocus=document.activeElement;const c=state.station.config;
  $("settings-backdrop").hidden=false;document.body.style.overflow="hidden";
  fillSettings(c);$("camera-index").value=state.station.camera.index;
  $("setup-calibration").textContent=`Camera: ${c.camera.calibrated?"measured":"unmeasured"} · Belt: ${c.conveyor.calibrated?"measured":"unmeasured"}`;
  $("close-settings").focus();
}
function fillSettings(c) {$("setup-offset").value=c.scan.laser_line_s_mm;$("setup-scan-speed").value=c.scan.speed_mm_s;$("setup-rate").value=c.scan.profile_rate_hz;$("config-editor").value=JSON.stringify(c,null,2);configEdited=false;}
function closeSettings() {$("settings-backdrop").hidden=true;document.body.style.overflow="";settingsReturnFocus?.focus();}
async function refreshPorts() {
  try {const data=await (await fetch("/api/ports")).json();const current=$("serial-port").value;
    $("serial-port").replaceChildren(new Option("Select a port",""),...data.ports.map(p=>new Option(`${p.device} · ${p.description}`,p.device)));if(data.ports.some(p=>p.device===current))$("serial-port").value=current;
    text("serial-hint",data.serial_available?(data.ports.length?"Bounded-move firmware · 115200 baud":"No serial ports found. Connect the Arduino and refresh hardware mode."):"Serial dependency missing. Install requirements-station.txt, then restart.");
  }catch(error){notify(error.message);}
}

$("mode").addEventListener("change",async()=>{await action("/api/mode",{mode:$("mode").value});if(state.station?.mode==="hardware")await refreshPorts();});
$("stop").addEventListener("click",()=>action("/api/stop"));
$("demo").addEventListener("click",()=>action("/api/demo"));
$("save-observation").addEventListener("click",async()=>{await action("/api/observation/save");notify("Saving the source frame and vision results. Export the bundle when ready.");});
$("upload-image").addEventListener("click",()=>$("image-file").click());
$("image-file").addEventListener("change",async event=>{const file=event.target.files[0];if(file)await action("/api/inspect",file);event.target.value="";});
$("import-scan").addEventListener("click",()=>$("scan-file").click());
$("scan-file").addEventListener("change",async event=>{const file=event.target.files[0];if(file)await action("/api/scan/import",file,{headers:{"X-Filename":encodeURIComponent(file.name)}});event.target.value="";});
$("connect-camera").addEventListener("click",()=>state.station?.camera.connected?action("/api/camera/disconnect"):action("/api/camera/connect",{index:Number($("camera-index").value),live_detection:$("live-detection").checked}));
$("capture-camera").addEventListener("click",()=>action("/api/camera/capture"));
$("live-detection").addEventListener("change",()=>{if(state.station?.camera.connected)action("/api/camera/detection",{enabled:$("live-detection").checked});});
$("connect-arduino").addEventListener("click",()=>state.station?.conveyor.connected?action("/api/conveyor/disconnect"):action("/api/conveyor/connect",{port:$("serial-port").value}));
$("move").addEventListener("click",()=>action("/api/conveyor/move",{distance_mm:Number($("distance").value),speed_mm_s:Number($("speed").value)}));
$("position-pad").addEventListener("click",()=>action("/api/position"));
$("run-cycle").addEventListener("click",()=>action("/api/cycle"));
$("export-run").addEventListener("click",()=>{if(state.station?.run_id)window.location.assign(`/api/runs/${state.station.run_id}/bundle.zip`);});
document.querySelectorAll("[data-distance]").forEach(button=>button.addEventListener("click",()=>{$("distance").value=button.dataset.distance;document.querySelectorAll("[data-distance]").forEach(b=>b.classList.toggle("selected",b===button));}));
document.querySelectorAll("[data-layer]").forEach(button=>button.addEventListener("click",()=>{state.layer=button.dataset.layer;document.querySelectorAll("[data-layer]").forEach(b=>b.classList.toggle("selected",b===button));updateFrame();}));
document.querySelectorAll("[data-view]").forEach(button=>button.addEventListener("click",()=>{state.view=button.dataset.view;document.querySelectorAll("[data-view]").forEach(b=>b.classList.toggle("selected",b===button));drawSurface();}));
document.querySelectorAll("[data-setup]").forEach(button=>button.addEventListener("click",openSettings));
$("close-settings").addEventListener("click",closeSettings);$("settings-backdrop").addEventListener("click",event=>{if(event.target===$("settings-backdrop"))closeSettings();});
$("import-config").addEventListener("click",()=>$("config-file").click());
$("config-file").addEventListener("change",async event=>{const file=event.target.files[0];if(file){try{fillSettings(JSON.parse(await file.text()));configEdited=true;notify("Configuration loaded into setup. Save to apply it.");}catch(error){notify(`Invalid configuration: ${error.message}`);}}event.target.value="";});
$("config-editor").addEventListener("input",()=>{configEdited=true;try{const c=JSON.parse($("config-editor").value);$("setup-offset").value=c.scan.laser_line_s_mm;$("setup-scan-speed").value=c.scan.speed_mm_s;$("setup-rate").value=c.scan.profile_rate_hz;}catch{/* Keep partial JSON editable. */}});
$("save-config").addEventListener("click",async()=>{try{const config=JSON.parse($("config-editor").value);config.scan.laser_line_s_mm=Number($("setup-offset").value);config.scan.speed_mm_s=Number($("setup-scan-speed").value);config.scan.profile_rate_hz=Number($("setup-rate").value);await request("/api/config",config);await refresh();closeSettings();notify("Station setup saved. Capture a fresh frame before positioning.");}catch(error){notify(error.message);}});
document.addEventListener("keydown",event=>{
  if($("settings-backdrop").hidden)return;
  if(event.key==="Escape")closeSettings();
  if(event.key==="Tab"){
    const focusable=[...$("settings-backdrop").querySelectorAll('button,input,select,textarea,a[href],summary')].filter(n=>n.getClientRects().length&&!n.disabled);
    if(event.shiftKey&&document.activeElement===focusable[0]){event.preventDefault();focusable.at(-1).focus();}
    else if(!event.shiftKey&&document.activeElement===focusable.at(-1)){event.preventDefault();focusable[0].focus();}
  }
});

const canvas=$("surface-canvas"),ctx=canvas.getContext("2d");
function colour(fraction,alpha=1) {const f=Math.max(0,Math.min(1,fraction));return `rgba(${Math.round(106+149*f)},${Math.round(143+85*f)},${Math.round(144+37*f)},${alpha})`;}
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
const sectionObserver=new IntersectionObserver(entries=>{for(const entry of entries){if(entry.isIntersecting){document.querySelectorAll('.rail-link[href]').forEach(link=>link.classList.toggle("active",link.hash==="#"+entry.target.id));}}},{rootMargin:"-15% 0px -55% 0px"});["station","scans","runs"].forEach(id=>sectionObserver.observe($(id)));
function clock(){text("clock",new Date().toLocaleTimeString("en-GB",{hour:"2-digit",minute:"2-digit",second:"2-digit",timeZone:"Europe/London"}));}clock();setInterval(clock,1000);poll();
