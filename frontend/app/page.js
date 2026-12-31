"use client";
import { useEffect, useState } from "react";
import { Cases, YouTube } from "./work";
import { Growth } from "./growth";
import { Workspace } from "./workspace";

async function api(path, body) {
  const r = await fetch("/api/" + path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Check your email and use a password of 8 or more characters");
  return data;
}

export default function Page() {
  const [user, setUser] = useState(undefined);
  useEffect(() => { api("me").then(setUser).catch(() => setUser(null)); }, []);
  if (user === undefined) return <p className="center">Loading…</p>;
  if (!user) return <Auth onDone={setUser} />;
  const logout = () => api("logout", {}).then(() => setUser(null));
  return user.role === "admin" ? <Admin logout={logout} /> : <Dashboard user={user} logout={logout} />;
}

function Auth({ onDone }) {
  const [signup, setSignup] = useState(false);
  const [error, setError] = useState("");
  function submit(e) {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.target));
    api(signup ? "signup" : "login", body).then(onDone).catch((x) => setError(x.message));
  }
  return (
    <form className="auth card" onSubmit={submit}>
      <h1>CreatorPulse</h1>
      <p>{signup ? "Create your creator account" : "Log in to your dashboard"}</p>
      <label>Email<input name="email" type="email" required /></label>
      <label>Password<input name="password" type="password" minLength={8} required /></label>
      {error && <p role="alert" className="error">{error}</p>}
      <button className="primary">{signup ? "Create account" : "Log in"}</button>
      <button type="button" onClick={() => { setSignup(!signup); setError(""); }}>
        {signup ? "I already have an account" : "Create a creator account"}
      </button>
    </form>
  );
}

function Shell({ nav, logout, children }) {
  return (
    <div className="shell">
      <aside>
        <strong>CreatorPulse</strong>
        {nav.map(([name, id]) => <a key={id} href={"#" + id}>{name}</a>)}
        <button onClick={logout}>Log out</button>
      </aside>
      <main>{children}</main>
    </div>
  );
}

function Dashboard({ user, logout }) {
  return (
    <Shell nav={[["Media library", "media"], ["Performance reports", "performance"], ["YouTube", "youtube"], ["Growth plan", "growth"], ["Reviews and strikes", "requests"]]} logout={logout}>
      <h1>Dashboard</h1>
      <p>{user.email}, {user.credits} review credit{user.credits === 1 ? "" : "s"}</p>
      <Workspace />
      <YouTube />
      <Growth />
      <Cases />
    </Shell>
  );
}

function Admin({ logout }) {
  const [list, setList] = useState([]);
  const [error, setError] = useState("");
  const load = () => api("admin/creators").then(setList).catch((x) => setError(x.message));
  useEffect(() => { load(); }, []);
  const change = (id, body) => api("admin/creators/" + id, body).then(load).catch((x) => setError(x.message));
  return (
    <Shell nav={[["Admin workspace", "workspace-admin"], ["Creator videos", "media"], ["Performance reports", "performance"], ["Creators", "creators"], ["Growth plan", "growth"], ["Requests", "requests"]]} logout={logout}>
      <h1 id="creators">Creators</h1>
      <p>{list.length} signed up, {list.filter((c) => c.blocked).length} blocked</p>
      {error && <p role="alert" className="error">{error}</p>}
      {!list.length && <p>No creators yet. New signups appear here.</p>}
      {list.map((c) => (
        <div className="card creator" key={c.id}>
          <div>{c.email}<small>{c.credits} credits{c.blocked ? ", blocked" : ""}</small></div>
          <div className="row">
            <button onClick={() => change(c.id, { add_credits: 1 })}>Add 1 credit</button>
            <button onClick={() => change(c.id, { blocked: !c.blocked })}>{c.blocked ? "Unblock" : "Block"}</button>
          </div>
        </div>
      ))}
    <Workspace isAdmin />
    <Growth isAdmin />
    <Cases isAdmin />
    </Shell>
  );
}
