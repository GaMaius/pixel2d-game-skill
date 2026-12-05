"""건물 일곱 채를 더 촘촘한 도트로 다시 뽑는다(이미지 생성 도구, 2026-11-22).
사용: python tools/pixelfactory/batches/make_batch_buildings42.py  →  tools/pixelfactory/batches/batch_buildings42.json
      (원본에서는 자동 입력 도구로 넘겼다) tools/pixelfactory/batches/batch_buildings42.json --redo

왜: make_batch_buildings41 로 받은 집은 모양은 좋았지만 한 점이 약 7픽셀이라 오두막이 148×220점, 문이 60점이었다.
우리 인물은 85점이고 크기 표의 문은 120점이다. 그대로 쓰면 문이 사람보다 작고, 2배로 키우면 점이 인물보다 두 배 굵다.
사용자 결정: "더 촘촘히 다시 뽑아"(2026-11-22).
원인: 요청문의 격자가 128×192(세로 그림)였다. chatgpt_queue.wrap 이 "Compose for a 128 wide by 192 high pixel grid" 라고 적어
생성기가 한 점을 8픽셀쯤으로 그렸다. 이번에는 288×432(한 점 약 3.6픽셀)로 적고, 잘게 찍으라는 문장을 더한다.
목표: 오두막의 문이 약 110점이 되게(받은 그림에서 문은 건물 높이의 약 27%였다 → 건물 약 400점).
그림 내용은 41과 같다(문은 가로 한가운데, 앞을 보고 45도쯤 위에서, 가파른 박공지붕).
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                   # 이웃 묶음(make_batch_*)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # view.py

from make_batch_buildings41 import batch as BATCH41  # noqa: E402  (41 의 요청문을 그대로 쓴다)

FINE = ("PIXEL SIZE (very important): FINE high-resolution pixel art with SMALL pixels. The building is about 400 art "
        "pixels tall and 260 art pixels wide, so each art pixel is a small square block of about 3 to 4 image pixels. "
        "Do NOT draw chunky low-resolution pixels; keep crisp square pixels on that fine grid with rich small details "
        "(individual straw strands, roof tiles, wood grain, stone joints). ")
PORT = {"width": 288, "height": 432}
LAND = {"width": 432, "height": 288}

# 방앗간(2026-11-23): 시키지 않은 물레방아가 붙어 왔다. 방앗간은 물 없는 마른 골짜기에 있어 바퀴가 마른 땅에 섰다.
NO_WHEEL = ("There is NO water wheel, NO stream, NO water and NO windmill sails: the mill stands in a dry valley and its "
            "millstone is turned inside by hand. ")

batch = []
for it in BATCH41:
    d = dict(it)
    d["prompt"] = FINE + it["prompt"]
    if it["name"] == "bld_mill":
        d["prompt"] = d["prompt"].replace("one small window. ", "one small window. " + NO_WHEEL)
        assert NO_WHEEL in d["prompt"]
    d.update(LAND if it["width"] > it["height"] else PORT)
    batch.append(d)

out = os.path.join(os.path.dirname(__file__), "batch_buildings42.json")
io.open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(batch, ensure_ascii=False, indent=2) + "\n")
print(out, len(batch), [(b["name"], b["width"], b["height"]) for b in batch])
