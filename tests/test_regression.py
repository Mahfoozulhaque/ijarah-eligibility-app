
from pathlib import Path
import sys
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import eligibility_engine as engine


RULES = pd.read_csv(
    PROJECT_ROOT / "rules" / "master_verified_rules.csv"
)


TEST_CASES = {
    "BOP_ELIGIBLE": (
        {
            "source_id": "BOP_001",
            "product": "Auto Financing",
            "customer_type": "Salaried - Permanent",
            "dbr_percent": 30,
            "job_experience_years": 3,
            "monthly_income_pkr": 75000,
        },
        "ELIGIBLE"
    ),

    "BOP_DBR_FAIL": (
        {
            "source_id": "BOP_001",
            "product": "Auto Financing",
            "customer_type": "Salaried - Permanent",
            "dbr_percent": 48,
            "job_experience_years": 3,
            "monthly_income_pkr": 75000,
        },
        "NOT_ELIGIBLE"
    ),

    "BOP_MISSING": (
        {
            "source_id": "BOP_001",
            "product": "Auto Financing",
            "customer_type": "Salaried - Permanent",
            "dbr_percent": 30,
            "job_experience_years": None,
            "monthly_income_pkr": 75000,
        },
        "MORE_INFORMATION_REQUIRED"
    ),

    "ALBARAKA_ELIGIBLE": (
        {
            "source_id": "ALBARAKA_001",
            "product": "Auto Finance",
            "customer_type": "Salaried",
            "total_employment_months": 36,
            "current_employer_months": 12,
            "monthly_income_pkr": 40000,
            "age_years": 30,
            "age_at_maturity_years": 35,
            "dbr_percent": 35,
            "requested_tenure_months": 36,
        },
        "ELIGIBLE"
    ),

    "SINDH_ELIGIBLE": (
        {
            "source_id": "SINDH_001",
            "product": "Saadat Ijarah",
            "customer_type": "all",
            "requested_tenure_months": 60,
            "security_deposit_percent": 15,
        },
        "ELIGIBLE"
    ),

    "SBP_ELIGIBLE": (
        {
            "source_id": "SBP_001",
            "product": "Auto Financing",
            "customer_type": "all",
            "requested_tenure_months": 60,
            "down_payment_percent": 20,
        },
        "ELIGIBLE"
    ),
}


def test_master_rule_integrity():

    assert len(RULES) == 49
    assert RULES["rule_id"].nunique() == 49

    assert set(RULES["source_id"].unique()) == {
        "ALBARAKA_001",
        "BOP_001",
        "SBP_001",
        "SINDH_001",
    }


def test_verified_application_cases():

    for name, (applicant, expected) in TEST_CASES.items():

        response = engine.process_eligibility_application(
            applicant,
            RULES
        )

        actual = response["decision"]

        assert actual == expected, (
            f"{name}: expected {expected}, got {actual}"
        )
