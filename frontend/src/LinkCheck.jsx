import { useState } from "react";

const NAMES = {
  https: "HTTPS", redirects: "Redirects", tls: "Security certificate", fetch: "Page",
  domain_age: "Domain age", dns: "Email records", typosquat: "Fake domain",
  reputation: "Phishing lists",
};

// "scan" sends the link to the server: with login in the app, without it in the preview
export default function LinkCheck({ scan }) {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [report, setReport] = useState(null);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setReport(null);
    const link = url.trim();
    try {
      setReport(await scan(link.includes("://") ? link : "https://" + link));
    } catch (err) {
      setError(err instanceof TypeError ? "Cannot reach the server." : err.message);
    } finally {
      setBusy(false);
    }
  }

  const warnings = report ? report.checks.filter((c) => c.points > 0).length : 0;

  return (
    <section style={{ maxWidth: 640, margin: "0 auto", textAlign: "left" }}>
      <h2>Check a donation link</h2>
      <form onSubmit={submit} style={{ display: "flex", gap: 8 }}>
        <input value={url} onChange={(e) => setUrl(e.target.value)} required
          aria-label="Link to check" placeholder="Paste a link"
          style={{ flex: 1, minWidth: 0, padding: 8 }} />
        <button disabled={busy}>{busy ? "Checking..." : "Check"}</button>
      </form>
      <p role="alert">{error}</p>
      {report && (
        <>
          <p style={{ overflowWrap: "anywhere" }}>Checked: {report.final_url}</p>
          <strong>
            {warnings ? `${warnings} warning(s) found` : "No warnings found by these checks"}
          </strong>
          <ul style={{ listStyle: "none", padding: 0 }}>
            {report.checks.map((c) => (
              <li key={c.check} style={{
                borderLeft: `6px solid ${c.points > 0 ? "#d33" : "#888"}`,
                padding: "6px 12px", margin: "8px 0", overflowWrap: "anywhere",
              }}>
                <b>{NAMES[c.check] || c.check}</b>
                {c.points > 0 && ` (+${c.points} risk points)`}
                <div>{c.evidence}</div>
              </li>
            ))}
          </ul>
          <small>This is not a guarantee. Confirm with the charity before donating.</small>
        </>
      )}
    </section>
  );
}
