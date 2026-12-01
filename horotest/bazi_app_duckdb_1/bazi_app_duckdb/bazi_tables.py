"""Lookup tables for bazi_calc, queried from the SQL database built from the teacher's Bazi.xls.

The database is DuckDB (DUCKDB_PATH in config.py). If it doesn't exist yet,
it is built from Bazi.xls (same folder) on first import.
The names below match the sheet ranges they come from, so bazi_calc.py reads them unchanged.
"""
from pathlib import Path

import db

HERE = Path(__file__).parent

if not db.exists():
    from import_workbook import build
    build(HERE / "Bazi.xls")

_con = db.connect()
_q = lambda sql, *a: [tuple(r) for r in _con.execute(sql, list(a)).fetchall()]


def _lookup(name):
    return {k: v for k, v in _q("SELECT key, value FROM lookup WHERE table_name = ? ORDER BY seq", name)}


def _sart(kind):
    out = {}
    for be, m, day, t in _q("SELECT be_year, month, day, time_frac FROM solar_terms WHERE kind = ? "
                            "ORDER BY be_year, month", kind):
        out.setdefault(be, []).extend([day, t])
    return out


# sheet d: names
d_J2_K12 = {i: t for i, t in _q("SELECT idx, thai FROM stems ORDER BY idx")}
d_L2_M14 = {i: t for i, t in _q("SELECT idx, thai FROM branches ORDER BY idx")}

# sheets sart2 / sart1: {พ.ศ.: [day1, time1, day2, time2, ... day12, time12]}
sart2 = _sart("jie")
sart1 = _sart("qi")

# sheet cal: small lookups
cal_B20_C99 = _lookup("cal_B20_C99")
cal_D20_E31 = _lookup("cal_D20_E31")
cal_F20_G29 = _lookup("cal_F20_G29")
cal_T20_U31 = _lookup("cal_T20_U31")
cal_V20_W31 = _lookup("cal_V20_W31")
cal_X20_Y29 = _q("SELECT key, value FROM lookup WHERE table_name = 'cal_X20_Y29' ORDER BY seq")  # sheet order
cal_O20_S31_S = _lookup("cal_O20_S31_S")
cal_AB23_AC31 = _lookup("cal_AB23_AC31")
cal_Z20_AA31 = _lookup("cal_Z20_AA31")
cal_H36_I45 = _lookup("cal_H36_I45")
cal_K20_N33 = _q("SELECT start_frac, end_frac, branch FROM hour_bands ORDER BY seq")
cal_J36_O47 = [[s for (s,) in _q("SELECT stem FROM hour_stem WHERE hour_branch = ? ORDER BY col", h)]
               for (h,) in _q("SELECT DISTINCT hour_branch FROM hour_stem ORDER BY hour_branch")]

# sheet gane: star and deity tables (first row is the sheet's header row, kept so indexes match)
gane_B10_L22 = [[None] * 11] + [[b] + [c for (c,) in _q("SELECT code FROM star_by_day_stem WHERE branch = ? "
                                                         "ORDER BY day_stem", b)]
                                for (b,) in _q("SELECT DISTINCT branch FROM star_by_day_stem ORDER BY branch")]
gane_M10_Y22 = [[None] * 13] + [[j] + [c for (c,) in _q("SELECT code FROM star_by_day_branch WHERE day_branch = ? "
                                                         "ORDER BY branch", j)]
                                for (j,) in _q("SELECT DISTINCT day_branch FROM star_by_day_branch ORDER BY day_branch")]
gane_AB1_AD9 = [list(r) for r in _q("SELECT code, name_m, name_z FROM star_names ORDER BY code")]
gane_AE11_AH22 = [list(r) for r in _q("SELECT month_branch, tian_stem, tian_branch, yue_stem FROM deity_by_month "
                                      "ORDER BY month_branch")]
gane_AC11 = _q("SELECT value FROM labels WHERE key = 'gane_AC11'")[0][0]
gane_AC12 = _q("SELECT value FROM labels WHERE key = 'gane_AC12'")[0][0]
