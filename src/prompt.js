const VAR_PATTERN = /\{\{\s*([a-zA-Z_][a-zA-Z0-9_.-]*)\s*\}\}/g;

export function extractVariables(template) {
  if (typeof template !== 'string') {
    throw new Error('Template must be a string');
  }
  const vars = new Set();
  for (const match of template.matchAll(VAR_PATTERN)) {
    vars.add(match[1]);
  }
  return [...vars];
}

export function renderTemplate(template, variables = {}, { strict = true } = {}) {
  const required = extractVariables(template);
  const missing = required.filter(
    (name) => variables[name] === undefined || variables[name] === null
  );
  if (strict && missing.length > 0) {
    throw new Error(`Missing required template variable(s): ${missing.join(', ')}`);
  }

  const rendered = template.replace(VAR_PATTERN, (_, name) => {
    const value = variables[name];
    return value === undefined || value === null ? `{{${name}}}` : String(value);
  });

  return {
    rendered,
    variables: required,
    missing,
  };
}

export function estimateTokens(text) {
  if (!text) return 0;
  // Standard lightweight heuristic (~4 characters per token for English/code).
  return Math.ceil(String(text).length / 4);
}

export function estimateCost({ model, text = '', inputTokens, outputTokens = 256 }) {
  if (!model) {
    throw new Error('Model is required for cost estimation');
  }
  const resolvedInput = inputTokens !== undefined ? inputTokens : estimateTokens(text);
  const inputCost = (resolvedInput / 1_000_000) * model.inputCostPer1M;
  const outputCost = (outputTokens / 1_000_000) * model.outputCostPer1M;
  const totalCost = inputCost + outputCost;

  return {
    modelId: model.id,
    provider: model.provider,
    inputTokens: resolvedInput,
    outputTokens,
    inputCostUsd: Number(inputCost.toFixed(6)),
    outputCostUsd: Number(outputCost.toFixed(6)),
    totalCostUsd: Number(totalCost.toFixed(6)),
    fitsContextWindow: resolvedInput + outputTokens <= model.contextWindow,
  };
}
