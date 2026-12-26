import { ModelRegistry } from './registry.js';
import { renderTemplate, estimateCost } from './prompt.js';

export async function runPipeline(
  steps,
  initialContext = {},
  { registry = new ModelRegistry(), executor = null, maxRetries = 0 } = {}
) {
  if (!Array.isArray(steps) || steps.length === 0) {
    throw new Error('Pipeline requires a non-empty array of steps');
  }

  const context = { ...initialContext };
  const trace = [];
  let totalEstimatedCostUsd = 0;

  for (let i = 0; i < steps.length; i += 1) {
    const step = steps[i];
    if (!step.name || !step.template) {
      throw new Error(`Pipeline step ${i} must include name and template`);
    }

    const routing = step.model
      ? { selected: registry.get(step.model), reason: `Pinned model "${step.model}"` }
      : registry.route({
          capability: step.capability,
          priority: step.priority ?? 'balanced',
          minContext: step.minContext ?? 0,
        });

    if (!routing.selected) {
      throw new Error(`No model available for step "${step.name}"`);
    }

    const { rendered } = renderTemplate(step.template, context, { strict: true });
    const cost = estimateCost({
      model: routing.selected,
      text: rendered,
      outputTokens: step.expectedOutputTokens ?? 256,
    });
    totalEstimatedCostUsd += cost.totalCostUsd;

    const attemptsAllowed = (step.retries ?? maxRetries) + 1;
    let output;
    let lastError;
    let attempts = 0;

    for (let attempt = 1; attempt <= attemptsAllowed; attempt += 1) {
      attempts = attempt;
      try {
        output = executor
          ? await executor({ step, model: routing.selected, prompt: rendered, context })
          : `[dry-run:${routing.selected.id}] ${rendered.slice(0, 140)}`;
        lastError = null;
        break;
      } catch (err) {
        lastError = err;
      }
    }

    if (lastError) {
      trace.push({
        step: step.name,
        status: 'failed',
        model: routing.selected.id,
        attempts,
        error: lastError.message,
      });
      return {
        status: 'failed',
        failedStep: step.name,
        error: lastError.message,
        totalEstimatedCostUsd: Number(totalEstimatedCostUsd.toFixed(6)),
        trace,
      };
    }

    const outputKey = step.outputKey ?? `${step.name}_output`;
    context[outputKey] = output;

    trace.push({
      step: step.name,
      status: 'completed',
      model: routing.selected.id,
      provider: routing.selected.provider,
      routingReason: routing.reason,
      attempts,
      estimatedCostUsd: cost.totalCostUsd,
      outputKey,
      outputPreview: String(output).slice(0, 120),
    });
  }

  return {
    status: 'completed',
    totalEstimatedCostUsd: Number(totalEstimatedCostUsd.toFixed(6)),
    stepsCompleted: trace.length,
    context,
    trace,
  };
}
