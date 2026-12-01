"""Bazi calculation translated cell-by-cell from Bazi.xls (sheets d, cal, gane, p).

Every value below names the cell it reproduces, e.g. `cal_E6` is cal!E6.
Only the rules and tables in the workbook are used; nothing is added.

Index conventions (same as the sheet):
  stems    0..9  -> 0 = กุ่ย(癸), 1 = กะ(甲), 2 = อิก(乙) ... 9 = หยิ่ม(壬)      (d!J2:K12)
  branches 0..11 -> 0 = ไห(亥), 1 = จื้อ(子), 2 = ทิ่ว(丑) ... 11 = สุก(戌)    (d!L2:M14)
Inputs (d!A7:E7):
  day 1-31, month 1-12, year in พ.ศ. 2445-2574, time as hh:mm (or None = unknown), sex 1 = ชาย, 2 = หญิง
  The sheet treats a time of exactly 0 (00:00) as "time unknown" (d!B8, d!D9 ... IF(D7=0, 0, ...)).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date

import bazi_tables as T

STEM_TH = T.d_J2_K12
BRANCH_TH = T.d_L2_M14


class SheetError(Exception):
    """Raised where the sheet itself would show #N/A."""


# ---------- Excel helpers -----------------------------------------------------------------
def vlookup(key, table: dict):
    """VLOOKUP(..., TRUE) on a column sorted ascending: largest key <= lookup value."""
    best = None
    for k in sorted(k for k in table if k is not None):
        if k <= key:
            best = k
        else:
            break
    if best is None:
        raise SheetError(f"#N/A: {key}")
    v = table[best]
    return 0 if v is None else v          # blank cell returns 0 in Excel


def excel_round(x: float, digits: int = 0) -> int:
    """ROUND: halves go away from zero (Python's round() uses banker's rounding)."""
    m = 10 ** digits
    return int(math.floor(abs(x) * m + 0.5) / m) * (1 if x >= 0 else -1)


def nz(v, alt):
    """IF(x=0, alt, x)"""
    return alt if v == 0 else v


# ---------- solar-term tables (sart1 = mid-month term, sart2 = month-start term) ------------
SART2_DEFAULT_DAY = [6, 4, 6, 5, 6, 6, 7, 8, 8, 9, 8, 8]          # cal!I20:I31 fallbacks
SART1_DEFAULT_DAY = [20, 19, 20, 20, 21, 21, 22, 23, 23, 23, 22, 22]  # cal!P20:P31 fallbacks


def _sart_row(table: dict, be_year: int):
    """sart!B3:Y3 = VLOOKUP(d!C7, A4:Y133, n) (approximate on the year column)."""
    try:
        y = vlookup(be_year, {k: k for k in table})
    except SheetError:
        return None
    return table[y]


def sart_tables(be_year: int):
    """Return {month: (day, time)} for cal!H20:J31 (sart2) and cal!O20:Q31 (sart1)."""
    r2, r1 = _sart_row(T.sart2, be_year), _sart_row(T.sart1, be_year)
    jie, qi = {}, {}
    for m in range(1, 13):
        i = 2 * (m - 1)
        jie[m] = (r2[i], r2[i + 1]) if r2 else (SART2_DEFAULT_DAY[m - 1], 0)
        qi[m] = (r1[i], r1[i + 1]) if r1 else (SART1_DEFAULT_DAY[m - 1], 0)
    return jie, qi


# ---------- result containers --------------------------------------------------------------
@dataclass
class Pillar:
    stem: int | None      # None = hidden (time unknown)
    branch: int | None

    @property
    def stem_th(self):
        return "" if self.stem is None else STEM_TH[self.stem]

    @property
    def branch_th(self):
        return "" if self.branch is None else BRANCH_TH[self.branch]


@dataclass
class Result:
    inputs: dict
    age: int                                  # d!F7
    code: int                                 # d!G7  (รหัส)
    pillars: dict                             # keys: thep (B), hour (D), day (E), month (F), year (G)
    deity: dict                               # d!B8, d!D9:G9   (row "เทวดา")
    road: dict                                # d!B12, d!D12:G12 (row "ถนนชีวิต")
    luck: list = field(default_factory=list)  # d!A13:G16, left (A) to right (G)
    time_known: bool = True


# ---------- the calculation ----------------------------------------------------------------
def calculate(day: int, month: int, be_year: int, time_frac: float, sex: int, today: date | None = None) -> Result:
    """time_frac = fraction of a day (07:00 -> 7/24). 0 means unknown, as in the sheet."""
    today = today or date.today()
    A3, B3, C3, D3, E3 = day, month, be_year, time_frac, sex       # cal!A3:E3 = d!A7:E7
    M18 = D3                                                        # cal!M18 = d!D7
    jie, qi = sart_tables(C3)

    # --- รหัส (d!G7 = cal!G3) -----------------------------------------------------------
    I21, J21 = jie[2]                                               # February month-start term
    J6 = 1 if 2 > B3 else 0
    J7 = (1 if A3 < I21 else 0) if (J6 == 0 and B3 == 2) else 0
    K7 = (1 if (I21 <= A3 and I21 == A3 and D3 < J21) else 0) if B3 == 2 else 0
    J3 = 0 if (J6 + J7 + K7) == 0 else -1
    F14 = (1 if B3 <= 3 else 0) if C3 < 2483 else 0
    F15 = F14 + C3
    J5 = F15
    K3 = nz((J5 + J3 + 1) % 9, 9)
    I3 = 8 if K3 == 5 else K3
    K4 = vlookup(K3, T.cal_AB23_AC31)
    I4 = 2 if K4 == 5 else K4
    G3 = I4 if E3 == 1 else I3

    # --- year pillar (cal!G6 / G7) ------------------------------------------------------
    adj = (1 if B3 <= 3 else 0) if C3 < 2483 else 0
    N6 = (C3 - 6) % 10 + adj
    N7 = (C3 - 6 + adj) % 12
    Q17, Q18 = qi[B3]                                               # cal!Q17, Q18
    M9 = 0 if D3 < Q18 else 1
    M10 = M9 if A3 == Q17 else (0 if A3 < Q17 else 1)
    M11 = M10 if B3 == 12 else 0
    M6 = M7 = M11
    L6 = (M6 + nz(N6, 10)) % 10
    L7 = (M7 + nz(N7, 12)) % 12
    G6 = 0 if L6 == 10 else L6
    G7 = 0 if L7 == 12 else L7

    # --- month pillar (cal!F6 / F7) -----------------------------------------------------
    H18, J18 = jie[B3]                                              # cal!H18, J18
    L12 = B3 if D3 > J18 else B3 - 1
    L11 = L12 if A3 == H18 else (B3 if A3 > H18 else B3 - 1)
    F18 = vlookup(F15 % 10, T.cal_F20_G29)
    F6 = (F18 - 1 + L11) % 10
    F7 = (1 + L11) % 12

    # --- day pillar (cal!E6 / E7) -------------------------------------------------------
    B14 = (1 if B3 <= 3 else 0) if C3 < 2483 else 0
    B15 = -1 if B3 <= 2 else 0
    B16 = (B15 + B14 + C3) % 80
    B17 = nz(B16, 80)
    B18 = vlookup(B17, T.cal_B20_C99)
    D18 = vlookup(B3, T.cal_D20_E31)
    E6 = (A3 + D18 + B18) % 10
    E7 = (A3 + D18 + B18) % 12

    # --- hour pillar (cal!D6 / D7) ------------------------------------------------------
    # cal!M20:M33 marks the time band that contains the birth time; cal!N15 = VLOOKUP(1, M20:N33, 2)
    # picks that band's branch (the result Excel saved in the file).
    N15 = None
    for i, (lo, hi, br) in enumerate(T.cal_K20_N33):
        inside = (hi >= M18) if i == 0 else (hi > M18)            # cal!M20 uses >=, M21:M33 use >
        if M18 >= lo and inside:
            N15 = int(br)
            break
    if N15 is None:
        raise SheetError("time outside the sheet's hour bands")
    D7 = 0 if N15 == 12 else N15
    I35 = vlookup(E6, T.cal_H36_I45)
    D6 = T.cal_J36_O47[D7][I35]                                     # INDEX(J36:O47, D7+1, I35+1)

    # --- เทวดา column (cal!B6 / B7) -----------------------------------------------------
    O18 = B3
    Q13 = 5 / 24
    Q14 = 1 if D3 < Q13 else 0
    Q15 = 0 if D3 > Q18 else -1
    P18 = A3 + Q15 + Q14 if A3 == Q17 else A3
    # cal!R20:R31 -> only the row for this month is non-zero; VLOOKUP(O18, O20:R31, 4) returns it
    hi_lo = {1: (2, 1), 2: (1, 12), 3: (12, 11), 4: (11, 10), 5: (10, 9), 6: (9, 8),
             7: (8, 7), 8: (7, 6), 9: (6, 5), 10: (5, 4), 11: (4, 3), 12: (3, 2)}
    P_m = qi[O18][0]
    R18 = hi_lo[O18][0] if P18 < P_m else hi_lo[O18][1]
    S18 = vlookup(R18, T.cal_O20_S31_S)
    T16 = (N15 + S18) % 12                                          # cal!T11 = N15
    U16 = nz(T16, 12)
    U18 = vlookup(U16, T.cal_T20_U31)
    B7 = 0 if U18 == 12 else U18
    X16 = vlookup(U18, T.cal_V20_W31)
    W16 = nz(G6, 10)
    X17 = _vlookup_unsorted_x20(W16)
    X18 = X17 + X16 - 1
    B6 = X18 % 10

    # --- luck pillars (cal!B8:H11) ------------------------------------------------------
    K15 = G6 % 2
    K16 = 2 if K15 == 0 else K15
    K17 = 1 if E3 == K16 else -1
    AA10, AA16, Z16 = K17, A3, B3
    AB19 = jie[Z16][0]
    AC12 = 0 if D3 < J18 else -1                                    # AC13 = D3, AC14 = J18
    AB16 = AB19 + AC12
    AC10 = (Z16 - 1) % 12
    AC11 = nz(AC10, 12)
    month_len = dict(T.cal_Z20_AA31)
    month_len[2] = 29 if C3 % 4 == 3 else 28                        # cal!AA21 / AB21
    AD11 = month_len[AC11]
    AB11 = jie[12 if Z16 - 1 == 0 else Z16 - 1][0]
    AD16 = month_len[Z16]
    AB17 = jie[min(Z16 + 1, 12)][0]                                 # VLOOKUP(13, ...) -> last row (12)
    AE10 = AB19 - AA16 + 1 if (AA10 == 1 and AA16 < AB16) else 0
    AE11 = AD16 - AA16 + 1 + AB17 if (AA10 == 1 and AA16 > AB16) else 0
    AE16 = AA16 - AB19 if (AA10 == -1 and AA16 > AB16) else 0
    AE17 = AA16 + AD11 - AB11 if (AA10 == -1 and AA16 < AB16) else 0
    AE19 = AE10 + AE11 + AE16 + AE17
    AE8 = excel_round(AE19 / 3)
    H8 = 1 if AE8 == 0 else AE8
    H9 = (10 + F6 + K17) % 10
    H10 = (12 + F7 + K17) % 12
    H11 = H8 + 5
    luck = []                                                       # built from H (right) to B (left)
    s, b, start, end = H9, H10, H8, H11
    for _ in range(7):
        luck.append({"start": start, "stem": s, "branch": b, "end": end})
        s, b = (s + K17 + 10) % 10, (b + K17 + 12) % 12
        start, end = start + 10, end + 10
    luck.reverse()                                                  # d!A13:G16 shows oldest on the left

    # --- age (d!F7) -----------------------------------------------------------------------
    N2 = today.month
    N3 = (today.year - 1900) + 2443
    age = (N3 - C3) + (1 if N2 > B3 else 0)

    time_known = D3 != 0                                            # d!B8, D9, B10:D12 use IF(D7=0, 0, ...)
    pillars = {
        "thep": Pillar(B6 if time_known else None, B7 if time_known else None),
        "hour": Pillar(D6 if time_known else None, D7 if time_known else None),
        "day": Pillar(E6, E7),
        "month": Pillar(F6, F7),
        "year": Pillar(G6, G7),
    }
    deity, road = _gane({"thep": B6, "hour": D6, "day": E6, "month": F6, "year": G6},
                        {"thep": B7, "hour": D7, "day": E7, "month": F7, "year": G7})
    if not time_known:
        deity["thep"] = deity["hour"] = road["thep"] = road["hour"] = None
    return Result(
        inputs=dict(day=day, month=month, be_year=be_year, time=time_frac, sex=sex),
        age=age, code=G3, pillars=pillars, deity=deity, road=road, luck=luck, time_known=time_known,
    )


def _vlookup_unsorted_x20(key):
    """cal!X17 = VLOOKUP(W16, X20:Y29, 2). X20:X29 is 1..9 then 0, so key 10 lands on the last row."""
    rows = T.cal_X20_Y29
    for k, v in rows:
        if k == key:
            return v
    return rows[-1][1]


# ---------- gane sheet: deity names (d row 9) and star names (d row 12) ------------------------
def _gane(stem_raw: dict, branch_raw: dict):
    """gane!B2:G3: zeros become 10 (stems) / 12 (branches); the hour stem becomes 12, as gane!B2 does."""
    stem = {"hour": nz(stem_raw["hour"], 12), "day": nz(stem_raw["day"], 10), "month": nz(stem_raw["month"], 10),
            "year": nz(stem_raw["year"], 10), "thep": nz(stem_raw["thep"], 10)}
    br = {k: nz(v, 12) for k, v in branch_raw.items()}
    return _gane_strings(stem, br, ".")                             # gane!J1 = "."


def _gane_strings(stem: dict, br: dict, dot: str):
    C2, C3, D3 = stem["day"], br["day"], br["month"]
    tbl1 = {row[0]: row[1:] for row in T.gane_B10_L22[1:]}          # gane!B11:L22, columns C..L = day stem 1..10
    tbl2 = {row[0]: row[1:] for row in T.gane_M10_Y22[1:]}          # gane!M11:Y22, columns N..Y = branch 1..12
    ab = {r[0]: (r[1], r[2]) for r in T.gane_AB1_AD9}

    def v1(branch, col):                                            # VLOOKUP(branch, B10:x22, col)
        val = tbl1[branch][col - 2] if branch in tbl1 else None
        return 0 if val is None else val

    def M_row(row_key):
        b = br[row_key]
        total = 0
        for k in range(1, 11):                                      # gane!C..L, condition $C$2 = k
            cond, look = k, b
            if k == 10 and row_key == "month":
                cond = 2                                            # gane!L7 tests $C$2=2 (sheet quirk)
            if k == 10 and row_key == "year":
                look = br["month"]                                  # gane!L8 looks up $D$3 (sheet quirk)
            if C2 == cond:
                total += v1(look, k + 1)
        return total

    def Z_row(row_key):
        b = br[row_key]
        val = tbl2.get(C3, [None] * 12)[b - 1] if 1 <= b <= 12 else None
        return 0 if val is None else val

    def ab_lookup(x, col):                                          # VLOOKUP(x, AB1:AD6/9, col)
        keys = range(1, 7) if col == 3 else range(1, 10)
        best = max((k for k in keys if k <= x), default=None)
        if best is None:
            raise SheetError("#N/A")
        v = ab[best][col - 2]
        return "0" if v is None else v

    tian = {r[0]: r[1:] for r in T.gane_AE11_AH22}                  # by month branch: AF stem, AG branch, AH stem
    AE10 = tian[D3][0] or 0
    AG10 = tian[D3][1] or 0
    AH10 = tian[D3][2] or 0
    AC11, AC12 = T.gane_AC11, T.gane_AC12

    road, deity = {}, {}
    for key in ("thep", "hour", "day", "month", "year"):
        Z, M = Z_row(key), M_row(key)
        part3 = dot if Z == 0 else ab_lookup(Z, 3)
        part4 = dot if M == 0 else ab_lookup(M, 2)
        part_tian_branch = AC11 if br[key] == AG10 else dot
        road[key] = f"{part3}{part4}{part_tian_branch}"
        d7 = AC11 if stem[key] == AE10 else dot
        d8 = AC12 if stem[key] == AH10 else dot
        deity[key] = d7 + d8
    return deity, road
