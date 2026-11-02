"""Optional LLM layer. Writes the human-readable case summary.

If ANTHROPIC_API_KEY is set and the `anthropic` package is installed, Claude
writes the summary. Otherwise a deterministic template is used, so the demo
always works offline.
"""
from __future__ import annotations

import os

MODEL = os.getenv("ONBOARDX_MODEL", "claude-sonnet-5-5")


def template_summary(state: dict) -> str:
    a = state["applicant"]
    lines = [
        f"Applicant {a.get('name', 'Unknown')} scored {state.get('risk_score', 0)}/100 ({state.get('risk_level', '?')} risk)."
    ]
    findings = state.get("findings", [])
    if findings:
        lines.append("Key issues: " + "; ".join(f"{f['rule_id']} {f['detail']}" for f in findings))
    else:
        lines.append("No compliance issues were found.")
    return " ".join(lines)


def case_summary(state: dict) -> tuple[str, str]:
    """Returns (summary, source) where source is 'claude' or 'template'."""
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            import anthropic

            prompt = (
                "Write a 3 sentence summary for a human KYC reviewer. Be factual, cite rule IDs, "
                "and end with a recommended next step.\n\n"
                f"Applicant: {state['applicant'].get('name')}\n"
                f"Risk: {state.get('risk_score')}/100 {state.get('risk_level')}\n"
                f"Findings: {state.get('findings')}\n"
            )
            msg = anthropic.Anthropic().messages.create(
                model=MODEL, max_tokens=300, messages=[{"role": "user", "content": prompt}]
            )
            return msg.content[0].text.strip(), "claude"
        except Exception:
            pass
    return template_summary(state), "template"
