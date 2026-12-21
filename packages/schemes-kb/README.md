
# Saathi — Scheme Knowledge Base

## Overview

The Scheme Knowledge Base is a Python package
that helps Saathi provide preliminary government
scheme and business registration guidance to
Indian entrepreneurs.

## Supported Schemes

- PMEGP
- Udyam Registration
- Pradhan Mantri MUDRA Yojana
- GST Registration
- FSSAI Registration and Licensing

## Features

- Structured YAML scheme data
- Official source tracking
- Pydantic data validation
- Preliminary eligibility screening
- Keyword-based scheme search
- Draft and verified scheme filtering
- Automated unit and integration tests

## Installation

From the packages/schemes-kb directory:

```bash
python -m pip install -e ".[dev]"
```

Python 3.11 or above is required.

## Public API

```python
from schemes_kb import (
    FounderProfile,
    get_scheme,
    search,
    check_eligibility,
    match_schemes,
)
```

## Example Usage

### Create a Founder Profile

```python
profile = FounderProfile(
    age=28,
    state="Uttar Pradesh",
    business_type="manufacturing",
    business_structure="proprietorship",
    annual_turnover=800000,
    investment_amount=200000,
    loan_amount=300000,
    is_food_business=True,
)
```

### Match Government Schemes

```python
results = match_schemes(profile)

for result in results:
    print(result.scheme.name)
    print(result.status)
    print(result.reasons)
    print(result.missing_fields)
```

### Search Schemes

```python
results = search("registration")
```

### Retrieve a Specific Scheme

```python
scheme = get_scheme("pmegp")
```

### Development Mode

Unverified schemes are excluded by default.

For local development only:

```python
results = match_schemes(
    profile,
    include_drafts=True,
)

scheme = get_scheme(
    "pmegp",
    include_drafts=True,
)
```

Never enable include_drafts in production.

## Eligibility Result Statuses

- potential_match:
  Preliminary criteria are satisfied.
  Official confirmation is still required.

- not_eligible:
  The supplied profile does not satisfy
  an implemented screening condition.

- needs_information:
  Additional founder information or
  official assessment is required.

## Data Verification

Every scheme includes:

- Official source URL
- Source access date
- Supporting evidence file
- Verification status
- Reviewer information
- Last review date

A scheme must be independently reviewed
by another teammate before being marked
as verified.

Scheme information should be reviewed
at least every three months.

## Project Structure

```text
schemes-kb/
├── data/
│   ├── schemes/
│   └── sources/
├── schemes_kb/
│   ├── __init__.py
│   ├── models.py
│   ├── loader.py
│   ├── eligibility.py
│   └── search.py
├── tests/
├── pyproject.toml
└── README.md
```

## Testing

Run all automated tests:

```bash
python -m pytest -v
```

Current test coverage by test count:

- Eligibility and integration: 27 tests
- Knowledge base and search: 18 tests
- Total: 45 passing tests

## Current Limitations

- All five scheme entries are currently drafts.
- Screening results are preliminary.
- GST requires additional official assessment.
- MUDRA requires lender-specific assessment.
- FSSAI may have business-specific criteria.
- Current PMEGP applicability requires confirmation.
- Automated tests do not establish legal accuracy.
- Official source and teammate verification
  must be completed before production deployment.

## Maintainer

Saathi — Person 4

Knowledge Base, Mentor Dashboard
and Documentation.
