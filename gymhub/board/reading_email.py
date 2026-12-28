"""Weekly reading email. The web process records consent, a scheduled job owns SMTP."""
import argparse
import json
import os
import re
import secrets
import smtplib
import ssl
from datetime import date, datetime, time, timedelta
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field

from gymhub.board import auth, papers
from gymhub.store import now, open_store

router = APIRouter()
COLLECTION = "reading_emails"
ADDRESS = re.compile(r"[^\s@<>;,]+@[^\s@<>;,]+")


def origin():
    value = os.environ.get("GYMHUB_READING_EMAIL_URL", "").rstrip("/")
    return value if re.fullmatch(r"https://[a-zA-Z0-9.-]+(:[0-9]+)?", value) else ""


def eligible(uid, account):
    return bool(uid.startswith("g_") and account and account.get("status") == "active"
                and ADDRESS.fullmatch(account.get("email") or ""))


def preferences(store, user):
    if auth.mode() != "app" or not origin() or not user.uid.startswith("g_"):
        return None
    doc = store.get(COLLECTION, user.uid) or {}
    if doc.get("state") != "on" or doc.get("address") != user.email:
        return {"enabled": False}
    return public_settings(doc)


def public_settings(doc):
    return {"enabled": True, **{k: doc[k] for k in ("weekday", "zone", "subscription", "progress")}}


class Progress(BaseModel):
    model_config = ConfigDict(extra="forbid")
    paper: str | None = Field(max_length=128, pattern=r"^[a-z0-9-]+$")
    goal: int = Field(strict=True, ge=0, le=7)
    completed: int = Field(strict=True, ge=0, le=10000)
    week: date


class Subscribe(BaseModel):
    model_config = ConfigDict(extra="forbid")
    uid: str
    weekday: int = Field(strict=True, ge=0, le=6)  # Monday is zero
    zone: str = Field(min_length=1, max_length=80)
    progress: Progress


class Sync(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subscription: str = Field(min_length=1, max_length=64)
    progress: Progress


def monday(day):
    return day - timedelta(days=day.weekday())


def next_due(at, zone, weekday):
    local = datetime.fromtimestamp(at, zone)
    day = local.date() + timedelta(days=(weekday - local.weekday()) % 7)
    due = datetime.combine(day, time(9), zone)
    if due <= local:
        due += timedelta(days=7)
    return int(due.timestamp())


def progress_data(value):
    if value.week.weekday() != 0:
        raise HTTPException(422, "The reading week must start on Monday.")
    return value.model_dump(mode="json")


@router.put("/api/me/reading-email")
def subscribe(body: Subscribe, user: auth.User = Depends(auth.current_user)):
    store = auth._store()
    account = store.get("users", user.uid)
    if (auth.mode() != "app" or not origin() or not eligible(user.uid, account)
            or body.uid != user.uid or account["email"] != user.email):
        raise HTTPException(403, "Reading email requires a verified account and a configured board.")
    try:
        zone = ZoneInfo(body.zone)
    except (ValueError, ZoneInfoNotFoundError):
        raise HTTPException(422, "Choose a valid time zone.") from None
    at = int(now())
    settings = {"uid": user.uid, "address": user.email, "state": "on", "consented_at": at,
                "weekday": body.weekday, "zone": body.zone, "due": next_due(at, zone, body.weekday),
                "subscription": secrets.token_urlsafe(18), "unsubscribe_key": secrets.token_urlsafe(32),
                "progress": progress_data(body.progress)}
    saved = store.transact(COLLECTION, user.uid, lambda old: {
        **settings, "last_attempt": (old or {}).get("last_attempt", 0),
        "unsubscribe_key": old["unsubscribe_key"] if old and old.get("address") == user.email
        else settings["unsubscribe_key"]})
    return public_settings(saved)


@router.patch("/api/me/reading-email")
def sync(body: Sync, user: auth.User = Depends(auth.current_user)):
    # Delayed browser updates cannot restore consent after a cancellation.
    if not origin() or auth.mode() != "app" or not auth._store().claim(
        COLLECTION, user.uid, {"state": "on", "address": user.email, "subscription": body.subscription},
        {"progress": progress_data(body.progress)}
    ):
        raise HTTPException(409, "Reading email settings changed. Reload to see the current settings.")
    return {"ok": True}


def stop(store, uid, **expected):
    # A schedule edit rotates the browser subscription, but the stop link stays
    # valid until cancellation. Recheck its key inside the write transaction.
    def deactivate(doc):
        if not doc or doc.get("state") != "on" or any(doc.get(k) != v for k, v in expected.items()):
            raise LookupError
        return {"uid": uid, "state": "off", "last_attempt": doc.get("last_attempt", 0)}
    try:
        store.transact(COLLECTION, uid, deactivate)
    except LookupError:
        pass


@router.delete("/api/me/reading-email")
def disable(user: auth.User = Depends(auth.current_user)):
    stop(auth._store(), user.uid)
    return {"enabled": False}


# Keep the bearer link in a URL fragment, outside request logs. Opening or
# prefetching the link does not cancel anything. No session cookie is required.
@router.get("/reading/unsubscribe", response_class=HTMLResponse)
def confirm():
    return HTMLResponse("""<!doctype html><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Reading emails · GymHub</title>
    <main style="font:17px system-ui;max-width:32em;margin:12vh auto;padding:1em">
    <h1>GymHub reading emails</h1>
    <form method="post"><input type="hidden" name="key">
    <button style="font:inherit;padding:.6em" disabled>Stop weekly reading emails</button></form>
    <p>Or sign in and turn off reading emails in <a href="/#/settings">Settings</a>.</p></main>
    <script>if (/^#[A-Za-z0-9_-]{43}$/.test(location.hash)) {
      document.querySelector("input").value=location.hash.slice(1);
      document.querySelector("button").disabled=false;
    }</script>""", headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


@router.post("/reading/unsubscribe")
async def unsubscribe(request: Request):
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 64:
            raise HTTPException(400, "Use the link in your reading email.")
        body.extend(chunk)
    match = re.fullmatch(rb"key=([A-Za-z0-9_-]{43})", body)
    if not match:
        raise HTTPException(400, "Use the link in your reading email.")
    store = auth._store()
    key = match[1].decode()
    for uid, _ in await run_in_threadpool(store.where, COLLECTION, "unsubscribe_key", key):
        await run_in_threadpool(stop, store, uid, unsubscribe_key=key)
    return PlainTextResponse("This reading email subscription is off. You can subscribe again in GymHub.")


def message(doc, title, completed, sender):
    progress = doc["progress"]
    goal = progress["goal"]
    intro = "Ready for your next paper?"
    if goal:
        left = goal - completed
        intro = (f"You’ve finished {completed} of {goal} papers this week. "
                 + ("One more to reach your goal!" if left == 1 else f"{left} to go."))
        if goal == 1:
            intro = "Finish this paper to reach your one-paper goal this week!"
    link = f"{origin()}/#/papers/{progress['paper']}"
    msg = EmailMessage()
    msg["To"], msg["From"] = doc["address"], sender
    msg["Date"], msg["Message-ID"] = formatdate(localtime=False), make_msgid()
    msg["Subject"] = f"Up next on GymHub · {title}"
    msg.set_content(f"{intro}\n\nRead {title}\n{link}\n\n"
                    "Based on the last update from your reading browser.\n"
                    "You opted in to weekly GymHub reading reminders.\n"
                    f"Stop these emails at {origin()}/reading/unsubscribe#{doc['unsubscribe_key']}\n")
    return msg


def deliver(store, at, send, sender, limit=50):
    """Reserve before SMTP. An ambiguous disconnect must not generate a duplicate."""
    result = {"sent": 0, "skipped": 0, "failed": 0, "preview": 0}
    rows = store.due_page(COLLECTION, {"state": "on"}, "due", at, limit=limit)["items"]
    if not rows:
        return result
    catalog = {**papers._published(store), "flash-attention": {"title": "FlashAttention"}}
    for uid, doc in rows:
        account = store.get("users", uid)
        if not eligible(uid, account) or account["email"] != doc["address"]:
            if send:
                stop(store, uid, subscription=doc["subscription"])
            result["skipped"] += 1
            continue
        zone = ZoneInfo(doc["zone"])
        today = datetime.fromtimestamp(at, zone).date()
        start = monday(today)
        progress = doc["progress"]
        completed = progress["completed"] if progress["week"] == start.isoformat() else 0
        title = (catalog.get(progress["paper"]) or {}).get("title")
        sent = datetime.fromtimestamp(doc["last_attempt"], zone).date() >= start
        skip = (sent or not title or today.weekday() != doc["weekday"] or at - doc["due"] >= 12 * 3600
                or (progress["goal"] and completed >= progress["goal"]))
        update = {"due": next_due(at, zone, doc["weekday"])}
        if not skip:
            update["last_attempt"] = at
        if send and not store.claim(COLLECTION, uid, doc, update):
            result["skipped"] += 1
            continue
        if skip or not send:
            result["skipped" if skip else "preview"] += 1
            continue
        try:
            send(message(doc, " ".join(title.split())[:120], completed, sender))
            result["sent"] += 1
        except (OSError, smtplib.SMTPException, ValueError):
            result["failed"] += 1
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--send", action="store_true", help="Actually deliver via authenticated SMTP over TLS")
    args = parser.parse_args()
    if not origin():
        parser.error("Set GYMHUB_READING_EMAIL_URL to the public HTTPS origin.")
    send = None
    sender = ""
    if args.send:
        host, sender, username, password = (os.environ.get("GYMHUB_READING_" + key, "") for key in
                                            ("SMTP_HOST", "FROM", "SMTP_USER", "SMTP_PASSWORD"))
        if not (host and ADDRESS.fullmatch(sender) and username and password):
            parser.error("Configure the SMTP host, user, password and bare sender address before sending.")
        context = ssl.create_default_context()

        def send(msg):
            with smtplib.SMTP_SSL(host, 465, timeout=12, context=context) as client:
                client.login(username, password)
                client.send_message(msg)

    result = deliver(open_store(), int(now()), send, sender)
    print(json.dumps(result))
    if result["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
