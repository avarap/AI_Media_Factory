// Only the selected reference appears in the private review panel.
const references = (() => {
  const el = id => document.getElementById(id);
  const route = '/v1/screening/references';
  const labels = {match:'Mismo ejercicio',variant:'Variante',partial:'Referencia parcial',manual:'Consulta manual'};
  const terms = {
    'body weight':'peso corporal', dumbbell:'mancuerna', band:'banda', abductors:'abductores',
    abs:'abdominales', ankles:'tobillos', biceps:'bíceps', calves:'gemelos', chest:'pecho',
    core:'zona media', deltoids:'deltoides', delts:'deltoides', feet:'pies', forearms:'antebrazos',
    glutes:'glúteos', hamstrings:'isquiotibiales', 'hip flexors':'flexores de cadera',
    'lower back':'zona lumbar', obliques:'oblicuos', pectorals:'pectorales', quadriceps:'cuádriceps',
    rhomboids:'romboides', 'rotator cuff':'manguito rotador', shoulders:'hombros',
    trapezius:'trapecio', traps:'trapecio', triceps:'tríceps', 'upper back':'espalda alta'
  };
  let index, selected, current, generation = 0;
  async function get(suffix='') {
    const response = await fetch(route+suffix,{cache:'no-store',headers:{'X-AMF-Studio':'1'}});
    if(!response.ok) throw Error('Referencia no disponible');
    return response.json();
  }
  function options() {
    const needle = el('refQuery').value.toLowerCase().trim();
    const results = el('refOptions');
    results.replaceChildren();
    if(!index) return;
    for(const [id,name] of index.options){
      if((id+' '+name).toLowerCase().includes(needle)) results.add(new Option(id+' · '+name,id));
      if(results.length===60) break;
    }
    if(!results.length) results.add(new Option('Sin resultados',''));
    results.selectedIndex = -1;
  }
  function steps() {
    const list = el('refInstructions');
    list.replaceChildren();
    if(!current) return;
    list.lang = el('refLang').value;
    for(const text of current.steps[list.lang]){
      const li=document.createElement('li');
      li.textContent=text;
      list.append(li);
    }
    list.scrollTop=0;
  }
  function showGif(row, request) {
    const box=el('refAnimation');
    box.textContent='Cargando GIF…';
    const img=new Image(180,180);
    img.alt='Referencia animada de '+row.name;
    img.referrerPolicy='no-referrer';
    img.onload=()=>{if(request===generation) box.replaceChildren(img)};
    img.onerror=()=>{
      if(request===generation) box.textContent='No se pudo cargar el GIF. Puedes abrirlo en GitHub.';
    };
    img.src=row.gif;
  }
  async function choose(id, manual=false) {
    const request = ++generation;
    const kind = manual?'manual':selected.kind;
    const badge = el('refMatch');
    badge.dataset.kind=kind;
    badge.textContent=labels[kind];
    el('refCheck').textContent=manual?'Ficha elegida manualmente. Comprueba qué partes coinciden con V3.':selected.check;
    el('refBody').hidden=true;
    el('refAnimation').replaceChildren();
    current=null;
    if(!id) return;
    try {
      const row = await get('/'+id);
      if(generation!==request) return;
      current=row;
      el('refName').textContent=row.id+' · '+row.name;
      el('refLink').href=row.url;
      showGif(row, request);
      const muscles = [row.target,...row.secondary].map(x=>terms[x]||x);
      el('refMuscles').textContent='Ficha externa · '+(terms[row.equipment]||row.equipment)+' · Principal: '+muscles[0]+
        (muscles.length>1?' · Secundarios: '+muscles.slice(1).join(', '):'');
      steps();
      el('refBody').hidden=false;
    } catch {
      if(generation===request) badge.textContent='Ficha no disponible';
    }
  }
  function clear(){
    generation++;
    index=selected=current=null;
    el('comparison').hidden=true;
    for(const id of ['refName','refCheck','refAnimation','refMuscles','refInstructions','refLicense','refOptions']) el(id).replaceChildren();
    el('refLink').removeAttribute('href');
    el('refQuery').value='';
  }
  async function show(item) {
    const request=++generation;
    el('comparison').hidden=true;
    el('refQuery').value='';
    el('refSearch').open=false;
    el('refCredit').open=false;
    try {
      const data=index||await get();
      if(request!==generation) return;
      index=data;
      selected=data.mapping[item.slug];
      if(!selected) return;
      el('revTitle').textContent=item.id.slice(0,2)+' · '+selected.title;
      el('refSource').href=data.source;
      el('refLicense').textContent=data.license+'\n'+data.notice;
      el('comparison').hidden=false;
      options();
      await choose(selected.id);
    } catch {
      if(request===generation) {
        clear();
        el('comparison').hidden=false;
        el('refBody').hidden=true;
        el('refMatch').textContent='Sin conexión';
        el('refCheck').textContent='No se pudo consultar el catálogo. La revisión de V3 sigue disponible.';
      }
    }
  }
  el('refQuery').oninput=options;
  el('refLang').onchange=steps;
  el('refOptions').onchange=e=>{if(selected&&e.target.value)choose(e.target.value,true)};
  el('refReset').onclick=()=>{if(selected){el('refQuery').value='';options();choose(selected.id)}};
  return {show,clear};
})();
