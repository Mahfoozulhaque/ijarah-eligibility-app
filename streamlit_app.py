
from pathlib import Path
import sys

import pandas as pd
import streamlit as st


# ------------------------------------------------------------
# PATHS / ENGINE
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import eligibility_engine as engine


RULES_FILE = (
    PROJECT_ROOT
    / "rules"
    / "master_verified_rules.csv"
)

CATALOG_FILE = (
    PROJECT_ROOT
    / "metadata"
    / "source_catalog.csv"
)


# ------------------------------------------------------------
# DISPLAY METADATA
# ------------------------------------------------------------

FIELD_LABELS = {
    "age_years": "Applicant Age (Years)",
    "age_at_maturity_years": "Age at Financing Maturity (Years)",
    "dbr_percent": "Debt Burden Ratio (%)",
    "current_employer_months": "Current Employer Tenure (Months)",
    "total_employment_months": "Total Employment (Months)",
    "monthly_income_pkr": "Monthly Income (PKR)",
    "requested_tenure_months": "Requested Financing Tenure (Months)",
    "job_experience_years": "Job Experience (Years)",
    "business_experience_years": "Business Experience (Years)",
    "security_deposit_percent": "Security Deposit (%)",
    "down_payment_percent": "Down Payment (%)",
    "vehicle_age_years": "Vehicle Age (Years)",
    "vehicle_age_at_maturity_years":
        "Vehicle Age at Financing Maturity (Years)",
}

FIELD_LIMITS = {
    "age_years": (0, 120),
    "age_at_maturity_years": (0, 120),
    "dbr_percent": (0, 100),
    "security_deposit_percent": (0, 100),
    "down_payment_percent": (0, 100),
    "monthly_income_pkr": (0, None),
    "total_employment_months": (0, None),
    "current_employer_months": (0, None),
    "requested_tenure_months": (0, None),
    "job_experience_years": (0, 100),
    "business_experience_years": (0, 100),
    "vehicle_age_years": (0, 100),
    "vehicle_age_at_maturity_years": (0, 100),
}


# ------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------

@st.cache_data
def load_data():
    return (
        pd.read_csv(RULES_FILE),
        pd.read_csv(CATALOG_FILE)
    )


rules, catalog = load_data()


# ------------------------------------------------------------
# HELPERS
# ------------------------------------------------------------

def clean_options(series):
    return sorted(
        series.dropna()
        .astype(str)
        .loc[lambda s: s.str.strip() != ""]
        .unique()
        .tolist()
    )


def parse_value(field, raw):
    raw = raw.strip()

    if raw == "":
        return None

    try:
        value = float(raw)
    except ValueError:
        raise ValueError(
            f"{FIELD_LABELS.get(field, field)} must be numeric."
        )

    minimum, maximum = FIELD_LIMITS.get(
        field,
        (None, None)
    )

    if minimum is not None and value < minimum:
        raise ValueError(
            f"{FIELD_LABELS.get(field, field)} "
            f"cannot be below {minimum}."
        )

    if maximum is not None and value > maximum:
        raise ValueError(
            f"{FIELD_LABELS.get(field, field)} "
            f"cannot exceed {maximum}."
        )

    return value


def required_fields(selected_rules):
    return sorted(
        selected_rules["field"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )


# ------------------------------------------------------------
# PAGE
# ------------------------------------------------------------

st.set_page_config(
    page_title="Ijarah / Auto Finance Eligibility Checker",
    page_icon="🚗",
    layout="centered",
)

st.title("Ijarah / Auto Finance Eligibility Checker")

st.caption(
    "Rule-based assessment using verified eligibility criteria "
    "contained in the project source set."
)


# ------------------------------------------------------------
# SOURCE
# ------------------------------------------------------------

available_catalog = catalog.copy()

source_labels = dict(
    zip(
        available_catalog["label"],
        available_catalog["source_id"]
    )
)

selected_label = st.selectbox(
    "Bank / Source",
    list(source_labels.keys())
)

source_id = source_labels[selected_label]

source_record = available_catalog[
    available_catalog["source_id"] == source_id
].iloc[0]

raw_eligibility = source_record["eligibility_available"]

if isinstance(raw_eligibility, str):
    eligibility_available = (
        raw_eligibility.strip().lower() == "true"
    )
else:
    eligibility_available = bool(raw_eligibility)


# ------------------------------------------------------------
# NON-EXECUTABLE SOURCE
# ------------------------------------------------------------

if not eligibility_available:

    st.info(
        source_record.get(
            "assessment",
            "Eligibility assessment is unavailable for this source."
        )
    )

    st.warning(
        "Eligibility checking is disabled because no executable "
        "verified applicant thresholds are available for this source."
    )

    st.stop()


# ------------------------------------------------------------
# ROUTING
# ------------------------------------------------------------

source_rules = rules[
    rules["source_id"] == source_id
].copy()

products = clean_options(
    source_rules["product"]
)

product = st.selectbox(
    "Product",
    products
)

product_rules = source_rules[
    source_rules["product"].astype(str) == product
].copy()

customer_types = clean_options(
    product_rules["customer_type"]
)

customer_type = st.selectbox(
    "Customer Type",
    customer_types
)

selected_rules = engine.applicable_rules(
    rules,
    source_id=source_id,
    product=product,
    customer_type=customer_type
)

# Get canonical applicant input fields from the frozen engine
requirements_df = engine.get_input_requirements(
    rules,
    source_id=source_id,
    product=product,
    customer_type=customer_type
)

fields = (
    requirements_df["applicant_field"]
    .drop_duplicates()
    .tolist()
)


# ------------------------------------------------------------
# APPLICATION FORM
# ------------------------------------------------------------

st.divider()
st.subheader("Applicant Information")

with st.form("eligibility_form"):

    raw_values = {}

    for field in fields:

        label = FIELD_LABELS.get(
            field,
            field.replace("_", " ").title()
        )

        raw_values[field] = st.text_input(
            label,
            value="",
            placeholder="Enter value"
        )

    submitted = st.form_submit_button(
        "Check Eligibility",
        type="primary"
    )


# ------------------------------------------------------------
# ASSESSMENT
# ------------------------------------------------------------

if submitted:

    applicant = {
        "source_id": source_id,
        "product": product,
        "customer_type": customer_type,
    }

    validation_errors = []

    for field, raw in raw_values.items():

        try:
            applicant[field] = parse_value(
                field,
                raw
            )

        except ValueError as exc:
            validation_errors.append(str(exc))

    if validation_errors:

        st.error(
            "Please correct the applicant information."
        )

        for error in validation_errors:
            st.write("•", error)

        st.stop()

    response = engine.process_eligibility_application(
        applicant,
        rules
    )

    decision = response["decision"]

    st.divider()
    st.subheader("Eligibility Assessment")

    if decision == "ELIGIBLE":
        st.success("✓ Eligible")
        st.write(response["message"])

    elif decision == "NOT_ELIGIBLE":
        st.error("✗ Not Eligible")
        st.write(response["message"])

    elif decision == "MORE_INFORMATION_REQUIRED":
        st.warning("Additional Information Required")
        st.write(response["message"])

    else:
        st.info("Assessment Unavailable")
        st.write(response["message"])

    missing_fields = response.get(
        "missing_fields",
        []
    )

    if missing_fields:

        st.markdown("**Missing information**")

        for field in missing_fields:
            st.write(
                "•",
                FIELD_LABELS.get(field, field)
            )

    failed_rules = response.get(
        "failed_rules",
        []
    )

    if failed_rules:

        st.markdown("**Failed eligibility rules**")

        failed_df = pd.DataFrame(
            failed_rules
        )

        display_columns = [
            column
            for column in [
                "rule_id",
                "applicant_field",
                "applicant_value",
                "operator",
                "rule_value",
                "unit",
                "source_id",
                "page",
            ]
            if column in failed_df.columns
        ]

        st.dataframe(
            failed_df[display_columns],
            use_container_width=True,
            hide_index=True
        )

    st.caption(
        f"Rules evaluated: "
        f"{response.get('rules_evaluated', 0)}"
    )

    st.info(
        "This tool provides a rule-based eligibility assessment "
        "using verified criteria available in the project sources. "
        "It does not constitute financing approval. Final approval "
        "remains subject to the relevant bank's verification, "
        "documentation, credit assessment and applicable policies."
    )
