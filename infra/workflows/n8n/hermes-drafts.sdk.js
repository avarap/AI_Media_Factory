// Recovery template only. Replace all three placeholders in a private copy.
// Validate with the n8n SDK before restoring. Never duplicate an active webhook.
import {workflow,node,trigger} from '@n8n/workflow-sdk';
const poll=trigger({type:'n8n-nodes-base.webhook',version:2.2,config:{name:'Hermes · leer encargos',position:[0,0],parameters:{httpMethod:'GET',path:'mif-hermes-draft-v1',responseMode:'lastNode',responseData:'allEntries',options:{ipWhitelist:'__HERMES_IPV4__'}}}});
const tasks=node({type:'n8n-nodes-base.dataTable',version:1.1,config:{name:'Encargos habilitados',position:[260,0],alwaysOutputData:true,parameters:{resource:'row',operation:'get',dataTableId:{__rl:true,mode:'id',value:'__TABLE_ID__'},filters:{conditions:[{keyName:'enabled',condition:'isTrue'}]},returnAll:true}}});
const manual=trigger({type:'n8n-nodes-base.manualTrigger',version:1,config:{name:'Comprobar voz',position:[0,240]}});
const voice=node({type:'n8n-nodes-base.httpRequest',version:4.4,config:{name:'VoiceStudio · contrato',position:[260,240],credentials:{httpHeaderAuth:{"id":"__HEADER_AUTH_ID__","name":"VoiceStudio Header Auth"}},parameters:{method:'GET',url:'http://geekom-voicestudio:3900/openapi.json',authentication:'genericCredentialType',genericAuthType:'httpHeaderAuth',options:{redirect:{redirect:{followRedirects:false}},timeout:10000}}}});
const check=node({type:'n8n-nodes-base.code',version:2,config:{name:'Verificar síntesis disponible',position:[520,240],parameters:{jsCode:"const spec=$input.first().json; if(!spec.paths?.['/generate']?.post) throw Error('POST /generate missing'); return [{json:{contract:true,version:spec.info.version}}];"}}});
export default workflow('mif-hermes','Muscle In Frames · Operador de borradores').add(poll).to(tasks).add(manual).to(voice).to(check);
