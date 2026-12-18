const test = require('node:test');
const assert = require('node:assert/strict');
const w = require('../infra/workflows/n8n/09_youtube_research.json');
const run = (name, arr = []) => new Function('$input', w.nodes.find(n => n.name === name).parameters.jsCode)({all: () => arr});
test('manual inactive read-only OAuth without bound credentials or execution retention', () => {
  assert.equal(w.active, false);
  assert.equal(w.nodes.filter(n => n.type.endsWith('.manualTrigger')).length, 1);
  assert.ok(w.nodes.every(n => !n.credentials));
  const http = w.nodes.filter(n => n.type.endsWith('.httpRequest'));
  assert.equal(http.length, 2);
  assert.ok(http.every(n => n.parameters.method === 'GET' && n.parameters.nodeCredentialType === 'youTubeOAuth2Api' && n.parameters.authentication === 'predefinedCredentialType'));
  assert.deepEqual(http.map(n => n.parameters.url), ['https://youtube.googleapis.com/youtube/v3/search','https://youtube.googleapis.com/youtube/v3/videos']);
  assert.equal(w.settings.saveManualExecutions, false);
  assert.equal(w.settings.saveDataSuccessExecution, 'none');
  assert.equal(w.settings.saveDataErrorExecution, 'none');
  const q = run('Temas de investigación');
  assert.equal(q.length, 4);
  assert.ok(q.every(x => x.json.publishedAfter));
});
test('deduplication and request cap; empty results stop safely', () => {
  const a = 'abcdefghijk', b = '12345678901';
  assert.equal(run('Unificar vídeos', [{json:{items:[{id:{videoId:a}},{id:{videoId:b}},{id:{videoId:a}}]}}])[0].json.ids, a+','+b);
  assert.deepEqual(run('Unificar vídeos',[{json:{items:[]}}]), []);
  assert.throws(() => run('Unificar vídeos',[{json:{error:{message:'failure'}}}]));
  assert.equal(run('Unificar vídeos',[{json:{items:Array.from({length:50},(_,i)=>({id:{videoId:String(i).padStart(11,'0')}}))}}])[0].json.ids.split(',').length,40);
});
test('API data unchanged, missing counts unknown, no derived metrics', () => {
  const a = 'abcdefghijk';
  const r = run('Resultados', [{json:{items:[{id:a,snippet:{title:'Ejemplo'},statistics:{viewCount:'42'},contentDetails:{duration:'PT15M'}}]}}])[0].json;
  assert.equal(r.views,'42');
  assert.equal(r.likes,null);
  assert.equal(r.duration_iso8601,'PT15M');
  assert.equal(r.url,'https://www.youtube.com/watch?v='+a);
  assert.ok(!('outlier_score' in r));
});
