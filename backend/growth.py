import json, os, re
from urllib.request import Request, urlopen
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, Text
from sqlalchemy.orm import Mapped, Session, mapped_column
from main import Base, User, admin, current, db, engine
from extra import yt

router = APIRouter(prefix="/api")

class Tip(Base):
    __tablename__ = "tips"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(default="Suggested")
    planned: Mapped[str] = mapped_column(default="")
    video: Mapped[str] = mapped_column(default="")
    views: Mapped[int | None]

Base.metadata.create_all(engine)

class Ask(BaseModel):
    language: str = Field(pattern="^(English|Hindi)$")
    context: str = Field(min_length=10, max_length=4000)

@router.post("/draft")
def draft(a: Ask, _: User = Depends(admin)):
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise HTTPException(400, "Set ANTHROPIC_API_KEY to use AI drafts")
    body = {"model": os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-6"), "max_tokens": 3000,
            "system": f"You help a creator grow. Write in {a.language}. Return 5 short recommendations, one per line, "
                      "covering video topics, titles, hooks and thumbnail ideas. No numbering, headings or blank lines. "
                      "Use only the facts given. Do not promise views or followers.",
            "messages": [{"role": "user", "content": a.context}]}
    req = Request("https://api.anthropic.com/v1/messages", json.dumps(body).encode(),
                  {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        with urlopen(req, timeout=25) as r:
            out = json.load(r)
    except OSError:
        raise HTTPException(502, "The AI request failed. Check the key, model and credit")
    return {"text": "".join(b.get("text", "") for b in out["content"])}

class Send(BaseModel):
    user_id: int
    text: str = Field(min_length=3, max_length=5000)

@router.post("/tips")
def send(x: Send, _: User = Depends(admin), s: Session = Depends(db)):
    u = s.get(User, x.user_id)
    if not u or u.role != "creator":
        raise HTTPException(404, "Creator not found")
    s.add_all([Tip(user_id=u.id, text=line.strip()) for line in x.text.splitlines() if line.strip()]); s.commit()
    return {}

@router.get("/tips")
def tips(user: User = Depends(current), s: Session = Depends(db)):
    q = select(Tip).order_by(Tip.id.desc())
    if user.role != "admin":
        q = q.where(Tip.user_id == user.id)
    rows = list(s.scalars(q))
    ids = {t.id: m[1] for t in rows if (m := re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", t.video))}
    if ids and os.getenv("YOUTUBE_API_KEY"):
        try:
            wanted = list(set(ids.values()))[:50]
            found = yt("videos", part="statistics", id=",".join(wanted)).get("items", [])
            counts = {v["id"]: int(v["statistics"].get("viewCount", 0)) for v in found}
            for t in rows:
                if ids.get(t.id) in counts:
                    t.views = counts[ids[t.id]]
            s.commit()
        except HTTPException:
            pass
    return [{"id": t.id, "email": s.get(User, t.user_id).email, "text": t.text, "status": t.status,
             "planned": t.planned, "video": t.video, "views": t.views} for t in rows]

class Progress(BaseModel):
    status: str = Field(pattern="^(Suggested|Planned|Done|Skipped)$")
    planned: str = Field("", max_length=10)
    video: str = Field("", max_length=200)

@router.post("/tips/{tid}")
def progress(tid: int, p: Progress, user: User = Depends(current), s: Session = Depends(db)):
    t = s.get(Tip, tid)
    if not t or t.user_id != user.id:
        raise HTTPException(404, "Recommendation not found")
    t.status, t.planned, t.video, t.views = p.status, p.planned, p.video, None
    found = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", p.video)
    if found and os.getenv("YOUTUBE_API_KEY"):
        items = yt("videos", part="statistics", id=found[1]).get("items")
        if items:
            t.views = int(items[0]["statistics"].get("viewCount", 0))
    s.commit()
    return {}
