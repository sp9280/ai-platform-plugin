#!/usr/bin/env node
import readline from 'node:readline';
import { ModelRegistry } from './registry.js';
import { renderTemplate, estimateCost } from './prompt.js';
import { runPipeline } from './pipeline.js';
import { AgentSearchEngine } from './search/engine.js';

const SERVER_INFO = {
  name: 'ai-platform',
  version: '1.0.0',
};

const TOOLS = [
  {
    name: 'list_models',
    description: 'List registered AI models with optional provider, capability, and context filters.',
    inputSchema: {
      type: 'object',
      properties: {
        provider: { type: 'string' },
        capability: { type: 'string' },
        minContext: { type: 'number' },
      },
    },
  },
  {
    name: 'route_model',
    description: 'Select the best AI model for a task based on capability, context window, cost ceiling, and priority.',
    inputSchema: {
      type: 'object',
      properties: {
        capability: { type: 'string' },
        provider: { type: 'string' },
        minContext: { type: 'number' },
        maxInputCostPer1M: { type: 'number' },
        maxOutputCostPer1M: { type: 'number' },
        priority: { type: 'string', enum: ['balanced', 'cost', 'latency', 'quality'] },
      },
    },
  },
  {
    name: 'render_prompt',
    description: 'Validate and render a {{variable}} prompt template with provided values.',
    inputSchema: {
      type: 'object',
      properties: {
        template: { type: 'string' },
        variables: { type: 'object' },
        strict: { type: 'boolean' },
      },
      required: ['template'],
    },
  },
  {
    name: 'estimate_cost',
    description: 'Estimate token usage, USD cost, and context-window fit for a model and prompt.',
    inputSchema: {
      type: 'object',
      properties: {
        modelId: { type: 'string' },
        text: { type: 'string' },
        inputTokens: { type: 'number' },
        outputTokens: { type: 'number' },
      },
      required: ['modelId'],
    },
  },
  {
    name: 'run_pipeline',
    description: 'Plan and dry-run a multi-step AI workflow pipeline with automatic model routing and cost tracking.',
    inputSchema: {
      type: 'object',
      properties: {
        steps: { type: 'array', items: { type: 'object' } },
        context: { type: 'object' },
      },
      required: ['steps'],
    },
  },
  {
    name: 'find',
    description: 'Search and rank links for an agent, each with a date, trust score, and why it fits.',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string' },
        role: { type: 'string' },
        freshness: { type: 'string' },
      },
      required: ['query'],
    },
  },
  {
    name: 'inspect',
    description: 'Fetch a page and return only its structured outline and safety/freshness warnings without the full page body.',
    inputSchema: {
      type: 'object',
      properties: {
        url: { type: 'string' },
        query: { type: 'string' },
      },
      required: ['url'],
    },
  },
  {
    name: 'open',
    description: 'Return only the requested section, table, or code slice of a page by slice_id along with token-savings metrics.',
    inputSchema: {
      type: 'object',
      properties: {
        url: { type: 'string' },
        slice_id: { type: 'string' },
      },
      required: ['url', 'slice_id'],
    },
  },
  {
    name: 'engine_stats',
    description: 'Return live search engine telemetry (requests, cache hits, tokens saved, average latency, Gemini API status).',
    inputSchema: { type: 'object', properties: {} },
  },
  {
    name: 'diagnose_problem',
    description: 'Query and diagnose a developer problem using live technical search, ShipGuard hints, and optional Gemini API.',
    inputSchema: {
      type: 'object',
      properties: { problem: { type: 'string' } },
      required: ['problem'],
    },
  },
];

const registry = new ModelRegistry();
const searchEngine = new AgentSearchEngine();

function send(message) {
  process.stdout.write(`${JSON.stringify(message)}\n`);
}

function sendResult(id, result) {
  send({ jsonrpc: '2.0', id, result });
}

function sendError(id, code, message) {
  send({ jsonrpc: '2.0', id, error: { code, message } });
}

async function callTool(name, args = {}) {
  switch (name) {
    case 'list_models':
      return registry.list(args);
    case 'route_model':
      return registry.route(args);
    case 'render_prompt':
      return renderTemplate(args.template, args.variables ?? {}, {
        strict: args.strict ?? true,
      });
    case 'estimate_cost': {
      const model = registry.get(args.modelId);
      if (!model) {
        throw new Error(`Unknown modelId: ${args.modelId}`);
      }
      return estimateCost({
        model,
        text: args.text ?? '',
        inputTokens: args.inputTokens,
        outputTokens: args.outputTokens ?? 256,
      });
    }
    case 'run_pipeline':
      return runPipeline(args.steps, args.context ?? {}, { registry });
    case 'find':
      return searchEngine.find(args.query, args.role, args.freshness);
    case 'inspect':
      return searchEngine.inspect(args.url, args.query);
    case 'open':
      return searchEngine.open(args.url, args.slice_id);
    case 'engine_stats':
      return searchEngine.getStats();
    case 'diagnose_problem':
      return searchEngine.diagnoseDeveloperProblem(args.problem);
    default:
      throw new Error(`Unknown tool: ${name}`);
  }
}

async function handleRequest(msg) {
  if (!msg || msg.jsonrpc !== '2.0' || !msg.method) return;

  if (msg.method === 'notifications/initialized') {
    return;
  }

  try {
    if (msg.method === 'initialize') {
      sendResult(msg.id, {
        protocolVersion: msg.params?.protocolVersion ?? '2024-11-05',
        capabilities: { tools: {} },
        serverInfo: SERVER_INFO,
      });
      return;
    }

    if (msg.method === 'ping') {
      sendResult(msg.id, {});
      return;
    }

    if (msg.method === 'tools/list') {
      sendResult(msg.id, { tools: TOOLS });
      return;
    }

    if (msg.method === 'tools/call') {
      const data = await callTool(msg.params?.name, msg.params?.arguments ?? {});
      sendResult(msg.id, {
        content: [{ type: 'text', text: JSON.stringify(data, null, 2) }],
      });
      return;
    }

    if (msg.id !== undefined) {
      sendError(msg.id, -32601, `Method not found: ${msg.method}`);
    }
  } catch (err) {
    if (msg.method === 'tools/call' && msg.id !== undefined) {
      sendResult(msg.id, {
        isError: true,
        content: [{ type: 'text', text: err.message }],
      });
      return;
    }
    if (msg.id !== undefined) {
      sendError(msg.id, -32603, err.message);
    }
  }
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
rl.on('line', (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;
  let parsed;
  try {
    parsed = JSON.parse(trimmed);
  } catch {
    sendError(null, -32700, 'Parse error');
    return;
  }
  handleRequest(parsed);
});
