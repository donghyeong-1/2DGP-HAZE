"""O2 최종 보스 N-00 원형·동료 실험체 그림 검토판 (2026-12-09). 결과는 shots/review/O2_*.png (커밋하지 않는다).

게임 그림(assets/sprites/unified/, 이미 도트 2px)을 그대로 1배로 놓는다(게임 화면과 같은 크기). 바탕은 어둡고 차가운 남색.
주인공은 지금 그림 hero6_idle_1.png (n09_*.png는 예전 주인공).
기준점(skin_origin.json)에 맞춰 놓으므로, 판에서 발·바닥이 어긋나 보이면 기준점이 틀린 것이다.

실행: python tools/o2_origin_boards.py
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNI = os.path.join(ROOT, 'assets', 'sprites', 'unified')
OUT = os.path.join(ROOT, 'shots', 'review')
BG = (14, 20, 32)
INK = (200, 210, 225)
META = json.load(open(os.path.join(UNI, 'skin_origin.json'), encoding='utf-8'))['frames']
HERO = json.load(open(os.path.join(UNI, 'hero6.json'), encoding='utf-8'))['hero6_idle']
MOTIONS = ('idle', 'move', 'point', 'raise', 'sweep', 'cross', 'clench', 'spread', 'hurt', 'phase', 'kneel', 'death')
GESTURES = ('point', 'raise', 'sweep', 'cross', 'clench', 'spread')
PHASES = (('P1 (100~70%)', 'v6_origin'), ('P2 (70~40%)', 'v6_origin_p2'), ('P3 (40% 아래)', 'v6_origin_p3'))
ALLY_NAMES = (('a', 'N-03 결정 칼날 팔'), ('b', 'N-05 떠 있는 파편'), ('c', 'N-07 결정 갑옷'), ('d', 'N-08 결정 등불'))
HOVER = 14                 # 판에서 보스를 바닥 위로 띄우는 높이(px). 게임 코드가 정한다


def font(size=20):
    return ImageFont.truetype(os.path.join(ROOT, 'assets', 'fonts', 'Galmuri11.ttf'), size)


def img(name, n=1):
    return Image.open(os.path.join(UNI, f'{name}_{n}.png')).convert('RGBA')


def put(canvas, name, n, foot_x, foot_y, flip=False):
    """기준점을 (foot_x, foot_y)에 맞춰 놓는다. flip이면 좌우 반전(기준점도 반대편)."""
    im = img(name, n)
    _, ax, ay = META[name] if name in META else HERO
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        ax = im.width - ax
    canvas.alpha_composite(im, (int(foot_x - ax), int(foot_y - ay)))


def label(canvas, xy, text, size=20, color=INK, anchor='la'):
    ImageDraw.Draw(canvas).text(xy, text, fill=color, font=font(size), anchor=anchor)


def silhouette(im):
    a = im.getchannel('A')
    return Image.merge('RGBA', (a.point(lambda v: 0),) * 3 + (a,))


def board_phases():
    """세 페이즈 기준 모습(대기 1장)을 나란히, 주인공과 같은 바닥에."""
    c = Image.new('RGBA', (1100, 420), BG)
    ground = 360
    ImageDraw.Draw(c).line((0, ground, 1100, ground), fill=(40, 52, 72), width=2)
    put(c, 'hero6_idle', 1, 110, ground)
    for i, (title, pre) in enumerate(PHASES):
        x = 340 + i * 270
        put(c, f'{pre}_idle', 1, x, ground - HOVER)
        label(c, (x, ground + 20), title, anchor='ma')
    label(c, (110, ground + 20), '주인공 hero6', anchor='ma')
    label(c, (16, 12), 'O2 페이즈별 모습: 결정이 어깨·가슴·얼굴(P2, 등 가시) -> 날개·온몸(P3)으로 번진다', 18)
    c.save(os.path.join(OUT, 'O2_phases.png'))


def board_motions():
    """동작마다 한 줄, 페이즈마다 한 판. 프레임은 기준점(발)을 같은 바닥에 맞춰 놓는다."""
    for title, pre in PHASES:
        rows = [m for m in MOTIONS if f'{pre}_{m}' in META]
        cell = 230
        cols = max(META[f'{pre}_{m}'][0] for m in rows)
        c = Image.new('RGBA', (150 + cols * cell, 40 + len(rows) * 250), BG)
        label(c, (16, 10), f'O2 동작 {title} ({pre}_*)', 18)
        for r, m in enumerate(rows):
            name = f'{pre}_{m}'
            y = 40 + r * 250 + 235
            label(c, (16, y - 120), f'{m}\n{META[name][0]}장', 18)
            for n in range(1, META[name][0] + 1):
                put(c, name, n, 150 + n * cell - cell // 2, y)
        tag = pre.replace('v6_origin', 'p1').replace('p1_', '')
        c.save(os.path.join(OUT, f'O2_motions_{tag}.png'))


def board_silhouette():
    """여섯 손동작의 마지막 장과 특징 장(가운데)을 검은 실루엣으로, 세 페이즈."""
    cell = 250
    c = Image.new('RGBA', (120 + len(GESTURES) * cell * 2, 60 + 3 * 270), (205, 210, 220, 255))
    for i, g in enumerate(GESTURES):
        label(c, (120 + i * cell * 2 + cell, 14), f'{g} (가운데 장 | 끝 장)', 18, (20, 20, 30), 'ma')
    for j, (title, pre) in enumerate(PHASES):
        y = 60 + j * 270 + 250
        label(c, (10, y - 130), title.split()[0], 22, (20, 20, 30))
        for i, g in enumerate(GESTURES):
            name = f'{pre}_{g}'
            cnt = META[name][0]
            for k, n in enumerate(((cnt + 1) // 2, cnt)):
                im = silhouette(img(name, n))
                _, ax, ay = META[name]
                c.alpha_composite(im, (120 + i * cell * 2 + k * cell + cell // 2 - ax, y - ay))
    c.save(os.path.join(OUT, 'O2_gestures_silhouette.png'))


def board_blades():
    c = Image.new('RGBA', (16 * 140 + 40, 520), BG)
    label(c, (16, 10), 'O2 칼 16방향 origin_blade_00~15 (0=오른쪽, 반시계로 22.5도씩) + 땅에 박힌 칼 origin_blade_stuck', 18)
    for k in range(16):
        x = 20 + k * 140 + 70
        im = img(f'origin_blade_{k:02d}')
        c.alpha_composite(im, (x - im.width // 2, 110 - im.height // 2 + 60))
        label(c, (x, 250), f'{k:02d}', 16, anchor='ma')
    ground = 470
    ImageDraw.Draw(c).line((0, ground, c.width, ground), fill=(40, 52, 72), width=2)
    put(c, 'hero6_idle', 1, 140, ground)
    for i in range(3):
        put(c, 'origin_blade_stuck', 1, 400 + i * 120, ground)
    for i, k in enumerate((0, 2, 4, 6, 8)):                 # 주인공 옆에 떠 있는 칼 크기 비교
        im = img(f'origin_blade_{k:02d}')
        c.alpha_composite(im, (800 + i * 150 - im.width // 2, ground - 150 - im.height // 2))
    c.save(os.path.join(OUT, 'O2_blades.png'))


def board_chunks():
    c = Image.new('RGBA', (2900, 720), BG)
    ground = 660
    ImageDraw.Draw(c).line((0, ground, c.width, ground), fill=(40, 52, 72), width=2)
    label(c, (16, 10), 'O2 결정 덩어리: 던지는 조각 3, 기둥(낮은·높은: 솟음 3 -> 섬 1 -> 부서짐 4), 낙하 결정, 대검(화면 절반)', 18)
    put(c, 'hero6_idle', 1, 100, ground)
    for i in range(3):
        put(c, 'origin_chunk', i + 1, 240 + i * 60, ground - 120)
    x = 420
    for key in ('low', 'high'):
        seq = [(f'origin_pillar_{key}_rise', n) for n in (1, 2, 3)] + [(f'origin_pillar_{key}', 1)] + \
              [(f'origin_pillar_{key}_break', n) for n in (1, 2, 3, 4)]
        step = 100 if key == 'low' else 150
        for name, n in seq:
            put(c, name, n, x, ground)
            x += step
        x += 40
    put(c, 'origin_meteor', 1, x + 80, ground - 200)
    put(c, 'origin_greatblade', 1, x + 260, ground)
    c.save(os.path.join(OUT, 'O2_chunks.png'))


def board_allies():
    sets = ('idle', 'move', 'attack', 'hurt', 'death')
    cell = 200
    cols = max(META[f'v6_origin_ally_{k}_{s}'][0] for k, _ in ALLY_NAMES for s in sets)
    c = Image.new('RGBA', (220 + cols * cell, 60 + len(ALLY_NAMES) * len(sets) * 210 + 260), BG)
    label(c, (16, 10), 'O2 동료 실험체 (v6_origin_ally_a~d): 대기·이동·공격·피격·죽음(결정으로 부서짐)', 18)
    y = 60
    lineup = Image.new('RGBA', (1300, 250), BG)          # 맨 위: 주인공·동료 넷·N-00 키 비교
    g = 220
    put(lineup, 'hero6_idle', 1, 90, g)
    for i, (k, nm) in enumerate(ALLY_NAMES):
        put(lineup, f'v6_origin_ally_{k}_idle', 1, 300 + i * 200, g)
        label(lineup, (300 + i * 200, g + 6), nm, 14, anchor='ma')
    put(lineup, 'v6_origin_idle', 1, 1180, g - HOVER)
    c.alpha_composite(lineup, (0, y))
    y += 260
    for k, nm in ALLY_NAMES:
        for s in sets:
            name = f'v6_origin_ally_{k}_{s}'
            label(c, (16, y + 90), f'{k} {s}\n{META[name][0]}장', 16)
            for n in range(1, META[name][0] + 1):
                put(c, name, n, 220 + n * cell - cell // 2, y + 196)
            y += 210
    c.save(os.path.join(OUT, 'O2_allies.png'))


def board_scene():
    """차갑고 어두운 방: 주인공(왼쪽) 대 N-00 P2 + 떠 있는 칼 여섯 + 동료 셋 (오른쪽, 주인공 쪽을 본다)."""
    W, H = 1920, 1080
    bg = Image.open(os.path.join(ROOT, 'assets', 'backgrounds', 'zone_haze.png')).convert('RGB').resize((W, H), Image.NEAREST)
    c = Image.eval(bg, lambda v: int(v * 0.35)).convert('RGBA')
    ground = 900
    d = ImageDraw.Draw(c)
    d.rectangle((0, ground, W, H), fill=(18, 24, 36))
    d.line((0, ground, W, ground), fill=(60, 76, 100), width=2)
    put(c, 'hero6_idle', 1, 420, ground)
    put(c, 'v6_origin_ally_c_idle', 1, 900, ground, flip=True)
    put(c, 'v6_origin_ally_a_idle', 1, 1040, ground, flip=True)
    put(c, 'v6_origin_ally_b_idle', 1, 1700, ground, flip=True)
    bx, by = 1400, ground - HOVER - 20
    put(c, 'v6_origin_p2_idle', 1, bx, by, flip=True)
    import math
    for i in range(6):                                  # 보스 머리 위 부채꼴로 바깥을 향해 떠 있는 칼 여섯
        deg = 20 + i * 28
        t = math.radians(deg)
        im = img(f'origin_blade_{round(deg / 22.5) % 16:02d}')
        x = bx + int(math.cos(t) * 170) - im.width // 2
        y = by - 110 - int(math.sin(t) * 150) - im.height // 2
        c.alpha_composite(im, (x // 2 * 2, y // 2 * 2))
    put(c, 'origin_pillar_high', 1, 700, ground)
    put(c, 'origin_blade_stuck', 1, 600, ground)
    label(c, (24, 20), 'O2 장면: 주인공(hero6) 대 N-00 원형 P2 + 칼 여섯 + 동료 셋 (게임 크기 그대로, 칼 빛·기운 효과 없음)', 22)
    c.convert('RGB').save(os.path.join(OUT, 'O2_scene.png'))


def board_portrait_card():
    card = Image.open(os.path.join(ROOT, 'assets', 'backgrounds', 'boss_card_origin.png')).convert('RGBA')
    c = Image.new('RGBA', (1920, 400 + 260), BG)
    c.alpha_composite(card, (0, 0))
    for i, n in enumerate((1, 2)):
        p = Image.open(os.path.join(ROOT, 'assets', 'portraits', f'origin_{n}.png')).convert('RGBA')
        c.alpha_composite(p, (30 + i * 230, 430))
    hero = Image.open(os.path.join(ROOT, 'assets', 'portraits', 'n09_1.png')).convert('RGBA')
    c.alpha_composite(hero, (520, 430))
    label(c, (760, 480), '대화 초상화 origin_1(기본)·origin_2(표정) | 비교: 주인공 n09_1', 20)
    label(c, (760, 520), '위: 보스 이름 카드 boss_card_origin.png (1920x400)', 20)
    c.save(os.path.join(OUT, 'O2_portrait_card.png'))


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in (board_phases, board_motions, board_silhouette, board_blades, board_chunks, board_allies, board_scene,
              board_portrait_card):
        f()
        print('판', f.__name__)


if __name__ == '__main__':
    main()
