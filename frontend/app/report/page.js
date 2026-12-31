"use client";
import { useEffect, useState } from "react";

const metrics = [
  ["videos", "Videos"], ["views", "Total views"], ["impressions", "Avg. impressions"],
  ["ctr", "Avg. CTR (%)"], ["avg_seconds", "Avg. watch seconds"]
];
const number = (n) => n == null ? "—" : Number(n).toLocaleString("en-IN");

export default function Report() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const creator = params.get("creator"), month = params.get("month");
    if (!/^\d+$/.test(creator || "") || !/^\d{4}-\d{2}$/.test(month || "")) {
      setError("Choose a creator and month from Profiles and reports.");
      return;
    }
    fetch(`/api/monthly-report/${creator}?month=${month}`)
      .then((r) => { if (!r.ok) throw new Error("Report could not be loaded. Check your login and month."); return r.json(); })
      .then(setData).catch((e) => setError(e.message));
  }, []);
  if (error) return <main className="print-report"><p role="alert">{error}</p></main>;
  if (!data) return <main className="print-report">Loading report…</main>;
  return <main className="print-report">
    <div className="print-actions"><button onClick={() => window.print()}>Print / Save as PDF</button></div>
    <header><p>CreatorPulse · Monthly client report</p><h1>{data.month}</h1><p>{data.email}</p></header>
    <section><h2>Performance overview</h2>
      <table><thead><tr><th>Metric</th><th>{data.previous_month}</th><th>{data.month}</th></tr></thead>
        <tbody>{metrics.map(([key, label]) => <tr key={key}><th>{label}</th>
          <td>{data.previous.videos ? number(data.previous[key]) : "—"}</td>
          <td>{data.current.videos ? number(data.current[key]) : "—"}</td></tr>)}</tbody></table>
      <p>Based on uploaded CSV video dates. Averages are calculated across rows with the metric present. Missing data is shown as —.</p>
    </section>
    <section><h2>Top videos this month</h2>
      {data.top_videos.length ? <ol>{data.top_videos.map((v, i) => <li key={i}>{v.title} · {v.platform} · {number(v.views)} views</li>)}</ol> : <p>No dated video data for this month.</p>}
    </section>
    <section><h2>Reviews and requests this month</h2>
      {data.cases.length ? <ul>{data.cases.map((c, i) => <li key={i}>{c.kind} · {c.platform} · {c.status}{c.reply && ` — ${c.reply}`}</li>)}</ul> : <p>No requests recorded.</p>}
    </section>
    <section><h2>Growth recommendations</h2><p>Current status of all recommendations.</p>
      {data.recommendations.length ? <ul>{data.recommendations.map((t, i) => <li key={i}>{t.text} · {t.status}</li>)}</ul> : <p>No recommendations recorded.</p>}
    </section>
    <footer>Changes in views do not establish that recommendations caused growth.</footer>
    <style jsx global>{`
      .print-report{max-width:850px;margin:32px auto;padding:32px;background:#fff;color:#172334;border-radius:12px}
      .print-report header{border-bottom:3px solid #287a9d;padding-bottom:16px}
      .print-report h1,.print-report h2,.print-report p,.print-report li,.print-report th,.print-report td{color:#172334}
      .print-report section{margin:24px 0}.print-report table{width:100%;border-collapse:collapse}
      .print-report th,.print-report td{text-align:left;padding:9px;border-bottom:1px solid #cbd5e1}
      .print-report footer{font-size:12px}.print-actions{margin-bottom:20px}
      @media print{body{background:white!important}.print-report{margin:0;padding:0;max-width:none;border-radius:0}.print-actions{display:none!important}.print-report h2{break-after:avoid}.print-report tr{break-inside:avoid}}
    `}</style>
  </main>;
}
