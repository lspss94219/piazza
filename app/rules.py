from datetime import datetime


def post_status(expires_at: datetime, now: datetime) -> str:
    return "Expired" if now >= expires_at else "Live"