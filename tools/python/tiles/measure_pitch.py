"""생성 그림의 도트 한 점이 원본에서 몇 픽셀인지 잰다(가로, 세로 따로). 규칙: docs/08-art-rules.md 2절의 3-2.

사용: python tools/tiles/measure_pitch.py terrain_wall_stone [다른 그림 ...]     (assets_src/2d/pixelfactory/<이름>-source.png)
  줄마다 색이 바뀌는 양을 재고, 그 금들이 가장 고르게 놓이는 간격(d)을 찾는다. R 은 금이 그 격자에 얼마나 모여 있는가(0~1).
  R 이 0.4 를 넘으면 믿을 만하다. 그 값을 tools/tiles/structured.py 의 PITCH 에 적는다.
  R 이 0.2 아래면 격자가 또렷하지 않은 그림이다(물건 시트가 대개 그렇다). 그런 것은 8픽셀쯤으로 본다.
"""
import sys
import numpy as np
from PIL import Image
src='assets_src/2d/pixelfactory'
def pitch(im, axis):
    d=np.abs(np.diff(im,axis=axis)).sum(axis=2)
    e=d.sum(axis=1-axis)            # 그 줄에서 색이 바뀌는 양
    e=e-np.median(e); e[e<0]=0
    x=np.arange(len(e))+1.0
    ds=np.arange(6.0,16.0,0.005)
    R=np.array([abs((e*np.exp(2j*np.pi*x/dd)).sum())/e.sum() for dd in ds])
    peaks=[(R[i],ds[i]) for i in range(1,len(ds)-1) if R[i]>R[i-1] and R[i]>=R[i+1]]
    peaks.sort(reverse=True)
    return peaks[:4]
for n in sys.argv[1:]:
    im=np.array(Image.open(f'{src}/{n}-source.png').convert('RGB')).astype(np.float32)
    for axis,label in ((1,'x'),(0,'y')):
        p=pitch(im,axis)
        size=im.shape[1] if axis==1 else im.shape[0]
        print(f'{n:22s} {label}', '  '.join(f'd={d:.3f} R={r:.2f} ({size/d:.1f} dots)' for r,d in p))
