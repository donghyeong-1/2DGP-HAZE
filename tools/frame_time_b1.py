"""B1 (2026-12-11) 원형의 검 새 기술의 프레임 시간을 실제 창에서 잰다 (연습장, 적 여럿, 가장 무거운 순간).

한 프레임 = update + play_mode.draw + 화면에 내보내기(SDL_RenderPresent). 60fps면 16.7ms 안이어야 한다.
장면마다 두 번 잰다: first(그 판에서 처음 쓸 때: 글자·실루엣 등 첫 읽기가 낀다), again(두 번째부터).
장면: 궁극기(적 8), 강화 2단계 폭풍(적 8), 강화 1단계(적 8), 공중 검 쏘기 연타(적 8).
사용: HAZE_DISPLAY=2 python tools/frame_time_b1.py --display 2 [--out shots/review/B1_frame_time.json]
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))

import frame_check as fc  # noqa: E402
import shoot_b1 as sb  # noqa: E402

XS = (180, 300, 420, 540, -200, -340, 660, 780)


def _scene(kind):
    def prep(st, p):
        sb.foes(p, st, XS)
        fc.aim(p, 400)
        if kind == 'ult':
            return {0: sb.chain(fc.ult_ready, fc.press), 1: fc.release}
        if kind in ('enh1', 'enh2'):
            return {0: sb.chain(sb.enh(int(kind[-1])), fc.press), 1: fc.release}
        acts = {}
        for k in range(4):                                      # 공중 검 쏘기 넷 (쿨다운마다)
            acts[32 * k] = sb.chain(sb.air(160), sb.aim(300, 60), fc.press)
            acts[32 * k + 1] = fc.release
        return acts
    return prep


def measure(kind, seconds):
    import game_framework
    import play_mode
    import pico2d.pico2d as p2
    from sdl2 import SDL_RenderPresent
    st, p = sb.practice_play()
    r = fc.Runner()
    r.run(0.4)
    acts = _scene(kind)(st, p)
    times = []
    for i in range(int(seconds * 60)):
        t0 = time.perf_counter()
        act = acts.get(i)
        if act:
            act(play_mode.player)
        game_framework.frame_time = fc.DT
        play_mode.update()
        play_mode.draw()
        SDL_RenderPresent(p2.renderer)
        times.append((time.perf_counter() - t0) * 1000.0)
    times.sort()
    return dict(frames=len(times), avg=round(sum(times) / len(times), 2), p95=round(times[int(len(times) * 0.95)], 2),
                max=round(times[-1], 2), over_16_7=sum(1 for t in times if t > 1000 / 60))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--display', type=int, default=None)
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review', 'B1_frame_time.json'))
    a = ap.parse_args()
    import shoot_w2 as sw
    win = sw.Window(a.display)
    import assets
    assets.preload(sounds=False)                                # 실제 게임처럼 시작할 때 그림을 읽어 둔다 (main.py)
    out = {}
    try:
        for kind, sec in (('ult', 2.0), ('enh2', 1.2), ('enh1', 0.8), ('air', 2.2)):
            out[kind] = dict(first=measure(kind, sec), again=measure(kind, sec))   # 처음 쓸 때(그림·글자 첫 읽기 포함)와 두 번째
            print(kind, out[kind])
    finally:
        win.close()
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('저장', os.path.relpath(a.out, ROOT))


if __name__ == '__main__':
    main()
