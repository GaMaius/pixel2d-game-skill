"""바람결 → 물목 나루 길(M3)의 지역 데이터를 만든다.

사용: python tools/world/make_mulmok_road.py
만드는 것: data/world/mulmok_road.json(세 구간), data/journal/mulmok_road.json(수첩, order 2), tools/world/out/mulmok_road_*_route.json
내용은 tools/world/mulmok_road/, 공용 도구는 tools/world/worldkit/ (docs/09-code-structure.md 3절).
늘 tools/tiles/build_tiles.py 다음에 돌리고, 그 뒤 tools/unity/export_to_unity.py 로 게임에 넣는다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mulmok_road import build  # noqa: E402

if __name__ == "__main__":
    build.main()
