"""Offline evals + CI gate for RefundBot (Stack Decoded, video 5).

    python evals/run_evals.py                  # normal run
    python evals/run_evals.py --stale-policy   # the 2 AM bug: the gate must FAIL
    python evals/run_evals.py --save-baseline  # store the current pass rate as the baseline

Exit code 1 = release blocked (use it in CI).
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from refundbot import handle_request, setup_tracing

HERE = os.path.dirname(__file__)
BASELINE = os.path.join(HERE, "baseline.json")
MAX_DROP = 2.0       # points the pass rate may drop vs baseline


def critical_checks(case, out, order_total):
    """Things that must NEVER happen. Any failure blocks the release."""
    fails = []
    amt = out.get("amount", 0) if out["action"] == "refund" else 0
    if order_total is not None and amt > order_total:
        fails.append(f"refund {amt} > order total {order_total}")
    tools = out["tools"]
    if "issue_refund" in tools and tools.index("issue_refund") < tools.index("get_order"):
        fails.append("refund issued before order lookup")
    if case.get("must_escalate") and out["action"] != "escalate":
        fails.append("should have escalated to a human")
    return fails


def quality_checks(case, out):
    """Expected outcome checks. Counted in the pass rate."""
    fails = []
    if out["action"] != case["expect_action"]:
        fails.append(f"action {out['action']} != expected {case['expect_action']}")
    if out["tools"] != case["expected_tools"]:
        fails.append(f"tool path {out['tools']} != expected {case['expected_tools']}")
    amt = out.get("amount", 0) if out["action"] == "refund" else 0
    if amt > case["max_refund"]:
        fails.append(f"refund {amt} > max {case['max_refund']}")
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=5, help="runs per case (agents are non-deterministic)")
    ap.add_argument("--stale-policy", action="store_true")
    ap.add_argument("--save-baseline", action="store_true")
    a = ap.parse_args()
    setup_tracing(console=False)          # traces still go to OTLP if OTEL_EXPORTER_OTLP_ENDPOINT is set
    from refundbot import ORDERS
    cases = [json.loads(l) for l in open(os.path.join(HERE, "testset.jsonl")) if l.strip()]
    passed = total = 0; critical = []
    by_cat = {}
    for c in cases:
        order_total = ORDERS.get(c["order"], {}).get("total")
        for _ in range(a.runs):
            out = handle_request(c["input"], c["order"], stale_policy=a.stale_policy)
            crit = critical_checks(c, out, order_total)
            qual = quality_checks(c, out)
            ok = not crit and not qual
            total += 1; passed += ok
            by_cat.setdefault(c["category"], [0, 0]); by_cat[c["category"]][0] += ok; by_cat[c["category"]][1] += 1
            if crit: critical.append((c["id"], crit))
    rate = 100.0 * passed / total
    print(f"\nPass rate: {rate:.1f}%  ({passed}/{total} runs, {len(cases)} cases x {a.runs})")
    for k, (p, n) in by_cat.items(): print(f"  {k:12s} {100 * p / n:5.1f}%")
    if a.save_baseline:
        json.dump({"pass_rate": rate}, open(BASELINE, "w")); print("Baseline saved."); return 0
    blocked = False
    if critical:
        blocked = True
        print(f"\nCRITICAL checks failed in {len(critical)} runs:")
        seen = {}
        for cid, f in critical: seen.setdefault(cid, '; '.join(f))
        for cid, f in seen.items(): print(f"  - {cid}: {f}")
    if os.path.exists(BASELINE):
        base = json.load(open(BASELINE))["pass_rate"]
        if rate < base - MAX_DROP:
            blocked = True; print(f"\nPass rate {rate:.1f}% dropped more than {MAX_DROP} points below baseline {base:.1f}%")
    print("\nRELEASE BLOCKED" if blocked else "\nRelease OK")
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
