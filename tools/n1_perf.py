"""N1 (2026-12-11) N-00 무거운 순간의 프레임 시간 (실제 창, play_mode.update + play_mode.draw). o4_shots.py perf(검 비만)를 넓힌 것.

o4_shots.py의 준비(임시 설정·저장, 창, _origin_fight, 그리기 순서)를 그대로 가져와 패턴마다 4번 되풀이하며
update·draw 시간(ms)의 평균과 p95를 잰다. --root로 다른 작업 폴더(고치기 전 코드)를 잴 수 있다.

  HAZE_DISPLAY=2 python tools/n1_perf.py
  HAZE_DISPLAY=2 python tools/n1_perf.py --root <고치기 전 작업 폴더>
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--root', default=os.path.dirname(HERE))
ap.add_argument('--patterns', nargs='*', default=['rain', 'volley', 'fan', 'greatblade', 'meteor', 'burst', 'qi'])
ap.add_argument('--display', type=int)
A = ap.parse_args()

o4_path = os.path.join(A.root, 'tools', 'o4_shots.py')
src = open(o4_path, encoding='utf-8').read()
src = src[:src.index('\nSCENES = dict(')]                  # 장면 실행·창 닫기 앞까지만 (준비와 함수들)
sys.argv = [o4_path] + (['--display', str(A.display)] if A.display else [])
ns = dict(__name__='o4_shots_n1', __file__=o4_path)
exec(compile(src, o4_path, 'exec'), ns)

import time  # noqa: E402
import ctypes  # noqa: E402
import random  # noqa: E402

origin = __import__('origin')
DT = ns['DT']
px = (ctypes.c_ubyte * 4)()
print('코드:', A.root)
for pattern in A.patterns:
    if pattern not in origin.PATTERNS:
        print(f'{pattern:<11} (이 코드에 없음)')
        continue
    random.seed(5)
    phase = 3 if pattern in ('greatblade', 'meteor') else 2 if pattern == 'qi' else 1
    st, p, b = ns['_origin_fight'](phase)
    if pattern == 'qi':
        b.x = p.x - 420                                    # 같은 바닥 (검기는 바닥을 탄다)
        b.alt = origin.floor_at(st.room, b.x, p.y + 4)
        b.y = b.alt + __import__('config').ORIGIN['hover']
    ns['step'](30)
    ups, draws = [], []
    for rep in range(4):
        b.cooldown = 99.0
        if pattern == 'burst':
            b.self_gauge = 100.0
        b.start_pattern(pattern)
        for _ in range(int(5 / DT)):
            p.hp = p.max_hp
            ns['close_cards']()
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
            ups.append((t1 - t0) * 1000)
            draws.append((t3 - t2) * 1000)
            if b.state != 'ATTACK' and b.state != 'KNEEL':
                break
        if b.state == 'KNEEL':
            b.to_CHASE() if hasattr(b, 'to_CHASE') else None
    ups.sort()
    draws.sort()
    tot = sorted(u + d for u, d in zip(ups, draws))
    print(f'{pattern:<11} update 평균 {sum(ups) / len(ups):5.2f}ms p95 {ups[int(len(ups) * 0.95)]:5.2f} / '
          f'draw 평균 {sum(draws) / len(draws):5.2f}ms p95 {draws[int(len(draws) * 0.95)]:5.2f} / '
          f'합 최대 {tot[-1]:5.1f}ms ({len(ups)}프레임)', flush=True)
ns['close_canvas']()
