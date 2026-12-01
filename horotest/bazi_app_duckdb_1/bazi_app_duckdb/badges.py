"""Coloured badges for stems and branches, redrawn from the pictures on the hidden sheet `p` of Bazi.xls.

The workbook's macro (see1) copies one picture from p!A1:L2 onto each pillar cell:
  p!A1:L1 = branches 1..11 then 0 (L1),  p!A2:J2 = stems 1..9 then 0 (J2),  p!A3/B3 = 乾 / 坤 (sex 1 / 2).
Each picture is a filled circle: big character on top, and for branches the hidden stems in a band at the
bottom (left / middle / right, in the same positions and colours as the original picture). A coloured ring
(the AutoShape over each picture) frames it. Colours were sampled from the pictures and shapes themselves.
"""

# stem index -> (character, fill, character colour, ring colour)          source cell on sheet p
STEM_BADGE = {
    1: ("甲", "#00ff00", "#000000", "#339966"),   # A2
    2: ("乙", "#00ff00", "#000000", "#339966"),   # B2
    3: ("丙", "#ff0000", "#000000", "#993300"),   # C2
    4: ("丁", "#ff0000", "#000000", "#993300"),   # D2
    5: ("戊", "#ffff00", "#000000", "#ffcc00"),   # E2
    6: ("己", "#ffff00", "#000000", "#ffcc00"),   # F2
    7: ("庚", "#ffffff", "#000000", "#000000"),   # G2
    8: ("辛", "#ffffff", "#000000", "#000000"),   # H2
    9: ("壬", "#0000e7", "#ffffff", "#000080"),   # I2
    0: ("癸", "#0a01ff", "#ffffff", "#000080"),   # J2
}

# branch index -> (character, fill, character colour, ring colour, bottom band)
# band = list of (hidden stem, colour) from left to right; one entry = small character only, no band
BRANCH_BADGE = {
    1: ("子", "#4729ff", "#ffffff", "#333399", [("癸", None)]),                                         # A1
    2: ("丑", "#ffff00", "#000000", "#ffcc00", [("癸", "#000099"), ("己", "#ffff00"), ("辛", "#ffffff")]),  # B1
    3: ("寅", "#86ff48", "#000000", "#339966", [("丙", "#ff3805"), ("甲", "#49961b"), ("戊", "#ffff38")]),  # C1
    4: ("卯", "#00ff00", "#000000", "#339966", [("乙", None)]),                                         # D1
    5: ("辰", "#ffff00", "#000000", "#ffcc00", [("乙", "#04fd00"), ("戊", "#ffff00"), ("癸", "#000066")]),  # E1
    6: ("巳", "#ff0000", "#000000", "#993300", [("庚", "#ffffff"), ("丙", "#ff0000"), ("戊", "#ffa601")]),  # F1
    7: ("午", "#ff2700", "#000000", "#993300", [("己", "#ffc825"), ("丁", "#ff2700")]),                  # G1
    8: ("未", "#ffff00", "#000000", "#ffcc00", [("丁", "#ff0000"), ("己", "#ffff00"), ("乙", "#01fe00")]),  # H1
    9: ("申", "#ffffff", "#000000", "#000000", [("壬", "#251a99"), ("庚", "#ffffff"), ("戊", "#ffea22")]),  # I1
    10: ("酉", "#ffffff", "#000000", "#000000", [("辛", None)]),                                        # J1
    11: ("戌", "#ffff00", "#000000", "#ffcc00", [("辛", "#ffffff"), ("戊", "#ffff00"), ("丁", "#ff0000")]),  # K1
    0: ("亥", "#000070", "#ffffff", "#000080", [("壬", "#000070"), ("甲", "#17ff00")]),                  # L1
}

SEX_BADGE = {1: "乾", 2: "坤"}   # p!A3 / p!B3 (black disc, white character, no ring)

_FONT = "'KaiTi','STKaiti','DFKai-SB','Noto Serif CJK SC','SimSun','MingLiU',serif"
_DARK = {"#000066", "#000070", "#000099", "#251a99", "#0000e7", "#0a01ff", "#4729ff"}


def _ink(fill):
    return "#ffffff" if fill in _DARK else "#000000"


def _svg(body, size, clip_id):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 100 100">'
            f'<defs><clipPath id="{clip_id}"><circle cx="50" cy="50" r="46"/></clipPath></defs>{body}</svg>')


def stem_svg(idx, size=64):
    ch, fill, ink, ring = STEM_BADGE[idx]
    cid = f"cs{idx}"
    body = (f'<circle cx="50" cy="50" r="46" fill="{fill}"/>'
            f'<text x="50" y="52" font-family="{_FONT}" font-size="58" font-weight="700" fill="{ink}" '
            f'text-anchor="middle" dominant-baseline="central">{ch}</text>'
            f'<circle cx="50" cy="50" r="46" fill="none" stroke="{ring}" stroke-width="4"/>')
    return _svg(body, size, cid)


def branch_svg(idx, size=64):
    ch, fill, ink, ring, band = BRANCH_BADGE[idx]
    cid = f"cb{idx}"
    parts = [f'<g clip-path="url(#{cid})"><rect x="0" y="0" width="100" height="100" fill="{fill}"/>']
    top = 67
    if len(band) == 1:                                  # single hidden stem: small character at the bottom
        parts.append(f'<text x="50" y="84" font-family="{_FONT}" font-size="17" font-weight="700" '
                     f'fill="{ink}" text-anchor="middle" dominant-baseline="central">{band[0][0]}</text>')
    else:
        edges = [0, 38, 62, 100] if len(band) == 3 else [0, 50, 100]
        for (stem, colour), x0, x1 in zip(band, edges, edges[1:]):
            parts.append(f'<rect x="{x0}" y="{top}" width="{x1 - x0}" height="{100 - top}" fill="{colour}"/>')
            parts.append(f'<text x="{(x0 + x1) / 2}" y="{top + 13}" font-family="{_FONT}" font-size="17" '
                         f'font-weight="700" fill="{_ink(colour)}" text-anchor="middle" '
                         f'dominant-baseline="central">{stem}</text>')
        parts.append(f'<line x1="0" y1="{top}" x2="100" y2="{top}" stroke="#333" stroke-width="1.2"/>')
        for x in edges[1:-1]:
            parts.append(f'<line x1="{x}" y1="{top}" x2="{x}" y2="100" stroke="#333" stroke-width="1.2"/>')
    parts.append(f'<text x="50" y="35" font-family="{_FONT}" font-size="50" font-weight="700" fill="{ink}" '
                 f'text-anchor="middle" dominant-baseline="central">{ch}</text></g>')
    parts.append(f'<circle cx="50" cy="50" r="46" fill="none" stroke="{ring}" stroke-width="4"/>')
    return _svg("".join(parts), size, cid)


def sex_svg(sex, size=64):
    ch = SEX_BADGE[sex]
    body = (f'<circle cx="50" cy="50" r="47" fill="#1a1a1a"/>'
            f'<text x="50" y="52" font-family="{_FONT}" font-size="56" font-weight="700" fill="#ffffff" '
            f'text-anchor="middle" dominant-baseline="central">{ch}</text>')
    return _svg(body, size, f"sx{sex}")
