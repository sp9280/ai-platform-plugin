# AI Platform Plugin Guidelines

- Use `route_model` before recommending a specific model when the user specifies cost, latency, capability, or context-window constraints.
- Use `render_prompt` with `strict: true` to catch missing template variables before running a prompt.
- Use `estimate_cost` to verify context-window fit and approximate USD spend before scaling a workflow.
- Use `run_pipeline` to validate multi-step workflows (variable flow, model choices, and total estimated cost) before connecting live provider keys.
