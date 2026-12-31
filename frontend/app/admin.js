"use client";
import { useEffect, useState } from "react";

async function call(url, body) {
  const r = await fetch(url, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Check the value and try again");
  return data;
}

export function Creators() {
  const [data, setData] = useState({ creators: [], log: [] });
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("all");
  const [open, setOpen] = useState(null);
  const [msg, setMsg] = useState("");
  const load = () => call("/api/manage").then(setData).catch((x) => setMsg(x.message));
  useEffect(() => { load(); }, []);
  const act = (id, body, note) => call("/api/manage/" + id, body).then(() => { setMsg(note); load(); }).catch((x) => setMsg(x.message));
  const all = data.creators;
  const tests = { all: () => true, waiting: (c) => c.open > 0, nocredit: (c) => !c.credits, blocked: (c) => c.blocked };
  const names = { all: "All creators", waiting: "Waiting for you", nocredit: "No credits", blocked: "Blocked" };
  const shown = all.filter((c) => tests[filter](c) && c.email.includes(query.toLowerCase()));
  return (
    <section>
      <div className="summary">{Object.keys(names).map((k) => (
        <button key={k} aria-pressed={filter === k} onClick={() => setFilter(k)}><b>{all.filter(tests[k]).length}</b>{names[k]}</button>
      ))}</div>
      <input className="search" placeholder="Search by email" aria-label="Search creators" value={query} onChange={(e) => setQuery(e.target.value)} />
      <p role="status">{msg}</p>
      {!shown.length && <p>No creators match this view.</p>}
      {shown.map((c) => (
        <div className="person" key={c.id}>
          <div className="head">
            <div><b>{c.email}</b><small>{c.credits} credits, {c.open} open requests, {c.done} tips done</small></div>
            {c.blocked && <span className="badge">Blocked</span>}
            <button aria-expanded={open === c.id} onClick={() => setOpen(open === c.id ? null : c.id)}>Manage</button>
          </div>
          {open === c.id && <div className="tools">
            <form className="row" onSubmit={(e) => { e.preventDefault(); act(c.id, { credits: Number(e.target.n.value) }, "Credits updated"); e.target.reset(); }}>
              <input name="n" type="number" min={-100} max={100} required placeholder="+5 or -1" aria-label="Credits to add or remove" />
              <button>Update credits</button>
            </form>
            <form className="row" onSubmit={(e) => { e.preventDefault(); act(c.id, { password: e.target.p.value }, "Password reset. Share it with the creator privately."); e.target.reset(); }}>
              <input name="p" type="password" minLength={8} required placeholder="New temporary password" aria-label="New password" />
              <button>Reset password</button>
            </form>
            <button className={c.blocked ? "" : "danger"} onClick={() => act(c.id, { blocked: !c.blocked }, c.blocked ? "Creator unblocked" : "Creator blocked")}>{c.blocked ? "Unblock creator" : "Block creator"}</button>
          </div>}
        </div>
      ))}
    </section>
  );
}

export function Activity() {
  const [log, setLog] = useState([]);
  const [msg, setMsg] = useState("");
  useEffect(() => { call("/api/manage").then((d) => setLog(d.log)).catch((x) => setMsg(x.message)); }, []);
  return (
    <section>
      <p role="status">{msg}</p>
      {!log.length && <p>No admin actions recorded yet.</p>}
      {log.map((x) => <div className="person" key={x.id}>{x.text}<small>{new Date(x.created * 1000).toLocaleString()}</small></div>)}
    </section>
  );
}

export function Account() {
  const [msg, setMsg] = useState("");
  function save(e) {
    e.preventDefault();
    const form = e.target;
    call("/api/account/password", Object.fromEntries(new FormData(form)))
      .then(() => { form.reset(); setMsg("Password changed"); })
      .catch((x) => setMsg(x.message));
  }
  return (
    <form className="card form" onSubmit={save}>
      <label>Current password<input name="old" type="password" required /></label>
      <label>New password (8 or more characters)<input name="new" type="password" minLength={8} required /></label>
      <button className="primary">Change password</button>
      <p role="status">{msg}</p>
    </form>
  );
}
