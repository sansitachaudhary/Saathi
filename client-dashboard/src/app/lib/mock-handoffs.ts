import { Handoff } from "./types";

export const mockHandoffs: Handoff[] = [
  {
    id: "h1",
    founderFirstName: "Sunita",
    business: "Papad making",
    location: "Barabanki, Uttar Pradesh",
    need: "Help preparing a loan application",
    ledgerHighlights: ["3 months of daily sales logged", "Flour cost rising"],
    consentGiven: true,
    status: "pending",
    createdAt: "2026-12-18T10:30:00Z",
  },
  {
    id: "h2",
    founderFirstName: "Meena",
    business: "Tailoring",
    location: "Lucknow, Uttar Pradesh",
    need: "Wants to talk to someone about GST registration",
    ledgerHighlights: ["6 weeks of entries"],
    consentGiven: false,
    status: "accepted",
    createdAt: "2026-12-15T08:00:00Z",
  },
];

export function getHandoff(id: string): Handoff | undefined {
  return mockHandoffs.find((h) => h.id === id);
}