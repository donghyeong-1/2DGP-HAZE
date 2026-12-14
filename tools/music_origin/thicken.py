"""아크·문지기/크래셔 곡을 두껍게 (Z1 3-4, 2026-12-14). N-00 곡과 같은 방법을 v3 곡에 덧입힌다.

v3 악보(tools/music_v3/songs.py의 ark·boss)는 그대로 두고, 그 음표를 읽어 녹음 재료 층을 겹친다:
- 킥·탐·붐 자리에 철문 북(합성 북 + 감옥 쇠문 녹음), 스네어 자리에 갑옷 깨짐, 크래시 자리에 유리 깨짐,
  모루 자리에 모루 녹음, 4마디마다 사슬, 구간 첫 박 앞에 거꾸로 돌린 폭음, 바람(아크는 탑 꼭대기).
- 섞기·크기는 N-00 곡과 같은 사슬(Layered.render_phases: 잔향 폭 1.5, 6kHz 위 +3dB, 크기 맞춤).
v3 생성기(make_music_v3.py)는 '오디오를 읽지 않는다'는 S5 규칙을 지킨다: 이 파일이 따로 굽는다.
make_music_v3.py --only ark로 다시 구우면 예전(합성만) 판으로 돌아간다.
"""
import numpy as np

import dsp
import songs
import kit as K
from origin_song import Layered
from score import seed_of

TARGET = {'ark': -14.5, 'boss': -13.6}          # v3 곡의 목표 크기 그대로
HAAS = {'boss': {'strings': 0.011, 'brass': 0.008, 'bell': 0.013}, 'ark': {'organ': 0.009, 'brass': 0.008}}
PREROLL = 0.03                                    # N-00 곡과 같이: 반복 이음매를 첫 박의 때림에서 30ms 비킨다


def _wrap(song):
    L = Layered.__new__(Layered)
    L.__dict__.update(song.__dict__)
    L.phase_gain = {n: {1: 0.0} for n in song.tracks}
    L.inst_fn, L.beds, L.haas = {}, {}, {n: 0.0 for n in song.tracks}
    L.duck_src = song.duck_from
    L._duck_times = lambda ph: [L.sec(e[0]) for e in L.events.get(L.duck_src, [])]
    return L


def _beats(s, track):
    return [e[0] for e in s.events.get(track, [])]


def thicken(name):
    s = _wrap(songs.SONGS[name]())
    one = {1: 0.0}
    for tr, ms in HAAS.get(name, {}).items():           # 가운데 몰린 화성 악기를 좌우로 (오른쪽을 몇 ms 늦게)
        if tr in s.tracks:
            s.haas[tr] = ms
    s.track2('z_drum', K.iron_drum, -10, one, rev=0.3, decay=0.5, door=0.6)
    s.track2('z_lo', K.iron_drum, -11, one, rev=0.35, pitch=48.0, decay=0.8, door=0.45)
    s.track2('z_armor', K.sample, -14, one, rev=0.35, mat='armor', hp_hz=700, jitter=80)
    s.track2('z_glass', K.sample, -17, one, rev=0.4, mat='glass', semis=-3, hp_hz=1500, jitter=0)
    s.track2('z_anvil', K.sample, -13, one, pan=0.3, rev=0.45, mat='anvil', jitter=30)
    s.track2('z_chain', K.sample, -14, one, rev=0.45, mat='chain', jitter=60, _pan_spread=0.8)
    s.track2('z_suck', K.sample, -15, one, rev=0.25, mat='blastroll', reverse=True, jitter=0)
    s.track2('z_boom', K.sample, -12, one, rev=0.5, mat='catwalk', semis=-2, jitter=0)
    for b in _beats(s, 'tom'):
        s.hit('z_drum', b, 0.85)
    for b in _beats(s, 'kick')[::2]:
        s.hit('z_lo', b, 0.7)
    for b in _beats(s, 'boom'):
        s.hit('z_boom', b, 1.0)
    for b in _beats(s, 'snare'):
        s.hit('z_armor', b, 0.8)
    for b in _beats(s, 'crash'):
        s.hit('z_glass', b, 0.9)
        s.hit('z_suck', b - 2.8 / s.beat_sec, 0.8)
    for b in _beats(s, 'anvil'):
        s.hit('z_anvil', b, 0.8)
    for bar in range(3, s.bars, 4):
        s.hit('z_chain', s.bar(bar) + 3.0, 0.8)
    if name == 'ark':
        rng = np.random.default_rng(seed_of('thicken:' + name))
        s.bed('z_wind', K.wind_bed(s.length, rng), -19, one, rev=0.05, eq=(('hp', 140),))
    x = s.render_phases({1: TARGET[name]})[1]
    return s, np.roll(x, int(PREROLL * dsp.SR), axis=1)
