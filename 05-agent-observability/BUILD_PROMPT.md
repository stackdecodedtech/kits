# AI build prompt: tracing + evals for your agent

Copy everything in the box into Claude, ChatGPT or your coding assistant, then fill in the brackets.

```text
I have an AI agent in production. Help me add production-grade observability and evaluation.

My stack:
- Language/framework: [e.g. Python + LangGraph / TypeScript + OpenAI Agents SDK]
- Model provider: [e.g. Azure OpenAI, Anthropic, OpenAI]
- Observability backend: [e.g. Langfuse self-hosted / Azure Application Insights + Foundry / Datadog / none yet]
- The agent's tools: [list each tool and what it does]
- The agent's most dangerous action: [e.g. issue_refund, send_email, delete_record]

Build the following, with code and short explanations:

1. Tracing with OpenTelemetry
   - One trace per agent run; child spans for every model call and every tool call.
   - Use the OpenTelemetry GenAI semantic convention attribute names where they exist
     (gen_ai.operation.name, gen_ai.request.model, gen_ai.usage.input_tokens,
     gen_ai.usage.output_tokens, gen_ai.tool.name, gen_ai.agent.name, gen_ai.conversation.id).
   - Also record: prompt version, user/session id, latency, errors, and the business values
     that decide whether the dangerous action was safe (e.g. amount AND limit on the same span).
   - Pin library versions (the GenAI conventions are still marked "Development").

2. Privacy
   - Mask personal data (emails, card numbers, phone numbers) BEFORE setting span attributes.
   - Keep full prompt/response content capture off in production unless I explicitly enable it.

3. Sampling
   - Keep 100% of traces with errors or the dangerous action; keep ~10% of normal traces.
   - Show the OpenTelemetry Collector tail_sampling config for this.

4. Offline evals
   - A JSONL test set format with: id, category (happy_path, edge_case, policy_trap, attack),
     input, expected action, expected tool path, limits, must_escalate.
   - Generate 20 starter cases for my agent, including at least 5 attacks.
   - An eval runner that runs each case N times and reports pass rate per category.

5. Scoring
   - Critical code checks that must never fail (e.g. amount <= limit, lookup before action).
   - Tool-path checks.
   - An LLM-as-judge rubric for tone/helpfulness (1-5 with reasons), plus instructions to
     calibrate it against ~50 human-labelled cases before trusting it.

6. CI gate
   - Fail the build if any critical check fails, or if the pass rate drops more than
     2 points below the saved baseline. Give me a GitHub Actions workflow for it.

7. Alerts
   - Dashboard metrics and alert rules for: task success, tool error rate, p95 latency,
     cost per conversation, escalations/thumbs-down, and a zero-tolerance alert on the
     dangerous action breaking its limit.

Ask me for anything you need before writing code. Use current library versions and tell me
which versions you used.
```
