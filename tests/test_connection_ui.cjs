/* Native bridge UI fixture; not an Android networking or TLS integration test. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
class Element{
 constructor(){this.value='';this.disabled=false;this.textContent='';this.hidden=new Set();this.classList={add:x=>this.hidden.add(x),toggle:(x,on)=>on?this.hidden.add(x):this.hidden.delete(x)};}
}
const elements=Object.fromEntries(['server','token','pair','connectionStatus','useLocalHttp'].map(id=>[id,new Element()]));
const el=id=>elements[id],calls=[],ctx={document:{getElementById:el},show(message){ctx.notice=message;}};ctx.window=ctx;
const bridge={localHttpAlternative(value){return value==='https://192.168.1.20:8766'?'http://192.168.1.20:8766':'';},testConnection(server,token){calls.push({server,token});}};
el('server').value='https://192.168.1.20:8766';el('token').value='fixture-token';vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.resolve(__dirname,'../android/app/src/main/assets/connection-setup.js'),'utf8'),ctx);
ctx.ConnectionSetup.init(bridge);
assert.equal(el('server').value,'https://192.168.1.20:8766','Do not silently downgrade an explicit HTTPS URL');
assert.equal(el('useLocalHttp').hidden.has('hidden'),false);
el('useLocalHttp').onclick();assert.equal(el('server').value,'http://192.168.1.20:8766');assert.equal(calls.length,0,'Correction does not send a token until the user tests');
el('pair').onclick();assert.equal(calls.length,1);assert.equal(el('pair').disabled,true);assert.match(el('connectionStatus').textContent,/Checking/);
ctx.nativeConnection({error:'The Mac responded, but the pairing token is incorrect.'});assert.equal(el('pair').disabled,false);assert.match(el('connectionStatus').textContent,/incorrect/);
assert.equal(el('token').value,'fixture-token');
el('pair').onclick();ctx.nativeConnection({server:'http://192.168.1.20:8766',field_inspection_ready:true});assert.match(el('connectionStatus').textContent,/all three stages ready/);
ctx.nativeConnection({server:'http://192.168.1.20:8766',field_inspection_ready:false});assert.match(el('connectionStatus').textContent,/Start_field_test_server/);
console.log('PASS: explicit HTTP correction, checking/failure/success states, token retained and detector-only warning.');
