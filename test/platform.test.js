import test from 'node:test';
import assert from 'node:assert/strict';
import { ModelRegistry, extractVariables, renderTemplate, estimateTokens, estimateCost, runPipeline } from '../src/index.js';

test('ModelRegistry filters and routes by priority', () => {
  const registry = new ModelRegistry();
  const googleModels = registry.list({ provider: 'google' });
  assert.ok(googleModels.length >= 2);

  const cheapest = registry.route({ capability: 'coding', priority: 'cost' });
  assert.ok(cheapest.selected);
  assert.equal(cheapest.selected.provider, 'openai');
  assert.equal(cheapest.selected.id, 'gpt-4.1-mini');

  const topQuality = registry.route({ capability: 'reasoning', priority: 'quality' });
  assert.ok(topQuality.selected);
  assert.equal(topQuality.selected.id, 'gemini-2.5-pro');

  const impossible = registry.route({ capability: 'reasoning', maxInputCostPer1M: 0.01 });
  assert.equal(impossible.selected, null);
});

test('renderTemplate validates required variables', () => {
  const template = 'Summarize {{document}} for {{audience}} in {{tone}} tone.';
  assert.deepEqual(extractVariables(template), ['document', 'audience', 'tone']);

  const ok = renderTemplate(template, {
    document: 'Q4 report',
    audience: 'engineering',
    tone: 'concise',
  });
  assert.equal(ok.rendered, 'Summarize Q4 report for engineering in concise tone.');

  assert.throws(
    () => renderTemplate(template, { document: 'Q4 report' }),
    /Missing required template variable/
  );

  const loose = renderTemplate(template, { document: 'Q4 report' }, { strict: false });
  assert.deepEqual(loose.missing, ['audience', 'tone']);
  assert.match(loose.rendered, /\{\{audience\}\}/);
});

test('estimateCost computes token cost and context window fit', () => {
  const registry = new ModelRegistry();
  const model = registry.get('gpt-4.1-mini');
  const tokens = estimateTokens('abcdefgh'); // 8 chars -> 2 tokens
  assert.equal(tokens, 2);

  const est = estimateCost({ model, inputTokens: 1_000_000, outputTokens: 1_000_000 });
  assert.equal(est.inputCostUsd, model.inputCostPer1M);
  assert.equal(est.outputCostUsd, model.outputCostPer1M);
  assert.equal(est.totalCostUsd, Number((model.inputCostPer1M + model.outputCostPer1M).toFixed(6)));
  assert.equal(est.fitsContextWindow, false);
});

test('runPipeline chains step outputs and retries transient failures', async () => {
  let calls = 0;
  const result = await runPipeline(
    [
      {
        name: 'draft',
        capability: 'general',
        priority: 'cost',
        template: 'Write bullets about {{topic}}',
        outputKey: 'bullets',
        retries: 1,
      },
      {
        name: 'review',
        capability: 'reasoning',
        priority: 'quality',
        template: 'Review this draft:\n{{bullets}}',
        outputKey: 'final',
      },
    ],
    { topic: 'local-first AI tools' },
    {
      executor: async ({ step, prompt }) => {
        calls += 1;
        if (step.name === 'draft' && calls === 1) {
          throw new Error('transient rate limit');
        }
        return `OK(${step.name}): ${prompt}`;
      },
    }
  );

  assert.equal(result.status, 'completed');
  assert.equal(result.stepsCompleted, 2);
  assert.equal(result.trace[0].attempts, 2);
  assert.match(result.context.final, /OK\(review\)/);
  assert.ok(result.totalEstimatedCostUsd > 0);
});
