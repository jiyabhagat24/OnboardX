"""Agent 2: Compliance Check Agent - RAG grounded.

For every check, the agent first RETRIEVES the relevant policy clause from the
ChromaDB knowledge base, then applies it to the applicant. Each finding cites
the retrieved rule ID and text, so every decision is traceable to the policy.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from difflib import SequenceMatcher
from pathlib import Path

from knowledge_base import get_kb
from state import OnboardingState

WATCHLISTS = json.loads((Path(__file__).parent.parent / "data" / "watchlists.json").read_text())
PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")


def _d(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def _norm(name: str) -> str:
    return re.sub(r"[^a-z ]", "", name.lower()).strip()


def _similar(a: str, b: str) -> float:
    return SequenceMatcher(None, _norm(a), _norm(b)).ratio()


def compliance_agent(state: OnboardingState) -> dict:
    a = state["applicant"]
    kb = get_kb()
    today = date.fromisoformat(a["application_date"]) if a.get("application_date") else date.today()
    findings: list[dict] = []

    def flag(query: str, detail: str) -> None:
        rule = kb.retrieve(query, k=1)[0]  # <-- RAG retrieval step
        findings.append(
            {
                "rule_id": rule.rule_id,
                "title": rule.title,
                "severity": rule.severity,
                "detail": detail,
                "rule_text": rule.text,
            }
        )

    docs = a.get("documents", [])

    # Age
    if a.get("dob"):
        dob = _d(a["dob"])
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        if age < 18:
            flag("minimum age of applicant must be 18 years", f"Applicant is {age} years old.")

    # ID validity
    for d in docs:
        if d["type"] == "identity_proof" and d.get("expiry") and _d(d["expiry"]) < today:
            flag("identity document must not be expired", f"Identity proof expired on {d['expiry']}.")

    # Name consistency
    names = [a.get("name", "")] + [d["name_on_doc"] for d in docs if d.get("name_on_doc")]
    worst = min((_similar(names[0], n) for n in names[1:]), default=1.0)
    if worst < 0.85:
        flag("name must match across all documents similarity", f"Lowest name similarity is {worst:.0%}.")

    # PAN format
    pan = a.get("pan", "")
    if pan and not PAN_RE.match(pan):
        flag("PAN permanent account number format letters digits", f"PAN '{pan}' is not in AAAAA9999A format.")

    # Address proof recency
    for d in docs:
        if d["type"] == "address_proof" and d.get("issue_date"):
            age_days = (today - _d(d["issue_date"])).days
            if age_days > 90:
                flag("address proof must be dated within last 90 days", f"Address proof is {age_days} days old.")

    # Sanctions
    if any(_similar(a.get("name", ""), s) >= 0.9 for s in WATCHLISTS["sanctions"]):
        flag("sanctions watchlist screening match reject", "Applicant name matches the sanctions watchlist.")

    # PEP
    if a.get("is_pep"):
        flag("politically exposed persons enhanced due diligence", "Applicant is a politically exposed person.")

    # High risk jurisdiction
    hr = {c.lower() for c in WATCHLISTS["high_risk_countries"]}
    if a.get("nationality", "").lower() in hr or a.get("country_of_residence", "").lower() in hr:
        flag("high risk jurisdictions nationals residents enhanced due diligence", "Linked to a high risk jurisdiction.")

    # Transaction volume
    if a.get("applicant_type") != "business" and a.get("expected_monthly_volume", 0) > 1_000_000:
        flag("expected monthly transaction volume source of funds", f"Expected volume INR {a['expected_monthly_volume']:,}/month.")

    trace = state.get("trace", []) + [
        f"Compliance Agent: {len(findings)} finding(s) from {len(kb.rules)} rules (retrieval: {kb.backend})"
    ]
    return {"findings": findings, "trace": trace}
