# Ijarah / Auto Finance Eligibility Checker

A rule-based eligibility assessment application for selected Pakistani
Ijarah and auto-finance sources.

## Current Sources

Executable verified eligibility rules are currently available for:

- Al Baraka Bank
- Bank of Punjab
- Sindh Bank
- State Bank of Pakistan regulatory rules

Meezan Bank is included as a reference-only source because no explicit
retail applicant eligibility thresholds were verified in the available source.

## Features

- Dynamic bank/source selection
- Product and customer-type filtering
- Rule-driven applicant input fields
- Canonical applicant field mapping
- Conditional rule applicability
- Month/year unit normalization
- Missing-information handling
- Explainable eligibility decisions
- Failed-rule source and page references
- Streamlit web interface
- Automated regression tests

## Decision States

- ELIGIBLE
- NOT_ELIGIBLE
- MORE_INFORMATION_REQUIRED
- REVIEW_REQUIRED
- NO_APPLICABLE_RULES

## Project Structure

ijarah-eligibility-app/
  streamlit_app.py
  app.py
  requirements.txt
  README.md
  .gitignore
  src/
    eligibility_engine.py
    eligibility_ui.py
  rules/
    master_verified_rules.csv
  metadata/
    source_catalog.csv
  tests/
    test_regression.py

## Installation

    pip install -r requirements.txt

## Run the Streamlit App

    streamlit run streamlit_app.py

## Run Tests

    python -m pytest tests/test_regression.py -v

## Rule Dataset

- 49 unique verified rules
- 4 executable rule sources
- 5 displayed sources including Meezan reference-only metadata

## Important Disclaimer

This application provides a rule-based eligibility assessment using
criteria verified from the available project sources.

It does not constitute financing approval.

Final approval remains subject to the relevant financial institution's
documentation requirements, verification, credit assessment, internal
policies, and applicable regulations.
