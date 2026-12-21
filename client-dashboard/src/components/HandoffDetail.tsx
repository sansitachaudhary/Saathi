"use client";

import { useState } from "react";
import { Handoff, HandoffStatus } from "@/lib/types";

export default function HandoffDetail({ handoff }: { handoff: Handoff }) {
  const [status, setStatus] = useState<HandoffStatus>(handoff.status);

  return (
    <div>
      <h1>{handoff.founderFirstName}</h1>
      <p><strong>Business:</strong> {handoff.business}</p>
      <p><strong>Location:</strong> {handoff.location}</p>
      <p><strong>Needs:</strong> {handoff.need}</p>
      <p><strong>Status:</strong> {status}</p>

      <h2>Ledger highlights</h2>
      {handoff.consentGiven ? (
        <ul>
          {handoff.ledgerHighlights.map((l) => (
            <li key={l}>{l}</li>
          ))}
        </ul>
      ) : (
        <p>The founder has not given consent to share her ledger.</p>
      )}

      {status === "pending" && (
        <div style={{ display: "flex", gap: 8, marginTop: 16 }}>
          <button onClick={() => setStatus("accepted")}>Accept</button>
          <button onClick={() => setStatus("declined")}>Decline</button>
        </div>
      )}
    </div>
  );
}