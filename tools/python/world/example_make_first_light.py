"""첫 검증 구간 "첫 등불"의 저작 데이터를 만든다.

사용: python tools/world/make_first_light.py
만드는 것:
  data/world/first_light.json      지역 다섯 곳(분지 한 장 + 실내 넷: 사람·물건·출구·들짐승·대사)
  data/books/first_light.json      책(교본, 사고 보고서 초안)
  data/journal/first_light.json    수첩의 여행기와 "마음에 걸리는 것"(order 1)
  data/combat/enemies/first_light.json 들짐승의 수치
  tools/world/out/basin_route.json 큰길의 꺾은선(발견 간격 표가 읽는다)
  assets/props/cliff_ramp_*.png 와 data/tiles.json 의 어깨 정의(벼랑 어깨, worldkit/cliffs.py)

내용은 tools/world/first_light/, 지역을 짓는 공용 도구는 tools/world/worldkit/ 에 있다(docs/09-code-structure.md).
늘 tools/tiles/build_tiles.py 다음에 돌리고, 그 뒤 tools/unity/export_to_unity.py 로 게임에 넣는다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from first_light import build  # noqa: E402

if __name__ == "__main__":
    build.main()
