import "server-only";

import type { Handoff } from "./types";

const API_URL = "http://127.0.0.1:8000/demo/mentor";

export async function getHandoffs(): Promise<Handoff[]> {
  const response = await fetch(`${API_URL}/handoffs`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error("Unable to load demo mentor requests.");
  }

  const data = await response.json();

  if (data.demo !== true || !Array.isArray(data.handoffs)) {
    throw new Error("Invalid demo API response.");
  }

  return data.handoffs;
}

export async function getHandoff(
  id: string
): Promise<Handoff | undefined> {
  const response = await fetch(
    `${API_URL}/handoffs/${encodeURIComponent(id)}`,
    {
      cache: "no-store",
    }
  );

  if (response.status === 404) {
    return undefined;
  }

  if (!response.ok) {
    throw new Error("Unable to load mentor request.");
  }

  return response.json();
}
