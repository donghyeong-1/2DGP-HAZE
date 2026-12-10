"""N2-fix 1 (2026-12-11) 오버로드 폭발(n2-burst) 모아 보기: 앞 몇 장을 게임처럼 합성(색 + 빛 x 알파 x 0.85)해 2배로 늘어놓고
장마다 흰 면적(%)을 적는다. 흰 면적은 불덩이 넓이의 1/5 이하가 목표.

  python tools/n2fix_burstlook.py <out.png> [장 수=7]
"""
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import numpy as np
from PIL import Image, ImageDraw
import fxkit as fx
import fx_n2 as N
out = sys.argv[1]; nf = int(sys.argv[2]) if len(sys.argv) > 2 else 7
frames = fx.render(N.BURST_META, N._burst_create)
bg = np.array((14, 12, 22), np.float32)
tiles = []
for i, (c, l) in enumerate(frames[:nf]):
    c = np.asarray(c.convert('RGBA'), np.float32); l = np.asarray(l.convert('RGBA'), np.float32); l = l[..., :3] * (l[..., 3:4] / 255.0)
    a = c[..., 3:4] / 255.0
    img = bg * (1 - a) + c[..., :3] * a
    img = np.clip(img + l * 0.85, 0, 255).astype(np.uint8)
    on = a[..., 0] > 0
    white = on & (c[..., 0] > 235) & (c[..., 1] > 215) & (c[..., 2] > 215)
    pinkish = on & (c[..., 1] > 150)
    t = Image.fromarray(img).resize((img.shape[1] * 2, img.shape[0] * 2), Image.NEAREST)
    d = ImageDraw.Draw(t)
    d.text((6, 6), f'f{i} t{i/30:.3f}s white {white.sum()/max(1,on.sum())*100:.1f}% pale {pinkish.sum()/max(1,on.sum())*100:.0f}% area {on.sum()}', fill=(255, 255, 255))
    tiles.append(t)
W, H = tiles[0].size
cols = min(4, len(tiles))
sheet = Image.new('RGB', (W * cols, H * ((len(tiles) + cols - 1) // cols)))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * W, (i // cols) * H))
sheet.save(out)
print(sheet.size)
