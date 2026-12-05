"""첫 등불을 지어 data/ 에 쓴다. 차례: 장면(scenes) → 분지(basin) → 실내(interiors) → 책·수첩·들짐승(lore)."""
from worldkit.output import write
from worldkit.tilemap import TILE

from . import interiors  # noqa: F401  (실내 네 곳을 짓는다)
from .basin import BASIN_ROWS, CLIMB, MAIN, at, basin
from .lore import books, enemies, journal
from .scenes import hut, inn, ruin_greenhouse, ruin_lab


def main():
    # 공기의 움직임: 바깥은 바람(잎과 바람결), 방 안은 떠다니는 먼지, 온실은 내려앉는 재.
    for a in (inn, hut, ruin_lab):
        a["ambient"] = "dust"
    ruin_greenhouse["ambient"] = "ash"
    # 물든 땅의 가장자리: 붙인 불이 바깥의 절반밖에 가지 못한다(docs/02-systems.md 3.1절의 환경 표).
    # 초기 설계값: 바깥 기준 90초의 절반. 재먹이가 다가와 먹는 데 5~10초가 걸리므로, 켜 두고 딴 데를 볼 여유는 주되 내버려 두면 꺼진다.
    ruin_greenhouse["fire_life"] = 45

    world = {"areas": [basin, inn, hut, ruin_lab, ruin_greenhouse]}
    write("data/world/first_light.json", world)
    # 큰길(마을 문 → 앞마당)의 꺾은선: 맵 좌표(화면 픽셀, 아래가 0). 게임은 쓰지 않고 발견 간격 표(tools/world/discovery_table.py)가 읽는다.
    write("tools/world/out/basin_route.json", {"map_h": len(BASIN_ROWS), "tile": TILE,
                                               "route": [list(at(c, r)) for c, r in MAIN + CLIMB[1:]]})
    # 지역마다 제 파일(docs/09 3절). 게임은 폴더의 파일을 모두 읽어 합친다. 수첩은 order 차례로 잇는다(첫 등불이 1).
    write("data/books/first_light.json", books)
    write("data/journal/first_light.json", dict(order=1, **journal))
    write("data/combat/enemies/first_light.json", enemies)
