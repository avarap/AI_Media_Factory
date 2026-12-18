const test=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const root=path.join(__dirname,"..","infra","workflows","n8n");
const load=(name)=>JSON.parse(fs.readFileSync(path.join(root,name),"utf8"));
const meta=load("04_translate_metadata.json"),srt=load("05_translate_subtitles.json");
function run(wf,name,inputs,previous={}){
 const code=wf.nodes.find(n=>n.name===name).parameters.jsCode;
 const items=inputs.map(json=>({json}));
 const input={first:()=>items[0],all:()=>items};
 const ref=name=>({first:()=>name==="Configuración"&&!previous[name]?{json:configDefaults(wf)}:previous[name][0],all:()=>previous[name]});
 return new Function("$input","$",code)(input,ref);
}
const configDefaults=wf=>Object.fromEntries(wf.nodes.find(n=>n.name==="Configuración").parameters.assignments.assignments.map(x=>[x.name,x.value]));
const response=obj=>({done:true,done_reason:"stop",response:JSON.stringify(obj)});
test("both workflows inactive, manual and local only",()=>{
 for(const w of [meta,srt]){
  assert.equal(w.active,false);
  assert.equal(w.nodes.filter(n=>n.type.endsWith(".manualTrigger")).length,1);
  assert.equal(w.nodes.filter(n=>n.type.endsWith(".httpRequest")).length,1);
  assert.ok(w.nodes.find(n=>n.type.endsWith(".httpRequest")).parameters.url.endsWith(":11434/api/generate"));
  assert.ok(w.nodes.every(n=>!n.credentials&&!n.type.endsWith(".youTube")));
  for(const [name,conn] of Object.entries(w.connections)){assert.ok(w.nodes.some(n=>n.name===name));for(const edge of conn.main.flat())assert.ok(w.nodes.some(n=>n.name===edge.node));}
 }
});
const original={job_id:"day-04",locale:"en",title:"Movilidad",description:"Rutina https://example.com",credits:"Original credit"};
test("metadata: draft, original link and credit, per-locale filename",()=>{
 const items=run(meta,"Preparar traducción",[original]);
 const result=run(meta,"Validar metadata",[response({title:"Mobility",description:"Workout https://example.com"})],{"Preparar traducción":items})[0].json;
 assert.equal(result.status,"DRAFT");assert.match(result.description,/Original credit/);assert.equal(result.fileName,"day-04.metadata.en.json");
 assert.throws(()=>run(meta,"Validar metadata",[response({title:"Mobility",description:"Workout"})],{"Preparar traducción":items}),/Missing source URL/);
 assert.throws(()=>run(meta,"Preparar traducción",[{...original,job_id:"../bad"}]),/Invalid job_id/);
 assert.throws(()=>run(meta,"Preparar traducción",[{...original,locale:"xx"}]),/Unsupported locale/);
});
const source={job_id:"day-04",locale:"en",duration_seconds:15,srt:"1\n00:00:00,000 --> 00:00:03,000\nComienza despacio.\n\n2\n00:00:05,000 --> 00:00:08,000\nDescansa."};
test("SRT timestamps immutable; voice plan draft",()=>{
 const items=run(srt,"Preparar lotes",[source]);assert.equal(items.length,1);
 const result=run(srt,"Validar y reconstruir SRT",[response({cues:[{id:"2",text:"Rest."},{id:"1",text:"Start slowly."}]})],{"Preparar lotes":items});
 assert.equal(result[0].json.content,"1\n00:00:00,000 --> 00:00:03,000\nStart slowly.\n\n2\n00:00:05,000 --> 00:00:08,000\nRest.\n");
 const plan=JSON.parse(result[1].json.content);assert.equal(plan.status,"DRAFT");assert.equal(plan.cues[1].start_ms,5000);assert.equal(plan.duration_seconds,15);assert.equal(plan.requires_audio_fit_check,true);
 assert.throws(()=>run(srt,"Validar y reconstruir SRT",[response({cues:[{id:"2",text:"Rest."}]})],{"Preparar lotes":items}),/Cue IDs mismatch/);
 assert.throws(()=>run(srt,"Validar y reconstruir SRT",[{done:false,response:"{}"}],{"Preparar lotes":items}),/Incomplete/);
 assert.throws(()=>run(srt,"Preparar lotes",[{...source,duration_seconds:7}]),/timing/);
});
test("SRT chunks and fails on duplicate cue IDs",()=>{
 const big=Array.from({length:11},(_,i)=>`${i+1}\n00:00:${String(i*2).padStart(2,"0")},000 --> 00:00:${String(i*2+1).padStart(2,"0")},000\nHola`).join("\n\n");
 const items=run(srt,"Preparar lotes",[{...source,duration_seconds:22,srt:big}]);assert.equal(items.length,2);
 const responses=items.map(x=>response({cues:x.json.cues.map(c=>({id:c.id,text:"Hello"}))}));
 assert.equal(JSON.parse(run(srt,"Validar y reconstruir SRT",responses,{"Preparar lotes":items})[1].json.content).cues.length,11);
 assert.throws(()=>run(srt,"Validar y reconstruir SRT",[responses[0],responses[0]],{"Preparar lotes":items}),/duplicate|Cue IDs mismatch/);
});

test("SRT strictly serializes requests and validates only after done",()=>{
 const loop="Traducir lote a lote";
 const node=srt.nodes.find(n=>n.name===loop);
 assert.equal(node.type,"n8n-nodes-base.splitInBatches"); assert.equal(node.typeVersion,3);
 assert.equal(node.parameters.batchSize,1); assert.ok(!node.parameters.options.reset);
 const dest=(name)=>srt.connections[name].main.map(output=>output.map(e=>e.node));
 assert.deepEqual(dest("Preparar lotes"),[[loop]]);
 assert.deepEqual(dest(loop),[["Validar y reconstruir SRT"],["Ollama local"]]);
 assert.deepEqual(dest("Ollama local"),[[loop]]);
 const http=srt.nodes.find(n=>n.name==="Ollama local");
 assert.equal(http.parameters.options.timeout,"={{ $json.timeout_ms }}"); assert.ok(!http.parameters.options.batching);
});

test("config node controls model, batch size, sampling and timeout",()=>{
 const config=configDefaults(srt);assert.equal(config.model,"qwen3.5:9b");
 const dest=name=>srt.connections[name].main[0].map(e=>e.node);
 assert.deepEqual(dest("Inicio manual"),["Configuración"]);assert.deepEqual(dest("Configuración"),["Datos del vídeo"]);
 const override={...config,model:"qwen3:4b-instruct",batch_size:1,temperature:0.2,num_ctx:8192,num_predict:512,timeout_ms:90000};
 const batches=run(srt,"Preparar lotes",[source],{"Configuración":[{json:override}]});
 assert.equal(batches.length,2);assert.equal(batches[1].json.batch_id,2);assert.equal(batches[0].json.timeout_ms,90000);
 assert.equal(batches[0].json.request.model,"qwen3:4b-instruct");assert.deepEqual(batches[0].json.request.options,{temperature:0.2,num_ctx:8192,num_predict:512});
 for(const invalid of [{batch_size:0},{model:"unknown-cloud"},{timeout_ms:-1},{num_predict:99999},{temperature:NaN}]){
  assert.throws(()=>run(srt,"Preparar lotes",[source],{"Configuración":[{json:{...config,...invalid}}]}),/Invalid config/);
 }
});
test("truncated response reports exact batch, keeps validation strict",()=>{
 const items=run(srt,"Preparar lotes",[source]);
 assert.throws(()=>run(srt,"Validar y reconstruir SRT",[{done:true,done_reason:"length",response:"{"}],{"Preparar lotes":items}),/Incomplete Ollama response.*1.*length/);
});

 test("SRT rejects cue IDs swapped between batches even when global IDs match",()=>{
 const big=Array.from({length:11},(_,i)=>`${i+1}\n00:00:${String(i*2).padStart(2,"0")},000 --> 00:00:${String(i*2+1).padStart(2,"0")},000\nHola`).join("\n\n");
 const items=run(srt,"Preparar lotes",[{...source,duration_seconds:22,srt:big}]);
 const chunks=items.map(x=>x.json.cues.map(c=>({id:c.id,text:"Hello"})));
 [chunks[0][0],chunks[1][0]]=[chunks[1][0],chunks[0][0]];
 assert.throws(()=>run(srt,"Validar y reconstruir SRT",chunks.map(cues=>response({cues})),{"Preparar lotes":items}),/Cue IDs mismatch: batch 1/);
 });
