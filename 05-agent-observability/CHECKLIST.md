# Before you ship an agent: checklist

- [ ] **Trace every step** with OpenTelemetry: one trace per run, a span per model call and tool call.
- [ ] **Record the values that matter** on each span: amounts AND limits, prompt version, model, tokens, cost, errors.
- [ ] **Mask private data** before it is recorded; content capture off by default; limited retention; access control.
- [ ] **Sample smartly**: keep all errors and risky actions, a small share (~10%) of normal traffic.
- [ ] **Build a test set** (50-200 cases to start) covering happy paths, edge cases, policy traps and attacks.
- [ ] **Score in layers**: critical code checks first, tool-path checks, then an LLM judge you have calibrated against human labels.
- [ ] **Run each case several times** and track pass rate (agents are non-deterministic).
- [ ] **Block releases with a CI gate**: any critical failure, or pass rate down more than ~2 points vs baseline. Also run it before model upgrades.
- [ ] **Evaluate online**: judge a sample of production traces; use thumbs-down and escalations as signals; turn every failure into a new test case.
- [ ] **Alert on outcomes**: success rate, tool errors, latency, cost, escalations, and zero tolerance on your most dangerous action.

Thresholds are starting points. Tune them to your traffic.
