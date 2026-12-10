"""N2 (2026-12-11) 실제 창에서 N-00과 끝까지 싸운다 (1·2·3페이즈, 오버로드 포함): 충돌이 없는지, 프레임 시간.

o4_shots.py의 준비(임시 설정·저장, 창, open_boss, 그리기 순서)를 n1_perf.py처럼 가져와, 회피 봇(balance_sim.bot_step)이
주인공을 움직이고 매 프레임 play_mode.update + play_mode.draw를 실제 창에 그린다. 주인공 HP와 게이지는 붙잡아 둔다
(봇이 게이지로 일찍 죽어 3페이즈까지 못 가는 것을 막는다). 사용자 설정·저장 파일은 건드리지 않는다(임시 폴더).

  HAZE_DISPLAY=2 python tools/n2_window_fight.py --display 2 --seed 1 --weapon pipe
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--root', default=os.path.dirname(HERE))
ap.add_argument('--display', type=int)
ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--weapon', default='pipe')
ap.add_argument('--limit', type=float, default=300.0)
A = ap.parse_args()

o4_path = os.path.join(A.root, 'tools', 'o4_shots.py')
src = open(o4_path, encoding='utf-8').read()
src = src[:src.index('\nSCENES = dict(')]
sys.argv = [o4_path] + (['--display', str(A.display)] if A.display else [])
ns = dict(__name__='o4_shots_n2', __file__=o4_path)
exec(compile(src, o4_path, 'exec'), ns)

import ctypes  # noqa: E402
import random  # noqa: E402
import time  # noqa: E402

import balance_sim  # noqa: E402
import effects  # noqa: E402

DT = ns['DT']
px = (ctypes.c_ubyte * 4)()
random.seed(A.seed)
st, p = ns['open_boss']('origin', intro=False)
ns['step'](int(3 / DT))
b = st.boss
b.finish_intro()
b.rng = random.Random(A.seed)
if A.weapon != 'pipe':
    p.give_weapon(A.weapon)
state = {}
draws, ups = [], []
uses, phase_t = {}, {}
bursts = 0
last = None
t = 0.0
result = 'timeout'
while t < A.limit:
    p.hp = p.max_hp
    p.gauge.value = 60.0
    ns['close_cards']()
    balance_sim.bot_step(p, 'dodge', A.weapon, state)
    ns['game_framework'].frame_time = DT
    t0 = time.perf_counter()
    ns['play_mode'].update()
    t1 = time.perf_counter()
    ns['clear_canvas']()
    t2 = time.perf_counter()
    dn = dict(ns['play_mode'].__dict__)
    dn['update_canvas'] = lambda: None
    dn['clear_canvas'] = lambda: None
    exec(ns['_DRAW_SRC'], dn)
    ns['SDL_RenderReadPixels'](ns['p2'].renderer, ns['SDL_Rect'](0, 0, 1, 1), ns['SDL_PIXELFORMAT_RGBA32'], px, 4)
    t3 = time.perf_counter()
    __import__('pico2d').update_canvas()               # 실제 창에 보인다 (화면 넘기기는 재지 않는다: n1_perf와 같은 잣대)
    ups.append((t1 - t0) * 1000)
    draws.append((t3 - t2) * 1000)
    if effects.hit_stop_left <= 0:
        t += DT
    phase_t.setdefault(b.phase, round(t, 1))
    if b.state == 'ATTACK' and b.pattern != last:
        uses[b.pattern] = uses.get(b.pattern, 0) + 1
        bursts += b.pattern == 'burst'
    last = b.pattern if b.state == 'ATTACK' else None
    if not b.alive:
        result = 'win'
        for _ in range(int(3 / DT)):                # 쓰러진 뒤 3초 (남은 것 거두기·연출)
            ns['step'](1)
        break
ups.sort()
draws.sort()
print(f'N-00 seed {A.seed} {A.weapon}: {result} {t:.1f}초, 페이즈 시작 {phase_t}, 패턴 {sum(uses.values())}번 {uses}, 오버로드 {bursts}번')
print(f'  update 평균 {sum(ups) / len(ups):.2f}ms p95 {ups[int(len(ups) * 0.95)]:.2f} / '
      f'draw 평균 {sum(draws) / len(draws):.2f}ms p95 {draws[int(len(draws) * 0.95)]:.2f} / 최대 {draws[-1]:.1f}ms ({len(draws)}프레임)',
      flush=True)
ns['close_canvas']()
