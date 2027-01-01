import { useState } from "react";
import { api } from "./lib";

const MESSAGES = {
  verified: "Matches a verified charity",
  reported: "Reported as a scam. Do not send money.",
  not_in_registry: "Not in our registry. This is unverified, so confirm it with the charity first.",
  invalid: "This is not a valid payment detail. Check for typing mistakes.",
};

export default function Check({ onChecked }) {
  const [value, setValue] = useState("");
  const [result, setResult] = useState("");

  async function submit(e) {
    e.preventDefault();
    setResult("Checking...");
    try {
      const r = await api("/api/payments/check", { value });
      setResult(MESSAGES[r.status] + (r.charity ? `: ${r.charity}` : ""));
      onChecked();
    } catch (err) {
      setResult(err.message);
    }
  }

  return (
    <>
      <h2>Check a payment detail</h2>
      <form onSubmit={submit}>
        <input value={value} onChange={(e) => setValue(e.target.value)}
          placeholder="IBAN, account, wallet or crypto address" required />
        <button>Check</button>
      </form>
      <p>{result}</p>
    </>
  );
}