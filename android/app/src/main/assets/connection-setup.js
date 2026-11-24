'use strict';
(function(root){
  function init(bridge){
    const el=id=>document.getElementById(id);
    function httpHint(){const suggestion=typeof bridge.localHttpAlternative==='function'?bridge.localHttpAlternative(el('server').value):'';el('useLocalHttp').classList.toggle('hidden',!suggestion);return suggestion;}
    el('server').oninput=httpHint;httpHint();
    el('useLocalHttp').onclick=()=>{const suggestion=httpHint();if(!suggestion)return;el('server').value=suggestion;httpHint();el('connectionStatus').textContent='Local HTTP address selected. Tap Save & test connection.';};
    root.nativeConnection=result=>{
      el('pair').disabled=false;
      if(result.error){el('connectionStatus').textContent=result.error;show(result.error);return;}
      el('server').value=result.server;
      el('connectionStatus').textContent='Connected · '+(result.station_camera?'Studio camera receiver ready. Start preview and Station camera.':result.field_inspection_ready?'all three stages ready.':'live detector ready. For all three field-test stages start Start_field_test_server.command on the Mac.');
      el('useLocalHttp').classList.add('hidden');show('Connection checked and saved.');
    };
    el('pair').onclick=()=>{
      if(typeof bridge.testConnection!=='function')return show('Install Gripper Field Test 0.4.2 to check the connection.');
      el('pair').disabled=true;el('connectionStatus').textContent='Checking the Mac address, token and available stages…';bridge.testConnection(el('server').value,el('token').value);
    };
  }
  root.ConnectionSetup={init};
})(window);
