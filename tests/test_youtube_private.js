const test=require('node:test'), assert=require('node:assert/strict');
const w=require('../infra/workflows/n8n/11_youtube_private.json');
const run=(name,data,refs={})=>new Function('$input','$','$json',w.nodes.find(n=>n.name===name).parameters.jsCode)({first:()=>({json:data})},k=>({first:()=>({json:refs[k]})}),data);
test('manual private only and unbound',()=>{
 assert.equal(w.active,false);
 assert.equal(w.nodes[1].parameters.assignments.assignments[0].value,false);
 for(const n of w.nodes){
  assert.ok(!n.credentials);
  if(n.parameters.url)assert.match(n.parameters.url,/^=?https:\/\/youtube\.googleapis\.com\//);
 }
 assert.throws(()=>run('MP4 privado',{}));
 const p={canal:'Muscle In Frames',canalId:'',subirPrivado:false};
 const c={items:[{snippet:{title:p.canal},id:'mine',contentDetails:{relatedPlaylists:{uploads:'UU'}}}]};
 assert.equal(run('Destino',c,{Prueba:p})[0].json.write,false);
 p.subirPrivado=true;
 assert.throws(()=>run('Destino',c,{Prueba:p}));
 p.canalId='wrong';
 assert.throws(()=>run('Destino',c,{Prueba:p}));
});
test('duplicates, wrong privacy, missing tracks and processing',()=>{
 const title='Sin excusas · 3 flexiones de pared';
 assert.throws(()=>run('Plan',{items:[{snippet:{title},contentDetails:{videoId:'id'}}]},{Prueba:{}}));
 assert.throws(()=>run('Verificar vídeo',{items:[{snippet:{channelId:'a'},status:{privacyStatus:'public'}}]},{Destino:{channel:'a'}}));
 const tracks={items:[{snippet:{language:'es',status:'serving'}}]};
 assert.deepEqual(run('Faltantes',tracks)[0].json.langs,['en']);
 const refs={'Verificar vídeo':{id:'abcdefghi12',status:'processed'}};
 assert.equal(run('Resultado',tracks,refs)[0].json.verified,false);
 tracks.items.push({snippet:{language:'en',status:'serving'}});
 assert.equal(run('Resultado',tracks,refs)[0].json.verified,true);
});
