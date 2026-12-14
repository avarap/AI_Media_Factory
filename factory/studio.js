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
 up:'M6 15l6-6 6 6',down:'M6 9l6 6 6-6',download:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5'};
function icon(name){
 return '<svg viewBox="0 0 24 24" fill="'+(name==='play'?'currentColor':'none')+'" stroke="currentColor" stroke-width="'+(name==='grip'?3.4:1.9)+'" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[name]+'"/></svg>';
}
document.querySelectorAll('[data-icon]').forEach(el=>el.insertAdjacentHTML('afterbegin',icon(el.dataset.icon)));
const moves={
 squat:['Sentadilla','Piernas','#e6e2fc','Piernas y glúteos','Flexiona las rodillas y lleva la cadera hacia atrás.'],
 row:['Remo','Espalda','#dcf2eb','Espalda y bíceps','Mantén el tronco estable y acerca los codos a las costillas.'],
 wall:['Flexión de pared','Pecho','#ffe8d9','Pecho y tríceps','Apoya las manos en la pared y acerca el pecho con control.'],
 press:['Press de hombros','Hombros','#e0ecff','Hombros y tríceps','Empuja hacia arriba sin arquear la espalda.'],
 bridge:['Puente de glúteos','Glúteos','#fae3ec','Glúteos','Apoya los pies en la esterilla y eleva la cadera con control.'],
 lateral:['Elevación lateral','Hombros','#fbefcf','Hombros','Abre los brazos sin superar la altura de los hombros.']};
const optional=id=>['press','row','lateral'].includes(id);
const initial={title:'Full Body',moves:['squat','row','wall','press','bridge'],work:40,rest:20,music:true};
let draft=structuredClone(initial),filter='Todos',connected=false,timer,toastTimer,dragIndex,blobUrl,requestKey,submitting=false;
try{const d=JSON.parse(localStorage.getItem('mif-studio-1'));if(d&&Array.isArray(d.moves)&&d.moves.every(id=>Object.hasOwn(moves,id)))draft=d}catch{}
function save(){try{localStorage.setItem('mif-studio-1',JSON.stringify(draft))}catch{}requestKey=null}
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
  if(i){const change=(draft.moves[i-1]==='bridge')!==(id==='bridge');duration+=change?40:draft.rest;if(change)changes++}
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
 $('title').value=draft.title;$('music').checked=draft.music;$('work').value=draft.work;$('rest').value=draft.rest;render()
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
  const p=document.createElement('p');p.className='help';p.textContent=name;c.append(p,button('Cargar rutina',()=>{draft={...initial,title:name,moves:items};save();fill();closeModal()},'line'),button('Generar original',()=>confirmJob(slug,name),'text','play'))
 }
};
async function api(path,body){
 const r=await fetch('/v1/jobs'+path,{cache:'no-store',method:body?'POST':'GET',headers:{'X-AMF-Studio':'1','Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
 if(!r.ok){if(r.status===401){disconnect()}throw Error(({401:'Sesión caducada. Vuelve a conectar.',422:'Comprueba el nombre y los tiempos.',409:'La clave corresponde a otra rutina.'})[r.status]||'No se pudo completar la petición ('+r.status+').')}
 return r
}
function disconnect(){connected=false;state();home();$('jobs').replaceChildren()}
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
function home(){clearTimeout(timer);$('studio').hidden=false;$('productions').hidden=true;$('create').classList.add('active');$('history').classList.remove('active')}
$('create').onclick=home;
function historyPage(){$('studio').hidden=true;$('productions').hidden=false;$('create').classList.remove('active');$('history').classList.add('active');refresh()}
$('history').onclick=()=>authenticate(historyPage);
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
async function preview(job,download){
 try{
  const blob=await (await api('/'+job.id+'/preview')).blob();
  const url=URL.createObjectURL(blob);
  if(download){const a=document.createElement('a');a.href=url;a.download=(job.recipe?.title||job.kind)+'.mp4';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);return}
  blobUrl=url;const c=show(job.recipe?.title||'Vista previa',true);const v=document.createElement('video');v.src=url;v.controls=true;v.autoplay=true;c.append(v)
 }catch(err){toast(err.message)}
}
async function refresh(){
 clearTimeout(timer);
 try{
  const jobs=await (await api('')).json();if($('productions').hidden)return;
  $('jobs').replaceChildren();
  if(!jobs.length)$('jobs').textContent='Todavía no hay producciones.';
  for(const j of jobs){
   const el=document.createElement('article');el.className='job';el.innerHTML='<div><h3></h3><p></p></div>';
   el.querySelector('h3').textContent=j.recipe?.title||({workout_fullbody:'Full Body',workout_hombros:'Hombros',render_curl_demo:'Curl'})[j.kind]||j.kind;
   el.querySelector('p').textContent=({queued:'En cola',running:'Generando…',succeeded:'Borrador listo',failed:'Error de montaje'})[j.state]+' · '+new Date(j.created_at).toLocaleString('es-ES');
   if(j.recipe)el.append(button('Editar copia',()=>{draft=structuredClone(j.recipe);save();fill();home()},'line'));
   if(j.state==='succeeded')el.append(button('Ver',()=>preview(j,false),'line','play'),button('Descargar',()=>preview(j,true),'line','download'));
   $('jobs').append(el)
  }
  if(jobs.some(j=>['queued','running'].includes(j.state)))timer=setTimeout(refresh,5000)
 }catch(err){toast(err.message)}
}
$('refresh').onclick=refresh;
fetch('/ready').then(r=>{if(r.ok)$('host').classList.add('online')}).catch(()=>{});
cards();fill();

for(const id of ['access','history','generate'])$(id).disabled=true;
session('GET').catch(()=>toast('No se pudo comprobar la sesión.')).finally(()=>{
 for(const id of ['access','history','generate'])$(id).disabled=false;
 render()
});
