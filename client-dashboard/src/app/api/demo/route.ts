import { randomUUID } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";

export async function POST(request: NextRequest) {
  const base =
    process.env.SAATHI_API_URL ?? "http://127.0.0.1:8000";

  const data = await request.json().catch(() => null);

  if (
    typeof data?.message !== "string" ||
    typeof data?.session_id !== "string" ||
    !/^[a-zA-Z0-9_-]{8,30}$/.test(data.session_id)
  ) {
    return NextResponse.json(
      { success: false },
      { status: 422 }
    );
  }

  const language = data.language ?? null;

  if (
    language !== null &&
    !["hi", "en", "hinglish"].includes(language)
  ) {
    return NextResponse.json(
      { success: false },
      { status: 422 }
    );
  }

  const cookie = request.cookies.get("saathi-demo")?.value;

  const browser =
    cookie && /^[a-f0-9]{32}$/.test(cookie)
      ? cookie
      : randomUUID().replaceAll("-", "");

  try {
    const res = await fetch(`${base}/api/demo/message`, {
      method: "POST",

      headers: {
        "Content-Type": "application/json",
        "X-Demo-Key": process.env.DEMO_API_KEY ?? "",
      },

      body: JSON.stringify({
        session_id: browser + "_" + data.session_id,
        message: data.message,
        language,
      }),

      signal: AbortSignal.timeout(60_000),
    });

    const response = NextResponse.json(await res.json(), {
      status: res.status,
      headers: {
        "Cache-Control": "private, no-store",
      },
    });

    response.cookies.set("saathi-demo", browser, {
      httpOnly: true,
      sameSite: "strict",
      path: "/api/demo",
      secure: request.nextUrl.protocol === "https:",
      maxAge: 1800,
    });

    return response;
  } catch {
    return NextResponse.json(
      { success: false },
      { status: 502 }
    );
  }
}