import html, time
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import event, select, update
from sqlalchemy.orm import Mapped, Session, mapped_column
from main import Base, User, current, db, engine
from extra import Case
from growth import Tip

router = APIRouter(prefix="/api/more")

class Profile(Base):
    __tablename__ = "profiles"
    user_id: Mapped[int] = mapped_column(primary_key=True)
    niche: Mapped[str] = mapped_column(default="")
    language: Mapped[str] = mapped_column(default="")
    audience: Mapped[str] = mapped_column(default="")
    goals: Mapped[str] = mapped_column(default="")
    channel: Mapped[str] = mapped_column(default="")

class Note(Base):
    __tablename__ = "notes"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    text: Mapped[str]
    seen: Mapped[bool] = mapped_column(default=False)
    created: Mapped[float] = mapped_column(default=time.time)

Base.metadata.create_all(engine)

def notify(connection, user_id, message):
    connection.execute(Note.__table__.insert().values(user_id=user_id, text=message, seen=False, created=time.time()))

event.listen(Tip, "after_insert", lambda m, c, t: notify(c, t.user_id, "New recommendation in your growth plan"))
event.listen(Case, "after_update", lambda m, c, t: notify(c, t.user_id, f"Your request was updated: {t.status}"))

FIELDS = ["niche", "language", "audience", "goals", "channel"]

class Details(BaseModel):
    niche: str = Field("", max_length=200)
    language: str = Field("", max_length=50)
    audience: str = Field("", max_length=300)
    goals: str = Field("", max_length=500)
    channel: str = Field("", max_length=300)

def values(p):
    return {f: getattr(p, f) if p else "" for f in FIELDS}

@router.get("/profile")
def profile(user: User = Depends(current), s: Session = Depends(db)):
    return values(s.get(Profile, user.id))

@router.post("/profile")
def save(d: Details, user: User = Depends(current), s: Session = Depends(db)):
    s.merge(Profile(user_id=user.id, **d.model_dump())); s.commit()
    return {}

@router.get("/creators")
def creators(user: User = Depends(current), s: Session = Depends(db)):
    q = select(User).where(User.role == "creator")
    if user.role != "admin":
        q = q.where(User.id == user.id)
    return [{"id": u.id, "email": u.email, **values(s.get(Profile, u.id))} for u in s.scalars(q)]

@router.get("/notes")
def notes(user: User = Depends(current), s: Session = Depends(db)):
    q = select(Note).where(Note.user_id == user.id).order_by(Note.id.desc()).limit(30)
    return [{"id": n.id, "text": n.text, "seen": n.seen, "created": n.created} for n in s.scalars(q)]

@router.post("/notes/read")
def read(user: User = Depends(current), s: Session = Depends(db)):
    s.execute(update(Note).where(Note.user_id == user.id).values(seen=True)); s.commit()
    return {}

@router.get("/monthly/{uid}")
def monthly(uid: int, month: str, user: User = Depends(current), s: Session = Depends(db)):
    u = s.get(User, uid)
    if not u or (user.role != "admin" and user.id != uid):
        raise HTTPException(404, "Creator not found")
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        raise HTTPException(400, "Choose a month")
    cases = [c for c in s.scalars(select(Case).where(Case.user_id == uid))
             if time.strftime("%Y-%m", time.localtime(c.created)) == month]
    tips = list(s.scalars(select(Tip).where(Tip.user_id == uid)))
    esc = html.escape
    work = "".join(f"<li>{esc(c.kind)}, {esc(c.platform)}: {esc(c.status)}. {esc(c.reply)}</li>" for c in cases) or "<li>None</li>"
    plan = "".join(f"<li>{esc(t.text)} ({esc(t.status)}{'' if t.views is None else f', {t.views} views'})</li>" for t in tips) or "<li>None</li>"
    page = (f"<meta charset=utf-8><body style='font-family:sans-serif;max-width:700px;margin:auto'><h1>CreatorPulse report, {month}</h1>"
            f"<p>{esc(u.email)}</p><h2>Reviews and strike cases this month</h2><ul>{work}</ul>"
            f"<h2>All recommendations, current status</h2><ul>{plan}</ul><p>Results are not guaranteed.</p>")
    return HTMLResponse(page, headers={"Content-Disposition": f"attachment; filename=report-{month}.html"})
