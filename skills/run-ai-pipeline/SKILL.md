---
name: run-ai-pipeline
description: Compose, route, cost-estimate, and dry-run a multi-step AI workflow pipeline using the ai-platform MCP server.
---

# Run AI Pipeline

1. Break the workflow into sequential `steps`, each with:
   - `name`
   - `template` (referencing initial context keys or prior step `outputKey` values)
   - Either `capability` + `priority` (automatic routing) or `model` (pinned)
   - Optional `outputKey` and `expectedOutputTokens`
2. Call `run_pipeline` with `steps` and initial `context`.
3. Inspect the returned `trace` for each step's selected model, routing reason, and estimated cost.
4. If a step fails, fix the missing variable or model constraint and re-run before exporting or integrating a live provider executor.
