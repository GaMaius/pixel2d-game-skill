"""물목 나루 길 세 구간과 그 수첩을 지어 data/ 에 쓴다(구간마다 꺾은선은 tools/world/out/<구간>_route.json)."""
from worldkit.output import write

from .lore import journal
from .road1 import road1
from .road2 import road2
from .road3 import road3


def main():
    write("data/world/mulmok_road.json", {"areas": [road1, road2, road3]})
    write("data/journal/mulmok_road.json", journal)
