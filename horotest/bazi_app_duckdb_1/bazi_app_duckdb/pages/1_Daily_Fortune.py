"""Website signup for the daily LINE fortune (shows up in the sidebar as a second page)."""
from datetime import date

import streamlit as st

import config
from client_store import add_web_client, db, is_linked, registration_text

st.set_page_config(page_title="ดวงรายวันทาง LINE", page_icon="🔮", layout="centered")
st.title("🔮 รับดวงรายวันทาง LINE")
st.write("กรอกวันเกิด แล้วรับรหัสไปพิมพ์ในแชท LINE ของบอท ดวงจะส่งให้ทุกเช้า")

with st.form("signup"):
    name = st.text_input("ชื่อเล่น (ไม่บังคับ)")
    born = st.date_input("วันเกิด (ค.ศ.)", value=date(1998, 10, 30),
                         min_value=date(1902, 1, 1), max_value=date(2031, 12, 31))
    known = st.checkbox("ทราบเวลาเกิด", value=True)
    t = st.time_input("เวลาเกิด", value=None, step=60) if known else None
    sex = st.radio("เพศ", ["ชาย", "หญิง"], horizontal=True)
    st.caption("กรณีเกิดก่อน 05.00 น. ให้ตั้งวันเกิดเป็นวันก่อนหน้านั้นหนึ่งวัน")
    ok = st.form_submit_button("รับรหัส")

if ok:
    hh, mm = (t.hour, t.minute) if t else (0, 0)          # 00:00 = time unknown
    text = registration_text(born.day, born.month, born.year + 543, hh, mm,
                             1 if sex == "ชาย" else 2, name.strip())
    try:
        st.session_state["code"] = add_web_client(text)
    except Exception as e:
        st.error(f"บันทึกไม่สำเร็จ: {e}")

code = st.session_state.get("code")
if code:
    friend = config.get("LINE_ADD_FRIEND_URL")
    st.success(f"รหัสของคุณ: **{code}**")
    st.markdown(
        (f"1. [เพิ่มเพื่อนบอท LINE]({friend})\n" if friend else "1. เพิ่มเพื่อนบอท LINE\n")
        + f"2. พิมพ์ในแชท: `LINK {code}`\n3. รอรับดวงพรุ่งนี้เช้า")
    if st.button("ตรวจสอบว่าเชื่อม LINE แล้วหรือยัง"):
        st.write("✅ เชื่อมแล้ว" if is_linked(code) else "⏳ ยังไม่พบ ลองพิมพ์รหัสใน LINE อีกครั้ง")

with st.expander("สถานะการส่งล่าสุด (สำหรับผู้ดูแล)"):
    try:
        runs = list(db().daily_runs.find({}, {"_id": 0}).sort("at", -1).limit(7))
        st.dataframe(runs, hide_index=True) if runs else st.write("ยังไม่มีการส่ง")
    except Exception as e:
        st.write(f"เชื่อมฐานข้อมูลไม่ได้: {e}")
