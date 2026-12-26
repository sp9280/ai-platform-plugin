---
name: route-model
description: Select the best AI model for a task based on capability, context window, cost ceiling, and latency priority using the ai-platform MCP server.
---

# Route Model

1. Identify the user's primary constraints:
   - Required `capability` (for example `reasoning`, `coding`, `vision`, `long-context`, `structured-output`, or `general`)
   - Minimum `minContext` tokens (if known)
   - Cost ceilings (`maxInputCostPer1M`, `maxOutputCostPer1M`)
   - `priority`: `balanced`, `cost`, `latency`, or `quality`
2. Call `route_model` with those constraints.
3. If no model matches, call `list_models` and explain which constraint eliminated candidates, then offer the closest relaxation.
4. Report the selected model ID, provider, score, and runner-up options concisely.
