const test=require('node:test');
const assert=require('node:assert/strict');
const w=require('../infra/workflows/n8n/10_dispatch_short.json');
test('manual draft only; same API contract as web',()=>{
 assert.equal(w.active,false);
 const http=w.nodes.find(n=>n.type.endsWith('.httpRequest'));
 assert.equal(http.parameters.url,'http://amf-api:8000/v1/jobs/short');
 assert.equal(http.parameters.method,'POST');
 assert.equal(http.parameters.genericAuthType,'httpHeaderAuth');
 assert.ok(w.nodes.every(n=>!n.credentials));
 const f=new Function('$input',w.nodes.find(n=>n.name==='Validar encargo').parameters.jsCode);
 const run=json=>f({first:()=>({json})});
 const payload={confirm_enqueue:true,idempotency_key:'short-001',template_id:'wall-cta-v1'};
 assert.deepEqual(run(payload),[{json:{idempotency_key:'short-001',recipe:{template_id:'wall-cta-v1'}}}]);
 assert.equal(run({...payload,template_id:"wall-checks-v2"})[0].json.recipe.template_id,"wall-checks-v2");
 assert.throws(()=>run({...payload,confirm_enqueue:false}));
 assert.throws(()=>run({...payload,template_id:'../foo'}));
});
test('configurable challenge only accepts reviewed fields',()=>{
 const f=new Function('$input',w.nodes.find(n=>n.name==='Validar encargo').parameters.jsCode);
 const recipe={template_id:'challenge-v3',exercise:'squat',hud:'counter',reps:4,narration:false};
 const run=patch=>f({first:()=>({json:{confirm_enqueue:true,idempotency_key:'short-022',...recipe,...patch}})});
 assert.deepEqual(run({})[0].json.recipe,recipe);
 for(const bad of [{exercise:'../'},{reps:5},{hud:'invalid'},{narration:'no'}])assert.throws(()=>run(bad));
});
test('VoxCPM2 supports only reviewed narrated three-rep wall scripts',()=>{
 const f=new Function('$input',w.nodes.find(n=>n.name==='Validar encargo').parameters.jsCode);
 const run=patch=>f({first:()=>({json:{confirm_enqueue:true,idempotency_key:'short-vox-01',template_id:'challenge-v3',exercise:'wall',hud:'checks',reps:3,narration:true,vox:'es',...patch}})});
 for(const vox of ['es','en'])assert.equal(run({vox})[0].json.recipe.vox,vox);
 for(const bad of [{vox:'it'},{reps:4},{narration:false},{exercise:'squat'},{template_id:'wall-cta-v1'}])assert.throws(()=>run(bad));
});
