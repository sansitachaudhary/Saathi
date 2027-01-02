// Server-side proxy: avoids CORS and keeps the demo key out of the browser.
export async function POST(request: Request) {
  const base = process.env.SAATHI_API_URL ?? "http://localhost:8000";
  try {
    const res = await fetch(`${base}/api/demo/message`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Demo-Key": process.env.DEMO_API_KEY ?? "" },
      body: await request.text(),
      signal: AbortSignal.timeout(60_000),
    });
    return Response.json(await res.json(), { status: res.status });
  } catch {
    return Response.json({ success: false }, { status: 502 });
  }
}
