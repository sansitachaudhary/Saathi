
import Link from "next/link";
import { Suspense } from "react";
import { notFound, unstable_rethrow } from "next/navigation";

import HandoffDetail from "@/components/HandoffDetail";
import NotAMentor from "@/components/NotAMentor";
import { getHandoff, NotAMentorError } from "../../lib/mentor-api";
import { logout } from "../../login/actions";

type PageProps = {
  params: Promise<{ id: string }>;
};

async function loadHandoff(id: string) {
  try {
    return {
      handoff: await getHandoff(id),
      failed: null,
    };
  } catch (error) {
    unstable_rethrow(error); // lets redirect("/login") through
    return {
      handoff: undefined,
      failed: error instanceof NotAMentorError ? "not-a-mentor" : "offline",
    };
  }
}

async function HandoffContent({
  params,
}: PageProps) {
  const { id } = await params;

  const { handoff, failed } =
    await loadHandoff(id);

  if (failed === "not-a-mentor") return <NotAMentor />;

  if (failed) {
    return (
      <main className="workspace">
        <section className="panel">
          <h1>Connection unavailable</h1>
          <p>
            Unable to retrieve the mentoring request.
            Please try again in a minute.
          </p>

          <Link
            href="/handoffs"
            className="primary-button"
          >
            Back to dashboard
          </Link>
        </section>
      </main>
    );
  }

  if (!handoff || handoff.consentGiven !== true) {
    notFound();
  }

  return (
    <main className="workspace detail-workspace">
      <div className="detail-topbar">
        <Link
          href="/handoffs"
          className="back-link"
        >
          ← Back to mentoring requests
        </Link>
      </div>

      <HandoffDetail
        key={handoff.id}
        handoff={handoff}
      />

      <footer className="workspace-footer">
        Saathi · Consent-first mentorship
      </footer>
    </main>
  );
}

export default function HandoffPage({
  params,
}: PageProps) {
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
              <h1>Founder profile</h1>
              <p>Loading founder details...</p>
            </section>
          </main>
        }
      >
        <HandoffContent params={params} />
      </Suspense>
    </>
  );
}
