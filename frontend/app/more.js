"use client";
import { useEffect, useState } from "react";

const get = (path) => fetch("/api/more/" + path).then((r) => { if (!r.ok) throw new Error(); return r.json(); });
const post = (path, body) => fetch("/api/more/" + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then((r) => { if (!r.ok) throw new Error(); });
const LABELS = { niche: "Niche", language: "Language", audience: "Audience", goals: "Goals", channel: "Channel links" };

export function Profile() {
  const [data, setData] = useState(null);
  const [msg, setMsg] = useState("");
  useEffect(() => { get("profile").then(setData).catch(() => setMsg("Could not load your profile")); }, []);
  if (!data) return <p>{msg || "Loading…"}</p>;
  const save = (e) => { e.preventDefault(); post("profile", data).then(() => setMsg("Profile saved")).catch(() => setMsg("Could not save")); };
  return (
    <form className="card form" onSubmit={save}>
      {Object.entries(LABELS).map(([k, label]) => <label key={k}>{label}<input value={data[k]} maxLength={({ niche: 200, language: 50, audience: 300, goals: 500, channel: 300 })[k]} onChange={(e) => setData({ ...data, [k]: e.target.value })} /></label>)}
      <button className="primary">Save profile</button>
      <p role="status">{msg}</p>
    </form>
  );
}

export function Monthly() {
  const [list, setList] = useState([]);
  const [month, setMonth] = useState(new Date().toISOString().slice(0, 7));
  useEffect(() => { get("creators").then(setList).catch(() => {}); }, []);
  return (
    <section>
      <label>Month<input type="month" value={month} onChange={(e) => setMonth(e.target.value)} /></label>
      {list.map((c) => <div className="card" key={c.id}>
        <b>{c.email}</b>
        {Object.entries(LABELS).map(([k, label]) => c[k] ? <p key={k}>{label}: {c[k]}</p> : null)}
        <a href={`/report?creator=${c.id}&month=${month}`} target="_blank" rel="noreferrer">Open printable monthly report ↗</a>
      </div>)}
    </section>
  );
}

export function Updates() {
  const [list, setList] = useState([]);
  const load = () => get("notes").then(setList).catch(() => {});
  useEffect(() => { load(); }, []);
  return (
    <section>
      {!list.length && <p>No updates yet.</p>}
      {list.some((n) => !n.seen) && <button onClick={() => post("notes/read", {}).then(load)}>Mark all as read</button>}
      {list.map((n) => <div className="person" key={n.id}>{n.seen ? n.text : <b>{n.text}</b>}<small>{new Date(n.created * 1000).toLocaleString()}</small></div>)}
    </section>
  );
}
