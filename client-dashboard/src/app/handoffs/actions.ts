
"use server";

import { revalidatePath } from "next/cache";
import { unstable_rethrow } from "next/navigation";

import { mentorFetch } from "../lib/mentor-api";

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
    const response = await mentorFetch(
      `/handoffs/${encodeURIComponent(id)}`,
      {
        method: "PATCH",
        body: JSON.stringify({ status }),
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
  } catch (error) {
    unstable_rethrow(error); // lets redirect("/login") through
    return {
      success: false,
      error: "Backend connection failed.",
    };
  }
}
