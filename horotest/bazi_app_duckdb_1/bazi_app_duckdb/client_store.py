"""Clients of the daily fortune bot, stored in MongoDB Atlas (collection "clients").

One document per registration:
    {
      "line_user_id": "U1234...",          # None until the person links LINE (website signups)
      "text": "30/10/2541 07:00 ชาย ธีร์",  # birth data, same format from LINE and from the website
      "code": "482193",                     # website signups only: typed in LINE as "LINK 482193"
      "source": "line" | "web",
      "active": true,                       # "ยกเลิก" in LINE sets this to false
      "updated_at": "2026-12-03T09:00:00Z"  # newest registration of a LINE user wins
    }

Birth data is kept as text and read here, so Make.com only has to copy the message.

Command line (handy for testing before Make.com is ready):
    python client_store.py add U1234... "30/10/2541 07:00 ชาย ธีร์"
    python client_store.py list
"""
import random
import re
import sys
from datetime import datetime, timezone

from pymongo import DESCENDING, MongoClient

import config

_client = None

PATTERN = re.compile(
    r"(?:ลงทะเบียน|register)?\s*"
    r"(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})"              # day / month / year
    r"(?:\s+(\d{1,2})\s*[:.]\s*(\d{2}))?"                    # optional hh:mm
    r"\s+(ชาย|หญิง|male|female|m|f)(?=\s|$)"                       # sex
    r"(?:\s+(.+))?\s*$",                                     # optional name
    re.IGNORECASE,
)


def db():
    global _client
    if _client is None:
        _client = MongoClient(config.get("MONGO_URI"), serverSelectionTimeoutMS=8000)
    return _client[config.get("MONGO_DB")]


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_registration(text):
    """'ลงทะเบียน 30/10/2541 07:00 ชาย ธีร์' -> dict for bazi_calc.calculate(). Raises ValueError."""
    m = PATTERN.search((text or "").strip())
    if not m:
        raise ValueError("รูปแบบไม่ถูกต้อง ตัวอย่าง: ลงทะเบียน 30/10/2541 07:00 ชาย")
    d, mo, y, hh, mm, sex, name = m.groups()
    d, mo, y = int(d), int(mo), int(y)
    if y < 2400:                       # written as ค.ศ.
        y += 543
    if not (1 <= mo <= 12 and 1 <= d <= 31 and 2445 <= y <= 2574):
        raise ValueError("วันที่อยู่นอกช่วงของตาราง (พ.ศ. 2445–2574)")
    time_frac = 0.0                    # 00:00 = time unknown, same as the website
    if hh is not None:
        h, mi = int(hh), int(mm)
        if h > 23 or mi > 59:
            raise ValueError("เวลาไม่ถูกต้อง")
        time_frac = (h * 60 + mi) / 1440
    sex_code = 1 if sex.lower() in ("ชาย", "male", "m") else 2
    return dict(day=d, month=mo, be_year=y, time_frac=time_frac, sex=sex_code,
                name=(name or "").strip())


def registration_text(day, month, be_year, hh, mm, sex_code, name=""):
    t = f"{day}/{month}/{be_year} {hh:02d}:{mm:02d} {'ชาย' if sex_code == 1 else 'หญิง'}"
    return f"{t} {name}".strip()


def add_line_client(line_user_id, text):
    parse_registration(text)                       # check before saving
    db().clients.insert_one(dict(line_user_id=line_user_id, text=text, source="line",
                                 active=True, updated_at=now_iso()))


def add_web_client(text):
    """Save a website signup and return the 6-digit code the person sends in LINE."""
    parse_registration(text)
    col = db().clients
    while True:
        code = f"{random.randint(0, 999999):06d}"
        if not col.find_one({"code": code}):
            break
    col.insert_one(dict(line_user_id=None, text=text, code=code, source="web",
                        active=True, updated_at=now_iso()))
    return code


def is_linked(code):
    doc = db().clients.find_one({"code": code})
    return bool(doc and doc.get("line_user_id"))


def active_clients():
    """Newest active registration of each LINE user."""
    seen, out = set(), []
    cur = db().clients.find({"line_user_id": {"$nin": [None, ""]}}).sort("updated_at", DESCENDING)
    for doc in cur:
        uid = doc["line_user_id"]
        if uid in seen:
            continue
        seen.add(uid)
        if doc.get("active", True):
            out.append(doc)
    return out


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "add":
        add_line_client(sys.argv[2], " ".join(sys.argv[3:]))
        print("saved")
    elif len(sys.argv) == 2 and sys.argv[1] == "list":
        for c in active_clients():
            print(c["line_user_id"], "|", c["text"])
    else:
        print(__doc__)
