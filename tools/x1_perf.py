"""X1 (2026-12-15) 보스 페이즈 전환(실루엣 컷인 앞뒤)의 프레임 시간을 실제 창에서 잰다.

사용자 (12/15) "보스 전 중간에 나오는 씬이 나올때 매끄럽지 못하며, 나오기 직전에 렉도 발생함".
- 보스 하나에 프로세스 하나: 게임을 켠 뒤 **처음 만나는** 전환(캐시 없음)을 잰다. main.py처럼 assets.preload()를 먼저 하고
  소리를 켠다(음량 0: 파일은 읽지만 들리지 않는다). 설정·저장은 임시 폴더(o4_shots.py 준비).
- 보스방에 들어가 등장씬을 Enter로 넘긴 뒤 1초 싸우고, 체력을 전환 문턱 밑으로 내려 전환을 일으킨다.
  전환이 시작된 프레임(0) 1초 앞부터 컷인이 끝나고 1초 뒤까지, 한 프레임 = play_mode.update + 그리기 + 화면 한 점 읽기(GPU 대기).
- 처음 읽는 것(그림·실루엣·글꼴·효과음·음악·PIL 열기)을 프레임마다 이름과 ms로 적는다: 튀는 프레임의 원인.

  HAZE_DISPLAY=2 python tools/x1_perf.py crasher            # 한 보스 (gatekeeper crasher ark origin origin3)
  HAZE_DISPLAY=2 python tools/x1_perf.py all                # 넷 + N-00 3페이즈, 각각 새 프로세스
  --json 결과.json   프레임 목록을 파일로
  --shots N          전환 0.3초 앞부터 N프레임마다 한 장 찍어 shots/review/X1_strip_<tag>_<boss>.png (원래 크기 1/2)
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ap = argparse.ArgumentParser()
ap.add_argument('boss')
ap.add_argument('--display', type=int)
ap.add_argument('--json')
ap.add_argument('--shots', type=int, default=0)
ap.add_argument('--tag', default='now')
ap.add_argument('--no-sound', action='store_true')
ap.add_argument('--profile', action='store_true', help='컷인이 시작되는 프레임을 cProfile로 (상위 25)')
ap.add_argument('--skip', action='store_true', help='등장씬을 1.2초 뒤부터 Enter로 넘긴다 (기본: 끝까지 본다)')
A = ap.parse_args()

if A.boss == 'all':
    rows = []
    for b in ('gatekeeper', 'crasher', 'ark', 'origin', 'origin3'):
        out = os.path.join(os.environ.get('TEMP', '.'), f'x1_perf_{b}.json')
        cmd = [sys.executable, __file__, b, '--json', out, '--tag', A.tag] + (['--display', str(A.display)] if A.display else [])
        cmd += ['--shots', str(A.shots)] if A.shots else []
        cmd += ['--no-sound'] if A.no_sound else []
        cmd += ['--skip'] if A.skip else []
        subprocess.run(cmd, check=False)
        if os.path.exists(out):
            rows.append(json.load(open(out, encoding='utf-8')))
    print('\n보스        앞1초 최대  전환 프레임  컷인 중 최대  뒤1초 최대  16.7ms 넘은 수  가장 큰 프레임(위치)  등장씬 최대  쓰러짐 최대')
    for r in rows:
        print(f"{r['boss']:<11} {r['pre_max']:8.1f}  {r['trig']:9.1f}  {r['cut_max']:10.1f}  {r['post_max']:9.1f}  {r['over']:8d}"
              f"       {r['worst']:.1f}ms @ {r['worst_at']}   {r['intro_max']:.1f}   {r.get('death_max', 0):.1f}")
    sys.exit(0)

o4_path = os.path.join(ROOT, 'tools', 'o4_shots.py')
src = open(o4_path, encoding='utf-8').read()
src = src[:src.index('\n# ----- 1. 등장 대사')]
sys.argv = [o4_path] + (['--display', str(A.display)] if A.display else [])
ns = dict(__name__='o4_shots_x1perf', __file__=o4_path)
exec(compile(src, o4_path, 'exec'), ns)

import ctypes  # noqa: E402
import time  # noqa: E402

assets = __import__('assets')
boss_intro = __import__('boss_intro')
config = __import__('config')
cut_in = __import__('cut_in')
effects = __import__('effects')
game_framework = __import__('game_framework')
game_world = __import__('game_world')
options = __import__('options')
play_mode = __import__('play_mode')
DT = ns['DT']
px = (ctypes.c_ubyte * 4)()

# ----- 처음 읽기 기록 -----
loads = []          # 이 프레임에 처음 읽은 것 [(이름, ms)]


def _wrap(mod, name, label, key=None):
    fn = getattr(mod, name)

    def inner(*a, **k):
        t0 = time.perf_counter()
        r = fn(*a, **k)
        ms = (time.perf_counter() - t0) * 1000
        if ms > 0.3:
            loads.append((f'{label}:{(key(a) if key else (a[0] if a else ""))}', round(ms, 1)))
        return r
    setattr(mod, name, inner)


import pico2d  # noqa: E402
import pico2d.pico2d as p2  # noqa: E402
from PIL import Image as _PIL  # noqa: E402

for m in (pico2d, p2):
    _wrap(m, 'load_image', 'load_image', key=lambda a: os.path.basename(str(a[0])))
    _wrap(m, 'load_font', 'load_font', key=lambda a: f'{os.path.basename(str(a[0]))}@{a[1] if len(a) > 1 else ""}')
    _wrap(m, 'load_wav', 'load_wav', key=lambda a: os.path.basename(str(a[0])))
    _wrap(m, 'load_music', 'load_music', key=lambda a: os.path.basename(str(a[0])))
_wrap(_PIL, 'open', 'PIL.open', key=lambda a: os.path.basename(str(a[0])))
import sdl2.sdlmixer as _mix  # noqa: E402
_wrap(_mix, 'Mix_FadeInMusicPos', 'Mix_FadeInMusicPos', key=lambda a: f'pos {a[3]:.1f}')
_wrap(_mix, 'Mix_HaltMusic', 'Mix_HaltMusic', key=lambda a: '')

# main.py와 같이: 소리 켜기 + 미리 읽기 (음량 0)
config.SOUND_ENABLED = not A.no_sound
options.music_level = 0
options.sfx_level = 0
t0 = time.perf_counter()
assets.preload()
print(f'preload {1000 * (time.perf_counter() - t0):.0f}ms')
loads.clear()

kind = 'origin' if A.boss == 'origin3' else A.boss


def frame():
    """한 프레임: update + draw + GPU 대기. (ms, 이 프레임의 처음 읽기)"""
    loads.clear()
    p = play_mode.player
    p.hp = p.max_hp
    game_framework.frame_time = DT
    t0 = time.perf_counter()
    play_mode.update()
    t1 = time.perf_counter()
    ns['clear_canvas']()
    t2 = time.perf_counter()
    dn = dict(play_mode.__dict__)
    dn['update_canvas'] = lambda: None
    dn['clear_canvas'] = lambda: None
    exec(ns['_DRAW_SRC'] if '_DRAW_SRC' in ns else DRAW_SRC, dn)
    ns['SDL_RenderReadPixels'](ns['p2'].renderer, ns['SDL_Rect'](0, 0, 1, 1), ns['SDL_PIXELFORMAT_RGBA32'], px, 4)
    t3 = time.perf_counter()
    if SHOT[0] is not None:
        SHOT[0].append(ns['_read']().resize((480, 270), Image.NEAREST))
    return (t1 - t0 + t3 - t2) * 1000, list(loads), (t1 - t0) * 1000


SHOT = [None]           # --shots: 프레임마다 화면을 모은다 (시간 재기와 따로 돌린다)
from PIL import Image, ImageDraw  # noqa: E402


import inspect  # noqa: E402
DRAW_SRC = inspect.getsource(play_mode.draw) + '\ndraw()'

# 보스방 (등장씬을 그대로 돌리며 넘긴다: 미리 읽기가 등장씬에 있으면 여기서 일어난다)
boss_intro.reset_all()
def open_walk(kind):
    """앞 방에 1초 서 있다가(이웃 방 구운 그림을 읽는 시간) 보스방에 들어간다. N-00이면 아크를 넘기고 쓰러뜨린다."""
    import stage as stage_mod
    config.BOSS_INTRO = True
    effects.reset()
    game_framework.stack[:] = [play_mode]
    play_mode.hide_cursor = lambda: None
    play_mode.enter()
    play_mode._go_stage(ns['STAGE_OF'][kind])
    st = play_mode.stage
    bc = stage_mod.boss_room(st)
    before = st.neighbour(bc, 'L')
    st.cleared.add(before)
    st.enter_room(before, None)
    ns['close_cards']()
    ns['quiet_start'](play_mode)
    for _ in range(60):
        frame()
    st.enter_room(bc, 'L')
    p = play_mode.player
    p.no_death = True
    if kind == 'origin':
        boss_intro.seen.add('ark')
        it = ns['_intro_obj']()
        for i in range(int(20 / DT)):
            frame()
            if it is not None and it.step is not None and it.age >= boss_intro.ADVANCE_GUARD:
                it.advance()
            if (it is None or it.step in (None, 'out')) and i > 30:
                break
        ns['close_cards']()
        for _ in range(int(4 / DT)):                  # 아크와 4초 싸운다 (아크 그림·빛을 읽는 동안)
            frame()
        st.boss.take_damage(10 ** 6, from_x=p.x)
    return st, p


st, p = open_walk(kind)
p.no_death = True
it = ns['_intro_obj']()
intro_frames = []
for i in range(int(40 / DT)):                # 보스가 나타나고(N-00은 내려오고) 등장씬이 끝날 때까지
    ms, ld, _ = frame()
    intro_frames.append((ms, ld + [('step', f'{it.step if it is not None else None}')]))
    b = st.boss
    if A.skip and it is not None and it.step is not None and it.age >= 1.2:
        it.advance()
    if (b is not None and b.kind == kind and getattr(b, 'intro_left', 0) <= 0 and it is not None
            and it.boss is b and it.step is None):
        break
ns['close_cards']()
b = st.boss
p.x = b.x - 320 if b.x > 600 else b.x + 320    # 보스가 화면 안에 들게 (전환을 주인공 가까이에서)
p.y = b.y if kind != 'origin' else getattr(b, 'alt', p.y)
__import__('camera').snap(p, st.room)
for _ in range(60):                     # 1초 싸움 (앞 1초 기준)
    frame()
if A.shots:
    SHOT[0] = []
pre = [frame() for _ in range(60)]

# 전환을 일으킨다
if kind == 'gatekeeper' or kind == 'crasher':
    b.hp = int(b.max_hp / 2) - 1
elif kind == 'ark':
    b.hp = int(b.max_hp * config.ARK_PHASES[0]) - 1
else:
    a_, b_ = config.ORIGIN['phases']
    if A.boss == 'origin3':
        b.phase = 2
        b.command_done = True
        b.commanding = False
        b.hp = int(b.max_hp * b_) - 1
    else:
        b.hp = int(b.max_hp * a_) - 1
    b.to_CHASE() if b.state != 'CHASE' else None
    b.state_time = 0.0
frames = []
trig_i = None
cut_end = None
shot_from = None
shots, shot_labels = [], []
for i in range(int(6 / DT)):
    before = cut_in.running()
    if A.profile:
        import cProfile
        import pstats
        prof = cProfile.Profile()
        prof.enable()
    ms, ld, up = frame()
    if A.profile:
        prof.disable()
        if not before and cut_in.running():
            pstats.Stats(prof).sort_stats('tottime').print_stats(15)
    frames.append((ms, ld, cut_in.running(), up))
    if trig_i is None and (cut_in.running() or getattr(b, 'state', '') == 'SHIFT'):
        trig_i = i
    if trig_i is not None and cut_end is None and before and not cut_in.running():
        cut_end = i
    if cut_end is not None and i >= cut_end + 60:
        break
assert trig_i is not None, '전환이 일어나지 않았다'
SHOT_KEEP = SHOT[0]
SHOT[0] = None
death = []                                   # X1 3: 보스가 쓰러지는 순간부터 3초
b.take_damage(10 ** 6, from_x=p.x)
for _ in range(int(3 / DT)):
    death.append(frame())
cut_frames = [f for f in frames if f[2]]
post = frames[(cut_end or len(frames)) :]
allf = [(f'-{60 - j}', f[0], f[1] + [('update', round(f[2], 1))]) for j, f in enumerate(pre)] + \
       [(f'{j - trig_i:+d}' + ('C' if f[2] else ''), f[0], f[1] + [('update', round(f[3], 1))]) for j, f in enumerate(frames)]
worst = max(allf, key=lambda r: r[1])
print(f'== {A.boss}: 전환 시작 프레임 {trig_i}, 컷인 {len(cut_frames)}프레임, 끝 {cut_end}')
print(f'등장씬 최대 {max(f[0] for f in intro_frames):.1f}ms (프레임 {len(intro_frames)}), 남은 미리 읽기 {assets.warm_left() if hasattr(assets, "warm_left") else "-"}')
for lab, ms, ld in allf:
    if ms > 25 or len(ld) > 1:
        print(f'  {lab:>6} {ms:6.1f}ms  ' + ', '.join(f'{n} {t}' for n, t in ld))
for k, (ms, ld) in enumerate(intro_frames):
    if ms > 30:
        print('  intro', k, f'{ms:6.1f}ms', ', '.join(f'{n} {t}' for n, t in ld))
dmax = max(death, key=lambda f: f[0])
print(f'쓰러짐 3초 최대 {dmax[0]:.1f}ms, 16.7ms 넘은 수 {sum(1 for f in death if f[0] > 16.7)}')
for k, f in enumerate(death):
    if f[0] > 25:
        print('  death', k, f'{f[0]:6.1f}ms', ', '.join(f'{n} {t}' for n, t in f[1]), f'update {f[2]:.1f}')
res = dict(death_max=dmax[0], boss=A.boss, pre_max=max(f[0] for f in pre), trig=frames[trig_i][0],
           cut_max=max((f[0] for f in cut_frames), default=0.0),
           post_max=max((f[0] for f in post), default=0.0),
           over=sum(1 for r in allf if r[1] > 16.7), worst=worst[1], worst_at=worst[0],
           intro_max=max(f[0] for f in intro_frames),
           frames=[(r[0], round(r[1], 2), r[2]) for r in allf])
print(json.dumps({k: v for k, v in res.items() if k != 'frames'}, ensure_ascii=False))
if A.shots:
    imgs = SHOT_KEEP
    n_pre = len(pre)
    labs = [f'{j - n_pre}' for j in range(n_pre)] + [f'{j - trig_i:+d}' + (' C' if f[2] else '') for j, f in enumerate(frames)]
    lo = max(0, n_pre + trig_i - 18) if A.boss not in ('origin', 'origin3') else max(0, n_pre - 6)
    hi = n_pre + (cut_end if cut_end is not None else len(frames)) + 30
    pick = list(range(lo, min(hi, len(imgs)), A.shots))
    cols = 8
    rows = (len(pick) + cols - 1) // cols
    board = Image.new('RGB', (480 * cols, 270 * rows))
    d = ImageDraw.Draw(board)
    for k, idx in enumerate(pick):
        x, y = (k % cols) * 480, (k // cols) * 270
        board.paste(imgs[idx], (x, y))
        d.rectangle((x, y, x + 90, y + 14), fill=(0, 0, 0))
        d.text((x + 3, y + 2), labs[idx], fill=(255, 255, 0))
    out = os.path.join(ROOT, 'shots', 'review', f'X1_strip_{A.tag}_{A.boss}.png')
    board.save(out)
    print('저장', out, board.size)
if A.json:
    json.dump(res, open(A.json, 'w', encoding='utf-8'), ensure_ascii=False)
ns['close_canvas']()
