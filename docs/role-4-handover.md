# Saathi — Role 4 Handover

## Responsibility

Scheme Navigator and Mentor Handoff.

## 1. Scheme Knowledge Base

Implemented:
- Structured YAML definitions for five government schemes.
- Pydantic data validation.
- Scheme search and matching.
- Preliminary eligibility assessment.
- Dynamic eligibility questions.
- Document and application guidance.
- Official source document storage.
- Verified-only recommendation filtering.

### Scheme verification status

| Scheme | Status |
|---|---|
| Udyam | Verified |
| MUDRA | Draft |
| PMEGP | Draft |
| GST | Draft |
| FSSAI | Draft |

Unverified schemes are excluded from founder-facing recommendations. Further verification requirements are documented in `docs/scheme-verification.md`.

## 2. Mentor Handoff

Implemented:
- Mentor intent detection.
- Multi-step founder consent.
- Separate ledger-sharing consent.
- Mentoring need selection.
- Founder summary preview.
- Final approval before request creation.
- Mentor handoff database migration and service.
- Local demonstration API.
- Request status management.

## 3. Mentor Dashboard

Implemented:
- Dashboard overview and request statistics.
- Search and status filtering.
- Founder profile page.
- Mentoring request details.
- Consent and privacy indicators.
- Request progress visualization.
- Accept, decline and resolve actions.
- Responsive interface.
- Backend API integration in local demo mode.

## 4. Important directories

- `packages/schemes-kb/` — Scheme knowledge base.
- `apps/bot-api/app/services/` — Scheme and mentor services.
- `apps/bot-api/app/api/mentor.py` — Mentor demo API.
- `apps/bot-api/tests/` — Backend tests.
- `client-dashboard/` — Mentor dashboard.
- `packages/db/migrations/002_mentor_handoffs.sql` — Mentor database migration.
- `docs/scheme-verification.md` — Source verification report.

## 5. Testing

- Scheme knowledge base: 45 tests passed.
- Backend automated tests passed in the previous test run.
- TypeScript validation passed.
- ESLint validation passed.
- Next.js production build passed.
- Multiple mentor request creation tested.
- Accept, decline and resolve workflows tested manually.

## 6. Privacy and safety

- Founder consent is required before creating a mentoring request.
- Ledger information is not shared without separate consent.
- Unverified government schemes are excluded from recommendations.
- Eligibility assessments do not guarantee approval.
- Local demo records use fictional founder information.

## 7. Pending integration requirements

- Complete verification of the four remaining draft schemes.
- Apply the mentor database migration to the shared database.
- Connect the mentor workflow to persistent storage.
- Integrate authenticated founder and mentor identities.
- Enforce production authorization and webhook security.
- Integrate founder notifications for mentor status changes.
- Perform final shared-environment integration testing.

The current mentor dashboard is a functional local demonstration, not a production-ready service.

## 8. Delivery status

Core Role 4 implementation and local mentor demonstration completed. Remaining source verification and production integration requirements are documented for team coordination.