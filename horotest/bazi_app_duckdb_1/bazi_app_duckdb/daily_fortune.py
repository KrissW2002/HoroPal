"""Daily fortune bot: compare today's chart with every client's chart and push the result to LINE.

GitHub Actions runs this every morning. You can also run it yourself:
    python daily_fortune.py --dry-run              # print the messages, send nothing
    python daily_fortune.py --only U1234...        # send to one LINE user (yourself) only
    python daily_fortune.py --date 2026-12-06 --dry-run
    python daily_fortune.py --no-ai                # use the Python rules instead of the AI

The reading comes from the AI through the Make.com webhook (ai_reader.py). If the AI does not
answer, the Python rules in fortune_rules.py write the message instead, so nobody misses a day.

Needs MONGO_URI, LINE_CHANNEL_ACCESS_TOKEN and MAKE_WEBHOOK_URL (environment variables or .streamlit/secrets.toml).
Writes one document per client to "daily_log" and one summary per run to "daily_runs".
Each client gets at most one message per day, so running it twice is safe.
"""
import argparse
import sys
import uuid
from datetime import date, datetime, timedelta, timezone

import requests

import config
from bazi_calc import calculate
from client_store import db, now_iso, parse_registration
from client_store import active_clients
from ai_reader import AIError, build_payload, read_fortune
from fortune_rules import compose, pillar_name, thai_date

BANGKOK = timezone(timedelta(hours=7))
API = "https://api.line.me/v2/bot"


def line_headers():
    token = config.get("LINE_CHANNEL_ACCESS_TOKEN")
    if not token:
        sys.exit("LINE_CHANNEL_ACCESS_TOKEN is not set")
    return {"Authorization": f"Bearer {token}"}


def quota_left():
    """Messages left this month, or None if the plan has no limit."""
    h = line_headers()
    q = requests.get(f"{API}/message/quota", headers=h, timeout=20).json()
    if q.get("type") != "limited":
        return None
    used = requests.get(f"{API}/message/quota/consumption", headers=h, timeout=20).json()
    return q["value"] - used.get("totalUsage", 0)


def push(user_id, text):
    r = requests.post(
        f"{API}/message/push",
        headers={**line_headers(), "X-Line-Retry-Key": str(uuid.uuid4())},
        json={"to": user_id, "messages": [{"type": "text", "text": text}]},
        timeout=20,
    )
    return r.status_code, r.text[:300]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="print messages, send nothing")
    ap.add_argument("--only", default="", help="send only to this LINE user ID")
    ap.add_argument("--date", default="", help="YYYY-MM-DD (default: today in Bangkok)")
    ap.add_argument("--no-ai", action="store_true", help="write the reading with the Python rules")
    a = ap.parse_args()

    on = date.fromisoformat(a.date) if a.date else datetime.now(BANGKOK).date()
    key = on.isoformat()
    today = calculate(on.day, on.month, on.year + 543, 0.5, 1)     # 12:00; only day/month/year are used
    print(f"{key}: day pillar {pillar_name(today.pillars['day'])}")

    clients = active_clients()
    if a.only:
        clients = [c for c in clients if c["line_user_id"] == a.only]
    print(f"{len(clients)} client(s)")

    log = db().daily_log
    left = None if a.dry_run else quota_left()
    if left is not None:
        print(f"LINE quota left this month: {left}")

    counts = dict(sent=0, failed=0, skipped=0, ai=0)
    for c in clients:
        uid = c["line_user_id"]
        entry = dict(date=key, line_user_id=uid, at=now_iso())
        try:
            reg = parse_registration(c["text"])
            chart = calculate(reg["day"], reg["month"], reg["be_year"], reg["time_frac"], reg["sex"])
        except Exception as e:                                      # bad birth data: log and move on
            counts["failed"] += 1
            if not a.dry_run:
                log.insert_one({**entry, "status": "bad_data", "error": str(e)})
            print(f"  {uid}: bad data ({e})")
            continue

        if not a.dry_run and log.find_one({"date": key, "line_user_id": uid, "status": "sent"}):
            counts["skipped"] += 1                                  # already sent today: no AI call
            continue
        if left is not None and left <= 0:
            counts["skipped"] += 1
            log.insert_one({**entry, "status": "no_quota"})
            continue

        score, god, rule_text = compose(chart, today, on, reg["name"])
        source, error = "rules", ""
        text = rule_text
        if not a.no_ai:
            try:
                reading = read_fortune(build_payload(reg, chart, today, on))
                hello = f"สวัสดีคุณ{reg['name']}\n" if reg["name"] else ""
                text = (f"🔮 ดวงประจำวัน {thai_date(on)}\n{hello}\n{reading}\n\n"
                        "(เพื่อความบันเทิง · พิมพ์ ยกเลิก เพื่อหยุดรับ)")
                source = "ai"
                counts["ai"] += 1
            except AIError as e:
                error = str(e)
                print(f"  {uid}: AI failed, using rules ({e})")
        entry.update(source=source, **({"ai_error": error} if error else {}))

        if a.dry_run:
            print("-" * 40, f"\n{uid} [{source}]\n{text}")
            continue

        status, body = push(uid, text)
        ok = status == 200
        counts["sent" if ok else "failed"] += 1
        if left is not None and ok:
            left -= 1
        log.insert_one({**entry, "status": "sent" if ok else "failed", "http": status,
                        "score": score, "ten_god": god, **({} if ok else {"error": body})})
        print(f"  {uid}: {status}")

    if not a.dry_run:
        db().daily_runs.insert_one(dict(date=key, at=now_iso(), clients=len(clients),
                                        day_pillar=pillar_name(today.pillars["day"]), **counts))
    print(counts)
    if not a.dry_run and counts["failed"] and not counts["sent"]:
        sys.exit(1)                                                 # shows as a red run in GitHub


if __name__ == "__main__":
    main()
