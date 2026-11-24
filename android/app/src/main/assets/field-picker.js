'use strict';
(function(root){
  const el=id=>document.getElementById(id);
  function raw(){return Array.from(el('fieldItems').children).map(row=>Object.fromEntries(Array.from(row.querySelectorAll('[data-field]')).map(e=>[e.dataset.field,e.value.trim()])));}
  function read(){return raw().map(({custom_design,...item})=>({...item,pad_id:item.pad_id==='custom'?custom_design:item.pad_id}));}
  function remember(actual){
    state.field_specimens=state.field_specimens||[];
    for(const item of actual){const i=state.field_specimens.findIndex(p=>p.specimen_id===item.specimen_id);if(i<0)state.field_specimens.push({...item});else state.field_specimens[i]={...item};}
    state.field_draft=actual;state.field_lighting=el('fieldLighting').value;persist();
  }
  function input(text,field,value){const wrap=document.createElement('label');wrap.textContent=text;const item=document.createElement('input');item.dataset.field=field;item.value=value||'';item.maxLength=80;wrap.append(item);return {wrap,item};}
  function render(defaults){
    const old=Array.isArray(defaults)?defaults:read();el('fieldItems').replaceChildren();
    for(let index=0;index<Number(el('fieldCount').value);index++){
      const v=old[index]||{},row=document.createElement('div');row.className='fieldItem';
      const heading=document.createElement('b');heading.textContent='Actual pad '+(index+1);row.append(heading);
      const savedLabel=document.createElement('label');savedLabel.textContent='Saved specimen';const saved=document.createElement('select');saved.add(new Option('Choose once below / new physical copy',''));
      for(const p of state.field_specimens||[])saved.add(new Option(p.specimen_id+' · '+p.material,p.specimen_id));
      saved.value=(state.field_specimens||[]).some(p=>p.specimen_id===v.specimen_id)?v.specimen_id:'';savedLabel.append(saved);row.append(savedLabel);
      saved.onchange=()=>{const values=read(),p=(state.field_specimens||[]).find(p=>p.specimen_id===saved.value);values[index]=p?{...p}:{};render(values);};
      const details=document.createElement('details');details.open=!v.specimen_id;const summary=document.createElement('summary');summary.textContent='Design, material and physical copy';details.append(summary);
      const designLabel=document.createElement('label');designLabel.textContent='Design (match the shape, not the photo row)';const design=document.createElement('select');design.dataset.field='pad_id';design.add(new Option('Choose design…',''));
      for(const p of plan.catalog)design.add(new Option(p.pad_id+' · '+p.name,p.pad_id));
      if(v.pad_id&&!plan.catalog.some(p=>p.pad_id===v.pad_id))design.add(new Option(v.pad_id,v.pad_id));
      design.add(new Option('Other design / name once','custom'));design.value=v.pad_id||'';designLabel.append(design);details.append(designLabel);
      const gallery=document.createElement('div');gallery.className='fieldDesignGallery';
      for(const p of plan.catalog){const button=document.createElement('button');button.className='quiet';const img=document.createElement('img');img.src=p.reference;img.alt=p.pad_id+' · '+p.name;const name=document.createElement('span');name.textContent=p.pad_id+' · '+p.name;button.append(img,name);button.onclick=()=>{design.value=p.pad_id;update(true);};gallery.append(button);}details.append(gallery);
      const custom=input('Other design name','custom_design',v.custom_design||'');details.append(custom.wrap);
      const materialLabel=document.createElement('label');materialLabel.textContent='Actual material';const material=document.createElement('select');material.dataset.field='material';material.add(new Option('Choose material…',''));
      for(const name of [...new Set([...(plan.materials||[]),'PLA','Grey resin','Flexible 50A','Flexible 80A v2',...(v.material?[v.material]:[])])])material.add(new Option(name,name));
      material.value=v.material||state.field_default_material||'';materialLabel.append(material);details.append(materialLabel);
      const copy=input('Physical copy (A, B…; keep the same letter for the same object)','copy_id',v.copy_id||(v.specimen_id&&v.specimen_id.match(/-([A-Z]+)$/)||[])[1]||'A');copy.item.maxLength=16;details.append(copy.wrap);
      const specimen=input('Specimen ID · filled automatically','specimen_id',v.specimen_id);specimen.item.readOnly=true;row.append(details,specimen.wrap);
      function update(changed){
        custom.wrap.classList.toggle('hidden',design.value!=='custom');
        if(changed||!specimen.item.value){
          const pad=design.value==='custom'?custom.item.value.trim():design.value;
          const prefix=({'PLA':'PLA','Grey resin':'RESIN','Flexible 50A':'FLEX','Flexible 80A v2':'FLEX80'})[material.value]||material.value.toUpperCase().replace(/[^A-Z0-9]+/g,'_');
          specimen.item.value=pad&&prefix?prefix+'-'+pad+'-'+copy.item.value.trim().toUpperCase():'';
        }
        el('fieldConfirmed').checked=false;
      }
      design.onchange=()=>update(true);material.onchange=()=>{state.field_default_material=material.value;persist();update(true);};copy.item.oninput=()=>update(true);custom.item.oninput=()=>update(true);update(false);
      const conditionLabel=document.createElement('label');conditionLabel.textContent='Condition known before analysis';const condition=document.createElement('select');condition.dataset.field='condition';
      for(const [text,value] of [['Unknown / not checked','unknown'],['Intact / undamaged','intact'],['Known damaged','damaged']])condition.add(new Option(text,value));condition.value=v.condition||'unknown';conditionLabel.append(condition);row.append(conditionLabel);el('fieldItems').append(row);
    }
    el('fieldConfirmed').checked=false;
  }
  root.FieldPicker={read,render,remember};
})(window);
