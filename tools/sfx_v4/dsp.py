"""효과음 v4 합성 도구 (S4, 2026-11-29). 외부 음원 없이 numpy·scipy로 소리를 바닥부터 만든다.

모든 함수는 모노 float64 배열(-1~1, 44.1kHz)을 돌려준다. 난수는 함수에 rng(numpy Generator)를 넘겨 쓴다:
소리마다 이름으로 고정한 rng(make_rng)를 써서 하나를 고쳐도 다른 소리가 바뀌지 않는다.

들어 있는 것
- 기본: zeros, seconds, place(겹치기), env_ad/env_exp/env_points(크기 모양), fade
- 발진기: sine_sweep(음 높이를 쓸어 가는 사인), saw/square(띠 제한 없는 단순형), fm(주파수 변조 벨·삑)
- 잡음: white, pink, brown, crackle(불규칙한 짧은 딱딱 소리 열)
- 필터: lowpass/highpass/bandpass(버터워스), peak(봉우리), sweep_bandpass/sweep_lowpass(시간에 따라 쓸기, 블록마다 계수 교체)
- 몸 울림: modal(감쇠가 다른 부분음 여러 개 = 쇠·유리·나무의 울림), karplus(줄·쇠사슬 고리), formant(목소리 모음)
- 마무리: saturate(포화), compress(압축), reverb(합성 임펄스 응답으로 만든 잔향)
"""
import zlib

import numpy as np
from scipy import signal

RATE = 44100


# ----- 기본 -----
def make_rng(*keys):
    """이름(과 변주 번호)으로 고정한 난수. 같은 이름이면 늘 같은 소리."""
    seed = zlib.crc32('|'.join(str(k) for k in keys).encode('utf-8'))
    return np.random.default_rng(seed)


def n_of(sec):
    return max(1, int(round(sec * RATE)))


def zeros(sec):
    return np.zeros(n_of(sec))


def seconds(x):
    return len(x) / RATE


def tvec(sec_or_n):
    n = sec_or_n if isinstance(sec_or_n, (int, np.integer)) else n_of(sec_or_n)
    return np.arange(n) / RATE


def place(total, part, at=0.0, gain=1.0):
    """total(배열)의 at초 자리에 part를 더한다(넘치는 끝은 자른다). total을 돌려준다."""
    i = int(round(at * RATE))
    if i >= len(total) or len(part) == 0:
        return total
    j = min(len(total), i + len(part))
    total[i:j] += part[:j - i] * gain
    return total


def mix(sec, *parts):
    """(소리, 시각, 크기) 여러 개를 길이 sec 배열에 겹친다."""
    out = zeros(sec)
    for p in parts:
        if not isinstance(p, tuple):
            p = (p,)
        x, at, g = (tuple(p) + (0.0, 1.0)[len(p) - 1:])[:3]
        place(out, x, at, g)
    return out


def db(v):
    return 10 ** (v / 20.0)


def env_exp(n_or_sec, tau, attack=0.0005):
    """짧게 솟고 시간 상수 tau(초)로 줄어드는 모양."""
    t = tvec(n_or_sec)
    a = np.clip(t / max(attack, 1e-6), 0, 1) if attack > 0 else np.ones_like(t)
    return a * np.exp(-t / max(tau, 1e-6))


def env_ad(n_or_sec, attack, decay, curve=2.0):
    """attack초 동안 오르고 decay초 동안 (곡선 curve로) 내린다. 그 뒤는 0."""
    t = tvec(n_or_sec)
    up = np.clip(t / max(attack, 1e-6), 0, 1)
    down = np.clip(1 - (t - attack) / max(decay, 1e-6), 0, 1) ** curve
    return np.where(t < attack, up, down)


def env_points(n_or_sec, points):
    """[(시각, 크기), ...] 사이를 직선으로 잇는 모양."""
    t = tvec(n_or_sec)
    ts, vs = zip(*points)
    return np.interp(t, ts, vs)


def fade(x, fade_in=0.0005, fade_out=0.02):
    x = x.copy()
    a, b = n_of(fade_in), n_of(fade_out)
    if a > 1:
        x[:a] *= np.linspace(0, 1, a)
    if b > 1 and b < len(x):
        x[-b:] *= np.linspace(1, 0, b) ** 2
    return x


def curve(n_or_sec, f0, f1, shape='exp', k=6.0):
    """f0에서 f1로 가는 값의 곡선 (음 높이·필터 쓸기에 쓴다). shape: 'exp'(빨리 떨어짐), 'lin', 'log'(지수 보간)."""
    t = tvec(n_or_sec)
    u = t / max(t[-1], 1e-9)
    if shape == 'lin':
        return f0 + (f1 - f0) * u
    if shape == 'log':
        return f0 * (f1 / f0) ** u
    return f1 + (f0 - f1) * np.exp(-k * u)


# ----- 발진기 -----
def phase_of(freq):
    """주파수 배열(Hz) -> 위상(라디안)."""
    return 2 * np.pi * np.cumsum(np.asarray(freq, dtype=float)) / RATE


def sine_sweep(sec, f0, f1=None, shape='exp', k=6.0, phase0=0.0):
    f = np.full(n_of(sec), float(f0)) if f1 is None else curve(sec, f0, f1, shape, k)
    return np.sin(phase_of(f) + phase0)


def sine_f(freq, phase0=0.0):
    return np.sin(phase_of(freq) + phase0)


def saw_f(freq, harmonics=24):
    """띠 제한 톱니(더하기 합성, 음 높이 배열을 따른다): 목소리·엔진의 바탕."""
    ph = phase_of(freq)
    f = np.asarray(freq, dtype=float)
    out = np.zeros_like(ph)
    for h in range(1, harmonics + 1):
        keep = (f * h) < RATE * 0.45
        out += keep * np.sin(h * ph) / h
    return out * 0.6


def square_f(freq, harmonics=15):
    ph = phase_of(freq)
    f = np.asarray(freq, dtype=float)
    out = np.zeros_like(ph)
    for h in range(1, harmonics * 2, 2):
        keep = (f * h) < RATE * 0.45
        out += keep * np.sin(h * ph) / h
    return out * 0.8


def fm(sec, fc, ratio, index, index_tau=None, fc1=None, shape='log'):
    """주파수 변조: 반송 fc(Hz, fc1이 있으면 쓸기), 변조 = fc*ratio, 변조 깊이 index(index_tau로 줄어든다).
    정수가 아닌 ratio는 쇠·종 같은 비배음이 된다."""
    n = n_of(sec)
    f = np.full(n, float(fc)) if fc1 is None else curve(n, fc, fc1, shape)
    t = tvec(n)
    ind = index * (np.exp(-t / index_tau) if index_tau else 1.0)
    mod = np.sin(phase_of(f * ratio)) * ind
    return np.sin(phase_of(f) + mod)


# ----- 잡음 -----
def white(sec, rng):
    return rng.standard_normal(n_of(sec)) * 0.35


def pink(sec, rng):
    """분홍 잡음(옥타브마다 같은 에너지): 흰 잡음에 1/f 근사 필터."""
    w = rng.standard_normal(n_of(sec) + 2048)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, w)[2048:] * 2.2


def brown(sec, rng):
    """갈색 잡음(낮은 우르릉): 흰 잡음을 쌓되 새지 않게."""
    w = rng.standard_normal(n_of(sec) + 4096)
    y = signal.lfilter([1.0], [1.0, -0.995], w)[4096:]
    return y / (np.abs(y).max() + 1e-9) * 0.6


def crackle(sec, rng, rate_hz, click_len=0.0015, bright=4000, spread=0.6):
    """불규칙한 짧은 딱딱 소리의 열(불꽃 튀김, 전기 지직, 작은 파편). rate_hz: 초당 개수(배열이면 시간에 따라)."""
    n = n_of(sec)
    out = np.zeros(n)
    r = np.broadcast_to(np.asarray(rate_hz, dtype=float), (n,))
    p = r / RATE
    hits = np.nonzero(rng.random(n) < p)[0]
    cl = n_of(click_len)
    for i in hits:
        amp = rng.uniform(1 - spread, 1.0) * (1 if rng.random() < 0.5 else -1)
        k = min(cl, n - i)
        burst = rng.standard_normal(k) * np.exp(-np.arange(k) / (cl * 0.3 + 1))
        out[i:i + k] += burst * amp
    return highpass(out, bright * 0.5) if bright else out


# ----- 필터 -----
def _norm(f):
    return float(np.clip(f / (RATE / 2), 1e-4, 0.999))


def lowpass(x, f, order=2):
    sos = signal.butter(order, _norm(f), 'low', output='sos')
    return signal.sosfilt(sos, x)


def highpass(x, f, order=2):
    sos = signal.butter(order, _norm(f), 'high', output='sos')
    return signal.sosfilt(sos, x)


def bandpass(x, lo, hi, order=2):
    sos = signal.butter(order, [_norm(lo), _norm(hi)], 'band', output='sos')
    return signal.sosfilt(sos, x)


def peak(x, f, q=4.0, gain_db=6.0):
    """f 둘레를 gain_db만큼 올리는 봉우리 필터(RBJ)."""
    A = 10 ** (gain_db / 40)
    w = 2 * np.pi * f / RATE
    al = np.sin(w) / (2 * q)
    b = [1 + al * A, -2 * np.cos(w), 1 - al * A]
    a = [1 + al / A, -2 * np.cos(w), 1 - al / A]
    return signal.lfilter(b, a, x)


def _biquad_bp(f, q):
    w = 2 * np.pi * f / RATE
    al = np.sin(w) / (2 * q)
    b = np.array([al, 0.0, -al])
    a = np.array([1 + al, -2 * np.cos(w), 1 - al])
    return b / a[0], a / a[0]


def _biquad_lp(f, q):
    w = 2 * np.pi * min(f, RATE * 0.45) / RATE
    al = np.sin(w) / (2 * q)
    c = np.cos(w)
    b = np.array([(1 - c) / 2, 1 - c, (1 - c) / 2])
    a = np.array([1 + al, -2 * c, 1 - al])
    return b / a[0], a / a[0]


def _sweep(x, freqs, q, maker, block=64):
    """블록(64표본)마다 계수를 바꾸는 2차 필터. 상태(zi)를 이어 가 끊김이 없다."""
    x = np.asarray(x, dtype=float)
    freqs = np.broadcast_to(np.asarray(freqs, dtype=float), x.shape)
    out = np.empty_like(x)
    zi = np.zeros(2)
    for i in range(0, len(x), block):
        f = float(np.clip(freqs[min(i + block // 2, len(x) - 1)], 20, RATE * 0.45))
        b, a = maker(f, q)
        out[i:i + block], zi = signal.lfilter(b, a, x[i:i + block], zi=zi)
    return out


def sweep_bandpass(x, freqs, q=2.0):
    """시간에 따라 가운데 주파수가 바뀌는 띠 필터(바람·휘두르기·쉭)."""
    return _sweep(x, freqs, q, _biquad_bp)


def sweep_lowpass(x, freqs, q=0.8):
    return _sweep(x, freqs, q, _biquad_lp)


# ----- 몸 울림 -----
def modal(sec, freqs, taus, amps=None, rng=None, detune=0.0, phase_rand=True):
    """감쇠가 다른 부분음 여러 개(모드 합성). 쇠·파이프·유리·종처럼 '맞으면 울리는 몸'.
    freqs: Hz 목록, taus: 각 부분음의 감쇠 시간 상수(초), amps: 크기. detune: 부분음마다 무작위로 어긋나는 비율."""
    n = n_of(sec)
    t = tvec(n)
    out = np.zeros(n)
    amps = amps if amps is not None else [1.0 / (i + 1) for i in range(len(freqs))]
    for i, (f, tau, a) in enumerate(zip(freqs, taus, amps)):
        if f >= RATE * 0.45:
            continue
        d = 1 + (rng.uniform(-detune, detune) if (rng is not None and detune) else 0.0)
        ph = rng.uniform(0, 2 * np.pi) if (rng is not None and phase_rand) else 0.0
        out += a * np.exp(-t / tau) * np.sin(2 * np.pi * f * d * t + ph)
    return out


# 부분음 비율 (몸의 모양마다). 바닥 주파수에 곱한다
BAR = [1.0, 2.756, 5.404, 8.933, 13.344]                  # 양 끝이 자유로운 막대(쇠파이프·쇠막대)
PLATE = [1.0, 1.594, 2.136, 2.296, 2.653, 3.156, 3.501]  # 판(갑옷 판·철판): 촘촘한 비배음
BELL = [0.56, 0.92, 1.19, 1.71, 2.0, 2.74, 3.0, 3.76]     # 종(결정·벨 계열)
GLASS = [1.0, 2.32, 4.25, 6.63, 9.38]                    # 유리·결정 막대


def strike(sec, base, ratios, tau0, rng, tau_fall=0.6, amp_fall=0.7, detune=0.01, bright=1.0):
    """비율 목록으로 모드 울림을 만든다. 높은 부분음일수록 빨리(tau_fall), 작게(amp_fall). bright를 올리면 높은 부분음이 커진다."""
    fr = [base * r for r in ratios]
    taus = [tau0 * (tau_fall ** i) for i in range(len(ratios))]
    amps = [(amp_fall ** i) * (bright ** i) for i in range(len(ratios))]
    return modal(sec, fr, taus, amps, rng=rng, detune=detune)


def karplus(sec, freq, rng, decay=0.996, bright=0.5):
    """카플러스-스트롱: 잡음 한 주기를 되먹임 지연으로 돌려 줄·쇠고리처럼 울리게. bright는 처음 잡음의 밝기."""
    n = n_of(sec)
    p = max(2, int(RATE / freq))
    buf = rng.uniform(-1, 1, p)
    if bright < 1.0:
        buf = signal.lfilter([1 - bright], [1, -bright], buf)
    out = np.zeros(n)
    out[:p] = buf
    i = p
    while i < n:                     # 한 주기씩 한꺼번에 계산(지연이 한 주기라 블록 안에서는 서로 기대지 않는다)
        k = min(p, n - i)
        prev = out[i - p:i - p + k]
        prev2 = out[i - p - 1:i - p - 1 + k] if i - p - 1 >= 0 else np.concatenate([[0.0], prev[:-1]])
        if len(prev2) < k:
            prev2 = np.concatenate([prev2, np.zeros(k - len(prev2))])
        out[i:i + k] = decay * 0.5 * (prev + prev2)
        i += k
    return out


# 모음 소리의 봉우리 (Hz, 띠 너비): 신음·으르렁·포효를 톱니 + 봉우리 필터로
VOWELS = {'a': [(700, 110), (1220, 120), (2600, 160)], 'o': [(450, 80), (800, 100), (2830, 120)],
          'u': [(325, 60), (700, 80), (2530, 120)], 'e': [(400, 70), (2000, 100), (2550, 120)],
          'uh': [(520, 90), (1190, 110), (2390, 150)]}


def formant(src, vowel, gains=(1.0, 0.6, 0.3)):
    out = np.zeros_like(src)
    for (f, bw), g in zip(VOWELS[vowel], gains):
        out += g * bandpass(src, max(30, f - bw), f + bw)
    return out


# ----- 마무리 -----
def saturate(x, drive=2.0):
    """부드러운 포화(tanh): 배음이 붙어 단단하고 묵직해진다. 크기는 원래 최대값에 맞춘다."""
    m = np.abs(x).max() + 1e-12
    y = np.tanh(x / m * drive)
    return y / (np.abs(y).max() + 1e-12) * m


def compress(x, threshold_db=-18.0, ratio=4.0, attack=0.002, release=0.08):
    """간단한 압축기: 크기를 따라가는 봉투(올라갈 때 attack, 내려갈 때 release)로 문턱 위를 ratio만큼 누른다."""
    a = np.abs(x)
    ka = np.exp(-1 / (attack * RATE))
    kr = np.exp(-1 / (release * RATE))
    env = signal.lfilter([1 - kr], [1, -kr], a)                       # 느린 따라가기
    fast = signal.lfilter([1 - ka], [1, -ka], a)
    env = np.maximum(env, fast)
    lvl = 20 * np.log10(env + 1e-9)
    over = np.maximum(0, lvl - threshold_db)
    gain = 10 ** (-over * (1 - 1 / ratio) / 20)
    return x * gain


def make_ir(sec, rng, decay, tone=6000, early=(0.007, 0.013, 0.021, 0.029), early_gain=0.5, pre=0.0):
    """합성 임펄스 응답: 이른 반사 몇 개 + 지수로 줄어드는 잡음 꼬리(높은 음이 더 빨리 사라지게 저역 통과)."""
    n = n_of(sec)
    t = tvec(n)
    tail = rng.standard_normal(n) * np.exp(-t / decay)
    tail = lowpass(tail, tone) * np.clip(t / 0.004, 0, 1)
    ir = tail * 0.25
    for i, e in enumerate(early):
        k = n_of(e + pre)
        if k < n:
            ir[k] += early_gain * (0.8 ** i) * (1 if i % 2 == 0 else -1)
    ir[0] = 0.0
    return ir / (np.sqrt(np.sum(ir ** 2)) + 1e-12)


def reverb(x, ir, wet=0.2, extend=0.0):
    """합성 잔향을 섞는다. extend초만큼 끝을 늘려 꼬리가 잘리지 않게 할 수 있다."""
    y = np.concatenate([x, np.zeros(n_of(extend))]) if extend > 0 else x.copy()
    w = signal.fftconvolve(y, ir)[:len(y)]
    return y + w * wet


def normalize(x, peak_lin=0.9):
    return x / (np.abs(x).max() + 1e-12) * peak_lin


def loud_db(x, win=0.05):
    """가장 큰 50ms 구간의 RMS(dBFS): 귀에 들리는 크기에 가장 가까운 단순한 값 (검토 도구의 크기 재기와 같은 정의)."""
    w = n_of(win)
    sq = np.concatenate([[0.0], np.cumsum(x * x)])
    if len(x) > w:
        v = (sq[w:] - sq[:-w]) / w
        r = np.sqrt(v.max())
    else:
        r = np.sqrt(sq[-1] / len(x))
    return float(20 * np.log10(max(r, 1e-9)))


def limit(x, ceiling):
    """최대값을 ceiling(선형) 아래로: 문턱 위만 부드럽게 눌러(tanh 무릎) 찌그러짐을 줄인다."""
    knee = ceiling * 0.7
    a = np.abs(x)
    over = a > knee
    y = x.copy()
    y[over] = np.sign(x[over]) * (knee + (ceiling - knee) * np.tanh((a[over] - knee) / (ceiling - knee)))
    return y


def master(x, target_db, ceiling_db=-1.25, rounds=6):
    """목표 크기(가장 큰 50ms RMS)로 맞추고 최대값을 ceiling_db 아래로 누른다. 몇 번 되풀이해 둘 다 맞춘다."""
    ceiling = db(ceiling_db)
    y = x.copy()
    for _ in range(rounds):
        y = y * db(target_db - loud_db(y))
        y = limit(y, ceiling)
    peak_now = np.abs(y).max()
    if peak_now > ceiling:
        y *= ceiling / peak_now
    return y
