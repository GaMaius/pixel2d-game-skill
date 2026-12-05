"""생성 그림의 반투명 안개 바탕을 지운다: 알파 문턱 아래를 투명으로, 그 위를 불투명으로.
사용: python cut_haze.py 원본 결과 [문턱=250]
ChatGPT 가 "투명 바탕"을 어두운 안개(반투명)로 그려 오는 일이 잦다. 인물은 알파 250 이상이라 문턱으로 깨끗이 갈린다(규칙집 4.13).
가는 소품(리아의 막대기 끝)이 200~250 으로 오면 250 에서 끊겨 조각이 남는다 — 그때는 문턱을 200 으로(안개는 대개 64 아래)."""
import sys

import numpy as np
from PIL import Image

cut = int(sys.argv[3]) if len(sys.argv) > 3 else 250
a = np.array(Image.open(sys.argv[1]).convert("RGBA"))
al = a[..., 3]
print("투명", round(float((al == 0).mean()), 3), "반투명", round(float(((al > 0) & (al < 250)).mean()), 3),
      "그중 문턱 위", round(float(((al >= cut) & (al < 250)).mean()), 4))
a[al < cut] = 0
a[al >= cut, 3] = 255
Image.fromarray(a).save(sys.argv[2])
