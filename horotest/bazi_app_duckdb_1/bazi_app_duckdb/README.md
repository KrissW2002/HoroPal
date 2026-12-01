# Bazi chart (from Bazi.xls) — DuckDB + MongoDB Atlas

A Streamlit version of the teacher's workbook `Bazi.xls`. The counting rules, lookup tables and colours come only
from that workbook. The lookup tables are stored in **DuckDB** and the chart icons in **MongoDB Atlas**.

The full step-by-step setup is in `Setup_Guide_DuckDB_MongoDB_Atlas.pdf`. Short version:

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml   :: then put your Atlas MONGO_URI in it
python import_workbook.py      :: Bazi.xls -> bazi.duckdb
python icon_store.py           :: icons\*.png -> MongoDB Atlas (database bazi, collection icons)
python check_example.py        :: should end with 20/20
streamlit run app.py
```

## How it fits together

```
Bazi.xls ──import_workbook.py──> bazi.duckdb ──bazi_tables.py (SQL)──> bazi_calc.py ──┐
icons/*.png ──icon_store.py──> MongoDB Atlas ──IconStore (find_one by kind + pinyin)──┤──> app.py ──> browser
                                               (badges.py SVG if an icon is missing) ─┘
```

## Files

| File | What it is |
|---|---|
| `app.py` | The page: the inputs from row 7 of sheet `d`, then rows 5–16 laid out in the same columns as the sheet |
| `bazi_calc.py` | The calculation, translated cell by cell from sheets `cal`, `gane` and `d` |
| `config.py` | Reads `DUCKDB_PATH`, `MONGO_URI`, `MONGO_DB` from environment variables or `.streamlit/secrets.toml` |
| `db.py` | Opens the DuckDB file (read-only for the app) |
| `import_workbook.py` | Reads every lookup table straight from `Bazi.xls` into DuckDB |
| `bazi.duckdb` | The DuckDB database, already built from `Bazi.xls` |
| `bazi_tables.py` | Queries DuckDB and hands the tables to `bazi_calc.py` |
| `icons/` | The 22 decorated icons, named in pinyin: `stem_jia.png` … `stem_gui.png`, `branch_zi.png` … `branch_hai.png` |
| `icon_store.py` | Loads `icons/` into MongoDB and fetches each icon by kind and pinyin name |
| `badges.py` | SVG circles used when an icon isn't in MongoDB (and for 乾/坤) |
| `check_example.py` | Checks the calculation against the values Excel saved in `Bazi.xls` |
| `sql_examples_duckdb.sql` | Example queries to try on `bazi.duckdb` |
| `.streamlit/secrets.toml.example` | Template for your connection settings |
| `Setup_Guide_DuckDB_MongoDB_Atlas.pdf` | Step-by-step setup guide |
| `bazi_workflow.png` / `.svg` | Workflow chart |

## DuckDB tables (all from Bazi.xls)

| Table | From |
|---|---|
| `solar_terms` (be_year, month, kind, day, time_frac) | `sart2` (kind `jie`, month-start) and `sart1` (kind `qi`, mid-month), A4:Y133 |
| `lookup` (table_name, seq, key, value) | the small tables on `cal`: B20:C99, D20:E31, F20:G29, T20:U31, V20:W31, X20:Y29, O20:S31, AB23:AC31, Z20:AA31, H36:I45 |
| `hour_bands`, `hour_stem` | `cal!K20:N33`, `cal!J36:O47` |
| `star_by_day_stem`, `star_by_day_branch`, `star_names`, `deity_by_month`, `labels` | `gane!B11:L22`, `gane!M11:Y22`, `gane!AB1:AD9`, `gane!AE11:AH22`, `gane!AC11:AC12` |
| `stems`, `branches` | `d!J2:K12`, `d!L2:M14` |
| `source_meta` | which file was imported, its sha256, and when |

Times are stored as fractions of a day (DOUBLE), as Excel stores them.
DuckDB lets only one program write to a file at a time: stop the app before running `import_workbook.py` again.

## MongoDB documents (collection `icons`)

One document per icon, found by `kind` + `name` (pinyin, English letters only):

`{kind: "stem", name: "jia", chinese: "甲", index: 1, thai: "กะ", element: "ไม้", file: "stem_jia.png", mime: "image/png", data: <PNG>}`

| Kind | Index 0 → 9 / 0 → 11 (same order as the workbook) |
|---|---|
| stem | gui 癸, jia 甲, yi 乙, bing 丙, ding 丁, wu 戊, ji 己, geng 庚, xin 辛, ren 壬 |
| branch | hai 亥, zi 子, chou 丑, yin 寅, mao 卯, chen 辰, si 巳, wu 午, wei 未, shen 申, you 酉, xu 戌 |

`stem_wu` (戊) and `branch_wu` (午) share a pinyin, which is why the lookup uses `kind` and `name` together
(a unique index on both). To change an icon, replace its PNG in `icons/` (keep the file name), run
`python icon_store.py`, then press "ล้างแคชไอคอน" in the app.

## Where things sit (same as sheet d)

- Row 7: วัน, เดือน, พ.ศ., เวลา, เพศ (inputs, blue), อายุ, รหัส
- Rows 10–11: column B = เทวดา, D = ยาม (hour), E = วัน (day), F = เดือน (month), G = ปี (year); A = 乾/坤
- Row 9 (เทวดา) and row 12 (ถนนชีวิต): the names from sheet `gane`, in red
- Rows 13–16: ten-year luck pillars, start age on top and end age below, oldest on the left

## Rules kept exactly as the workbook has them

- The year pillar turns over after the mid-December solar term (from `sart1`), not at Chinese New Year or Lichun.
- For years before พ.ศ. 2484, January–March use the old Thai year (the year changed in April). Enter the year the
  way the workbook expects.
- A birth time of exactly 00:00 counts as "time unknown". The เทวดา and hour columns then show 0.
- The day does not change at 23:00.
- Some formulas on sheet `gane` look like typing mistakes (L7 tests `$C$2=2`, and L8 looks up `$D$3`). They are
  copied as they are, because they affect the row 12 names.

## The one place the translation follows Excel instead of the formula text

`cal!N15 = VLOOKUP(1, M20:N33, 2)` searches a column of 0s and 1s, which isn't sorted, using approximate match.
Excel returns the row whose time band contains the birth time. That's the value saved in the file
(07:00 → ซิ้ง). LibreOffice returns the last row instead. `bazi_calc.py` uses the Excel result.
