"""L2 움직이는 빛의 빛 시트를 코드로 굽는다 (2026-12-09). code-drawn. 빛 층(assets/light/)만 반투명 예외(docs/pixel_rules.md).

- 웅덩이 pool_<단계>.png: 주인공 발밑이 가장 밝고 가로로 넓게 깔리는 빛. 원반처럼 보이지 않게 가장자리가 고르게 0으로 사라지고,
  꼭대기가 판판하지 않다. 바닥 쪽 넓은 타원 + 몸 높이의 옅은 타원(옆 벽이 머리 높이까지 받는다) + 발밑의 작은 심.
- 번쩍임 flash_<반지름>.png: 터진 자리 둘레 반지름 400~700px의 둥근 빛. 가운데가 진하고 꼬리가 길다(빠르게 식는 동안 넓게 남는다).
절반 크기로 구워 게임이 정수 2배로 그린다(src/light.py). 흰색에 알파만, 색은 게임이 곱한다.

  python tools/make_dyn_light.py                 assets/light/pool_*.png, flash_*.png를 굽는다
  python tools/make_dyn_light.py --look [바탕 PNG ...]   shots/fx/L2_look.png: 실제 화면 캡처 위에 구간별 웅덩이·번쩍임을
                                                 게임과 같은 셈(더하기, 색 곱, 세기)으로 얹은 모아 보기 (게임 파일은 그대로)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
OUT = os.path.join(ROOT, 'assets', 'light')

import light  # noqa: E402


def _falloff(d):
    """0(가운데)~1(끝)에서 1 -> 0. 끝에서 기울기도 0이라 가장자리 선이 보이지 않는다."""
    return np.clip(1.0 - d * d, 0.0, 1.0) ** 2.6


def pool(step):
    """웅덩이 한 장 (절반 크기). 반환: 알파 배열(위가 0)."""
    W = light.POOL_SIZES[step] // 2
    rx = W / 2
    up, down = rx * light.POOL_UP, rx * light.POOL_DOWN
    H = int(round(up + down))
    foot = light.POOL_FOOT[step] // 2                  # 아래 끝에서 발까지 (시트 칸)
    fy = H - 1 - foot                                  # 발 높이의 줄 (위가 0)
    y, x = np.mgrid[0:H, 0:W].astype(np.float64)
    dx = (x - (W - 1) / 2) / rx
    above = y < fy
    # (1) 바닥 쪽 넓은 타원: 위로는 낮게, 아래(바닥 윗면)로는 더 얇게
    ry1 = np.where(above, up * 0.78, down)
    d1 = np.sqrt(dx ** 2 + ((y - fy) / ry1) ** 2)
    floor = _falloff(d1)
    # (2) 몸 높이의 옅은 타원: 옆 벽이 머리 높이까지 빛을 받는다 (가로는 좁게)
    cy2 = fy - up * 0.28
    d2 = np.sqrt((dx / 0.7) ** 2 + ((y - cy2) / (up * 0.62)) ** 2)
    body = _falloff(d2)
    # (3) 발밑의 작은 심: 가장 밝은 곳이 발밑에 오게
    d3 = np.sqrt((dx / 0.38) ** 2 + ((y - fy) / np.where(above, up * 0.3, down * 0.8)) ** 2)
    core = np.exp(-(d3 / 0.55) ** 2)
    a = 0.62 * floor + 0.22 * body + 0.4 * core
    edge = _falloff(np.sqrt(dx ** 2 + ((y - fy) / np.where(above, up, down)) ** 2))   # 판 끝에서 확실히 0
    a = a * np.clip(edge * 4.0, 0, 1)
    a = a / a.max()
    a[0, :] = a[-1, :] = 0
    a[:, 0] = a[:, -1] = 0
    return a


def flash(radius):
    """번쩍임 한 장 (절반 크기, 한 변 = 반지름). 가운데 진하고 꼬리가 길다. 아래위로 조금 납작하게(땅 위에서 터진 빛)."""
    n = radius
    c = (n - 1) / 2
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    r = np.sqrt(((x - c) / c) ** 2 + ((y - c) / (c * 0.86)) ** 2)
    a = 0.55 * np.exp(-(r / 0.24) ** 2) + 0.45 * _falloff(r)
    a = a * np.clip((1 - r) * 6, 0, 1)                 # 납작하게 줄인 위아래도 판 끝 안에서 0
    a = a / a.max()
    a[0, :] = a[-1, :] = 0
    a[:, 0] = a[:, -1] = 0
    return a


def to_image(a):
    img = np.zeros(a.shape + (4,), np.uint8)
    img[:, :, :3] = 255
    img[:, :, 3] = np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(img, 'RGBA')


def bake():
    os.makedirs(OUT, exist_ok=True)
    for step in range(len(light.POOL_SIZES)):
        to_image(pool(step)).save(os.path.join(ROOT, 'assets', light.pool_path(step)))
        print('저장', 'assets/' + light.pool_path(step))
    for r in light.FLASH_RADII:
        to_image(flash(r)).save(os.path.join(ROOT, 'assets', light.flash_path(r)))
        print('저장', 'assets/' + light.flash_path(r))


# ----- 모아 보기 -----
def _add(base, a, color, alpha, left, top):
    """base(float RGB, 위가 0)에 알파 a(절반 크기)를 2배로 늘려 color*alpha만큼 더한다 (SDL 더하기 섞기와 같은 셈)."""
    big = np.repeat(np.repeat(np.round(a * 255) / 255, 2, axis=0), 2, axis=1)
    h, w = big.shape
    H, W = base.shape[:2]
    x0, y0 = max(0, left), max(0, top)
    x1, y1 = min(W, left + w), min(H, top + h)
    if x0 >= x1 or y0 >= y1:
        return
    part = big[y0 - top:y1 - top, x0 - left:x1 - left, None] * alpha * (np.array(color) / 255.0) * 255
    base[y0:y1, x0:x1] = np.minimum(255, base[y0:y1, x0:x1] + np.floor(part))


def _label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 7 * len(text) + 14, 18), fill=(0, 0, 0))
    d.text((6, 3), text, fill=(255, 255, 120))
    return im


def look(backs, out=None):
    """backs: [(바탕 PNG, 발 x, 발 y(위가 0), 테마)]. 장마다 줄: 빛 없음 / 페이드 / 보통 / 각성 / 위험 / 강화1~3 / 번쩍임."""
    class G:
        def __init__(self, zone, enh=False, lv=1):
            self.zone, self.enhanced, self.enhance_level = zone, enh, lv
    cols = [('none', None), ('FADE', G('FADE')), ('NORMAL', G('NORMAL')), ('AWAKE', G('AWAKE')), ('CRITICAL', G('CRITICAL')),
            ('ENH1', G('NORMAL', True, 1)), ('ENH2', G('NORMAL', True, 2)), ('ENH3', G('NORMAL', True, 3)), ('flash700', 'flash')]
    cw, ch = 960, 540                                  # 장마다 발 둘레 960x540을 1배로 자른다
    sheet = Image.new('RGB', (cw * 3 + 20, (ch + 10) * ((len(cols) + 2) // 3) * len(backs)), (18, 18, 22))
    pools = [pool(s) for s in range(len(light.POOL_SIZES))]
    fl = flash(700)
    row = 0
    for path, fx, fy, theme in backs:
        src = np.asarray(Image.open(path).convert('RGB')).astype(np.float64)
        gain = light.THEME_GAIN.get(theme, 1.0)
        for i, (name, g) in enumerate(cols):
            base = src.copy()
            if g == 'flash':
                _add(base, pools[1], light.ZONE_COLOR['NORMAL'], light.ZONE_ALPHA['NORMAL'] * gain, int(fx) - light.POOL_SIZES[1] // 2,
                     int(fy) + light.POOL_FOOT[1] - pools[1].shape[0] * 2)
                _add(base, fl, (255, 150, 60), light.FLASH_ALPHA, int(fx) + 160 - 700, int(fy) - 30 - 700)
            elif g is not None:
                sp = light.pool_spec(g)
                if sp is None:                                 # K4: 오라가 없는 구간(보통)은 웅덩이도 없다
                    sheet.paste(_label(Image.fromarray(src[:ch, :cw].astype(np.uint8)), f'{name} (웅덩이 없음)'),
                                ((i % 3) * (cw + 10), row * (ch + 10) + (i // 3) * (ch + 10)))
                    continue
                a = pools[sp.step]
                _add(base, a, sp.color, sp.alpha * gain, int(fx) - light.POOL_SIZES[sp.step] // 2,
                     int(fy) + light.POOL_FOOT[sp.step] - a.shape[0] * 2)
            l, t = int(fx) - cw // 2, int(fy) - ch * 2 // 3
            l, t = max(0, min(src.shape[1] - cw, l)), max(0, min(src.shape[0] - ch, t))
            crop = Image.fromarray(base[t:t + ch, l:l + cw].astype(np.uint8))
            sheet.paste(_label(crop, f'{os.path.basename(path)} {theme} {name}'), ((i % 3) * (cw + 10), row * (ch + 10) + (i // 3) * (ch + 10)))
        row += (len(cols) + 2) // 3
    out = out or os.path.join(ROOT, 'shots', 'fx', 'L2_look.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    # 시트 모양만 (어두운 바탕 위, 원래 크기의 절반)
    shapes = Image.new('RGB', (1200, 820), (10, 10, 14))
    x = 10
    for s, a in enumerate(pools):
        im = to_image(a)
        bg = Image.new('RGB', im.size, (10, 10, 14))
        bg.paste(Image.new('RGB', im.size, (255, 255, 255)), (0, 0), im)
        shapes.paste(_label(bg, f'pool_{s}'), (x, 10) if s < 3 else (x - 3 * 0 , 10))
        x += im.width + 10 if s < 2 else 0
    y = 300
    x = 10
    for s in range(3, len(pools)):
        im = to_image(pools[s])
        bg = Image.new('RGB', im.size, (10, 10, 14))
        bg.paste(Image.new('RGB', im.size, (255, 255, 255)), (0, 0), im)
        shapes.paste(_label(bg, f'pool_{s}'), (x, y))
        x += im.width + 10
    im = to_image(flash(400))
    bg = Image.new('RGB', im.size, (10, 10, 14))
    bg.paste(Image.new('RGB', im.size, (255, 255, 255)), (0, 0), im)
    shapes.paste(_label(bg, 'flash_400'), (790, 400))
    shapes.save(out.replace('.png', '_shapes.png'))
    print('저장', out)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--look':
        args = sys.argv[2:]
        backs = []
        for spec in args:                              # 경로:발x:발y:테마
            p, fx, fy, theme = spec.rsplit(':', 3)
            backs.append((p, float(fx), float(fy), theme))
        look(backs)
    else:
        bake()
