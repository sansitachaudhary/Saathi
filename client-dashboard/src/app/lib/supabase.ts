import "server-only";

import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import { connection } from "next/server";

/** Supabase for server code. The login is kept in cookies. */
export async function getSupabase() {
  await connection(); // checking a login reads the clock, so never do it ahead of a request
  const store = await cookies();
  return createServerClient(process.env.SUPABASE_URL!, process.env.SUPABASE_ANON_KEY!, {
    cookies: {
      getAll: () => store.getAll(),
      setAll(items) {
        try {
          items.forEach(({ name, value, options }) => store.set(name, value, options));
        } catch {
          // Pages can't set cookies while rendering; src/proxy.ts refreshes them instead.
        }
      },
    },
  });
}
