/* Socket-free UI workflow test: real bundled field-test.js with a small DOM and
   native-bridge fixture. Does not claim browser layout or Android hardware coverage. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.resolve(__dirname,'../android/app/src/main/assets');
class Element {
 constructor(tag='div'){this.tag=tag;this.children=[];this.dataset={};this.value='';this.checked=false;this.disabled=false;this.textContent='';this.hidden=new Set();this.classList={add:x=>this.hidden.add(x),remove:x=>this.hidden.delete(x),toggle:(x,on)=>{if(on)this.hidden.add(x);else this.hidden.delete(x);},contains:x=>this.hidden.has(x)};}
 append(...items){this.children.push(...items);}
 add(option){this.children.push(option);if(!this.value)this.value=option.value;}
 replaceChildren(...items){this.children=[...items];}
 setAttribute(key,value){this[key]=value;}
 querySelectorAll(selector){let result=[];for(const child of this.children){if(selector==='[data-field]'&&child.dataset.field)result.push(child);result.push(...child.querySelectorAll(selector));}return result;}
 scrollIntoView(){}
}
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');const ids=[...html.matchAll(/id="([^"]+)"/g)].map(x=>x[1]);
assert.equal(ids.length,new Set(ids).size,'HTML IDs must remain unique');
const elements=Object.fromEntries(ids.map(id=>[id,new Element()]));
const $=id=>{assert(elements[id],'Missing HTML element '+id);return elements[id];};
const sessions=[],records=[],order=[];let offline=false,reviewCalls=0;
const ctx={console,Date,Math,JSON,Number,Set,Map,Object,Array,String,Promise,encodeURIComponent,
 document:{getElementById:$,createElement:tag=>new Element(tag)},Option:function(text,value){const e=new Element('option');e.textContent=text;e.value=value;return e;},
 state:{lighting:'normal_lab'},busy:false,review:null,navigator:{userAgent:'UI workflow fixture'},plan:{materials:['PLA','Grey resin','Flexible 50A'],catalog:[{pad_id:'P01',name:'pad',reference:'pads/P01.png'}]},persist(){},renderTask(){},show(message){ctx.lastMessage=message;},
 stillPhoto:async guide=>{assert.equal(guide.field_test,true);order.push('camera');return {jpeg:'data:image/jpeg;base64,fixture',width:3000,height:4000,captured_at:'2026-11-23T20:00:00Z',phone_tilt:1,settings:{capture_api:'Camera2 TEMPLATE_STILL_CAPTURE',torch_enabled:false}};}}
ctx.window=ctx;
ctx.AndroidCapture={
 fieldSessions:()=>JSON.stringify(sessions),savedCaptures:()=>JSON.stringify(records),
 createFieldSession(data){const input=JSON.parse(data);const s={...input,session_id:'field_00000000-0000-0000-0000-000000000000',created_at_utc:'2026-11-23T20:00:00Z',inspection_profile_id:null};sessions.push(s);ctx.nativeFieldSession(s);},
 saveCapture(jpeg,data){order.push('save_original');const m=JSON.parse(data);assert.equal(m.collection_role,'field_evaluation');assert.equal(m.actual_items_confirmed,true);assert.equal(m.actual_items[0].condition,'intact');m.capture_id='cap_'+records.length;m.trial_index=records.length+1;m.inspection_status='pending';m.stage_review={detection:'not_reviewed',segmentation:'not_reviewed',damage:'not_reviewed'};records.push(m);ctx.FieldTest.acceptSaved(m);},
 inspectFieldCapture(id){order.push('inspect');const m=records.find(r=>r.capture_id===id);assert(m,'The original must be committed before inference');
  if(offline){m.inspection_status='unavailable';m.inspection_error='Wi-Fi unavailable';ctx.nativeFieldInspection({capture:m});return;}
  m.inspection_status='ok';m.inspection_summary={pads:1,surfaces_flagged:0,surfaces_not_scored:0,verdict:'surfaces_ok'};m.inspection_seconds=.8;
  sessions[0].inspection_profile_id='1'.repeat(64);sessions[0].inspection_profile={model_folder:'v3',detector_confidence:.75};
  ctx.nativeFieldInspection({capture:m,inspection:{objects:[{detection_score:.9,body:{area_px:100},contact_surface:{area_px:80},surface_damage:{status:'within_normal',score:.2,threshold:1}}]}});
 },
 reviewFieldCapture(id,data){reviewCalls++;const m=records.find(r=>r.capture_id===id);Object.assign(m,JSON.parse(data));ctx.nativeFieldReviewed(m);},
 exportFieldSession(id){ctx.exported=id;}
};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.join(root,'field-picker.js'),'utf8'),ctx);vm.runInContext(fs.readFileSync(path.join(root,'field-test.js'),'utf8'),ctx);
async function main(){
 $('fieldMode').value='connected';$('fieldTarget').value='50';$('fieldCount').value='1';$('fieldPosition').value='centre';ctx.FieldTest.init();
 $('fieldStart').onclick();assert.match(ctx.lastMessage,/Confirm the fixed phone position/);assert.equal(sessions.length,0);
 $('fieldName').value='Conveyor test';$('fieldSetup').value='Phone fixed above belt';$('fieldMounted').checked=true;$('fieldStart').onclick();
 assert.equal(sessions[0].target_trials,50);assert.equal(ctx.state.field_session_id,sessions[0].session_id);
 const row=$('fieldItems').children[0],field=name=>row.querySelectorAll('[data-field]').find(e=>e.dataset.field===name);
 assert.equal(field('condition').value,'unknown','Do not assume the pads are intact from their appearance');
 field('pad_id').value='P01';field('pad_id').onchange();field('material').value='PLA';field('material').onchange();
 assert.equal(field('specimen_id').value,'PLA-P01-A','Generate the known naming from real choices');assert.equal(field('specimen_id').readOnly,true);
 field('condition').value='intact';
 await $('fieldCapture').onclick();assert.equal(records.length,0,'Unchecked scene cannot be captured');
 $('fieldConfirmed').checked=true;await $('fieldCapture').onclick();assert.deepEqual(order,['camera','save_original','inspect']);
 assert.equal(ctx.state.field_specimens[0].specimen_id,'PLA-P01-A');assert.equal(ctx.state.field_draft[0].pad_id,'P01');
 $('fieldNext').onclick();assert.equal($('fieldReview').classList.contains('hidden'),true);assert.equal($('fieldConfirmed').checked,false);
 assert.equal(ctx.FieldPicker.read()[0].specimen_id,'PLA-P01-A','Reuse the same physical specimen without retyping');ctx.FieldTest.refresh();
 assert.equal(records.length,1);assert.match($('fieldProgress').textContent,/1 \/ 50 captured · 1 analysed/);
 assert.equal($('fieldDetection').value,'','No automatic success review');assert.equal($('fieldSegmentation').value,'');assert.equal($('fieldDamage').value,'');
 assert.match($('fieldModel').textContent,/Locked model profile/);assert.equal(records[0].width,3000);assert.equal(records[0].height,4000);
 $('fieldToggle').onclick();assert.match($('fieldPhoto').src,/overlay\.jpg/);$('fieldToggle').onclick();assert.match($('fieldPhoto').src,/image\.jpg/);
 $('fieldSaveReview').onclick();assert.equal(reviewCalls,0);
 $('fieldDetection').value='correct';$('fieldSegmentation').value='good';$('fieldDamage').value='correct';$('fieldInclusion').value='exclude';
 $('fieldSaveReview').onclick();assert.equal(reviewCalls,0,'Exclusions require a reason');$('fieldExclusion').value='Blurred';$('fieldSaveReview').onclick();
 assert.equal(records[0].inclusion,'exclude');assert.equal(records.length,1,'Excluded images remain saved');
 offline=true;$('fieldConfirmed').checked=true;await $('fieldCapture').onclick();assert.equal(records.length,2);
 assert.equal(records[1].inspection_status,'unavailable');assert.equal(records[1].inspection_summary,undefined);assert.equal($('fieldToggle').disabled,true);
 assert.equal($('fieldDetection').value,'not_evaluated');assert.equal($('fieldSegmentation').value,'not_evaluated');assert.equal($('fieldDamage').value,'not_evaluated');
 assert.match($('fieldProgress').textContent,/2 \/ 50 captured · 1 analysed · 1 awaiting analysis · 1 excluded/);
 $('fieldSaveReview').onclick();assert.equal(records[1].stage_review.detection,'not_evaluated');assert.equal(records.length,2);
 $('fieldExport').onclick();assert.equal(ctx.exported,sessions[0].session_id);
 sessions[0].target_trials=2;ctx.FieldTest.refresh();assert.equal($('fieldCapture').disabled,true,'Stop at target without hiding failed trials');
 assert.equal($('fieldHistory').children.length,2);assert.equal(ctx.busy,false);
 const before=records.length;$('fieldCount').value='2';$('fieldCount').onchange();const second=$('fieldItems').children[1];
 const secondField=name=>second.querySelectorAll('[data-field]').find(e=>e.dataset.field===name);secondField('pad_id').value='P01';secondField('pad_id').onchange();secondField('material').value='PLA';secondField('material').onchange();secondField('condition').value='intact';
 $('fieldConfirmed').checked=true;await $('fieldCapture').onclick();assert.equal(records.length,before,'Duplicate physical IDs must be rejected before opening the camera');
 secondField('copy_id').value='B';secondField('copy_id').oninput();assert.equal(secondField('specimen_id').value,'PLA-P01-B');assert.equal($('fieldConfirmed').checked,false);
 console.log('PASS: saved specimens, generated IDs, honest unknown conditions, duplicate-copy protection; fixed session, pre-analysis truth, save-before-inference, three-stage review, failed/excluded retention, exact session export and target counter.');
}
module.exports={ctx,$,sessions,records,order};
if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=1;});
