import Link from "next/link";
import { Handoff } from "@/lib/types";

export default function HandoffTable({ handoffs }: { handoffs: Handoff[] }) {
  if (handoffs.length === 0) return <p>No handoffs yet.</p>;

  return (
    <table style={{ width: "100%", borderCollapse: "collapse" }}>
      <thead>
        <tr style={{ textAlign: "left", borderBottom: "1px solid #ccc" }}>
          <th>Founder</th>
          <th>Business</th>
          <th>Location</th>
          <th>Status</th>
          <th>Date</th>
        </tr>
      </thead>
      <tbody>
        {handoffs.map((h) => (
          <tr key={h.id} style={{ borderBottom: "1px solid #eee" }}>
            <td>
              <Link href={`/handoffs/${h.id}`}>{h.founderFirstName}</Link>
            </td>
            <td>{h.business}</td>
            <td>{h.location}</td>
            <td>{h.status}</td>
            <td>{new Date(h.createdAt).toLocaleDateString("en-IN")}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}