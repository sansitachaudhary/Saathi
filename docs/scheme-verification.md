# Saathi — Scheme Verification Report

## Review date
30 December 2026

## Udyam Registration
- Status: Verified
- Revised MSME classification thresholds confirmed.
- Official portal and Gazette notification available.
- Preliminary classification implemented.

## FSSAI
- Status: Draft. Checked against official sources on 2 January 2027. Waiting for teammate review.

Files are in `packages/schemes-kb/data/sources/`. Tick each line after comparing it with the file.

| Done | What our entry says | Where to check |
|---|---|---|
| [ ] | Registration up to Rs. 1.5 crore, State up to Rs. 50 crore, Central above that, from 1 April 2026 | `fssai-2026-12-21.pdf`, point 3 |
| [ ] | No renewal; valid unless suspended, cancelled or surrendered | `fssai-2026-12-21-faq.pdf`, Q4 |
| [ ] | Street vendors under the 2014 Act are deemed registered, hygiene rules apply | `fssai-2026-12-21-faq.pdf`, Q8 |
| [ ] | Grain, cereal and pulse mills: State Licence at any turnover | `fssai-2026-12-21-eligibility.pdf`, page 2 |
| [ ] | Proprietary foods, supplements, exporters: Central Licence at any turnover | same file, pages 3, 4 and 6 |
| [ ] | Importers and e-commerce: Central Licence at any turnover | same file, page 6 |
| [ ] | Caterers: State Licence up to Rs. 50 crore, Central above | same file, page 7 |
| [ ] | Head office of a business in two or more states: Central Licence | same file, page 9 |
| [ ] | Registration fee Rs. 100 per year; waived for hawkers | same file, pages 1 and 6 |
| [ ] | Registration documents: photo, photo ID, address proof if different | `fssai-2027-01-02-registration-documents.pdf` |
| [ ] | Helpline 1800112100, 9 AM to 6 PM | foscos.fssai.gov.in, home page |

Only after every line is ticked, the reviewer edits `packages/schemes-kb/data/schemes/fssai.yaml`:
`verified_by` (their real name), `last_reviewed` (that day's date) and `status: verified`.

## MUDRA
- Status: Draft. Checked against official sources on 2 January 2027. Waiting for teammate review.
- Borrower eligibility now comes from the official MUDRA FAQ. Documents stay lender-specific,
  as the FAQ itself says.

Files are in `packages/schemes-kb/data/sources/`. Tick each line after comparing it with the file.

| Done | What our entry says | Where to check |
|---|---|---|
| [ ] | Shishu up to Rs. 50,000; Kishor up to Rs. 5 lakh; Tarun up to Rs. 10 lakh | `mudra-2026-12-21.pdf`, pages 1–2 |
| [ ] | Tarun Plus Rs. 10–20 lakh, only after repaying a Tarun loan (from 24.10.2024) | `mudra-2026-12-21.pdf`, page 2 |
| [ ] | Lenders: banks, RRBs, small finance banks, NBFCs, MFIs | `mudra-2026-12-21.pdf`, page 2 |
| [ ] | Term loans and working capital; agriculture-allied (poultry, dairy, beekeeping) but non-farm | `mudra-2026-12-21.pdf`, page 1; `mudra-2027-01-02-faq.md`, Q18 |
| [ ] | Any Indian citizen with a non-farm business plan needing up to Rs. 20 lakh | `mudra-2027-01-02-faq.md`, Q18 |
| [ ] | Individuals (incl. women), proprietorships, partnerships, private limited companies | `mudra-2027-01-02-faq.md`, Q38 |
| [ ] | No collateral up to Rs. 20 lakh | `mudra-2026-12-21.pdf`, page 2; FAQ Q25 |
| [ ] | No subsidy under PMMY itself | FAQ Q19 |
| [ ] | Documents set by each lender; PAN not compulsory, lender KYC needed | FAQ Q23 and Q31 |
| [ ] | Application form: 1 page for Shishu, 3 pages for the others | FAQ Q26 |
| [ ] | If refused: escalate in the bank, or try another lender | FAQ Q33 |
| [ ] | The FAQ copy matches the live page | open https://www.mudra.org.in/faq |

Only after every line is ticked, the reviewer edits `packages/schemes-kb/data/schemes/mudra.yaml`:
`verified_by` (their real name), `last_reviewed` (that day's date) and `status: verified`.

## PMEGP
- Status: Draft.
- Official revised guidelines available.
- Continuation beyond the 2025–26 scheme period requires confirmation.

## GST
- Status: Draft.
- Existing source is from 2019.
- Current registration thresholds, exemptions and compulsory registration rules require updated official evidence.

## Safety requirements
- Only verified entries are available for founder-facing recommendations.
- Eligibility results are preliminary.
- Never guarantee funding or application approval.
- Never collect sensitive identity documents through WhatsApp.
- Refer uncertain cases to official authorities or mentors.
