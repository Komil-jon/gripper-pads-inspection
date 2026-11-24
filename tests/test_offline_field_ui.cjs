const assert=require('node:assert/strict');
const {ctx,$,sessions,records,order}=require('./test_field_ui.cjs');
const plan=require('../android/app/src/main/assets/offline-plan.js');
const expected=plan.create();
assert.equal(expected.length,40);assert.equal(new Set(expected.map(p=>p.specimen_id)).size,37);
assert.deepEqual(expected.filter(p=>p.condition==='damaged').map(p=>p.specimen_id),['FLEX80-P01-A','FLEX80-P02-A','FLEX80-P03-A']);
assert.deepEqual(expected.slice(34).map(p=>p.specimen_id),['PLA-P01-A','PLA-P01-A','PLA-P02-A','PLA-P02-A','PLA-P03-A','PLA-P03-A']);
let failSave=false,cancel=false,lastImage=null;
const still=ctx.stillPhoto;
ctx.stillPhoto=async guide=>{if(cancel){cancel=false;throw Error('Capture cancelled');}return still(guide);};
ctx.AndroidCapture.createFieldSession=data=>{
 const input=JSON.parse(data);assert.equal(input.capture_mode,'offline_40');assert.equal(input.target_trials,40);
 const session={...input,session_id:'field_00000000-0000-0000-0000-000000000001',created_at_utc:'2026-11-24T14:00:00Z',capture_plan:expected,capture_plan_id:plan.id,inspection_profile_id:null};
 sessions.push(session);ctx.nativeFieldSession(session);
};
ctx.AndroidCapture.saveCapture=(jpeg,data)=>{
 order.push('save_original');
 if(failSave){failSave=false;lastImage=jpeg;ctx.FieldTest.acceptSaved({error:'Disk fixture failure'});return;}
 if(lastImage){assert.equal(jpeg,lastImage,'Retry must use the same original');lastImage=null;}
 const m=JSON.parse(data),i=records.length;
 assert.equal(m.actual_items[0].specimen_id,expected[i].specimen_id);
 assert.equal(m.actual_items[0].condition,expected[i].condition);
 Object.assign(m,{capture_id:'cap_'+i,trial_index:i+1,inspection_status:'pending',capture_mode:'offline_40'});records.push(m);ctx.FieldTest.acceptSaved(m);
};
ctx.AndroidCapture.inspectFieldCapture=()=>{throw Error('Offline capture must never request inference');};
async function main(){
 $('fieldMode').value='offline_40';$('fieldCount').value='1';$('fieldPosition').value='centre';ctx.FieldTest.init();
 assert.equal($('fieldTarget').value,'40');assert.equal($('fieldTarget').disabled,true);
 $('fieldMounted').checked=true;$('fieldStart').onclick();assert.equal(sessions.length,0,'Require explicit known-condition confirmation');
 $('fieldPlanConfirmed').checked=true;$('fieldStart').onclick();assert.equal(sessions.length,1);
 assert.equal(ctx.FieldPicker.read()[0].specimen_id,'PLA-P04-A');
 $('fieldConfirmed').checked=true;cancel=true;await $('fieldCapture').onclick();assert.equal(records.length,0);
 assert.equal(ctx.FieldPicker.read()[0].specimen_id,'PLA-P04-A');
 $('fieldConfirmed').checked=true;failSave=true;await $('fieldCapture').onclick();assert.equal(records.length,0);
 assert.equal($('fieldCapture').disabled,true,'Protect pending original from replacement');
 $('fieldRetrySave').onclick();assert.equal(records.length,1);assert.equal(ctx.busy,false);
 for(let i=1;i<40;i++){
  $('fieldNext').onclick();assert.equal(ctx.FieldPicker.read()[0].specimen_id,expected[i].specimen_id);
  if(i===16){ctx.FieldTest.init();assert.equal(ctx.FieldPicker.read()[0].specimen_id,'FLEX80-P01-A','Resume at first damaged specimen');}
  if(i===2){const item=$('fieldItems').children[0].querySelectorAll('[data-field]').find(e=>e.dataset.field==='specimen_id');item.value='PLA-P01-A';$('fieldConfirmed').checked=true;await $('fieldCapture').onclick();assert.equal(records.length,i,'Wrong specimen must not advance the plan');item.value=expected[i].specimen_id;}
  $('fieldConfirmed').checked=true;await $('fieldCapture').onclick();assert.equal(records.length,i+1);
  assert.equal(records[i].width,3000);assert.equal(records[i].height,4000);
  assert.equal($('fieldStageControls').classList.contains('hidden'),true);
 }
 assert.equal(order.includes('inspect'),false);assert.equal($('fieldCapture').disabled,true);
 await $('fieldCapture').onclick();assert.equal(records.length,40);
 assert.match($('fieldPlanned').textContent,/All 40/);$('fieldExport').onclick();assert.equal(ctx.exported,sessions[0].session_id);
 assert(records.every(r=>r.inspection_status==='pending'&&!r.inspection_summary));
 console.log('PASS: exact 40-photo sequence, 37 specimen IDs, 3 known-damaged specimens, no server calls, cancelled capture, failed-save retry, restart/resume, wrong-specimen protection, target limit and export.');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
