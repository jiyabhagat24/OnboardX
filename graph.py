"""Agent orchestration.

Flow:
    intake --(missing docs)--> finalize (PENDING_DOCUMENTS)
       |
       v
   compliance -> risk --(hard violation)-----> finalize (REJECTED)
                     --(low risk, clean)-----> finalize (APPROVED)
                     --(otherwise)----------> escalation -> finalize (ESCALATED)

Uses LangGraph's StateGraph when installed. If LangGraph is not available, a
tiny runner with the same routing functions executes the identical flow.
"""
from __future__ import annotations

from agents import compliance_agent, escalation_agent, intake_agent, risk_agent
from llm import template_summary
from state import OnboardingState

FLOW_DOT = """digraph G {
  rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="#eef2ff", fontname="Helvetica"];
  intake [label="Document Intake\\nAgent"]; compliance [label="Compliance Check\\nAgent (RAG)"];
  risk [label="Risk Scoring\\nAgent"]; escalation [label="Escalation Agent\\n(n8n -> Slack)"];
  finalize [label="Final Decision", fillcolor="#dcfce7"];
  intake -> compliance [label="docs ok"]; intake -> finalize [label="missing docs"];
  compliance -> risk; risk -> finalize [label="clean / hard fail"]; risk -> escalation [label="uncertain"];
  escalation -> finalize;
}"""


# ---------- routing ----------
def route_after_intake(state: OnboardingState) -> str:
    return "finalize" if state.get("missing_documents") else "compliance"


def route_after_risk(state: OnboardingState) -> str:
    findings = state.get("findings", [])
    if any(f["severity"] == "hard" for f in findings):
        return "finalize"  # auto reject
    if state.get("risk_level") == "LOW" and not findings:
        return "finalize"  # auto approve
    return "escalation"


# ---------- final node ----------
def finalize(state: OnboardingState) -> dict:
    findings = state.get("findings", [])
    if state.get("missing_documents"):
        decision = "PENDING_DOCUMENTS"
        rationale = "Application is incomplete. Missing: " + ", ".join(state["missing_documents"]) + "."
    elif state.get("escalation"):
        decision = "ESCALATED"
        rationale = state.get("rationale", "")
    elif any(f["severity"] == "hard" for f in findings):
        decision = "REJECTED"
        rationale = template_summary(state) + " Automatically rejected due to a hard policy violation."
    else:
        decision = "APPROVED"
        rationale = template_summary(state) + " Automatically approved."
    trace = state.get("trace", []) + [f"Final decision: {decision}"]
    return {"decision": decision, "rationale": rationale, "trace": trace}


# ---------- build ----------
def _build_langgraph():
    from langgraph.graph import END, START, StateGraph

    g = StateGraph(OnboardingState)
    g.add_node("intake", intake_agent)
    g.add_node("compliance", compliance_agent)
    g.add_node("risk", risk_agent)
    g.add_node("escalation", escalation_agent)
    g.add_node("finalize", finalize)
    g.add_edge(START, "intake")
    g.add_conditional_edges("intake", route_after_intake, {"compliance": "compliance", "finalize": "finalize"})
    g.add_edge("compliance", "risk")
    g.add_conditional_edges("risk", route_after_risk, {"escalation": "escalation", "finalize": "finalize"})
    g.add_edge("escalation", "finalize")
    g.add_edge("finalize", END)
    return g.compile()


class _FallbackApp:
    """Same flow without LangGraph (used only if it is not installed)."""

    def invoke(self, state: OnboardingState) -> OnboardingState:
        state = {**state, **intake_agent(state)}
        if route_after_intake(state) == "compliance":
            state = {**state, **compliance_agent(state)}
            state = {**state, **risk_agent(state)}
            if route_after_risk(state) == "escalation":
                state = {**state, **escalation_agent(state)}
        return {**state, **finalize(state)}


def build_app():
    try:
        app = _build_langgraph()
        app.engine = "langgraph"  # type: ignore[attr-defined]
        return app
    except ImportError:
        app = _FallbackApp()
        app.engine = "fallback"  # type: ignore[attr-defined]
        return app


def run_onboarding(applicant: dict) -> OnboardingState:
    app = build_app()
    return app.invoke({"applicant": applicant, "trace": []})
