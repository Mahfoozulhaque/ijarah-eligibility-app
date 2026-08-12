
import pandas as pd
import ipywidgets as widgets
from IPython.display import display, clear_output


SOURCE_LABELS_DEFAULT = {
    "ALBARAKA_001": "Al Baraka Bank",
    "BOP_001": "Bank of Punjab",
    "MEEZAN_001": "Meezan Bank",
    "SINDH_001": "Sindh Bank",
    "SBP_001": "SBP Regulatory Rules",
}


FIELD_LABELS = {
    "age_years": "Applicant Age (Years)",
    "age_at_maturity_years": "Age at Financing Maturity (Years)",
    "monthly_income_pkr": "Monthly Income (PKR)",
    "monthly_pension_pkr": "Monthly Pension (PKR)",
    "monthly_other_income_pkr": "Other Monthly Income (PKR)",
    "total_employment_months": "Total Employment (Months)",
    "current_employer_months": "Current Employer Tenure (Months)",
    "job_experience_years": "Job Experience (Years)",
    "business_experience_years": "Business Experience (Years)",
    "agriculture_experience_years": "Agriculture Experience (Years)",
    "requested_tenure_months": "Requested Financing Tenure (Months)",
    "dbr_percent": "Debt Burden Ratio (%)",
    "security_deposit_percent": "Security Deposit (%)",
    "down_payment_percent": "Down Payment (%)",
    "residual_value_percent": "Residual Value (%)",
    "vehicle_age_years": "Vehicle Age at Financing (Years)",
    "vehicle_age_at_maturity_years": "Vehicle Age at Maturity (Years)",
    "existing_salaried_branch_banking_relationship":
        "Existing Salaried Branch Banking Relationship",
    "existing_sep_seb_branch_banking_relationship":
        "Existing SEP/SEB Branch Banking Relationship",
    "mature_or_xsell_customer":
        "Mature / X-Sell Customer",
}


BOOLEAN_FIELDS = {
    "existing_salaried_branch_banking_relationship",
    "existing_sep_seb_branch_banking_relationship",
    "mature_or_xsell_customer",
}






FIELD_LIMITS = {
    "age_years": (0, 120),
    "age_at_maturity_years": (0, 120),

    "dbr_percent": (0, 100),
    "security_deposit_percent": (0, 100),
    "down_payment_percent": (0, 100),
    "residual_value_percent": (0, 100),

    "monthly_income_pkr": (0, None),
    "monthly_pension_pkr": (0, None),
    "monthly_other_income_pkr": (0, None),

    "total_employment_months": (0, None),
    "current_employer_months": (0, None),
    "requested_tenure_months": (0, None),

    "job_experience_years": (0, 100),
    "business_experience_years": (0, 100),
    "agriculture_experience_years": (0, 100),

    "vehicle_age_years": (0, 100),
    "vehicle_age_at_maturity_years": (0, 100),
}


def validate_ui_inputs(applicant):

    errors = []

    for field, limits in FIELD_LIMITS.items():

        if field not in applicant:
            continue

        value = applicant[field]

        # Missing values are handled by the eligibility service,
        # not by UI range validation.
        if value is None:
            continue

        minimum, maximum = limits

        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            errors.append(
                f"{FIELD_LABELS.get(field, field)} must be numeric."
            )
            continue

        if minimum is not None and numeric_value < minimum:
            errors.append(
                f"{FIELD_LABELS.get(field, field)} "
                f"cannot be below {minimum}."
            )

        if maximum is not None and numeric_value > maximum:
            errors.append(
                f"{FIELD_LABELS.get(field, field)} "
                f"cannot exceed {maximum}."
            )

    return errors


def decision_card(decision, message):

    if decision == "ELIGIBLE":
        title = "✓ Eligible"
        background = "#e8f5e9"
        border = "#2e7d32"

    elif decision == "NOT_ELIGIBLE":
        title = "✗ Not Eligible"
        background = "#ffebee"
        border = "#c62828"

    elif decision == "MORE_INFORMATION_REQUIRED":
        title = "Additional Information Required"
        background = "#fff8e1"
        border = "#f9a825"

    else:
        title = "Assessment Unavailable"
        background = "#f5f5f5"
        border = "#757575"

    return f"""
    <div style="
        background:{background};
        border-left:6px solid {border};
        padding:18px;
        margin:15px 0;
        border-radius:6px;
    ">
        <div style="
            font-size:22px;
            font-weight:bold;
            margin-bottom:8px;
        ">
            {title}
        </div>

        <div style="font-size:15px;">
            {message}
        </div>
    </div>
    """


def disclaimer_html():

    return """
    <div style="
        margin-top:20px;
        padding:12px;
        background:#f7f7f7;
        border-radius:5px;
        font-size:12px;
    ">
        <b>Important:</b>
        This tool provides a rule-based eligibility assessment
        using verified criteria available in the project sources.
        It does not constitute financing approval.
        Final approval remains subject to the relevant bank's
        documentation, verification, credit assessment and
        applicable policies.
    </div>
    """


def launch_ui(rules, source_catalog_df, engine):

    catalog = source_catalog_df.copy()

    catalog["eligibility_available"] = (
        catalog["eligibility_available"]
        .astype(str)
        .str.lower()
        .map({"true": True, "false": False})
        .fillna(False)
    )

    source_catalog = {
        row["source_id"]: {
            "label": row["label"],
            "eligibility_available": row["eligibility_available"],
            "assessment": row.get("assessment", "")
        }
        for _, row in catalog.iterrows()
    }

    source_dropdown = widgets.Dropdown(
        description="Bank / Source:",
        options=[
            (info["label"], source_id)
            for source_id, info in source_catalog.items()
        ],
        layout=widgets.Layout(width="650px")
    )

    product_dropdown = widgets.Dropdown(
        description="Product:",
        layout=widgets.Layout(width="650px")
    )

    customer_dropdown = widgets.Dropdown(
        description="Customer Type:",
        layout=widgets.Layout(width="650px")
    )

    form_box = widgets.VBox()

    evaluate_button = widgets.Button(
        description="Check Eligibility",
        button_style="success",
        icon="check"
    )

    result_output = widgets.Output()

    input_widgets = {}


    def update_products(*args):

        nonlocal input_widgets

        source_id = source_dropdown.value

        with result_output:
            clear_output()

        if source_id is None:
            return

        source_info = source_catalog[source_id]

        if not source_info["eligibility_available"]:

            product_dropdown.options = [
                ("Reference only", None)
            ]

            customer_dropdown.options = [
                ("Not applicable", None)
            ]

            form_box.children = []
            input_widgets = {}

            # Disable eligibility action for reference-only source
            evaluate_button.disabled = True
            evaluate_button.description = "Eligibility Not Available"
            evaluate_button.button_style = ""

            with result_output:
                print("SOURCE REVIEW STATUS")
                print("=" * 70)
                print("Bank / Source:", source_info["label"])
                print()
                print(source_info["assessment"])
                print()
                print(
                    "Eligibility checking is disabled because "
                    "no executable verified applicant thresholds "
                    "are available for this source."
                )

            return

        # Re-enable eligibility button for executable sources
        evaluate_button.disabled = False
        evaluate_button.description = "Check Eligibility"
        evaluate_button.button_style = "success"

        source_rules = rules[
            rules["source_id"] == source_id
        ]

        products = sorted(
            source_rules["product"]
            .dropna()
            .astype(str)
            .unique()
        )

        product_dropdown.options = products

        update_customer_types()


    def update_customer_types(*args):

        source_id = source_dropdown.value
        product = product_dropdown.value

        if source_id is None or product is None:
            return

        segment_rules = rules[
            (rules["source_id"] == source_id)
            &
            (rules["product"].astype(str) == str(product))
        ]

        customer_types = sorted(
            segment_rules["customer_type"]
            .dropna()
            .astype(str)
            .unique()
        )

        specific = [
            x for x in customer_types
            if x.lower() != "all"
        ]

        customer_dropdown.options = (
            specific if specific else ["all"]
        )

        build_dynamic_form()


    def build_dynamic_form(*args):

        nonlocal input_widgets

        source_id = source_dropdown.value
        product = product_dropdown.value
        customer_type = customer_dropdown.value

        if (
            source_id is None
            or product is None
            or customer_type is None
        ):
            return

        req = engine.get_input_requirements(
            rules,
            source_id,
            product,
            customer_type
        )

        fields = (
            req["applicant_field"]
            .drop_duplicates()
            .tolist()
        )

        input_widgets = {}
        controls = []

        for field in fields:

            label = FIELD_LABELS.get(
                field,
                field.replace("_", " ").title()
            )

            if field in BOOLEAN_FIELDS:

                widget = widgets.Dropdown(
                    options=[
                        ("Select...", None),
                        ("Yes", "Yes"),
                        ("No", "No")
                    ],
                    value=None,
                    description=label + ":",
                    style={"description_width": "300px"},
                    layout=widgets.Layout(width="700px")
                )

            else:

                widget = widgets.Text(
                    value="",
                    placeholder="Enter value",
                    description=label + ":",
                    style={"description_width": "300px"},
                    layout=widgets.Layout(width="700px")
                )

            input_widgets[field] = widget
            controls.append(widget)

        form_box.children = controls

        with result_output:
            clear_output()


    def run_application(_):

        with result_output:

            clear_output()

            applicant = {
                "source_id": source_dropdown.value,
                "product": product_dropdown.value,
                "customer_type": customer_dropdown.value
            }

            for field, widget in input_widgets.items():

                value = widget.value

                if field in BOOLEAN_FIELDS:
                    applicant[field] = value

                else:
                    if value is None or str(value).strip() == "":
                        applicant[field] = None
                    else:
                        try:
                            applicant[field] = float(value)
                        except ValueError:
                            applicant[field] = None

            validation_errors = validate_ui_inputs(
                applicant
            )

            if validation_errors:

                error_items = "".join(
                    f"<li>{error}</li>"
                    for error in validation_errors
                )

                display(
                    widgets.HTML(
                        f"""
                        <div style="
                            background:#fff3e0;
                            border-left:6px solid #ef6c00;
                            padding:16px;
                            margin:10px 0;
                            border-radius:6px;
                        ">
                            <div style="
                                font-size:18px;
                                font-weight:bold;
                                margin-bottom:8px;
                            ">
                                Please correct the applicant information
                            </div>

                            <ul>
                                {error_items}
                            </ul>
                        </div>
                        """
                    )
                )

                return

            response = engine.process_eligibility_application(
                applicant,
                rules
            )

            print("ELIGIBILITY ASSESSMENT")
            print("=" * 70)
            print(
                "Bank / Source:",
                source_catalog[applicant["source_id"]]["label"]
            )
            print("Product:", applicant["product"])
            print("Customer Type:", applicant["customer_type"])
            print()

            display(
                widgets.HTML(
                    decision_card(
                        response["decision"],
                        response["message"]
                    )
                )
            )

            if response["missing_fields"]:

                missing_items = "".join(
                    f"<li>{FIELD_LABELS.get(field, field)}</li>"
                    for field in response["missing_fields"]
                )

                display(
                    widgets.HTML(
                        f"""
                        <div style="
                            padding:14px;
                            border:1px solid #f0c36d;
                            border-radius:6px;
                            margin-top:10px;
                        ">
                            <b>Missing information</b>
                            <ul>{missing_items}</ul>
                        </div>
                        """
                    )
                )

            if response["failed_rules"]:

                failure_rows = ""

                for failure in response["failed_rules"]:

                    label = FIELD_LABELS.get(
                        failure["applicant_field"],
                        failure["applicant_field"]
                    )

                    failure_rows += f"""
                    <tr>
                        <td>{failure['rule_id']}</td>
                        <td>{label}</td>
                        <td>{failure['applicant_value']}</td>
                        <td>{failure['operator']}</td>
                        <td>{failure['rule_value']} {failure['unit']}</td>
                        <td>{failure['source_id']}, page {failure['page']}</td>
                    </tr>
                    """

                display(
                    widgets.HTML(
                        f"""
                        <div style="margin-top:15px;">
                            <b>Failed eligibility rules</b>
                            <table style="
                                width:100%;
                                border-collapse:collapse;
                                margin-top:8px;
                            ">
                                <tr>
                                    <th>Rule</th>
                                    <th>Field</th>
                                    <th>Applicant</th>
                                    <th>Operator</th>
                                    <th>Requirement</th>
                                    <th>Source</th>
                                </tr>
                                {failure_rows}
                            </table>
                        </div>
                        """
                    )
                )

            if response["results"] is not None:

                display(
                    widgets.HTML(
                        f"""
                        <div style="margin-top:12px;">
                            <b>Rules evaluated:</b>
                            {response["rules_evaluated"]}
                        </div>
                        """
                    )
                )

            display(
                widgets.HTML(
                    disclaimer_html()
                )
            )


    source_dropdown.observe(
        update_products,
        names="value"
    )

    product_dropdown.observe(
        update_customer_types,
        names="value"
    )

    customer_dropdown.observe(
        build_dynamic_form,
        names="value"
    )

    evaluate_button.on_click(
        run_application
    )

    update_products()

    ui = widgets.VBox([
        widgets.HTML(
            "<h2>Ijarah / Auto Finance Eligibility Checker</h2>"
            "<p>Select a bank/source, product and customer type, "
            "then enter the required applicant information.</p>"
        ),
        source_dropdown,
        product_dropdown,
        customer_dropdown,
        widgets.HTML("<hr>"),
        form_box,
        widgets.HTML("<br>"),
        evaluate_button,
        widgets.HTML("<hr>"),
        result_output
    ])

    display(ui)

    return ui
