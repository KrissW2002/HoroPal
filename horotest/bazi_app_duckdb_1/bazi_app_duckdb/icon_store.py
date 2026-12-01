"""Chart icons stored in MongoDB, looked up by kind and pinyin name.

Icon files (folder ./icons) use plain English letters only:
  stems     stem_jia.png, stem_yi.png, stem_bing.png ... stem_gui.png
  branches  branch_zi.png, branch_chou.png, branch_yin.png ... branch_hai.png
Stems and branches each have their own pinyin list, so 戊 (stem_wu) and 午 (branch_wu) stay separate.

Load the icons once:   python icon_store.py
Each becomes one document: {kind: "stem", name: "jia", chinese: "甲", index: 1, thai: "กะ", element: "ไม้", ...}
The app asks MongoDB for {kind, name}. If MongoDB isn't reachable, or an icon is missing,
the app draws the built-in SVG circle instead.

Connection: MONGO_URI and MONGO_DB in config.py (environment variable or .streamlit/secrets.toml).
Collection: "icons".
"""
import base64
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError

import config

HERE = Path(__file__).parent
MONGO_URI = config.get("MONGO_URI")
MONGO_DB = config.get("MONGO_DB")

# Same index order as the workbook: stems d!J2:K12 (0 = 癸), branches d!L2:M14 (0 = 亥)
STEM_PINYIN = ["gui", "jia", "yi", "bing", "ding", "wu", "ji", "geng", "xin", "ren"]
STEM_CHINESE = ["癸", "甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬"]
BRANCH_PINYIN = ["hai", "zi", "chou", "yin", "mao", "chen", "si", "wu", "wei", "shen", "you", "xu"]
BRANCH_CHINESE = ["亥", "子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌"]

ELEMENT = {"jia": "ไม้", "yi": "ไม้", "bing": "ไฟ", "ding": "ไฟ", "wu": "ดิน", "ji": "ดิน", "geng": "ทอง",
           "xin": "ทอง", "ren": "น้ำ", "gui": "น้ำ"}
BRANCH_ELEMENT = {"zi": "น้ำ", "chou": "ดิน", "yin": "ไม้", "mao": "ไม้", "chen": "ดิน", "si": "ไฟ", "wu": "ไฟ",
                  "wei": "ดิน", "shen": "ทอง", "you": "ทอง", "xu": "ดิน", "hai": "น้ำ"}


def file_name(kind, idx):
    """Icon file for a stem/branch index, e.g. ('stem', 1) -> 'stem_jia.png'."""
    return f"{kind}_{(STEM_PINYIN if kind == 'stem' else BRANCH_PINYIN)[idx]}.png"


def collection(client=None):
    client = client or MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    return client[MONGO_DB]["icons"]


def _prepare(col):
    """One document per (kind, name). Removes an index or documents left by an older version of the app."""
    for name, info in col.index_information().items():
        if name != "_id_" and info.get("key") != [("kind", 1), ("name", 1)]:
            col.drop_index(name)
    col.delete_many({"name": {"$in": STEM_CHINESE + BRANCH_CHINESE}})      # old Chinese-named documents
    col.create_index([("kind", ASCENDING), ("name", ASCENDING)], unique=True)


def load_icons(folder=HERE / "icons", col=None):
    """Insert or replace one document per icon file. Returns how many were loaded."""
    import bazi_tables as T
    col = col if col is not None else collection()
    _prepare(col)
    count, missing = 0, []
    for kind, pinyin, chinese, thai_names, elements in (
            ("stem", STEM_PINYIN, STEM_CHINESE, T.d_J2_K12, ELEMENT),
            ("branch", BRANCH_PINYIN, BRANCH_CHINESE, T.d_L2_M14, BRANCH_ELEMENT)):
        for idx, name in enumerate(pinyin):
            f = Path(folder) / f"{kind}_{name}.png"
            if not f.exists():
                missing.append(f.name)
                continue
            col.update_one({"kind": kind, "name": name}, {"$set": {
                "kind": kind, "name": name, "chinese": chinese[idx], "index": idx,
                "thai": thai_names[idx], "element": elements[name],
                "file": f.name, "mime": "image/png", "data": f.read_bytes(),
                "updated_at": datetime.now()}}, upsert=True)
            count += 1
    if missing:
        print("Missing files:", ", ".join(missing))
    return count


class IconStore:
    """Fetches icons by (kind, pinyin name) and keeps them in memory, so Streamlit reruns don't hit MongoDB."""

    def __init__(self, col=None):
        self.error = None
        try:
            self.col = col if col is not None else collection()
            if col is None:
                self.col.database.client.admin.command("ping")
        except PyMongoError as e:
            self.col, self.error = None, str(e).split(",")[0]

    @property
    def online(self):
        return self.col is not None

    def count(self):
        return self.col.count_documents({}) if self.online else 0

    @lru_cache(maxsize=64)
    def data_uri(self, kind, name):
        if not self.online:
            return None
        try:
            doc = self.col.find_one({"kind": kind, "name": name}, {"data": 1, "mime": 1})
        except PyMongoError:
            return None
        if not doc:
            return None
        return f"data:{doc['mime']};base64,{base64.b64encode(doc['data']).decode()}"

    def img(self, kind, name, size):
        uri = self.data_uri(kind, name)
        return None if uri is None else f'<img src="{uri}" width="{size}" height="{size}" alt="{kind} {name}">'

    def stem(self, idx, size):
        return self.img("stem", STEM_PINYIN[idx], size)

    def branch(self, idx, size):
        return self.img("branch", BRANCH_PINYIN[idx], size)


if __name__ == "__main__":
    n = load_icons()
    host = MONGO_URI.split("@")[-1]                   # don't print the password from the URI
    print(f"Loaded {n} icons into {host} (database {MONGO_DB}, collection icons)")
