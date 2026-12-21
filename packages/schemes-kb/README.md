# schemes-kb

Verified government scheme data for Saathi and the code to query it.

## Install (Windows PowerShell)
```
cd packages\schemes-kb
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e . pytest
python -m pytest -v
```

## Use
```python
from schemes_kb import match_schemes, search, get_scheme, FounderProfile

profile = FounderProfile(age=32, gender="female", state="Uttar Pradesh",
                         business_type="manufacturing", has_udyam=False)
for m in match_schemes(profile):
    print(m.scheme.name, m.reasons, m.unknown)
```

Only entries with `status: verified` are returned. Pass `include_drafts=True`
to see drafts while developing.

## Adding data
See `docs/scheme-data-guide.md`. Every verified entry needs a source URL,
an accessed date, a reviewer, and a saved proof file.

## Layout
- `data/schemes/*.yaml`: one file per scheme
- `data/sources/`: saved official pages (proof)
- `schemes_kb/`: models, loader, eligibility, search
- `tests/`: schema test (blocks unverified data) and eligibility tests