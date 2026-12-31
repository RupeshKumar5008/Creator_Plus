import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from main import User, admin, current, db
from growth import Ask, Tip, draft
from workspace import WorkspaceItem

router = APIRouter(prefix="/api/insights")
METRICS = [("views", "Average views"), ("impressions", "Average impressions"), ("ctr", "Average CTR %"), ("avg_seconds", "Average watch seconds")]

def average(rows, key):
    values = [r[key] for r in rows if key in r]
    return round(sum(values) / len(values), 1) if values else None

@router.get("")
def progress(user: User = Depends(current), s: Session = Depends(db)):
    q = select(WorkspaceItem).where(WorkspaceItem.kind == "report").order_by(WorkspaceItem.id)
    if user.role != "admin":
        q = q.where(WorkspaceItem.user_id == user.id)
    groups = {}
    for item in s.scalars(q):
        if json.loads(item.summary).get("rows"):
            groups.setdefault((item.user_id, item.platform), []).append(item)
    result = []
    for (uid, platform), reports in groups.items():
        latest = json.loads(reports[-1].summary)["rows"]
        before, after = latest, []
        if len(reports) > 1:
            before = json.loads(reports[-2].summary)["rows"]
            last = max(r["date"] for r in before)
            after = [r for r in latest if r["date"] > last]
        done = len(s.scalars(select(Tip).where(Tip.user_id == uid, Tip.status == "Done")).all())
        result.append({"user_id": uid, "email": s.get(User, uid).email, "platform": platform, "item": reports[-1].id,
                       "done": done, "before_count": len(before), "after_count": len(after),
                       "metrics": [{"name": n, "before": average(before, k), "after": average(after, k)} for k, n in METRICS]})
    return result

class Request(BaseModel):
    item: int
    language: str = Field(pattern="^(English|Hindi)$")

@router.post("/draft")
def from_report(r: Request, me: User = Depends(admin), s: Session = Depends(db)):
    item = s.get(WorkspaceItem, r.item)
    rows = json.loads(item.summary).get("rows") if item and item.kind == "report" else None
    if not rows:
        raise HTTPException(400, "This needs a CSV report")
    from more import Profile
    profile = s.get(Profile, item.user_id)
    details = {k: getattr(profile, k) for k in ("niche", "language", "audience", "goals") if profile and getattr(profile, k)}
    context = f"Platform: {item.platform}\nCreator profile: {json.dumps(details, ensure_ascii=False)}\nRecent video results (CSV data):\n"
    # Keep the most recent rows that fit the provider's context field.
    lines = []
    for row in reversed(rows[-25:]):
        line = json.dumps(row, ensure_ascii=False)
        if len(context) + sum(len(x) + 1 for x in lines) + len(line) + 1 > 4000:
            break
        lines.append(line)
    context += "\n".join(reversed(lines))
    return draft(Ask(language=r.language, context=context), me)
