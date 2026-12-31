"use client";
import { useEffect, useState } from "react";

async function call(url, body) {
  const r = await fetch(url, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Request failed. Try again");
  return data;
}

function Card({ row, isAdmin }) {
  const [text, setText] = useState("");
  const [language, setLanguage] = useState("English");
  const [msg, setMsg] = useState("");
  const fail = (x) => setMsg(x.message);
  function write() {
    setMsg("Reading the report…");
    call("/api/insights/draft", { item: row.item, language }).then((d) => { setText(d.text); setMsg("Check and edit before sending"); }).catch(fail);
  }
  function send() {
    call("/api/tips", { user_id: row.user_id, text }).then(() => { setText(""); setMsg("Sent to the growth plan"); }).catch(fail);
  }
  return (
    <div className="card">
      <b>{isAdmin ? `${row.email}, ${row.platform}` : row.platform}</b>
      <p>{row.done} recommendations done so far (all platforms)</p>
      {row.after_count ? <div className="tablewrap"><table>
        <thead><tr><th>Measure</th><th>Before ({row.before_count} videos)</th><th>After ({row.after_count} videos)</th><th>Change</th></tr></thead>
        <tbody>{row.metrics.map((m) => <tr key={m.name}><td>{m.name}</td><td>{m.before ?? "—"}</td><td>{m.after ?? "—"}</td>
          <td>{m.before && m.after !== null ? `${((m.after - m.before) / m.before * 100).toFixed(1)}%` : "—"}</td></tr>)}</tbody>
      </table></div> : <p>Upload a newer CSV with videos dated after the previous report to see a comparison.</p>}
      <p className="note">A change does not prove the advice caused it. Compare videos over the same number of days.</p>
      {isAdmin && <div className="form">
        <select value={language} onChange={(e) => setLanguage(e.target.value)} aria-label="Language"><option>English</option><option>Hindi</option></select>
        <button onClick={write}>Draft advice from latest report</button>
        {text && <><textarea rows={7} value={text} onChange={(e) => setText(e.target.value)} aria-label="Recommendations" /><button className="primary" onClick={send}>Send recommendations</button></>}
        <p role="status">{msg}</p>
      </div>}
    </div>
  );
}

export function Progress({ isAdmin }) {
  const [rows, setRows] = useState(null);
  const [msg, setMsg] = useState("");
  useEffect(() => { call("/api/insights").then(setRows).catch((x) => setMsg(x.message)); }, []);
  if (!rows) return <p role="status">{msg || "Loading…"}</p>;
  if (!rows.length) return <p>No CSV reports yet. Upload one under Videos and reports.</p>;
  return rows.map((r) => <Card key={r.item} row={r} isAdmin={isAdmin} />);
}
