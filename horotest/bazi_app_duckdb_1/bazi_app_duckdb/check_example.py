"""Checks bazi_calc against the values Excel saved in Bazi.xls (30 Oct 2541, 07:00, male).

Run:  python check_example.py
"""
from datetime import date
from bazi_calc import calculate, STEM_TH, BRANCH_TH

r = calculate(30, 10, 2541, 7 / 24, 1, today=date(2026, 12, 1))
got = {
    "F7": r.age, "G7": r.code,
    "B10": r.pillars["thep"].stem_th, "B11": r.pillars["thep"].branch_th,
    "D10": r.pillars["hour"].stem_th, "D11": r.pillars["hour"].branch_th,
    "E10": r.pillars["day"].stem_th, "E11": r.pillars["day"].branch_th,
    "F10": r.pillars["month"].stem_th, "F11": r.pillars["month"].branch_th,
    "G10": r.pillars["year"].stem_th, "G11": r.pillars["year"].branch_th,
    "E12": r.road["day"], "F12": r.road["month"],
    "A13": r.luck[0]["start"], "A14": STEM_TH[r.luck[0]["stem"]], "A15": BRANCH_TH[r.luck[0]["branch"]],
    "G13": r.luck[6]["start"], "G14": STEM_TH[r.luck[6]["stem"]], "G15": BRANCH_TH[r.luck[6]["branch"]],
}
saved = {  # values stored in Bazi.xls, sheet d
    "F7": 29, "G7": 2, "B10": "กะ", "B11": "เอี้ยง", "D10": "แก", "D11": "ซิ้ง", "E10": "แก", "E11": "สุก",
    "F10": "หยิ่ม", "F11": "สุก", "G10": "โบ้ว", "G11": "เอี้ยง",
    "E12": "ฮั่วไก่,อั่งเอี่ยม.", "F12": "ฮั่วไก่,อั่งเอี่ยม.",
    "A13": 63, "A14": "กี้", "A15": "จี๋", "G13": 3, "G14": "กุ่ย", "G15": "ไห",
}
bad = [k for k in saved if got[k] != saved[k]]
for k in saved:
    print(("PASS" if k not in bad else "FAIL"), k, got[k], "| saved:", saved[k])
print(f"\n{len(saved) - len(bad)}/{len(saved)} match the saved workbook")
