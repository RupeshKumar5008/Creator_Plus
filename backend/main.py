import hashlib, hmac, os, secrets, time
from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select, String
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

url = os.getenv("DATABASE_URL", "sqlite:///creatorpulse.db")
if url.startswith(("postgres://", "postgresql://")):
    url = "postgresql+psycopg://" + url.split("://", 1)[1]
engine = create_engine(url)

class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True)
    password: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(10), default="creator")
    credits: Mapped[int] = mapped_column(default=1)
    blocked: Mapped[bool] = mapped_column(default=False)

class Login(Base):
    __tablename__ = "logins"
    token: Mapped[str] = mapped_column(String(80), primary_key=True)
    user_id: Mapped[int]
    expires: Mapped[float]

def hash_password(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + "$" + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 600_000).hex()

Base.metadata.create_all(engine)
email, pw = os.getenv("ADMIN_EMAIL", "").lower(), os.getenv("ADMIN_PASSWORD", "")
if email and len(pw) >= 8:
    with Session(engine) as s:
        if not s.scalar(select(User).where(User.email == email)):
            s.add(User(email=email, password=hash_password(pw), role="admin", credits=0)); s.commit()

app = FastAPI()
failed: dict[str, list[float]] = {}

def db():
    with Session(engine) as s:
        yield s

def current(session: str = Cookie(""), s: Session = Depends(db)):
    login = s.get(Login, session)
    user = s.get(User, login.user_id) if login and login.expires > time.time() else None
    if not user or user.blocked:
        raise HTTPException(401, "Please log in")
    return user

def admin(user: User = Depends(current)):
    if user.role != "admin":
        raise HTTPException(403, "Admins only")
    return user

def public(u):
    return {"id": u.id, "email": u.email, "role": u.role, "credits": u.credits, "blocked": u.blocked}

class Creds(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=200)
    password: str = Field(min_length=8, max_length=100)

def start(user, s, res):
    token = secrets.token_urlsafe(32)
    s.add(Login(token=token, user_id=user.id, expires=time.time() + 7 * 86400)); s.commit()
    res.set_cookie("session", token, httponly=True, samesite="lax", max_age=7 * 86400,
                   secure=os.getenv("COOKIE_SECURE") == "1")
    return public(user)

@app.post("/api/signup")
def signup(c: Creds, res: Response, s: Session = Depends(db)):
    if s.scalar(select(User).where(User.email == c.email.lower())):
        raise HTTPException(400, "This email already has an account")
    user = User(email=c.email.lower(), password=hash_password(c.password)); s.add(user); s.commit()
    return start(user, s, res)

@app.post("/api/login")
def login(c: Creds, res: Response, s: Session = Depends(db)):
    key = c.email.lower()
    recent = [t for t in failed.get(key, []) if t > time.time() - 900]
    if len(recent) >= 5:
        raise HTTPException(429, "Too many attempts. Try again in 15 minutes")
    user = s.scalar(select(User).where(User.email == key))
    if not user or not hmac.compare_digest(user.password, hash_password(c.password, user.password.split("$")[0])):
        failed[key] = recent + [time.time()]
        raise HTTPException(401, "Wrong email or password")
    if user.blocked:
        raise HTTPException(403, "This account is blocked")
    failed.pop(key, None)
    return start(user, s, res)

@app.post("/api/logout")
def logout(res: Response, session: str = Cookie(""), s: Session = Depends(db)):
    if row := s.get(Login, session):
        s.delete(row); s.commit()
    res.delete_cookie("session")
    return {}

@app.get("/api/me")
def me(user: User = Depends(current)):
    return public(user)

@app.get("/api/admin/creators")
def creators(_: User = Depends(admin), s: Session = Depends(db)):
    return [public(u) for u in s.scalars(select(User).where(User.role == "creator").order_by(User.id.desc()))]

class Change(BaseModel):
    add_credits: int = Field(0, ge=0, le=100)
    blocked: bool | None = None

@app.post("/api/admin/creators/{uid}")
def change(uid: int, c: Change, _: User = Depends(admin), s: Session = Depends(db)):
    u = s.get(User, uid)
    if not u or u.role != "creator":
        raise HTTPException(404, "Creator not found")
    u.credits += c.add_credits
    if c.blocked is not None:
        u.blocked = c.blocked
    s.commit()
    return public(u)

from extra import router
app.include_router(router)

from growth import router as growth_router
app.include_router(growth_router)

from workspace import router as workspace_router
app.include_router(workspace_router)

from manage import router as manage_router
app.include_router(manage_router)
from manage import account as account_router
app.include_router(account_router)
from insights import router as insights_router
app.include_router(insights_router)
from more import router as more_router
app.include_router(more_router)

from monthly_report import router as monthly_report_router
app.include_router(monthly_report_router)
