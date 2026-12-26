---
name: design-prompt
description: Build and validate reusable {{variable}} prompt templates and estimate token usage and USD cost.
---

# Design Prompt

1. Draft a clear, reusable prompt template using `{{variable_name}}` placeholders for caller-supplied inputs.
2. Call `render_prompt` with `strict: true` and representative sample `variables` to confirm there are no missing placeholders.
3. Call `estimate_cost` using the target `modelId`, rendered prompt text, and expected `outputTokens`.
4. Confirm `fitsContextWindow` is `true` and summarize the estimated input/output tokens and USD cost.
