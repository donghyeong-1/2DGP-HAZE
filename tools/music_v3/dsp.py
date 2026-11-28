"""배경음악 v3의 신호 처리 도구 (S5, 2026-11-29). 외부 음원 없이 numpy·scipy로 소리를 만든다.

- 발진기: 띠 제한 톱니·사각(PolyBLEP), 사인, 잡음
- 엔벨로프: ADSR (지수 감쇠)
- 필터: RBJ 바이쿼드(저역·고역·대역·피킹·셸프), 시간에 따라 바뀌는 저역 필터(블록 단위)
- 반복 곡용 처리: 접기(fold), 원형 지연·원형 합성곱 잔향 — 곡 끝이 처음으로 이음매 없이 이어진다
- 마스터: 미리 보기 리미터, 크기 재기(BS.1770 비슷한 K 가중 LUFS)
"""
import numpy as np
from scipy import signal

SR = 44100


def midi_hz(m):
    return 440.0 * 2.0 ** ((np.asarray(m, dtype=float) - 69.0) / 12.0)


def db(x):
    return 10.0 ** (x / 20.0)


# ---------------------------------------------------------------- 발진기
def _phase(freq, n, phase0=0.0):
    f = np.broadcast_to(np.asarray(freq, dtype=float), (n,))
    inc = f / SR
    ph = (phase0 + np.cumsum(inc) - inc[0]) % 1.0
    return ph, inc


def _blep(t, dt):
    out = np.zeros_like(t)
    a = t < dt
    x = t[a] / dt[a]
    out[a] = x + x - x * x - 1.0
    b = t > 1.0 - dt
    x = (t[b] - 1.0) / dt[b]
    out[b] = x * x + x + x + 1.0
    return out


def saw(freq, n, phase0=0.0):
    ph, dt = _phase(freq, n, phase0)
    return 2.0 * ph - 1.0 - _blep(ph, dt)


def square(freq, n, phase0=0.0, width=0.5):
    ph, dt = _phase(freq, n, phase0)
    out = np.where(ph < width, 1.0, -1.0)
    out += _blep(ph, dt)
    out -= _blep((ph + 1.0 - width) % 1.0, dt)
    return out


def sine(freq, n, phase0=0.0):
    ph, _ = _phase(freq, n, phase0)
    return np.sin(2 * np.pi * ph)


def tri(freq, n, phase0=0.0):
    ph, _ = _phase(freq, n, phase0)
    return 4.0 * np.abs(ph - 0.5) - 1.0


def vibrato(base_hz, n, rate=5.0, cents=12.0, delay=0.25, phase=0.0):
    """늦게 들어오는 비브라토가 걸린 주파수 배열."""
    t = np.arange(n) / SR
    depth = np.clip((t - delay) / 0.4, 0.0, 1.0) * cents
    return base_hz * 2.0 ** (depth * np.sin(2 * np.pi * rate * t + phase) / 1200.0)


def drift(base_hz, n, rng, cents=8.0, rate=0.35):
    """헤이즈의 흔들림: 느리게 떠도는 음높이 (공통 음색 재료)."""
    t = np.arange(n) / SR
    p1, p2 = rng.uniform(0, 2 * np.pi, 2)
    w = np.sin(2 * np.pi * rate * t + p1) * 0.7 + np.sin(2 * np.pi * rate * 1.73 * t + p2) * 0.3
    return base_hz * 2.0 ** (cents * w / 1200.0)


# ---------------------------------------------------------------- 엔벨로프
def adsr(n_gate, a=0.005, d=0.1, s=0.7, r=0.2, curve=4.0):
    """게이트 n_gate 샘플 + 릴리스. 길이 n_gate + r초."""
    na = max(1, int(a * SR))
    nr = max(1, int(r * SR))
    n = n_gate + nr
    env = np.empty(n)
    t = np.arange(n_gate)
    att = np.clip(t / na, 0, 1)
    dec = s + (1 - s) * np.exp(-np.maximum(t - na, 0) / max(1.0, d * SR / curve))
    env[:n_gate] = np.where(t < na, att, dec)
    last = env[n_gate - 1] if n_gate > 0 else 0.0
    env[n_gate:] = last * np.exp(-np.arange(nr) / (nr / 6.0))
    env[n_gate:] *= np.linspace(1, 0, nr) ** 0.5
    return env


def perc(n, decay, attack=0.001):
    """타악기형: 짧은 어택 + 지수 감쇠 (decay = -60dB까지 걸리는 초)."""
    t = np.arange(n) / SR
    env = np.exp(-6.9 * t / max(decay, 1e-4))
    na = max(1, int(attack * SR))
    env[:na] *= np.linspace(0, 1, na)
    return env


# ---------------------------------------------------------------- 필터
def biquad(kind, f0, q=0.707, gain_db=0.0):
    f0 = min(max(f0, 10.0), SR * 0.49)
    w0 = 2 * np.pi * f0 / SR
    cw, sw = np.cos(w0), np.sin(w0)
    alpha = sw / (2 * q)
    A = 10 ** (gain_db / 40)
    if kind == 'lp':
        b = [(1 - cw) / 2, 1 - cw, (1 - cw) / 2]; a = [1 + alpha, -2 * cw, 1 - alpha]
    elif kind == 'hp':
        b = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2]; a = [1 + alpha, -2 * cw, 1 - alpha]
    elif kind == 'bp':
        b = [alpha, 0, -alpha]; a = [1 + alpha, -2 * cw, 1 - alpha]
    elif kind == 'peak':
        b = [1 + alpha * A, -2 * cw, 1 - alpha * A]; a = [1 + alpha / A, -2 * cw, 1 - alpha / A]
    elif kind == 'ls':
        sq = 2 * np.sqrt(A) * alpha
        b = [A * ((A + 1) - (A - 1) * cw + sq), 2 * A * ((A - 1) - (A + 1) * cw), A * ((A + 1) - (A - 1) * cw - sq)]
        a = [(A + 1) + (A - 1) * cw + sq, -2 * ((A - 1) + (A + 1) * cw), (A + 1) + (A - 1) * cw - sq]
    elif kind == 'hs':
        sq = 2 * np.sqrt(A) * alpha
        b = [A * ((A + 1) + (A - 1) * cw + sq), -2 * A * ((A - 1) + (A + 1) * cw), A * ((A + 1) + (A - 1) * cw - sq)]
        a = [(A + 1) - (A - 1) * cw + sq, 2 * ((A - 1) - (A + 1) * cw), (A + 1) - (A - 1) * cw - sq]
    else:
        raise ValueError(kind)
    b = np.array(b) / a[0]
    a = np.array(a) / a[0]
    return b, a


def filt(x, kind, f0, q=0.707, gain_db=0.0):
    b, a = biquad(kind, f0, q, gain_db)
    return signal.lfilter(b, a, x, axis=-1)


def lp(x, f0, q=0.707):
    return filt(x, 'lp', f0, q)


def hp(x, f0, q=0.707):
    return filt(x, 'hp', f0, q)


def bp(x, f0, q=1.0):
    return filt(x, 'bp', f0, q)


def tv_lowpass(x, cutoff, q=0.8, block=32):
    """시간에 따라 바뀌는 저역 필터 (cutoff는 샘플마다의 배열). 블록마다 계수를 바꾸고 상태를 이어 간다."""
    x = np.asarray(x, dtype=float)
    cutoff = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    y = np.empty_like(x)
    zi = np.zeros(2)
    for i in range(0, len(x), block):
        b, a = biquad('lp', float(cutoff[i]), q)
        y[i:i + block], zi = signal.lfilter(b, a, x[i:i + block], zi=zi)
    return y


def drive(x, amount=1.0):
    """부드러운 포화 (tanh). amount가 클수록 찌그러진다. 크기는 대략 유지."""
    if amount <= 0:
        return x
    return np.tanh(x * (1 + amount)) / np.tanh(1 + amount)


# ---------------------------------------------------------------- 뜯는 줄 (Karplus-Strong)
def karplus(freq, dur, rng, bright=0.5, damp=0.996, pick=0.2):
    """Karplus-Strong. 정확한 음높이를 위해 정수 주기가 되는 표본율로 만든 뒤 SR로 다시 맞춘다."""
    period = SR / freq
    N = max(2, int(np.floor(period - 0.5)))
    sr2 = freq * (N + 0.5)
    n2 = int(dur * sr2) + 1
    burst = rng.standard_normal(N)
    burst = signal.lfilter(*biquad('lp', 400 + bright * 9000, 0.6), burst)
    k = max(1, int(pick * N))                              # 뜯는 자리: 빗살(comb)로 배음 빼기
    burst[k:] -= burst[:-k] * 0.8
    burst /= np.max(np.abs(burst)) + 1e-9
    x = np.zeros(n2)
    x[:N] = burst
    g = damp ** (440.0 / max(freq, 40.0)) if damp < 1 else damp
    a = np.zeros(N + 2)
    a[0] = 1.0
    a[N] = -0.5 * g
    a[N + 1] = -0.5 * g
    y = signal.lfilter([1.0], a, x)
    t_src = np.arange(n2) / sr2
    t_dst = np.arange(int(dur * SR)) / SR
    return np.interp(t_dst, t_src, y)


# ---------------------------------------------------------------- 반복 곡용 처리
def fold(x, L):
    """L보다 긴 버퍼(꼬리 포함)를 길이 L로 접는다: 끝에서 넘친 꼬리가 처음에 더해져 반복이 이어진다."""
    if x.shape[-1] <= L:
        out = np.zeros(x.shape[:-1] + (L,))
        out[..., :x.shape[-1]] = x
        return out
    out = x[..., :L].copy()
    i = L
    while i < x.shape[-1]:
        seg = x[..., i:i + L]
        out[..., :seg.shape[-1]] += seg
        i += L
    return out


def circ_filter(x, b, a):
    """주기 신호에 IIR 필터: 한 바퀴 미리 돌려 정상 상태로 만든 뒤 두 번째 바퀴를 쓴다."""
    L = x.shape[-1]
    y = signal.lfilter(b, a, np.concatenate([x, x], axis=-1), axis=-1)
    return y[..., L:]


def circ_eq(x, kind, f0, q=0.707, gain_db=0.0):
    b, a = biquad(kind, f0, q, gain_db)
    return circ_filter(x, b, a)


def circ_convolve(x, ir):
    """원형 합성곱 (FFT). x: (L,), ir: (m,) m <= L."""
    L = x.shape[-1]
    n = 1 << int(np.ceil(np.log2(L + len(ir))))
    y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)
    return fold(y[:L + len(ir)], L)


def reverb_ir(rng, seconds=2.4, predelay=0.02, damp_hz=5000, low_rt_mul=1.25, width=1.0, early=True):
    """코드로 만든 잔향 응답 (스테레오). 잡음 x 지수 감쇠, 높은 대역일수록 빨리 사라진다. 에너지 1로 맞춤."""
    n = int((seconds * 1.15 + predelay) * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    for ch in range(2):
        noise = rng.standard_normal(n)
        lo = lp(noise, 450)
        hi = hp(noise, 3500)
        mid = noise - lo - hi
        rt = seconds
        late = (lo * np.exp(-6.9 * t / (rt * low_rt_mul)) + mid * np.exp(-6.9 * t / rt)
                + hi * np.exp(-6.9 * t / (rt * 0.45)))
        late = lp(late, damp_hz)
        fade_in = np.clip((t - predelay) / 0.03, 0, 1)
        late *= fade_in
        if early:
            for _ in range(10):                                     # 초기 반사
                d = predelay * 0.4 + rng.uniform(0.003, predelay + 0.04)
                i = int(d * SR)
                if i < n:
                    late[i] += rng.uniform(-1, 1) * 6.0 * np.exp(-d * 18)
        out[ch] = late
    m = out.mean(axis=0, keepdims=True)
    out = m + (out - m) * width
    out /= np.sqrt(np.sum(out ** 2) / 2) + 1e-9
    return out


def stereo_reverb(x2, ir2):
    """스테레오 입력(2, L)에 스테레오 잔향 (원형). 왼·오 입력을 섞어 넣는다."""
    mono_l = x2[0] * 0.7 + x2[1] * 0.3
    mono_r = x2[1] * 0.7 + x2[0] * 0.3
    return np.stack([circ_convolve(mono_l, ir2[0]), circ_convolve(mono_r, ir2[1])])


def pingpong_delay(x2, delay_sec, feedback=0.4, taps=6, tone_hz=3500):
    """원형(np.roll) 핑퐁 딜레이. 메아리마다 조금씩 어두워진다."""
    out = np.zeros_like(x2)
    d = int(delay_sec * SR)
    mono = (x2[0] + x2[1]) * 0.5
    cur = mono
    b, a = biquad('lp', tone_hz, 0.6)
    for k in range(1, taps + 1):
        cur = circ_filter(cur, b, a)
        ch = (k + 1) % 2
        out[ch] += np.roll(cur, d * k) * feedback ** (k - 1)
    return out


def pan_gains(pan):
    """pan -1(왼쪽) ~ 1(오른쪽), 등전력."""
    ang = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    return np.cos(ang), np.sin(ang)


# ---------------------------------------------------------------- 마스터
def limiter(x2, ceiling_db=-1.8, lookahead=0.004, release=0.08):
    """주기 신호용 미리 보기 리미터: 필요한 감쇠의 최솟값을 넓혀 잡고 이동 평균으로 부드럽게 (최댓값을 넘지 않는다)."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    L = x2.shape[-1]
    ceil = db(ceiling_db)
    peak = np.max(np.abs(x2), axis=0)
    need = np.minimum(1.0, ceil / np.maximum(peak, 1e-9))
    w = max(3, int(lookahead * SR) | 1)
    tiled = np.concatenate([need, need, need])
    g = minimum_filter1d(tiled, size=2 * w + 1, mode='wrap')
    g = uniform_filter1d(g, size=w, mode='wrap')
    rw = max(3, int(release * SR))
    g2 = minimum_filter1d(g, size=rw, mode='wrap')               # 풀림을 느리게: 긴 창의 최소값을 평균
    g2 = uniform_filter1d(g2, size=rw, mode='wrap')
    g = np.minimum(g, g2 * 0.35 + g * 0.65)
    g = g[L:2 * L]
    y = x2 * g
    return np.clip(y, -ceil, ceil)


def k_weight(x):
    b1, a1 = biquad('hs', 1681.0, 0.707, 4.0)
    b2, a2 = biquad('hp', 38.0, 0.5)
    return signal.lfilter(b2, a2, signal.lfilter(b1, a1, x, axis=-1), axis=-1)


def loudness(x2):
    """BS.1770 비슷한 통합 크기(LUFS 근사). x2: (2, n) 또는 (n,)."""
    x2 = np.atleast_2d(x2)
    k = k_weight(x2)
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    ms = []
    for i in range(0, k.shape[-1] - blk, hop):
        ms.append(np.sum(np.mean(k[:, i:i + blk] ** 2, axis=-1)))
    ms = np.array(ms) if ms else np.array([np.sum(np.mean(k ** 2, axis=-1))])
    lk = -0.691 + 10 * np.log10(ms + 1e-12)
    ms = ms[lk > -70]
    if len(ms) == 0:
        return -70.0
    rel = -0.691 + 10 * np.log10(np.mean(ms)) - 10
    lk = -0.691 + 10 * np.log10(ms + 1e-12)
    return float(-0.691 + 10 * np.log10(np.mean(ms[lk > rel]) + 1e-12))


def rms_db(x):
    return float(20 * np.log10(np.sqrt(np.mean(np.asarray(x) ** 2)) + 1e-12))


def peak_db(x):
    return float(20 * np.log10(np.max(np.abs(x)) + 1e-12))
