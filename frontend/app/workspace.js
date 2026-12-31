"use client";
import {useEffect,useState} from "react";

async function call(path,options){
  const r=await fetch("/api/workspace/"+path,options);
  const d=await r.json().catch(()=>({}));
  if(!r.ok)throw new Error(typeof d.detail==="string"?d.detail:"Request failed.");
  return d;
}
const template="date,title,views,impressions,ctr,avg_seconds\n2026-12-01,Market vlog,1200,18000,6.7,95\n2026-12-05,Travel vlog,1500,21000,7.1,110\n2026-12-10,Village vlog,2100,25000,8.4,125\n2026-12-15,Food vlog,2400,28000,8.6,130\n";
function downloadTemplate(){
  const url=URL.createObjectURL(new Blob([template],{type:"text/csv"}));
  const a=document.createElement("a");a.href=url;a.download="creatorpulse-report-template.csv";a.click();URL.revokeObjectURL(url);
}
function Report({item}){
  const s=item.summary, rows=s.rows||[],max=Math.max(1,...rows.map(x=>x.views));
  if(!rows.length)return <p className="note">PDF attachment saved. Upload a CSV to calculate charts and comparisons.</p>;
  return <div>
    <div className="stats">
      <div className="card">Total views<b>{s.total_views.toLocaleString()}</b></div>
      <div className="card">Average views<b>{s.average_views.toLocaleString()}</b></div>
      <div className="card">View change<b>{s.view_change===null?"—":s.view_change+"%"}</b></div>
    </div>
    <p className="note">{s.view_change===null?"Add at least two videos for a comparison.":s.view_change<0?"Recent average views declined. Review topics, titles and traffic sources.":"Recent average views increased. Review which topics and formats contributed."} Compare videos over equal measurement windows.</p>
    <div className="bars">{rows.map((v,i)=><div key={i} className="barrow"><span>{v.title}</span><div><i style={{width:(v.views/max*100)+"%"}}/></div><b>{v.views.toLocaleString()}</b></div>)}</div>
    <details><summary>View all metrics</summary><div className="tablewrap"><table><thead><tr><th>Date</th><th>Title</th><th>Views</th><th>Impressions</th><th>CTR %</th><th>Avg seconds</th></tr></thead><tbody>{rows.map((v,i)=><tr key={i}><td>{v.date}</td><td>{v.title}</td><td>{v.views}</td><td>{v.impressions??"—"}</td><td>{v.ctr??"—"}</td><td>{v.avg_seconds??"—"}</td></tr>)}</tbody></table></div></details>
  </div>;
}
export function Workspace({isAdmin=false}){
  const [items,setItems]=useState([]),[msg,setMsg]=useState(""),[busy,setBusy]=useState(false);
  const load=()=>call(isAdmin?"admin/items":"items").then(setItems).catch(e=>setMsg(e.message));
  useEffect(()=>{load()},[isAdmin]);
  async function upload(e,kind){
    e.preventDefault();const form=e.currentTarget;setBusy(true);setMsg("Uploading…");
    const data=new FormData(form);data.set("kind",kind);
    try{await call("items",{method:"POST",body:data});form.reset();setMsg(kind==="video"?"Video saved to your library.":"Report saved.");await load()}
    catch(err){setMsg(err.message)}finally{setBusy(false)}
  }
  const videos=items.filter(x=>x.kind==="video"),reports=items.filter(x=>x.kind==="report");
  const form=kind=><form className="card form" onSubmit={e=>upload(e,kind)}>
    <label>Title<input name="title" required maxLength={160}/></label>
    <label>Platform<select name="platform"><option>YouTube</option><option>Instagram</option><option>Facebook</option><option>Other</option></select></label>
    <label>{kind==="video"?"Video file (up to 100 MB)":"Report file (CSV or PDF, up to 10 MB)"}
      <input name="file" type="file" accept={kind==="video"?".mp4,.mov,.webm":".csv,.pdf"} required/></label>
    <button className="primary" disabled={busy}>Upload {kind==="video"?"video":"report"}</button>
  </form>;
  return <>
    <p role="status">{msg}</p>
    {isAdmin&&<section id="workspace-admin" className="card"><h2>Admin workspace</h2>
      <div className="stats"><div className="card">Uploaded videos<b>{videos.length}</b></div><div className="card">Performance reports<b>{reports.length}</b></div></div>
      <p>Review creator uploads and performance reports below.</p><button onClick={load}>Refresh workspace</button>
    </section>}
    <section id="media"><h2>{isAdmin?"All creator videos":"Media library"}</h2>
      {!isAdmin&&<>{form("video")}<p className="note">Videos are stored in CreatorPulse. Publishing to YouTube, Instagram or Facebook is not connected.</p></>}
      {!videos.length&&<p>No videos uploaded yet.</p>}
      {videos.map(v=><article className="card" key={v.id}><h3>{v.title}</h3><p>{v.platform}{isAdmin?" · "+v.email:""}</p><video controls preload="metadata" className="media-preview" src={"/api/workspace/items/"+v.id+"/file"}/></article>)}
    </section>
    <section id="performance"><h2>{isAdmin?"All performance reports":"Performance reports"}</h2>
      {!isAdmin&&<>{form("report")}<p>CSV columns include date, title, views and optional impressions, ctr and avg_seconds.</p><button onClick={downloadTemplate}>Download CSV template</button></>}
      {!reports.length&&<p>No reports uploaded yet.</p>}
      {reports.map(r=><article className="card" key={r.id}><h3>{r.title}</h3><p>{r.platform}{isAdmin?" · "+r.email:""}</p>
        <a href={"/api/workspace/items/"+r.id+"/file"} target="_blank" rel="noreferrer">Open original report ↗</a>
        <Report item={r}/>
      </article>)}
    </section>
  </>;
}
