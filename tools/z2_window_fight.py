"""Z2 (2026-12-14) 실제 창에서 N-00과 처음(아크가 쓰러지고 N-00이 내려옴)부터 끝(쓰러져 부서짐)까지 싸우며 소리를 적는다.

tools/n2_window_fight.py와 같은 준비(o4_shots: 임시 설정·저장, 창, open_boss)에 회피 봇(balance_sim.bot_step)을 쓰고,
진짜 SDL_mixer로 소리를 낸다. 게임처럼 실시간(60fps)으로 돌려 소리 수 제한(벽시계)·채널(32)이 실제와 같다.
밤에도 돌릴 수 있게 소리 장치는 기본 dummy(SDL_AUDIODRIVER, 믹서는 진짜로 섞고 실시간으로 소비한다. --audio로 스피커).

적는 것
- 소리: (게임 시각, 파일, 실제 볼륨 0~128) -- assets.sound가 내준 wav의 set_volume/play를 지나며.
- 그림 사건: tools/z2_timeline.HOOKS (n2_fx·origin_fx·검 출발·보스 피격·주인공 피격)와 상태 바뀜.
- 매 프레임 재생 중인 채널 수(Mix_Playing): 32에 닿으면 새 소리가 빠진다.
- 섞음: 적은 볼륨 그대로 파일을 더해 최대(dBFS)·잘린 표본·3페이즈 최대·N-00끼리 최대.

  HAZE_DISPLAY=2 python tools/z2_window_fight.py --display 2 --seed 1 --out shots/review/Z2_window.json --md shots/review/Z2_window.md
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--root', default=os.path.dirname(HERE))
ap.add_argument('--display', type=int)
ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--weapon', default='pipe')
ap.add_argument('--limit', type=float, default=300.0)
ap.add_argument('--audio', action='store_true', help='스피커로 낸다 (기본: dummy 장치)')
ap.add_argument('--fast', action='store_true', help='실시간으로 맞추지 않는다 (소리 제한 시계는 게임 시간으로)')
ap.add_argument('--out', default=os.path.join(os.path.dirname(HERE), 'shots', 'review', 'Z2_window.json'))
ap.add_argument('--md', default=os.path.join(os.path.dirname(HERE), 'shots', 'review', 'Z2_window.md'))
A = ap.parse_args()
if not A.audio:
    os.environ['SDL_AUDIODRIVER'] = 'dummy'

o4_path = os.path.join(A.root, 'tools', 'o4_shots.py')
src = open(o4_path, encoding='utf-8').read()
src = src[:src.index('\nSCENES = dict(')]
sys.argv = [o4_path] + (['--display', str(A.display)] if A.display else [])
ns = dict(__name__='o4_shots_z2', __file__=o4_path)
exec(compile(src, o4_path, 'exec'), ns)

import random  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402
from sdl2 import sdlmixer  # noqa: E402

import assets  # noqa: E402
import balance_sim  # noqa: E402
import config  # noqa: E402
import effects  # noqa: E402
import sfx_metrics as M  # noqa: E402
import z2_timeline as ZT  # noqa: E402

DT = ns['DT']
config.SOUND_ENABLED = True
config.SFX_SET = 'v6'
clock = [0.0]
plays, events, frames, busy = [], [], [], []
real_sound, real_update = assets.sound, ns['play_mode'].update


class Rec:
    """assets.sound가 내준 wav를 감싸 볼륨과 시각을 적고 진짜로 튼다."""
    def __init__(self, name, wav):
        self.name, self.wav, self.v = name, wav, None

    def set_volume(self, v):
        self.v = v
        self.wav.set_volume(v)

    def play(self, *a):
        plays.append((round(clock[0], 4), self.name, self.v))
        walls.append(assets.sfx_clock())
        self.wav.play(*a)


real_chunk, real_set = assets._play_chunk, assets._set_channel
gains, changes, walls = {}, [], []          # walls: 소리마다 소리 시계(실시간이면 벽시계) 시각. 믹서는 이 시각에 소리를 낸다                     # Z2-fix: 여유 맞추기의 채널 배율 (소리 번호 -> 시작 배율), (시각, 소리 번호, 새 배율)


def play_chunk(w, gain):
    if not isinstance(w, Rec):
        return real_chunk(w, gain)
    plays.append((round(clock[0], 4), w.name, w.v))
    walls.append(assets.sfx_clock())
    gains[len(plays) - 1] = gain
    if assets.headroom.live:
        assets.headroom.live[-1]['rec'] = len(plays) - 1
    return real_chunk(w.wav, gain)


def set_channel(e, gain):
    if 'rec' in e:
        changes.append((round(clock[0], 4), e['rec'], gain, assets.sfx_clock()))
    return real_set(e, gain)


def sound(name, sfx_set=None):
    w = real_sound(name, sfx_set) if sfx_set else real_sound(name)
    return Rec(name, w) if w is not None else None


def update():
    clock[0] += DT
    real_update()
    busy.append(sdlmixer.Mix_Playing(-1))


assets.sound = sound
assets._play_chunk, assets._set_channel = play_chunk, set_channel
ns['play_mode'].update = update
if A.fast:
    assets.sfx_clock = lambda: clock[0]
undo = ZT.install(events, lambda: clock[0])

random.seed(A.seed)
t_open = time.perf_counter()
st, p = ns['open_boss']('origin', intro=False)              # 아크가 쓰러지고 N-00이 내려오기 시작한다 (z2_descend)
for _ in range(int(3.2 / DT)):                               # 내려옴 2.6초 + 도착(포효)
    t0 = time.perf_counter()
    ns['step'](1)
    if not A.fast:
        time.sleep(max(0.0, DT - (time.perf_counter() - t0)))
b = st.boss                                                  # 아크가 거두어지고 N-00이 방의 보스가 된다
assert type(b).__name__ == 'Origin', type(b).__name__
if b.intro_left > 0:
    b.finish_intro()
b.rng = random.Random(A.seed)
if A.weapon != 'pipe':
    p.give_weapon(A.weapon)
state, phase_t, last, result = {}, {}, None, 'timeout'
fight_start = clock[0]
while clock[0] - fight_start < A.limit:
    t0 = time.perf_counter()
    p.hp = p.max_hp
    p.gauge.value = 60.0
    ns['close_cards']()
    balance_sim.bot_step(p, 'dodge', A.weapon, state)
    ns['game_framework'].frame_time = DT
    ns['play_mode'].update()
    ns['clear_canvas']()
    dn = dict(ns['play_mode'].__dict__)
    dn['update_canvas'] = lambda: None
    dn['clear_canvas'] = lambda: None
    exec(ns['_DRAW_SRC'], dn)
    __import__('pico2d').update_canvas()
    phase_t.setdefault(b.phase, round(clock[0], 1))
    key = (b.state, getattr(b, 'pattern', None) if b.state == 'ATTACK' else None, b.phase)
    if key != last:
        frames.append((round(clock[0], 4), *key))
        last = key
    if not b.alive:
        result = 'win'
        for _ in range(int(3 / DT)):
            t1 = time.perf_counter()
            ns['step'](1)
            if not A.fast:
                time.sleep(max(0.0, DT - (time.perf_counter() - t1)))
        break
    if not A.fast:
        time.sleep(max(0.0, DT - (time.perf_counter() - t0)))
wall = time.perf_counter() - t_open
for m, name, fn in undo:
    setattr(m, name, fn)
assets.sound, ns['play_mode'].update = real_sound, real_update


# ----- 섞음: 적은 볼륨 그대로 -----
def base(f):
    return re.sub(r'_v\d$', '', f)


R = 44100
end = max([t for t, _, _ in plays] + ([w + plays[0][0] - walls[0] for w in walls] if plays and not A.fast else [])) + 3.0
cache = {}
later = {}
# 실시간이면 믹서가 실제로 소리를 낸 벽시계 시각으로 섞는다 (게임 시각으로 섞으면 프레임이 밀린 곳에서 실제와 다른 겹침이 생긴다).
# 벽시계를 첫 소리의 게임 시각에 맞춰 옮긴다 (페이즈 시각과 견줄 수 있게). SDL_mixer는 새 소리와 채널 크기 바꿈을 다음 1024표본
# 묶음에서 적용하니 시작을 묶음 경계로 미뤄 섞는다. 묶음 경계의 위상은 모르므로 네 위상(0·256·512·768)을 섞어 가장 큰 것을 낸다
shift = (plays[0][0] - walls[0]) if (plays and not A.fast) else 0.0
for c in changes:
    tc = (c[3] + shift) if not A.fast else c[0]
    later.setdefault(c[1], []).append((tc, c[2]))
Q = 0 if A.fast else 1024


def mix_at(ph, probe=None):
    buf = np.zeros(int(end * R) + Q + 1)
    parts = []
    n00 = np.zeros_like(buf)

    def at(t):
        i = int(t * R)
        return ((i + ph) // Q + 1) * Q - ph if Q else i
    for k, (t, f, v) in enumerate(plays):
        if not A.fast:
            t = walls[k] + shift
        if f not in cache:
            x, rate = M.read_wav(assets.sfx_path(f, 'v6'))
            cache[f] = np.asarray(x, float) if rate == R else None
        x = cache[f]
        if x is None:
            continue
        i = at(t)
        y = x[:len(buf) - i] * (v or 0) / 128.0 * gains.get(k, 1.0)
        for tc, g in later.get(k, ()):                         # 뒤에 채널을 줄인 때부터 (배율은 처음 크기에 대한 값)
            j = max(0, at(tc) - i)
            y[j:] = x[j:len(buf) - i] * (v or 0) / 128.0 * g
        buf[i:i + len(y)] += y
        if probe is not None and i <= probe < i + len(y) and abs(y[probe - i]) > 0.02:
            parts.append((k, f, round(t, 4), round(float(y[probe - i]), 3), round(gains.get(k, 1.0), 3)))
        if base(f).startswith(('origin_', 'n1_', 'n2_', 'z2_')):
            n00[i:i + len(y)] += y
    return (buf, n00, ph) if probe is None else parts


buf, n00, worst_ph = max((mix_at(ph) for ph in ((0, 256, 512, 768) if Q else (0,))), key=lambda b: float(np.abs(b[0]).max()))
peak_i = int(np.argmax(np.abs(buf)))
peak_parts = mix_at(worst_ph, peak_i)                          # 가장 큰 표본에 무엇이 얼마씩 더해졌나 (번호, 파일, 시각, 값, 시작 배율)

def db(a):
    return round(20 * np.log10(max(float(np.abs(a).max()), 1e-9)), 2)


p3 = phase_t.get(3)
_m = np.diff(np.concatenate(([0], (np.abs(buf) > 1.0).astype(np.int8), [0])))
longest_ms = round(float((np.flatnonzero(_m == -1) - np.flatnonzero(_m == 1)).max()) / R * 1000, 3) if (_m != 0).any() else 0.0
mixrep = dict(peak_t=round(peak_i / R, 4), peak_parts=peak_parts, peak_db=db(buf), clipped=int((np.abs(buf) > 1.0).sum()), longest_clip_ms=longest_ms, n00_peak_db=db(n00),
              p3_peak_db=db(buf[int(p3 * R):]) if p3 else None, p3_n00_peak_db=db(n00[int(p3 * R):]) if p3 else None)
busy_a = np.array(busy)
run = dict(seed=A.seed, weapon=A.weapon, result=result, time=round(clock[0], 1), wall=round(wall, 1), phase_t=phase_t,
           plays=[(t, f) for t, f, _ in plays], volumes=plays, channel_gains=gains, channel_changes=changes, walls=[round(w - walls[0], 4) for w in walls], frames=frames, events=events, skips={},
           channels=dict(max=int(busy_a.max()), full_frames=int((busy_a >= 32).sum()), p95=int(np.percentile(busy_a, 95))),
           mix=mixrep, descend=[t for t, f, _ in plays if f == 'z2_descend'], audio='speaker' if A.audio else 'dummy',
           realtime=not A.fast)
os.makedirs(os.path.dirname(A.out), exist_ok=True)
with open(A.out, 'w', encoding='utf-8') as fh:
    json.dump(dict(runs=[run]), fh, ensure_ascii=False)
ZT.write_md([run], A.md, f'Z2 실제 창 봇 대결 (시드 {A.seed}, {A.weapon}, 소리 장치 {run["audio"]}, 실시간 {run["realtime"]})')
with open(A.md, 'a', encoding='utf-8', newline='\n') as fh:
    fh.write(f"\n## 실제 창 숫자\n\n- 결과 {result}, 게임 {run['time']}초(벽시계 {run['wall']}초), 페이즈 시작 {phase_t}\n"
             f"- 소리 {len(plays)}번 (N-00 {sum(1 for _, f, _ in plays if base(f).startswith(('origin_', 'n1_', 'n2_', 'z2_')))}번), "
             f"내려옴 소리 {run['descend']}\n"
             f"- 재생 중 채널: 최대 {run['channels']['max']} / 32, 95% {run['channels']['p95']}, 32에 닿은 프레임 {run['channels']['full_frames']}\n"
             f"- 섞음(적은 볼륨 그대로, 배경음악 뺌): 전체 최대 {mixrep['peak_db']:+.2f}dBFS, 잘린 표본 {mixrep['clipped']}, "
             f"N-00끼리 최대 {mixrep['n00_peak_db']:+.2f}, 3페이즈 전체 최대 {mixrep['p3_peak_db']}, 3페이즈 N-00끼리 최대 {mixrep['p3_n00_peak_db']}\n")
print(f"N-00 실제 창 시드 {A.seed}: {result} 게임 {run['time']}초 (벽 {run['wall']}초), 페이즈 {phase_t}, 소리 {len(plays)}번, "
      f"채널 최대 {run['channels']['max']} (32에 닿음 {run['channels']['full_frames']}프레임), 섞음 {mixrep}", flush=True)
ns['close_canvas']()
