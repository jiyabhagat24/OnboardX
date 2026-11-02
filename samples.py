"""Demo applicants. Dates are generated relative to today so the demo never goes stale."""
from __future__ import annotations

from datetime import date, timedelta

TODAY = date.today()


def _iso(days_from_today: int) -> str:
    return (TODAY + timedelta(days=days_from_today)).isoformat()


def _core_docs(name: str, id_expiry_days: int = 900, address_age_days: int = 20, name_on_address: str | None = None):
    return [
        {"type": "identity_proof", "name_on_doc": name, "expiry": _iso(id_expiry_days)},
        {"type": "address_proof", "name_on_doc": name_on_address or name, "issue_date": _iso(-address_age_days)},
        {"type": "photograph"},
        {"type": "pan_card", "name_on_doc": name},
    ]


def get_samples() -> dict[str, dict]:
    return {
        "1. Clean applicant (auto approve)": {
            "id": "APP-1001", "name": "Aarav Mehta", "dob": "1998-04-12", "nationality": "India",
            "country_of_residence": "India", "applicant_type": "individual", "occupation": "software engineer",
            "expected_monthly_volume": 80000, "pan": "ABCPM1234K", "is_pep": False,
            "documents": _core_docs("Aarav Mehta"),
        },
        "2. Missing documents (pending)": {
            "id": "APP-1002", "name": "Sneha Kulkarni", "dob": "1995-09-30", "nationality": "India",
            "country_of_residence": "India", "applicant_type": "individual", "occupation": "teacher",
            "expected_monthly_volume": 50000, "pan": "KLMPK5678Z", "is_pep": False,
            "documents": [{"type": "identity_proof", "name_on_doc": "Sneha Kulkarni", "expiry": _iso(500)}],
        },
        "3. Politically exposed person (escalate)": {
            "id": "APP-1003", "name": "Rohit Deshpande", "dob": "1975-01-18", "nationality": "India",
            "country_of_residence": "India", "applicant_type": "individual", "occupation": "city councillor",
            "expected_monthly_volume": 400000, "pan": "DEFRD4321P", "is_pep": True,
            "documents": _core_docs("Rohit Deshpande"),
        },
        "4. Minor applicant (auto reject)": {
            "id": "APP-1004", "name": "Kabir Shah", "dob": _iso(-365 * 16), "nationality": "India",
            "country_of_residence": "India", "applicant_type": "individual", "occupation": "student",
            "expected_monthly_volume": 5000, "pan": "GHIKS9876L", "is_pep": False,
            "documents": _core_docs("Kabir Shah"),
        },
        "5. Name mismatch + expired ID + old address (escalate)": {
            "id": "APP-1005", "name": "Priya Nair", "dob": "1990-06-05", "nationality": "India",
            "country_of_residence": "India", "applicant_type": "individual", "occupation": "jeweller",
            "expected_monthly_volume": 1500000, "pan": "PQRN12345", "is_pep": False,
            "documents": _core_docs("Priya Nair", id_expiry_days=-40, address_age_days=150, name_on_address="Pria N. Menon"),
        },
        "6. Sanctioned name (auto reject)": {
            "id": "APP-1006", "name": "Viktor Draven", "dob": "1980-02-02", "nationality": "Russia",
            "country_of_residence": "UAE", "applicant_type": "individual", "occupation": "consultant",
            "expected_monthly_volume": 200000, "pan": "STUDV1111V", "is_pep": False,
            "documents": _core_docs("Viktor Draven"),
        },
    }
