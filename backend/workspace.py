"""Creator media library and uploaded performance reports."""
import csv, io, json, os, uuid, time, math
from pathlib import Path
from datetime import date
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select, Text
from sqlalchemy.orm import Mapped, Session, mapped_column
from main import Base, User, current, admin, db, engine

router=APIRouter(prefix="/api/workspace")
ROOT=Path(os.getenv("UPLOAD_DIR","uploads"))/"workspace"
ROOT.mkdir(parents=True,exist_ok=True)

class WorkspaceItem(Base):
    __tablename__="workspace_items"
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]
    kind: Mapped[str]
    title: Mapped[str]
    platform: Mapped[str]
    filename: Mapped[str]
    original: Mapped[str]
    summary: Mapped[str]=mapped_column(Text,default="{}")
    created: Mapped[float]=mapped_column(default=time.time)

Base.metadata.create_all(engine)

def parse_report(raw):
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not {"date","title","views"}.issubset(reader.fieldnames or []):
        raise ValueError("CSV must contain date, title and views columns.")
    rows=[]
    for r in reader:
        if len(rows)>=1000: raise ValueError("Maximum 1,000 rows.")
        day=date.fromisoformat(r["date"]).isoformat()
        row={"date":day,"title":(r["title"] or "Untitled")[:160],"views":int(r["views"])}
        if row["views"]<0: raise ValueError("Views must be nonnegative.")
        for key in ["impressions","ctr","avg_seconds"]:
            val=r.get(key)
            if val not in (None,""):
                n=float(val)
                if not math.isfinite(n) or n<0 or (key=="ctr" and n>100): raise ValueError("Invalid metric value.")
                row[key]=n
        rows.append(row)
    if not rows: raise ValueError("CSV has no video rows.")
    rows.sort(key=lambda x:x["date"])
    avg=sum(x["views"] for x in rows)/len(rows)
    n=len(rows)//2
    earlier=sum(x["views"] for x in rows[:n])/n if n else None
    recent=sum(x["views"] for x in rows[n:])/(len(rows)-n)
    change=round((recent-earlier)/earlier*100,1) if earlier else None
    return {"rows":rows,"total_views":sum(x["views"] for x in rows),"average_views":round(avg,1),
            "earlier_average":round(earlier,1) if earlier is not None else None,
            "recent_average":round(recent,1),"view_change":change}

def show(item,s):
    return {"id":item.id,"kind":item.kind,"title":item.title,"platform":item.platform,
            "original":item.original,"created":item.created,"summary":json.loads(item.summary),
            "email":s.get(User,item.user_id).email}

@router.get("/items")
def items(user:User=Depends(current),s:Session=Depends(db)):
    q=select(WorkspaceItem).where(WorkspaceItem.user_id==user.id).order_by(WorkspaceItem.id.desc())
    return [show(x,s) for x in s.scalars(q)]

@router.get("/admin/items")
def all_items(_:User=Depends(admin),s:Session=Depends(db)):
    return [show(x,s) for x in s.scalars(select(WorkspaceItem).order_by(WorkspaceItem.id.desc()))]

@router.post("/items")
def upload(kind:str=Form(pattern="^(video|report)$"),title:str=Form(min_length=1,max_length=160),
           platform:str=Form(pattern="^(YouTube|Instagram|Facebook|Other)$"),file:UploadFile=File(...),
           user:User=Depends(current),s:Session=Depends(db)):
    ext=Path(file.filename or "").suffix.lower()
    allowed={".mp4",".mov",".webm"} if kind=="video" else {".csv",".pdf"}
    if ext not in allowed: raise HTTPException(400,"Choose a supported file for this section.")
    limit=100*1024*1024 if kind=="video" else 10*1024*1024
    data=file.file.read(limit+1)
    if not data or len(data)>limit: raise HTTPException(400,"File is empty or exceeds the size limit.")
    summary={}
    if kind=="report" and ext==".csv":
        try: summary=parse_report(data)
        except (ValueError,KeyError,UnicodeError,csv.Error): raise HTTPException(400,"Invalid CSV. Use the template and check metric values.")
    name=uuid.uuid4().hex+ext
    (ROOT/name).write_bytes(data)
    item=WorkspaceItem(user_id=user.id,kind=kind,title=title,platform=platform,filename=name,
                       original=Path(file.filename or name).name,summary=json.dumps(summary))
    s.add(item);s.commit()
    return show(item,s)

@router.get("/items/{iid}/file")
def file(iid:int,user:User=Depends(current),s:Session=Depends(db)):
    item=s.get(WorkspaceItem,iid)
    if not item or (item.user_id!=user.id and user.role!="admin"): raise HTTPException(404,"File not found")
    return FileResponse(ROOT/item.filename,filename=item.original,content_disposition_type="inline")
