"""서막의 맺음을 지어 data/ 에 쓴다."""
from worldkit.output import write

from .case import AREAS, journal


def main():
    write("data/world/prologue_end.json", {"areas": AREAS})
    write("data/journal/prologue_end.json", journal)
