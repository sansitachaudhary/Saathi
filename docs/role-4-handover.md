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

## 7. Mentor login and saved requests

- Run `002_mentor_handoffs.sql`, then `003_mentors.sql`, in the Supabase SQL editor.
- Add a mentor: create the login in Supabase (Authentication > Users), then add it to
  `public.mentors` with the command at the top of `003_mentors.sql`.
- Set `SUPABASE_URL` and `SUPABASE_ANON_KEY` for both the bot and the dashboard.
  Until both are set, requests are not saved and the mentor API is off.
- Each request goes to the active mentor with the least open work. A mentor sees only
  their own requests.
- Founders can send `mentor status` and `mentor cancel`, and get a WhatsApp message when
  a mentor accepts, declines or resolves. Demo Mode visitors use `mentor status` instead.

## 8. Still pending

- Verification of MUDRA, PMEGP, GST and FSSAI (see `docs/scheme-verification.md`).
- Ledger highlights are never shared yet, even when the founder agrees.
- The dashboard has no way to contact the founder after accepting.
- WhatsApp allows free-form messages only within 24 hours of the founder's last message.
  Later status messages need an approved template.
- Requests accepted by a mentor who is later switched off must be reassigned by hand.
