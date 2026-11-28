"""배경음악 v3의 악기 (S5). 모두 코드 합성: 감산(톱니·사각 + 필터 엔벨로프), FM(종·전자 피아노·쇠), 디튠 패드,
Karplus-Strong(뜯는 줄), 잡음 기반 드럼, 서브 베이스, 포먼트 합창.

악기 함수: f(freq, dur, vel, rng, **kw) -> 모노 (n,) 또는 스테레오 (2, n) 배열. dur은 건반을 누르는 시간(초),
돌려주는 배열은 릴리스 꼬리까지 포함한다. 드럼은 freq를 무시하거나 음 높이 조정에만 쓴다.

공통 재료 '헤이즈 음색'(haze_bell, mist): 반음 위로 맴도는 FM 종에 느린 음높이 흔들림(drift)과 숨소리 잡음을 얹는다.
"""
import numpy as np

from dsp import (SR, adsr, bp, drift, drive, hp, karplus, lp, perc, saw, sine, square, tri, tv_lowpass,
                 vibrato, biquad)
from scipy import signal


def _n(sec):
    return max(1, int(sec * SR))


# ================================================================= 건반·패드·리드
def haze_bell(freq, dur, vel, rng, decay=3.2, bright=1.0, **_):
    """헤이즈 종 (공통 음색): FM 종 + 느린 음높이 흔들림 + 숨소리. 끝이 반음 아래로 살짝 처진다."""
    n = _n(dur + decay)
    t = np.arange(n) / SR
    f = drift(freq, n, rng, cents=9.0, rate=0.3)
    sag = 2.0 ** (-np.clip((t - 0.6) / 4.0, 0, 1) * 18 / 1200)        # 길게 울리면 음이 조금 처진다
    f = f * sag
    idx = (2.2 * bright) * np.exp(-t / 0.3) + 0.25 * bright
    ph = np.cumsum(f) / SR
    mod = np.sin(2 * np.pi * ph * 3.5)
    car = np.sin(2 * np.pi * ph + idx * mod)
    car2 = np.sin(2 * np.pi * ph * 2.0 * 1.003 + 0.6 * idx * np.sin(2 * np.pi * ph * 7.0)) * 0.25
    env = perc(n, decay, 0.002)
    breath = hp(rng.standard_normal(n), 2500) * np.exp(-t / 0.06) * 0.08
    x = (car + car2) * env + breath
    return x * vel * 0.5


def mist(freq, dur, vel, rng, center=900, **_):
    """안개 (공통 재료): 천천히 부풀었다 가라앉는 잡음 패드. 대역 중심이 느리게 떠돈다. 스테레오."""
    n = _n(dur + 1.5)
    t = np.arange(n) / SR
    out = []
    for ch in range(2):
        z = rng.standard_normal(n)
        sweep = center * 2 ** (0.8 * np.sin(2 * np.pi * t / max(dur, 1) + ch * 1.3 + rng.uniform(0, 6)))
        y = np.zeros(n)
        blk = 2048
        zi = np.zeros(2)
        for i in range(0, n, blk):
            b, a = biquad('bp', float(sweep[i]), 1.4)
            y[i:i + blk], zi = signal.lfilter(b, a, z[i:i + blk], zi=zi)
        out.append(y)
    env = np.sin(np.pi * np.clip(t / (dur + 1.5), 0, 1)) ** 1.5
    return np.stack(out) * env * vel * 0.5


def supersaw(freq, dur, vel, rng, voices=7, detune=14.0, cutoff=2200, attack=0.4, release=1.2, sustain=0.85,
             q=0.7, width=1.0, **_):
    """디튠 패드: 톱니 여러 개를 조금씩 어긋나게, 저역 필터. 목소리를 좌우로 벌린 스테레오."""
    n_gate = _n(dur)
    env = adsr(n_gate, attack, 0.6, sustain, release)
    n = len(env)
    out = np.zeros((2, n))
    for v in range(voices):
        c = (v / max(1, voices - 1) - 0.5) * 2 * detune
        x = saw(freq * 2 ** (c / 1200), n, rng.uniform())
        pan = (v / max(1, voices - 1) - 0.5) * 2 * width
        out[0] += x * np.cos((pan + 1) * np.pi / 4)
        out[1] += x * np.sin((pan + 1) * np.pi / 4)
    out = lp(out, cutoff, q) / np.sqrt(voices)
    out = hp(out, 120)
    return out * env * vel * 0.35


def warm_pad(freq, dur, vel, rng, cutoff=1100, attack=0.6, release=1.6, **_):
    """따뜻한 패드 (은신처): 톱니 둘 + 삼각, 낮은 필터, 느린 떨림."""
    n_gate = _n(dur)
    env = adsr(n_gate, attack, 0.8, 0.9, release)
    n = len(env)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    for ch, c in enumerate((-6.0, 6.0)):
        f = freq * 2 ** (c / 1200) * (1 + 0.0015 * np.sin(2 * np.pi * 0.25 * t + ch))
        out[ch] = saw(f, n, rng.uniform()) * 0.6 + tri(f * 0.5, n) * 0.5
    out = lp(out, cutoff, 0.6)
    trem = 1 + 0.08 * np.sin(2 * np.pi * 0.2 * t)
    return out * env * trem * vel * 0.32


def choir(freq, dur, vel, rng, vowel='a', attack=0.5, release=1.5, voices=5, **_):
    """합창 (탑·아크): 비브라토 걸린 톱니 여러 개를 모음 포먼트 대역 필터 셋에 통과. 스테레오."""
    form = {'a': ((800, 1.0), (1150, 0.6), (2900, 0.25)), 'o': ((450, 1.0), (800, 0.5), (2830, 0.15)),
            'u': ((325, 1.0), (700, 0.35), (2530, 0.1)), 'e': ((400, 1.0), (1600, 0.5), (2700, 0.3))}[vowel]
    n_gate = _n(dur)
    env = adsr(n_gate, attack, 0.5, 0.9, release)
    n = len(env)
    out = np.zeros((2, n))
    for v in range(voices):
        f = vibrato(freq * 2 ** (rng.uniform(-9, 9) / 1200), n, rate=rng.uniform(4.6, 5.6), cents=rng.uniform(10, 18),
                    delay=0.2, phase=rng.uniform(0, 6))
        x = saw(f, n, rng.uniform())
        pan = (v / max(1, voices - 1) - 0.5) * 1.4
        out[0] += x * np.cos((pan + 1) * np.pi / 4)
        out[1] += x * np.sin((pan + 1) * np.pi / 4)
    y = np.zeros_like(out)
    for fc, g in form:
        y += bp(out, fc, 5.0) * g
    y += lp(out, 300) * 0.15
    breath = bp(rng.standard_normal((2, n)), 2800, 0.8) * 0.02
    return (y + breath) * env * vel * 0.55 / np.sqrt(voices)


def organ(freq, dur, vel, rng, attack=0.08, release=0.8, **_):
    """오르간 (아크): 드로바 사인 합 + 느린 회전 떨림. 스테레오."""
    n_gate = _n(dur)
    env = adsr(n_gate, attack, 0.2, 1.0, release)
    n = len(env)
    t = np.arange(n) / SR
    bars = ((0.5, 0.6), (1, 1.0), (2, 0.6), (3, 0.35), (4, 0.3), (6, 0.12), (8, 0.1))
    x = sum(sine(freq * h, n, rng.uniform()) * g for h, g in bars if freq * h < 12000)
    rot = 2 * np.pi * 0.8 * t
    out = np.stack([x * (1 + 0.25 * np.sin(rot)), x * (1 + 0.25 * np.cos(rot))])
    return out * env * vel * 0.16


def epiano(freq, dur, vel, rng, release=0.5, **_):
    """전자 피아노 (FM): 몸통(비율 1) + 짧은 쇳소리(비율 14) + 좌우 떨림. 세게 칠수록 밝다."""
    decay = 2.8
    n_gate = _n(dur)
    n = n_gate + _n(release)
    t = np.arange(n) / SR
    idx = (0.4 + 1.6 * vel) * np.exp(-t / 0.5)
    ph = 2 * np.pi * freq * t
    body = np.sin(ph + idx * np.sin(ph))
    tine = np.sin(ph * 14.0) * np.exp(-t / 0.03) * 0.25 * vel
    env = np.exp(-t * 6.9 / decay) * (0.3 + 0.7 * np.exp(-t / 0.9))
    rel = np.ones(n)
    rel[n_gate:] = np.linspace(1, 0, n - n_gate) ** 2
    x = (body + tine) * env * rel
    trem = 2 * np.pi * 4.2 * t
    return np.stack([x * (1 + 0.18 * np.sin(trem)), x * (1 - 0.18 * np.sin(trem))]) * vel * 0.38


def pluck(freq, dur, vel, rng, bright=0.5, damp=0.996, tail=0.6, **_):
    """뜯는 줄 (Karplus-Strong)."""
    x = karplus(freq, dur + tail, rng, bright=bright * (0.6 + 0.4 * vel), damp=damp)
    n_gate = _n(dur)
    rel = np.ones(len(x))
    if len(x) > n_gate:
        rel[n_gate:] = np.exp(-np.arange(len(x) - n_gate) / (0.08 * SR))
    return x * rel * vel * 0.5


def music_box(freq, dur, vel, rng, **_):
    """오르골 (은신처): 사인 + 높은 비정수 배음 하나, 짧고 맑게."""
    n = _n(dur + 1.6)
    t = np.arange(n) / SR
    x = sine(freq, n) + sine(freq * 4.02, n) * 0.25 * np.exp(-t / 0.15) + sine(freq * 2, n) * 0.15
    return x * perc(n, 1.6, 0.001) * vel * 0.3


def blip(freq, dur, vel, rng, **_):
    """감시 단말 신호음 (타이틀): 사각파 짧은 소리, 끝을 둥글게."""
    n = _n(dur)
    x = square(freq, n, width=0.3) * 0.5 + sine(freq, n) * 0.5
    x = lp(x, 3000)
    env = np.minimum(1, np.arange(n) / (0.003 * SR)) * np.exp(-np.arange(n) / (0.09 * SR))
    tail = np.zeros(_n(0.05))
    return np.concatenate([x * env, tail]) * vel * 0.25


def lead(freq, dur, vel, rng, cutoff=2600, width=0.35, glide_from=None, attack=0.01, release=0.15, vib=14, **_):
    """리드: 펄스 + 톱니, 늦게 들어오는 비브라토, 필터."""
    n_gate = _n(dur)
    env = adsr(n_gate, attack, 0.25, 0.75, release)
    n = len(env)
    f = vibrato(freq, n, rate=5.4, cents=vib, delay=0.3)
    if glide_from:
        g = np.clip(np.arange(n) / (0.06 * SR), 0, 1)
        f = f * 2 ** ((1 - g) * np.log2(glide_from / freq))
    x = square(f, n, width=width) * 0.6 + saw(f * 1.004, n) * 0.4
    fenv = cutoff * (0.6 + 0.8 * np.exp(-np.arange(n) / (0.15 * SR)))
    x = tv_lowpass(x, fenv, 0.9)
    return x * env * vel * 0.28


def brass(freq, dur, vel, rng, cutoff=900, env_amt=2.5, attack=0.03, release=0.25, **_):
    """금관 비슷한 톱니 묶음 (보스): 필터가 늦게 열리는 어택. 스테레오."""
    n_gate = _n(dur)
    env = adsr(n_gate, attack, 0.3, 0.8, release)
    n = len(env)
    t = np.arange(n) / SR
    fenv = cutoff * (1 + env_amt * (1 - np.exp(-t / 0.06)) * np.exp(-t / 0.35))
    out = []
    for c in (-8, 8):
        x = saw(freq * 2 ** (c / 1200), n, rng.uniform()) + saw(freq * 2 ** (-c / 2400) * 0.5, n) * 0.4
        out.append(tv_lowpass(x, fenv, 1.0))
    return drive(np.stack(out) * env * vel * 0.3, 0.6)


def stab(freq, dur, vel, rng, cutoff=3000, **_):
    """현악 끊어치기 비슷한 짧은 디튠 톱니 (전투)."""
    return supersaw(freq, dur, vel, rng, voices=5, detune=18, cutoff=cutoff, attack=0.004, release=0.12, sustain=0.5)


def arp_saw(freq, dur, vel, rng, cutoff=1800, env_amt=3.0, decay=0.18, **_):
    """아르페지오 신스: 짧은 톱니 + 빠르게 닫히는 필터."""
    n_gate = _n(dur)
    env = adsr(n_gate, 0.002, decay, 0.2, 0.08)
    n = len(env)
    t = np.arange(n) / SR
    x = saw(freq, n, rng.uniform()) * 0.7 + square(freq * 0.5, n) * 0.3
    fenv = cutoff * (1 + env_amt * np.exp(-t / decay))
    return tv_lowpass(x, fenv, 1.4) * env * vel * 0.3


def glass(freq, dur, vel, rng, decay=2.0, **_):
    """유리 종 (탑): 높은 FM, 비정수 비율."""
    n = _n(dur + decay)
    t = np.arange(n) / SR
    ph = 2 * np.pi * freq * t
    x = np.sin(ph + 1.2 * np.exp(-t / 0.2) * np.sin(ph * 2.76)) + 0.3 * np.sin(ph * 5.4) * np.exp(-t / 0.3)
    return x * perc(n, decay, 0.001) * vel * 0.3


# ================================================================= 베이스
def sub(freq, dur, vel, rng, attack=0.01, release=0.15, harm=0.15, **_):
    """서브 베이스: 사인 + 약한 2배음."""
    n_gate = _n(dur)
    env = adsr(n_gate, attack, 0.3, 0.9, release)
    n = len(env)
    x = sine(freq, n) + sine(freq * 2, n) * harm
    return drive(x * 0.9, 0.3) * env * vel * 0.5


def saw_bass(freq, dur, vel, rng, cutoff=380, env_amt=4.0, decay=0.16, q=1.1, dirt=0.4, sub_mix=0.5, **_):
    """톱니 베이스: 필터 엔벨로프로 '뚝' 하고 열렸다 닫힌다 + 사각 서브."""
    n_gate = _n(dur)
    env = adsr(n_gate, 0.003, 0.25, 0.75, 0.06)
    n = len(env)
    t = np.arange(n) / SR
    x = saw(freq, n, rng.uniform()) + square(freq * 0.5, n) * 0.3
    fenv = cutoff * (1 + env_amt * vel * np.exp(-t / decay))
    x = tv_lowpass(x, fenv, q)
    x = drive(x * 0.8, dirt) + sine(freq, n) * sub_mix * 0.5
    return x * env * vel * 0.42


def reese(freq, dur, vel, rng, cutoff=700, dirt=1.4, **_):
    """보스 베이스: 디튠 톱니 둘이 맴돌며 찌그러짐, 아래에 사인."""
    n_gate = _n(dur)
    env = adsr(n_gate, 0.004, 0.3, 0.85, 0.08)
    n = len(env)
    t = np.arange(n) / SR
    x = saw(freq * 2 ** (-11 / 1200), n, rng.uniform()) + saw(freq * 2 ** (11 / 1200), n, rng.uniform())
    fenv = cutoff * (1 + 1.5 * np.exp(-t / 0.12)) * (1 + 0.25 * np.sin(2 * np.pi * 0.7 * t))
    x = drive(tv_lowpass(x * 0.6, fenv, 1.0), dirt) * 0.7 + sine(freq, n) * 0.6
    return x * env * vel * 0.4


def pluck_bass(freq, dur, vel, rng, **_):
    """뜯는 베이스 (슬럼): 어두운 Karplus-Strong + 사인 받침."""
    x = karplus(freq, dur + 0.3, rng, bright=0.15, damp=0.998) * 0.8
    n = len(x)
    x += sine(freq, n) * perc(n, dur + 0.3, 0.004) * 0.6
    rel = np.ones(n)
    g = _n(dur)
    if n > g:
        rel[g:] = np.exp(-np.arange(n - g) / (0.05 * SR))
    return x * rel * vel * 0.5


# ================================================================= 드럼·타악기 (잡음 기반)
def kick(freq, dur, vel, rng, f_start=150, f_end=46, sweep=0.045, decay=0.42, click=0.5, dirt=0.3, **_):
    """킥: 음높이가 빠르게 내려가는 사인 + 짧은 딸깍."""
    n = _n(decay + 0.05)
    t = np.arange(n) / SR
    f = f_end + (f_start - f_end) * np.exp(-t / sweep)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * perc(n, decay, 0.0005)
    clk = hp(rng.standard_normal(n), 1500) * np.exp(-t / 0.004) * click
    return drive(x + clk * 0.5, dirt) * vel * 0.9


def snare(freq, dur, vel, rng, tone=185, decay=0.22, noise_decay=0.18, snap=0.7, **_):
    """스네어: 몸통(사인 둘) + 대역 잡음(줄)."""
    n = _n(max(decay, noise_decay) + 0.1)
    t = np.arange(n) / SR
    body = (np.sin(2 * np.pi * tone * t * (1 + 0.3 * np.exp(-t / 0.01))) + 0.5 * np.sin(2 * np.pi * tone * 1.78 * t))
    body *= np.exp(-t / (decay * 0.25))
    z = rng.standard_normal(n)
    nz = hp(bp(z, 5000, 0.6) + lp(z, 9000) * 0.4, 1200) * perc(n, noise_decay, 0.0005)
    return (body * 0.5 + nz * snap) * vel * 0.55


def rim(freq, dur, vel, rng, **_):
    """림(테 치기): 높은 짧은 몸통 + 딸깍."""
    n = _n(0.08)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 1700 * t) * np.exp(-t / 0.006) + bp(rng.standard_normal(n), 3200, 2) * np.exp(-t / 0.01)
    return x * vel * 0.45


def clap(freq, dur, vel, rng, decay=0.25, **_):
    """박수: 잡음 덩이 네 번 + 꼬리."""
    n = _n(decay + 0.05)
    t = np.arange(n) / SR
    z = bp(rng.standard_normal(n), 1300, 1.2)
    env = np.zeros(n)
    for k, d in enumerate((0, 0.009, 0.019, 0.031)):
        env += np.where(t >= d, np.exp(-(t - d) / 0.006), 0) * (0.9 if k < 3 else 0)
    env += np.where(t >= 0.031, np.exp(-(t - 0.031) / (decay * 0.3)), 0)
    return z * env * vel * 0.6


def _metal_noise(n, rng, base=330):
    """808식 쇳소리: 비정수 비율 사각파 여섯."""
    ratios = (1.0, 1.4471, 1.6170, 1.9265, 2.5028, 2.6637)
    return sum(square(base * r * rng.uniform(0.995, 1.005), n) for r in ratios) / 6


def hat(freq, dur, vel, rng, decay=0.05, open_=False, tone=8000, **_):
    """하이햇: 쇳소리 + 고역 잡음. open_이면 길게."""
    d = 0.35 if open_ else decay
    n = _n(d + 0.02)
    m = _metal_noise(n, rng) * 0.6 + rng.standard_normal(n) * 0.5
    x = hp(bp(m, tone, 0.7), 6000)
    return x * perc(n, d, 0.0005) * vel * 0.35


def shaker(freq, dur, vel, rng, **_):
    """셰이커: 부드러운 잡음 알갱이."""
    n = _n(0.09)
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(t / 0.07, 0, 1)) ** 2
    return bp(rng.standard_normal(n), 7000, 1.0) * env * vel * 0.25


def crash(freq, dur, vel, rng, decay=2.2, **_):
    """크래시 심벌: 쇳소리 + 잡음, 길게. 스테레오."""
    n = _n(decay)
    out = []
    for _ch in range(2):
        m = _metal_noise(n, rng, base=rng.uniform(380, 460)) * 0.5 + rng.standard_normal(n)
        out.append(hp(m, 3500) * perc(n, decay, 0.001))
    return np.stack(out) * vel * 0.22


def tom(freq, dur, vel, rng, decay=0.5, **_):
    """탐: 음높이가 조금 내려가는 사인 + 가죽 잡음. freq로 음 높이."""
    freq = freq if freq > 20 else 120
    n = _n(decay)
    t = np.arange(n) / SR
    f = freq * (1 + 0.6 * np.exp(-t / 0.03))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * perc(n, decay, 0.001)
    x += lp(rng.standard_normal(n), 2000) * np.exp(-t / 0.015) * 0.3
    return x * vel * 0.6


def boom(freq, dur, vel, rng, decay=2.5, **_):
    """큰북·충격 (보스·아크): 아주 낮은 사인 내리꽂기 + 굵은 잡음 꼬리. 스테레오."""
    n = _n(decay)
    t = np.arange(n) / SR
    f = 32 + 90 * np.exp(-t / 0.08)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * perc(n, decay, 0.001)
    nz = lp(rng.standard_normal((2, n)), 700) * perc(n, decay * 0.5, 0.002) * 0.4
    return drive(body + nz, 0.5) * vel * 0.8


def timpani(freq, dur, vel, rng, decay=1.6, **_):
    """팀파니: 조율된 북, 배음이 조금 어긋남."""
    freq = freq if freq > 20 else 73.4
    n = _n(decay)
    t = np.arange(n) / SR
    f = freq * (1 + 0.05 * np.exp(-t / 0.05))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.5 * np.sin(ph * 1.504) * np.exp(-t / 0.4) + 0.3 * np.sin(ph * 1.742) * np.exp(-t / 0.25)
    x += lp(rng.standard_normal(n), 1500) * np.exp(-t / 0.02) * 0.3
    return x * perc(n, decay, 0.002) * vel * 0.55


def anvil(freq, dur, vel, rng, decay=0.9, **_):
    """쇠 두드림 (공장): 비정수 FM + 딸깍. freq로 쇳덩이 크기."""
    freq = freq if freq > 20 else 700
    n = _n(decay)
    t = np.arange(n) / SR
    ph = 2 * np.pi * freq * t
    x = (np.sin(ph + 2.5 * np.exp(-t / 0.05) * np.sin(ph * 2.76)) + 0.6 * np.sin(ph * 4.07) * np.exp(-t / 0.2)
         + 0.4 * np.sin(ph * 6.3) * np.exp(-t / 0.08))
    x += hp(rng.standard_normal(n), 3000) * np.exp(-t / 0.004) * 0.5
    return x * perc(n, decay, 0.0005) * vel * 0.3


def piston(freq, dur, vel, rng, **_):
    """피스톤 (공장): 둔한 쿵 + '칙' 하는 증기."""
    n = _n(0.35)
    t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * (60 + 80 * np.exp(-t / 0.02)) * t) * np.exp(-t / 0.07)
    chuff = bp(rng.standard_normal(n), 2500, 0.8) * np.clip((t - 0.03) / 0.01, 0, 1) * np.exp(-np.maximum(t - 0.03, 0) / 0.06)
    return (thud * 0.8 + chuff * 0.5) * vel * 0.5


def steam(freq, dur, vel, rng, **_):
    """증기 (공장): 부풀었다 빠지는 고역 잡음. 스테레오."""
    n = _n(dur + 0.3)
    t = np.arange(n) / SR
    env = np.clip(t / 0.05, 0, 1) * np.exp(-t / max(dur, 0.1) * 2.0)
    return hp(rng.standard_normal((2, n)), 3500) * env * vel * 0.15


def riser(freq, dur, vel, rng, f0=300, f1=6000, **_):
    """상승음 (구간 넘어가기): 필터가 열리며 커지는 잡음. 스테레오."""
    n = _n(dur + 0.1)
    t = np.arange(n) / SR
    k = np.clip(t / dur, 0, 1)
    cut = f0 * (f1 / f0) ** k
    out = np.stack([tv_lowpass(rng.standard_normal(n), cut, 2.0, block=256) for _ in range(2)])
    env = k ** 2 * np.where(t < dur, 1, np.exp(-(t - dur) / 0.03))
    return out * env * vel * 0.25


def reverse_swell(freq, dur, vel, rng, **_):
    """거꾸로 부푸는 종 (구간 앞): 헤이즈 종을 뒤집어 커지게."""
    x = haze_bell(freq, 0.05, 1.0, rng, decay=dur)[: _n(dur)]
    return x[::-1] * vel


def crackle(freq, dur, vel, rng, density=18, **_):
    """화로 장작 소리 (은신처): 드문드문 딱딱 + 낮은 웅웅."""
    n = _n(dur + 0.2)
    x = np.zeros(n)
    count = int(density * dur)
    for _i in range(count):
        p = rng.integers(0, n - 400)
        m = rng.integers(30, 300)
        x[p:p + m] += rng.standard_normal(m) * np.exp(-np.arange(m) / (m / 4)) * rng.uniform(0.2, 1.0)
    x = bp(x, 3000, 0.7)
    rumble = lp(rng.standard_normal(n), 180) * 0.3
    t = np.arange(n) / SR
    env = np.clip(t / 0.5, 0, 1) * np.clip((dur + 0.2 - t) / 0.5, 0, 1)
    return (x + rumble) * env * vel * 0.3


def drip(freq, dur, vel, rng, **_):
    """물방울 (슬럼): 음높이가 위로 휘는 짧은 사인."""
    n = _n(0.18)
    t = np.arange(n) / SR
    f = freq * (1 + 1.2 * (1 - np.exp(-t / 0.02)))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035)
    return x * vel * 0.35


def wind(freq, dur, vel, rng, **_):
    """바람 (탑): 넓게 휘도는 잡음. 스테레오."""
    return mist(freq, dur, vel, rng, center=550) * 0.8


INSTRUMENTS = {k: v for k, v in dict(globals()).items() if callable(v) and not k.startswith('_')
               and getattr(v, '__module__', '') == __name__}
