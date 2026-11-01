const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const assets=path.join(__dirname,'../android/app/src/main/assets');
const planner=require(path.join(assets,'planner.js'));
const plan=JSON.parse(fs.readFileSync(path.join(assets,'capture_plan.json')));
assert.equal(planner.nextTask(plan,{skipped:{}},[]).task_id,'T001');
assert.equal(planner.nextTask(plan,{skipped:{T001:{reason:'missing'}}},[]).task_id,'T002');
const records=[{task_id:'T001',background:'B1',actual_items:[],outcome:'success'},
 {task_id:'T001',background:'B1',actual_items:[],outcome:'success'},
 {task_id:'T002',background:'B1',actual_items:[{material:'Flexible 50A'},{material:'Flexible 50A'}],outcome:'missed_pad',extra_capture:true}];
assert.equal(planner.coverage(plan,records).completed,1);
assert.equal(planner.coverage(plan,records).extras,1);
assert.equal(planner.nextTask(plan,{skipped:{}},records).task_id,'T002');
const all=plan.tasks.map(t=>({task_id:t.task_id,background:t.background,actual_items:t.items,outcome:'success'}));
assert.equal(planner.nextTask(plan,{skipped:{}},all),null);
assert.equal(planner.coverage(plan,all).completed,200);
console.log('PASS: task progression, skip/reopen, extras, deduplication and completion.');
for(const [w,h] of [[1920,1080],[1080,1920],[1440,1920],[640,480]]){
 const c=planner.portraitCrop(w,h,1280);assert.equal(c.width*4,c.height*3);assert(c.width<=1280&&c.height<=1280);assert(c.x>=0&&c.y>=0);assert(c.x+c.cropWidth<=w+1e-6&&c.y+c.cropHeight<=h+1e-6);assert(c.width<=c.cropWidth&&c.height<=c.cropHeight);
}
assert.match(planner.predictionSummary({predictions:[],settings:{minimum_confidence:0.05}},0.05),/0 boxes returned.*0.05/);
assert.match(planner.predictionSummary({predictions:[{confidence:0.15}],inference_ms:10},0.25),/0 shown.*1 returned.*0.15/);
assert.match(planner.predictionSummary({error:'Offline'},0.25),/No prediction: Offline/);
console.log('PASS: portrait preview crop matches 3:4 without distortion/upscaling; server-floor and display filtering diagnostics.');

assert.match(planner.validatePrediction({width:3000,height:4000},3000,4000).error,/Incompatible detector response/);
assert.match(planner.validatePrediction({error:'Offline'},3000,4000).error,/Offline/);
console.log('PASS: missing prediction fields are unavailable, never silently zero detections.');
