"""O1 최종 보스 '실험체 N-00 원형' 시안: 가볍게 정리하고 견줘 보는 판을 만든다 (2026-12-09).

정리: raw_gen의 PixelLab 시안을 알파 0/255로, 몸에서 떨어진 3칸 미만의 점을 지우고, 알파 영역으로 잘라
`assets/sprites/pixellab/origin_v6/`에 1배로 저장한다. 검 '나'는 금빛 손잡이를 잘라 내 손잡이 없는 결정 조각으로 만든다.
판: `shots/review/O1_*.png` (커밋하지 않는다). 게임 크기는 도트 2px(1배를 최근접 2배).
판에서만 90도 단위 회전을 쓴다(픽셀이 깨지지 않는다). 게임에서는 방향별로 미리 구운 그림을 쓴다.
기운(오라)·검 빛은 합성용 임시 그림이다: 주인공 오라 시트(aura-critical)를 진홍 단계로 다시 칠하고, 검 빛은 흐린 진홍 번짐.

실행: python tools/o1_origin_boards.py
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OV = os.path.join(ROOT, 'assets', 'sprites', 'pixellab', 'origin_v6')
RAW = os.path.join(OV, 'raw_gen')
OUT = os.path.join(ROOT, 'shots', 'review')
A = lambda *p: os.path.join(ROOT, 'assets', *p)

BODIES = {'a': 'body_a_s11.png', 'b': 'body_b_s11.png', 'c': 'body_c_hero_s11.png'}
FACES = {'a': 'face_a_s3.png', 'b': 'face_b_s3.png', 'c': 'face_c_s3.png'}
BLADES = {'1': 'blade_1_s3.png', '2': 'blade_2_s3.png', '3': 'blade_2_s5.png'}
KO = {'a': '가', 'b': '나', 'c': '다', '1': '가', '2': '나', '3': '다'}
NAME = {'a': '가. 구속복 잔해 + 결정 팔', 'b': '나. 결정에 잠긴 몸', 'c': '다. 거울(주인공의 바랜 음화)'}
BLADE_NAME = {'1': '검 가. 결정 직검', '2': '검 나. 손잡이 없는 결정 조각', '3': '검 다. 가시 돋친 결정 검'}
PICK_BLADE = '1'          # 여섯 자루 합성에 쓰는 검

# N-00의 진홍(보석 같은 빨강, 밝은 심): 어두운 쪽 -> 심
CRIMSON = [(58, 6, 22), (122, 12, 42), (196, 24, 64), (240, 70, 110), (255, 160, 186), (255, 232, 240)]
HERO_CRITICAL = (255, 64, 78)    # config.ZONE_GLOW['CRITICAL']
CURSE = (236, 58, 72)            # curse.COLOR
BG = (22, 24, 34, 255)
FLOOR_Y = 960


def font(size=22):
    return ImageFont.truetype(A('fonts', 'Galmuri11.ttf'), size)


def x2(im, k=2):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def clean(im, min_size=3):
    """알파 0/255, 3칸 미만의 떨어진 덩어리를 지운다. 알파 영역으로 자른다."""
    im = im.convert('RGBA')
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255) if a >= 128 else (0, 0, 0, 0)
    seen = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if seen[y][x] or px[x, y][3] == 0:
                continue
            comp, stack = [], [(x, y)]
            seen[y][x] = True
            while stack:
                cx, cy = stack.pop()
                comp.append((cx, cy))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and px[nx, ny][3]:
                            seen[ny][nx] = True
                            stack.append((nx, ny))
            if len(comp) < min_size:
                for cx, cy in comp:
                    px[cx, cy] = (0, 0, 0, 0)
    return im.crop(im.getbbox())


def cut_hilt(im, x0=20):
    """검 '나': x0 왼쪽(금빛 손잡이·날밑)을 잘라 내고 잘린 왼쪽 끝을 외곽선 색으로 닫는다."""
    im = im.convert('RGBA').crop((x0, 0, im.width, im.height))
    px = im.load()
    outline = (20, 8, 16, 255)
    for y in range(im.height):                # 날밑의 금빛 초승달이 남은 칸(붉지 않은 칸)을 지운다
        for x in range(10):
            r, g, b, a = px[x, y]
            if a and not (r > g + 40) and not (9 <= y <= 21):
                px[x, y] = (0, 0, 0, 0)
            elif a and g > 70 and g > b + 15 and not (r > g + 40):
                px[x, y] = outline
    for y in range(im.height):
        if px[0, y][3]:
            px[0, y] = outline
    return im


def prepare():
    out = {}
    for k, f in BODIES.items():
        im = clean(Image.open(os.path.join(RAW, f)))
        im.save(os.path.join(OV, f'body_{k}.png'))
        out['body_' + k] = im
    for k, f in FACES.items():
        im = Image.open(os.path.join(RAW, f)).convert('RGBA')
        im = clean(im, 2)
        canvas = Image.new('RGBA', (100, 100))
        canvas.alpha_composite(im, (0, 100 - im.height))
        canvas.save(os.path.join(OV, f'face_{k}.png'))
        out['face_' + k] = canvas
    for k, f in BLADES.items():
        im = Image.open(os.path.join(RAW, f))
        if k == '2':
            im = cut_hilt(im)
        im = clean(im)
        im.save(os.path.join(OV, f'blade_{k}.png'))
        out['blade_' + k] = im
    return out


def glow(im, color, radius=6, strength=0.9):
    """합성용 임시 빛: 알파를 흐리게 번진 색 층 (그림보다 radius*2만큼 큰 판)."""
    pad = radius * 3
    a = Image.new('L', (im.width + pad * 2, im.height + pad * 2))
    a.paste(im.split()[3], (pad, pad))
    a = a.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: int(min(255, v * strength)))
    layer = Image.new('RGBA', a.size, color + (0,))
    layer.putalpha(a)
    return layer, pad


def add_glow(base, im, pos, color, radius=6, strength=0.9):
    layer, pad = glow(im, color, radius, strength)
    base.alpha_composite(layer, (pos[0] - pad, pos[1] - pad))


def aura_frame(name, i=0):
    """주인공 오라 시트의 i번째 프레임(240x320)과 발 기준점."""
    sheet = Image.open(A('effects', f'{name}.png')).convert('RGBA')
    fw, fh, cols = 240, 320, 8
    return sheet.crop(((i % cols) * fw, (i // cols) * fh, (i % cols + 1) * fw, (i // cols + 1) * fh)), (120, 296)


def crimson_aura(i=0, scale_y=1.0):
    """N-00의 꺼지지 않는 기운(시안): 주인공 위험 오라와 같은 불꽃 모양을 진홍 단계로 다시 칠한다."""
    fr, pivot = aura_frame('aura-critical', i)
    px = fr.load()
    for y in range(fr.height):
        for x in range(fr.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            lum = (r * 3 + g * 6 + b) / 10 / 255
            idx = min(len(CRIMSON) - 1, int(lum * len(CRIMSON) * 1.15))
            px[x, y] = CRIMSON[idx] + (a,)
    if scale_y != 1.0:
        fr = fr.resize((fr.width, int(fr.height * scale_y)), Image.NEAREST)
        pivot = (pivot[0], int(pivot[1] * scale_y))
    return fr, pivot


def label(draw, xy, text, color=(220, 224, 232), size=22, anchor='ma'):
    draw.text(xy, text, fill=color, font=font(size), anchor=anchor)


def hero2x():
    im = Image.open(A('sprites', 'unified', 'n09_idle_1.png')).convert('RGBA')
    return im.crop(im.getbbox())


def ark2x():
    im = Image.open(A('sprites', 'unified', 'v6_ark_idle_1.png')).convert('RGBA')
    return im.crop(im.getbbox())


def lineup(s):
    figs = [('주인공 N-09', hero2x()), ('아크', ark2x())]
    figs += [(NAME[k], x2(s['body_' + k])) for k in 'abc']
    W, H = 1600, 420
    im = Image.new('RGBA', (W, H), BG)
    d = ImageDraw.Draw(im)
    floor = 320
    d.line([(0, floor), (W, floor)], fill=(70, 74, 92), width=2)
    for yy, t in ((floor - 123, '주인공 키 123'), (floor - 150, '목표 150')):
        d.line([(0, yy), (W, yy)], fill=(52, 56, 74), width=1)
        label(d, (8, yy - 18), t, (120, 126, 150), 14, 'la')
    x = 140
    for i, (name, f) in enumerate(figs):
        hover = 12 if i >= 2 else 0
        im.alpha_composite(f, (x, floor - f.height - hover))
        label(d, (x + f.width // 2, floor + 14), name, size=16)
        label(d, (x + f.width // 2, floor + 40), f'화면 키 {f.height}px', (150, 156, 176), 14)
        x += max(f.width, 160) + 120
    label(d, (W // 2, 14), 'O1 줄 세우기: 게임 크기(도트 2px). 시안 셋은 바닥에서 12px 떠 있다', size=18)
    im.save(os.path.join(OUT, 'O1_lineup.png'))


def background(kind='boss'):
    if kind == 'heart':
        bg = Image.open(A('backgrounds', 'far_heart.png')).convert('RGBA')
    else:
        bg = Image.open(A('backgrounds', 'far_boss.png')).convert('RGBA')
        mid = Image.open(A('backgrounds', 'mid_boss.png')).convert('RGBA')
        bg.alpha_composite(mid.crop((480, 0, 2400, 1080)))
    if kind == 'cold':                      # 어둡고 차가운 쪽으로 바꿔 본 것 (다음 작업에서 정한다)
        gray = bg.convert('L')
        bg = Image.merge('RGBA', (gray.point(lambda v: int(v * 0.35)), gray.point(lambda v: int(v * 0.48)),
                                  gray.point(lambda v: int(v * 0.62 + 6)), Image.new('L', bg.size, 255)))
    atlas = Image.open(A('tiles', 'tile_set_boss.png')).convert('RGBA')
    t = 60
    for tx in range(32):
        top = atlas.crop((1 * t, (tx % 2) * t, 2 * t, (tx % 2 + 1) * t))
        deep = atlas.crop(((tx % 4) * t, 4 * t, (tx % 4 + 1) * t, 5 * t))
        if kind == 'cold':
            top, deep = [Image.merge('RGBA', (*[c.point(lambda v: int(v * 0.8)) for c in im_.convert('L').split() * 3],
                                              im_.split()[3])) for im_ in (top, deep)]
        bg.alpha_composite(top, (tx * t, FLOOR_Y))
        bg.alpha_composite(deep, (tx * t, FLOOR_Y + t))
    return bg


def blade_poses(blade):
    """판에 쓰는 방향: 오른쪽(원본), 왼쪽(뒤집기), 아래(시계 90도)."""
    return {'right': blade, 'left': blade.transpose(Image.FLIP_LEFT_RIGHT),
            'down': blade.transpose(Image.ROTATE_270), 'up': blade.transpose(Image.ROTATE_90)}


def six_blades(base, cx, top, body_h, blade, aim='left', with_glow=True):
    """몸 둘레에 여섯 자루: 등 뒤 부채꼴로 넷(끝이 아래), 주인공을 겨눈 둘(가로)."""
    p = blade_poses(x2(blade))
    down, side = p['down'], p[aim]
    spots = [(-105, 0.02), (-62, -0.14), (62, -0.14), (105, 0.02)]
    for dx, dy in spots:
        pos = (cx + dx - down.width // 2, top + int(body_h * dy))
        if with_glow:
            add_glow(base, down, pos, CRIMSON[3], 7, 0.75)
        base.alpha_composite(down, pos)
    sx = cx - 150 - side.width if aim == 'left' else cx + 150
    for dy in (0.42, 0.66):
        pos = (sx, top + int(body_h * dy))
        if with_glow:
            add_glow(base, side, pos, CRIMSON[3], 7, 0.75)
        base.alpha_composite(side, pos)


def scene(s, k, kind='boss', suffix=''):
    bg = background(kind)
    hero = hero2x()
    hx = 560
    bg.alpha_composite(hero, (hx, FLOOR_Y - hero.height))
    body = x2(s['body_' + k]).transpose(Image.FLIP_LEFT_RIGHT)       # 주인공을 보도록 왼쪽을 본다
    bx = 1260
    top = FLOOR_Y - 14 - body.height
    aura, pv = crimson_aura(3)
    aura.putalpha(aura.split()[3].point(lambda v: int(v * 0.85)))
    bg.alpha_composite(aura, (bx - pv[0], FLOOR_Y - 14 - pv[1]))
    add_glow(bg, body, (bx - body.width // 2, top), CRIMSON[2], 10, 0.35)
    bg.alpha_composite(body, (bx - body.width // 2, top))
    six_blades(bg, bx, top, body.height, s['blade_' + PICK_BLADE], 'left')
    d = ImageDraw.Draw(bg)
    note = {'boss': '지금 결전 방(아크 방: far_boss + mid_boss) 배경', 'cold': '배경을 어둡고 차갑게 바꿔 본 것(시험)',
            'heart': '헤이즈 심장 결전 원경 far_heart'}[kind]
    label(d, (960, 24), f'O1 시안 {NAME[k]} · {note} · {BLADE_NAME[PICK_BLADE]} 여섯 자루', size=22)
    label(d, (960, 56), '기운·검 빛은 합성용 임시(주인공 위험 오라를 진홍으로 다시 칠함). 1920x1080 게임 화면 크기', (170, 176, 196), 16)
    bg.convert('RGB').save(os.path.join(OUT, f'O1_scene_{KO[k]}{suffix}.png'))


def blades_board(s):
    W, H = 1500, 760
    im = Image.new('RGBA', (W, H), BG)
    d = ImageDraw.Draw(im)
    y = 30
    for k in '123':
        b = s['blade_' + k]
        label(d, (20, y), f'{BLADE_NAME[k]}  ({b.width}x{b.height}도트, 게임 {b.width * 2}px)', size=18, anchor='la')
        im.alpha_composite(b, (30, y + 40))
        im.alpha_composite(x2(b), (30 + b.width + 30, y + 30))
        im.alpha_composite(x2(b, 4), (30 + b.width * 3 + 60, y + 20))
        y += max(140, b.height * 4 + 50)
    # 여섯 자루를 띄운 모습 (게임 크기, 시안 나 몸)
    body = x2(s['body_b']).transpose(Image.FLIP_LEFT_RIGHT)
    cx, top = 1220, 300
    six_blades(im, cx, top, body.height, s['blade_' + PICK_BLADE], 'left')
    im.alpha_composite(body, (cx - body.width // 2, top))
    label(d, (cx, top - 120), f'여섯 자루 ({BLADE_NAME[PICK_BLADE]}, 게임 크기)', size=16)
    # 날아가는 방향이 읽히는지: 네 방향
    p = blade_poses(x2(s['blade_' + PICK_BLADE]))
    x = 980
    for name in ('right', 'left', 'up', 'down'):
        im.alpha_composite(p[name], (x, 600 if name in ('right', 'left') else 560))
        x += p[name].width + 30
    label(d, (1220, 720), '네 방향(90도 단위). 사선은 다음 작업에서 방향별로 굽는다', (150, 156, 176), 14)
    im.save(os.path.join(OUT, 'O1_blades.png'))


def red_board(s):
    W, H = 1700, 700
    im = Image.new('RGBA', (W, H), (14, 16, 24, 255))
    d = ImageDraw.Draw(im)
    floor = 520
    hero = hero2x()
    cols = [('주인공 각성(aura-awake)', 'aura-awake'), ('주인공 위험(aura-critical)', 'aura-critical')]
    x = 180
    for name, sheet in cols:
        fr, pv = aura_frame(sheet, 3)
        im.alpha_composite(fr, (x - pv[0], floor - pv[1]))
        im.alpha_composite(hero, (x - hero.width // 2, floor - hero.height))
        label(d, (x, floor + 20), name, size=16)
        x += 330
    for k in ('b', 'a'):
        body = x2(s['body_' + k]).transpose(Image.FLIP_LEFT_RIGHT)
        top = floor - 14 - body.height
        aura, pv = crimson_aura(3)
        im.alpha_composite(aura, (x - pv[0], floor - 14 - pv[1]))
        im.alpha_composite(body, (x - body.width // 2, top))
        b = x2(s['blade_' + PICK_BLADE]).transpose(Image.ROTATE_270)
        for dx in (-110, 110 - b.width):
            add_glow(im, b, (x + dx, top + 10), CRIMSON[3], 7, 0.75)
            im.alpha_composite(b, (x + dx, top + 10))
        label(d, (x, floor + 20), f'N-00 {NAME[k][:1]}안 + 늘 켜진 진홍 기운(시안)', size=16)
        x += 360
    # 색 견주기
    sw = [('주인공 위험 빛', HERO_CRITICAL), ('저주 글자', CURSE), ('체력 낮음 가장자리', None)] + \
         [(f'N-00 진홍 {i}', c) for i, c in enumerate(CRIMSON)]
    x, y = 30, 590
    for name, c in sw:
        if c is None:
            v = Image.open(A('ui', 'vignette_red.png')).convert('RGBA').crop((0, 300, 120, 360))
            im.alpha_composite(v.resize((60, 40)), (x, y))
        else:
            d.rectangle([x, y, x + 60, y + 40], fill=c)
        label(d, (x + 30, y + 48), name, (170, 176, 196), 11)
        x += 150
    label(d, (W // 2, 14), 'O1 붉은색: 주인공 각성·위험 오라와 N-00의 진홍(밝은 심이 있는 보석 빨강)', size=20)
    im.save(os.path.join(OUT, 'O1_red.png'))


def faces_board(s):
    W, H = 1500, 720
    im = Image.new('RGBA', (W, H), BG)
    d = ImageDraw.Draw(im)
    x = 30
    for k in 'abc':
        f = x2(s['face_' + k])
        im.alpha_composite(f, (x, 60))
        label(d, (x + 100, 270), NAME[k], size=15)
        x += 240
    hero = Image.open(A('portraits', 'n09_1.png')).convert('RGBA')
    im.alpha_composite(hero, (x + 40, 60))
    label(d, (x + 140, 270), '주인공 대화 초상화(n09_1)', size=15)
    card = Image.open(A('backgrounds', 'boss_card_ark.png')).convert('RGBA')
    im.alpha_composite(card.crop((960, 0, 1920, 400)), (30, 310))
    label(d, (510, 690), '아크 보스 카드(오른쪽 절반)', size=15)
    # 보스 카드로 쓸 때의 느낌: 시안 나의 얼굴을 같은 카드 바탕 위에
    bc = card.crop((960, 0, 1920, 400)).point(lambda v: int(v * 0.6))
    bc.putalpha(255)
    bc = bc.crop((460, 0, 960, 400))
    bc.alpha_composite(x2(s['face_b']), (500 - 230, 200))
    im.alpha_composite(bc, (980, 310))
    label(d, (1230, 600), '나안 얼굴을 카드 바탕에(2배 그대로)', size=15)
    label(d, (1230, 624), '카드는 208x200 클로즈업을 따로 뽑는다', (150, 156, 176), 13)
    label(d, (W // 2, 14), 'O1 얼굴: 시안 셋(100x100을 2배)과 주인공 초상화, 아크 카드', size=20)
    im.save(os.path.join(OUT, 'O1_faces.png'))


def main():
    os.makedirs(OUT, exist_ok=True)
    s = prepare()
    lineup(s)
    for k in 'abc':
        scene(s, k)
    best = sys.argv[1] if len(sys.argv) > 1 else 'b'
    scene(s, best, 'cold', '_cold')
    scene(s, best, 'heart', '_heart')
    blades_board(s)
    red_board(s)
    faces_board(s)
    for k in 'abc':
        print(k, 'body', s['body_' + k].size, 'colours', len(s['body_' + k].getcolors(4096) or []))
    for k in '123':
        print(k, 'blade', s['blade_' + k].size)


if __name__ == '__main__':
    main()
