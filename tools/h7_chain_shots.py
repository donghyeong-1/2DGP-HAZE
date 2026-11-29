"""H7 사슬 확인 촬영 (2026-11-29): 실제 창에서 사슬 지상 차징(공중 길)을 0.05초 간격 연속 프레임으로 찍는다.

사용자(11/29): "사슬 차징 시 땅으로 사슬날리지 말고 공중으로 날려"
장면 셋: 양옆에 땅의 적 + 떠 있는 드론·망령 / 공중의 적만(높이가 다른 드론·망령) / 아무도 없음.
H4 촬영(tools/h4_chain_shots.py)과 같은 방식: 게임의 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다(tools/x4_shots.py의 Shooter).
설정·저장 파일은 임시 폴더로 돌린다. 창은 --display(또는 HAZE_DISPLAY)의 모니터에 뜬다. 난수 시드 고정, 연습장(평평한 바닥).
떠 있는 적은 걸리기 전까지 그 높이에 붙잡아 둔다(다가와 때리지 않게). --root로 다른 체크아웃의 src를 쓰면 '전'을 찍는다.

  python tools/h7_chain_shots.py shoot --tag before --root <전 체크아웃> --out <폴더>   # <폴더>/<tag>_<장면>.png
  python tools/h7_chain_shots.py shoot --tag after --out <폴더>
  python tools/h7_chain_shots.py pair --out <폴더> --review shots/review   # 전(위)·후(아래) -> shots/review/H7_chain_charge_air_<장면>.png
"""
import argparse
import os
import random
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DT = 1 / 60
EVERY = 3                                    # 0.05초
COUNT = 28                                   # -0.10초 ~ +1.25초 (펼침 -> 끌기 -> 속박 -> 회오리 -> 조임)
# (종류, 주인공에서 가로 px, 발이 땅에서 뜬 높이 px). 드론·망령은 떠다니는 적(FLOATS)
SCENES = (('mixed', (('guard', -430, 0), ('wraith', -230, 40), ('rat', 200, 0), ('drone', 390, 96)),
           '양옆에 땅의 적(간수·쥐) + 떠 있는 망령·드론'),
          ('flyers', (('drone', -440, 110), ('wraith', -220, 30), ('drone', 250, 60), ('wraith', 450, 80)),
           '공중의 적만 (높이가 다른 드론·망령)'),
          ('none', (), '아무도 없음'))
PINS = []                                    # (적, 붙잡을 y) - 걸리기 전까지 그 높이에


def _room(s, gauge=35):
    from y3_shots import _room as y3_room
    p = y3_room(s, 'chain')
    p.gauge.value = gauge
    p.gauge.zone = p.gauge._zone_of(gauge)
    return p


def _step(s, p, n=1):
    import effects
    for _ in range(n):
        s.step(1)
        effects.hit_stop_left = 0.0
        p.gauge.value = 35.0                 # 맞혀서 구간이 오르지 않게 (전·후를 같은 배율로)
        for e, y in PINS:
            e.cooldown = 99.0
            if e.state != 'HIT':                 # 걸리기 전까지만 붙잡는다 (걸린 뒤는 사슬이 다룬다)
                e.y, e.vy = y, 0.0


def shoot(s, gaps, count=COUNT):
    """누른 채 가득 차는 순간 0.10초 전부터 0.05초 간격 count장."""
    import config
    from x4_shots import crop_around, label
    p = _room(s)
    PINS.clear()
    for kind, dx, lift in gaps:
        e = s.spawn(kind, dx)
        e.hp = e.max_hp = 10 ** 5
        e.cooldown = 99.0
        if lift or getattr(e, 'FLOATS', False):
            PINS.append((e, p.y + lift))
    _step(s, p, 10)
    s.mouse_at(p.x + 600, p.center[1])
    p.attack_held = True
    _step(s, p, 1)
    need = int(round((config.CHARGE_DELAY + config.CHARGE_TIME) * 60))
    _step(s, p, need - 2 * EVERY)
    tiles = []
    x0, y0 = p.x, p.y
    t = -2 * EVERY * DT
    fired = None
    for _ in range(count):
        tiles.append(label(crop_around(s, s.grab(), x0, y0, 1320, 440, up=0.72), f'사슬 차징 {t:+.2f}s'))
        _step(s, p, EVERY)
        t += EVERY * DT
        if fired is None and p.weapon.last_kind == 'charge':
            fired = t
            p.attack_held = False
    print('차징 나감:', fired)
    return tiles


def pair(before, after, out, title, left, right):
    """전(위)·후(아래)로 쌓는다 (장면이 가로로 넓어 나란히 두면 너무 줄어든다)."""
    from PIL import Image, ImageDraw
    from shoot_pipe_fx import _font
    a, b = Image.open(before).convert('RGB'), Image.open(after).convert('RGB')
    head = 44
    sheet = Image.new('RGB', (max(a.width, b.width), a.height + b.height + head * 3), (6, 6, 8))
    d = ImageDraw.Draw(sheet)
    d.text((8, 6), title, fill=(255, 255, 255), font=_font(30))
    d.text((8, head + 6), left, fill=(255, 140, 140), font=_font(30))
    sheet.paste(a, (0, head * 2))
    d.text((8, head * 2 + a.height + 6), right, fill=(140, 255, 160), font=_font(30))
    sheet.paste(b, (0, head * 3 + a.height))
    while sheet.width > 4000:
        sheet = sheet.resize((sheet.width // 2, sheet.height // 2), Image.NEAREST)
    sheet.save(out, optimize=True)
    if os.path.getsize(out) > 4_500_000:
        sheet.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
    print('비교판:', out, os.path.getsize(out) // 1000, 'KB')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=('shoot', 'pair'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--root', default=HERE, help='src·assets를 읽을 체크아웃 (전 = HEAD를 꺼낸 임시 worktree)')
    ap.add_argument('--out', default=os.path.join(HERE, 'shots', 'h7'))
    ap.add_argument('--review', default=os.path.join(HERE, 'shots', 'review'))
    ap.add_argument('--before', default='전 (HEAD ef0b2a5, H4 땅 길)')
    ap.add_argument('--display', type=int)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.mode == 'pair':
        sys.path.insert(0, os.path.join(HERE, 'tools'))
        os.makedirs(a.review, exist_ok=True)
        for scene, _, name in SCENES:
            bf, af = (os.path.join(a.out, f'{tg}_{scene}.png') for tg in ('before', 'after'))
            if os.path.exists(bf) and os.path.exists(af):
                pair(bf, af, os.path.join(a.review, f'H7_chain_charge_air_{scene}.png'),
                     f'사슬 지상 차징 - {name}, 0.05초 간격, 실제 창 (연습장, 게이지 35)', a.before, '후 (H7 공중 길)')
        return
    sys.path.insert(0, os.path.join(a.root, 'src'))
    sys.path.insert(1, os.path.join(a.root, 'tools'))             # 그 체크아웃의 촬영 도구 (그 도구가 자기 src를 앞에 넣는다)
    sys.path.insert(2, os.path.join(HERE, 'tools'))
    os.chdir(a.root)
    random.seed(7)
    from x4_shots import Shooter, sheet
    s = Shooter(a.display)
    try:
        for scene, gaps, _ in SCENES:
            sheet(shoot(s, gaps), 4, os.path.join(a.out, f'{a.tag}_{scene}.png'))
    finally:
        s.close()


if __name__ == '__main__':
    main()
