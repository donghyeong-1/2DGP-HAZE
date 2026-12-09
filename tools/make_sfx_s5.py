"""S5 최종 보스 '실험체 N-00 원형' 전용 효과음 (2026-12-10). 사용자: "최종보스 스킬 효과음 제작하기"
(앞선 요구: "실제 스팀 게임 수준으로 올리는 것이 목표이다. ai티가 안나도록 잘 해줘")

지금까지 N-00은 주인공·아크의 소리를 빌려 썼다(docs/opus/TASKS.md 'O3 (12/09)'의 '필요한 소리' 표). 이 도구가 N-00 전용 이름
origin_*을 만든다. 원래 계획은 E2~E4처럼 ElevenLabs 원본(tools/elevenlabs_gen.py --s5, 표 docs/elevenlabs/prompts_s5.csv)을
다듬는 것이었으나 2026-12-10 API가 quota_exceeded(10,000 중 0 남음)라 지시대로 v5의 길(코드 합성, 외부 음원·AI 생성 없음)로 만든다.

한 벌로 들리게 하는 재료 ('붉은 결정 칼날'):
- 결정 울림 glass(): 바닥 ORIGIN_HZ(1245Hz, D#6)에 유리 막대 부분음(D.GLASS) + 13/1000 어긋난 쌍둥이(맥놀이로 일렁인다).
  아크의 결정(v5 CRYSTAL_HZ 1480Hz, 맑은 한 줄)과 다른 높이·맥놀이.
- 칼날 '싱' shing(): 얇은 쇠 칼날의 높은 부분음(BLADE_HZ 3720Hz x 1, 1.47, 2.09, 2.83, 3.61) + 4~11kHz 잡음. 주인공 철파이프
  (312~470Hz 막대 '깡')·사슬(2350Hz 고리 짤랑)과 높이와 결이 다르다.
- 낮은 몸통: 82Hz 근처 사인 '쿵'(sub) + 어두운 잡음 '툭'(thud). 120Hz 아래 비율은 큰 소리도 0.75 아래(작은 스피커).
- 파편 shards(): 2.5~7.5kHz 작은 유리 핑을 흩뿌림. 깨짐 crunch(): 촘촘한 딱딱 + 밝은 잡음.
- 주인공 오버로드(사용자 원본, 낮고 넓은 폭발)와 N-00 오버로드 폭발(origin_burst)은 높은 결정 울림 다발 + 파편 비로 가른다.

마무리(v5와 같은 틀): 길이 맞춤 -> 28Hz 아래 덜기 -> 합성 잔향(작은 방/보스 방) -> 끝 줄이기 -> 목표 크기 + 최대 -1.25dBFS.
앞 무음: 누르는/닿는 순간 소리(QUICK 종류)는 1ms, 그 밖은 5ms 안(부푸는 소리도 첫 표본에 작은 '틱'을 둔다).
변주는 이름·변주로 고정한 난수('s5', 이름, 변주)와 음 높이 배율 VK. 다시 돌리면 같은 파일(결정적).

사용:
  python tools/make_sfx_s5.py              (assets/sfx_v6/origin_*.wav 굽기 + assets/sfx_v6/MANIFEST.json에 항목 더하기)
  python tools/make_sfx_s5.py --only origin_fan
  python tools/make_sfx_s5.py --out <폴더>  (다른 폴더에만 굽기, MANIFEST는 건드리지 않는다)
필요: numpy, scipy (게임 실행에는 필요 없다)
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sfx_v4 import dsp as D  # noqa: E402
from sfx_v4 import kit as K4  # noqa: E402
import sfx_metrics as M  # noqa: E402
import make_sfx_v6 as G  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'assets', 'sfx_v6')
RATE = D.RATE
CEILING_DB = -1.25
SRC = 'code:tools/make_sfx_s5.py'
QUICK = G.QUICK

ORIGIN_HZ = 1245.0          # N-00 결정 울림의 바닥 (D#6)
BLADE_HZ = 3720.0           # 칼날 '싱'의 바닥
BLADE_RATIO = (1.0, 1.47, 2.09, 2.83, 3.61)
VK = (1.0, 0.94, 1.065)     # 변주마다 음 높이 배율

SOUNDS = {}                 # 이름 -> dict(fn, group, target, sec, variants, room, wet, note, event, borrowed)


def sound(name, group, target, sec, variants=1, room='hall', wet=None, event='', borrowed='', note=''):
    def deco(fn):
        assert name not in SOUNDS, name
        SOUNDS[name] = dict(fn=fn, group=group, target=target, sec=sec, variants=variants, room=room, wet=wet,
                            event=event, borrowed=borrowed, note=note, design=(fn.__doc__ or '').strip())
        return fn
    return deco


# ======================= 공통 재료 =======================
def nz(x):
    return x / (np.abs(x).max() + 1e-9)


def pad(x, sec):
    n = D.n_of(sec)
    return np.concatenate([x, np.zeros(max(0, n - len(x)))])[:n]


def glass(rng, sec, k=1.0, tau=0.22, bright=1.0, beat=0.013):
    """N-00 결정 울림: 유리 막대 부분음 + 조금 어긋난 쌍둥이(맥놀이로 일렁인다)."""
    f = ORIGIN_HZ * k
    a = D.strike(sec, f, D.GLASS, tau, rng, tau_fall=0.66, amp_fall=0.6, detune=0.004, bright=bright)
    b = D.strike(sec, f * (1 + beat), D.GLASS, tau * 0.85, rng, tau_fall=0.66, amp_fall=0.6, detune=0.004, bright=bright)
    return nz(a + 0.75 * b)


def shing(rng, sec, k=1.0, tau=0.1, air=0.5):
    """칼날 '싱': 얇은 쇠 칼날의 높은 부분음 + 밝은 잡음 (칼이 공기를 가르거나 맞부딪는 순간)."""
    fr = [BLADE_HZ * k * r for r in BLADE_RATIO]
    taus = [tau * m for m in (1.0, 0.8, 0.62, 0.5, 0.4)]
    ring = D.modal(sec, fr, taus, [1.0, 0.75, 0.55, 0.4, 0.28], rng=rng, detune=0.006)
    hiss = D.bandpass(D.white(sec, rng), 4000, 11000) * D.env_exp(sec, tau * 0.35, 0.0003)
    return nz(nz(ring) + air * nz(hiss))


def crack(rng, sec, lo=1800, hi=9000, tau=0.0025, tone=2600.0, tone_amt=0.4):
    """앞소리 '팍': 아주 짧은 띠 잡음 + 4~8ms에 사라지는 작은 음 (닿는 순간이 또렷하게)."""
    n = 0.012
    x = D.bandpass(D.white(n, rng), lo, hi) * D.env_exp(n, tau, 0.0001)
    if tone_amt:
        x = nz(x) + tone_amt * D.sine_sweep(n, tone * 1.4, tone, k=10) * D.env_exp(n, 0.004, 0.0002)
    return pad(nz(x), sec)


def sub(sec, f0=120, f1=50, tau=0.06, drive=1.8):
    """무게 '쿵': 빨리 내려가는 낮은 사인."""
    return nz(K4.thump(sec, f0, f1, tau, k=11, drive=drive))


def thud(rng, sec, lp=450, tau=0.03, color='pink'):
    """어두운 잡음 '툭' (돌바닥·몸이 받는 무게)."""
    src = D.pink(sec, rng) if color == 'pink' else D.brown(sec, rng)
    return nz(D.lowpass(src, lp) * D.env_exp(sec, tau, 0.0005))


def crunch(rng, sec, dur=0.06, rate=2600.0, bright=5000, body=0.5):
    """깨짐: 촘촘한 딱딱(결정이 갈라지는 알갱이) + 밝은 잡음 터짐. dur초 동안 빽빽하다가 사라진다."""
    n = D.n_of(sec)
    t = D.tvec(n)
    r = rate * np.exp(-t / max(dur, 1e-3))
    grit = D.crackle(sec, rng, r + 1.0, 0.0009, bright)
    b = D.bandpass(D.white(sec, rng), 1500, 9000) * D.env_exp(sec, dur * 0.4, 0.0003)
    return nz(nz(grit) + body * nz(b))


def shards(rng, sec, count, start=0.02, spread=0.3, f_lo=2500, f_hi=7500, tau=(0.012, 0.05), fall=0.6):
    """파편 '찰랑': 작은 유리 핑(부분음 셋)을 흩뿌린다. 뒤로 갈수록 작다."""
    out = D.zeros(sec)
    for _ in range(count):
        at = start + spread * rng.random() ** 1.5
        f = rng.uniform(f_lo, f_hi)
        tt = rng.uniform(*tau)
        s = min(sec - at, tt * 5)
        if s <= 0.003:
            continue
        p = D.modal(s, [f, f * 2.32, f * 3.1], [tt, tt * 0.6, tt * 0.4], [1.0, 0.45, 0.25], rng=rng, detune=0.02)
        D.place(out, p, at, rng.uniform(0.25, 1.0) * np.exp(-(at - start) / max(spread * fall, 1e-3)))
    return out


def air(rng, sec, f_lo, f_hi, peak=0.35, q=1.6, start=0.18, end_f=None, color='pink', body=0.0, body_hz=110):
    """바람(휘두르기·날아감): v4 whoosh 그대로 (띠가 쓸리며 솟았다 사라진다)."""
    return K4.whoosh(rng, sec, f_lo, f_hi, peak, q, start, end_f, color, body, body_hz)


def whistle(sec, f0, f1, wob=0.012, tau=None, shape='log'):
    """가는 칼날이 우는 휘파람: 음이 f0 -> f1로 움직이는 사인 둘(살짝 어긋남)."""
    n = D.n_of(sec)
    t = D.tvec(n)
    f = D.curve(sec, f0, f1, shape) * (1 + wob * np.sin(2 * np.pi * 23 * t))
    x = np.sin(D.phase_of(f)) + 0.5 * np.sin(D.phase_of(f * 1.009) + 1.0)
    return nz(x * (np.exp(-t / tau) if tau else 1.0))


def scrape(rng, sec, f0, f1, grain=140.0, q=4.0):
    """칼날이 긁히며 뽑히는 '스르릉': 띠가 f0 -> f1로 오르는 잡음을 거친 결로 떨게 한다."""
    n = D.n_of(sec)
    fr = D.curve(sec, f0, f1, 'log')
    x = D.sweep_bandpass(D.white(sec, rng), fr, q)
    g = np.abs(D.lowpass(rng.standard_normal(n), grain)) * 5 + 0.25
    return nz(x * g)


def swell(n_or_sec, a=0.12, p=1.6):
    """부푸는 모양: a에서 1까지 p 곡선으로 오른다 (첫 표본이 0이 아니게 a에서 시작)."""
    t = D.tvec(n_or_sec)
    u = t / max(t[-1], 1e-9)
    return a + (1 - a) * u ** p


def low_shelf(x, fc=120, gdb=-6.0):
    """fc 아래를 gdb만큼 덜기 (큰 소리의 저음 쏠림을 막는다)."""
    y = x + (10 ** (gdb / 20) - 1) * D.lowpass(x, fc, order=2)
    return y


def body(rng, sec, f=200.0, tau=0.03, lp=1200, drive=2.2, ring=0.6):
    """중저역 몸통 '퍽'(120Hz~1kHz): 저역 통과 잡음 터짐 + 몸통 공진 둘 + 포화 (E4 body). 녹음된 타격음에는 이 띠가 많다."""
    import make_sfx_e4 as E4
    return pad(E4.body(rng, min(sec, max(0.08, tau * 8)), f, tau, lp, drive, ring), sec)


def rumble(rng, sec, lo=120, hi=900, tau=0.25):
    """돌·결정 무더기가 무너지는 낮은 우르릉 (갈색 잡음 띠)."""
    return nz(D.bandpass(D.brown(sec, rng), lo, hi) * D.env_exp(sec, tau, 0.002))


def tick(rng, sec, f=3200.0, tau=0.004):
    """아주 작은 결정 '틱' (부푸는 소리의 첫 표본: 앞 무음 규칙)."""
    x = D.modal(0.03, [f, f * 2.32], [tau, tau * 0.6], [1.0, 0.4], rng=rng) + 0.3 * nz(crack(rng, 0.03, tau=0.0015, tone_amt=0))
    return pad(nz(x), sec)


def mix(sec, *parts):
    """(소리, 시각, 크기) 여러 개를 sec 길이로 겹친다 (D.mix와 같다)."""
    return D.mix(sec, *parts)


# ======================= 1 칼날 날아감·돌아옴 =======================
@sound('origin_blade_fly', 'swing', -14.0, 0.38, variants=3, room='room',
       event='찌르기 검 출발(한 자루씩), 지휘 중 찌르기', borrowed='swing_critical')
def blade_fly(rng, v):
    """칼날 '싱'(출발) + 가는 휘파람이 내려감(도플러) + 높은 바람이 지나감 + 아주 작은 밀림 '쿵'."""
    sec, k = 0.38, VK[v]
    x = mix(sec,
            (crack(rng, sec, 2500, 10000, 0.0018, 3600 * k, 0.3), 0.0, 0.55),
            (shing(rng, sec, 1.06 * k, 0.07, 0.7), 0.0, 0.4),
            (whistle(sec, 3100 * k, 1900 * k, tau=0.16), 0.0, 0.22),
            (air(rng, sec, 1600 * k, 5200 * k, peak=0.16 + 0.04 * v, q=2.2, start=0.5, end_f=1400 * k, color='white'), 0.0, 0.7),
            (air(rng, sec, 380 * k, 1500 * k, peak=0.18 + 0.04 * v, q=1.0, start=0.5, end_f=420), 0.0, 0.9),
            (sub(sec, 140, 70, 0.03, 1.2), 0.0, 0.25))
    return x


@sound('origin_volley_out', 'swing', -12.0, 0.46, room='room',
       event='일제 관통: 여섯 자루가 사방으로 뻗음(파도마다)', borrowed='swing_critical')
def volley_out(rng, v):
    """여섯 '싱'이 8~40ms 사이에 잇달아(음 높이가 조금씩 다름) + 넓은 바람 + 낮은 밀림 + 결정 울림 꼬리."""
    sec = 0.46
    parts = [(crack(rng, sec, 2000, 9000, 0.002, 3000, 0.3), 0.0, 0.6)]
    for i, at in enumerate((0.0, 0.008, 0.015, 0.022, 0.031, 0.04)):
        kk = (1.0, 1.08, 0.93, 1.15, 0.97, 1.04)[i]
        parts.append((shing(rng, sec - at, kk, 0.06, 0.5), at, 0.32))
    parts += [(air(rng, sec, 700, 4200, peak=0.14, q=1.3, start=0.55, end_f=1200), 0.0, 0.8),
              (air(rng, sec, 260, 1300, peak=0.16, q=0.9, start=0.6, end_f=380), 0.0, 1.0),
              (glass(rng, sec, 1.0, 0.12, 0.8), 0.0, 0.18),
              (sub(sec, 130, 55, 0.05, 1.5), 0.0, 0.45)]
    return mix(sec, *parts)


@sound('origin_volley_back', 'boss', -11.0, 0.62, room='room',
       event='일제 관통: 검이 몸으로 돌아와 꽂힘(돌아오는 0.32초 + 꽂힘)', borrowed='chain_latch')
def volley_back(rng, v):
    """돌아오는 바람이 0.31초까지 부풀고(띠가 오른다) 0.315초에 여섯 자루가 20ms 안에 '착' 꽂힘(유리 딸깍 + 낮은 틱) +
    짧은 '쿵' + 결정 울림 꼬리. 돌아오는 시간(config ORIGIN volley_back 0.32초)에 맞춘다."""
    sec, dock = 0.62, 0.315
    rush = air(rng, dock + 0.02, 300, 3000, peak=0.97, q=1.2, start=0.12, end_f=3600, color='pink') * swell(dock + 0.02, 0.15, 1.4)
    parts = [(tick(rng, sec, 3000), 0.0, 0.25), (rush, 0.0, 0.85)]
    for i in range(6):
        at = dock + (0.0, 0.004, 0.009, 0.012, 0.016, 0.02)[i]
        f = (2900, 3350, 2650, 3100, 3600, 2800)[i]
        cl = D.modal(0.06, [f, f * 2.32, 1180], [0.018, 0.01, 0.012], [1.0, 0.4, 0.7], rng=rng, detune=0.01)
        parts.append((cl, at, 0.45))
    parts += [(crack(rng, sec - dock, 1500, 8000, 0.002, 2400, 0.3), dock, 0.6),
              (sub(sec - dock, 150, 60, 0.04, 1.6), dock, 0.4),
              (body(rng, sec - dock, 210, 0.03, 1400), dock, 0.6),
              (glass(rng, sec - dock, 1.0, 0.16, 0.9), dock + 0.004, 0.3)]
    return mix(sec, *parts)


@sound('origin_rain_fall', 'swing', -14.0, 0.30, room='room',
       event='검 비: 첫 자루가 내리꽂히기 시작(새 사건, 바닥까지 약 0.25초)', borrowed='(없음)')
def rain_fall(rng, v):
    """칼날 떼가 내리꽂히는 휘파람(여럿이 음이 내려감) + 내려가는 바람, 꽂히기 직전(0.25초)이 가장 크다."""
    sec = 0.30
    w = sum(whistle(sec, f0, f0 * 0.55) * g for f0, g in ((3600, 1.0), (3150, 0.7), (4100, 0.5)))
    shape = swell(sec, 0.25, 2.0) * np.clip((sec - D.tvec(sec)) / 0.05, 0, 1)
    x = mix(sec,
            (tick(rng, sec, 3600), 0.0, 0.5),
            (nz(w) * shape, 0.0, 0.3),
            (air(rng, sec, 5200, 2200, peak=0.8, q=1.8, start=0.3, end_f=900, color='white') * shape, 0.0, 0.8),
            (air(rng, sec, 1400, 420, peak=0.8, q=1.0, start=0.3, end_f=300) * shape, 0.0, 0.9))
    return x


# ======================= 2 닿음 =======================
@sound('origin_blade_hit', 'material', -13.0, 0.28, variants=3, room='room',
       event='검이 벽·바닥·기둥·사거리 끝에서 멈춤', borrowed='hit_crystal')
def blade_hit(rng, v):
    """'팍' + 결정 울림(짧게) + 칼날 '싱' 조금 + 돌이 받는 '툭' + 작은 파편."""
    sec, k = 0.28, VK[v]
    return mix(sec,
               (crack(rng, sec, 1800, 9000, 0.002, 2800 * k, 0.4), 0.0, 1.0),
               (glass(rng, sec, 1.12 * k, 0.09, 1.0), 0.0, 0.55),
               (shing(rng, sec, 0.95 * k, 0.04, 0.3), 0.0, 0.3),
               (thud(rng, sec, 520, 0.022), 0.0, 0.4),
               (body(rng, sec, 260 * k, 0.02, 1500), 0.0, 0.6),
               (glass(rng, sec, 0.5 * k, 0.06, 0.8), 0.0, 0.3),
               (shards(rng, sec, 5, 0.008, 0.12, 2200, 6000), 0.0, 0.3))


@sound('origin_blade_stick', 'impact', -12.0, 0.36, variants=3, room='room',
       event='검 비: 검이 바닥에 꽂힘(0.09초 간격으로 여섯)', borrowed='hit_crystal')
def blade_stick(rng, v):
    """'팍' + 칼날이 박히는 '싱'(짧고 낮게) + 무게 '쿵' + 돌 '툭' + 결정 울림 꼬리 + 돌 부스러기."""
    sec, k = 0.36, VK[v]
    return mix(sec,
               (crack(rng, sec, 1500, 8000, 0.0025, 2200 * k, 0.45), 0.0, 1.0),
               (shing(rng, sec, 0.8 * k, 0.05, 0.25), 0.0, 0.35),
               (sub(sec, 150 * k, 58, 0.05, 2.0), 0.0, 0.4),
               (body(rng, sec, 210 * k, 0.03, 1300), 0.0, 0.85),
               (thud(rng, sec, 600, 0.03), 0.0, 0.5),
               (glass(rng, sec, 0.94 * k, 0.15, 0.85), 0.002, 0.35),
               (K4.debris(rng, sec, 6, 1200, 4500, 0.02, 0.14, 0.004), 0.0, 0.25))


@sound('origin_guard_block', 'material', -12.0, 0.26, variants=3, room='room',
       event='검 방벽이 앞에서 오는 공격을 막음', borrowed='chain_clash')
def guard_block(rng, v):
    """밝은 '쨍': 칼날 '싱'(크게) + 결정 울림(높게) + 불꽃 같은 작은 딱딱 + 얇은 '툭'."""
    sec, k = 0.26, VK[v]
    return mix(sec,
               (crack(rng, sec, 2500, 11000, 0.0015, 4200 * k, 0.35), 0.0, 0.8),
               (shing(rng, sec, 1.12 * k, 0.09, 0.4), 0.0, 0.6),
               (glass(rng, sec, 1.5 * k, 0.07, 1.1), 0.0, 0.3),
               (glass(rng, sec, 0.5 * k, 0.06, 0.8), 0.0, 0.4),
               (body(rng, sec, 330 * k, 0.012, 2000), 0.0, 0.45),
               (D.crackle(sec, rng, 900 * np.exp(-D.tvec(sec) / 0.04) + 1, 0.0006, 6000), 0.004, 0.25),
               (thud(rng, sec, 900, 0.012), 0.0, 0.3))


@sound('origin_prison', 'boss', -10.0, 0.55,
       event='검 감옥: 여섯 자루가 한 점으로 모여 찌름', borrowed='chain_latch_heavy')
def prison(rng, v):
    """모인 순간 여섯 '쨍'이 15ms 안에 겹침(무거운 결정 부딪힘) + 칼날이 서로 긁히는 꼬리 + 무게 '쿵' + 결정 울림."""
    sec = 0.55
    parts = [(crack(rng, sec, 1500, 9000, 0.0025, 2400, 0.4), 0.0, 1.0)]
    for i, at in enumerate((0.0, 0.003, 0.006, 0.009, 0.012, 0.015)):
        parts.append((shing(rng, sec - at, (0.9, 1.05, 0.97, 1.12, 0.86, 1.0)[i], 0.08, 0.3), at, 0.28))
    grind = scrape(rng, 0.3, 1800, 900, 90.0, 5.0) * D.env_exp(0.3, 0.1, 0.01)
    parts += [(grind, 0.02, 0.35),
              (sub(sec, 120, 48, 0.07, 2.2), 0.0, 0.45),
              (body(rng, sec, 180, 0.04, 1200), 0.0, 0.85),
              (thud(rng, sec, 400, 0.04), 0.0, 0.4),
              (glass(rng, sec, 0.9, 0.3, 0.9), 0.003, 0.45),
              (shards(rng, sec, 6, 0.02, 0.2), 0.0, 0.25)]
    return mix(sec, *parts)


# ======================= 3 부채 베기·순간이동 =======================
@sound('origin_fan', 'swing', -11.0, 0.50, room='room',
       event='순간이동 부채 베기: 여섯 자루가 앞을 쓸어 벰', borrowed='swing_enh3')
def fan(rng, v):
    """넓고 무거운 바람(낮게 미는 '부웅' 포함) + 칼날 '싱' 여섯이 부채를 따라 0~0.14초에 퍼짐 + 결정 울림."""
    sec = 0.50
    parts = [(crack(rng, sec, 1500, 7000, 0.002, 2000, 0.25), 0.0, 0.5),
             (air(rng, sec, 320, 2600, peak=0.2, q=1.1, start=0.5, end_f=700, body=0.35, body_hz=95), 0.0, 1.0),
             (air(rng, sec, 2000, 6500, peak=0.22, q=2.0, start=0.3, end_f=2200, color='white'), 0.0, 0.3),
             (air(rng, sec, 200, 900, peak=0.2, q=0.8, start=0.5, end_f=260), 0.0, 0.8)]
    for i, at in enumerate((0.0, 0.025, 0.05, 0.075, 0.1, 0.13)):
        parts.append((shing(rng, sec - at, (0.92, 1.0, 1.08, 0.96, 1.12, 1.03)[i], 0.07, 0.35), at, 0.16))
    parts += [(glass(rng, sec, 0.85, 0.18, 0.8), 0.04, 0.18), (sub(sec, 110, 50, 0.06, 1.5), 0.0, 0.35)]
    return mix(sec, *parts)


@sound('origin_blink', 'boss', -13.0, 0.42, room='room',
       event='순간이동으로 흩어짐(부채 시작), 동료 자리 옮기기', borrowed='ark_teleport')
def blink(rng, v):
    """몸이 결정 가루로 흩어짐: '팍' + 위로 흩어지는 파편(촘촘히) + 높은 바람이 빠져나감 + 결정 울림이 내려감."""
    sec = 0.42
    fall = D.sine_sweep(sec, ORIGIN_HZ * 2, ORIGIN_HZ * 0.9, 'log') * D.env_exp(sec, 0.12, 0.002)
    return mix(sec,
               (crack(rng, sec, 2500, 10000, 0.0015, 3800, 0.3), 0.0, 0.6),
               (shards(rng, sec, 22, 0.004, 0.28, 2200, 6500, (0.008, 0.03), 0.7), 0.0, 0.7),
               (air(rng, sec, 6000, 3000, peak=0.08, q=1.4, start=0.8, end_f=1500, color='white'), 0.0, 0.4),
               (air(rng, sec, 1200, 500, peak=0.06, q=1.0, start=0.9, end_f=300), 0.0, 0.6),
               (glass(rng, sec, 0.5, 0.1, 0.8), 0.0, 0.3),
               (nz(fall), 0.0, 0.25),
               (glass(rng, sec, 1.2, 0.08, 1.0), 0.0, 0.25))


@sound('origin_appear', 'boss', -14.0, 0.42, room='room',
       event='순간이동으로 나타남(부채 예고 시작), 동료가 옮겨 나타남', borrowed='(없음)')
def appear(rng, v):
    """나타나는 순간 결정이 맞물리는 '착' + 칼을 뒤로 빼는 '스르릉'(0.42초 동안 오름, 베기 전에 끝난다) + 낮은 '툭'."""
    sec = 0.42
    draw = scrape(rng, sec, 1800, 5200, 160.0, 4.5) * swell(sec, 0.15, 1.3) * np.clip((sec - D.tvec(sec)) / 0.06, 0, 1)
    return mix(sec,
               (crack(rng, sec, 2200, 10000, 0.0015, 3400, 0.35), 0.0, 0.8),
               (glass(rng, sec, 1.25, 0.06, 1.0), 0.0, 0.5),
               (thud(rng, sec, 700, 0.015), 0.0, 0.3),
               (body(rng, sec, 280, 0.015, 1600), 0.0, 0.45),
               (glass(rng, sec, 0.5, 0.08, 0.8), 0.0, 0.3),
               (draw, 0.02, 0.55),
               (whistle(sec, 2600, 3900, tau=None) * swell(sec, 0.0, 2.5) * np.clip((sec - D.tvec(sec)) / 0.06, 0, 1), 0.0, 0.12))


# ======================= 4 방벽 =======================
@sound('origin_guard', 'boss', -15.0, 2.4, room='hall', wet=0.12,
       event='검 방벽: 검이 2.4초 동안 몸 둘레를 빠르게 돈다', borrowed='chain_throw')
def guard(rng, v):
    """돌기 시작하는 '착' + 칼날이 지나갈 때마다 '부웅' (초당 4 -> 9번으로 빨라졌다가 유지) + 깔린 결정 울림(맥놀이) + 낮은 웅웅.
    끝 0.35초에 잦아든다. 작게 깐다(싸움 소리를 덮지 않게)."""
    sec = 2.4
    n = D.n_of(sec)
    t = D.tvec(n)
    rate = 4.0 + 5.0 * np.clip(t / 0.35, 0, 1)
    ph = 2 * np.pi * np.cumsum(rate) / RATE
    puls = (0.5 + 0.5 * np.cos(ph)) ** 6
    fc = 1800 + 1400 * puls
    pass_ = D.sweep_bandpass(D.white(sec, rng), fc, 2.2) * (0.25 + puls)
    hum = (np.sin(D.phase_of(np.full(n, ORIGIN_HZ * 0.5))) + 0.8 * np.sin(D.phase_of(np.full(n, ORIGIN_HZ * 0.5 * 1.012))) +
           0.3 * np.sin(D.phase_of(np.full(n, ORIGIN_HZ * 1.16))))
    drone = np.sin(D.phase_of(np.full(n, 73.0))) * (0.7 + 0.3 * puls)
    end = np.clip((sec - t) / 0.35, 0, 1) ** 1.5
    x = (nz(pass_) * 1.0 + nz(hum) * 0.18 + drone * 0.14) * end
    start = mix(sec, (crack(rng, sec, 2000, 9000, 0.002, 3000, 0.3), 0.0, 1.0), (glass(rng, sec, 1.0, 0.12, 0.9), 0.0, 0.6),
                (shing(rng, sec, 1.0, 0.08, 0.3), 0.0, 0.5))
    return x + 0.8 * start


# ======================= 5 결정 기둥·조각 =======================
@sound('origin_pillar', 'impact', -9.5, 0.60,
       event='결정 기둥이 바닥을 뚫고 솟음(0.12초)', borrowed='impact_pipe_plunge')
def pillar(rng, v):
    """땅이 갈라지는 '팍' + 무게 '쿵' + 돌이 갈리는 촘촘한 깨짐 + 결정이 솟는 '싱'(띠가 0.15초 동안 오름) + 결정 울림 + 돌 부스러기."""
    sec = 0.60
    rise = D.sweep_bandpass(D.white(0.2, rng), D.curve(0.2, 1500, 6500, 'log'), 3.0) * D.env_ad(0.2, 0.02, 0.18, 1.5)
    rock = D.bandpass(D.brown(0.25, rng), 150, 1400) * D.env_exp(0.25, 0.06, 0.001)
    return mix(sec,
               (crack(rng, sec, 1200, 7000, 0.003, 1800, 0.4), 0.0, 1.0),
               (sub(sec, 120, 45, 0.07, 2.2), 0.0, 0.5),
               (body(rng, sec, 170, 0.04, 1100), 0.0, 0.8),
               (nz(rock), 0.0, 0.7),
               (crunch(rng, sec, 0.08, 2200, 4000, 0.5), 0.0, 0.55),
               (nz(rise), 0.01, 0.5),
               (glass(rng, sec, 0.8, 0.22, 0.8), 0.04, 0.35),
               (K4.debris(rng, sec, 14, 900, 4200, 0.08, 0.4, 0.005), 0.0, 0.3))


@sound('origin_pillar_break', 'material', -13.0, 0.40, variants=3,
       event='기둥이 깨짐(검·시간·조각 기둥), 대검이 깨짐', borrowed='hit_crystal')
def pillar_break(rng, v):
    """결정이 부서짐: '팍' + 촘촘한 깨짐 + 파편 '찰랑'(0.03~0.35초) + 작은 '툭'."""
    sec, k = 0.40, VK[v]
    return mix(sec,
               (crack(rng, sec, 2000, 9000, 0.002, 3000 * k, 0.3), 0.0, 0.9),
               (crunch(rng, sec, 0.05, 3000, 3500, 0.6), 0.0, 0.7),
               (shards(rng, sec, 16, 0.02, 0.3, 1800 * k, 6000 * k), 0.0, 0.6),
               (glass(rng, sec, 1.05 * k, 0.07, 1.0), 0.0, 0.3),
               (glass(rng, sec, 0.5 * k, 0.08, 0.8), 0.0, 0.4),
               (body(rng, sec, 300 * k, 0.02, 1800), 0.0, 0.55),
               (thud(rng, sec, 500, 0.025), 0.0, 0.35))


@sound('origin_chunk_throw', 'enemy', -15.0, 0.32, variants=3, room='room',
       event='조각 던지기: 결정 덩어리를 던짐(0.32초 간격 3~4개)', borrowed='throw_critical')
def chunk_throw(rng, v):
    """무거운 덩어리가 공기를 미는 낮은 바람(몸통 '부웅') + 결정이 흔들리는 작은 핑 둘."""
    sec, k = 0.32, VK[v]
    return mix(sec,
               (tick(rng, sec, 2400 * k), 0.0, 0.3),
               (air(rng, sec, 260 * k, 1300 * k, peak=0.3, q=1.2, start=0.4, end_f=380, body=0.5, body_hz=90 * k), 0.0, 1.0),
               (shards(rng, sec, 3, 0.02, 0.12, 2200, 4200, (0.01, 0.03)), 0.0, 0.25))


@sound('origin_chunk_land', 'impact', -11.0, 0.34, variants=3, room='room',
       event='조각이 떨어진 자리에 닿음(작은 기둥이 솟음)', borrowed='hit_crystal')
def chunk_land(rng, v):
    """'팍' + 무게 '쿵' + 결정 깨짐 + 파편."""
    sec, k = 0.34, VK[v]
    return mix(sec,
               (crack(rng, sec, 1300, 7500, 0.0025, 2000 * k, 0.4), 0.0, 1.0),
               (sub(sec, 130 * k, 52, 0.05, 2.0), 0.0, 0.4),
               (body(rng, sec, 200 * k, 0.03, 1300), 0.0, 0.85),
               (thud(rng, sec, 520, 0.03), 0.0, 0.45),
               (crunch(rng, sec, 0.04, 2400, 4500, 0.5), 0.0, 0.55),
               (shards(rng, sec, 8, 0.015, 0.2), 0.0, 0.35))


# ======================= 6 대검·낙하 =======================
@sound('origin_great_warn', 'boss', -13.0, 1.30,
       event='대검 예고 시작(3페이즈 예고 1.34초 안에 끝남)', borrowed='ark_field')
def great_warn(rng, v):
    """높은 곳에서 거대한 칼이 맺힘: 결정 '틱' + 결정 울림 다발이 맥놀이하며 부풂(반음 위로 미끄러짐) + 낮은 웅웅이 커짐 +
    칼날 긁힘이 끝으로 갈수록 촘촘. 끝(1.3초)에서 짧게 닫혀 떨어지는 소리로 넘어간다."""
    sec = 1.30
    n = D.n_of(sec)
    t = D.tvec(n)
    u = t / t[-1]
    glide = 1 + 0.06 * u ** 2
    cluster = sum(np.sin(D.phase_of(ORIGIN_HZ * r * glide)) * a for r, a in ((0.5, 1.0), (0.5 * 1.013, 0.8), (1.16, 0.5),
                                                                             (2.32 * 0.5, 0.35), (1.5, 0.25)))
    drone = np.sin(D.phase_of(D.curve(sec, 55, 70, 'log'))) + 0.5 * np.sin(D.phase_of(D.curve(sec, 110, 140, 'log')))
    grit = D.crackle(sec, rng, 30 + 600 * u ** 2, 0.0008, 6000)
    rise = D.sweep_bandpass(D.white(sec, rng), D.curve(sec, 1500, 7000, 'log'), 3.0)
    close = np.clip((sec - t) / 0.06, 0, 1)
    body = (nz(cluster) * 0.5 + nz(drone) * 0.35 * u + nz(rise) * 0.35 * u ** 2 + nz(grit) * 0.2) * swell(n, 0.1, 1.5) * close
    return mix(sec, (tick(rng, sec, ORIGIN_HZ * 2.32), 0.0, 0.45), (body, 0.0, 1.0))


@sound('origin_great_fall', 'swing', -11.0, 0.36, room='room',
       event='대검이 화면 위에서 떨어짐(바닥까지 0.356초)', borrowed='ult_cast')
def great_fall(rng, v):
    """무거운 칼이 내리꽂히는 바람: 띠가 내려가며 점점 커짐(꽂히기 직전이 가장 큼) + 낮은 '부웅' + 칼날 휘파람이 내려감.
    길이를 떨어지는 시간(0.356초)에 맞춰 꽂힘 소리로 바로 이어진다."""
    sec = 0.36
    shape = swell(sec, 0.2, 1.8) * np.clip((sec - D.tvec(sec)) / 0.012, 0, 1)
    return mix(sec,
               (tick(rng, sec, 2200), 0.0, 0.4),
               (air(rng, sec, 4200, 900, peak=0.9, q=1.3, start=0.25, end_f=700) * shape, 0.0, 1.0),
               (D.sine_sweep(sec, 160, 70, 'log') * shape, 0.0, 0.35),
               (whistle(sec, 2400, 1100) * shape, 0.0, 0.18))


@sound('origin_great_impact', 'big', -7.5, 2.0, room='hall', wet=0.3,
       event='대검이 바닥에 꽂힘(이 싸움에서 가장 큰 한 방)', borrowed='ult_final_gauntlet')
def great_impact(rng, v):
    """'팍'(크게) + 중저역 몸통 '쾅' + 땅울림 붐(빨리 내려감) + 큰 칼날이 우는 낮은 '싱'(길게) + 결정 울림 다발 + 깨짐 +
    돌·결정 부스러기가 1.2초 동안 떨어짐 + 보스 방 잔향."""
    sec = 2.0
    import make_sfx_e4 as E4
    return low_shelf(mix(sec,
                         (crack(rng, sec, 1200, 9000, 0.003, 2000, 0.5), 0.0, 1.0),
                         (pad(E4.body(rng, 0.25, 95, 0.05, 1000, 2.4, 0.7), sec), 0.0, 0.6),
                         (body(rng, sec, 170, 0.06, 1300), 0.0, 0.9),
                         (rumble(rng, sec, 120, 900, 0.35), 0.03, 0.5),
                         (pad(E4.boom(1.2, 110, 32, 0.3, 1.8), sec), 0.0, 0.5),
                         (shing(rng, sec, 0.42, 0.55, 0.2), 0.0, 0.45),
                         (glass(rng, sec, 0.62, 0.7, 0.9), 0.005, 0.4),
                         (glass(rng, sec, 1.0, 0.45, 1.0), 0.012, 0.25),
                         (crunch(rng, sec, 0.1, 2400, 4000, 0.6), 0.0, 0.55),
                         (K4.debris(rng, sec, 40, 700, 4500, 0.1, 1.1, 0.006), 0.0, 0.35),
                         (shards(rng, sec, 18, 0.12, 1.0, 2500, 7000), 0.0, 0.3)), 110, -4.0)


@sound('origin_meteor', 'impact', -10.0, 0.55, variants=3,
       event='결정 낙하: 큰 결정이 바닥에 떨어짐(0.16초 간격 다섯)', borrowed='impact_pipe_heavy')
def meteor(rng, v):
    """'팍' + 무게 '쿵'(크게) + 돌 '툭' + 결정 깨짐 + 결정 울림 + 부스러기."""
    sec, k = 0.55, VK[v]
    import make_sfx_e4 as E4
    return low_shelf(mix(sec,
                         (crack(rng, sec, 1200, 8000, 0.003, 1900 * k, 0.45), 0.0, 1.0),
                         (pad(E4.body(rng, 0.16, 110 * k, 0.04, 1100, 2.2, 0.6), sec), 0.0, 0.45),
                         (body(rng, sec, 170 * k, 0.04, 1300), 0.0, 0.85),
                         (rumble(rng, sec, 140, 900, 0.12), 0.02, 0.35),
                         (sub(sec, 120 * k, 42, 0.08, 2.0), 0.0, 0.4),
                         (crunch(rng, sec, 0.06, 2800, 4200, 0.6), 0.0, 0.6),
                         (glass(rng, sec, 0.82 * k, 0.2, 0.9), 0.003, 0.35),
                         (K4.debris(rng, sec, 12, 800, 4000, 0.05, 0.35, 0.005), 0.0, 0.3)), 110, -3.0)


# ======================= 7 오버로드 폭발 =======================
@sound('origin_burst_charge', 'boss', -12.0, 1.70,
       event='N-00 오버로드 모으기(1.7초 뒤 폭발)', borrowed='ark_field')
def burst_charge(rng, v):
    """기운이 몸으로 모임: '틱' + 높은 결정 울림 다발(단2도 맥놀이)이 한 옥타브 오름 + 낮은 박동이 빨라짐(초당 2.5 -> 11) +
    거꾸로 부푸는 잡음. 끝 40ms에 숨을 들이켜듯 멈춘다(폭발 소리가 바로 이어진다). 주인공 차징(낮은 웅웅 + 반짝임)과 다르다."""
    sec = 1.70
    n = D.n_of(sec)
    t = D.tvec(n)
    u = t / t[-1]
    f = ORIGIN_HZ * 0.5 * 2 ** (u ** 1.6)
    cluster = sum(np.sin(D.phase_of(f * r)) * a for r, a in ((1.0, 1.0), (1.06, 0.8), (2.32, 0.35), (1.5, 0.3)))
    rate = 2.5 + 8.5 * u ** 1.8
    beats_ph = np.cumsum(rate) / RATE
    hits = np.nonzero(np.diff(np.floor(beats_ph), prepend=0) > 0)[0]
    pulse = np.zeros(n)
    for i in hits:
        p = sub(0.12, 105, 50, 0.035, 2.0)
        j = min(n, i + len(p))
        pulse[i:j] += p[:j - i] * (0.4 + 0.6 * u[i])
    rev = D.bandpass(D.white(sec, rng), 2500, 10000) * u ** 3
    close = np.clip((sec - t) / 0.04, 0, 1)
    body = (nz(cluster) * 0.55 * swell(n, 0.15, 1.2) + nz(pulse) * 0.55 + nz(rev) * 0.45) * close
    return mix(sec, (tick(rng, sec, ORIGIN_HZ * 2), 0.0, 0.5), (body, 0.0, 1.0))


@sound('origin_burst', 'big', -7.5, 1.6, room='hall', wet=0.3,
       event='N-00 오버로드 폭발(반지름 400)', borrowed='overload')
def burst(rng, v):
    """결정 폭발: '팍'(크게) + 땅울림 붐 + 몸통 '쾅' + 깨짐(크게) + 높은 결정 울림 다발이 길게 울림(1.2~5kHz, 맥놀이) +
    파편 비 1.2초 + 잔향. 주인공 오버로드(낮고 넓은 폭발)와 갈리는 곳은 높은 결정 울림과 파편 비."""
    sec = 1.6
    import make_sfx_e4 as E4
    rings = sum(glass(rng, sec, kk, 0.55, 1.0) * g for kk, g in ((1.0, 1.0), (1.33, 0.7), (1.78, 0.55), (0.75, 0.6)))
    return low_shelf(mix(sec,
                         (crack(rng, sec, 1500, 10000, 0.003, 2600, 0.4), 0.0, 1.0),
                         (pad(E4.boom(1.0, 95, 30, 0.25, 1.8), sec), 0.0, 0.75),
                         (pad(E4.body(rng, 0.2, 120, 0.045, 1400, 2.2, 0.5), sec), 0.0, 0.7),
                         (body(rng, sec, 230, 0.05, 1500), 0.0, 0.7),
                         (rumble(rng, sec, 150, 1000, 0.3), 0.02, 0.55),
                         (glass(rng, sec, 0.5, 0.5, 0.8), 0.004, 0.35),
                         (crunch(rng, sec, 0.12, 3200, 4500, 0.8), 0.0, 0.8),
                         (nz(rings), 0.004, 0.6),
                         (shing(rng, sec, 1.0, 0.35, 0.3), 0.0, 0.3),
                         (shards(rng, sec, 45, 0.05, 1.15, 2500, 8500, (0.01, 0.05), 0.55), 0.0, 0.6)), 110, -4.0)


@sound('origin_kneel', 'boss', -12.0, 0.80,
       event='오버로드 뒤 무릎(빈틈 4초 시작, 새 사건)', borrowed='(없음)')
def kneel(rng, v):
    """결정 갑옷이 금 가는 '빠직'(촘촘한 깨짐 0.2초) + 몸이 무릎 꿇는 '쿵'(0.05초) + 결정 울림이 내려가며 꺼짐 + 지직이 잦아듦."""
    sec = 0.80
    n = D.n_of(sec)
    t = D.tvec(n)
    down = D.sine_sweep(sec, ORIGIN_HZ, ORIGIN_HZ * 0.3, 'log') * D.env_exp(sec, 0.3, 0.01)
    fizz = D.crackle(sec, rng, 1200 * np.exp(-t / 0.25) + 1, 0.0008, 5000)
    return mix(sec,
               (crunch(rng, sec, 0.15, 2000, 3500, 0.4), 0.0, 0.7),
               (crack(rng, sec, 1500, 8000, 0.002, 2200, 0.3), 0.0, 0.6),
               (sub(sec - 0.05, 110, 45, 0.08, 2.2), 0.05, 0.8),
               (thud(rng, sec - 0.05, 400, 0.04), 0.05, 0.6),
               (nz(down), 0.02, 0.35),
               (nz(fizz), 0.05, 0.3))


# ======================= 8 동료·흡수 =======================
@sound('origin_summon', 'boss', -11.0, 0.60,
       event='동료 실험체가 나타남(무리마다 한 번), 되살아남', borrowed='ark_teleport')
def summon(rng, v):
    """'틱' + 결정이 빠르게 맺히는 오르는 반짝임(0.18초) + 단단한 결정 '쿵'(0.18초) + 결정 울림."""
    sec = 0.60
    form = shards(rng, 0.2, 14, 0.0, 0.18, 2500, 7000, (0.006, 0.02), 9.0)[::-1] * 0.7
    form = np.concatenate([form, np.zeros(D.n_of(sec))])[:D.n_of(sec)]
    up = D.sweep_bandpass(D.white(0.2, rng), D.curve(0.2, 1200, 6000, 'log'), 3.0) * swell(0.2, 0.1, 2.0)
    return mix(sec,
               (tick(rng, sec, 3000), 0.0, 0.5),
               (form, 0.0, 0.7),
               (nz(up), 0.0, 0.35),
               (crack(rng, sec - 0.18, 1500, 8000, 0.0025, 2200, 0.4), 0.18, 0.7),
               (sub(sec - 0.18, 120, 48, 0.06, 2.0), 0.18, 0.4),
               (body(rng, sec - 0.18, 220, 0.03, 1400), 0.18, 0.7),
               (glass(rng, sec - 0.18, 0.9, 0.22, 0.9), 0.182, 0.45))


@sound('origin_absorb_stream', 'boss', -13.0, 1.10,
       event='쓰러진 동료의 결정이 N-00에게 빨려 들기 시작(1.1초)', borrowed='absorb_done')
def absorb_stream(rng, v):
    """결정 더미가 빨려 들어감: '틱' + 빙빙 도는 바람(띠가 흔들리며 600Hz -> 3kHz로 오름) + 거꾸로 부푸는 파편 반짝임.
    1.0초까지 커지고 끝에서 닫힌다(그 뒤 흡수 소리)."""
    sec = 1.10
    n = D.n_of(sec)
    t = D.tvec(n)
    u = t / t[-1]
    fc = (600 * 5 ** u) * (1 + 0.35 * np.sin(2 * np.pi * (3 + 6 * u) * t))
    sw = D.sweep_bandpass(D.pink(sec, rng), fc, 2.5)
    rev = shards(rng, sec, 30, 0.0, sec, 2500, 8000, (0.008, 0.03), 9.0)[::-1]
    close = np.clip((sec - t) / 0.08, 0, 1)
    return mix(sec, (tick(rng, sec, 2800), 0.0, 0.4),
               (nz(sw) * swell(n, 0.15, 1.3) * close, 0.0, 1.0),
               (nz(rev) * close, 0.0, 0.45))


@sound('origin_absorb', 'boss', -11.0, 0.70,
       event='결정이 N-00 몸에 다 들어옴(자기 게이지 +10)', borrowed='ark_absorb')
def absorb(rng, v):
    """몸에 들어오는 순간: 낮은 결정 울림(길게, 맥놀이) + 무거운 박동 '둥' + 짧게 빨아들이는 바람."""
    sec = 0.70
    return mix(sec,
               (crack(rng, sec, 1000, 5000, 0.003, 1500, 0.3), 0.0, 0.4),
               (glass(rng, sec, 0.5, 0.45, 0.8), 0.0, 0.7),
               (sub(sec, 95, 40, 0.1, 2.2), 0.0, 0.85),
               (thud(rng, sec, 300, 0.05), 0.0, 0.4),
               (air(rng, 0.15, 3000, 800, peak=0.05, q=1.5, start=0.9, end_f=600), 0.0, 0.3))


@sound('origin_revive', 'gauge', -13.0, 1.40,
       event='N-08이 결정 등불로 동료를 되살리기 시작(3초)', borrowed='enhance')
def revive(rng, v):
    """등불이 타오름: 작은 '딸깍' + 불길이 일어나는 낮은 바람(커짐) + 불꽃 튀는 지직 + 따뜻한 결정 울림이 부풂(장3도 위)."""
    sec = 1.40
    n = D.n_of(sec)
    t = D.tvec(n)
    flame = D.sweep_lowpass(D.pink(sec, rng), D.curve(sec, 600, 2200, 'log')) * swell(n, 0.2, 0.8)
    crackle = D.crackle(sec, rng, 60 + 120 * (t / t[-1]), 0.0012, 2500)
    f = ORIGIN_HZ * 0.5
    warm = (np.sin(D.phase_of(np.full(n, f))) + 0.6 * np.sin(D.phase_of(np.full(n, f * 1.26))) +
            0.4 * np.sin(D.phase_of(np.full(n, f * 1.008)))) * swell(n, 0.05, 1.2)
    end = np.clip((sec - t) / 0.35, 0, 1)
    return mix(sec, (tick(rng, sec, 2400), 0.0, 0.5),
               ((nz(flame) * 0.8 + nz(crackle) * 0.35 + nz(warm) * 0.3) * end, 0.0, 1.0))


@sound('origin_ally_windup', 'windup', -14.0, 0.42, room='room',
       event='동료 실험체 공격 예고(0.5~0.8초)', borrowed='(없음)')
def ally_windup(rng, v):
    """동료가 결정 칼날을 뽑음: 작은 '착' + 칼날이 긁히며 오르는 '스르릉' + 끝의 짧은 '싱'(공격 직전이 가장 크다)."""
    sec = 0.42
    draw = scrape(rng, sec, 1600, 4800, 170.0, 4.0) * swell(sec, 0.2, 1.4)
    return mix(sec,
               (crack(rng, sec, 2200, 9000, 0.0015, 3000, 0.25), 0.0, 0.5),
               (draw * np.clip((sec - D.tvec(sec)) / 0.05, 0, 1), 0.0, 0.8),
               (air(rng, sec, 300, 1100, peak=0.85, q=1.0, start=0.3, end_f=900), 0.0, 0.5),
               (shing(rng, sec - 0.3, 1.18, 0.05, 0.3), 0.3, 0.45))


@sound('origin_ally_throw', 'enemy', -15.0, 0.22, variants=3, room='room',
       event='N-05·N-08이 결정 조각을 던짐', borrowed='throw')
def ally_throw(rng, v):
    """작은 결정 조각이 날아가는 높고 빠른 '쉭' + 손을 떠나는 '틱'."""
    sec, k = 0.22, VK[v]
    return mix(sec,
               (tick(rng, sec, 3400 * k), 0.0, 0.45),
               (air(rng, sec, 1500 * k, 4800 * k, peak=0.25, q=2.2, start=0.4, end_f=1800, color='white'), 0.0, 0.8),
               (air(rng, sec, 400 * k, 1400 * k, peak=0.25, q=1.0, start=0.4, end_f=500), 0.0, 0.8),
               (whistle(sec, 3000 * k, 2400 * k, tau=0.08), 0.0, 0.12))


@sound('origin_bolt_pop', 'material', -16.0, 0.20, variants=3, room='room',
       event='동료가 던진 조각이 벽·주인공에 닿아 깨짐(새 사건)', borrowed='(없음)')
def bolt_pop(rng, v):
    """작은 결정이 깨지는 '짱' + 파편 몇."""
    sec, k = 0.20, VK[v]
    return mix(sec,
               (crack(rng, sec, 2500, 10000, 0.0015, 3800 * k, 0.4), 0.0, 1.0),
               (glass(rng, sec, 1.6 * k, 0.04, 1.0), 0.0, 0.3),
               (glass(rng, sec, 0.7 * k, 0.04, 0.8), 0.0, 0.4),
               (body(rng, sec, 380 * k, 0.01, 2200), 0.0, 0.45),
               (shards(rng, sec, 6, 0.005, 0.1, 2500, 6500, (0.006, 0.02)), 0.0, 0.45))


@sound('origin_ally_fall', 'enemy', -11.0, 0.55,
       event='동료 실험체가 쓰러져 결정 더미로 굳음', borrowed='hit_crystal')
def ally_fall(rng, v):
    """'팍' + 무너지는 '쿵' + 결정이 바스러지는 깨짐(길게) + 와르르 부스러기 + 파편."""
    sec = 0.55
    return mix(sec,
               (crack(rng, sec, 1500, 8000, 0.0025, 2300, 0.4), 0.0, 0.9),
               (sub(sec, 120, 45, 0.07, 2.0), 0.0, 0.4),
               (body(rng, sec, 190, 0.04, 1200), 0.0, 0.8),
               (rumble(rng, sec, 140, 900, 0.15), 0.02, 0.4),
               (thud(rng, sec, 500, 0.05), 0.0, 0.45),
               (crunch(rng, sec, 0.14, 1800, 3500, 0.4), 0.0, 0.7),
               (K4.debris(rng, sec, 18, 900, 4000, 0.04, 0.4, 0.005), 0.0, 0.45),
               (shards(rng, sec, 10, 0.03, 0.35), 0.0, 0.35))


# ======================= 9 외침·쓰러짐 =======================
def _voice(rng, sec, f_pts, vowels, rough=0.4, sub_oct=0.45, breath=0.25):
    """사람 목소리에 가까운 외침: 톱니 성대 소리(떨림·흔들림) -> 모음 둘·셋 사이를 옮겨 가는 공명(포먼트) + 한 옥타브 아래 겹 +
    거친 결(성대가 긁히는 소리) + 숨."""
    n = D.n_of(sec)
    t = D.tvec(n)
    ts, fs = zip(*f_pts)
    f = np.interp(t, ts, fs)
    f = f * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t) + 0.01 * D.lowpass(rng.standard_normal(n), 25) * 6)
    src = D.saw_f(f, 40)
    if rough:
        src = src * (1 + rough * D.lowpass(rng.standard_normal(n), 70) * 4)
    low = D.saw_f(f * 0.5, 40)
    u = t / t[-1]
    k = len(vowels) - 1
    x = np.zeros(n)
    lo = np.zeros(n)
    for i, vw in enumerate(vowels):
        w = np.clip(1 - np.abs(u * k - i), 0, 1)
        x += D.formant(src, vw, (1.0, 0.7, 0.35)) * w
        lo += D.formant(low, vw, (1.0, 0.5, 0.2)) * w
    hb = D.bandpass(D.white(sec, rng), 500, 3500) * np.exp(-t / 0.08)
    chest = D.lowpass(low, 220)
    y = nz(x) + sub_oct * nz(lo) + 0.25 * nz(chest) + breath * nz(hb)
    return D.saturate(y, 2.4)


@sound('origin_roar', 'boss', -9.0, 1.20, variants=3, wet=0.32,
       event='N-00 등장(내려옴 끝)·페이즈 전환·동료 지휘 끝', borrowed='ark_roar')
def roar(rng, v):
    """사람에 가까운 낮은 외침(모음 '어-아-오', 85~110Hz, 한 옥타브 아래 겹, 거친 결) + 아래에 결정 울림 다발이 맥놀이 +
    무게 '쿵' + 큰 잔향. 아크 포효(짐승·기계의 울부짖음)와 달리 목소리의 모음이 들린다."""
    sec = 1.20
    pts = (((0, 78), (0.1, 104), (0.75, 98), (1.2, 82)), ((0, 72), (0.12, 96), (0.8, 92), (1.2, 76)),
           ((0, 84), (0.09, 112), (0.7, 104), (1.2, 86)))[v]
    vowels = (('uh', 'a', 'o'), ('o', 'a', 'uh'), ('a', 'a', 'o'))[v]
    vo = _voice(rng, sec, pts, vowels)
    env = D.env_points(sec, [(0, 0.25), (0.06, 1.0), (0.85, 0.85), (sec, 0.0)])
    rings = glass(rng, sec, 0.5, 0.5, 0.7) * 0.6 + glass(rng, sec, 0.75, 0.4, 0.8) * 0.4
    return mix(sec,
               (crack(rng, sec, 900, 5000, 0.003, 1200, 0.2), 0.0, 0.3),
               (vo * env, 0.0, 1.0),
               (nz(rings) * swell(sec, 0.3, 0.7) * np.clip((sec - D.tvec(sec)) / 0.3, 0, 1), 0.0, 0.2),
               (sub(sec, 90, 40, 0.12, 2.0), 0.0, 0.4))


@sound('origin_death', 'big', -8.0, 1.0, wet=0.3,
       event='N-00 쓰러짐(마지막 일격 순간)', borrowed='enemy_die')
def death(rng, v):
    """'팍' + 결정 몸이 갈라지는 깊은 '끼이익'(낮은 톱니가 내려가며 긁힘) + 촘촘한 깨짐 + 무너지는 '쿵'(0.3초) + 결정 울림이 내려감."""
    sec = 1.0
    n = D.n_of(sec)
    t = D.tvec(n)
    f = D.curve(sec, 95, 42, 'log') * (1 + 0.03 * D.lowpass(rng.standard_normal(n), 40) * 8)
    creak = D.saw_f(f, 30) * (1 + 0.8 * D.lowpass(np.abs(rng.standard_normal(n)), 45) * 4)
    creak = D.formant(creak, 'o', (1.0, 0.6, 0.3)) * D.env_points(sec, [(0, 0.3), (0.1, 1), (0.6, 0.7), (sec, 0)])
    down = D.sine_sweep(sec, ORIGIN_HZ * 1.5, ORIGIN_HZ * 0.4, 'log') * D.env_exp(sec, 0.4, 0.01)
    import make_sfx_e4 as E4
    return low_shelf(mix(sec,
                         (crack(rng, sec, 1500, 9000, 0.003, 2400, 0.4), 0.0, 1.0),
                         (pad(E4.body(rng, 0.2, 110, 0.05, 1200, 2.2, 0.6), sec), 0.0, 0.6),
                         (crunch(rng, sec, 0.25, 2200, 3800, 0.5), 0.0, 0.7),
                         (nz(D.saturate(creak, 2.0)), 0.02, 0.5),
                         (sub(sec - 0.3, 100, 38, 0.1, 2.2), 0.3, 0.7),
                         (thud(rng, sec - 0.3, 380, 0.06), 0.3, 0.6),
                         (nz(down), 0.0, 0.3)), 110, -3.0)


@sound('origin_shatter', 'big', -8.0, 1.8, wet=0.32,
       event='쓰러진 N-00의 몸이 결정으로 산산이 부서짐(0.62초 뒤)', borrowed='hit_crystal')
def shatter(rng, v):
    """큰 유리 폭발: '팍' + 몸통 '쾅' + 깨짐(크게, 길게) + 결정 울림 다발 + 파편이 1.5초 동안 비처럼 떨어짐 + 잔향."""
    sec = 1.8
    import make_sfx_e4 as E4
    rings = sum(glass(rng, sec, kk, 0.6, 1.0) * g for kk, g in ((0.8, 1.0), (1.2, 0.7), (1.6, 0.5)))
    return low_shelf(mix(sec,
                         (crack(rng, sec, 1800, 11000, 0.003, 3000, 0.4), 0.0, 1.0),
                         (pad(E4.body(rng, 0.2, 130, 0.04, 1500, 2.0, 0.5), sec), 0.0, 0.6),
                         (pad(E4.boom(0.8, 90, 35, 0.2, 1.6), sec), 0.0, 0.45),
                         (body(rng, sec, 240, 0.05, 1600), 0.0, 0.7),
                         (rumble(rng, sec, 150, 1000, 0.35), 0.02, 0.5),
                         (glass(rng, sec, 0.45, 0.6, 0.8), 0.004, 0.45),
                         (crunch(rng, sec, 0.2, 3500, 5000, 0.8), 0.0, 0.85),
                         (nz(rings), 0.005, 0.45),
                         (shards(rng, sec, 70, 0.04, 1.5, 2000, 7000, (0.01, 0.06), 0.5), 0.0, 0.65)), 110, -4.0)


# ======================= 굽기 =======================
def file_names(name):
    k = SOUNDS[name]['variants']
    return [name] + [f'{name}_v{i}' for i in range(2, k + 1)]


def render(name, v=0):
    """소리 하나(변주 v) -> float 배열 (v5와 같은 마무리)."""
    s = SOUNDS[name]
    rng = D.make_rng('s5', name, v)
    x = np.asarray(s['fn'](rng, v), dtype=float)
    x = pad(x, s['sec'])
    x = D.highpass(x, 28)
    room = s['room']
    if room != 'dry':
        wet = s['wet'] if s['wet'] is not None else K4.ROOMS[room]['wet']
        if s['variants'] > 1:
            wet *= 0.6                                   # 자주 나는 소리는 잔향을 줄인다 (v5와 같다)
        x = D.reverb(x, K4.room_ir(room), wet)
    x[:max(1, int(RATE * 0.0002))] *= np.linspace(0.0, 1.0, max(1, int(RATE * 0.0002)))
    fo = min(0.12 if s['sec'] > 1.0 else 0.04, s['sec'] * 0.2)
    x = D.fade(x, 0.0, fo)
    y = D.master(x, s['target'], CEILING_DB)
    lead = 1.0 if s['group'] in QUICK else 5.0
    if M.measure(y)['lead_ms'] > lead:                   # 앞이 작게 시작하면 그만큼 당긴다 (E2·E3의 자르기 규칙)
        a = np.abs(y)
        j = int(np.argmax(a > a.max() * 0.03))
        y = D.master(pad(x[max(0, j - 5):], s['sec']), s['target'], CEILING_DB)
    return y


def manifest_entry(name):
    s = SOUNDS[name]
    return dict(group=s['group'], target=s['target'], length=s['sec'], variants=s['variants'], files=file_names(name),
                origin='s5_synth', sources=[SRC + '#' + name], situation=s['event'], borrowed=s['borrowed'],
                design=s['design'])


def bake(only=None, out=OUT, write_manifest=True):
    os.makedirs(out, exist_ok=True)
    done = []
    for name in SOUNDS:
        if only and name not in only:
            continue
        for v, f in enumerate(file_names(name)):
            G.write_wav(os.path.join(out, f + '.wav'), render(name, v))
            done.append(f)
    if write_manifest and out == OUT:
        path = os.path.join(OUT, 'MANIFEST.json')
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
        for name in SOUNDS:
            doc['sounds'][name] = manifest_entry(name)
        doc['s5_names'] = list(SOUNDS)
        if 'S5' not in doc['about']:
            doc['about'] += (' S5(2026-12-10, tools/make_sfx_s5.py): 최종 보스 N-00 원형 전용 origin_* (origin s5_synth = 코드 합성. '
                             'ElevenLabs 크레딧이 0이라 v5의 길로 만들었다).')
        with open(path, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    bad = [n for n in (a.only or []) if n not in SOUNDS]
    if bad:
        raise SystemExit(f'모르는 이름: {bad}')
    done = bake(set(a.only) if a.only else None, a.out)
    print(f'S5 {len(SOUNDS)}종, 파일 {len(done)}개 -> {a.out}')


if __name__ == '__main__':
    main()
