# Database setup

Settings come from `.env` in the repo root, then `apps/bot-api/.env`.
Set `DATABASE_URL` to the Supabase Postgres connection string. Never commit it.

## New database, in this order

1. In the Supabase SQL Editor, run these from `packages/db/migrations`, once each:
   `001_initial_schema.sql`, `002_mentor_handoffs.sql`, `003_mentors.sql`.
2. Add the founders. Each needs a Supabase Auth user and exactly one business.
   Add the first founder and business by hand, then run
   `python -m packages.db.member3 register` for the other two.
3. Preview read access (rolled back):
   `python -m packages.db.apply_read_access`
4. If it passes, apply it:
   `python -m packages.db.apply_read_access --apply`

## Checks

| Command (`python -m ...`) | What it checks |
|---|---|
| `packages.db.inspect_member3` | Tables, RLS and policies (read-only) |
| `packages.db.member3 audit` | Schema and policies (read-only) |
| `packages.db.verify_current_founders` | Founder data isolation (read-only) |
| `packages.db.verify_mentor_access` | Mentor access; test rows are rolled back |

`verify_mentor_access` needs one founder and a second Auth user.

## Approving a mentor

Create the login in Supabase Auth, then use the `INSERT` shown at the top of
`003_mentors.sql`. Set `active = FALSE` to remove access.