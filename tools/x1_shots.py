"""X1 (2026-12-15) 보스방 잔상 버그 재현: 실제 창(pico2d)에서 보스방 앞 방의 오른쪽 문으로 들어가며 찍는다.

사용자 (12/15) "대쉬를 쓰면서 들어가거나 최종보스 무기를 가지고 보스방 들어가면 잔상이 막 남아있는 버그".
설정·저장은 임시 폴더(o4_shots.py의 준비를 그대로 쓴다). 주인공은 무적.

  HAZE_DISPLAY=2 python tools/x1_shots.py [--bosses gatekeeper crasher ark origin] [--ways dash blades blades_thrown swing] [--tag before]
- 보스방 바로 앞 방(깬 것으로)에서 문 앞에 서서 길에 따라 움직인 뒤 문을 지난다:
  dash = 철파이프를 들고 대시하며 / blades = 원형의 검을 든 채 걸어서 / blades_thrown = 원형의 검으로 평타(검이 날아가는 중) /
  swing = 철파이프 3타 휘두름 중. origin은 탑 꼭대기 방에서 F10(_test_jump('final'))을 누른 것과 같다.
- 등장씬이 멈춘 뒤 0.05·0.6·1.5초에 한 장씩, shots/review/X1_bug_<tag>_<boss>.png (원래 크기 절반, 줄 = 길).
- 숫자도 찍는다: 멈춘 동안 화면에 남은 대시 잔상 수, 제자리에서 벗어난 원형의 검 수와 가장 먼 거리, 검 잔상 수.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--bosses', nargs='*', default=['gatekeeper', 'crasher', 'ark', 'origin'])
ap.add_argument('--ways', nargs='*', default=['dash', 'blades', 'blades_thrown', 'swing'])
ap.add_argument('--tag', default='now')
ap.add_argument('--display', type=int)
A = ap.parse_args()

ROOT = os.path.dirname(HERE)
o4_path = os.path.join(ROOT, 'tools', 'o4_shots.py')
src = open(o4_path, encoding='utf-8').read()
src = src[:src.index('\n# ----- 1. 등장 대사')]
sys.argv = [o4_path] + (['--display', str(A.display)] if A.display else [])
ns = dict(__name__='o4_shots_x1', __file__=o4_path)
exec(compile(src, o4_path, 'exec'), ns)

import math  # noqa: E402

from PIL import Image  # noqa: E402

boss_intro = __import__('boss_intro')
config = __import__('config')
effects = __import__('effects')
game_framework = __import__('game_framework')
game_world = __import__('game_world')
play_mode = __import__('play_mode')
stage_mod = __import__('stage')
DT = ns['DT']
STAGE_OF = {'gatekeeper': 'stage1', 'crasher': 'stage2', 'ark': 'stage3', 'origin': 'stage3'}
OPP = {'L': 'R', 'R': 'L', 'U': 'D', 'D': 'U'}


def _before_room(st):
    """보스방으로 들어가는 이웃 방과 그 방에서 나가는 문 방향."""
    b = stage_mod.boss_room(st)
    for d in ('R', 'L', 'U', 'D'):
        c = st.neighbour(b, OPP[d])
        if c in st.layout and d in st.links_of(c):
            return c, d
    for d in ('R', 'L', 'U', 'D'):
        c = st.neighbour(b, OPP[d])
        if c in st.layout:
            return c, d
    return None, None


def _ghost_stats(p):
    """(대시 잔상 수, 검이 제자리에서 벗어난 수, 가장 먼 거리, 검 잔상 수, 스미어 켜진 수)."""
    n_after = len(p.afterimages)
    rig = getattr(p.weapon, 'rig', None)
    if rig is None:
        return n_after, 0, 0.0, 0, 0
    off, far, ghosts, smear = 0, 0.0, 0, 0
    for b in rig.blades:
        hx, hy = rig.slot(b.i)
        d = math.hypot(b.x - hx, b.y - hy)
        if d > 30:
            off += 1
        far = max(far, d)
        ghosts += len(b.ghosts)
        smear += b.smear > 0
    return n_after, off, far, ghosts, smear


def run(kind, way):
    boss_intro.reset_all()
    config.BOSS_INTRO = True
    effects.reset()
    game_framework.stack[:] = [play_mode]
    play_mode.hide_cursor = lambda: None
    play_mode.enter()
    play_mode._go_stage(STAGE_OF[kind])
    st = play_mode.stage
    p = play_mode.player
    p.no_death = True
    if way.startswith('blades'):
        p.give_weapon('blades')
    c, d = _before_room(st)
    st.cleared.add(c)
    st.enter_room(c, None)
    ns['close_cards']()
    ns['quiet_start'](play_mode)
    __import__('transition').reveal(0.0)
    room = st.room
    t = config.TILE
    door = room.door_center(d)
    face = 1 if d == 'R' else -1
    if door is not None:
        p.x = (room.width - t * 4.5) if d == 'R' else t * 4.5
        p.y = door[1]
    p.face_dir = face
    p.mouse_x, p.mouse_y = p.x + face * 400, p.y + 60
    ns['step'](20)
    rig_seen = False
    entered = None
    frames = []
    labels = []
    stats = []
    for i in range(int(12 / DT)):
        if kind == 'origin' and entered is None:
            pass
        if entered is None:
            p.mouse_x, p.mouse_y = p.x + face * 400, p.y + 60
            p.right, p.left = face > 0, face < 0
            dist = abs((room.width if d == 'R' else 0) - p.x)
            if way == 'dash' and dist < 330 and p.state != 'DASH':
                p.request_dash()
            if way == 'blades_thrown' and dist < 300 and not rig_seen:
                p._try_attack()
                rig_seen = True
            if way == 'swing' and dist < 330 and i % 18 == 0:
                p._try_attack()
            if kind == 'origin':
                if (way == 'dash' and p.state == 'DASH') or (way != 'dash' and dist < 260 and (way != 'blades_thrown' or rig_seen)):
                    ns['step'](2 if way != 'blades_thrown' else 4)
                    play_mode._test_jump('final')        # F10: 지금 상태 그대로 최종 보스 앞으로
                    entered = 0
                    continue
        ns['step'](1, cards=True)
        if entered is None and st.coord == stage_mod.boss_room(st):
            entered = 0
        if entered is not None:
            entered += 1
            it = ns['_intro_obj']()
            frozen_t = it.age if it is not None and it.step in boss_intro.FROZEN else None
            if frozen_t is not None:
                for want in (0.05, 0.6, 1.5):
                    if want <= frozen_t < want + DT * 1.01 and want not in [s[0] for s in stats]:
                        im = ns['_grab_mode'](play_mode)
                        frames.append(ns['half'](im))
                        s = _ghost_stats(p)
                        stats.append((want, s))
                        labels.append(f'{kind} {way} intro +{want:.2f}s: dash ghosts {s[0]}, blades off {s[1]} (far {s[2]:.0f}px), blade ghosts {s[3]}')
                if len(stats) == 3:
                    break
    if not frames:
        print(kind, way, '등장씬을 찍지 못함 (entered', entered, ')')
    return frames, labels, stats


rows, labs = [], []
summary = []
for kind in A.bosses:
    rows_k, labs_k = [], []
    for way in A.ways:
        fr, lb, stt = run(kind, way)
        if fr:
            rows_k.append(fr + [Image.new('RGB', fr[0].size)] * (3 - len(fr)))
            labs_k += lb + [''] * (3 - len(lb))
        for want, s in stt:
            summary.append((kind, way, want) + s)
    if rows_k:
        ns['board'](f'X1_bug_{A.tag}_{kind}', rows_k, labs_k, cols=3)
print('보스 / 길 / 멈춘 뒤 / 대시 잔상 / 벗어난 검 / 가장 먼(px) / 검 잔상 / 스미어')
for r in summary:
    print(f'{r[0]:<10} {r[1]:<14} +{r[2]:.2f}s  {r[3]:>3} {r[4]:>3} {r[5]:>7.0f} {r[6]:>4} {r[7]:>3}')
ns['close_canvas']()
