const test = require('node:test');
const assert = require('node:assert/strict');
const wf = require('../infra/workflows/n8n/08_localize_audio.json');
const validate = new Function('$input',wf.nodes.find(n=>n.name==='Validar encargo').parameters.jsCode);
const invoke = p=>validate({first:()=>({json:p})});
const p={confirm_enqueue:true,idempotency_key:'mif-audio-001',source_id:'desde-cero-full',voice:'af_heart',plan_json:JSON.stringify({locale:'en',status:'DRAFT'})};
test('manual inactive and requires confirmation',()=>{
 assert.equal(wf.active,false);
 assert.throws(()=>invoke({...p,confirm_enqueue:false}));
 assert.throws(()=>invoke({...p,source_id:'../../etc'}));
 assert.equal(invoke(p)[0].json.recipe.source_id,p.source_id);
 assert.equal(wf.nodes.find(n=>n.name==='Encolar DRAFT').parameters.url,'http://amf-api:8000/v1/jobs/localize-audio');
});
