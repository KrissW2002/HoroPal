"""Compare today's chart with a client's chart and write the daily message (Thai).

Indexes follow the workbook: stems 0..9 = 癸甲乙丙丁戊己庚辛壬, branches 0..11 = 亥子丑寅卯辰巳午未申酉戌.

Rules used (standard Bazi, kept small on purpose):
  1. Ten Gods: today's day stem compared with the client's day stem (日主, the "day master").
  2. Today's day branch against the client's day branch and year branch:
       clash 冲 (opposite branches)  -> score -1
       combine 六合                  -> score +1
  3. Lucky colour = colour of the element that produces the day master (印).
"""
from datetime import date

from bazi_calc import BRANCH_TH, STEM_TH

STEM_CN = "癸甲乙丙丁戊己庚辛壬"
BRANCH_CN = "亥子丑寅卯辰巳午未申酉戌"
ELEMENT_TH = ["ไม้", "ไฟ", "ดิน", "ทอง", "น้ำ"]            # wood fire earth metal water
COLOUR_TH = ["เขียว", "แดง ชมพู", "เหลือง น้ำตาล", "ขาว ทอง เงิน", "ดำ น้ำเงิน"]
BRANCH_ELEMENT = [4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4]          # 子丑寅卯辰巳午未申酉戌亥 (子 first)
MONTH_TH = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
            "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]


def stem_element(i):
    s = (i - 1) % 10                  # 甲 = 0
    return s // 2, s % 2 == 0         # (element, is_yang)


def branch_std(i):
    return (i - 1) % 12               # 子 = 0


def pillar_name(p):
    return f"{STEM_CN[p.stem]}{BRANCH_CN[p.branch]} ({STEM_TH[p.stem]}-{BRANCH_TH[p.branch]})"


# ---------- 1. Ten Gods ---------------------------------------------------------------------
def ten_god(dm_stem, other_stem):
    d, dy = stem_element(dm_stem)
    t, ty = stem_element(other_stem)
    same = dy == ty
    if t == d:
        return "比肩" if same else "劫财"
    if t == (d + 1) % 5:
        return "食神" if same else "伤官"
    if t == (d + 2) % 5:
        return "偏财" if same else "正财"
    if d == (t + 2) % 5:
        return "七杀" if same else "正官"
    return "偏印" if same else "正印"


# name, base score (1-5), work, money, love, advice
GODS = {
    "比肩": ("ดาวเพื่อน", 3, "มีคนช่วยงาน ทำงานเป็นทีมได้ผลดี",
             "รายจ่ายที่ต้องแบ่งกับคนอื่น ระวังการให้ยืม", "คุยกันแบบเพื่อน สบายใจ",
             "ร่วมมือดีกว่าแข่งขัน"),
    "劫财": ("ดาวคู่แข่ง", 2, "มีคู่แข่งหรือคนแย่งผลงาน ทำงานให้รอบคอบ",
             "ระวังเสียเงินโดยไม่จำเป็น ไม่ควรค้ำประกันใคร", "ระวังความหึงหวงหรือมือที่สาม",
             "เก็บแผนสำคัญไว้กับตัวก่อน"),
    "食神": ("ดาวความสุข", 4, "ความคิดสร้างสรรค์ไหลลื่น งานออกมาสวย",
             "มีโอกาสจากงานอดิเรกหรือฝีมือของตัวเอง", "บรรยากาศอบอุ่น เหมาะชวนกันไปทานข้าว",
             "ทำสิ่งที่ชอบ และให้เวลาพักผ่อน"),
    "伤官": ("ดาวแสดงออก", 3, "ไอเดียดี แต่ระวังคำพูดกับหัวหน้า",
             "ใช้จ่ายตามอารมณ์ได้ง่าย", "พูดตรงเกินไปอาจทำให้อีกฝ่ายน้อยใจ",
             "คิดก่อนพูด แล้วไอเดียจะได้ผล"),
    "偏财": ("ดาวลาภลอย", 4, "มีโอกาสใหม่หรือคนใหม่ ๆ เข้ามา",
             "มีลาภลอยเล็ก ๆ แต่อย่าเสี่ยงเกินตัว", "เจอคนใหม่ได้ง่าย มีเสน่ห์",
             "ออกไปพบผู้คน แล้วโอกาสจะมา"),
    "正财": ("ดาวทรัพย์", 5, "ขยันแล้วได้ผลตอบแทนตามแรง",
             "รายรับมั่นคง เหมาะทบทวนแผนการเงิน", "ความสัมพันธ์มั่นคง ไว้ใจกันได้",
             "ทำตามแผนที่วางไว้ทีละขั้น"),
    "七杀": ("ดาวแรงกดดัน", 2, "งานด่วน แรงกดดันสูง",
             "ระวังค่าใช้จ่ายฉุกเฉิน", "อารมณ์ร้อนง่าย ใจเย็นกับคนใกล้ตัว",
             "ทำทีละอย่าง อย่ารับปากเกินตัว"),
    "正官": ("ดาวเกียรติ", 4, "ผู้ใหญ่เห็นผลงาน เหมาะงานเอกสารและสัญญา",
             "การเงินเป็นไปตามปกติ", "ได้ภาพของคนมีความรับผิดชอบ น่าเชื่อถือ",
             "ทำตามระเบียบ แล้วงานจะราบรื่น"),
    "偏印": ("ดาวปัญญา", 3, "เหมาะค้นคว้าและเรียนรู้คนเดียว",
             "ยังไม่ควรตัดสินใจเรื่องเงินก้อนใหญ่", "อยากมีเวลาส่วนตัว บอกคนใกล้ตัวให้เข้าใจ",
             "อ่านหรือเรียนรู้สิ่งใหม่"),
    "正印": ("ดาวผู้อุปถัมภ์", 5, "มีผู้ใหญ่หรือคนเก่งคอยช่วย",
             "ได้รับการสนับสนุน ขอความช่วยเหลือได้", "ได้รับความเอาใจใส่ อบอุ่น",
             "ปรึกษาผู้ใหญ่ก่อนตัดสินใจ"),
}


# ---------- 2. branch relations ------------------------------------------------------------
def branch_relation(a, b):
    x, y = branch_std(a), branch_std(b)
    if (x - y) % 12 == 6:
        return "clash"
    if (x + y) % 12 == 1:
        return "combine"
    if x == y:
        return "same"
    return None


def branch_notes(today_branch, client):
    notes, delta = [], 0
    day_b, year_b = client.pillars["day"].branch, client.pillars["year"].branch
    tb = BRANCH_CN[today_branch]
    r = branch_relation(today_branch, day_b)
    if r == "clash":
        delta -= 1
        notes.append(f"⚠️ {tb} ปะทะกิ่งวันเกิด {BRANCH_CN[day_b]} — ระวังเรื่องกะทันหัน เดินทางเผื่อเวลา")
    elif r == "combine":
        delta += 1
        notes.append(f"✨ {tb} ประสานกับกิ่งวันเกิด {BRANCH_CN[day_b]} — เจรจาและพบปะผู้คนได้ดี")
    elif r == "same":
        notes.append(f"🔁 {tb} ตรงกับกิ่งวันเกิด — เรื่องเดิมอาจวนกลับมาให้จัดการ")
    r = branch_relation(today_branch, year_b)
    if r == "clash":
        delta -= 1
        notes.append(f"⚠️ {tb} ปะทะกิ่งปีเกิด {BRANCH_CN[year_b]} — ใจเย็นกับเรื่องในบ้าน")
    elif r == "combine":
        delta += 1
        notes.append(f"✨ {tb} ประสานกับกิ่งปีเกิด {BRANCH_CN[year_b]} — ครอบครัวสนับสนุน")
    return notes, delta


# ---------- 3. the message -----------------------------------------------------------------
def thai_date(d: date):
    return f"{d.day} {MONTH_TH[d.month - 1]} {d.year + 543}"


def compose(client, today, on: date, name=""):
    """client, today: bazi_calc.Result. Returns (score 1..5, ten god, message text)."""
    dm = client.pillars["day"].stem
    td = today.pillars["day"]
    god = ten_god(dm, td.stem)
    label, base, work, money, love, advice = GODS[god]
    notes, delta = branch_notes(td.branch, client)
    score = max(1, min(5, base + delta))
    el, yang = stem_element(dm)
    lucky = COLOUR_TH[(el - 1) % 5]                     # element that produces the day master

    lines = [
        f"🔮 ดวงประจำวัน {thai_date(on)}",
        f"สวัสดีคุณ{name}" if name else "สวัสดีค่ะ",
        "",
        f"วันนี้: {pillar_name(td)}",
        f"ธาตุประจำตัวคุณ: {STEM_CN[dm]} {ELEMENT_TH[el]}{'หยาง' if yang else 'หยิน'}",
        f"ดาวของวัน: {god} {label}",
        f"ภาพรวม: {'★' * score}{'☆' * (5 - score)}",
        "",
        f"💼 งาน: {work}",
        f"💰 การเงิน: {money}",
        f"❤️ ความรัก: {love}",
        *notes,
        f"🎨 สีเสริมดวง: {lucky}",
        f"👉 {advice}",
        "",
        "(เพื่อความบันเทิง · พิมพ์ ยกเลิก เพื่อหยุดรับ)",
    ]
    return score, god, "\n".join(lines)
