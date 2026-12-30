
"use server";

import { revalidatePath } from "next/cache";

const API_URL =
  "http://127.0.0.1:8000/demo/mentor";

export async function updateHandoffStatus(
  id: string,
  status: "accepted" | "declined" | "done"
) {
  if (
    typeof id !== "string" ||
    !/^[0-9a-f-]{36}$/i.test(id)
  ) {
    return {
      success: false,
      error: "Invalid handoff ID.",
    };
  }

  if (
    !["accepted", "declined", "done"].includes(status)
  ) {
    return {
      success: false,
      error: "Invalid status.",
    };
  }

  try {
    const response = await fetch(
      `${API_URL}/handoffs/${encodeURIComponent(id)}`,
      {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ status }),
        cache: "no-store",
      }
    );

    if (!response.ok) {
      return {
        success: false,
        error: "Unable to update this request.",
      };
    }

    const handoff = await response.json();

    revalidatePath("/handoffs");
    revalidatePath(`/handoffs/${id}`);

    return {
      success: true,
      status: handoff.status,
    };
  } catch {
    return {
      success: false,
      error: "Backend connection failed.",
    };
  }
}
