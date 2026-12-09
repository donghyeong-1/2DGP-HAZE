"""O3 결전 방 원경 far_origin.png 굽기 (2026-12-09, code-drawn 가공. 새 그림 생성 없음).

  python tools/make_far_origin.py            # assets/backgrounds/far_origin.png
  python tools/make_far_origin.py --look     # shots/fx/far_origin_look.png (원경 + N-00 + 주인공 크기 비교)만

설계(지휘 쪽): 아크가 쓰러지면 결전 방 원경이 어둡고 차갑게 바뀐다(room.set_far). 사용자 "(결전 방 배경) 다시 만들어도 된다".
바탕은 게임의 3구역 원경 far_haze.png(Codex T49 그림, 2배)를 그대로 쓰고 코드로만 손댄다:
  1. 1배(960x540)로 되돌려 밝기를 0.36으로 낮추고 푸른 쪽으로 식힌다(R 0.78, G 0.86, B 1.18) -> 칼·이펙트의 진홍이 뜬다.
  2. 위·아래·가장자리를 더 어둡게(비네트) -> 가운데 싸움터가 눈에 들어온다.
  3. 방 가운데 위에 아주 옅은 루비빛 기둥(N-00이 내려온 자리)을 더한다 (밝기 +18 이하, 진홍 이펙트보다 한참 어둡다).
  4. 32단계로 색을 줄이고 최근접 2배 -> 1920x1080, 점 2px 규칙을 지킨다.
"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'assets', 'backgrounds', 'far_haze.png')
OUT = os.path.join(ROOT, 'assets', 'backgrounds', 'far_origin.png')


def bake():
    im = Image.open(SRC).convert('RGB')
    w, h = im.size
    a = np.asarray(im.resize((w // 2, h // 2), Image.NEAREST), np.float32)     # 2배 그림 -> 1배 (점 하나 = 2x2)
    hh, ww = a.shape[:2]
    a *= 0.36
    a *= np.array([0.78, 0.86, 1.18], np.float32)
    ys, xs = np.mgrid[0:hh, 0:ww].astype(np.float32)
    u, v = xs / (ww - 1) - 0.5, ys / (hh - 1) - 0.5
    vig = np.clip(1.0 - (u * u * 1.1 + v * v * 1.8), 0.45, 1.0)               # 가장자리 비네트
    a *= vig[..., None]
    col = np.exp(-(u / 0.11) ** 2) * np.clip(0.75 - (v + 0.5), 0, 1)           # 가운데 위에서 내려오는 옅은 기둥
    a += col[..., None] * np.array([18, 3, 9], np.float32)
    a = np.clip(a, 0, 255)
    small = Image.fromarray(a.astype(np.uint8), 'RGB').quantize(colors=32, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB')
    return small.resize((ww * 2, hh * 2), Image.NEAREST)


def look(far):
    c = far.convert('RGBA')
    ground = 900
    for name, x in (('hero6_idle_1', 560), ('v6_origin_idle_1', 1300)):
        p = os.path.join(ROOT, 'assets', 'sprites', 'unified', name + '.png')
        if os.path.exists(p):
            s = Image.open(p).convert('RGBA')
            c.alpha_composite(s, (x - s.width // 2, ground - s.height + (8 if 'hero' in name else -20)))
    path = os.path.join(ROOT, 'shots', 'fx', 'far_origin_look.png')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    c.convert('RGB').save(path)
    return path


if __name__ == '__main__':
    far = bake()
    if '--look' in sys.argv:
        print('본다', look(far))
    else:
        far.save(OUT)
        print('구움', OUT, far.size, look(far))
