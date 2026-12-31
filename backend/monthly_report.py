"""Data for the printable monthly client report."""
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from main import User, current, db
from extra import Case
from growth import Tip
from workspace import WorkspaceItem
from report_data import monthly_summary, month_bounds
from datetime import datetime

router = APIRouter(prefix="/api/monthly-report")


@router.get("/{uid}")
def report(uid: int, month: str, user: User = Depends(current), s: Session = Depends(db)):
    creator = s.get(User, uid)
    if not creator or creator.role != "creator" or (user.role != "admin" and user.id != uid):
        raise HTTPException(404, "Creator not found")
    try:
        month_bounds(month)
    except (ValueError, OverflowError):
        raise HTTPException(400, "Choose a valid month")
    uploads = s.scalars(select(WorkspaceItem).where(
        WorkspaceItem.user_id == uid, WorkspaceItem.kind == "report"
    ).order_by(WorkspaceItem.id))
    reports = [(item.platform, json.loads(item.summary).get("rows", [])) for item in uploads]
    summary = monthly_summary(reports, month)
    cases = s.scalars(select(Case).where(Case.user_id == uid).order_by(Case.id.desc()))
    # Store timestamps are Unix seconds. Use UTC consistently for calendar months.
    cases = [{"kind": c.kind, "platform": c.platform, "status": c.status, "reply": c.reply}
             for c in cases if datetime.utcfromtimestamp(c.created).strftime("%Y-%m") == month]
    tips = s.scalars(select(Tip).where(Tip.user_id == uid).order_by(Tip.id.desc()))
    return {**summary, "email": creator.email, "cases": cases,
            "recommendations": [{"text": t.text, "status": t.status} for t in tips]}
