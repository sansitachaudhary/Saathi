export type HandoffStatus = "pending" | "accepted" | "declined" | "done";

export interface Handoff {
  id: string;
  founderFirstName: string;
  business: string;
  location: string;
  need: string;
  ledgerHighlights: string[];
  consentGiven: boolean;
  status: HandoffStatus;
  createdAt: string; // ISO date
}