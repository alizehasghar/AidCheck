import { useEffect, useState } from "react";
import { supabase, api } from "./lib";
import Check from "./Check";
import LinkCheck from "./LinkCheck";

function Login() {
  const [isNew, setIsNew] = useState(false);
  const [message, setMessage] = useState("");

  async function submit(e) {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.target));
    const { data, error } = isNew
      ? await supabase.auth.signUp(form)
      : await supabase.auth.signInWithPassword(form);
    if (error) setMessage(error.message);
    else if (isNew && !data.session) setMessage("Check your email to confirm.");
  }

  return (
    <>
      <h2>{isNew ? "Register" : "Log in"}</h2>
      <form onSubmit={submit}>
        <input name="email" type="email" placeholder="Email" required />
        <input name="password" type="password" placeholder="Password" minLength={8} required />
        <button>{isNew ? "Register" : "Log in"}</button>
      </form>
      <p>{message}</p>
      <button onClick={() => { setIsNew(!isNew); setMessage(""); }}>
        {isNew ? "I have an account" : "Create an account"}
      </button>
    </>
  );
}

function History() {
  const [rows, setRows] = useState([]);
  const [status, setStatus] = useState("Loading...");

  useEffect(() => {
    api("/api/history")
      .then((data) => { setRows(data); setStatus(data.length ? "" : "No checks yet."); })
      .catch((err) => setStatus(err.message));
  }, []);

  return (
    <>
      <h2>History</h2>
      <p>{status}</p>
      <ul>
        {rows.map((r) => <li key={r.id}>{r.input_masked}: {r.result}</li>)}
      </ul>
      <button onClick={() => supabase.auth.signOut()}>Log out</button>
    </>
  );
}

function Dashboard() {
  const [count, setCount] = useState(0);
  return (
    <>
      <LinkCheck scan={(url) => api("/api/scan/link", { url })} />
      <Check onChecked={() => setCount(count + 1)} />
      <History key={count} />
    </>
  );
}

export default function App() {
  const [session, setSession] = useState(null);

  useEffect(() => {
    const { data } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => data.subscription.unsubscribe();
  }, []);

  return (
    <main>
      <h1>AidCheck</h1>
      {session ? <Dashboard /> : <Login />}
    </main>
  );
}