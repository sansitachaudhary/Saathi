"use client";

import { useEffect, useRef, useState } from "react";
import s from "./demo.module.css";

import {
  CHOOSE_LANGUAGE,
  LANGUAGES,
  TEXTS,
  type Language,
} from "./texts";

type Reply = {
  text: string;
  buttons?: string[];
  filename?: string;
  pdf_base64?: string;
};

type Msg = Reply & {
  mine: boolean;
  time: string;
};

const now = () =>
  new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });

export default function Demo() {
  const [language, setLanguage] = useState<Language | "">("");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  const t = TEXTS[language || "hinglish"];

  const buttonLabel = (b: string) =>
    b === "Haan" ? t.yes : b === "Nahi" ? t.no : b;

  const session = useRef("");
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  useEffect(() => {
    // Wakes the bot while the visitor reads the welcome. send() works without it.
    fetch("/api/demo").catch(() => {});
  }, []);

  async function send(text: string) {
    const message = text.trim();

    if (!message || busy) return;

    session.current ||= crypto.randomUUID().slice(0, 24);

    setMessages((m) => [
      ...m,
      {
        mine: true,
        text: buttonLabel(message),
        time: now(),
      },
    ]);

    setInput("");
    setFailed(false);
    setBusy(true);

    try {
      const res = await fetch("/api/demo", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          session_id: session.current,
          message,
          language: language || null,
        }),
      });

      const data = await res.json();

      const replies: Reply[] =
        data.replies ??
        (data.reply ? [{ text: data.reply }] : []);

      if (!res.ok || !data.success || !replies.length) {
        throw new Error();
      }

      setMessages((m) => [
        ...m,
        ...replies.map((r) => ({
          ...r,
          mine: false,
          time: now(),
        })),
      ]);
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className={s.chat}>
      <header className={s.header}>
        <div className={s.avatar} aria-hidden="true">
          S
        </div>

        <div className={s.title}>
          <strong>Saathi</strong>
          <small>{t.tagline}</small>
        </div>

        <span>Demo</span>

        {language && (
          <select
            value={language}
            aria-label="Language / भाषा"
            onChange={(e) =>
              setLanguage(e.target.value as Language)
            }
          >
            {LANGUAGES.map((l) => (
              <option key={l.id} value={l.id}>
                {l.label}
              </option>
            ))}
          </select>
        )}
      </header>

      <section className={s.list} aria-live="polite">
        <div className={s.theirs}>
          <p>{language ? t.welcome : CHOOSE_LANGUAGE}</p>
        </div>

        {messages.length === 0 && (
          <div className={s.examples}>
            {language
              ? t.examples.map((e) => (
                  <button
                    key={e.label}
                    onClick={() => send(e.message)}
                  >
                    {e.label}
                  </button>
                ))
              : LANGUAGES.map((l) => (
                  <button
                    key={l.id}
                    onClick={() => setLanguage(l.id)}
                  >
                    {l.label}
                  </button>
                ))}
          </div>
        )}

        {messages.map((m, i) => (
          <div
            key={i}
            className={m.mine ? s.mine : s.theirs}
          >
            <p>{m.text}</p>

            {m.pdf_base64 && m.filename && (
              <a
                href={`data:application/pdf;base64,${m.pdf_base64}`}
                download={m.filename}
              >
                {language === "hi"
                  ? "PDF डाउनलोड करें"
                  : "Download PDF"}
              </a>
            )}

            <small>{m.time}</small>

            {i === messages.length - 1 &&
              m.buttons?.map((b) => (
                <button key={b} onClick={() => send(b)}>
                  {buttonLabel(b)}
                </button>
              ))}
          </div>
        ))}

        {busy && (
          <div className={s.theirs}>{t.typing}</div>
        )}

        {failed && (
          <div className={s.error} role="alert">
            {t.error}
          </div>
        )}

        <div ref={end} />
      </section>

      <button
        type="button"
        className={s.report}
        disabled={busy}
        onClick={() => send("weekly pdf")}
      >
        {language === "hi"
          ? "साप्ताहिक रिपोर्ट PDF"
          : "Get this week's PDF"}
      </button>

      <form
        className={s.form}
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          maxLength={500}
          placeholder={t.placeholder}
          aria-label="Message"
        />

        <button disabled={busy || !input.trim()}>
          {t.send}
        </button>
      </form>
    </main>
  );
}