"""K1 확인 촬영: 철파이프 궁극기 마무리를 실제 창에서 0.05초 간격 연속 프레임으로 (2026-11-29).

사용자(11/29): "현재 철파이프 궁극기 마무리 대시 3타처럼 해주고"
사용자 사진의 장면(적 셋 사이에서 궁극기, 마무리 순간)처럼 h1_shots.shoot_ult와 같은 방·같은 적 자리에서 시전하고,
마무리(FinisherCut)가 나오기 몇 프레임 전부터 0.05초 간격으로 찍는다. 시드 고정, 설정·저장 파일은 임시 폴더(x4_shots.Shooter),
창은 --display(또는 HAZE_DISPLAY)의 모니터.

  python tools/k1_shots.py shoot --tag after --out shots/k1 --display 2     # -> <out>/<tag>_ult_finish.png
  python tools/k1_shots.py pair --out shots/k1 --review shots/review        # -> shots/review/K1_pipe_ult_finish.png
전(before)은 이 파일을 바꾸기 전 커밋의 임시 worktree에 복사해 같은 명령으로 찍는다.
"""
import argparse
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

DT = 1 / 60
EVERY = 3                        # 3프레임 = 0.05초
LEAD = 3                         # 마무리 전 몇 장부터
COUNT = 20


def _finale():
    import game_world
    import weapon
    return [o for o in game_world.world[game_world.LAYER_EFFECT]
            if isinstance(o, weapon.FinisherCut) and not isinstance(o, weapon.DashExecution)]


def shoot(s):
    from h1_shots import _room
    from x4_shots import crop_around, label
    p = _room(s, 'pipe', gauge=90)
    for dx in (-200, 220, 420):                                         # h1_shots.shoot_ult와 같은 적 셋
        e = s.spawn('guard', dx)
        e.hp = e.max_hp = 10 ** 5
    s.step(10)
    for _ in range(3):
        p.gauge.value = 90.0
        p.request_enhance()
    s.mouse_at(p.x + 400, p.center[1])
    p.request_attack()
    x0, y0 = p.x, p.y
    shots, t, start = [], 0.0, None
    for i in range(400):
        if start is None and _finale():
            start = len(shots)
        shots.append((t, crop_around(s, s.grab(), x0 + 100, y0, 1300, 600, up=0.72)))
        if start is not None and len(shots) - start >= COUNT - LEAD:
            break
        s.step(EVERY)
        t += EVERY * DT
    assert start is not None, '궁극기 마무리가 나오지 않았다'
    t0 = shots[start][0]
    return [label(img, f'철파이프 궁극기 마무리 {tt - t0:+.2f}s') for tt, img in shots[max(0, start - LEAD):]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=('shoot', 'pair'))
    ap.add_argument('--tag', default='after')
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'k1'))
    ap.add_argument('--review', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.mode == 'pair':
        from h1_shots import pair
        os.makedirs(a.review, exist_ok=True)
        pair(os.path.join(a.out, 'before_ult_finish.png'), os.path.join(a.out, 'after_ult_finish.png'),
             os.path.join(a.review, 'K1_pipe_ult_finish.png'),
             '철파이프 궁극기 마무리(적 셋), 0.05초 간격, 실제 창', left='전 (X1·H1 뒤)', right='후 (K1: 긴 줄만 되돌림)')
        return
    random.seed(7)
    from x4_shots import Shooter, sheet
    s = Shooter(a.display)
    try:
        sheet(shoot(s), 4, os.path.join(a.out, f'{a.tag}_ult_finish.png'))
    finally:
        s.close()


if __name__ == '__main__':
    main()
