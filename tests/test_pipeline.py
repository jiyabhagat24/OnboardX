import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

from graph import run_onboarding
from samples import get_samples

EXPECTED = {
    "1. Clean applicant (auto approve)": "APPROVED",
    "2. Missing documents (pending)": "PENDING_DOCUMENTS",
    "3. Politically exposed person (escalate)": "ESCALATED",
    "4. Minor applicant (auto reject)": "REJECTED",
    "5. Name mismatch + expired ID + old address (escalate)": "ESCALATED",
    "6. Sanctioned name (auto reject)": "REJECTED",
}


@pytest.mark.parametrize("label,expected", EXPECTED.items())
def test_sample_decisions(label, expected):
    result = run_onboarding(get_samples()[label])
    assert result["decision"] == expected


def test_findings_cite_rules():
    r = run_onboarding(get_samples()["3. Politically exposed person (escalate)"])
    assert any(f["rule_id"] == "KYC-007" for f in r["findings"])


def test_messy_case_hits_multiple_rules():
    r = run_onboarding(get_samples()["5. Name mismatch + expired ID + old address (escalate)"])
    ids = {f["rule_id"] for f in r["findings"]}
    assert {"KYC-002", "KYC-003", "KYC-004", "KYC-005", "KYC-010"} <= ids


def test_escalation_payload_created():
    r = run_onboarding(get_samples()["3. Politically exposed person (escalate)"])
    assert r["escalation"]["case_id"] == "APP-1003"
