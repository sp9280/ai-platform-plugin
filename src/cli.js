#!/usr/bin/env node
import { ModelRegistry } from './registry.js';
import { renderTemplate, estimateCost } from './prompt.js';
import { runPipeline } from './pipeline.js';
import { AgentSearchEngine } from './search/engine.js';
import { createSearchServer } from './search/http-server.js';

function parseFlags(args) {
  const flags = {};
  for (let i = 0; i < args.length; i += 1) {
    const token = args[i];
    if (token.startsWith('--')) {
      const key = token.slice(2);
      const next = args[i + 1];
      if (next !== undefined && !next.startsWith('--')) {
        flags[key] = next;
        i += 1;
      } else {
        flags[key] = true;
      }
    }
  }
  return flags;
}

async function main() {
  const [, , command = 'help', ...rest] = process.argv;
  const flags = parseFlags(rest);
  const registry = new ModelRegistry();

  switch (command) {
    case 'models': {
      const models = registry.list({
        provider: flags.provider,
        capability: flags.capability,
        minContext: flags.context ? Number(flags.context) : undefined,
      });
      console.log(JSON.stringify(models, null, 2));
      break;
    }
    case 'route': {
      const result = registry.route({
        capability: flags.capability,
        provider: flags.provider,
        priority: flags.priority ?? 'balanced',
        minContext: flags.context ? Number(flags.context) : 0,
        maxInputCostPer1M:
          flags['max-input-cost'] !== undefined ? Number(flags['max-input-cost']) : undefined,
        maxOutputCostPer1M:
          flags['max-output-cost'] !== undefined ? Number(flags['max-output-cost']) : undefined,
      });
      console.log(JSON.stringify(result, null, 2));
      break;
    }
    case 'render': {
      if (!flags.template) throw new Error('--template is required');
      const vars = flags.vars ? JSON.parse(flags.vars) : {};
      console.log(JSON.stringify(renderTemplate(flags.template, vars), null, 2));
      break;
    }
    case 'estimate': {
      const model = registry.get(flags.model ?? 'gemini-2.5-flash');
      if (!model) throw new Error(`Unknown model: ${flags.model}`);
      const est = estimateCost({
        model,
        text: flags.text ?? '',
        outputTokens: flags['output-tokens'] ? Number(flags['output-tokens']) : 256,
      });
      console.log(JSON.stringify(est, null, 2));
      break;
    }
    case 'pipeline': {
      if (!flags.steps) throw new Error('--steps JSON array is required');
      const steps = JSON.parse(flags.steps);
      const context = flags.context ? JSON.parse(flags.context) : {};
      const result = await runPipeline(steps, context, { registry });
      console.log(JSON.stringify(result, null, 2));
      break;
    }
    case 'find': {
      if (!flags.query) throw new Error('--query is required');
      const engine = new AgentSearchEngine();
      const result = await engine.find(flags.query, flags.role ?? 'general', flags.freshness ?? 'any');
      console.log(JSON.stringify(result, null, 2));
      break;
    }
    case 'inspect': {
      if (!flags.url) throw new Error('--url is required');
      const engine = new AgentSearchEngine();
      const result = await engine.inspect(flags.url, flags.query ?? '');
      console.log(JSON.stringify(result, null, 2));
      break;
    }
    case 'open': {
      if (!flags.url || !flags.slice) throw new Error('--url and --slice are required');
      const engine = new AgentSearchEngine();
      const result = await engine.open(flags.url, flags.slice);
      console.log(JSON.stringify(result, null, 2));
      break;
    }
    case 'serve': {
      const port = flags.port ? Number(flags.port) : 3847;
      const server = createSearchServer({ engine: new AgentSearchEngine({ liveSearch: true }) });
      server.listen(port, '127.0.0.1', () => {
        console.log(`Agent Search Engine listening on http://127.0.0.1:${port}`);
      });
      return;
    }
    case 'stats': {
      const engine = new AgentSearchEngine();
      console.log(JSON.stringify(engine.getStats(), null, 2));
      break;
    }
    case 'diagnose': {
      if (!flags.problem) throw new Error('--problem is required');
      const engine = new AgentSearchEngine({ liveSearch: flags.live === true || flags.live === 'true' });
      const result = await engine.diagnoseDeveloperProblem(flags.problem);
      console.log(JSON.stringify(result, null, 2));
      break;
    }
    case 'mcp': {
      await import('./mcp-server.js');
      break;
    }
    default: {
      console.log(`Usage: ai-platform <command> [options]

Commands:
  models    [--provider P] [--capability C] [--context N]
  route     [--capability C] [--priority balanced|cost|latency|quality] [--context N] [--max-input-cost N]
  render    --template "Hello {{name}}" --vars '{"name":"World"}'
  estimate  --model ID --text "..." [--output-tokens N]
  pipeline  --steps '[...]' [--context '{...}']
  find      --query "..." [--role engineering|security|sales|general] [--freshness any|week|month|year]
  inspect   --url URL [--query "..."]
  open      --url URL --slice slice_id
  diagnose  --problem "..." [--live]
  stats     Show search engine & Gemini API statistics
  serve     [--port 3847]
  mcp       Start stdio MCP server`);
      break;
    }
  }
}

main().catch((err) => {
  console.error(`Error: ${err.message}`);
  process.exit(1);
});
