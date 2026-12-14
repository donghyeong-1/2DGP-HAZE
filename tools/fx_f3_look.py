"""F3 모아 보기 (2026-12-14): 구운 시트(assets/effects/<이름>.png + assets/light/glow_<이름>.png)를 게임 배율(2배 최근접)로
실제 방 배경 사진 위에 프레임마다 이어 붙인다. 게임의 SheetEffect와 같은 순서(빛을 더한 뒤 색)로 겹친다.

  python tools/fx_f3_look.py f3-dust-land dust-land     # shots/fx/F3look_<이름>.png
배경: shots/review/f3_raw/before/land_0.png (없으면 어두운 남색). 기준점은 배경의 바닥 줄(y=210)에 놓는다.
"""
import json
import os
import sys

from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def frames(name):
    info = json.load(open(os.path.join(ROOT, 'assets', 'effects', name + '.json'), encoding='utf-8'))
    img = Image.open(os.path.join(ROOT, 'assets', 'effects', name + '.png')).convert('RGBA')
    gp = os.path.join(ROOT, 'assets', 'light', f'glow_{name}.png')
    glow = Image.open(gp).convert('RGBA') if os.path.exists(gp) else None
    fw, fh = info['frameSize']
    cols = info['columns']
    out = []
    for i in range(info['frames'] // info.get('variants', 1)):
        box = ((i % cols) * fw, (i // cols) * fh, (i % cols + 1) * fw, (i // cols + 1) * fh)
        c = img.crop(box)
        g = None
        if glow is not None:
            k = img.width // glow.width
            g = glow.crop(tuple(v // k for v in box)).resize((fw, fh), Image.NEAREST)
        out.append((c, g))
    return info, out


def look(name, bg_path, ground=210, every=1, ox=None, crop=None, cols=8):
    info, fr = frames(name)
    s = info.get('scale', 2)
    px, py = info['pivot']
    if os.path.exists(bg_path):
        bg = Image.open(bg_path).convert('RGB')
    else:
        bg = Image.new('RGB', (420, 300), (14, 20, 34))
    W, H = bg.size
    tiles = []
    for i in range(0, len(fr), every):
        c, g = fr[i]
        base = bg.copy()
        x0 = (ox if ox is not None else W // 2) - px * s
        y0 = ground - py * s
        if g is not None:
            gl = g.resize((g.width * s, g.height * s), Image.NEAREST)
            a = gl.split()[3]
            rgb = Image.merge('RGB', [ImageChops.multiply(ch, a) for ch in gl.split()[:3]])
            layer = Image.new('RGB', (W, H), (0, 0, 0))
            layer.paste(rgb, (x0, y0))
            base = ImageChops.add(base, Image.eval(layer, lambda v: int(v * 0.85)))
        cl = c.resize((c.width * s, c.height * s), Image.NEAREST)
        base.paste(cl, (x0, y0), cl)
        if crop:
            cw, up, down = crop
            cx = ox if ox is not None else W // 2
            base = base.crop((cx - cw // 2, ground - up, cx + cw // 2, ground + down))
        tiles.append(base)
    W, H = tiles[0].size
    cols = min(cols, len(tiles))
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new('RGB', (W * cols + 2 * (cols - 1), H * rows + 2 * (rows - 1)), (60, 60, 60))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * (W + 2), (i // cols) * (H + 2)))
    path = os.path.join(ROOT, 'shots', 'fx', f'F3look_{name}.png')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sheet.save(path)
    print(path)


if __name__ == '__main__':
    args = sys.argv[1:]
    bg = os.path.join(ROOT, 'shots', 'review', 'f3_raw', 'before', 'reward_0.png')
    every = 1
    if '--every' in args:
        i = args.index('--every')
        every = int(args[i + 1])
        del args[i:i + 2]
    if '--bg' in args:
        i = args.index('--bg')
        bg = args[i + 1]
        del args[i:i + 2]
    crop, cols, ox = None, 8, None
    if '--crop' in args:
        i = args.index('--crop')
        crop = tuple(int(v) for v in args[i + 1].split(','))
        del args[i:i + 2]
    if '--cols' in args:
        i = args.index('--cols')
        cols = int(args[i + 1])
        del args[i:i + 2]
    if '--ox' in args:
        i = args.index('--ox')
        ox = int(args[i + 1])
        del args[i:i + 2]
    for n in args:
        look(n, bg, every=every, crop=crop, cols=cols, ox=ox)
