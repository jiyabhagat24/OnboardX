"""Agent 4: Escalation Agent.

Builds a summarized case and hands it to an n8n workflow, which posts it to a
human reviewer on Slack. Set N8N_WEBHOOK_URL to your n8n webhook to go live.
Without it, the payload is written to outbox/escalations.jsonl (dry-run mode)
so the demo works with no external services.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import requests

from llm import case_summary
from state import OnboardingState

OUTBOX = Path(__file__).parent.parent / "outbox" / "escalations.jsonl"


def escalation_agent(state: OnboardingState) -> dict:
    a = state["applicant"]
    summary, source = case_summary(state)
    payload = {
        "case_id": a.get("id", "N/A"),
        "applicant_name": a.get("name"),
        "risk_score": state.get("risk_score"),
        "risk_level": state.get("risk_level"),
        "summary": summary,
        "summary_source": source,
        "findings": [{"rule_id": f["rule_id"], "detail": f["detail"]} for f in state.get("findings", [])],
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }

    url = os.getenv("N8N_WEBHOOK_URL")
    if url:
        try:
            r = requests.post(url, json=payload, timeout=10)
            r.raise_for_status()
            mode = "n8n webhook -> Slack"
        except Exception as e:  # keep the pipeline alive if n8n is down
            mode = f"n8n failed ({e.__class__.__name__}), saved to outbox"
            _write_outbox(payload)
    else:
        mode = "dry run (saved to outbox/escalations.jsonl)"
        _write_outbox(payload)

    payload["delivery"] = mode
    trace = state.get("trace", []) + [f"Escalation Agent: case sent via {mode}"]
    return {"escalation": payload, "rationale": summary, "trace": trace}


def _write_outbox(payload: dict) -> None:
    OUTBOX.parent.mkdir(exist_ok=True)
    with OUTBOX.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload) + "\n")
