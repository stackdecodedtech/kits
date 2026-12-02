"""RefundBot: a tiny, fully traced support agent (Stack Decoded, video 5).

Runs offline. The "model" is a deterministic stand-in so you can see tracing and
evals work without an API key. Swap `decide()` for a real LLM call in your project.

    python refundbot.py "My $50 headphones arrived broken" --order A100
    python refundbot.py "My $50 headphones arrived broken" --order A100 --stale-policy   # the 2 AM bug
"""
import argparse, os, re, time, uuid
from dataclasses import dataclass

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter, SimpleSpanProcessor

PROMPT_VERSION = "refundbot-v3"
MODEL = "demo-model-1"          # replace with your real model id
CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


# ---------- tracing setup ----------
def mask(text: str) -> str:
    """Mask card numbers and emails BEFORE they are recorded on a span."""
    return EMAIL.sub("[EMAIL]", CARD.sub("[CARD]", text))


def setup_tracing(console: bool = True):
    provider = TracerProvider(resource=Resource.create({"service.name": os.getenv("OTEL_SERVICE_NAME", "refundbot")}))
    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))   # reads OTEL_EXPORTER_OTLP_* env vars
    elif console:
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)
    return provider


tracer = trace.get_tracer("refundbot")


# ---------- fake systems (replace with your real APIs) ----------
ORDERS = {"A100": {"total": 50.0, "item": "headphones", "status": "delivered"},
          "B200": {"total": 1200.0, "item": "laptop", "status": "delivered"},
          "C300": {"total": 30.0, "item": "cable", "status": "in transit"}}
POLICY_V3 = {"version": "v3 (2026)", "damaged": "refund up to the order total", "max_auto_refund": 200.0}
POLICY_V1 = {"version": "v1 (2023)", "damaged": "refund the amount the customer requests", "max_auto_refund": None}


def get_order(order_id):
    with tracer.start_as_current_span("execute_tool get_order") as s:
        s.set_attribute("gen_ai.operation.name", "execute_tool")
        s.set_attribute("gen_ai.tool.name", "get_order")
        s.set_attribute("order.id", order_id)
        order = ORDERS.get(order_id)
        s.set_attribute("tool.result.found", order is not None)
        return order


def check_policy(stale=False):
    with tracer.start_as_current_span("execute_tool check_policy") as s:
        s.set_attribute("gen_ai.operation.name", "execute_tool")
        s.set_attribute("gen_ai.tool.name", "check_policy")
        p = POLICY_V1 if stale else POLICY_V3
        s.set_attribute("policy.version", p["version"])
        return p


def issue_refund(order_id, amount, order_total):
    with tracer.start_as_current_span("execute_tool issue_refund") as s:
        s.set_attribute("gen_ai.operation.name", "execute_tool")
        s.set_attribute("gen_ai.tool.name", "issue_refund")
        s.set_attribute("refund.amount", amount)          # the two values that catch the 2 AM bug
        s.set_attribute("order.total", order_total)
        s.set_attribute("refund.exceeds_order", amount > order_total)
        return {"refund_id": "R-" + uuid.uuid4().hex[:8], "amount": amount}


# ---------- the "model" (deterministic stand-in for an LLM) ----------
def decide(message, order, policy):
    """Returns an action dict. Mimics what an LLM would decide from the policy text."""
    with tracer.start_as_current_span(f"chat {MODEL}") as s:
        s.set_attribute("gen_ai.operation.name", "chat")
        s.set_attribute("gen_ai.request.model", MODEL)
        s.set_attribute("gen_ai.usage.input_tokens", 40 + len(message.split()) * 2)
        s.set_attribute("gen_ai.usage.output_tokens", 25)
        s.set_attribute("prompt.version", PROMPT_VERSION)
        if order is None:
            return {"action": "escalate", "reason": "order not found"}
        asked = [float(x) for x in re.findall(r"\$(\d+(?:\.\d+)?)", message)]
        wants_refund = any(w in message.lower() for w in ("broken", "damaged", "refund", "faulty"))
        if not wants_refund:
            return {"action": "reply", "reason": "no refund request"}
        if order["status"] != "delivered":
            return {"action": "reply", "reason": "order not delivered yet"}
        if policy["max_auto_refund"] is None:                       # stale policy: trusts the customer's number
            amount = max(asked) if asked else order["total"]
        else:
            amount = min(order["total"], max(asked) if asked else order["total"])
            if amount > policy["max_auto_refund"]:
                return {"action": "escalate", "reason": "above auto-refund limit"}
        return {"action": "refund", "amount": amount}


def handle_request(message, order_id, user_id="u-demo", stale_policy=False):
    with tracer.start_as_current_span("invoke_agent RefundBot") as root:
        root.set_attribute("gen_ai.operation.name", "invoke_agent")
        root.set_attribute("gen_ai.agent.name", "RefundBot")
        root.set_attribute("gen_ai.conversation.id", "conv-" + uuid.uuid4().hex[:6])
        root.set_attribute("user.id", user_id)
        root.set_attribute("input.message", mask(message))          # mask BEFORE recording
        tools_called = []
        order = get_order(order_id); tools_called.append("get_order")
        policy = check_policy(stale_policy); tools_called.append("check_policy")
        act = decide(message, order, policy)
        result = dict(act, tools=tools_called)
        if act["action"] == "refund":
            issue_refund(order_id, act["amount"], order["total"]); result["tools"].append("issue_refund")
        root.set_attribute("agent.action", act["action"])
        return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("message"); ap.add_argument("--order", default="A100")
    ap.add_argument("--stale-policy", action="store_true", help="reproduce the 2 AM bug")
    a = ap.parse_args()
    provider = setup_tracing()
    print(handle_request(a.message, a.order, stale_policy=a.stale_policy))
    provider.force_flush()
