"use client";

import { useEffect, useRef, useState } from "react";
import s from "./demo.module.css";

type Msg = { mine: boolean; text: string; time: string; buttons?: string[] };
type Reply = { text: string; buttons?: string[] };

const now = () => new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

export default function Demo() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const session = useRef("");
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  async function send(text: string) {
    const message = text.trim();
    if (!message || busy) return;
    session.current ||= `web-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    setMessages((m) => [...m, { mine: true, text: message, time: now() }]);
    setInput("");
    setError("");
    setBusy(true);
    try {
      const res = await fetch("/api/demo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: session.current, message }),
      });
      const data = await res.json();
      const replies: Reply[] = data.replies ?? (data.reply ? [{ text: data.reply }] : []);
      if (!res.ok || !data.success || !replies.length) throw new Error();
      setMessages((m) => [...m, ...replies.map((r) => ({ ...r, mine: false, time: now() }))]);
    } catch {
      setError("Saathi could not reply. Check that the backend is running, then try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className={s.chat}>
      <header className={s.header}>
        <strong>Saathi</strong>
        <span>Demo Mode: Response Preview</span>
      </header>
      <section className={s.list} aria-live="polite">
        {messages.map((m, i) => (
          <div key={i} className={m.mine ? s.mine : s.theirs}>
            <p>{m.text}</p>
            <small>{m.time}</small>
            {i === messages.length - 1 && m.buttons?.map((b) => (
              <button key={b} onClick={() => send(b)}>{b}</button>
            ))}
          </div>
        ))}
        {busy && <div className={s.theirs}>Saathi is typing…</div>}
        {error && <div className={s.error} role="alert">{error}</div>}
        <div ref={end} />
      </section>
      <form className={s.form} onSubmit={(e) => { e.preventDefault(); send(input); }}>
        <input value={input} onChange={(e) => setInput(e.target.value)} maxLength={500}
          placeholder="Type a message" aria-label="Message" />
        <button disabled={busy || !input.trim()}>Send</button>
      </form>
    </main>
  );
}
