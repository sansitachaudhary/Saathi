
"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

import type {
  Handoff,
  HandoffStatus,
} from "../app/lib/types";

type Filter = "all" | HandoffStatus;

const filters: { value: Filter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "pending", label: "Pending" },
  { value: "accepted", label: "Accepted" },
  { value: "done", label: "Resolved" },
  { value: "declined", label: "Declined" },
];

const statusLabels: Record<HandoffStatus, string> = {
  pending: "Pending",
  accepted: "In progress",
  done: "Resolved",
  declined: "Declined",
};

function getInitials(name: string) {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join("");
}

export default function HandoffTable({
  handoffs,
}: {
  handoffs: Handoff[];
}) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<Filter>("all");

  const visibleHandoffs = useMemo(() => {
    const search = query.trim().toLowerCase();

    return handoffs.filter((handoff) => {
      const matchesStatus =
        filter === "all" || handoff.status === filter;

      const searchableText = [
        handoff.founderFirstName,
        handoff.business,
        handoff.location,
        handoff.need,
      ]
        .join(" ")
        .toLowerCase();

      return (
        matchesStatus &&
        searchableText.includes(search)
      );
    });
  }, [handoffs, query, filter]);

  return (
    <div>
      <div className="table-toolbar">
        <input
          className="search-input"
          type="search"
          placeholder="Search founders, businesses or locations..."
          aria-label="Search mentor requests"
          value={query}
          onChange={(event) =>
            setQuery(event.target.value)
          }
        />

        <div
          className="filter-group"
          aria-label="Filter by request status"
        >
          {filters.map((item) => (
            <button
              key={item.value}
              type="button"
              aria-pressed={filter === item.value}
              className={`filter-button ${
                filter === item.value ? "active" : ""
              }`}
              onClick={() => setFilter(item.value)}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      {visibleHandoffs.length === 0 ? (
        <div className="empty-state">
          <h3>No matching requests</h3>
          <p>
            Try a different search or status filter.
          </p>

          <button
            className="primary-button"
            onClick={() => {
              setQuery("");
              setFilter("all");
            }}
          >
            Clear filters
          </button>
        </div>
      ) : (
        <div className="table-scroll">
          <table className="handoff-table">
            <thead>
              <tr>
                <th>Founder</th>
                <th>Business</th>
                <th>Location</th>
                <th>Status</th>
                <th>Received</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>
              {visibleHandoffs.map((handoff) => (
                <tr key={handoff.id}>
                  <td>
                    <div className="founder-cell">
                      <div className="avatar">
                        {getInitials(
                          handoff.founderFirstName
                        )}
                      </div>

                      <div>
                        <Link
                          className="founder-name"
                          href={`/handoffs/${handoff.id}`}
                        >
                          {handoff.founderFirstName}
                        </Link>

                        <span className="cell-caption">
                          Consent approved
                        </span>
                      </div>
                    </div>
                  </td>

                  <td>{handoff.business}</td>

                  <td>{handoff.location}</td>

                  <td>
                    <span
                      className={`status-pill status-${handoff.status}`}
                    >
                      {statusLabels[handoff.status]}
                    </span>
                  </td>

                  <td>
                    {new Date(
                      handoff.createdAt
                    ).toLocaleDateString("en-IN", {
                      day: "numeric",
                      month: "short",
                      year: "numeric",
                      timeZone: "Asia/Kolkata",
                    })}
                  </td>

                  <td>
                    <Link
                      className="view-link"
                      href={`/handoffs/${handoff.id}`}
                    >
                      View details →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="table-footer" aria-live="polite">
        Showing {visibleHandoffs.length} of{" "}
        {handoffs.length} requests
      </div>
    </div>
  );
}
