import { createClient } from "@supabase/supabase-js";

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_KEY
);

export async function api(path) {
  const { data } = await supabase.auth.getSession();
  const res = await fetch(import.meta.env.VITE_API_URL + path, {
    headers: { Authorization: `Bearer ${data.session?.access_token}` },
  });
  const json = await res.json();
  if (!res.ok) throw new Error(json.error || "Request failed");
  return json;
}