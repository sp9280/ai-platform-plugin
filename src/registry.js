export const DEFAULT_MODELS = [
  {
    id: 'gemini-2.5-pro',
    provider: 'google',
    capabilities: ['reasoning', 'coding', 'vision', 'long-context', 'structured-output'],
    contextWindow: 1000000,
    inputCostPer1M: 1.25,
    outputCostPer1M: 10.0,
    latencyTier: 'medium',
    qualityScore: 95,
  },
  {
    id: 'gemini-2.5-flash',
    provider: 'google',
    capabilities: ['general', 'coding', 'vision', 'long-context', 'structured-output'],
    contextWindow: 1000000,
    inputCostPer1M: 0.3,
    outputCostPer1M: 2.5,
    latencyTier: 'fast',
    qualityScore: 86,
  },
  {
    id: 'claude-sonnet-4',
    provider: 'anthropic',
    capabilities: ['reasoning', 'coding', 'structured-output', 'general'],
    contextWindow: 200000,
    inputCostPer1M: 3.0,
    outputCostPer1M: 15.0,
    latencyTier: 'medium',
    qualityScore: 94,
  },
  {
    id: 'gpt-4.1',
    provider: 'openai',
    capabilities: ['reasoning', 'coding', 'vision', 'structured-output', 'general'],
    contextWindow: 1047576,
    inputCostPer1M: 2.0,
    outputCostPer1M: 8.0,
    latencyTier: 'medium',
    qualityScore: 92,
  },
  {
    id: 'gpt-4.1-mini',
    provider: 'openai',
    capabilities: ['general', 'coding', 'structured-output'],
    contextWindow: 1047576,
    inputCostPer1M: 0.4,
    outputCostPer1M: 1.6,
    latencyTier: 'fast',
    qualityScore: 81,
  },
];

const LATENCY_RANK = { fast: 3, medium: 2, slow: 1 };

export class ModelRegistry {
  constructor(models = DEFAULT_MODELS) {
    this.models = new Map();
    for (const model of models) {
      this.register(model);
    }
  }

  register(model) {
    if (!model || !model.id || !model.provider) {
      throw new Error('Model must include id and provider');
    }
    this.models.set(model.id, {
      ...model,
      capabilities: [...(model.capabilities ?? [])],
    });
    return this.models.get(model.id);
  }

  get(id) {
    return this.models.get(id) ?? null;
  }

  list({ provider, capability, minContext } = {}) {
    return [...this.models.values()].filter((m) => {
      if (provider && m.provider !== provider) return false;
      if (capability && !m.capabilities.includes(capability)) return false;
      if (minContext && m.contextWindow < minContext) return false;
      return true;
    });
  }

  route({
    capability,
    minContext = 0,
    maxInputCostPer1M,
    maxOutputCostPer1M,
    provider,
    priority = 'balanced',
  } = {}) {
    const candidates = this.list({ provider, capability, minContext }).filter((m) => {
      if (maxInputCostPer1M !== undefined && m.inputCostPer1M > maxInputCostPer1M) return false;
      if (maxOutputCostPer1M !== undefined && m.outputCostPer1M > maxOutputCostPer1M) return false;
      return true;
    });

    if (candidates.length === 0) {
      return {
        selected: null,
        candidates: [],
        reason: 'No registered model satisfies the requested constraints.',
      };
    }

    const scored = candidates
      .map((m) => {
        const costScore = 100 / (1 + m.inputCostPer1M + m.outputCostPer1M * 0.25);
        const latencyScore = (LATENCY_RANK[m.latencyTier] ?? 1) * 33;
        const quality = m.qualityScore ?? 75;
        let score;
        if (priority === 'cost') {
          score = costScore * 0.65 + quality * 0.2 + latencyScore * 0.15;
        } else if (priority === 'latency') {
          score = latencyScore * 0.6 + quality * 0.2 + costScore * 0.2;
        } else if (priority === 'quality') {
          score = quality * 0.75 + costScore * 0.15 + latencyScore * 0.1;
        } else {
          score = quality * 0.45 + costScore * 0.3 + latencyScore * 0.25;
        }
        return { model: m, score: Math.round(score * 100) / 100 };
      })
      .sort((a, b) => b.score - a.score);

    return {
      selected: scored[0].model,
      score: scored[0].score,
      priority,
      candidates: scored.map((s) => ({ id: s.model.id, provider: s.model.provider, score: s.score })),
      reason: `Selected ${scored[0].model.id} (${scored[0].model.provider}) for priority="${priority}"${
        capability ? ` with capability="${capability}"` : ''
      }.`,
    };
  }
}
