"""Shared state passed between the agents (LangGraph state schema)."""
from __future__ import annotations

from typing import Any, TypedDict


class OnboardingState(TypedDict, total=False):
    applicant: dict[str, Any]

    # Document Intake Agent
    missing_documents: list[str]
    intake_notes: list[str]

    # Compliance Check Agent (RAG)
    findings: list[dict[str, Any]]  # {rule_id, title, severity, detail, rule_text}

    # Risk Scoring Agent
    risk_score: int
    risk_level: str  # LOW | MEDIUM | HIGH
    risk_factors: list[str]

    # Escalation Agent
    escalation: dict[str, Any]

    # Final outcome
    decision: str  # APPROVED | REJECTED | ESCALATED | PENDING_DOCUMENTS
    rationale: str
    trace: list[str]
