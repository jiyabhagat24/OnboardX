"""Agent 1: Document Intake Agent - are all required documents present?"""
from __future__ import annotations

from state import OnboardingState

REQUIRED_INDIVIDUAL = ["identity_proof", "address_proof", "photograph", "pan_card"]
REQUIRED_BUSINESS = REQUIRED_INDIVIDUAL + ["incorporation_certificate", "gst_registration", "director_identity_proof"]
REQUIRED_FIELDS = ["name", "dob", "nationality", "country_of_residence"]


def intake_agent(state: OnboardingState) -> dict:
    a = state["applicant"]
    submitted = {d["type"] for d in a.get("documents", [])}
    required = REQUIRED_BUSINESS if a.get("applicant_type") == "business" else REQUIRED_INDIVIDUAL
    missing = [d for d in required if d not in submitted]

    notes = []
    missing_fields = [f for f in REQUIRED_FIELDS if not a.get(f)]
    if missing_fields:
        notes.append(f"Missing profile fields: {', '.join(missing_fields)}")
    notes.append(f"Submitted {len(submitted)} of {len(required)} required document types.")
    if missing:
        notes.append("Missing: " + ", ".join(missing))

    trace = state.get("trace", []) + [
        f"Intake Agent: {'incomplete' if missing or missing_fields else 'complete'} ({len(missing)} documents missing)"
    ]
    return {"missing_documents": missing + missing_fields, "intake_notes": notes, "trace": trace}
