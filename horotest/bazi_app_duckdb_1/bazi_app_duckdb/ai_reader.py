"""Ask the AI (through the Make.com webhook) for the daily reading.

Sent to Make as JSON (mode = "daily", so the same webhook can also serve the website's
"ดูดวงด้วย AI" button through a Router):

    {
      "mode": "daily",
      "date": "3 ธ.ค. 2569",
      "name": "ธีร์",
      "client_day_pillar":   "庚戌 (แก-สุก)",     # ดิถี (เสาวัน)
      "client_month_pillar": "壬戌 (หยิ่ม-สุก)",
      "client_year_pillar":  "戊寅 (โบ้ว-เอี้ยง)",
      "client_hour_pillar":  "庚辰 (แก-ซิ้ง)",     # "ไม่ทราบเวลาเกิด" if unknown
      "client_birth_time":   "07:00",
      "sex": "ชาย",
      "today_day_pillar":   "辛亥 (ซิง-ไห)",
      "today_month_pillar": "己亥 (กี้-ไห)",
      "today_year_pillar":  "丙午 (เปี้ย-โง่ว)"
    }

Make answers with the reading as plain text (Webhook response module).
"""
import requests

import config
from fortune_rules import STEM_CN, BRANCH_CN, thai_date
from bazi_calc import BRANCH_TH, STEM_TH

LINE_LIMIT = 4500          # LINE allows 5,000 characters per text message


class AIError(Exception):
    pass


def pillar_text(p):
    if p.stem is None or p.branch is None:
        return "ไม่ทราบเวลาเกิด"
    return f"{STEM_CN[p.stem]}{BRANCH_CN[p.branch]} ({STEM_TH[p.stem]}-{BRANCH_TH[p.branch]})"


def build_payload(reg, chart, today, on):
    t = round(reg["time_frac"] * 1440)
    return {
        "mode": "daily",
        "date": thai_date(on),
        "name": reg["name"],
        "client_day_pillar": pillar_text(chart.pillars["day"]),
        "client_month_pillar": pillar_text(chart.pillars["month"]),
        "client_year_pillar": pillar_text(chart.pillars["year"]),
        "client_hour_pillar": pillar_text(chart.pillars["hour"]) if chart.time_known else "ไม่ทราบเวลาเกิด",
        "client_birth_time": f"{t // 60:02d}:{t % 60:02d}" if chart.time_known else "ไม่ทราบ",
        "sex": "ชาย" if reg["sex"] == 1 else "หญิง",
        "today_day_pillar": pillar_text(today.pillars["day"]),
        "today_month_pillar": pillar_text(today.pillars["month"]),
        "today_year_pillar": pillar_text(today.pillars["year"]),
    }


def read_fortune(payload, timeout=150):
    url = config.get("MAKE_WEBHOOK_URL")
    if not url:
        raise AIError("MAKE_WEBHOOK_URL is not set")
    try:
        r = requests.post(url, json=payload, timeout=timeout)
    except requests.RequestException as e:
        raise AIError(f"cannot reach Make: {e}") from e
    r.encoding = "utf-8"
    text = r.text.strip()
    if r.status_code != 200:
        raise AIError(f"Make answered HTTP {r.status_code}: {text[:200]}")
    if not text or text == "Accepted":          # scenario has no Webhook response, or it timed out
        raise AIError("Make did not return a reading (check the Webhook response module)")
    return text[:LINE_LIMIT]
