"""Validation helpers for the local B.O.B. applications."""
import re
import secrets
from datetime import datetime, timezone


class Problem(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def require(condition, message, status=400):
    if not condition:
        raise Problem(message, status)


def field(data, key, limit=240, optional=False):
    value = data.get(key, "")
    require(isinstance(value, str), f"{key} must be text")
    value = value.strip()
    require((optional or value) and len(value) <= limit, f"Check {key}")
    return value


def email(data):
    value = field(data, "email", 254).lower()
    require(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value), "Invalid email")
    return value


def number(data, key, low, high):
    value = data.get(key)
    require(type(value) is int and low <= value <= high, f"Check {key}")
    return value


def choice(data, key, options):
    value = field(data, key)
    require(value in options, f"Check {key}")
    return value


def when(data, key="due"):
    value = field(data, key)
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        require(result.utcoffset() is not None, f"Include a UTC offset in {key}")
        return int(result.timestamp())
    except (ValueError, OverflowError, OSError) as exc:
        raise Problem(f"Use an ISO 8601 timestamp for {key}") from exc


def utc(stamp):
    return datetime.fromtimestamp(stamp, timezone.utc).isoformat()


def record(**fields):
    return {"id": secrets.token_hex(8), **fields}


def find(rows, identifier):
    row = next((r for r in rows if r["id"] == identifier), None)
    require(row is not None, "Record unavailable", 404)
    return row


def select(rows, query="", status=""):
    query = query.casefold()
    return [
        row for row in rows
        if (not status or row.get("status") == status)
        and (not query or any(query in str(value).casefold() for value in row.values()))
    ]


def form(label, *fields, public=False):
    return {"label": label, "fields": fields, "public": public}
