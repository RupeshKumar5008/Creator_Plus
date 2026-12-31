"""Calendar-month summaries from uploaded, dated video rows."""
from datetime import date, timedelta


def month_bounds(month: str):
    start = date.fromisoformat(month + "-01")
    if start.strftime("%Y-%m") != month:
        raise ValueError("Use YYYY-MM")
    previous = (start - timedelta(days=1)).replace(day=1)
    return previous, start


def monthly_summary(reports, month):
    """Reports arrive oldest upload first. Later uploads replace duplicate rows."""
    previous, start = month_bounds(month)
    rows = {}
    for platform, entries in reports:
        for entry in entries:
            key = (platform, entry["date"], entry["title"])
            rows[key] = {**entry, "platform": platform}
    earlier, current = [], []
    for row in rows.values():
        day = date.fromisoformat(row["date"])
        if previous <= day < start:
            earlier.append(row)
        elif day.strftime("%Y-%m") == month:
            current.append(row)

    def summarize(items):
        metrics = {"videos": len(items), "views": sum(x["views"] for x in items)}
        for key in ("impressions", "ctr", "avg_seconds"):
            values = [x[key] for x in items if x.get(key) is not None]
            metrics[key] = round(sum(values) / len(values), 1) if values else None
        return metrics

    return {
        "month": month, "previous_month": previous.strftime("%Y-%m"),
        "current": summarize(current), "previous": summarize(earlier),
        "top_videos": sorted(current, key=lambda x: x["views"], reverse=True)[:5],
    }
