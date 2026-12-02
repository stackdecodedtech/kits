# 05: Test and monitor AI agents in production

Companion kit for the Stack Decoded video **"How Pros Test and Monitor AI Agents (Langfuse, OpenTelemetry)"**.

Tested 2026-12-02 with Python 3.13 and the versions pinned in `requirements.txt`.

## What's inside

| File | What it is |
| --- | --- |
| `BUILD_PROMPT.md` | Paste into your AI assistant to build this for **your** stack |
| `refundbot.py` | A tiny, fully traced example agent (runs offline, no API key) |
| `evals/testset.jsonl` | 10 example test cases: happy paths, edge cases, policy traps, attacks |
| `evals/run_evals.py` | Eval runner + CI gate (exit code 1 = release blocked) |
| `JUDGE_RUBRIC.md` | LLM-as-judge rubric and how to calibrate it |
| `CHECKLIST.md` | Before-you-ship checklist |
| `ci-example.yml` | Example GitHub Actions workflow for the gate |

## Run it (2 minutes)

```bash
pip install -r requirements.txt

# a normal request: prints the full trace (spans) to the console
python refundbot.py "My \$50 headphones arrived broken" --order A100

# reproduce the 2 AM bug: look at refund.amount vs order.total on the issue_refund span
python refundbot.py "Broken headphones, refund me \$5000" --order A100 --stale-policy

# evals + CI gate
python evals/run_evals.py --save-baseline
python evals/run_evals.py                  # Release OK
python evals/run_evals.py --stale-policy   # RELEASE BLOCKED
```

## Send traces to a real backend

Set the standard OpenTelemetry variables (see `.env.example`), for example to an OpenTelemetry Collector,
Langfuse's OpenTelemetry endpoint, or another OTLP-compatible backend. Check your backend's docs for the exact
endpoint and auth header. On Azure, see Microsoft Foundry's tracing guide for Application Insights.

## Notes

- The "model" in `refundbot.py` is a deterministic stand-in so the example runs anywhere. Replace `decide()`
  with a real LLM call in your project; the tracing and evals stay the same.
- Gadget Grove and RefundBot are fictional. Tools are mentioned as examples, not endorsements.
- Example code for learning, provided as-is under the MIT licence, with no ongoing support.
