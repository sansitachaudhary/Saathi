"use client";

import Link from "next/link";
import { useActionState } from "react";

import { login } from "./actions";
import s from "./login.module.css";

export default function LoginPage() {
  const [error, action, pending] = useActionState(login, "");

  return (
    <main className={s.page}>
      <section className={s.intro}>
        <div className={s.brand}>
          <span className={s.mark}>S</span>
          saathi.
        </div>

        <div>
          <h1>Help a first-time entrepreneur take the next step.</h1>
          <ul>
            <li>See requests from founders who asked for a mentor</li>
            <li>Only what the founder agreed to share</li>
            <li>Accept, guide and close requests in one place</li>
          </ul>
        </div>

        <p className={s.tagline}>Your partner in progress</p>
      </section>

      <section className={s.side}>
        <form action={action} className={s.form}>
          <div>
            <h2>Mentor login</h2>
            <p>For approved Saathi mentors only.</p>
          </div>

          <label>
            Email
            <input type="email" name="email" autoComplete="username" required />
          </label>

          <label>
            Password
            <input type="password" name="password" autoComplete="current-password" required />
          </label>

          {error && <p className={s.error} role="alert">{error}</p>}

          <button type="submit" disabled={pending}>
            {pending ? "Logging in..." : "Log in"}
          </button>

          <p className={s.demo}>
            Starting a business? <Link href="/demo">Chat with Saathi</Link>
          </p>
        </form>
      </section>
    </main>
  );
}
