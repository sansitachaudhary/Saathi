import "server-only";

import { redirect } from "next/navigation";

import { getSupabase } from "./supabase";
import type { Handoff } from "./types";

/** Logged in, but not in the approved mentors list. */
export class NotAMentorError extends Error {}

/** Call the mentor API as the logged-in mentor. */
export async function mentorFetch(path: string, init?: RequestInit): Promise<Response> {
  const supabase = await getSupabase();
  const { data } = await supabase.auth.getSession();
  if (!data.session) redirect("/login");

  const base = process.env.SAATHI_API_URL ?? "http://localhost:8000";
  const response = await fetch(`${base}/api/mentor${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${data.session.access_token}`,
    },
    cache: "no-store",
    // A sleeping free server needs about a minute to wake up.
    signal: AbortSignal.timeout(60_000),
  });

  if (response.status === 401) redirect("/login");
  if (response.status === 403) throw new NotAMentorError();
  return response;
}

export async function getHandoffs(): Promise<{ mentor: string; handoffs: Handoff[] }> {
  const response = await mentorFetch("/handoffs");
  if (!response.ok) throw new Error("Unable to load mentor requests.");
  return response.json();
}

export async function getHandoff(id: string): Promise<Handoff | undefined> {
  const response = await mentorFetch(`/handoffs/${encodeURIComponent(id)}`);
  // 422: the address does not contain a valid request id
  if (response.status === 404 || response.status === 422) return undefined;
  if (!response.ok) throw new Error("Unable to load mentor request.");
  return response.json();
}
