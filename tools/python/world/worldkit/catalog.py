"""data/tiles.json(지형 타일셋·배치물 목록, tools/tiles/build_tiles.py 가 만든다)을 읽는다.
그림이 아직 없는 지형·배치물은 지역 스크립트가 다른 것으로 대신하거나 건너뛴다."""
import io
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TILES_PATH = os.path.join(ROOT, "data", "tiles.json")
PROPS_DIR = os.path.join(ROOT, "assets", "props")
WORLD_DIR = os.path.join(ROOT, "data", "world")


def all_areas():
    """data/world/*.json 의 모든 지역(지역마다 제 파일, 파일 이름 차례). 게임의 DataFiles.Areas 와 같은 차례·같은 합치기다:
    extend 인 조각은 같은 id 의 지역에 덧붙인다(이미 있는 id 의 사람이면 말을 앞에 끼우고 조건을 & 로 잇는다)."""
    out, extras = [], []
    for name in sorted(os.listdir(WORLD_DIR)) if os.path.isdir(WORLD_DIR) else []:
        if name.endswith(".json"):
            for a in json.load(io.open(os.path.join(WORLD_DIR, name), encoding="utf-8"))["areas"]:
                (extras if a.get("extend") else out).append(a)
    for x in extras:
        b = next((a for a in out if a["id"] == x["id"]), None)
        if b is None:
            continue
        for xa in x.get("actors", []):
            ba = next((a for a in b["actors"] if a["id"] == xa["id"]), None)
            if ba is None:
                b["actors"].append(xa)
                continue
            ba["talks"] = xa.get("talks", []) + ba["talks"]
            if xa.get("if"):
                ba["if"] = xa["if"] if not ba.get("if") else ba["if"] + "&" + xa["if"]
        for key in ("objects", "zones", "exits", "spawns", "enemies", "rules"):
            b.setdefault(key, []).extend(x.get(key, []))
    return out


def load():
    if not os.path.exists(TILES_PATH):
        return {"terrains": [], "props": []}
    return json.load(io.open(TILES_PATH, encoding="utf-8"))


class Catalog:
    def __init__(self):
        cat = load()
        self.terrains = {t["id"] for t in cat["terrains"]}
        self.props = {p["id"]: p for p in cat["props"]}

    def terr(self, name, fallback):
        """그 지형의 타일셋이 아직 없으면 있는 것으로 대신한다(그림이 도착하면 다시 만든다)."""
        return name if name in self.terrains else fallback

    def roof_props(self):
        return {k: p for k, p in self.props.items() if k.startswith("roof_") and "roof_inset" in p}
