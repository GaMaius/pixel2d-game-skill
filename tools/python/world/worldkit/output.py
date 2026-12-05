"""만든 데이터를 저장소의 data/ 등에 쓴다(UTF-8, 줄 끝 LF, 들여쓰기 1). 같은 입력이면 늘 같은 바이트가 나온다."""
import io
import json
import os

from .catalog import ROOT


def write(rel, obj):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")
    print("wrote", rel)
