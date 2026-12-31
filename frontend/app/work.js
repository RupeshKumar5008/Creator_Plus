"use client";
import { useEffect, useState } from "react";

async function call(url, options) {
  const r = await fetch(url, options);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Request failed. Check the form and try again");
  return data;
}

export function YouTube() {
  const [d, setD] = useState(null);
  const [msg, setMsg] = useState("");
  function load(e) {
    e.preventDefault(); setMsg("Loading…"); setD(null);
    const q = new URLSearchParams(new FormData(e.target));
    call("/api/youtube?" + q).then((x) => { setD(x); setMsg(""); }).catch((x) => setMsg(x.message));
  }
  return (
    <section id="youtube" className="card">
      <h2>YouTube channel</h2>
      <form className="row" onSubmit={load}><input name="handle" placeholder="@channelhandle" aria-label="Channel handle" required /><button>Show numbers</button></form>
      <p role="status">{msg}</p>
      {d && <>
        <p><b>{d.name}</b>: {d.subscribers.toLocaleString()} subscribers, {d.views.toLocaleString()} total views</p>
        {d.tips.map((t) => <p className="note" key={t}>{t}</p>)}
        {d.videos.map((v, i) => <p key={i}>{v.title}: {v.views.toLocaleString()} views</p>)}
      </>}
    </section>
  );
}

export function Cases({ isAdmin }) {
  const [list, setList] = useState([]);
  const [kind, setKind] = useState("review");
  const [msg, setMsg] = useState("");
  const load = () => call("/api/cases").then(setList).catch((x) => setMsg(x.message));
  useEffect(() => { load(); }, []);
  function send(e) {
    e.preventDefault(); const form = e.target; setMsg("Sending…");
    call("/api/cases", { method: "POST", body: new FormData(form) })
      .then(() => { form.reset(); setKind("review"); setMsg("Sent. Reload the page to see your credit balance."); load(); })
      .catch((x) => setMsg(x.message));
  }
  function reply(e, id) {
    e.preventDefault();
    call("/api/cases/" + id, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.fromEntries(new FormData(e.target))) })
      .then(() => { setMsg("Reply saved"); load(); }).catch((x) => setMsg(x.message));
  }
  return (
    <section id="requests">
      <h2>{isAdmin ? "Reviews and strike cases" : "Video reviews and strike help"}</h2>
      {!isAdmin && <form className="card form" onSubmit={send}>
        <label>I need<select name="kind" value={kind} onChange={(e) => setKind(e.target.value)}><option value="review">A video review (1 credit)</option><option value="strike">Help with a strike</option></select></label>
        <label>Platform<select name="platform"><option>YouTube</option><option>Instagram</option><option>Facebook</option></select></label>
        <label>{kind === "review" ? "Caption and goal" : "What happened, and the appeal deadline"}<textarea name="details" minLength={5} rows={4} required /></label>
        <label>{kind === "review" ? "Video (under 100 MB)" : "Screenshot of the notice (optional)"}<input type="file" name="file" required={kind === "review"} /></label>
        {kind === "strike" && <label>Appeal deadline (if the notice shows one)<input type="date" name="deadline" /></label>}
        <button className="primary">Send request</button>
      </form>}
      <p role="status">{msg}</p>
      {!list.length && <p>No requests yet.</p>}
      {list.map((c) => <div className="card" key={c.id}>
        <b>{c.kind === "review" ? "Video review" : "Strike help"}, {c.platform}: {c.status}</b>
        {isAdmin && <p>{c.email}</p>}
        {c.deadline && <p className="error">Appeal by {c.deadline}</p>}
        <p className="pre">{c.details}</p>
        {c.file && <a href={`/api/cases/${c.id}/file`} target="_blank">Open file</a>}
        {isAdmin ? <form className="form" onSubmit={(e) => reply(e, c.id)}>
          <select name="status" defaultValue={c.status} aria-label="Status">{["Received", "Reviewing", "Appeal prepared", "Submitted", "Resolved", "Rejected"].map((x) => <option key={x}>{x}</option>)}</select>
          <textarea name="reply" defaultValue={c.reply} rows={5} aria-label="Report or reply" placeholder="Write the report, advice or appeal draft" />
          <button>Save reply</button>
        </form> : c.reply && <p className="pre note">{c.reply}</p>}
      </div>)}
    </section>
  );
}
