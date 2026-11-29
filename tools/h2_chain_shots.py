"""H2 사슬 확인 촬영 (2026-11-29): 실제 창에서 사슬 평타 1·2타(채찍)와 지상 차징 공격을 0.05초 간격 연속 프레임으로 찍는다.

사용자(11/29): "사슬 차징 공격시 파이프 원형 공격이 나가는데 다른 공격이 나가도록 제작해라. 그리고 일반공격 1, 2타 범위를
조금더 늘리고, 뭔가 더 채찍처럼 나갈 수는 없나?"
게임의 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다(tools/x4_shots.py의 Shooter). 설정·저장 파일은 임시 폴더로 돌린다.
창은 --display(또는 HAZE_DISPLAY)의 모니터에 뜬다. 난수 시드 고정. 방은 연습장(평평한 바닥, tools/y3_shots.py와 같은 방).

  python tools/h2_chain_shots.py shoot --tag before --out <폴더>              # <폴더>/<tag>_lash1.png, _lash2.png, _charge.png
  python tools/h2_chain_shots.py shoot --tag after --style serpent --out <폴더>  # 차징 후보를 골라 찍기 (config.CHARGE_CHAIN_STYLE)
  python tools/h2_chain_shots.py pair --out <폴더> --review shots/review      # 전·후 나란히 -> shots/review/H2_chain_<장면>.png
  python tools/h2_chain_shots.py candidates --out <폴더> --review shots/review  # 차징 후보 셋 나란히 -> H2_chain_charge_candidates.png
"""
import argparse
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

DT = 1 / 60
EVERY = 3                                    # 0.05초
LASH_FOES = (200, 330)                       # 평타: 앞 적 둘 (주인공에서 dx)
CHARGE_FOES = (170, 320, 470, -170)          # 차징: 앞 셋 + 뒤 하나 (원형 휘두르기인지 보인다)
CANDIDATES = ('serpent', 'harpoon', 'cross')


def _room(s, gauge=35):
    from y3_shots import _room as y3_room
    p = y3_room(s, 'chain')
    p.gauge.value = gauge
    p.gauge.zone = p.gauge._zone_of(gauge)
    return p


def _foes(s, gaps):
    foes = []
    for dx in gaps:
        e = s.spawn('guard', dx)
        e.hp = e.max_hp = 10 ** 5
        e.cooldown = 99.0
        foes.append(e)
    return foes


def _step(s, p, n=1):
    import effects
    for _ in range(n):
        s.step(1)
        effects.hit_stop_left = 0.0
        p.gauge.value = 35.0


def shoot_lash(s, which, count=10, foes=LASH_FOES):
    """평타 which타(1·2): 누르는 순간부터 0.05초 간격. foes=()이면 적 없이 (타격 섬광에 가리지 않은 사슬 모양)."""
    from x4_shots import crop_around, label
    p = _room(s)
    _foes(s, foes)
    _step(s, p, 10)
    tiles = []
    for n in range(1, which + 1):
        while not p.weapon.ready:
            _step(s, p)
        s.mouse_at(p.x + 600, p.center[1])
        assert p.request_attack(), n
        if n < which:
            _step(s, p, 20)
            continue
        t = 0.0
        x0, y0 = p.x, p.y
        for _ in range(count):
            _step(s, p, EVERY)
            t += EVERY * DT
            tiles.append(label(crop_around(s, s.grab(), x0 + 220, y0, 900, 420, up=0.72), f'사슬 {which}타 {t:.2f}s'))
    return tiles


def shoot_charge(s, count=16):
    """지상 차징: 누른 채 가득 차는 순간 직전부터 0.05초 간격."""
    import config
    from x4_shots import crop_around, label
    p = _room(s)
    _foes(s, CHARGE_FOES)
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
        tiles.append(label(crop_around(s, s.grab(), x0 + 160, y0, 1100, 460, up=0.72), f'사슬 차징 {t:+.2f}s'))
        _step(s, p, EVERY)
        t += EVERY * DT
        if fired is None and p.weapon.last_kind == 'charge':
            fired = t
    p.attack_held = False
    print('차징 나감:', fired)
    return tiles


def pair(before, after, out, title, left='전', right='후 (H2)'):
    from h1_shots import pair as h1_pair
    h1_pair(before, after, out, title, left=left, right=right)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=('shoot', 'pair', 'candidates'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--style', default='')
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'h2'))
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.mode == 'pair':
        os.makedirs(a.review, exist_ok=True)
        for scene, title in (('lash1', '사슬 평타 1타 (채찍), 0.05초 간격, 실제 창'),
                             ('lash2', '사슬 평타 2타 (채찍), 0.05초 간격, 실제 창'),
                             ('lash_clean', '사슬 평타 1타(위 줄)·2타(아래 줄), 적 없이 사슬 모양만, 0.05초 간격, 실제 창'),
                             ('charge', '사슬 지상 차징, 0.05초 간격, 실제 창 (적: 앞 셋 + 뒤 하나)')):
            bf, af = (os.path.join(a.out, f'{tg}_{scene}.png') for tg in ('before', 'after'))
            if os.path.exists(bf) and os.path.exists(af):
                pair(bf, af, os.path.join(a.review, f'H2_chain_{scene}.png'), title, left='전 (a9d1a2d)')
        return
    if a.mode == 'candidates':
        from PIL import Image, ImageDraw
        from shoot_pipe_fx import _font
        imgs = [(st, Image.open(os.path.join(a.out, f'cand_{st}_charge.png'))) for st in CANDIDATES
                if os.path.exists(os.path.join(a.out, f'cand_{st}_charge.png'))]
        head = 44                                                       # 위아래로 쌓는다 (가로로 놓으면 너무 줄어든다)
        h = sum(i.height + head for _, i in imgs)
        sheet = Image.new('RGB', (max(i.width for _, i in imgs), h), (6, 6, 8))
        d = ImageDraw.Draw(sheet)
        y = 0
        names = {'serpent': '땅을 기는 사슬 (고름)', 'harpoon': '작살', 'cross': 'X자 교차 난타'}
        for st, img in imgs:
            d.text((8, y + 8), f'후보 {st}: {names.get(st, st)}, 0.05초 간격, 실제 창', fill=(255, 240, 120), font=_font(26))
            sheet.paste(img, (0, y + head))
            y += img.height + head
        while sheet.width > 4000:
            sheet = sheet.resize((sheet.width // 2, sheet.height // 2), Image.NEAREST)
        path = os.path.join(a.review, 'H2_chain_charge_candidates.png')
        sheet.save(path, optimize=True)
        if os.path.getsize(path) > 4_500_000:
            sheet.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
        print('후보판:', path, os.path.getsize(path) // 1000, 'KB')
        return
    random.seed(7)
    import config
    if a.style:
        config.CHARGE_CHAIN_STYLE = a.style
    from x4_shots import Shooter, sheet
    s = Shooter(a.display)
    try:
        sheet(shoot_lash(s, 1), 5, os.path.join(a.out, f'{a.tag}_lash1.png'))
        sheet(shoot_lash(s, 2), 5, os.path.join(a.out, f'{a.tag}_lash2.png'))
        sheet(shoot_lash(s, 1, foes=()) + shoot_lash(s, 2, foes=()), 5, os.path.join(a.out, f'{a.tag}_lash_clean.png'))
        sheet(shoot_charge(s), 4, os.path.join(a.out, f'{a.tag}_charge.png'))
    finally:
        s.close()


if __name__ == '__main__':
    main()
