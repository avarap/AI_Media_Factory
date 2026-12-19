'use strict';
const $=id=>document.getElementById(id);
const paths={
 grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 film:'M3 5h18v14H3z M10 9l5 3-5 3z',lock:'M5 10h14v11H5z M8 10V7a4 4 0 0 1 8 0v3',
 search:'M18 10a8 8 0 1 0-16 0 8 8 0 0 0 16 0 M16 16l6 6',
 edit:'M4 16L17 3l4 4L8 20l-5 1z M14 6l4 4',mic:'M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0z M5 10v2a7 7 0 0 0 14 0v-2 M12 19v3',
 play:'M7 4l13 8-13 8z',layers:'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
 refresh:'M20 5v6h-6 M20 11a8 8 0 1 0-1 6',x:'M6 6l12 12M6 18L18 6',
 clock:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M12 7v5l3 2',
 plus:'M5 12h14M12 5v14',grip:'M9 6h.1M15 6h.1M9 12h.1M15 12h.1M9 18h.1M15 18h.1',
 up:'M6 15l6-6 6 6',down:'M6 9l6 6 6-6',download:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',check:'M5 13l4 4L19 7'};
function icon(name){
 return '<svg viewBox="0 0 24 24" fill="'+(name==='play'?'currentColor':'none')+'" stroke="currentColor" stroke-width="'+(name==='grip'?3.4:1.9)+'" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[name]+'"/></svg>';
}
document.querySelectorAll('[data-icon]').forEach(el=>el.insertAdjacentHTML('afterbegin',icon(el.dataset.icon)));
let moves={
 squat:['Sentadilla','Piernas','#e6e2fc','Piernas y glúteos','Flexiona las rodillas y lleva la cadera hacia atrás.'],
 row:['Remo','Espalda','#dcf2eb','Espalda y bíceps','Mantén el tronco estable y acerca los codos a las costillas.'],
 wall:['Flexión de pared','Pecho','#ffe8d9','Pecho y tríceps','Apoya las manos en la pared y acerca el pecho con control.'],
 press:['Press de hombros','Hombros','#e0ecff','Hombros y tríceps','Empuja hacia arriba sin arquear la espalda.'],
 bridge:['Puente de glúteos','Glúteos','#fae3ec','Glúteos','Apoya los pies en la esterilla y eleva la cadera con control.'],
 lateral:['Elevación lateral','Hombros','#fbefcf','Hombros','Abre los brazos sin superar la altura de los hombros.']};
let optionalMoves=new Set(['press','row','lateral']);
let floorMoves=new Set(['bridge']);
const optional=id=>optionalMoves.has(id);
const initial={title:'Full Body',moves:['squat','row','wall','press','bridge'],work:40,rest:20,music:true};
let draft=structuredClone(initial),filter='Todos',connected=false,timer,toastTimer,dragIndex,blobUrl,requestKey,submitting=false;
try{const d=JSON.parse(localStorage.getItem('mif-studio-1'));if(d&&Array.isArray(d.moves)&&d.moves.every(id=>Object.hasOwn(moves,id)))draft=d}catch{}
function save(){try{localStorage.setItem("mif-open",current);localStorage.setItem("mif-topic",$("topic").value);localStorage.setItem('mif-studio-1',JSON.stringify(draft))}catch{}requestKey=null}
function toast(text){clearTimeout(toastTimer);$('toast').hidden=false;$('toast').textContent=text;toastTimer=setTimeout(()=>$('toast').hidden=true,3600)}
function button(text,action,cls='',glyph=''){
 const b=document.createElement('button');b.className=cls;b.textContent=text;b.onclick=action;
 if(glyph)b.insertAdjacentHTML('afterbegin',icon(glyph));return b
}
function show(title,wide=false){
 $('heading').textContent=title;$('content').replaceChildren();$('modal').classList.toggle('wide',wide);
 if(!$('modal').open)$('modal').showModal();return $('content')
}
const closeModal=()=>$('modal').close();
$('close').onclick=closeModal;
$('modal').onclose=()=>{$('content').replaceChildren();if(blobUrl){URL.revokeObjectURL(blobUrl);blobUrl=null}};
function add(id){
 if(draft.moves.length>=12){toast('Máximo de 12 bloques por rutina.');return}
 draft.moves.push(id);save();render();$('sequence').scrollTop=$('sequence').scrollHeight;toast(moves[id][0]+' · Ejercicio añadido');
}
function detail(id){
 const [name,,bg,focus,cue]=moves[id],c=show(name);
 c.innerHTML='<div class="animation" style="background:'+bg+'"><img alt="'+name+'" src="/gallery/'+id+'?animated=true"></div><p class="help"><b>'+focus+'</b> · '+(optional(id)?'Con y sin mancuernas':'Peso corporal')+'</p><p class="help">'+cue+'</p>';
 c.append(button('Añadir a mi rutina',()=>{closeModal();add(id)},'primary','plus'));
}
function clean(s){return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')}
function cards(){
 $('filters').replaceChildren();
 for(const group of ['Todos',...new Set(Object.values(moves).map(m=>m[1]))]){
  const b=button(group,()=>{filter=group;cards()},filter===group?'selected':'');b.setAttribute('aria-pressed',String(filter===group));$('filters').append(b)
 }
 const list=$('cards');list.replaceChildren();
 for(const [id,[name,group,bg,focus]] of Object.entries(moves)){
  if((filter!=='Todos'&&group!==filter)||!clean(name+' '+focus).includes(clean($('query').value.trim()))||($('equipment').value==='Mancuernas'&&!optional(id)))continue;
  const card=document.createElement('article');card.className='card';card.style.setProperty('--bg',bg);
  card.innerHTML='<button class="poster" aria-label="Ver animación de '+name+'"><img alt="" src="/gallery/'+id+'"><span>'+icon('play')+'</span></button><div class="details"><div><h3>'+name+'</h3><p>'+group+' · '+(optional(id)?'Peso opcional':'Sin peso')+'</p></div></div>';
  card.firstChild.onclick=()=>detail(id);
  const plus=button('',()=>add(id),'add','plus');plus.setAttribute('aria-label','Añadir '+name);card.lastChild.append(plus);list.append(card)
 }
 $('count').textContent=list.childElementCount;
 if(!list.childElementCount)list.innerHTML='<p class="empty">No hay ejercicios con esos filtros.</p>';
}
$('query').oninput=cards;$('equipment').onchange=cards;
function reorder(i,j){
 if(i===j||i<0||j<0||i>=draft.moves.length||j>=draft.moves.length)return;
 const y=$('sequence').scrollTop;draft.moves.splice(j,0,draft.moves.splice(i,1)[0]);save();render();$('sequence').scrollTop=y
}
function render(){
 const seq=$('sequence'),n=draft.moves.length;seq.replaceChildren();
 let duration=420+n*draft.work,changes=0;
 draft.moves.forEach((id,i)=>{
  if(i){const change=floorMoves.has(draft.moves[i-1])!==floorMoves.has(id);duration+=change?40:draft.rest;if(change)changes++}
  const row=document.createElement('div');row.className='row';row.draggable=true;
  row.innerHTML='<span class="grip">'+icon('grip')+'</span><img src="/gallery/'+id+'" alt="" style="--bg:'+moves[id][2]+'"><span>'+moves[id][0]+'</span><div class="actions"></div>';
  for(const [g,label,fn,disabled] of [['up','Subir',()=>reorder(i,i-1),i===0],['down','Bajar',()=>reorder(i,i+1),i===n-1],['x','Quitar',()=>{draft.moves.splice(i,1);save();render()},false]]){
   const b=button('',fn,'',g);b.title=label+' '+moves[id][0];b.setAttribute('aria-label',b.title);b.disabled=disabled;row.lastChild.append(b)
  }
  row.ondragstart=e=>{dragIndex=i;e.dataTransfer.setData('text/plain',String(i))};row.ondragend=()=>{dragIndex=null;seq.querySelectorAll('.over').forEach(x=>x.classList.remove('over'))};
  row.ondragover=e=>{e.preventDefault();row.classList.add('over')};row.ondragleave=()=>row.classList.remove('over');
  row.ondrop=e=>{e.preventDefault();if(Number.isInteger(dragIndex))reorder(dragIndex,i)};
  seq.append(row)
 });
 if(!n)seq.innerHTML='<p class="empty">Añade ejercicios con el botón + de la biblioteca.</p>';
 $('summary').textContent=n+' ejercicio'+(n===1?'':'');$('clear').disabled=!n;
 $('duration').innerHTML=icon('clock')+(n?String(Math.floor(duration/60)).padStart(2,'0')+':'+String(duration%60).padStart(2,'0'):'00:00');
 $('note').textContent='Incluye 7 min de introducción, calentamiento y cierre.'+(changes?' Cambios de suelo de 40 s.':'');
 $('generate').disabled=!n||submitting;
}
function fill(){
 $('hud').value=draft.hud||'classic';$('title').value=draft.title;$('music').checked=draft.music;$('work').value=draft.work;$('rest').value=draft.rest;render()
}
for(const id of ['work','rest']){
 for(const t of id==='work'?[20,30,40,50,60]:[10,20,30,40])$(id).add(new Option(t+' s',t));
 $(id).onchange=()=>{draft[id]=Number($(id).value);save();render()}
}
$('title').oninput=()=>{draft.title=$('title').value;save()};
$('music').onchange=()=>{draft.music=$('music').checked;save()};
$('clear').onclick=()=>{const c=show('¿Vaciar la rutina?');c.append(button('Quitar todos los ejercicios',()=>{draft.moves=[];save();render();closeModal()},'primary'))};
$('presets').onclick=()=>{
 const c=show('Plantillas');c.innerHTML='<p class="help">Carga una secuencia editable o genera uno de los vídeos originales de 15 minutos.</p>';
 for(const [slug,name,items] of [['fullbody','Full Body',['squat','row','wall','press','squat','row','wall','bridge']],['hombros','Hombros',['press','lateral','press','lateral','press','lateral','press','lateral']]]){
  const p=document.createElement('p');p.className='help';p.textContent=name;c.append(p,button('Cargar rutina',()=>{loadRoutine({id:'',topic:'',recipe:{...initial,title:name,moves:items}})},'line'),button('Generar original',()=>confirmJob(slug,name),'text','play'))
 }
};
async function api(path,body){
 const r=await fetch('/v1/jobs'+path,{cache:'no-store',method:body?'POST':'GET',headers:{'X-AMF-Studio':'1','Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
 if(!r.ok){if(r.status===401){disconnect()}throw Error(({401:'Sesión caducada. Vuelve a conectar.',422:'Comprueba el nombre y los tiempos.',409:'La clave corresponde a otra rutina.'})[r.status]||'No se pudo completar la petición ('+r.status+').')}
 return r
}
function disconnect(){fileRequest++;jobRequest++;prodJobs=[];prodFiles=[];$('prodFolder').length=1;clearProductionFilters();$('files').replaceChildren();connected=false;state();home();$('jobs').replaceChildren();references.clear();revItems=[];revCurrent=null;$('revList').replaceChildren();$('revVideo').removeAttribute('src');delete $('revVideo').dataset.clip;$('revVideo').load();$('revNote').value=''}
async function session(method,secret){
 const headers={'X-AMF-Studio':'1'};
 if(secret)headers.Authorization='Bearer '+secret;
 const r=await fetch('/v1/session',{method,headers,cache:'no-store'});
 if(!r.ok)throw Error(r.status===401?'Token incorrecto.':'No se pudo actualizar la sesión.');
 connected=(await r.json()).connected;
 state()
}
function state(){$('access').innerHTML=icon('lock')+(connected?'Conectado':'Acceso')}
function authenticate(next){
 if(connected){next();return}
 const c=show('Acceso a GEEKOM');
 c.innerHTML='<form><p class="help">Introduce el token privado de producción. La sesión durará hasta 7 días en este navegador. En equipos compartidos, cierra la sesión al terminar.</p><input required class="field" placeholder="Token de acceso" aria-label="Token de acceso" type="password" autocomplete="off"><p role="alert"></p><button class="primary">Conectar</button></form>';
 const input=c.querySelector('input');input.focus();
 c.firstChild.onsubmit=async e=>{
  e.preventDefault();
  const submit=c.querySelector('button');submit.disabled=true;
  const secret=input.value.trim();input.value='';
  try{await session('POST',secret);closeModal();setTimeout(next,20)}
  catch(err){c.querySelector('[role=alert]').textContent=err.message}
  finally{submit.disabled=false}
 }
}
$('access').onclick=()=>{
 if(!connected)return authenticate(()=>toast('Acceso verificado'));
 show('Sesión de producción').append(button('Cerrar sesión',async()=>{
  try{await session('DELETE');disconnect();closeModal()}
  catch(err){closeModal();toast(err.message)}
 },'primary'))
};
function home(){clearTimeout(timer);$('studio').hidden=false;$('productions').hidden=true;$('screening').hidden=true;$('create').classList.add('active');$('history').classList.remove('active');$('reviewTab').classList.remove('active');loadCatalog()}
$('create').onclick=home;
function historyPage(){$('studio').hidden=true;$('productions').hidden=false;$('screening').hidden=true;$('create').classList.remove('active');$('history').classList.add('active');$('reviewTab').classList.remove('active');refresh()}
$('history').onclick=()=>authenticate(historyPage);
let revItems=[],revFilter='all',revCurrent=null,revSelectedTags=new Set();
const STANDARD_TAGS=[
 ['esterilla','Esterilla / alineación'],
 ['alternar','Alternar der/izq'],
 ['manos','Postura de manos'],
 ['colision','Solape / colisión'],
 ['recorrido','Recorrido / claridad'],
 ['codos','Codos / postura'],
 ['estatico','Estático / apoyado'],
 ['guia_visual','Guía visual']
];
function renderRevTags(){
 const box=$('revTags');box.replaceChildren();
 for(const [id,label] of STANDARD_TAGS){
  const b=button(label,()=>{if(revSelectedTags.has(id))revSelectedTags.delete(id);else revSelectedTags.add(id);renderRevTags()},revSelectedTags.has(id)?'selected':'');
  b.type='button';box.append(b);
 }
}
function revLabel(s){return ({approved:'Aprobado',needs_fix:'Corregir',pending:'Pendiente'})[s]||'Pendiente'}
function renderScreening(){
 const filtered=revItems.filter(i=>revFilter==='all'||i.status===revFilter);
 const filters=$('revFilters');filters.replaceChildren();
 for(const [key,label] of [['all','Todos'],['pending','Pendientes'],['approved','Aprobados'],['needs_fix','Corregir']]){
  const b=button(label,()=>{revFilter=key;renderScreening();const first=revItems.find(i=>key==='all'||i.status===key);if(first&&key!=='all'&&revCurrent?.status!==key)selectClip(first.id)},revFilter===key?'selected':'');filters.append(b)
 }
 const list=$('revList');list.replaceChildren();
 if(!filtered.length)list.innerHTML='<p class="empty">No hay clips en este filtro.</p>';
 for(const item of filtered){
  const b=document.createElement('button');b.className='rev-item'+(revCurrent?.id===item.id?' active':'');
  b.innerHTML='<span>'+item.title+'</span><span class="rev-badge '+item.status+'">'+revLabel(item.status)+'</span>';
  b.onclick=()=>selectClip(item.id);
  list.append(b)
 }
 if(!revCurrent&&filtered.length)selectClip(filtered[0].id);
}
function selectClip(id){
 const item=revItems.find(i=>i.id===id);if(!item)return;
 revCurrent=item;$('revTitle').textContent=item.title;
 references.show(item);
 const badge=$('revBadge');badge.className='rev-badge '+item.status;badge.textContent=revLabel(item.status);
 $('revNote').value=item.note||'';
 revSelectedTags=new Set(item.tags||[]);renderRevTags();
 $('revSides').hidden=!item.has_left;
 $('revApprove').textContent=item.has_left?'Aprobar ambos lados':'Aprobar';
 playReviewSide('R');
 $('revList').querySelectorAll('.rev-item').forEach((el,idx)=>{
  const list=revItems.filter(i=>revFilter==='all'||i.status===revFilter);
  el.classList.toggle('active',list[idx]?.id===item.id)
 });
}
function playReviewSide(side){
 if(!revCurrent||(!revCurrent.has_left&&side==='L'))return;
 for(const [id,value] of [['revLeft','L'],['revRight','R']]){
  $(id).classList.toggle('selected',side===value);
  $(id).setAttribute('aria-pressed',String(side===value));
 }
 const v=$('revVideo');
 const key=revCurrent.id+'-'+side;
 if(v.dataset.clip===key)return;
 v.dataset.clip=key;
 v.src='/v1/screening/video/'+revCurrent.filename+'?side='+side;
 v.defaultPlaybackRate=v.playbackRate=Number($('revSpeed').value);
 v.loop=$('revLoop').checked;
}
$('revLeft').onclick=()=>playReviewSide('L');
$('revRight').onclick=()=>playReviewSide('R');
function updateFinalInfo(finalData,approvedCount){
 const count=finalData?.count||0;
 const upToDate=Boolean(finalData?.up_to_date);
 $('revFinalInfo').textContent=count?'En final: '+count+' ('+new Date(finalData.promoted_at).toLocaleTimeString('es-ES',{hour:'2-digit',minute:'2-digit'})+')':'';
 $('revPromote').disabled=upToDate||!approvedCount;
 $('revPromote').textContent=upToDate?'Todo en final ('+count+')':'Pasar aprobados a final ('+approvedCount+')';
}
async function loadScreening(){
 try{
  const r=await fetch('/v1/screening',{cache:'no-store',headers:{'X-AMF-Studio':'1'}});
  if(!r.ok){if(r.status===401)disconnect();throw Error('No se pudo cargar la revisión ('+r.status+')')}
  const data=await r.json();revItems=data.items||[];
  const s=data.summary||{};
  $('revSummary').textContent=(s.approved||0)+' aprobados · '+(s.needs_fix||0)+' a corregir · '+(s.pending||0)+' pendientes ('+(s.total||0)+' total)';
  updateFinalInfo(data.final,s.approved||0);
  if(revCurrent)revCurrent=revItems.find(i=>i.id===revCurrent.id)||revItems[0]||null;
  const previous=revCurrent;renderScreening();if(previous)selectClip(previous.id);
 }catch(err){toast(err.message)}
}
async function saveClipReview(status){
 if(!revCurrent)return;
 try{
  const r=await fetch('/v1/screening/'+revCurrent.id,{method:'POST',cache:'no-store',headers:{'X-AMF-Studio':'1','Content-Type':'application/json'},body:JSON.stringify({status,note:$('revNote').value,tags:[...revSelectedTags]})});
  if(!r.ok){if(r.status===401)disconnect();throw Error('No se pudo guardar ('+r.status+')')}
  const data=await r.json();
  const idx=revItems.findIndex(i=>i.id===data.item.id);if(idx>=0)revItems[idx]=data.item;
  revCurrent=data.item;const s=data.summary||{};
  $('revSummary').textContent=(s.approved||0)+' aprobados · '+(s.needs_fix||0)+' a corregir · '+(s.pending||0)+' pendientes ('+(s.total||0)+' total)';
  updateFinalInfo(data.final,s.approved||0);
  if(status==='approved')loadCatalog();
  toast(data.item.title+' · '+revLabel(status));
  if(revFilter!=='all' && revFilter!==data.item.status){
   const next=revItems.slice(idx+1).concat(revItems.slice(0,idx)).find(item=>item.status===revFilter);
   if(next)revCurrent=next;
   else revFilter='all';
  }
  renderScreening();selectClip(revCurrent.id);
 }catch(err){toast(err.message)}
}
$('revPrev').onclick=()=>{const list=revItems.filter(i=>revFilter==='all'||i.status===revFilter);const i=list.findIndex(x=>x.id===revCurrent?.id);if(i>0)selectClip(list[i-1].id)};
$('revNext').onclick=()=>{const list=revItems.filter(i=>revFilter==='all'||i.status===revFilter);const i=list.findIndex(x=>x.id===revCurrent?.id);if(i>=0&&i+1<list.length)selectClip(list[i+1].id)};
$('revLoop').onchange=()=>{$('revVideo').loop=$('revLoop').checked};
$('revSpeed').onchange=()=>{$('revVideo').playbackRate=Number($('revSpeed').value)};
$('revApprove').onclick=()=>saveClipReview('approved');
$('revFix').onclick=()=>saveClipReview('needs_fix');
$('revPending').onclick=()=>saveClipReview('pending');
$('revPromote').onclick=async()=>{
 $('revPromote').disabled=true;$('revPromote').textContent='Pasando a final…';
 try{
  const r=await fetch('/v1/screening/promote',{method:'POST',cache:'no-store',headers:{'X-AMF-Studio':'1'}});
  if(!r.ok){if(r.status===401)disconnect();throw Error('No se pudo pasar a final ('+r.status+')')}
  const res=await r.json();res.up_to_date=true;updateFinalInfo(res,res.count||0);
  toast('Exportados '+(res.count||0)+' clips aprobados a final/')
 }catch(err){toast(err.message);$('revPromote').disabled=false;$('revPromote').textContent='Pasar aprobados a final'}
};
function reviewPage(){clearTimeout(timer);$('studio').hidden=true;$('productions').hidden=true;$('screening').hidden=false;$('create').classList.remove('active');$('history').classList.remove('active');$('reviewTab').classList.add('active');loadScreening()}
$('reviewTab').onclick=()=>authenticate(reviewPage);
function newKey(){return 'web-'+Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-')}
function confirmJob(slug,name){
 if(!slug&&!/^[\p{L}\p{N} ._-]{1,32}$/u.test(name.trim())){toast('Usa un nombre con letras, números, espacios, guiones o puntos.');$('title').focus();return}
 authenticate(()=>{
  const c=show('Generar vídeo');
  const p=document.createElement('p');p.className='help';p.textContent=name+' · '+(slug?'15:00':$('duration').textContent)+' · 720p · Español · '+(!slug&&!draft.music?'Sin música':'Con música');
  const launch=button('Enviar a producción',async()=>{
   if(submitting)return;
   submitting=true;launch.disabled=true;
   const route=slug?'/workout/'+slug:'/custom';
   if(requestKey?.route!==route)requestKey={route,key:newKey()};
   try{await api(route,{idempotency_key:requestKey.key,...(slug?{}:{recipe:draft})});requestKey=null;closeModal();historyPage()}
   catch(err){p.textContent=err.message}
   finally{submitting=false;launch.disabled=false;render()}
  },'primary','play');c.append(p,launch)
 })
}
$('generate').onclick=()=>confirmJob(null,draft.title);
$('shortGenerate').onclick=()=>authenticate(async()=>{
 try{
  const response=await api('/short-templates');
  const hasCoach=response.headers.get('X-AMF-Coach')==='1';
  const profiles=await response.json();
  const c=show('Generar Short');
  const form=document.createElement('section');
  form.innerHTML=`<div class="timing"><label>Ejercicio<select id="exercise"></select></label>
  <label>Repeticiones<select id="reps"><option>2</option><option selected>3</option><option>4</option></select></label></div>
  <div class="timing"><label>HUD<select id="shortHud"><option value="checks">Checks verdes</option><option value="counter">Contador</option></select></label>
  <label>Audio<select id="voice"><option value="es">Dora · Español</option><option value="vox-es">VoxCPM2 · Español</option><option value="vox-en">VoxCPM2 · English</option><option value="off">Solo ritmo</option></select></label></div>
  <div class="challengeDemo"><img id="challengeImage" alt=""><b id="challengeCount"></b></div><p id="shortInfo" role="status"></p>`;
  c.append(form);
  for(const id of ['wall','squat'])if(Object.hasOwn(moves,id))$('exercise').add(new Option(moves[id][0],id));
  const options=()=>({template_id:'challenge-v3',exercise:$('exercise').value,reps:Number($('reps').value),hud:$('shortHud').value,narration:$('voice').value!=='off',
   ...($('voice').value.startsWith('vox-')?{vox:$('voice').value.slice(4)}:{})});
  const update=()=>{
   const allowed=$('exercise').value==='wall'&&$('reps').value==='3';
   for(const option of $('voice').options)if(option.value.startsWith('vox-'))option.disabled=!allowed;
   if(!allowed&&$('voice').value.startsWith('vox-'))$('voice').value='es';
   const r=options();
   $('challengeImage').src='/gallery/'+r.exercise+'?animated=true';
   $('challengeCount').textContent=r.hud==='checks'?'✓ '+'○ '.repeat(r.reps-1):'1/'+r.reps;
   const coach=r.exercise==='wall'&&r.reps===3;
   $('voice').options[0].textContent=coach&&hasCoach?'Coach · Español':'Dora · Español';
   $('shortInfo').textContent='Vista del HUD · '+(coach&&(hasCoach||!r.narration||r.vox)?12:r.reps*4+2)+' s · Borrador'
  };
  if($('exercise').options.length){
   form.onchange=update;update();
   const launch=button('Generar reto',async()=>{
    if(submitting)return;
    const recipe=options(),route=JSON.stringify(recipe),info=$('shortInfo');
    if(requestKey?.route!==route)requestKey={route,key:newKey()};
    submitting=true;launch.disabled=true;
    try{await api('/short',{idempotency_key:requestKey.key,recipe});requestKey=null;closeModal();historyPage()}
    catch(e){info.textContent=e.message}
    finally{submitting=false;launch.disabled=false}
   },'primary','play');form.append(launch)
  }else form.remove();
  for(const profile of profiles){
   const info=document.createElement('p');info.textContent=profile.title+' · '+profile.duration+' s · HUD '+profile.hud+' · DRAFT';
   const launch=button('Enviar a producción',async()=>{
    if(submitting)return;
    submitting=true;launch.disabled=true;
    const route='/short:'+profile.template_id;
    if(requestKey?.route!==route)requestKey={route,key:newKey()};
    try{await api('/short',{idempotency_key:requestKey.key,recipe:{template_id:profile.template_id}});requestKey=null;closeModal();historyPage()}
    catch(err){info.textContent=err.message}
    finally{submitting=false;launch.disabled=false}
   },'primary','play');c.append(info,launch)
  }
 }catch(err){toast(err.message)}
});

let fileRequest=0,jobRequest=0,prodJobs=[],prodFiles=[],prodPage=1;
function normalizeSearch(value){
 return value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim()
}
function renderProductions(){
 const query=normalizeSearch($('prodQuery').value),origin=$('prodOrigin').value,state=$('prodState').value;
 const folder=$('prodFolder').value;
 const size=Number($('prodSize').value);
 const known=new Set(prodJobs.filter(j=>j.state==='succeeded').map(j=>j.digest));
 const byDigest=new Map(prodFiles.map(f=>[f.id,f]));
 const rows=prodJobs.map(j=>{
  const copy=j.status==='ready'&&byDigest.get(j.digest);
  return copy?{...j,folder:copy.folder,tracks:copy.tracks}:j
 }).concat(prodFiles.filter(f=>!known.has(f.id))).filter(row=>
  (!folder||(row.folder??null)!==null&&(row.folder||'/')===folder)&&
  (!origin||origin===row.origin)&&(!state||state===row.status)&&
  (!query||normalizeSearch(row.title+' '+(row.folder||'')).includes(query))
 ).sort((a,b)=>b.time-a.time);
 const pages=Math.max(1,Math.ceil(rows.length/size));
 prodPage=Math.min(pages,Math.max(1,prodPage));
 const start=(prodPage-1)*size;
 $('prodPrev').disabled=prodPage===1;
 $('prodNext').disabled=prodPage===pages;
 $('prodCount').textContent=rows.length?
  (start+1)+'–'+Math.min(start+size,rows.length)+' de '+rows.length+' · Página '+prodPage+' de '+pages:'Sin resultados';
 $('jobs').replaceChildren();
 for(const j of rows.slice(start,start+size)){
  const el=document.createElement('article');el.className='job';el.innerHTML='<div><h3></h3><p></p></div>';
  el.querySelector('h3').textContent=j.title;
  const detail=j.external?[(j.bytes/1048576).toFixed(1)+' MB']:
   [({queued:'En cola',running:'Generando…',succeeded:'Borrador listo',failed:'Error de montaje'})[j.state]||j.state];
  el.querySelector('p').textContent=[j.origin,j.folder,...detail,
   j.tracks?.audio&&'Audio '+j.tracks.audio.join(', '),j.tracks?.subs&&'Subtítulos '+j.tracks.subs.join(', '),new Date(j.time).toLocaleString('es-ES')].filter(Boolean).join(' · ');
  if(j.kind==='workout_custom'&&j.recipe)el.append(button('Editar copia',()=>{draft=structuredClone(j.recipe);save();fill();home()},'line'));
  if(j.status==='ready')el.append(button('Ver',()=>preview(j,false),'line','play'),button('Descargar',()=>preview(j,true),'line','download'));
  $('jobs').append(el)
 }
}
function clearProductionFilters(){
 for(const id of ['prodQuery','prodOrigin','prodFolder','prodState'])$(id).value='';
 prodPage=1;renderProductions()
}
$('prodClear').onclick=clearProductionFilters;
$('prodNext').onclick=()=>{prodPage++;renderProductions()};
$('prodPrev').onclick=()=>{prodPage--;renderProductions()};
for(const id of ['prodQuery','prodOrigin','prodFolder','prodState','prodSize']){
 $(id).oninput=()=>{prodPage=1;renderProductions()}
}
async function showFiles(){
 const request=++fileRequest,list=$('files');
 list.textContent='Buscando vídeos en Filebrowser…';
 try{
  const result=await (await api('/filebrowser/videos')).json();
  if(request!==fileRequest||$('productions').hidden||!connected)return;
  prodFiles=result.items.map(f=>({...f,title:f.name,origin:'Filebrowser',external:true,status:'ready',time:Date.parse(f.modified)}));
  const folders=$('prodFolder'),selected=folders.value;
  folders.replaceChildren(new Option('Todas las carpetas',''));
  for(const name of [...new Set(prodFiles.map(f=>f.folder||'/'))].sort()){
   folders.add(new Option(name==='/'?'Carpeta raíz':name,name,false,selected===name))
  }
  list.textContent=!result.available?'Filebrowser no disponible.':result.skipped?'Archivos o carpetas omitidos: '+result.skipped:'';
  renderProductions()
 }catch(e){if(request===fileRequest){prodFiles=[];renderProductions();list.textContent='No se pudo leer Filebrowser. Pulsa Actualizar.'}}
}

async function preview(job,download){
 try{
  const blob=await (await api(job.external?'/filebrowser/videos/'+job.id:'/'+job.id+'/preview')).blob();
  const url=URL.createObjectURL(blob);
  if(download){const a=document.createElement('a');a.href=url;a.download=(job.title||job.kind)+'.mp4';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);return}
  blobUrl=url;const c=show(job.title||'Vista previa',true);const v=document.createElement('video');v.src=url;v.controls=true;v.autoplay=true;c.append(v)
 }catch(err){toast(err.message)}
}
async function refresh(scanFiles=true){
 clearTimeout(timer);
 const request=++jobRequest;
 if(scanFiles)showFiles();
 try{
  const jobs=await (await api('/productions/list')).json();
  if(request!==jobRequest||$('productions').hidden||!connected)return;
  prodJobs=jobs.map(j=>({...j,origin:'Estudio',time:Date.parse(j.created_at),
   status:j.state==='succeeded'?'ready':j.state,
   title:j.title||({workout_fullbody:'Full Body',workout_hombros:'Hombros',render_curl_demo:'Curl'})[j.kind]||j.kind}));
  renderProductions();
  if(jobs.some(j=>['queued','running'].includes(j.state)))timer=setTimeout(()=>refresh(false),5000)
 }catch(err){toast(err.message)}
}
$('refresh').onclick=refresh;
fetch('/ready').then(r=>{if(r.ok)$('host').classList.add('online')}).catch(()=>{});
async function loadCatalog(){
 try{
  const r=await fetch('/catalog',{cache:'no-store'});
  if(!r.ok)return;
  const data=await r.json();
  const next={},opt=new Set(),flr=new Set();
  for(const [id,m] of Object.entries(data)){
   next[id]=[m.name,m.group,m.bg,m.focus,m.cue];
   if(m.optional)opt.add(id);
   if(m.floor)flr.add(id);
  }
  if(Object.keys(next).length){
   moves=next;optionalMoves=opt;floorMoves=flr;
   draft.moves=draft.moves.filter(id=>Object.hasOwn(moves,id));
   cards();render();
  }
 }catch{}
}
const shelfKey='mif-routines-v1';
function shelf(){
 const data=JSON.parse(localStorage.getItem(shelfKey)||'{"items":[],"topics":[]}');
 return data
}
function persist(data){
 try{localStorage.setItem(shelfKey,JSON.stringify(data));return true}
 catch{alert('No se pudo guardar en este navegador.');return false}
}
function selectTopics(value=''){
 const el=$('topic');el.replaceChildren(new Option('Sin tema',''));
 for(const topic of shelf().topics)el.add(new Option(topic,topic));
 el.value=value; if(el.selectedIndex<0)el.value=''
}
function loadRoutine(item){
 draft=structuredClone(item.recipe);current=item.id;selectTopics(item.topic);save();fill();closeModal()
}
let current='';
try{current=localStorage.getItem('mif-open')||''}catch{}
try{selectTopics(localStorage.getItem('mif-topic')||'')}catch{toast('Almacenamiento local no disponible.')}
$('topic').onchange=save;
$('hud').onchange=()=>{draft.hud=$('hud').value;save()};
$('saveRoutine').onclick=()=>{
 if(!draft.title.trim()||!draft.moves.length)return toast('Añade un nombre y al menos un ejercicio.');
 const data=shelf(), item=data.items.find(x=>x.id===current)||{id:newKey()};
 if(!current||item.id!==current)data.items.push(item);
 item.recipe=structuredClone(draft);item.topic=$('topic').value;
 if(persist(data)){current=item.id;save();toast('Rutina guardada en este navegador.')}
};
function manage(){
 const c=show('Mis rutinas'),data=shelf();
 c.innerHTML='<p class="help">Guardadas en este navegador. Guarda los cambios antes de abrir otra rutina.</p>';
 c.append(button('Nueva rutina',()=>loadRoutine({id:'',topic:'',recipe:{...initial,title:'',moves:[]}}),'primary'),
 button('Gestionar temas',topics,'line'));
 for(const item of data.items){
  const row=document.createElement('section'),title=document.createElement('h3');
  title.textContent=[item.recipe.title,item.topic].filter(Boolean).join(' · ');
  row.append(title,button('Editar',()=>{
   if(item.recipe.moves.some(m=>!Object.hasOwn(moves,m)))return alert('Hay ejercicios fuera del catálogo aprobado.');
   loadRoutine(item)
  },'line'),button('Duplicar',()=>{
   const copy=structuredClone(item);copy.id=newKey();copy.recipe.title=copy.recipe.title.slice(0,26)+' copia';
   data.items.push(copy);if(persist(data))manage()
  },'text'),button('Borrar',()=>{
   if(!confirm('¿Borrar '+item.recipe.title+'?'))return;
   data.items=data.items.filter(x=>x.id!==item.id);
   if(persist(data)){if(current===item.id){current='';save()}manage()}
  },'text'));c.append(row)
 }
}
function topics(){
 const c=show('Temas'),data=shelf();
 function change(old,next){
  if(next===null)return;
  next=next.trim();
  if(next===old)return;
  if(!next&&!old)return;
  if(next.length>40||data.topics.some(x=>clean(x)===clean(next)))return alert('Elige un tema único de hasta 40 caracteres.');
  if(old&&!next&&!confirm('¿Quitar este tema de todas las rutinas?'))return;
  data.topics=data.topics.filter(x=>x!==old);if(next)data.topics.push(next);
  if(old)for(const item of data.items)if(item.topic===old)item.topic=next;
  if(persist(data)){selectTopics($('topic').value===old?next:$('topic').value);save();topics()}
 }
 c.append(button('Añadir tema',()=>change('',prompt('Nombre del tema')),'primary'),button('Volver',manage,'text'));
 for(const t of data.topics){
  const row=document.createElement('p');row.textContent=t;
  row.append(button('Editar',()=>change(t,prompt('Nombre del tema',t)),'text'),button('Borrar',()=>change(t,''),'text'));c.append(row)
 }
}
$('routines').onclick=manage;
$('plan').onclick=()=>authenticate(async()=>{
 try{
  const plan=await (await api('/custom/preview',draft)).json();
  const c=show('Vista previa · '+plan.title);
  let t=0;
  for(const block of plan.blocks){
   const row=document.createElement('div');row.className='planRow';
   if(Object.hasOwn(moves,block.scene)){
    const img=new Image();img.src='/gallery/'+block.scene+'?animated=true';img.alt=moves[block.scene][0];row.append(img)
   }
   const time=new Date(t*1000).toISOString().slice(14,19);
   row.append(document.createTextNode(time+' · '+block.title+' · '+block.seconds+' s'));c.append(row);
   t+=block.seconds
  }
 }catch(e){toast(e.message)}
});

cards();fill();loadCatalog();

for(const id of ['access','history','reviewTab','generate'])$(id).disabled=true;
session('GET').catch(()=>toast('No se pudo comprobar la sesión.')).finally(()=>{
 for(const id of ['access','history','reviewTab','generate'])$(id).disabled=false;
 render()
});
