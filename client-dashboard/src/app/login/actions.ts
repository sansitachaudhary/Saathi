"use server";

import { redirect } from "next/navigation";

import { getSupabase } from "../lib/supabase";

export async function login(_previous: string, form: FormData): Promise<string> {
  if (!process.env.SUPABASE_URL || !process.env.SUPABASE_ANON_KEY) {
    return "Login is not set up yet.";
  }
  const supabase = await getSupabase();
  const { error } = await supabase.auth.signInWithPassword({
    email: String(form.get("email") ?? ""),
    password: String(form.get("password") ?? ""),
  });
  if (error) {
    return error.code === "invalid_credentials"
      ? "Wrong email or password."
      : "Could not log in. Please try again.";
  }
  redirect("/handoffs");
}

export async function logout() {
  const supabase = await getSupabase();
  await supabase.auth.signOut({ scope: "local" });
  redirect("/login");
}
