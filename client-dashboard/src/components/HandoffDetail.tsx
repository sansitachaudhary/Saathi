
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import type {
  Handoff,
  HandoffStatus,
} from "../app/lib/types";

import {
  updateHandoffStatus,
} from "../app/handoffs/actions";

const statusLabels: Record<HandoffStatus, string> = {
  pending: "Awaiting review",
  accepted: "In progress",
  declined: "Declined",
  done: "Resolved",
};

export default function HandoffDetail({
  handoff,
}: {
  handoff: Handoff;
}) {
  const router = useRouter();

  const [status, setStatus] =
    useState<HandoffStatus>(handoff.status);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const initials = handoff.founderFirstName
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join("");

  const receivedDate = new Date(
    handoff.createdAt
  ).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "Asia/Kolkata",
  });

  const stages = [
    {
      label: "Founder consent received",
      description:
        "The founder approved information sharing.",
      complete: true,
    },
    {
      label: "Request submitted",
      description:
        "The mentoring request was created.",
      complete: true,
    },
    {
      label:
        status === "declined"
          ? "Request declined"
          : "Request accepted",
      description:
        status === "declined"
          ? "The request was declined."
          : "A mentor accepts the request.",
      complete: status !== "pending",
    },
    ...(status !== "declined"
      ? [
          {
            label: "Request resolved",
            description:
              "The mentoring request is completed.",
            complete: status === "done",
          },
        ]
      : []),
  ];

  async function changeStatus(
    nextStatus: "accepted" | "declined" | "done"
  ) {
    if (loading) return;

    setLoading(true);
    setError("");
    setMessage("");

    try {
      const result = await updateHandoffStatus(
        handoff.id,
        nextStatus
      );

      if (!result.success) {
        setError(
          result.error || "Update failed."
        );
        return;
      }

      setStatus(result.status);
      setMessage("Request updated successfully.");

      router.refresh();
    } catch {
      setError(
        "Unable to update the request. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  if (!handoff.consentGiven) {
    return (
      <section className="panel">
        <h2>Access unavailable</h2>
        <p>Information sharing has not been approved.</p>
      </section>
    );
  }

  return (
    <div className="detail-grid">
      <div className="detail-main">
        <section className="panel founder-profile">
          <span className="eyebrow">
            Founder profile
          </span>

          <div className="profile-heading">
            <div className="profile-avatar">
              {initials}
            </div>

            <div className="profile-identity">
              <h1>{handoff.founderFirstName}</h1>
              <p>{handoff.business}</p>
            </div>

            <span
              className={`status-pill status-${status}`}
            >
              {statusLabels[status]}
            </span>
          </div>

          <div className="profile-meta">
            <div>
              <span>Business</span>
              <strong>{handoff.business}</strong>
            </div>

            <div>
              <span>Location</span>
              <strong>{handoff.location}</strong>
            </div>

            <div>
              <span>Request received</span>
              <strong>{receivedDate}</strong>
            </div>
          </div>
        </section>

        <section className="panel">
          <div className="panel-heading">
            <h2>Mentoring request</h2>
            <p>
              Understand the support this founder
              is looking for.
            </p>
          </div>

          <div className="need-box">
            <span className="eyebrow">
              Requested assistance
            </span>
            <h3>{handoff.need}</h3>
          </div>
        </section>

        <section className="panel">
          <div className="panel-heading">
            <h2>Request progress</h2>
            <p>Current mentoring workflow stages.</p>
          </div>

          <ol className="progress-timeline">
            {stages.map((stage) => (
              <li
                key={stage.label}
                className={`timeline-item ${
                  stage.complete ? "complete" : ""
                }`}
              >
                <span
                  className="timeline-dot"
                  aria-hidden="true"
                >
                  {stage.complete ? "✓" : "○"}
                </span>

                <div>
                  <strong>{stage.label}</strong>
                  <p>{stage.description}</p>
                  <small>
                    {stage.complete
                      ? "Completed"
                      : "Not completed"}
                  </small>
                </div>
              </li>
            ))}
          </ol>
        </section>
      </div>

      <aside className="detail-sidebar">
        <section className="panel">
          <div className="panel-heading">
            <h2>Request actions</h2>
            <p>
              Manage the current mentoring request.
            </p>
          </div>

          <div className="action-status">
            <span
              className={`status-pill status-${status}`}
            >
              {statusLabels[status]}
            </span>
          </div>

          {status === "pending" && (
            <div className="action-buttons">
              <button
                className="primary-button"
                disabled={loading}
                onClick={() =>
                  changeStatus("accepted")
                }
              >
                Accept request
              </button>

              <button
                className="danger-button"
                disabled={loading}
                onClick={() =>
                  changeStatus("declined")
                }
              >
                Decline request
              </button>
            </div>
          )}

          {status === "accepted" && (
            <div className="action-buttons">
              <p>
                This request is currently in progress.
              </p>

              <button
                className="primary-button"
                disabled={loading}
                onClick={() =>
                  changeStatus("done")
                }
              >
                Mark as resolved
              </button>
            </div>
          )}

          {status === "done" && (
            <div className="completion-box">
              <strong>✓ Request completed</strong>
              <p>
                This mentoring request has been
                marked as resolved.
              </p>
            </div>
          )}

          {status === "declined" && (
            <div className="declined-box">
              <strong>Request declined</strong>
              <p>
                This request is no longer active.
              </p>
            </div>
          )}

          {loading && (
            <p role="status">Updating request...</p>
          )}

          {error && (
            <p className="error-message" role="alert">
              {error}
            </p>
          )}

          {message && (
            <p
              className="success-message"
              role="status"
            >
              {message}
            </p>
          )}
        </section>

        <section className="panel">
          <div className="panel-heading">
            <h2>Consent and privacy</h2>
            <p>
              Founder-controlled information sharing.
            </p>
          </div>

          <div className="privacy-item">
            <span className="privacy-icon">✓</span>

            <div>
              <strong>Information sharing</strong>
              <p>Explicitly approved by the founder.</p>
            </div>
          </div>

          <div className="privacy-item">
            <span className="privacy-icon">
              {handoff.ledgerConsent === true
                ? "✓"
                : "—"}
            </span>

            <div>
              <strong>Ledger access</strong>
              <p>
                {handoff.ledgerConsent === true
                  ? "Separate consent provided."
                  : "Ledger information not shared."}
              </p>
            </div>
          </div>

          <div className="privacy-note">
            Only founder-approved information
            should be used during mentoring.
          </div>
        </section>

        <section className="panel">
          <div className="panel-heading">
            <h2>Ledger highlights</h2>
          </div>

          {handoff.ledgerConsent === true ? (
            handoff.ledgerHighlights.length > 0 ? (
              <ul className="ledger-list">
                {handoff.ledgerHighlights.map(
                  (item, index) => (
                    <li key={`${index}-${item}`}>
                      {item}
                    </li>
                  )
                )}
              </ul>
            ) : (
              <p className="muted-text">
                No ledger highlights available.
              </p>
            )
          ) : (
            <div className="privacy-note">
              Ledger information is private and has
              not been shared with the mentor.
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
