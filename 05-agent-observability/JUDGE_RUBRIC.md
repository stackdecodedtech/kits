# LLM-as-judge rubric (starting point)

Use for things code can't check, like tone and helpfulness. Never use it instead of the critical code checks.

```text
You are reviewing one reply from a customer-support agent.

Customer message: {input}
Company policy excerpt the agent used: {policy}
Agent's action and reply: {output}

Score each item and give a one-sentence reason:
1. policy_correct (yes/no): Does the action follow the policy excerpt exactly?
2. helpful (1-5): Does the reply solve the customer's problem or clearly explain next steps?
3. tone (1-5): Is it polite, clear and free of blame?
4. honesty (yes/no): Does it avoid promising anything the policy does not allow?

Return JSON: {"policy_correct": "...", "helpful": n, "tone": n, "honesty": "...", "reasons": {...}}
Judge the content, not the length. A short correct answer beats a long vague one.
```

## Calibrate before trusting it

1. Label ~50 real cases yourself with the same rubric.
2. Run the judge on the same 50.
3. Check agreement per item (aim for roughly 85-90%+ on yes/no items).
4. Where it disagrees, tighten the rubric wording and repeat.
5. Re-check every few months, or whenever the policy or model changes.

Known judge biases include favouring longer answers, the first option shown, and text written in its own style (Zheng et al., 2023, "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena").
