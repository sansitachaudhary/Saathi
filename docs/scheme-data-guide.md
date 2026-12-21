# Scheme Data Guide

Every scheme entry is a YAML file in `packages/schemes-kb/data/schemes/`.

## The one rule
No fact goes in unless it was copied from an official government source.
No numbers from memory, blogs, YouTube or another AI.

## Official sources to use
- Udyam: Udyam Registration portal (udyamregistration.gov.in)
- GST: GST portal (gst.gov.in)
- FSSAI: FSSAI site and FoSCoS portal (fssai.gov.in, foscos.fssai.gov.in)
- Mudra (PMMY): Mudra site and the Ministry of Finance (mudra.org.in)
- PMEGP: KVIC PMEGP portal and Ministry of MSME

Check each URL yourself before relying on it.

## Steps to add or update a scheme
1. Open the official page. Save a screenshot or PDF in `data/sources/`
   named `<scheme-id>-<date>.pdf` (or `.png`).
2. Fill the YAML fields. For amounts, copy the source's wording exactly.
3. Fill `source.url`, `source.accessed_on`, `source.proof_file`.
4. Write `summary_simple` in plain words (2 sentences, class 6 reading level).
5. Run `python -m pytest` in `packages/schemes-kb`.
6. A second teammate opens the same official page and checks every field,
   then fills `source.verified_by`.
7. Only then change `status: draft` to `status: verified`.
8. Set `last_reviewed`. Re-check every 3 months or when a news item says
   the scheme changed.

## Style rules
- `steps`: short, numbered in order, one action each.
- `documents_required`: names as the portal writes them.
- Leave a field empty rather than guess. Empty means "unknown", not "none".

## Pull request rules
One scheme per PR. Put the source URL in the PR description.