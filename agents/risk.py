"""Agent 3: Risk Scoring Agent - turns findings and profile into a 0-100 score."""
from __future__ import annotations

import json
from pathlib import Path

from state import OnboardingState

WATCHLISTS = json.loads((Path(__file__).parent.parent / "data" / "watchlists.json").read_text())

# points added per rule when it appears in findings
RULE_POINTS = {
    "KYC-001": 100,
    "KYC-006": 100,
    "KYC-007": 35,
    "KYC-008": 30,
    "KYC-002": 15,
    "KYC-003": 20,
    "KYC-004": 10,
    "KYC-005": 10,
    "KYC-010": 20,
}


def risk_agent(state: OnboardingState) -> dict:
    a = state["applicant"]
    score = 0
    factors: list[str] = []

    for f in state.get("findings", []):
        pts = RULE_POINTS.get(f["rule_id"], 10)
        score += pts
        factors.append(f"+{pts}  {f['rule_id']} {f['title']}: {f['detail']}")

    if a.get("occupation", "").lower() in WATCHLISTS["cash_intensive_occupations"]:
        score += 15
        factors.append(f"+15  Cash intensive occupation ({a['occupation']})")

    if a.get("applicant_type") == "business":
        score += 5
        factors.append("+5   Business account (higher baseline risk)")

    score = min(score, 100)
    level = "HIGH" if score >= 60 else "MEDIUM" if score >= 20 else "LOW"
    trace = state.get("trace", []) + [f"Risk Agent: score {score}/100 -> {level}"]
    return {"risk_score": score, "risk_level": level, "risk_factors": factors, "trace": trace}
