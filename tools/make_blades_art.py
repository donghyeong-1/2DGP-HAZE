"""W1 (2026-12-10) 원형의 검: 주인공 몸집에 맞는 검 그림 16방향 + 박힌 검 + 무기 아이콘 + 은신처 걸이 그림을 굽는다.

N-00의 검(origin_blade_*, 46도트)은 주인공(키 약 54도트)에 비해 너무 커서, 같은 생김새(구슬 자루끝·마디진 손잡이·앞으로 굽은 코등이·
가운데가 밝고 양옆이 검은 홈인 칼몸)를 32도트로 다시 그렸다(CORE, 외곽선 없이 칸마다 색을 정함). 색은 N-00 검 그림의 색만 쓴다.
16방향은 N-00 검과 같은 방법(tools/apply_pixellab_origin.py): 0·22.5·45도는 rotsprite(scale2x 세 번 -> 최근접 회전 -> 8칸마다 한 칸),
67.5도는 22.5도를 45도 선에 대해 뒤집고, 나머지는 90도 돌리기. 돌린 뒤 1도트 외곽선을 두른다. 최근접 2배(도트 2px).

결과 (assets/sprites/unified/):
- blades_blade_00~15_1.png (40x40 도트 -> 80x80, 기준점 가운데), blades_blade_stuck_1.png (끝이 아래인 그림의 위 62%, 기준점 = 땅 표면)
- skin_blades.json: src/sprites.py가 읽는 세트 정보
- assets/ui/icon_w_blades.png (48x48: 비스듬한 검 세 자루 부채, 다른 무기 아이콘과 같은 칸 크기)
- assets/ui/rack_blades.png (은신처 무기 걸이 오른쪽에 떠 있는 검 여섯, src/npc.py)
실행: python tools/make_blades_art.py [--look]   (--look: shots/review/W1_blade_art.png 모아 보기만)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apply_pixellab_origin import add_outline, anti_transpose, center_pad, crop_box, drop_pieces, rotsprite  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(ROOT, 'assets', 'sprites', 'unified')
UI = os.path.join(ROOT, 'assets', 'ui')
SCALE = 2
SIZE = 40                      # 방향 캔버스 (1배 도트). 32도트 칼이 어느 방향이든 들어간다

# N-00 검 그림(origin_blade_00)에서 쓴 색 (이름 -> RGB)
PAL = {
    'o': (10, 9, 9),           # 외곽선
    'D': (75, 2, 26),          # 가장 어두운 진홍
    'M': (132, 1, 35),
    'R': (169, 2, 41),
    'r': (203, 26, 81),
    'L': (221, 48, 95),
    'P': (232, 78, 123),
    'e': (235, 56, 113),
    'p': (242, 148, 178),
    'h': (255, 202, 250),
    'a': (255, 169, 255),
    'W': (253, 254, 254),
    'k': (25, 24, 27),         # 칼몸의 검은 홈
}
INK = PAL['o']

# 칼 0도 (오른쪽을 향함), 외곽선 없는 몸. 32 x 11 (가운데 줄 5).
# 0~2 구슬 자루끝, 3~8 마디진 손잡이, 9~11 코등이(칼끝 쪽으로 굽은 뿔), 12~31 칼몸(가운데 밝은 줄, 양옆 검은 홈, 가장자리 진홍)
CORE = [
    "...........L....................",
    "..........LR....................",
    ".........MR.....................",
    "..p......MRDDRDDDRDDDRDDDDD.....",
    ".PWe.....MRLLkkkkkkkkkkkkkkkrr..",
    "PWaDrDrDrMLWWhhhpppPPPPPLLLLrrrR",
    ".PeD.....MRLLkkkkkkkkkkkkkkkrr..",
    "..e......MRDDRDDDRDDDRDDDDD.....",
    ".........MR.....................",
    "..........LR....................",
    "...........L....................",
]


def core():
    h, w = len(CORE), len(CORE[0])
    a = np.zeros((h, w, 4), np.uint8)
    for y, row in enumerate(CORE):
        assert len(row) == w, (y, len(row))
        for x, ch in enumerate(row):
            if ch != '.':
                a[y, x] = (*PAL[ch], 255)
    return a


def directions():
    c = core()
    first = {0: c, 1: rotsprite(c, 22.5), 2: rotsprite(c, 45.0)}
    first[3] = anti_transpose(first[1])
    dirs = {}
    for k in range(4):
        a = drop_pieces(first[k], min_size=3)
        x0, y0, x1, y1 = crop_box([a], pad=0)
        a = center_pad(a[y0:y1, x0:x1], SIZE - 2)
        a = add_outline(np.pad(a, ((1, 1), (1, 1), (0, 0))), INK)
        for q in range(4):
            dirs[k + 4 * q] = np.rot90(a, q).copy()
    return dirs


def stuck(dirs):
    """땅에 박힌 칼: 끝이 아래(방향 12)인 그림의 위 62%. 땅에 닿는 줄은 외곽선 색."""
    down = dirs[12]
    ys = np.nonzero(down[:, :, 3])[0]
    cut = int(ys.min() + (ys.max() - ys.min()) * 0.62)
    s = down[:cut].copy()
    s[cut - 1][s[cut - 1, :, 3] == 255] = (*INK, 255)
    x0, y0, x1, y1 = crop_box([s], pad=0)
    return s[y0:cut, x0:x1]


def up2(a):
    im = Image.fromarray(a, 'RGBA')
    return im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST)


def paste(canvas, a, cx, cy):
    """1배 그림 a의 가운데를 canvas(1배 RGBA 배열)의 (cx, cy)에 (불투명 칸만)."""
    h, w = a.shape[:2]
    x0, y0 = cx - w // 2, cy - h // 2
    for y in range(h):
        for x in range(w):
            if a[y, x, 3] and 0 <= y0 + y < canvas.shape[0] and 0 <= x0 + x < canvas.shape[1]:
                canvas[y0 + y, x0 + x] = a[y, x]


ICON_CORE = [                  # 아이콘용 작은 칼 (22 x 7): 같은 생김새를 줄였다
    ".......L..............",
    "..p....MRDDRDDDDDD....",
    ".PWDrDrMLWhhppPPLLrrr.",
    "PaeDrDrMLLkkkkkkkkLrrR",
    ".PeD...MRDDRDDDDDDrr..",
    "..e....MR.............",
    ".......L..............",
]


def icon(dirs):
    """무기 아이콘 24x24 도트: 작은 칼 둘이 X로 엇갈리고(뒤), 큰 칼 하나가 비스듬히 위로(앞). 다른 아이콘처럼 바깥 외곽선 하나."""
    h, w = len(ICON_CORE), len(ICON_CORE[0])
    small = np.zeros((h, w, 4), np.uint8)
    for y, row in enumerate(ICON_CORE):
        for x, ch in enumerate(row):
            if ch != '.':
                small[y, x] = (*PAL[ch], 255)
    a45 = drop_pieces(rotsprite(small, 45.0), min_size=3)
    x0, y0, x1, y1 = crop_box([a45], pad=0)
    a45 = a45[y0:y1, x0:x1]
    b = np.fliplr(a45).copy()                         # 135도 (뒤)
    cv = np.zeros((24, 24, 4), np.uint8)
    paste(cv, b, 12, 12)
    cv[:, :, 3] = np.where(cv[:, :, 3] > 0, 255, 0)
    dark = cv.copy()
    dark[cv[:, :, 3] > 0, :3] = (dark[cv[:, :, 3] > 0, :3] * 0.62).astype(np.uint8)   # 뒤 칼은 어둡게
    cv = dark
    paste(cv, a45, 12, 12)
    cv = add_outline(np.pad(cv[1:-1, 1:-1], ((1, 1), (1, 1), (0, 0))), INK)
    return cv


def rack(dirs):
    """걸이 옆에 떠 있는 검 여섯 (1배): 끝이 아래인 검이 둥글게 두 줄로. 기준점 = 그림 아래 가운데 (걸이 그림과 같은 발 높이)."""
    w, h = 76, 52
    cv = np.zeros((h, w, 4), np.uint8)
    spots = [(10, 27, 13), (21, 23, 13), (32, 21, 12), (44, 21, 12), (55, 23, 11), (66, 27, 11)]   # (x, y, 방향): 가운데가 높은 호, 여섯 자루
    for x, y, k in spots:
        a = dirs[k]
        x0, y0, x1, y1 = crop_box([a], pad=0)
        paste(cv, a[y0:y1, x0:x1], x, y)
    return cv


def board(dirs, st):
    """모아 보기: 16방향 + 박힌 검 + 아이콘 + 걸이, N-00 검과 나란히 (원래 크기와 3배)."""
    tiles = [up2(dirs[k]) for k in range(16)]
    w = 16 * 84 + 20
    out = Image.new('RGBA', (w, 520), (24, 28, 40, 255))
    for k, t in enumerate(tiles):
        out.alpha_composite(t, (10 + k * 84, 10))
    out.alpha_composite(up2(st), (10, 110))
    out.alpha_composite(Image.open(os.path.join(UI, 'icon_w_blades.png')).convert('RGBA'), (80, 110))
    out.alpha_composite(Image.open(os.path.join(UI, 'rack_blades.png')).convert('RGBA'), (150, 110))
    for i, n in enumerate(('pipe', 'pistol', 'gauntlet', 'chain')):
        out.alpha_composite(Image.open(os.path.join(UI, f'icon_w_{n}.png')).convert('RGBA'), (300 + i * 56, 110))
    out.alpha_composite(Image.open(os.path.join(DST, 'origin_blade_00_1.png')).convert('RGBA'), (560, 90))
    out.alpha_composite(Image.open(os.path.join(DST, 'origin_blade_04_1.png')).convert('RGBA'), (700, 90))
    hero = Image.open(os.path.join(DST, 'hero6_idle_1.png')).convert('RGBA')
    out.alpha_composite(hero, (860, 30))
    out.alpha_composite(tiles[4], (1000, 70))
    out.alpha_composite(tiles[0], (1060, 120))
    big = up2(dirs[0]).resize((80 * 3, 80 * 3), Image.NEAREST)
    out.alpha_composite(big, (10, 260))
    big = up2(dirs[2]).resize((80 * 3, 80 * 3), Image.NEAREST)
    out.alpha_composite(big, (260, 260))
    path = os.path.join(ROOT, 'shots', 'review', 'W1_blade_art.png')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    print('본다', path)


def main():
    look = '--look' in sys.argv
    dirs = directions()
    st = stuck(dirs)
    if not look:
        meta = {}
        for k, a in dirs.items():
            name = f'blades_blade_{k:02d}'
            up2(a).save(os.path.join(DST, f'{name}_1.png'))
            meta[name] = [1, SIZE, SIZE]                 # 기준점 = 캔버스 가운데 (화면 px)
        up2(st).save(os.path.join(DST, 'blades_blade_stuck_1.png'))
        meta['blades_blade_stuck'] = [1, st.shape[1], st.shape[0] * SCALE]
        with open(os.path.join(DST, 'skin_blades.json'), 'w', encoding='utf-8') as f:
            json.dump({'frames': meta, 'skin': {}}, f, ensure_ascii=False, indent=1)
        up2(icon(dirs)).save(os.path.join(UI, 'icon_w_blades.png'))
        up2(rack(dirs)).save(os.path.join(UI, 'rack_blades.png'))
        print('구움: 검 16방향', SIZE * SCALE, 'px, 박힌 검', st.shape[1] * SCALE, 'x', st.shape[0] * SCALE)
    board(dirs, st)


if __name__ == '__main__':
    main()
