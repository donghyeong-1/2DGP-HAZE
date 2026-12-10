"""N2-fix 5 (2026-12-11) N2 연출의 프레임 시간을 제대로: 같은 프로세스에서 origin.BLADE_FX를 켜고 끄며 같은 장면을 번갈아(A-B-A-B) 잰다.

n1_perf.py와 같은 준비(o4_shots.py의 임시 설정·저장, 실제 창, play_mode.update + 그리기 순서 + 화면 한 점 읽기로 GPU를 기다림)를 쓰고,
장면마다 켬·끔을 번갈아 각 --reps번 돌린다. 한 번 돌 때마다 그 판의 평균·p95(update+draw, ms)를 내고, 켬·끔 각각 다섯 판의
중앙값을 비교한다. 다른 무거운 일(테스트 등)이 돌지 않을 때 잰다.

  HAZE_DISPLAY=2 python tools/n2fix_perf.py [--reps 5] [--scenes greatblade volley qi]
장면: greatblade = 3페이즈 대검 / volley = 3페이즈 관통 / qi = 3페이즈 검기(두 번 내려침)
"""
import argparse
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--reps', type=int, default=5)
ap.add_argument('--scenes', nargs='*', default=['greatblade', 'volley', 'qi'])
ap.add_argument('--display', type=int)
A = ap.parse_args()

ROOT = os.path.dirname(HERE)
o4_path = os.path.join(ROOT, 'tools', 'o4_shots.py')
src = open(o4_path, encoding='utf-8').read()
src = src[:src.index('\nSCENES = dict(')]                  # 장면 실행·창 닫기 앞까지만 (준비와 함수들)
sys.argv = [o4_path] + (['--display', str(A.display)] if A.display else [])
ns = dict(__name__='o4_shots_n2fix', __file__=o4_path)
exec(compile(src, o4_path, 'exec'), ns)

import time  # noqa: E402
import ctypes  # noqa: E402
import random  # noqa: E402

origin = __import__('origin')
n2_fx = __import__('n2_fx')
config = __import__('config')
DT = ns['DT']
px = (ctypes.c_ubyte * 4)()


def run_once(scene, fx_on):
    """장면 하나를 처음부터 한 번: 프레임마다 update+draw ms 목록."""
    origin.BLADE_FX = fx_on
    random.seed(5)
    if hasattr(n2_fx, 'RNG'):
        n2_fx.RNG.seed(5)
    st, p, b = ns['_origin_fight'](3)
    if scene == 'qi':
        b.x = p.x - 420                                    # 같은 바닥 (검기는 바닥을 탄다)
        b.alt = origin.floor_at(st.room, b.x, p.y + 4)
        b.y = b.alt + config.ORIGIN['hover']
    ns['step'](30)
    b.cooldown = 99.0
    b.start_pattern(scene)
    out = []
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
        out.append((t1 - t0 + t3 - t2) * 1000)
        if b.state != 'ATTACK':
            break
    return out


def p95(xs):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(len(xs) * 0.95))]


print('코드:', ROOT, '되풀이', A.reps)
old = origin.BLADE_FX
for scene in A.scenes:
    run_once(scene, True)                                  # 데우기 (시트를 처음 읽는 시간은 빼고)
    run_once(scene, False)
    res = {True: [], False: []}
    for rep in range(A.reps):
        for fx_on in ((True, False) if rep % 2 == 0 else (False, True)):   # A-B-A-B (켬·끔 순서도 번갈아)
            fr = run_once(scene, fx_on)
            res[fx_on].append((statistics.mean(fr), p95(fr), max(fr), len(fr)))
    line = []
    for fx_on, word in ((True, '켬'), (False, '끔')):
        r = res[fx_on]
        line.append(f"{word} 평균 {statistics.median(x[0] for x in r):5.2f} p95 {statistics.median(x[1] for x in r):5.2f} "
                    f"최대 {statistics.median(x[2] for x in r):5.1f}ms ({r[0][3]}프레임)")
    d95 = statistics.median(x[1] for x in res[True]) - statistics.median(x[1] for x in res[False])
    dmean = statistics.median(x[0] for x in res[True]) - statistics.median(x[0] for x in res[False])
    print(f"{scene:<11} " + ' / '.join(line) + f" / 차 평균 {dmean:+.2f} p95 {d95:+.2f}ms", flush=True)
    print('   p95 판마다 켬:', ' '.join(f'{x[1]:.2f}' for x in res[True]), '/ 끔:', ' '.join(f'{x[1]:.2f}' for x in res[False]), flush=True)
origin.BLADE_FX = old
ns['close_canvas']()
