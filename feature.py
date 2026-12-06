"""Simulated inbound turn handling and a provider-independent business profile."""
import re

from common import field, form, record, require, utc

TITLE = "Voice receptionist"
SUBTITLE = "Try a simulated inbound call, hear a local voice reply and review intake."
FORMS = {
    "call": form("Simulate inbound turn", ("utterance", "Caller request", "text"), ("name", "Caller name", "text"),
                 ("callback", "Callback number", "tel"), public=True),
    "profile": form("Configure business profile", ("business", "Business name", "text"),
                    ("instructions", "Greeting or agent instructions", "text"), ("hours", "Business hours", "text"),
                    ("services", "Services", "text"), ("area", "Service area", "text"),
                    ("escalation", "Callback instructions", "text")),
    "resolve": form("Resolve callback", ("id", "Intake ID", "text")),
}


def initial():
    return {"profile": {"business": "Demo Service Desk", "instructions": "Thanks for calling.",
                        "hours": "Monday through Friday, 9 AM to 5 PM", "services": "Estimates and service appointments",
                        "area": "Demo County", "escalation": "Leave your name and callback number for a person to follow up."},
            "intake": []}


def read(state, action, query, now):
    require(action == "dashboard", "Page unavailable", 404)
    return {"provider": "local deterministic mock", "profile": state["profile"], "intake": state["intake"][-40:]}


def act(state, action, data, now):
    profile = state["profile"]
    if action == "profile":
        for key in profile:
            profile[key] = field(data, key, 500)
        return profile
    if action == "resolve":
        from common import find
        row = find(state["intake"], field(data, "id"))
        row["status"] = "resolved"
        return {"status": row["status"]}
    utterance = field(data, "utterance", 500)
    words = utterance.casefold()
    route = None
    for pattern, candidate in [
        (r"\b(emergency|fire|immediate danger)\b", "emergency"),
        (r"\b(human|transfer|operator|manager|person)\b", "escalation"),
        (r"\b(hours|open|close|opening)\b", "hours"),
        (r"\b(area|location|where|coverage)\b", "area"),
        (r"\b(services|offer|provide)\b", "services"),
        (r"\b(appointment|book|estimate|schedule|callback|quote)\b", "intake"),
        (r"\b(hello|hi|hey)\b", "greeting"),
    ]:
        if re.search(pattern, words):
            route = candidate
            break
    if route == "emergency":
        return {"route": route, "reply": "If there is immediate danger, contact local emergency services."}
    if route in ("hours", "area", "services"):
        return {"route": route, "reply": profile[route]}
    if route == "greeting":
        return {"route": route, "reply": f'{profile["instructions"]} You reached {profile["business"]}.'}
    name = field(data, "name", 100, optional=True)
    callback = field(data, "callback", 30, optional=True)
    if not name or not callback:
        return {"route": route or "fallback", "reply": profile["escalation"]}
    require(re.fullmatch(r"[+0-9 ().-]{7,30}", callback) and sum(char.isdigit() for char in callback) >= 7,
            "Check the callback number")
    row = record(name=name, callback=callback, request=utterance, reason=route or "fallback",
                 status="pending", at=utc(now))
    state["intake"].append(row)
    return {"route": row["reason"], "reference": row["id"],
            "reply": "Your callback request is recorded for human review."}
