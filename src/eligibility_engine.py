
import pandas as pd

FIELD_MAP = {'minimum_age': 'age_years', 'minimum_application_age': 'age_years', 'maximum_age': 'age_years', 'maximum_application_age': 'age_years', 'maximum_age_at_maturity': 'age_at_maturity_years', 'minimum_monthly_income': 'monthly_income_pkr', 'minimum_gross_monthly_income': 'monthly_income_pkr', 'minimum_monthly_pension': 'monthly_pension_pkr', 'minimum_monthly_other_income': 'monthly_other_income_pkr', 'minimum_total_employment': 'total_employment_months', 'minimum_current_employer_tenure': 'current_employer_months', 'minimum_job_experience': 'job_experience_years', 'minimum_business_experience': 'business_experience_years', 'minimum_business_tenure': 'business_experience_years', 'minimum_agriculture_experience': 'agriculture_experience_years', 'minimum_tenure_months': 'requested_tenure_months', 'maximum_tenure_months': 'requested_tenure_months', 'allowed_tenure_months': 'requested_tenure_months', 'minimum_security_deposit': 'security_deposit_percent', 'minimum_down_payment': 'down_payment_percent', 'maximum_dbr': 'dbr_percent', 'maximum_vehicle_age_at_financing': 'vehicle_age_years', 'maximum_vehicle_age_at_maturity': 'vehicle_age_at_maturity_years', 'maximum_residual_value': 'residual_value_percent', 'existing_salaried_branch_banking_relationship': 'existing_salaried_branch_banking_relationship', 'existing_sep_seb_branch_banking_relationship': 'existing_sep_seb_branch_banking_relationship', 'mature_or_xsell_customer': 'mature_or_xsell_customer'}

def get_applicant_field(rule_field):
    return FIELD_MAP.get(rule_field, rule_field)


def normalize_boolean(value):

    if isinstance(value, bool):
        return value

    if isinstance(value, str):

        v = value.strip().lower()

        if v in {"yes", "true", "y", "1"}:
            return True

        if v in {"no", "false", "n", "0"}:
            return False

    return None


def evaluate_rule(applicant_value, operator, rule_value):

    # Missing
    if applicant_value is None:
        return "NOT_PROVIDED"

    try:
        if pd.isna(applicant_value):
            return "NOT_PROVIDED"
    except (TypeError, ValueError):
        pass

    operator = str(operator).strip()

    # --------------------------------------------------------
    # Equality / inequality
    # --------------------------------------------------------
    if operator in {"=", "==", "!="}:

        applicant_bool = normalize_boolean(applicant_value)
        rule_bool = normalize_boolean(rule_value)

        if applicant_bool is not None and rule_bool is not None:
            equal = applicant_bool == rule_bool

        else:

            try:
                equal = float(applicant_value) == float(rule_value)

            except (TypeError, ValueError):

                equal = (
                    str(applicant_value).strip().lower()
                    ==
                    str(rule_value).strip().lower()
                )

        if operator == "!=":
            return "PASS" if not equal else "FAIL"

        return "PASS" if equal else "FAIL"

    # --------------------------------------------------------
    # Numeric comparisons
    # --------------------------------------------------------
    if operator in {">=", "<=", ">", "<"}:

        try:
            a = float(applicant_value)
            r = float(rule_value)

        except (TypeError, ValueError):
            return "FAIL"

        if operator == ">=":
            passed = a >= r

        elif operator == "<=":
            passed = a <= r

        elif operator == ">":
            passed = a > r

        else:
            passed = a < r

        return "PASS" if passed else "FAIL"

    # --------------------------------------------------------
    # Membership
    # --------------------------------------------------------
    if operator == "in":

        if isinstance(rule_value, (list, tuple, set)):
            allowed = list(rule_value)

        else:
            allowed = [
                x.strip()
                for x in str(rule_value).split(",")
            ]

        # Numeric membership
        try:

            applicant_num = float(applicant_value)
            allowed_num = [float(x) for x in allowed]

            return (
                "PASS"
                if applicant_num in allowed_num
                else "FAIL"
            )

        except (TypeError, ValueError):
            pass

        # String membership
        applicant_str = str(applicant_value).strip().lower()

        allowed_str = [
            str(x).strip().lower()
            for x in allowed
        ]

        return (
            "PASS"
            if applicant_str in allowed_str
            else "FAIL"
        )

    return "UNSUPPORTED_OPERATOR"


def normalize_value_for_rule(
    applicant_value,
    applicant_field,
    rule_value,
    rule_unit
):

    if applicant_value is None:
        return None

    try:
        value = float(applicant_value)
    except (TypeError, ValueError):
        return applicant_value

    unit = str(rule_unit).strip().lower()
    field = str(applicant_field).strip().lower()

    # months -> years
    if field.endswith("_months") and unit in {
        "year",
        "years"
    }:
        return value / 12.0

    # years -> months
    if field.endswith("_years") and unit in {
        "month",
        "months"
    }:
        return value * 12.0

    return value


def rule_is_applicable(rule, applicant):

    rule_id = str(rule["rule_id"])

    # --------------------------------------------------------
    # Al Baraka DBR:
    # Income <= 50,000 -> DBR <= 40%
    # --------------------------------------------------------
    if rule_id == "AB_DBR_001":

        income = applicant.get("monthly_income_pkr")

        if income is None:
            return None

        return float(income) <= 50000

    # --------------------------------------------------------
    # Al Baraka DBR:
    # Income >= 50,001 -> DBR <= 50%
    # --------------------------------------------------------
    if rule_id == "AB_DBR_002":

        income = applicant.get("monthly_income_pkr")

        if income is None:
            return None

        return float(income) >= 50001

    return True


def applicable_rules(
    rules_df,
    source_id,
    product=None,
    customer_type=None
):

    selected = rules_df[
        rules_df["source_id"] == source_id
    ].copy()

    if product is not None:

        selected = selected[
            selected["product"]
            .astype(str)
            .str.lower()
            .isin([
                str(product).lower(),
                "all"
            ])
        ]

    if customer_type is not None:

        selected = selected[
            selected["customer_type"]
            .astype(str)
            .str.lower()
            .isin([
                str(customer_type).lower(),
                "all"
            ])
        ]

    return selected


def evaluate_applicant(applicant, rules_df):

    source_id = applicant.get("source_id")
    product = applicant.get("product")
    customer_type = applicant.get("customer_type")

    selected = applicable_rules(
        rules_df,
        source_id=source_id,
        product=product,
        customer_type=customer_type
    )

    results = []

    for _, rule in selected.iterrows():

        applicability = rule_is_applicable(
            rule,
            applicant
        )

        rule_field = rule["field"]
        applicant_field = get_applicant_field(
            rule_field
        )

        # ----------------------------------------------------
        # Missing information needed for applicability
        # ----------------------------------------------------
        if applicability is None:

            results.append({
                "rule_id": rule["rule_id"],
                "category": rule["category"],
                "rule_field": rule_field,
                "applicant_field": applicant_field,
                "applicant_value": None,
                "normalized_value": None,
                "operator": rule["operator"],
                "rule_value": rule["value"],
                "unit": rule["unit"],
                "result": "NOT_PROVIDED",
                "source_id": rule["source_id"],
                "page": rule["page"]
            })

            continue

        # ----------------------------------------------------
        # Conditional rule not applicable
        # ----------------------------------------------------
        if applicability is False:

            results.append({
                "rule_id": rule["rule_id"],
                "category": rule["category"],
                "rule_field": rule_field,
                "applicant_field": applicant_field,
                "applicant_value": None,
                "normalized_value": None,
                "operator": rule["operator"],
                "rule_value": rule["value"],
                "unit": rule["unit"],
                "result": "NOT_APPLICABLE",
                "source_id": rule["source_id"],
                "page": rule["page"]
            })

            continue

        # ----------------------------------------------------
        # Conditional DBR fields
        # ----------------------------------------------------
        if rule["rule_id"] in {
            "AB_DBR_001",
            "AB_DBR_002"
        }:
            applicant_field = "dbr_percent"

        applicant_value = applicant.get(
            applicant_field
        )

        # ----------------------------------------------------
        # Unit normalization
        # ----------------------------------------------------
        if applicant_value is not None:

            try:

                if pd.isna(applicant_value):
                    normalized_value = applicant_value

                else:
                    normalized_value = normalize_value_for_rule(
                        applicant_value=applicant_value,
                        applicant_field=applicant_field,
                        rule_value=rule["value"],
                        rule_unit=rule["unit"]
                    )

            except (TypeError, ValueError):
                normalized_value = applicant_value

        else:
            normalized_value = None

        # ----------------------------------------------------
        # Evaluate
        # ----------------------------------------------------
        result = evaluate_rule(
            normalized_value,
            rule["operator"],
            rule["value"]
        )

        results.append({
            "rule_id": rule["rule_id"],
            "category": rule["category"],
            "rule_field": rule_field,
            "applicant_field": applicant_field,
            "applicant_value": applicant_value,
            "normalized_value": normalized_value,
            "operator": rule["operator"],
            "rule_value": rule["value"],
            "unit": rule["unit"],
            "result": result,
            "source_id": rule["source_id"],
            "page": rule["page"]
        })

    result_df = pd.DataFrame(results)

    # --------------------------------------------------------
    # Overall decision
    # --------------------------------------------------------

    if result_df.empty:
        decision = "NO_APPLICABLE_RULES"

    elif (result_df["result"] == "FAIL").any():
        decision = "NOT_ELIGIBLE"

    elif (
        result_df["result"]
        .isin([
            "ERROR",
            "UNSUPPORTED_OPERATOR"
        ])
        .any()
    ):
        decision = "REVIEW_REQUIRED"

    elif (
        result_df["result"] == "NOT_PROVIDED"
    ).any():
        decision = "MORE_INFORMATION_REQUIRED"

    else:

        effective = result_df[
            result_df["result"]
            != "NOT_APPLICABLE"
        ]

        if (
            not effective.empty
            and
            (effective["result"] == "PASS").all()
        ):
            decision = "ELIGIBLE"

        else:
            decision = "REVIEW_REQUIRED"

    return decision, result_df


def get_input_requirements(
    rules_df,
    source_id,
    product,
    customer_type
):
    selected = applicable_rules(
        rules_df,
        source_id=source_id,
        product=product,
        customer_type=customer_type
    )

    requirements = []

    for _, rule in selected.iterrows():

        rule_field = rule["field"]
        applicant_field = get_applicant_field(rule_field)

        # Conditional Al Baraka DBR rules
        if rule["rule_id"] in {
            "AB_DBR_001",
            "AB_DBR_002"
        }:
            applicant_field = "dbr_percent"

        requirements.append({
            "applicant_field": applicant_field,
            "category": rule["category"],
            "rule_id": rule["rule_id"],
            "operator": rule["operator"],
            "rule_value": rule["value"],
            "unit": rule["unit"],
            "source_id": rule["source_id"],
            "page": rule["page"]
        })

    requirements_df = pd.DataFrame(requirements)

    if requirements_df.empty:
        return requirements_df

    return requirements_df.sort_values(
        ["category", "applicant_field", "rule_id"]
    ).reset_index(drop=True)


def validate_applicant_inputs(applicant, rules_df):

    # --------------------------------------------------------
    # Required routing fields
    # --------------------------------------------------------
    routing_fields = [
        "source_id",
        "product",
        "customer_type"
    ]

    missing_routing = [
        field
        for field in routing_fields
        if applicant.get(field) is None
    ]

    if missing_routing:
        return {
            "status": "INVALID_APPLICATION",
            "missing_fields": missing_routing,
            "required_fields": [],
            "rules_selected": 0
        }

    # --------------------------------------------------------
    # Determine rule-driven requirements
    # --------------------------------------------------------
    req = get_input_requirements(
        rules_df,
        source_id=applicant["source_id"],
        product=applicant["product"],
        customer_type=applicant["customer_type"]
    )

    if req.empty:
        return {
            "status": "NO_APPLICABLE_RULES",
            "missing_fields": [],
            "required_fields": [],
            "rules_selected": 0
        }

    required_fields = (
        req["applicant_field"]
        .drop_duplicates()
        .tolist()
    )

    # --------------------------------------------------------
    # Detect missing values
    # --------------------------------------------------------
    missing_fields = []

    for field in required_fields:

        value = applicant.get(field)

        if value is None:
            missing_fields.append(field)
            continue

        try:
            if pd.isna(value):
                missing_fields.append(field)
        except (TypeError, ValueError):
            pass

    status = (
        "READY_FOR_EVALUATION"
        if not missing_fields
        else "MORE_INFORMATION_REQUIRED"
    )

    return {
        "status": status,
        "missing_fields": missing_fields,
        "required_fields": required_fields,
        "rules_selected": len(req)
    }


def process_eligibility_application(applicant, rules_df):

    # --------------------------------------------------------
    # 1. Validate input
    # --------------------------------------------------------
    validation = validate_applicant_inputs(
        applicant,
        rules_df
    )

    # Routing information missing
    if validation["status"] == "INVALID_APPLICATION":
        return {
            "status": "INVALID_APPLICATION",
            "decision": None,
            "message": "Required application routing information is missing.",
            "missing_fields": validation["missing_fields"],
            "rules_evaluated": 0,
            "failed_rules": [],
            "results": None
        }

    # No rules for selected combination
    if validation["status"] == "NO_APPLICABLE_RULES":
        return {
            "status": "NO_APPLICABLE_RULES",
            "decision": None,
            "message": "No verified eligibility rules exist for this selection.",
            "missing_fields": [],
            "rules_evaluated": 0,
            "failed_rules": [],
            "results": None
        }

    # Required applicant information missing
    if validation["status"] == "MORE_INFORMATION_REQUIRED":
        return {
            "status": "MORE_INFORMATION_REQUIRED",
            "decision": "MORE_INFORMATION_REQUIRED",
            "message": "Additional applicant information is required.",
            "missing_fields": validation["missing_fields"],
            "rules_evaluated": validation["rules_selected"],
            "failed_rules": [],
            "results": None
        }

    # --------------------------------------------------------
    # 2. Run frozen V5 engine
    # --------------------------------------------------------
    decision, result_df = evaluate_applicant(
        applicant,
        rules_df
    )

    # --------------------------------------------------------
    # 3. Build explainability information
    # --------------------------------------------------------
    failed_df = result_df[
        result_df["result"] == "FAIL"
    ].copy()

    failed_rules = []

    for _, row in failed_df.iterrows():
        failed_rules.append({
            "rule_id": row["rule_id"],
            "applicant_field": row["applicant_field"],
            "applicant_value": row["applicant_value"],
            "operator": row["operator"],
            "rule_value": row["rule_value"],
            "unit": row["unit"],
            "source_id": row.get("source_id"),
            "page": row.get("page")
        })

    # --------------------------------------------------------
    # 4. Friendly message
    # --------------------------------------------------------
    if decision == "ELIGIBLE":
        message = "Applicant satisfies all applicable verified rules."

    elif decision == "NOT_ELIGIBLE":
        message = (
            f"Applicant failed {len(failed_rules)} "
            f"applicable eligibility rule(s)."
        )

    elif decision == "MORE_INFORMATION_REQUIRED":
        message = "Additional applicant information is required."

    else:
        message = "Application requires review."

    # --------------------------------------------------------
    # 5. Return application response
    # --------------------------------------------------------
    return {
        "status": "EVALUATED",
        "decision": decision,
        "message": message,
        "missing_fields": [],
        "rules_evaluated": len(result_df),
        "failed_rules": failed_rules,
        "results": result_df
    }


