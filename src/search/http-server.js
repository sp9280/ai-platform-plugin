#!/usr/bin/env node
import http from 'node:http';
import { pathToFileURL } from 'node:url';
import { AgentSearchEngine } from './engine.js';
import { DASHBOARD_HTML } from './ui.js';

function sendJson(res, status, data) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    'content-type': 'application/json; charset=utf-8',
    'content-length': Buffer.byteLength(body),
  });
  res.end(body);
}

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on('data', (chunk) => chunks.push(chunk));
    req.on('end', () => {
      const raw = Buffer.concat(chunks).toString('utf8').trim();
      if (!raw) {
        resolve({});
        return;
      }
      try {
        resolve(JSON.parse(raw));
      } catch {
        reject(new Error('Invalid JSON body'));
      }
    });
    req.on('error', reject);
  });
}

export function createSearchServer(options = {}) {
  const engine = options.engine ?? new AgentSearchEngine(options);

  return http.createServer(async (req, res) => {
    const method = req.method ?? 'GET';
    const urlPath = (req.url ?? '/').split('?')[0];

    try {
      if (method === 'GET' && urlPath === '/') {
        res.writeHead(200, {
          'content-type': 'text/html; charset=utf-8',
          'content-length': Buffer.byteLength(DASHBOARD_HTML),
        });
        res.end(DASHBOARD_HTML);
        return;
      }

      if (method === 'GET' && urlPath === '/health') {
        sendJson(res, 200, { ok: true, service: 'agent-search-engine' });
        return;
      }

      if (method === 'GET' && urlPath === '/stats') {
        sendJson(res, 200, engine.getStats());
        return;
      }

      if (method === 'POST' && urlPath === '/diagnose') {
        const body = await readJsonBody(req);
        const result = await engine.diagnoseDeveloperProblem(body.problem);
        sendJson(res, 200, result);
        return;
      }

      if (method === 'POST' && urlPath === '/find') {
        const body = await readJsonBody(req);
        const result = await engine.find(body.query, body.role, body.freshness, {
          source: body.source,
          account: body.account,
        });
        console.error(`[find] q="${String(body.query ?? '').slice(0, 50)}" src=${Boolean(body.source?.search_url)} -> ${result.results?.[0]?.url ?? 'none'}`);
        sendJson(res, 200, result);
        return;
      }

      if (method === 'POST' && urlPath === '/inspect') {
        const body = await readJsonBody(req);
        try {
          const result = await engine.inspect(body.url, body.query, { account: body.account });
          console.error(`[inspect] url=${String(body.url ?? '').slice(0, 70)} slices=${result.outline?.length ?? 0} warn=${(result.warnings ?? []).map((w) => w.code).join(',') || 'none'}`);
          sendJson(res, 200, result);
        } catch (err) {
          console.error(`[inspect-err] url=${String(body.url ?? '').slice(0, 70)} err=${err.message}`);
          throw err;
        }
        return;
      }

      if (method === 'POST' && urlPath === '/open') {
        const body = await readJsonBody(req);
        const result = await engine.open(body.url, body.slice_id, { account: body.account });
        sendJson(res, 200, result);
        return;
      }

      sendJson(res, 404, { error: { code: 'not_found', message: `Not found: ${method} ${urlPath}` } });
    } catch (err) {
      const isNotFound = /not found|404/i.test(err.message);
      const status = isNotFound ? 404 : 400;
      sendJson(res, status, { error: { code: isNotFound ? 'not_found' : 'internal', message: err.message } });
    }
  });
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const port = Number(process.env.PORT ?? 3847);
  const host = process.env.HOST ?? '127.0.0.1';
  const liveSearch = process.env.SEARCH_MODE !== 'offline';
  const server = createSearchServer({ engine: new AgentSearchEngine({ liveSearch }) });
  server.listen(port, host, () => {
    console.log(`Agent Search Engine listening on http://${host}:${port}`);
    console.log('Endpoints: POST /find, POST /inspect, POST /open, GET /health');
  });
}
