
import { Suspense } from "react";
import Link from "next/link";
import { unstable_rethrow } from "next/navigation";

import HandoffTable from "@/components/HandoffTable";
import NotAMentor from "@/components/NotAMentor";
import { getHandoffs, NotAMentorError } from "../lib/mentor-api";
import { logout } from "../login/actions";

async function loadHandoffs() {
  try {
    return await getHandoffs();
  } catch (error) {
    unstable_rethrow(error); // lets redirect("/login") through
    return error instanceof NotAMentorError ? "not-a-mentor" : null;
  }
}

async function HandoffsContent() {
  const loaded = await loadHandoffs();

  if (loaded === "not-a-mentor") return <NotAMentor />;

  if (loaded === null) {
    return (
      <main className="workspace">
        <section className="panel">
          <h1>Connection unavailable</h1>

          <p>
            Unable to reach the Saathi server.
            Please try again in a minute.
          </p>

          <Link
            href="/handoffs"
            className="primary-button"
          >
            Try again
          </Link>
        </section>
      </main>
    );
  }

  const handoffs = loaded.handoffs.filter(
    (handoff) => handoff.consentGiven === true
  );

  const pending = handoffs.filter(
    (handoff) => handoff.status === "pending"
  ).length;

  const accepted = handoffs.filter(
    (handoff) => handoff.status === "accepted"
  ).length;

  const resolved = handoffs.filter(
    (handoff) => handoff.status === "done"
  ).length;

  const stats = [
    {
      label: "Total requests",
      count: handoffs.length,
      symbol: "◎",
    },
    {
      label: "Awaiting review",
      count: pending,
      symbol: "◷",
    },
    {
      label: "In progress",
      count: accepted,
      symbol: "↗",
    },
    {
      label: "Resolved",
      count: resolved,
      symbol: "✓",
    },
  ];

  return (
    <main className="workspace">
      <div className="workspace-heading">
        <div>
          <span className="eyebrow">
            Workspace / Overview
          </span>

          <h1>Mentor dashboard</h1>

          <p>
            Helping first-time entrepreneurs move
            forward, one conversation at a time.
          </p>
        </div>

        <span className="demo-label">
          {loaded.mentor}
        </span>
      </div>

      <section
        className="stats-grid"
        aria-label="Request statistics"
      >
        {stats.map((stat) => (
          <article
            className="stat-card"
            key={stat.label}
          >
            <div
              className="stat-symbol"
              aria-hidden="true"
            >
              {stat.symbol}
            </div>

            <h2>{stat.count}</h2>
            <p>{stat.label}</p>
          </article>
        ))}
      </section>

      <section className="panel">
        <div className="panel-heading">
          <h2>Mentoring requests</h2>

          <p>
            Review and manage founder-approved
            requests for business guidance.
          </p>
        </div>

        <HandoffTable handoffs={handoffs} />
      </section>

      <footer className="workspace-footer">
        Saathi · Consent-first mentorship
      </footer>
    </main>
  );
}

export default function HandoffsPage() {
  return (
    <>
      <header className="saathi-header">
        <Link href="/handoffs" className="brand">
          <div className="brand-mark">S</div>

          <div>
            <div className="brand-name">saathi.</div>

            <div className="brand-caption">
              Your partner in progress
            </div>
          </div>
        </Link>

        <nav
          className="nav-links"
          aria-label="Workspace navigation"
        >
          <Link
            href="/handoffs"
            className="nav-link"
            aria-current="page"
          >
            Overview
          </Link>

          <span>Mentor workspace</span>

          <form action={logout}>
            <button type="submit" className="logout-button">
              Log out
            </button>
          </form>
        </nav>
      </header>

      <Suspense
        fallback={
          <main className="workspace">
            <section className="panel">
              <h1>Mentor dashboard</h1>
              <p>Loading mentoring requests...</p>
            </section>
          </main>
        }
      >
        <HandoffsContent />
      </Suspense>
    </>
  );
}
