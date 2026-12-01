"""Read every lookup table straight from the teacher's Bazi.xls and store it in the SQL database.

The database is the DuckDB file set by DUCKDB_PATH (see config.py).

Run:  python import_workbook.py              (reads Bazi.xls in this folder)
      python import_workbook.py path/to/Bazi.xls

Each table below names the sheet range it comes from. Nothing is typed in by hand.
"""
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import xlrd

import db

HERE = Path(__file__).parent

SCHEMA = """
DROP TABLE IF EXISTS source_meta;      CREATE TABLE source_meta (key TEXT PRIMARY KEY, value TEXT);
DROP TABLE IF EXISTS stems;            CREATE TABLE stems (idx INTEGER PRIMARY KEY, thai TEXT NOT NULL);
DROP TABLE IF EXISTS branches;         CREATE TABLE branches (idx INTEGER PRIMARY KEY, thai TEXT NOT NULL);
DROP TABLE IF EXISTS solar_terms;      CREATE TABLE solar_terms (
    be_year INTEGER, month INTEGER, kind TEXT CHECK (kind IN ('jie', 'qi')),
    day INTEGER, time_frac DOUBLE, PRIMARY KEY (be_year, month, kind));
DROP TABLE IF EXISTS lookup;           CREATE TABLE lookup (
    table_name TEXT, seq INTEGER, key INTEGER, value INTEGER, PRIMARY KEY (table_name, seq));
DROP TABLE IF EXISTS hour_bands;       CREATE TABLE hour_bands (
    seq INTEGER PRIMARY KEY, start_frac DOUBLE, end_frac DOUBLE, branch INTEGER);
DROP TABLE IF EXISTS hour_stem;        CREATE TABLE hour_stem (
    hour_branch INTEGER, col INTEGER, stem INTEGER, PRIMARY KEY (hour_branch, col));
DROP TABLE IF EXISTS star_by_day_stem; CREATE TABLE star_by_day_stem (
    branch INTEGER, day_stem INTEGER, code INTEGER, PRIMARY KEY (branch, day_stem));
DROP TABLE IF EXISTS star_by_day_branch; CREATE TABLE star_by_day_branch (
    day_branch INTEGER, branch INTEGER, code INTEGER, PRIMARY KEY (day_branch, branch));
DROP TABLE IF EXISTS star_names;       CREATE TABLE star_names (code INTEGER PRIMARY KEY, name_m TEXT, name_z TEXT);
DROP TABLE IF EXISTS deity_by_month;   CREATE TABLE deity_by_month (
    month_branch INTEGER PRIMARY KEY, tian_stem INTEGER, tian_branch INTEGER, yue_stem INTEGER);
DROP TABLE IF EXISTS labels;           CREATE TABLE labels (key TEXT PRIMARY KEY, value TEXT);
"""

# small one-to-one tables on sheet cal: (name used in code, range)
LOOKUPS = {
    "cal_B20_C99": "B20:C99",    # year offset for the day pillar (80-year cycle)
    "cal_D20_E31": "D20:E31",    # month offset for the day pillar
    "cal_F20_G29": "F20:G29",    # month-stem start from the year's last digit
    "cal_T20_U31": "T20:U31",    # เทวดา branch
    "cal_V20_W31": "V20:W31",    # เทวดา step
    "cal_X20_Y29": "X20:Y29",    # เทวดา stem start (rows kept in sheet order: 1..9 then 0)
    "cal_O20_S31_S": "O20:S31",  # month -> column S
    "cal_AB23_AC31": "AB23:AC31",  # รหัส
    "cal_Z20_AA31": "Z20:AA31",  # days in each month (AA21 = February, a formula)
    "cal_H36_I45": "H36:I45",    # day stem -> column of the hour-stem table
}


def cells(sheet, rng):
    """Return the values of a range as rows; blank cells become None, whole numbers become int."""
    a, r0, b, r1 = re.match(r"([A-Z]+)(\d+):([A-Z]+)(\d+)", rng).groups()
    c0, c1, r0, r1 = col(a), col(b), int(r0) - 1, int(r1) - 1
    out = []
    for r in range(r0, r1 + 1):
        row = []
        for c in range(c0, c1 + 1):
            if sheet.cell_type(r, c) in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                row.append(None)
            else:
                v = sheet.cell_value(r, c)
                row.append(int(v) if isinstance(v, float) and v.is_integer() else v)
        out.append(row)
    return out


def col(letters):
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def build(xls_path: Path):
    wb = xlrd.open_workbook(str(xls_path))
    d, cal, gane = wb.sheet_by_name("d"), wb.sheet_by_name("cal"), wb.sheet_by_name("gane")
    con = db.connect(write=True)
    db.run_script(con, SCHEMA)

    con.executemany("INSERT INTO source_meta VALUES (?, ?)", [
        ("file", xls_path.name),
        ("sha256", hashlib.sha256(xls_path.read_bytes()).hexdigest()),
        ("imported_at", datetime.now().isoformat(timespec="seconds")),
    ])

    # names (d!J2:K12, d!L2:M14 - row 4 is blank in both)
    con.executemany("INSERT INTO stems VALUES (?, ?)", [r for r in cells(d, "J2:K12") if r[0] is not None])
    con.executemany("INSERT INTO branches VALUES (?, ?)", [r for r in cells(d, "L2:M14") if r[0] is not None])

    # solar terms: sart2 = month-start term (jie), sart1 = mid-month term (qi); A4:Y133 = year + 12 x (day, time)
    for sheet_name, kind in (("sart2", "jie"), ("sart1", "qi")):
        for row in cells(wb.sheet_by_name(sheet_name), "A4:Y133"):
            for m in range(12):
                con.execute("INSERT INTO solar_terms VALUES (?, ?, ?, ?, ?)",
                            (row[0], m + 1, kind, row[1 + 2 * m], row[2 + 2 * m]))

    # one-to-one lookups on sheet cal (column S for O20:S31)
    for name, rng in LOOKUPS.items():
        rows = cells(cal, rng)
        for seq, r in enumerate(rows):
            value = r[4] if name == "cal_O20_S31_S" else r[1]
            con.execute("INSERT INTO lookup VALUES (?, ?, ?, ?)", (name, seq, r[0], value))

    # hour bands cal!K20:N33 (start, end, -, branch) and hour stems cal!J36:O47
    for seq, r in enumerate(cells(cal, "K20:N33")):
        con.execute("INSERT INTO hour_bands VALUES (?, ?, ?, ?)", (seq, r[0], r[1], r[3]))
    for r in cells(cal, "J36:O47"):
        for c, v in enumerate(r):
            con.execute("INSERT INTO hour_stem VALUES (?, ?, ?)", (r[0], c, v))

    # star tables on sheet gane
    for r in cells(gane, "B11:L22"):                 # branch x day stem 1..10
        for k, v in enumerate(r[1:], start=1):
            con.execute("INSERT INTO star_by_day_stem VALUES (?, ?, ?)", (r[0], k, v))
    for r in cells(gane, "M11:Y22"):                 # day branch x branch 1..12
        for b, v in enumerate(r[1:], start=1):
            con.execute("INSERT INTO star_by_day_branch VALUES (?, ?, ?)", (r[0], b, v))
    con.executemany("INSERT INTO star_names VALUES (?, ?, ?)", cells(gane, "AB1:AD9"))
    con.executemany("INSERT INTO deity_by_month VALUES (?, ?, ?, ?)", cells(gane, "AE11:AH22"))
    con.executemany("INSERT INTO labels VALUES (?, ?)", [
        ("gane_AC11", gane.cell_value(10, 28)), ("gane_AC12", gane.cell_value(11, 28))])

    con.commit()
    counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in
              ("stems", "branches", "solar_terms", "lookup", "hour_bands", "hour_stem",
               "star_by_day_stem", "star_by_day_branch", "star_names", "deity_by_month")}
    con.close()
    return counts


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "Bazi.xls"
    if not src.exists():
        sys.exit(f"Can't find {src}. Put Bazi.xls in this folder or pass its path.")
    print(json.dumps(build(src), indent=1))
    print(f"Saved to {db.describe()}")
