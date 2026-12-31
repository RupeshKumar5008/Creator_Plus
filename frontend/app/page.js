"use client";
import { useEffect, useState } from "react";
import { Cases, YouTube } from "./work";
import { Growth } from "./growth";
import { Workspace } from "./workspace";
import { Progress } from "./insights";
import { Monthly, Profile, Updates } from "./more";
import { Account, Activity, Creators } from "./admin";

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
  return user.role === "admin" ? <Admin user={user} logout={logout} /> : <Dashboard user={user} logout={logout} />;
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

function Shell({ tabs, user, logout }) {
  const [active, setActive] = useState(tabs[0][0]);
  return (
    <div className="shell">
      <aside>
        <div className="brand">
          <svg viewBox="0 0 40 24" aria-hidden="true"><path d="M1 13h9l4-10 7 18 5-12 3 4h10" /></svg>
          CreatorPulse
        </div>
        <nav>{tabs.map(([name]) => <button key={name} aria-current={active === name ? "page" : undefined} onClick={() => setActive(name)}>{name}</button>)}</nav>
        <div className="who">{user.email}<button onClick={logout}>Log out</button></div>
      </aside>
      <main>
        <h1>{active}</h1>
        {tabs.find(([name]) => name === active)[1]}
      </main>
    </div>
  );
}

function Dashboard({ user, logout }) {
  return <Shell user={user} logout={logout} tabs={[
    ["Growth plan", <><p>{user.credits} review credit{user.credits === 1 ? "" : "s"} available</p><Growth /></>],
    ["Videos and reports", <Workspace />],
    ["Reviews and strikes", <Cases />],
    ["Progress", <Progress />],
    ["YouTube", <YouTube />],
    ["Updates", <Updates />],
    ["Profile", <Profile />],
    ["Monthly report", <Monthly />],
    ["Account", <Account />],
  ]} />;
}

function Admin({ user, logout }) {
  return <Shell user={user} logout={logout} tabs={[
    ["Creators", <Creators />],
    ["Reviews and strikes", <Cases isAdmin />],
    ["Growth plans", <Growth isAdmin />],
    ["Videos and reports", <Workspace isAdmin />],
    ["Progress", <Progress isAdmin />],
    ["Profiles and reports", <Monthly />],
    ["Activity", <Activity />],
    ["Account", <Account />],
  ]} />;
}
