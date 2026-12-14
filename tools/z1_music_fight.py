"""Z1 (2026-12-14) 실제 창에서 N-00과 처음부터 끝까지 싸우며 배경음악이 넘어가는 때를 적는다.

아크를 쓰러뜨린 자리에서 N-00이 내려오고(정적) -> 등장씬 대사(정적, 줄마다 넘김) -> 이름 띠(origin_p1, 도입부터) ->
2페이즈(origin_p2, 같은 자리에서) -> 3페이즈(origin_p3) -> 쓰러짐(origin_end, 한 번만).
회피 봇(balance_sim.bot_step)이 싸우고 주인공 HP·게이지는 붙잡아 둔다(n2_window_fight.py와 같은 방법).
실제 시간에 맞춰 돈다(곡 위치가 게임 시간과 맞게). 소리는 실제로 재생하되 크기 단계를 0으로 둔다(밤에 스피커가 울리지 않게,
SDL_mixer의 재생 위치는 그대로 흐른다). 사용자 설정·저장 파일은 건드리지 않는다(o4_shots의 임시 폴더).

  python tools/z1_music_fight.py --display 2 --seed 1
결과: 곡이 바뀐 때(게임 시간, 실제 시간), 바뀌기 직전 곡의 위치와 새 곡이 시작한 위치, 음악 낮추기 배율이 1보다 작았던 때.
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
ap.add_argument('--limit', type=float, default=400.0)
ap.add_argument('--loud', action='store_true', help='소리를 실제 크기로 (기본은 0단계)')
A = ap.parse_args()

o4_path = os.path.join(A.root, 'tools', 'o4_shots.py')
src = open(o4_path, encoding='utf-8').read()
src = src[:src.index('\nSCENES = dict(')]
sys.argv = [o4_path] + (['--display', str(A.display)] if A.display else [])
ns = dict(__name__='o4_shots_z1', __file__=o4_path)
exec(compile(src, o4_path, 'exec'), ns)

import random  # noqa: E402
import time  # noqa: E402

import sdl2.sdlmixer as mix  # noqa: E402

import assets  # noqa: E402
import balance_sim  # noqa: E402
import boss_intro  # noqa: E402
import config  # noqa: E402
import effects  # noqa: E402
import options  # noqa: E402

DT = ns['DT']
play_mode = ns['play_mode']
config.SOUND_ENABLED = True
if not A.loud:
    options.music_level = 0
    options.sfx_level = 0
random.seed(A.seed)
wall0 = time.perf_counter()
log = []


def pos(name):
    m = assets._music.get(name)
    if m is None:
        return None
    try:
        return float(mix.Mix_GetMusicPosition(m.music))
    except Exception:
        return None


def frame(bot=True):
    p = play_mode.player
    p.hp = p.max_hp
    p.gauge.value = 60.0
    if bot and not boss_intro.freezing:
        balance_sim.bot_step(p, 'dodge', A.weapon, state)
    ns['game_framework'].frame_time = DT
    before, bpos = assets.current_music, pos(assets.current_music)
    t_start = time.perf_counter()
    play_mode.update()
    ns['clear_canvas']()
    dn = dict(play_mode.__dict__)
    dn['update_canvas'] = lambda: None
    dn['clear_canvas'] = lambda: None
    exec(ns['_DRAW_SRC'], dn)
    __import__('pico2d').update_canvas()
    if assets.current_music != before:
        log.append(dict(t=game_t[0], wall=time.perf_counter() - wall0, old=before, old_pos=bpos,
                        new=assets.current_music, new_pos=pos(assets.current_music),
                        phase=getattr(play_mode.stage.boss, 'phase', None)))
        e = log[-1]
        it_ = boss_intro._active[0]
        e['intro'] = (getattr(it_, 'step', '-'), it_ is not None and it_.stage is play_mode.stage, it_ is not None and it_.pending(),
                      getattr(play_mode.stage.boss, 'kind', None))
        print(f"  {e['wall']:6.1f}s(실제) {e['t']:6.1f}s(게임)  {e['old']} @{e['old_pos']} -> {e['new']} @{e['new_pos']}  "
              f"(N-00 페이즈 {e['phase']}, 등장씬 {e['intro']})", flush=True)
    w = time.perf_counter() - wall0
    if assets.current_music is not None and (not samples or w - samples[-1][0] >= 0.5):
        q = pos(assets.current_music)
        if q is not None:
            samples.append((w, assets.current_music, q))
    g = assets.music_gain()
    if g < 0.99 and (not dips or time.perf_counter() - wall0 - dips[-1][0] > 0.3):
        dips.append((time.perf_counter() - wall0, round(g, 2), getattr(play_mode.stage.boss, 'state', None)))
    if effects.hit_stop_left <= 0:
        game_t[0] += DT
    left = DT - (time.perf_counter() - t_start)
    if left > 0:
        time.sleep(left)


state = {}
dips = []
samples = []          # (실제 시각, 곡, SDL이 말하는 재생 위치) 0.5초마다
game_t = [0.0]
assets.play_music('ark')                                  # 아크와 싸우던 곡에서 시작
st, p = ns['open_boss']('origin', intro=True)
print('아크를 쓰러뜨림 (N-00이 내려온다)', flush=True)
it = ns['_intro_obj']()
b = None
for i in range(int(30 / DT)):                             # 내려옴 -> 대사(한 줄씩 넘김) -> 이름 띠 -> 끝
    frame(bot=False)
    if b is None and getattr(play_mode.stage.boss, 'kind', '') == 'origin':
        b = play_mode.stage.boss
        b.rng = random.Random(A.seed)
    it = ns['_intro_obj']() or it
    if it is not None and it.step == 'lines' and it.age >= boss_intro.ADVANCE_GUARD and it.line_t > 1.2:
        it.advance()
    if it is not None and it.step is None and not boss_intro.freezing and i > 60 and b is not None and b.intro_left <= 0:
        break
print('등장씬 끝, 싸움 시작', flush=True)
result = 'timeout'
while game_t[0] < A.limit:
    frame()
    if not b.alive:
        result = 'win'
        for _ in range(int(14 / DT)):                     # 쓰러진 뒤 (끝 곡이 흐르는 동안)
            r = getattr(b, 'relic', None)
            if r is not None and getattr(r, 'pending', False) and hasattr(r, 'choose'):
                pass
            frame(bot=False)
        break
print(f'N-00 seed {A.seed}: {result}, 게임 시간 {game_t[0]:.1f}초, 실제 {time.perf_counter() - wall0:.1f}초, 창이 꺼지지 않았다')
print('음악 낮추기(실제 시각, 배율, 보스 상태):', dips[:40])
# 곡마다 (위치 - 실제 시각)의 가운데값 = 그 곡이 '실제 시각 0에 있었을 위치'. 같은 무리의 다음 판과 이 값이 같으면 같은 자리에서 이어진 것
import statistics  # noqa: E402
segs = []
for w, name, q in samples:
    if not segs or segs[-1][0] != name:
        segs.append((name, []))
    segs[-1][1].append(q - w)
L = 97.5
for (a_, xa), (b_, xb) in zip(segs, segs[1:]):
    if a_.startswith('origin_p') and b_.startswith('origin_p'):
        ua = [v % L for v in xa]
        ub = [v % L for v in xb]
        print(f'이음: {a_} -> {b_}: 위치-시각 가운데값 {statistics.median(ua):.3f} -> {statistics.median(ub):.3f} '
              f'(차 {((statistics.median(ub) - statistics.median(ua) + L / 2) % L - L / 2) * 1000:+.0f}ms, 표본 {len(xa)}·{len(xb)})')
ns['close_canvas']()
