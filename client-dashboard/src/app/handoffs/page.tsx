
import { Suspense } from "react";
import Link from "next/link";

import HandoffTable from "@/components/HandoffTable";
import { getHandoffs } from "../lib/mentor-api";
import type { Handoff } from "../lib/types";

async function loadHandoffs(): Promise<Handoff[] | null> {
  try {
    return await getHandoffs();
  } catch {
    return null;
  }
}

async function HandoffsContent() {
  const records = await loadHandoffs();

  if (records === null) {
    return (
      <main className="workspace">
        <section className="panel">
          <h1>Connection unavailable</h1>

          <p>
            Unable to connect to the Saathi demo API.
            Make sure the Python backend is running
            on port 8000.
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

  const handoffs = records.filter(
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
          Local demo mode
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
        Saathi · Consent-first mentorship ·
        Fictional demo data only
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
