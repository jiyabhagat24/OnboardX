"""Plain-language presentation layer: turns raw agent output into what the web UI shows."""
from __future__ import annotations

from datetime import date, timedelta

DOC_LABELS = {
    "identity_proof": "ID proof",
    "address_proof": "Address proof",
    "photograph": "Photograph",
    "pan_card": "PAN card",
    "name": "Name",
    "dob": "Date of birth",
    "nationality": "Nationality",
    "country_of_residence": "Country of residence",
}

DECISION_UI = {
    "APPROVED": ("Approved", "All checks passed. The customer can be onboarded automatically, no human needed."),
    "REJECTED": ("Rejected", "A serious policy violation was found, so the application was declined automatically."),
    "ESCALATED": ("Sent to a human reviewer", "The system could not be sure, so it sent a short summary to the compliance team on Slack."),
    "PENDING_DOCUMENTS": ("Waiting for documents", "Some documents are missing. The customer is asked to upload them before any checks continue."),
}

# (icon, title, what to expect) in the same order as samples.get_samples()
SCENARIO_TEXT = [
    ("✅", "Normal customer", "Everything is in order. Expected: Approved."),
    ("📄", "Documents missing", "Customer forgot to upload some documents. Expected: Waiting for documents."),
    ("🏛️", "Political figure", "A city councillor (a 'politically exposed person'). Expected: sent to a human."),
    ("🧒", "Underage customer", "The applicant is 16 years old. Expected: Rejected."),
    ("⚠️", "Messy documents", "Expired ID, mismatched names, old address proof, wrong PAN. Expected: sent to a human."),
    ("🚫", "Blacklisted name", "Name appears on the sanctions list. Expected: Rejected."),
]


def blank_applicant() -> dict:
    today = date.today()
    return {
        "id": "APP-NEW", "name": "", "dob": "2000-01-01", "nationality": "India",
        "country_of_residence": "India", "applicant_type": "individual", "occupation": "",
        "expected_monthly_volume": 50000, "pan": "", "is_pep": False,
        "documents": [
            {"type": "identity_proof", "name_on_doc": "", "expiry": (today + timedelta(days=700)).isoformat()},
            {"type": "address_proof", "name_on_doc": "", "issue_date": (today - timedelta(days=15)).isoformat()},
            {"type": "photograph"},
            {"type": "pan_card", "name_on_doc": ""},
        ],
    }


def pipeline_steps(result: dict) -> list[dict]:
    """The four agents in plain English: title, one-line status, and whether it ran."""
    missing = result.get("missing_documents", [])
    findings = result.get("findings", [])
    ran_compliance = "findings" in result
    ran_risk = "risk_score" in result
    ran_esc = bool(result.get("escalation"))
    return [
        {"title": "Document check", "ran": True,
         "status": f"{len(missing)} item(s) missing" if missing else "All documents present"},
        {"title": "Policy check", "ran": ran_compliance,
         "status": (f"{len(findings)} issue(s) found" if findings else "No issues found") if ran_compliance else "Skipped"},
        {"title": "Risk score", "ran": ran_risk,
         "status": f"{result['risk_score']}/100 ({result['risk_level'].title()})" if ran_risk else "Skipped"},
        {"title": "Human review", "ran": ran_esc,
         "status": "Sent to Slack" if ran_esc else "Not needed"},
    ]


def plain_missing(missing: list[str]) -> list[str]:
    return [DOC_LABELS.get(m, m) for m in missing]


def present(result: dict) -> dict:
    """Everything the web page needs, in plain language."""
    headline, explanation = DECISION_UI[result["decision"]]
    return {
        "decision": result["decision"],
        "headline": headline,
        "explanation": explanation,
        "missing": plain_missing(result.get("missing_documents", [])),
        "risk_score": result.get("risk_score"),
        "risk_level": result.get("risk_level"),
        "findings": [
            {
                "rule_id": f["rule_id"],
                "title": f["title"],
                "severity": f["severity"],
                "tag": "Deal-breaker" if f["severity"] == "hard" else "Needs a closer look",
                "detail": f["detail"],
                "rule_text": f["rule_text"],
            }
            for f in result.get("findings", [])
        ],
        "checked_policy": "findings" in result,
        "steps": pipeline_steps(result),
        "escalation": result.get("escalation"),
        "trace": result.get("trace", []),
        "risk_factors": result.get("risk_factors", []),
    }
