import { randomUUID } from "node:crypto";
import { connection, NextRequest, NextResponse } from "next/server";

// Long enough to wake the bot (up to 60 s) and then get its reply (up to 60 s).
export const maxDuration = 130;

const base =
  process.env.SAATHI_API_URL ?? "http://127.0.0.1:8000";

// The free host puts the bot to sleep when nobody uses it. Until it is awake,
// requests wait or get the host's own error page.
async function wakeBot(): Promise<boolean> {
  const giveUp = Date.now() + 60_000;

  while (Date.now() < giveUp) {
    try {
      const res = await fetch(`${base}/health`, {
        cache: "no-store",
        signal: AbortSignal.timeout(giveUp - Date.now()),
      });

      if (res.ok) return true;
    } catch {
      // not awake yet
    }

    await new Promise((resolve) => setTimeout(resolve, 2_000));
  }

  return false;
}

// The chat page calls this when it opens, so the bot is ready for the first message.
export async function GET() {
  await connection();

  return NextResponse.json({ success: await wakeBot() });
}

export async function POST(request: NextRequest) {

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
    const ask = () => fetch(`${base}/api/demo/message`, {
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

    let res = await ask();

    // These come from the host, not the bot, so the message was not handled.
    if ([502, 503, 504].includes(res.status) && (await wakeBot())) {
      res = await ask();
    }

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