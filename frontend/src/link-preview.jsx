// Shows only the link check screen, so no Supabase keys are needed.
import { createRoot } from "react-dom/client";
import LinkCheck from "./LinkCheck";

async function scan(url) {
  const res = await fetch("http://localhost:5000/api/scan/link", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "The check failed. Wait a minute and try again.");
  return data;
}

createRoot(document.getElementById("root")).render(<LinkCheck scan={scan} />);
