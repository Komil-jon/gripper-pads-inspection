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
