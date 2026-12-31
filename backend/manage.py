import time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column
from main import Base, Login, User, admin, current, db, engine, hash_password
from extra import Case
from growth import Tip

router = APIRouter(prefix="/api/manage")

class Log(Base):
    __tablename__ = "admin_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str]
    created: Mapped[float] = mapped_column(default=time.time)

Base.metadata.create_all(engine)

@router.get("")
def overview(_: User = Depends(admin), s: Session = Depends(db)):
    open_cases = dict(s.execute(select(Case.user_id, func.count()).where(Case.status.not_in(["Resolved", "Rejected"])).group_by(Case.user_id)).all())
    done = dict(s.execute(select(Tip.user_id, func.count()).where(Tip.status == "Done").group_by(Tip.user_id)).all())
    creators = [{"id": u.id, "email": u.email, "credits": u.credits, "blocked": u.blocked,
                 "open": open_cases.get(u.id, 0), "done": done.get(u.id, 0)}
                for u in s.scalars(select(User).where(User.role == "creator").order_by(User.id.desc()))]
    log = [{"id": x.id, "text": x.text, "created": x.created} for x in s.scalars(select(Log).order_by(Log.id.desc()).limit(30))]
    return {"creators": creators, "log": log}

class Action(BaseModel):
    credits: int = Field(0, ge=-100, le=100)
    blocked: bool | None = None
    password: str | None = Field(None, min_length=8, max_length=100)

@router.post("/{uid}")
def act(uid: int, a: Action, me: User = Depends(admin), s: Session = Depends(db)):
    u = s.get(User, uid)
    if not u or u.role != "creator":
        raise HTTPException(404, "Creator not found")
    done = []
    if a.credits:
        if u.credits + a.credits < 0:
            raise HTTPException(400, "Credits cannot go below zero")
        u.credits += a.credits; done.append(f"changed credits by {a.credits:+d}")
    if a.blocked is not None:
        u.blocked = a.blocked; done.append("blocked" if a.blocked else "unblocked")
    if a.password:
        u.password = hash_password(a.password); done.append("reset the password")
        s.execute(delete(Login).where(Login.user_id == u.id))
    if done:
        s.add(Log(text=f"{me.email}: {', '.join(done)} for {u.email}")); s.commit()
    return {}

account = APIRouter(prefix="/api/account")

class Passwords(BaseModel):
    old: str = Field(max_length=100)
    new: str = Field(min_length=8, max_length=100)

@account.post("/password")
def change_password(p: Passwords, user: User = Depends(current), s: Session = Depends(db)):
    if hash_password(p.old, user.password.split("$")[0]) != user.password:
        raise HTTPException(400, "Your current password is wrong")
    user.password = hash_password(p.new)
    s.commit()
    return {}
