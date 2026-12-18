const {test}=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const root=path.join(__dirname,"../infra/workflows/n8n");
const load=n=>JSON.parse(fs.readFileSync(path.join(root,n),"utf8"));
const exec=(workflow,node,input)=>new Function("$input",workflow.nodes.find(n=>n.name===node).parameters.jsCode)({first:()=>({json:input})});
const long=load("06_dispatch_longform.json"),status=load("07_job_status.json");
const recipe={title:"Rutina de pie",moves:["walk"],work:40,rest:20,music:false};
test("dispatch requires confirmation and valid contract",()=>{
 const p={confirm_enqueue:false,idempotency_key:"reto21-d08-long-es-v1",recipe_json:JSON.stringify(recipe)};
 assert.throws(()=>exec(long,"Validar encargo",p));
 p.confirm_enqueue=true;
 assert.deepEqual(exec(long,"Validar encargo",p)[0].json,{idempotency_key:p.idempotency_key,recipe});
 assert.throws(()=>exec(long,"Validar encargo",{...p,recipe_json:JSON.stringify({...recipe,evil:"x"})}));
});
test("status validates UUID and never grants publishing",()=>{
 assert.throws(()=>exec(status,"Validar UUID",{job_id:"../../admin"}));
 const id="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee";
 assert.equal(exec(status,"Validar UUID",{job_id:id})[0].json.job_id,id);
 for(const [w,n] of [[long,"Resultado"],[status,"Resultado DRAFT"]]){
  const o=exec(w,n,{id,state:"succeeded"})[0].json;
  assert.equal(o.editorial_state,"DRAFT");assert.equal(o.publishable,false);
 }
});
