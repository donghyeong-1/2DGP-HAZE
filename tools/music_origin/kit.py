"""N-00 곡의 악기 (Z1, 2026-12-14). 녹음 재료(materials.py)를 악기로 쓰고, 합성 악기(music_v3/instruments.py)와 겹친다.

순수 덧셈 합성만으로는 옛 곡과 같은 소리가 난다(측정: 저음 때림 6.7dB, 8kHz 위 1.7%, 좌우 상관 0.68~0.87).
그래서 여기 악기는 녹음의 때리는 순간과 쇳소리 배음을 쓰고, 목소리마다 좌우를 다르게 그린다.

악기 함수: f(freq, dur, vel, rng, **kw) -> 모노 (n,) 또는 스테레오 (2, n). (music_v3와 같은 약속)
"""
import numpy as np

import instruments as I
from dsp import SR, adsr, bp, drive, hp, lp, perc, saw, sine, tv_lowpass, vibrato
import materials as M


def _n(sec):
    return max(1, int(sec * SR))


def _resample(x, ratio):
    """ratio > 1이면 음이 높아지고 짧아진다 (선형 보간, 재료가 짧아 충분하다)."""
    if abs(ratio - 1.0) < 1e-4:
        return x.copy()
    n = int(len(x) / ratio)
    return np.interp(np.arange(n) * ratio, np.arange(len(x)), x)


def sample(freq, dur, vel, rng, mat='anvil', semis=0.0, base_hz=None, jitter=12.0, lp_hz=None, hp_hz=None, cut=None,
           reverse=False, gain=1.0, **_):
    """녹음 재료 한 번 치기. base_hz를 주면 freq에 맞춰 음 높이를 바꾸고, 아니면 semis만큼. jitter(센트)로 칠 때마다 조금씩 다르게."""
    x = M.load(mat)
    if reverse:
        x = x[::-1]
    st = semis + rng.uniform(-1, 1) * jitter / 100.0
    if base_hz and freq > 20:
        st += 12 * np.log2(freq / base_hz)
    y = _resample(x, 2 ** (st / 12))
    if cut:
        k = _n(cut)
        if len(y) > k:
            y = y[:k] * np.concatenate([np.ones(max(0, k - _n(0.03))), np.linspace(1, 0, min(k, _n(0.03)))])
    if hp_hz:
        y = hp(y, hp_hz)
    if lp_hz:
        y = lp(y, lp_hz)
    return y * vel * gain


def iron_drum(freq, dur, vel, rng, pitch=62.0, decay=0.75, door=0.55, **_):
    """철문 북 (큰북 합주): 합성 북 몸통(음이 내려앉는 사인) + 가죽 잡음 + 감옥 쇠문 녹음을 낮춰 겹친다. 스테레오(몸통 가운데, 쇠문 좌우 어긋남)."""
    pitch = pitch * 2 ** (rng.uniform(-0.3, 0.3) / 12)
    n = _n(decay + 0.1)
    t = np.arange(n) / SR
    f = pitch * (1 + 1.1 * np.exp(-t / 0.025))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * perc(n, decay, 0.0008)
    skin = bp(rng.standard_normal(n), 380, 0.9) * np.exp(-t / 0.03) * 0.6
    slap = hp(rng.standard_normal(n), 2500) * np.exp(-t / 0.006) * 0.6
    mono = drive(body * 1.1 + skin + slap, 0.5)
    d = sample(0, 0, 1.0, rng, 'door', semis=-4 + rng.uniform(-1, 1), lp_hz=6000, jitter=0)
    m = min(len(d), n)
    out = np.stack([mono.copy(), mono.copy()])
    k = int(0.006 * SR)                                         # 쇠문 소리는 오른쪽을 6ms 늦게 (넓게)
    out[0, :m] += d[:m] * door
    out[1, k:m] += d[:m - k] * door * 0.9
    return out * vel * 0.75


def iron_boom(freq, dur, vel, rng, **_):
    """구간 첫 박의 큰 울림: 합성 붐 + 쇠 통로 아래 폭발 녹음(48Hz 몸통)."""
    b = I.boom(0, 0, 1.0, rng, decay=2.8)
    c = sample(0, 0, 1.0, rng, 'catwalk', semis=-2, jitter=0)
    n = max(b.shape[1], len(c))
    out = np.zeros((2, n))
    out[:, :b.shape[1]] += b * 0.8
    out[0, :len(c)] += c * 0.9
    out[1, :len(c)] += c * 0.9
    return out * vel


def snare_iron(freq, dur, vel, rng, **_):
    """스네어: 합성 스네어 + 갑옷 깨지는 녹음(쇳소리 껍질)."""
    s = I.snare(0, 0, 1.0, rng, tone=175, decay=0.3, noise_decay=0.22, snap=0.9)
    a = sample(0, 0, 1.0, rng, 'armor', semis=rng.uniform(-1.5, 0.5), hp_hz=600, jitter=0)
    n = max(len(s), len(a))
    out = np.zeros(n)
    out[:len(s)] += s
    out[:len(a)] += a * 0.55
    return out * vel


def ens(fn):
    """같은 악기를 두 번(다른 난수) 그려 왼·오에 따로: 합주처럼 넓게."""
    def f(freq, dur, vel, rng, **kw):
        a = fn(freq, dur, vel, rng, **kw)
        b = fn(freq * 2 ** (rng.uniform(-4, 4) / 1200), dur, vel, rng, **kw)
        if a.ndim == 2:
            a = a.mean(axis=0)
        if b.ndim == 2:
            b = b.mean(axis=0)
        n = max(len(a), len(b))
        out = np.zeros((2, n))
        out[0, :len(a)] = a
        out[1, :len(b)] = b
        m = out.mean(axis=0)
        return np.stack([m * 0.3 + out[0] * 0.7, m * 0.3 + out[1] * 0.7]) * 1.1
    f.__name__ = 'ens_' + fn.__name__
    return f


def cello(freq, dur, vel, rng, cutoff=1400, attack=0.09, release=0.35, **_):
    """첼로 비슷한 활 소리: 톱니 둘(살짝 어긋남) + 늦게 걸리는 비브라토 + 활 잡음, 몸통 공명(대역 둘)."""
    n_gate = _n(dur)
    env = adsr(n_gate, attack, 0.4, 0.85, release)
    n = len(env)
    f = vibrato(freq, n, rate=rng.uniform(4.8, 5.6), cents=16, delay=0.35, phase=rng.uniform(0, 6))
    x = saw(f, n, rng.uniform()) + saw(f * 1.0035, n, rng.uniform()) * 0.7
    x = tv_lowpass(x, cutoff * (0.7 + 0.6 * np.exp(-np.arange(n) / (0.2 * SR))), 0.8)
    x = x + bp(x, 280, 1.5) * 0.8 + bp(x, 900, 2.0) * 0.4
    bow = bp(rng.standard_normal(n), 2200, 0.7) * 0.05 * np.exp(-np.arange(n) / (0.15 * SR))
    return (x + bow) * env * vel * 0.22


cello_ens = ens(cello)


def strings(freq, dur, vel, rng, cutoff=2600, attack=0.25, release=0.9, **_):
    """현악 패드: 넓게 벌린 디튠 톱니(목소리마다 좌우 다르게)."""
    return I.supersaw(freq, dur, vel, rng, voices=8, detune=17, cutoff=cutoff, attack=attack, release=release, width=1.0)


def spiccato(freq, dur, vel, rng, cutoff=3200, **_):
    """현악 짧게 끊기 (16분음표 동기): 디튠 톱니 + 빠른 필터, 활 잡음. 스테레오."""
    out = I.supersaw(freq, min(dur, 0.09), vel, rng, voices=4, detune=12, cutoff=cutoff, attack=0.003, release=0.09,
                     sustain=0.6, width=0.8)
    n = out.shape[1]
    scr = bp(rng.standard_normal((2, n)), 3000, 1.0) * np.exp(-np.arange(n) / (0.012 * SR)) * 0.08
    return out + scr


def crystal(freq, dur, vel, rng, **_):
    """결정 튕김: 녹음된 결정 소리(697Hz 근처)를 음 높이에 맞추고 FM 종을 살짝 겹친다."""
    s = sample(freq, dur, 1.0, rng, 'crystal', base_hz=697.0, jitter=4)
    g = I.glass(freq, 0, 1.0, rng, decay=0.9)
    n = max(len(s), len(g))
    out = np.zeros(n)
    out[:len(s)] += s * 0.9
    out[:len(g)] += g * 0.6
    return out * vel


def crash_glass(freq, dur, vel, rng, **_):
    """절정의 심벌: 합성 크래시 + 유리 깨짐 녹음."""
    c = I.crash(0, 0, 1.0, rng, decay=2.6)
    g = sample(0, 0, 1.0, rng, 'glass', semis=-3, hp_hz=1500, jitter=0)
    n = max(c.shape[1], len(g))
    out = np.zeros((2, n))
    out[:, :c.shape[1]] += c
    k = int(0.009 * SR)
    out[0, :len(g)] += g * 0.35
    out[1, k:len(g)] += g[:len(g) - k] * 0.35
    return out * vel


def low_drone(freq, dur, vel, rng, attack=0.4, release=1.2, **_):
    """바닥 지속음: 사인 + 아주 약한 3배음, 천천히 숨 쉬는 크기."""
    n_gate = _n(dur)
    env = adsr(n_gate, attack, 0.5, 0.95, release)
    n = len(env)
    t = np.arange(n) / SR
    x = sine(freq, n) + 0.18 * sine(freq * 2, n) + 0.06 * sine(freq * 3, n)
    x *= 1 + 0.12 * np.sin(2 * np.pi * 0.23 * t + rng.uniform(0, 6))
    return drive(x * 0.8, 0.4) * env * vel * 0.5


def bass_iron(freq, dur, vel, rng, **_):
    """8분음표 베이스: 톱니 베이스(필터가 뚝 열림) + 사인 서브."""
    a = I.saw_bass(freq, dur, 1.0, rng, cutoff=420, env_amt=4.5, decay=0.14, dirt=0.7, sub_mix=0.6)
    s = I.sub(freq, dur, 1.0, rng, release=0.06)
    n = max(len(a), len(s))
    out = np.zeros(n)
    out[:len(a)] += a
    out[:len(s)] += s * 0.7
    return out * vel


def wind_bed(L, rng, xfade=2.0):
    """곡 길이 L만큼 바람을 이어 붙인다 (원형: 끝이 처음으로 이어지게 겹쳐 더한다). 왼·오는 다른 자리에서."""
    w = M.load('wind')
    seg = len(w)
    xf = int(xfade * SR)
    hop = seg - xf
    out = np.zeros((2, L + seg))
    win = np.ones(seg)
    win[:xf] = np.sin(np.linspace(0, np.pi / 2, xf)) ** 2
    win[-xf:] = np.cos(np.linspace(0, np.pi / 2, xf)) ** 2
    for ch in range(2):
        pos = int(rng.uniform(0, hop)) - seg
        while pos < L:
            src = np.roll(w, int(rng.uniform(0, seg))) if ch else w
            i = pos % L
            m = seg
            out[ch, i:i + m] += src * win
            pos += hop
    return out
