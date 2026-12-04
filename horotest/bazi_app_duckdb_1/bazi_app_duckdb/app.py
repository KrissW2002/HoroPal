"""Bazi chart - Streamlit version of Bazi.xls (sheet d + the print-out made by its macro).

Run:  streamlit run app.py
"""
from datetime import date, time
from pathlib import Path
from urllib.parse import quote

import streamlit as st

from badges import branch_svg as svg_branch, sex_svg, stem_svg as svg_stem
from bazi_calc import SheetError, calculate
from icon_store import MONGO_DB, IconStore
import config
import db
from client_store import add_web_client, is_linked, registration_text

MONTHS_TH = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
             "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]
SEX_TH = {1: "ชาย", 2: "หญิง"}

# Colours and fonts of sheet d
BLUE, RED, GREEN = "#0000ff", "#ff0000", "#008000"
THAI = "'Browallia New','BrowalliaUPC','Leelawadee UI','Tahoma',sans-serif"
TAHOMA = "Tahoma,'Leelawadee UI',sans-serif"

st.set_page_config(page_title="Bazi", page_icon="☯", layout="centered")


@st.cache_resource
def get_icons():
    return IconStore()          # MongoDB collection icons, looked up by kind + pinyin name


icons = get_icons()


def stem_svg(idx, size):        # icon from MongoDB, or the built-in SVG if it isn't there
    return icons.stem(idx, size) or svg_stem(idx, size)


def branch_svg(idx, size):
    return icons.branch(idx, size) or svg_branch(idx, size)

# ---------------------------------------------------------------- inputs (d!A7:E7 drop-downs + d!B5, d!E5)
c1, c2 = st.columns(2)
name = c1.text_input("ชือ", "")
surname = c2.text_input("นามสกุล", "")

c = st.columns([1, 1.6, 1.1, 1.3, 1])
today_ = date.today()
day = c[0].selectbox("วัน", list(range(1, 32)), index=today_.day - 1)
month = c[1].selectbox("เดือน", list(range(1, 13)), index=today_.month - 1, format_func=lambda m: MONTHS_TH[m - 1])
be_year = c[2].selectbox("พ.ศ.", list(range(2445, 2575)), index=today_.year + 543 - 2445)
unknown = c[3].checkbox("ไม่ทราบเวลา", value=False)
t = c[3].time_input("เวลา", value=time(7, 0), step=60, disabled=unknown, label_visibility="collapsed")
sex = c[4].selectbox("เพศ", [1, 2], format_func=lambda s: SEX_TH[s])

st.caption("กรณีเกิดก่อน 05.00 น. ให้ตั้งวันเกิดเป็นวันก่อนหน้านั้นหนึ่งวัน")

time_frac = 0.0 if unknown else (t.hour * 60 + t.minute) / 1440

try:
    r = calculate(day, month, be_year, time_frac, sex)
except SheetError as e:
    st.error(f"ไฟล์ Excel ให้ผลเป็น #N/A สำหรับข้อมูลนี้ ({e})")
    st.stop()


# ---------------------------------------------------------------- daily fortune on LINE (reuses the form above)
def daily_signup():
    st.subheader("🔮 รับดวงรายวันทาง LINE")
    st.caption("ใช้วันเกิดด้านบน ดวงจะส่งเข้า LINE ทุกเช้าประมาณ 08:30 น.")

    hh, mm = (0, 0) if unknown else (t.hour, t.minute)            # 00:00 = time unknown
    birth = registration_text(day, month, be_year, hh, mm, sex, name.strip())
    saved = st.session_state.get("daily_signup")                  # (birth text, code) saved in this visit
    done = bool(saved and saved[0] == birth)

    if st.button("สมัครรับดวงรายวัน", disabled=done, type="primary"):
        try:
            st.session_state["daily_signup"] = (birth, add_web_client(birth))
            st.rerun()                                            # redraw with the button turned off
        except Exception as e:
            st.error(f"บันทึกไม่สำเร็จ: {e}")

    if not done:
        return
    code = saved[1]
    friend = config.get("LINE_ADD_FRIEND_URL")                    # https://line.me/R/ti/p/@xxxxxxx
    bot_id = friend.rstrip("/").rsplit("/", 1)[-1] if "@" in friend else ""
    st.success(f"บันทึกแล้ว · รหัสของคุณ: **{code}**")
    st.markdown(f"1. [เพิ่มเพื่อนบอท LINE]({friend})" if friend else "1. เพิ่มเพื่อนบอท LINE")
    qr = Path(__file__).with_name("line_qr.png")                  # QR code of the HoroPal bot
    if qr.exists():
        st.image(str(qr), width=180, caption="สแกนเพื่อเพิ่มเพื่อน HoroPal")
    st.markdown(f"2. กดปุ่ม **เชื่อม LINE** แล้วกดส่ง (หรือพิมพ์ `LINK {code}` ในแชท)\n"
                "3. รอรับดวงพรุ่งนี้เช้า")
    b1, b2 = st.columns(2)
    if bot_id:
        b1.link_button("เชื่อม LINE", f"https://line.me/R/oaMessage/{bot_id}/?{quote('LINK ' + code)}")
    if b2.button("ตรวจสอบการเชื่อม LINE"):
        try:
            linked = is_linked(code)
        except Exception as e:
            st.error(f"เชื่อมฐานข้อมูลไม่ได้: {e}")
        else:
            st.write("✅ เชื่อมแล้ว ดวงจะเริ่มส่งพรุ่งนี้เช้า" if linked
                     else "⏳ ยังไม่พบ ลองกดเชื่อม LINE แล้วกดส่งอีกครั้ง")


daily_signup()
st.divider()                                                      # LINE section above, Bazi table below


# ---------------------------------------------------------------- layout of rows 5-16, columns A-G
def td(content="", color="#000", size=18, bold=False, font=THAI, align="center", title="", extra=""):
    w = "800" if bold else "400"
    tt = f' title="{title}"' if title else ""
    return (f'<td{tt} style="text-align:{align};color:{color};font-family:{font};font-size:{size}px;'
            f'font-weight:{w};border:none;{extra}">{content}</td>')


def pillar_cell(svg, label, title, upper):
    # sheet d borders: stem cell = medium left/right/top + thin bottom, branch cell = medium left/right/bottom
    b = ("border-left:2px solid #000;border-right:2px solid #000;"
         + ("border-top:2px solid #000;border-bottom:1px solid #000;" if upper else "border-bottom:2px solid #000;"))
    return td(f'{svg}<div style="font-size:15px;font-weight:700;line-height:1.1">{label}</div>', title=title,
              extra="padding:4px 0;" + b)


def row(cells):
    return "<tr>" + "".join(cells) + "</tr>"


p = r.pillars
tk = r.time_known
cols = [("thep", "เทวดา"), (None, ""), ("hour", "ยาม"), ("day", "วัน"), ("month", "เดือน"), ("year", "ปี")]
hhmm = "0" if not tk else f"{t.hour:02d}:{t.minute:02d}"
today = date.today()

rows = []
# row 5: name / surname / today's date (d!G5 = NOW(), red)
rows.append(row([td("ชื่อ", bold=True, size=20, align="left"),
                 f'<td colspan="2" style="color:{BLUE};font-family:{THAI};font-size:22px;border:none;border-top:1px solid #000">{name}</td>',
                 td("นามสกุล", bold=True, size=20, align="left", extra="border-top:1px solid #000"),
                 f'<td colspan="2" style="color:{BLUE};font-family:{THAI};font-size:22px;border:none;border-top:1px solid #000">{surname}</td>',
                 td(f"{today.day}/{today.month}/{today.year + 543}", color=RED, size=15)]))
# row 6: headers
rows.append(row([td(h, bold=True, size=18) for h in ["วัน", "เดือน", "พ.ศ.", "เวลา", "เพศ", "อายุ"]]))
# row 7: values (inputs in blue)
rows.append(row([td(day, BLUE, 26, True), td(month, BLUE, 26, True), td(be_year, BLUE, 26, True),
                 td(hhmm, BLUE, 26, True), td(sex, BLUE, 26, True, title=SEX_TH[sex]),
                 td(r.age, size=26, bold=True)]))
# row 8: d!B8 (red) and the label ดิถี (green)
rows.append(row([td(), td(r.deity["thep"] if tk else "0", RED, 13, font=TAHOMA), td(), td(),
                 td("ดิถี", GREEN, 18, True), td(), td()]))
# row 9: label เทวดา + d!D9:G9
rows.append(row([td(), td("เทวดา", GREEN, 18, True), td()] +
                [td(r.deity[k] if (tk or k != "hour") else "0", RED, 13, font=TAHOMA) for k in ("hour", "day", "month", "year")]))
# rows 10-11: pillars (stems on row 10, branches on row 11); A10 = 乾/坤
top = [f'<td rowspan="2" style="text-align:center;border:none" title="เพศ">{sex_svg(sex, 62)}</td>']
bot = []
for key, title in cols:
    if key is None:
        top.append(td()); bot.append(td())
        continue
    pl = p[key]
    top.append(pillar_cell(stem_svg(pl.stem, 62), pl.stem_th, title, True) if pl.stem is not None
               else pillar_cell("", "0", title, True))
    bot.append(pillar_cell(branch_svg(pl.branch, 62), pl.branch_th, title, False) if pl.branch is not None
               else pillar_cell("", "0", title, False))
rows.append(row(top))
rows.append(row(bot))
# row 12: ถนนชีวิต + d!B12, D12:G12
road = [td("ถนนชีวิต", GREEN, 18, True, align="left")]
for key, _ in cols:
    if key is None:
        road.append(td())
    else:
        v = r.road[key]
        road.append(td("0" if v is None else v, RED, 13, font=TAHOMA))
rows.append(row(road))
# rows 13-16: luck pillars, A (left) to G (right)
L = r.luck
rows.append(row([td(x["start"], size=18, bold=True) for x in L]))
rows.append(row([pillar_cell(stem_svg(x["stem"], 56), "", f'อายุ {x["start"]}-{x["end"]}', True) for x in L]))
rows.append(row([pillar_cell(branch_svg(x["branch"], 56), "", f'อายุ {x["start"]}-{x["end"]}', False) for x in L]))
rows.append(row([td(x["end"], size=18, bold=True) for x in L]))

def table(part, ncols):
    """One block of rows; every block is 700px wide, so they line up as one chart."""
    return ('<table style="border-collapse:collapse;margin:0 auto;background:#fff;table-layout:fixed;width:700px;border:none">'
            + "<colgroup>" + f'<col style="width:{700 / ncols:.4f}px">' * ncols + "</colgroup>"
            + "".join(part) + "</table>")


# rows[0] = name row (7 columns), rows[1:3] = headers + values (6 columns), rows[3:] = the rest (7 columns)
html = ('<div style="overflow-x:auto">' + table(rows[:1], 7) + table(rows[1:3], 6) + table(rows[3:], 7) + "</div>")
st.markdown(html, unsafe_allow_html=True)


with st.expander("Stem / branch names (Thai ↔ Chinese)"):
    from badges import BRANCH_BADGE, STEM_BADGE
    from bazi_calc import BRANCH_TH, STEM_TH
    st.write("  ".join(f"{STEM_TH[i]} {STEM_BADGE[i][0]}" for i in [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]))
    st.write("  ".join(f"{BRANCH_TH[i]} {BRANCH_BADGE[i][0]}" for i in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0]))

