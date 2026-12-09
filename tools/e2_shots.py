"""E2 보스 개편 촬영 (2026-12-09): 실제 창에서 바뀐 보스 패턴·새 이펙트·높이 대응·끼임 사례·번쩍임 줄이기를 찍는다.

tools/b0_shots.py를 이어 쓴다(같은 Shooter: 설정·저장은 임시 폴더, 창은 --display 또는 HAZE_DISPLAY 모니터).
주인공은 테스트 모드(무적). 그림은 원래 크기(1배)로 잘라 붙인다. 결과는 shots/review/ (커밋하지 않는다).

  python tools/e2_shots.py bosses   # E2_boss_<보스>.png  (패턴마다 예고·판정·+0.3s·+0.7s)
  python tools/e2_shots.py above    # E2_above_<보스>.png (발판 위 주인공, 보스가 스스로 고른 패턴을 1초마다)
  python tools/e2_shots.py fx       # E2_fx_<이름>.png    (돌진 충돌·증원·결정 벽·베기·농도 띠)
  python tools/e2_shots.py stuck    # E2_stuck_<번호>.png (B0의 끼임 재현 자리, 고친 뒤)
  python tools/e2_shots.py flash    # E2_reduce_flash.png (번쩍임 줄이기 끔/켬 같은 순간)
"""
import argparse
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import b0_shots as B  # noqa: E402

DT = 1 / 60
PLAN = {
    'gatekeeper': [('slam', 1, 220), ('shove', 1, 150), ('charge', 1, 700), ('call', 1, 500), ('vault', 1, 500),
                   ('slam', 2, 220)],
    'crasher': [('combo', 1, 230), ('slam', 1, 450), ('charge', 1, 750), ('toss', 1, 450), ('rubble', 1, 450),
                ('leap', 1, 500), ('pillars', 2, 500)],
    'ark': [('barrage', 1, 450), ('slash', 1, 400), ('absorb', 2, 400), ('overcharge', 2, 400), ('bands', 2, 400),
            ('crystals', 3, 400)],
}
# 발판 위 칸 (B0 조사가 쓴 자리): 관문 방 아래 발판·위 발판, 보스방 가운데 위 발판
ABOVE = {'gatekeeper': [(9, 10), (19, 6)], 'crasher': [(25, 9), (9, 13)], 'ark': [(25, 9), (9, 13)]}
ARENA = {'gatekeeper': 'gate_arena', 'crasher': 'boss_arena', 'ark': 'boss_arena'}
STUCK = [dict(room='boss_arena', kind='crasher', spot='cell', seed=0, t=8.0, cell=[21, 17], phase=1,
              title='크래셔: 계단 왼쪽 (21,17) 8초 (B0: 도약만 되풀이)'),
         dict(room='boss_arena', kind='crasher', spot='cell', seed=0, t=6.0, cell=[25, 9], phase=1,
              title='크래셔: 가운데 위 발판 (25,9) 6초 (B0: 발판 아래에서 허공만)'),
         dict(room='gate_arena', kind='gatekeeper', spot='cell', seed=0, t=6.0, cell=[9, 10], phase=1,
              title='문지기: 왼쪽 발판 (9,10) 6초 (B0: 발판 위를 한 번도 못 침)'),
         dict(room='boss_arena', kind='ark', spot='cell', seed=0, t=9.0, cell=[1, 17], phase=3, after=0.4,
              title='아크 3페이즈: 왼쪽 끝 (1,17) 9초 (B0: 결정 벽 속 순간이동)')]


def _set_phase(b, kind, phase):
    if phase > 1:
        b.phase = phase
        b.hp = b.max_hp * (0.45 if kind != 'ark' else (0.6 if phase == 2 else 0.3))


def _force(b, kind, pattern):
    if kind == 'gatekeeper':
        b._pick_move = lambda d, dy, m=pattern: m
        b.since_call = 99.0
        b.called_p2 = True
    else:
        b._choose_pattern = lambda m=pattern: m


def _start(s, kind, phase, place):
    import options
    st = B.goto_stage(s, B.BOSS_STAGE[kind])
    options.test_mode = True
    b = st.boss
    B.clear_cards()
    b.rng = random.Random(3)
    _set_phase(b, kind, phase)
    place(s.p, b)
    b.cooldown = 0.6
    b.roar_left = 0.0
    s.step(10)
    if b.state == 'IDLE':
        b.see()
    return st, b


def shoot_boss(s, kind):
    from x4_shots import label
    tiles = []
    for pattern, phase, dist in PLAN[kind]:
        def place(p, b, dist=dist):
            p.x, p.y = max(120, b.x - dist), b.y
        st, b = _start(s, kind, phase, place)
        _force(b, kind, pattern)
        if pattern == 'charge' and kind == 'crasher':           # 벽에 부딪히는 돌진: 주인공을 벽 가까이
            s.p.x = 3 * 60
        if kind == 'gatekeeper' and pattern == 'vault':          # 뛰어올라 내려찍기: 주인공을 왼쪽 발판에
            s.p.x, s.p.y = 9 * 60 + 30, st.room.height - 11 * 60
        n = 0
        while b.state != 'ATTACK' and n < 400:
            s.step()
            n += 1
        if b.state != 'ATTACK':
            print('경고: 공격이 시작되지 않았다', kind, pattern)
            continue
        windup = b._windup_time()
        bx0, p = b.x, s.p
        shots = []
        while b.attack_time < windup * 0.6 and b.state == 'ATTACK':
            s.step()
        shots.append((s.grab(), '예고'))
        while b.attack_time < windup + 0.05 and b.state == 'ATTACK':
            s.step()
        shots.append((s.grab(), '판정 +0.05s'))
        s.step(15)
        shots.append((s.grab(), '+0.3s'))
        s.step(24)
        shots.append((s.grab(), '+0.7s'))
        for img, when in shots:
            tiles.append(label(B._crop(s, img, bx0, b.y, p.x, p.y, 1100, 620), f'{kind} {pattern} {phase}P · {when}'))
    return tiles


def shoot_above(s, kind):
    """발판 위에 선 주인공: 보스가 스스로 고르는 패턴을 1초마다 6장 (높이 대응 확인)."""
    import ai_probe as A
    from x4_shots import crop_around, label
    tiles = []
    info = A.RoomInfo(ARENA[kind])
    for cell in ABOVE[kind]:
        px, py = info.world(cell)

        def place(p, b, px=px, py=py):
            p.x, p.y, p.vx, p.vy = px, py, 0.0, 0.0
        st, b = _start(s, kind, 1, place)
        for k in range(6):
            for _ in range(60):
                s.p.left = s.p.right = False
                s.p.x, s.p.vx = px, 0.0
                s.step()
            img = s.grab()
            what = getattr(b, 'pattern', None) if kind != 'gatekeeper' else b.move
            tiles.append(label(crop_around(s, img, (b.x + px) / 2, (b.y + py) / 2, 1300, 900, up=0.6),
                               f'{kind} 주인공 {cell} · {k + 1}초 · {b.state} {what or ""}'))
    return tiles


def shoot_fx(s):
    """새 이펙트가 실제 화면에서 보이는 순간들."""
    from x4_shots import crop_around, label
    out = {}
    # 크래셔: 돌진 먼지 -> 벽 충돌 -> 천장 고철 예고
    st, b = _start(s, 'crasher', 1, lambda p, b: (setattr(p, 'x', 3 * 60), setattr(p, 'y', b.y), setattr(b, 'x', 11 * 60)))
    _force(b, 'crasher', 'charge')
    imgs = []
    for k in range(12):
        s.step(8)
        imgs.append(label(crop_around(s, s.grab(), max(b.x, 480), b.y, 1000, 560, up=0.7), f'크래셔 돌진·충돌 +{(k + 1) * 8}f'))
    out['crasher_charge'] = imgs
    # 크래셔: 세 번 내리치기
    st, b = _start(s, 'crasher', 1, lambda p, b: (setattr(p, 'x', b.x - 230), setattr(p, 'y', b.y)))
    _force(b, 'crasher', 'combo')
    imgs = []
    for k in range(12):
        s.step(10)
        imgs.append(label(crop_around(s, s.grab(), b.x - 120, b.y, 900, 520, up=0.7), f'크래셔 세 번 내리치기 +{(k + 1) * 10}f'))
    out['crasher_combo'] = imgs
    # 문지기: 증원 표시 -> 등장
    st, b = _start(s, 'gatekeeper', 1, lambda p, b: (setattr(p, 'x', b.x - 500), setattr(p, 'y', b.y)))
    _force(b, 'gatekeeper', 'call')
    imgs = []
    for k in range(10):
        s.step(10)
        imgs.append(label(crop_around(s, s.grab(), s.p.x, s.p.y, 1500, 600, up=0.7), f'문지기 증원 +{(k + 1) * 10}f'))
    out['gatekeeper_call'] = imgs
    # 아크: 결정 벽 솟음 -> 베기가 벽을 가른다
    st, b = _start(s, 'ark', 3, lambda p, b: (setattr(p, 'x', b.x - 400), setattr(p, 'y', b.y)))
    _force(b, 'ark', 'crystals')
    imgs = []
    for k in range(6):
        s.step(8)
        imgs.append(label(crop_around(s, s.grab(), s.p.x, s.p.y, 1100, 620, up=0.7), f'아크 결정 벽 +{(k + 1) * 8}f'))
    _force(b, 'ark', 'slash')
    n = 0
    while b.state != 'CHASE' and n < 300:                       # 결정 벽 패턴이 끝나기를 기다렸다가 바로 베기
        s.step()
        n += 1
    b.cooldown = 0.0
    for k in range(10):
        s.step(8)
        imgs.append(label(crop_around(s, s.grab(), s.p.x, s.p.y, 1100, 620, up=0.7), f'아크 순간이동 베기 +{(k + 1) * 8}f'))
    out['ark_crystal_slash'] = imgs
    # 아크: 탄막·흡수·과충전·농도 띠
    imgs = []
    for pattern in ('barrage', 'absorb', 'overcharge', 'bands'):
        st, b = _start(s, 'ark', 2, lambda p, b: (setattr(p, 'x', b.x - 450), setattr(p, 'y', b.y)))
        _force(b, 'ark', pattern)
        n = 0
        while b.state != 'ATTACK' and n < 300:
            s.step()
            n += 1
        while b.state == 'ATTACK' and b.attack_time < b._windup_time() + 0.25:
            s.step()
        for k in range(3):
            s.step(10)
            imgs.append(label(crop_around(s, s.grab(), (b.x + s.p.x) / 2, b.y, 1200, 560, up=0.7), f'아크 {pattern} +{k}'))
    out['ark_waves'] = imgs
    return out


def shoot_flash(s):
    """같은 순간(크래셔 세 번째 내리치기 직후)을 번쩍임 줄이기 끔/켬으로."""
    import options
    from x4_shots import crop_around, label
    tiles = []
    for flag in (False, True):
        options.reduce_flash = flag
        st, b = _start(s, 'crasher', 1, lambda p, b: (setattr(p, 'x', b.x - 230), setattr(p, 'y', b.y)))
        _force(b, 'crasher', 'combo')
        while b.state != 'ATTACK':
            s.step()
        while b.state == 'ATTACK' and not (b.hits_done >= 3 or getattr(b, 'combo_done', False)):
            s.step()
            if b.attack_time > 4:
                break
        s.step(2)
        tiles.append(label(crop_around(s, s.grab(), b.x - 120, b.y, 900, 520, up=0.7),
                           f'번쩍임 줄이기 {"켬" if flag else "끔"} · 세 번째 내리치기 +2f'))
    options.reduce_flash = False
    return tiles


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('bosses', 'above', 'fx', 'stuck', 'flash'))
    ap.add_argument('--review', default='shots/review')
    ap.add_argument('--display', type=int)
    ap.add_argument('--boss', nargs='*', default=list(PLAN))
    a = ap.parse_args()
    os.makedirs(a.review, exist_ok=True)
    from x4_shots import Shooter, sheet
    s = Shooter(a.display)
    import options
    options.test_mode = True
    if a.what == 'bosses':
        for kind in a.boss:
            path = os.path.join(a.review, f'E2_boss_{kind}.png')
            sheet(shoot_boss(s, kind), 4, path)
            print('모아 보기:', path)
    elif a.what == 'above':
        for kind in a.boss:
            path = os.path.join(a.review, f'E2_above_{kind}.png')
            sheet(shoot_above(s, kind), 3, path)
            print('모아 보기:', path)
    elif a.what == 'fx':
        for name, tiles in shoot_fx(s).items():
            path = os.path.join(a.review, f'E2_fx_{name}.png')
            sheet(tiles, 4, path)
            print('모아 보기:', path)
    elif a.what == 'stuck':
        for i, case in enumerate(STUCK, 1):
            img = B.shoot_case(s, case)
            path = os.path.join(a.review, f'E2_stuck_{i:02d}.png')
            img.save(path, optimize=True)
            print(path, case['title'])
    else:
        path = os.path.join(a.review, 'E2_reduce_flash.png')
        sheet(shoot_flash(s), 2, path)
        print('모아 보기:', path)
    s.close()


if __name__ == '__main__':
    main()
