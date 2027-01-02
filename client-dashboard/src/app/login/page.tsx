"use client";

import { useActionState } from "react";

import { login } from "./actions";

export default function LoginPage() {
  const [error, action, pending] = useActionState(login, "");

  return (
    <main className="login-page">
      <section className="panel">
        <h1>Saathi Mentor Login</h1>
        <p className="muted-text">For approved Saathi mentors only.</p>
        <form action={action} className="login-form">
          <label>
            Email
            <input type="email" name="email" autoComplete="username" required />
          </label>
          <label>
            Password
            <input type="password" name="password" autoComplete="current-password" required />
          </label>
          {error && <p className="error-message" role="alert">{error}</p>}
          <button type="submit" className="primary-button" disabled={pending}>
            {pending ? "Logging in..." : "Log in"}
          </button>
        </form>
      </section>
    </main>
  );
}
