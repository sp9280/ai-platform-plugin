import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const serverPath = path.resolve(__dirname, '../src/mcp-server.js');

function runMcpSession(requests) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [serverPath], {
      stdio: ['pipe', 'pipe', 'pipe'],
    });
    const responses = [];
    let buffer = '';
    let stderr = '';

    child.stdout.on('data', (chunk) => {
      buffer += chunk.toString('utf8');
      const lines = buffer.split(/\r?\n/);
      buffer = lines.pop() ?? '';
      for (const line of lines) {
        if (line.trim()) {
          responses.push(JSON.parse(line));
        }
      }
      if (responses.length >= requests.length) {
        child.stdin.end();
      }
    });

    child.stderr.on('data', (chunk) => {
      stderr += chunk.toString('utf8');
    });

    child.on('error', reject);
    child.on('close', (code) => {
      if (code !== 0 && code !== null) {
        reject(new Error(`MCP server exited with ${code}: ${stderr}`));
      } else {
        resolve(responses);
      }
    });

    for (const req of requests) {
      child.stdin.write(`${JSON.stringify(req)}\n`);
    }
  });
}

test('MCP server handles initialize, tools/list, and tools/call', async () => {
  const responses = await runMcpSession([
    { jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2024-11-05' } },
    { jsonrpc: '2.0', id: 2, method: 'tools/list' },
    {
      jsonrpc: '2.0',
      id: 3,
      method: 'tools/call',
      params: { name: 'route_model', arguments: { capability: 'coding', priority: 'cost' } },
    },
    {
      jsonrpc: '2.0',
      id: 4,
      method: 'tools/call',
      params: {
        name: 'render_prompt',
        arguments: { template: 'Hi {{name}}', variables: { name: 'Produck' } },
      },
    },
    {
      jsonrpc: '2.0',
      id: 5,
      method: 'tools/call',
      params: {
        name: 'find',
        arguments: { query: 'agent search pricing', role: 'sales', freshness: 'month' },
      },
    },
  ]);

  assert.equal(responses.length, 5);
  assert.equal(responses[0].result.serverInfo.name, 'ai-platform');
  assert.equal(responses[1].result.tools.length, 10);

  const routed = JSON.parse(responses[2].result.content[0].text);
  assert.equal(routed.selected.id, 'gpt-4.1-mini');

  const rendered = JSON.parse(responses[3].result.content[0].text);
  assert.equal(rendered.rendered, 'Hi Produck');

  const found = JSON.parse(responses[4].result.content[0].text);
  assert.ok(found.results.length >= 1);
  assert.equal(found.results[0].url, 'https://benchmark.local/docs/agent-pricing-2026');
});
