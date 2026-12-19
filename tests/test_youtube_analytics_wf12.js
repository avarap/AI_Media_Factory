const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const wfPath = path.join(__dirname, '..', 'infra', 'workflows', 'n8n', '12_youtube_analytics_readonly.json');
const wf = JSON.parse(fs.readFileSync(wfPath, 'utf8'));

function runCodeNode(name, inputItems) {
  const node = wf.nodes.find(n => n.name === name);
  assert.ok(node, `Missing node: ${name}`);
  const fn = new Function('$input', node.parameters.jsCode);
  return fn({
    all: () => inputItems,
    first: () => inputItems[0]
  });
}

test('WF 12 is inactive, read-only GET, and carries no embedded credentials', () => {
  assert.equal(wf.active, false);
  const httpNodes = wf.nodes.filter(n => n.type === 'n8n-nodes-base.httpRequest');
  assert.equal(httpNodes.length, 4);
  for (const n of httpNodes) {
    assert.equal(n.parameters.method, 'GET', `${n.name} must be GET`);
    assert.equal(n.parameters.nodeCredentialType, 'youTubeOAuth2Api');
    assert.equal(n.credentials, undefined, `${n.name} must not embed credentials`);
  }
});

test('Auditar y estructurar snapshot flags draft text only on public videos', () => {
  const items = [{
    json: {
      items: [
        {
          id: 'curlVid0001',
          snippet: {
            title: '¿Haces bien el curl de bíceps?',
            publishedAt: '2026-12-17T10:00:00Z',
            description: '# Título\n**Estado:** DRAFT (no publicar sin aprobación humana ni verificación de licencia Meshy)\n## Descripción sugerida\nTexto'
          },
          contentDetails: { duration: 'PT21S' },
          statistics: { viewCount: '459', likeCount: '5', commentCount: '0' },
          status: { privacyStatus: 'public' }
        },
        {
          id: 'privVid0002',
          snippet: {
            title: 'Borrador privado',
            publishedAt: '2026-12-17T10:00:00Z',
            description: '**Estado:** DRAFT (no publicar sin aprobación humana)'
          },
          contentDetails: { duration: 'PT15S' },
          statistics: { viewCount: '3', likeCount: '0', commentCount: '0' },
          status: { privacyStatus: 'private' }
        },
        {
          id: 'cleanVid003',
          snippet: {
            title: 'Full Body en casa',
            publishedAt: '2026-12-16T11:17:00Z',
            description: 'Entrena todo el cuerpo sin saltos ni esterilla.'
          },
          contentDetails: { duration: 'PT15M1S' },
          statistics: { viewCount: '461', likeCount: '3', commentCount: '0' },
          status: { privacyStatus: 'public' }
        }
      ]
    }
  }];

  const out = runCodeNode('Auditar y estructurar snapshot', items);
  assert.equal(out.length, 3);

  assert.equal(out[0].json.needs_review, true);
  assert.ok(out[0].json.description_alerts.includes('DRAFT_STATUS'));
  assert.ok(out[0].json.description_alerts.includes('DO_NOT_PUBLISH_NOTE'));
  assert.ok(out[0].json.description_alerts.includes('SUGGESTED_DESCRIPTION_HEADER'));
  assert.ok(out[0].json.description_alerts.includes('LICENSE_PENDING_NOTE'));
  assert.equal(out[0].json.views, 459);

  assert.equal(out[1].json.needs_review, false);
  assert.deepEqual(out[1].json.description_alerts, []);

  assert.equal(out[2].json.needs_review, false);
  assert.deepEqual(out[2].json.description_alerts, []);
});

test('Normalizar Analytics 28d maps columnHeaders and rows', () => {
  const out = runCodeNode('Normalizar Analytics 28d', [{
    json: {
      columnHeaders: [{ name: 'day' }, { name: 'views' }, { name: 'estimatedMinutesWatched' }],
      rows: [
        ['2026-12-16', 120, 240],
        ['2026-12-17', 250, 510]
      ]
    }
  }]);
  assert.equal(out.length, 2);
  assert.equal(out[0].json.day, '2026-12-16');
  assert.equal(out[0].json.views, 120);
  assert.equal(out[1].json.estimatedMinutesWatched, 510);
});
