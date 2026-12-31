"use client";
import { useEffect, useState } from "react";

async function call(url, body) {
  const r = await fetch(url, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Request failed. Check the form and try again");
  return data;
}

export function Growth({ isAdmin }) {
  const [tips, setTips] = useState([]);
  const [creators, setCreators] = useState([]);
  const [text, setText] = useState("");
  const [msg, setMsg] = useState("");
  const fail = (x) => setMsg(x.message);
  const load = () => call("/api/tips").then(setTips).catch(fail);
  useEffect(() => { load(); if (isAdmin) call("/api/admin/creators").then(setCreators).catch(fail); }, []);
  const values = (form) => Object.fromEntries(new FormData(form));
  function draft(e) {
    e.preventDefault(); setMsg("Writing draft…");
    call("/api/draft", values(e.target)).then((d) => { setText(d.text); setMsg("Check and edit the draft before sending"); }).catch(fail);
  }
  function send(e) {
    e.preventDefault();
    call("/api/tips", { user_id: Number(values(e.target).user_id), text }).then(() => { setText(""); setMsg("Sent"); load(); }).catch(fail);
  }
  function save(e, id) {
    e.preventDefault();
    call("/api/tips/" + id, values(e.target)).then(() => { setMsg("Progress saved"); load(); }).catch(fail);
  }
  const done = tips.filter((t) => t.status === "Done").length;
  return (
    <section id="growth">
      <h2>Growth plan</h2>
      <p>{done} of {tips.length} recommendations done</p>
      {isAdmin && <div className="card">
        <form className="form" onSubmit={draft}>
          <select name="language" aria-label="Language"><option>English</option><option>Hindi</option></select>
          <textarea name="context" rows={4} minLength={10} required aria-label="About the channel" placeholder="Niche, audience, recent video titles and views, goal" />
          <button>Write AI draft</button>
        </form>
        <form className="form" onSubmit={send}>
          <select name="user_id" required aria-label="Creator">{creators.map((c) => <option key={c.id} value={c.id}>{c.email}</option>)}</select>
          <textarea rows={7} value={text} onChange={(e) => setText(e.target.value)} required aria-label="Recommendations" placeholder="One recommendation per line" />
          <button className="primary">Send recommendations</button>
        </form>
      </div>}
      <p role="status">{msg}</p>
      {tips.map((t) => <div className="card" key={t.id}>
        <p>{t.text}</p>
        {isAdmin ? <p>{t.email}: {t.status}{t.planned && `, planned ${t.planned}`} {t.video}</p> :
          <form className="row" onSubmit={(e) => save(e, t.id)}>
            <select name="status" defaultValue={t.status} aria-label="Status" style={{ width: "auto" }}>{["Suggested", "Planned", "Done", "Skipped"].map((x) => <option key={x}>{x}</option>)}</select>
            <input type="date" name="planned" defaultValue={t.planned} aria-label="Planned date" />
            <input name="video" defaultValue={t.video} placeholder="YouTube video link" aria-label="Video link" />
            <button>Save</button>
          </form>}
        {t.views !== null && <p className="note">{t.views.toLocaleString()} views at the last update</p>}
      </div>)}
    </section>
  );
}
