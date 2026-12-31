import json, os, time, uuid
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import inspect, select, text, update, Text
from sqlalchemy.orm import Mapped, Session, mapped_column
from main import Base, User, admin, current, db, engine

UPLOADS = Path(os.getenv("UPLOAD_DIR", "uploads")); UPLOADS.mkdir(parents=True, exist_ok=True)
router = APIRouter(prefix="/api")

class Case(Base):
    __tablename__ = "cases"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    kind: Mapped[str]
    platform: Mapped[str]
    details: Mapped[str] = mapped_column(Text)
    file: Mapped[str] = mapped_column(default="")
    status: Mapped[str] = mapped_column(default="Received")
    reply: Mapped[str] = mapped_column(Text, default="")
    created: Mapped[float] = mapped_column(default=time.time)
    deadline: Mapped[str] = mapped_column(default="")

Base.metadata.create_all(engine)
if "deadline" not in [c["name"] for c in inspect(engine).get_columns("cases")]:
    with engine.begin() as con:
        con.execute(text("ALTER TABLE cases ADD COLUMN deadline VARCHAR DEFAULT ''"))

def show(c, s):
    return {"id": c.id, "kind": c.kind, "platform": c.platform, "details": c.details, "file": bool(c.file),
            "status": c.status, "deadline": c.deadline, "reply": c.reply, "email": s.get(User, c.user_id).email}

@router.get("/cases")
def cases(user: User = Depends(current), s: Session = Depends(db)):
    q = select(Case).order_by(Case.id.desc())
    if user.role != "admin":
        q = q.where(Case.user_id == user.id)
    urgent = lambda c: (c.status in ("Resolved", "Rejected") or not c.deadline, c.deadline)
    return [show(c, s) for c in sorted(s.scalars(q), key=urgent)]

@router.post("/cases")
def create(kind: str = Form(pattern="^(review|strike)$"), platform: str = Form(pattern="^(YouTube|Instagram|Facebook)$"),
           details: str = Form(min_length=5, max_length=3000), file: UploadFile | None = File(None), deadline: str = Form("", max_length=10),
           user: User = Depends(current), s: Session = Depends(db)):
    if user.role != "creator":
        raise HTTPException(403, "Only creators can send requests")
    name = ""
    if file and file.filename:
        ext = Path(file.filename).suffix.lower()
        if ext not in ({".mp4", ".mov", ".webm"} if kind == "review" else {".png", ".jpg", ".jpeg", ".pdf"}):
            raise HTTPException(400, "Videos: mp4, mov, webm. Strike proof: png, jpg, pdf")
        data = file.file.read(100 * 1024 * 1024 + 1)
        if len(data) > 100 * 1024 * 1024:
            raise HTTPException(400, "The file must be under 100 MB")
        name = uuid.uuid4().hex + ext
    elif kind == "review":
        raise HTTPException(400, "Choose a video")
    if kind == "review":
        paid = s.execute(update(User).where(User.id == user.id, User.credits > 0).values(credits=User.credits - 1))
        if not paid.rowcount:
            raise HTTPException(400, "You have no review credits left")
    if name:
        (UPLOADS / name).write_bytes(data)
    s.add(Case(user_id=user.id, kind=kind, platform=platform, details=details, file=name, deadline=deadline if kind == "strike" else "")); s.commit()
    return {}

@router.get("/cases/{cid}/file")
def download(cid: int, user: User = Depends(current), s: Session = Depends(db)):
    c = s.get(Case, cid)
    if not c or not c.file or (user.role != "admin" and c.user_id != user.id):
        raise HTTPException(404, "File not found")
    return FileResponse(UPLOADS / c.file)

class Reply(BaseModel):
    status: str = Field(pattern="^(Received|Reviewing|Appeal prepared|Submitted|Resolved|Rejected)$")
    reply: str = Field(max_length=5000)

@router.post("/cases/{cid}")
def answer(cid: int, r: Reply, _: User = Depends(admin), s: Session = Depends(db)):
    c = s.get(Case, cid)
    if not c:
        raise HTTPException(404, "Request not found")
    c.status, c.reply = r.status, r.reply; s.commit()
    return {}

def yt(path, **params):
    params["key"] = os.environ["YOUTUBE_API_KEY"]
    try:
        with urlopen(f"https://www.googleapis.com/youtube/v3/{path}?{urlencode(params)}", timeout=15) as r:
            return json.load(r)
    except OSError:
        raise HTTPException(502, "YouTube request failed. Check the API key and quota")

@router.get("/youtube")
def youtube(handle: str, user: User = Depends(current)):
    if not os.getenv("YOUTUBE_API_KEY"):
        raise HTTPException(400, "YouTube is not set up yet (the admin must add an API key)")
    found = yt("channels", part="snippet,statistics,contentDetails", forHandle=handle).get("items")
    if not found:
        raise HTTPException(404, "No channel found with that handle")
    ch = found[0]
    items = yt("playlistItems", part="contentDetails", maxResults=10,
               playlistId=ch["contentDetails"]["relatedPlaylists"]["uploads"]).get("items", [])
    videos = []
    if items:
        ids = ",".join(i["contentDetails"]["videoId"] for i in items)
        for v in yt("videos", part="snippet,statistics", id=ids)["items"]:
            videos.append({"title": v["snippet"]["title"], "views": int(v["statistics"].get("viewCount", 0))})
    avg = sum(v["views"] for v in videos) // len(videos) if videos else 0
    tips = []
    if videos:
        best = max(videos, key=lambda v: v["views"])
        tips = [f'Your most viewed recent video is "{best["title"]}". Try a follow-up on the same topic.',
                f"Compare each new upload with your recent average of {avg:,} views."]
    return {"name": ch["snippet"]["title"], "subscribers": int(ch["statistics"].get("subscriberCount", 0)),
            "views": int(ch["statistics"].get("viewCount", 0)), "average": avg, "videos": videos, "tips": tips}
