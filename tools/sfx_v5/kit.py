"""효과음 v5 공통 재료와 등록표 (W-F, 2026-11-29).

참고 게임 네 개(메이플스토리·스컬·하데스·실크송)의 '소리 문법'을 글 자료로 정리한 것(docs/sfx_reference.md)을 따라
코드로 새로 합성한다. 외부 음원·AI 생성은 쓰지 않는다. 합성 도구(dsp)와 몇몇 조각은 S4 v4(tools/sfx_v4)의 것을 그대로 쓴다.

v5가 v4와 다른 점 (문법 -> 재료):
- 한 번의 타격 = 앞소리(0~3ms, 밝은 '팍') + 몸통(무기·재질의 울림, 15~60ms) + 무게(낮은 사인 쿵) + 꼬리(짧게).
  세 겹을 같은 순간에 맞춘다(layered hit). 몸통의 꼭대기는 타격 정지(config.HIT_STOP 45ms) 안에 온다.
- 재질 소리는 앞소리를 같게 두고 몸통만 바꾼다(맞는 쪽 소리 = 메이플의 몬스터별 '맞음·죽음' 소리 짜임).
- 자주 나는 소리는 꼬리를 짧게, 공간 잔향을 작게(여러 번 들어도 지치지 않게). 큰 사건만 길고 넓게.
- 움직임은 폴리(foley) 질감: 옷자락 펄럭임(cloth), 가죽 삐걱(leather), 종이 날갯짓(paper), 거품 같은 꼬리(bubbles).
- 사슬은 '앞으로 채찍처럼 뻗었다가 내리친다'(채찍 끝 '짝' + 고리 짤랑 + 쇠 몸통), 실처럼 가는 쓸림(thread).

등록: @sound('이름', group, target, sec, variants=1, room='room', wet=None, note='설계 한 줄', ref='참고한 짜임')
  inherit('이름', ref=...): v4 설계를 그대로 물려받는다(같은 난수 키 -> v4와 같은 파일). 표에 'v4 그대로'로 적힌다.
"""
import numpy as np

from sfx_v4 import dsp as D
from sfx_v4 import kit as K4

SOUNDS = {}          # 이름 -> dict(fn, group, target, sec, variants, room, wet, note, ref, technique, origin)

VK = [1.0, 0.94, 1.065, 0.9, 1.11, 0.97]
HAZE_HZ = K4.HAZE_HZ
PIPE_HZ = K4.PIPE_HZ
semi = K4.semi

# v4 조각 그대로 (같은 계열이 한 벌로 들리게)
whoosh, burst, thump, pipe_ring, plate_ring, crystal_ring = K4.whoosh, K4.burst, K4.thump, K4.pipe_ring, K4.plate_ring, K4.crystal_ring
link_clink, rattle, debris, haze_tone, zap, bell = K4.link_clink, K4.rattle, K4.debris, K4.haze_tone, K4.zap, K4.bell
click = K4.click
CTX = K4.CTX

ROOMS = K4.ROOMS
room_ir = K4.room_ir


def sound(name, group, target, sec, variants=1, room='room', wet=None, note='', ref=''):
    def deco(fn):
        assert name not in SOUNDS, name
        SOUNDS[name] = dict(fn=fn, group=group, target=target, sec=sec, variants=variants, room=room, wet=wet,
                            note=note, ref=ref, technique=(fn.__doc__ or '').strip(), origin='v5')
        return fn
    return deco


def inherit(name, ref='v4 설계 그대로'):
    """v4 설계를 물려받는다. 렌더 때 v4 난수 키('v4', 이름, 변주)로 만든다 -> v4 파일과 같은 소리."""
    from sfx_v4 import SOUNDS as V4
    s = dict(V4[name])
    s.update(ref=ref, origin='v4')
    SOUNDS[name] = s


def nz(x):
    """최대값을 1로 (겹을 섞기 전에 크기를 맞춘다)."""
    return x / (np.abs(x).max() + 1e-9)


# ======================= v5 새 조각 =======================
def crack(rng, sec, lo=1800, hi=9000, tau=0.0025, tone=2400.0, tone_amt=0.5):
    """앞소리 '팍': 아주 짧은 띠 잡음 + 4~8ms 사이에 사라지는 작은 음(밝고 또렷하게, 메이플식 짧은 타격 첫 순간).
    길이는 sec(겹칠 소리의 길이)로 채운다."""
    n = 0.012
    x = D.bandpass(D.white(n, rng), lo, hi) * D.env_exp(n, tau, 0.0001)
    if tone_amt:
        x = nz(x) + tone_amt * D.sine_sweep(n, tone * 1.4, tone, k=10) * D.env_exp(n, 0.004, 0.0002)
    m = D.n_of(sec)
    return np.concatenate([x, np.zeros(max(0, m - len(x)))])[:m]


SUB_TAU_MAX = 0.05      # 무게 겹의 길이 상한: 길면 '부웅' 사인이 타격을 덮는다(작은 스피커에서는 오히려 약하게 들린다)
SUB_GAIN = 0.6


def sub(sec, f0=120, f1=45, tau=0.07, drive=1.8):
    """무게 '쿵': 빨리 내려가는 낮은 사인 (하데스식 묵직한 바닥). 짧고(시간 상수 50ms 이하) 작게 깐다:
    무게는 귀로 느끼되 소리의 얼굴은 앞소리·몸통이 맡는다."""
    return SUB_GAIN * thump(sec, f0, f1, min(tau, SUB_TAU_MAX), k=11, drive=drive)


def boom(rng, sec, f0=70, f1=30, tau=0.35, crunch=0.6, crunch_tau=0.08, drive=2.5):
    """폭발 '쾅' (v4 조각을 v5 짜임으로): 땅울림 사인을 짧게(시간 상수 0.45배, 최대 0.14초) + 중음 파열을 크게."""
    return K4.boom(rng, sec, f0, f1, min(0.14, tau * 0.45), crunch * 1.4, crunch_tau, drive)


def cloth(rng, sec, peak=0.4, lo=700, hi=4200, grain=90.0, bright=1.0):
    """옷자락 펄럭임(폴리 질감): 분홍 잡음 띠를 불규칙한 결(grain Hz)로 떨리게 한 쓸림. 솟았다 사라진다."""
    n = D.n_of(sec)
    t = D.tvec(n)
    u = t / t[-1]
    src = D.bandpass(D.pink(sec, rng), lo * bright, hi * bright)
    g = np.abs(D.lowpass(rng.standard_normal(n), grain)) * 6 + 0.3        # 천이 부딪히며 생기는 결
    env = np.where(u < peak, (u / peak) ** 1.2, (1 - (u - peak) / (1 - peak)) ** 2.0)
    return nz(src * g * env)


def leather(rng, sec, rate=55.0, f=900.0, tau=None):
    """가죽 삐걱(폴리 질감): 흔들리는 빠르기의 짧은 펄스 열을 공명 띠에 통과 (주먹을 쥐는 소리, 손잡이)."""
    n = D.n_of(sec)
    rate_arr = rate * (1 + 0.35 * np.sin(np.linspace(0, 3 * np.pi, n) + rng.uniform(0, 6)))
    ph = np.cumsum(rate_arr) / D.RATE
    pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float) * rng.uniform(0.4, 1.0, n)
    x = D.bandpass(pulses, f * 0.6, f * 1.6) + 0.5 * D.bandpass(pulses, f * 2.2, f * 3.5)
    if tau:
        x *= D.env_exp(sec, tau, 0.002)
    return nz(x)


def paper(rng, sec, rate=34.0, lo=1500, hi=7000):
    """종이 날갯짓(폴리 질감): 짧은 잡음 펄럭임이 rate Hz로 되풀이 (날벌레·드론 날개)."""
    n = D.n_of(sec)
    t = D.tvec(n)
    flap = (0.5 + 0.5 * np.sin(2 * np.pi * rate * t)) ** 6
    return nz(D.bandpass(D.white(sec, rng), lo, hi) * flap)


def bubbles(rng, sec, count=6, start=0.02, spread=0.2, f0=600, f1=1800, size=0.012):
    """거품 같은 꼬리: 음이 위로 휘는 아주 짧은 사인 방울 여럿 (타격 뒤 헤이즈가 흩어지는 결)."""
    out = D.zeros(sec)
    for i in range(count):
        at = start + spread * rng.random() ** 1.2
        f = rng.uniform(f0, f1)
        s = size * rng.uniform(0.7, 1.4)
        b = D.sine_sweep(s, f, f * 1.9, 'log') * np.sin(np.linspace(0, np.pi, D.n_of(s)))
        D.place(out, b, at, rng.uniform(0.3, 1.0) * np.exp(-(at - start) / max(spread, 1e-3)))
    return out


def thread(rng, sec, f0=3000, f1=8000, peak=0.5, q=6.0):
    """실·사슬이 공기를 가르는 가는 쓸림: 좁은 띠 필터가 f0 -> f1로 빠르게 쓸리고 끝에 잘게 바스락."""
    n = D.n_of(sec)
    u = np.linspace(0, 1, n)
    fc = f0 * (f1 / f0) ** np.clip(u / peak, 0, 1)
    x = D.sweep_bandpass(D.white(sec, rng), fc, q)
    env = np.where(u < peak, (u / peak) ** 2, (1 - (u - peak) / (1 - peak)) ** 1.5)
    fizz = D.crackle(sec, rng, 2500 * env + 1, 0.0006, 7000)
    return nz(nz(x) * env + 0.3 * fizz * env)


def whip(rng, sec, at, f=3200.0):
    """채찍 끝 '짝': at초 자리의 아주 짧은 밝은 파열 + 높은 울림 한 번 (사슬 끝이 다 뻗는 순간)."""
    out = D.zeros(sec)
    s = 0.03
    snap = D.bandpass(D.white(s, rng), 2000, 11000) * D.env_exp(s, 0.003, 0.0001)
    ring = D.sine_sweep(s, f * 1.3, f, k=8) * D.env_exp(s, 0.006, 0.0002)
    D.place(out, nz(snap) + 0.4 * ring, at, 1.0)
    return out


def chain_body(rng, sec, at, k=1.0, heavy=0.5):
    """사슬 무게가 떨어지는 몸통: 고리 짤랑 몰림 + 쇠막대 낮은 울림 (at초부터)."""
    out = D.zeros(sec)
    D.place(out, rattle(rng, sec - at, 9, k, 0.012, spread=0.06, decay=0.5), at, 0.8)
    D.place(out, pipe_ring(rng, sec - at, 1.6 * k, 0.05, 0.9) * heavy, at, 1.0)
    return out


def knuckle(rng, sec, k=1.0, tau=0.02):
    """주먹 마디가 박히는 짧은 몸통: 중저음 퍽(분홍 잡음) + 가죽 장갑 탁."""
    pk = burst(rng, sec, 180 * k, 1600 * k, tau, 0.0004, color='pink')
    glove = burst(rng, sec, 900 * k, 3200 * k, tau * 0.5, 0.0002)
    return nz(pk) + 0.45 * nz(glove)


def rise_hum(rng, sec, f0, f1, shimmer=0.3, grit=0.0):
    """모으는 소리: 음이 f0 -> f1로 오르며 커지는 헤이즈 음 (+ grit이면 지직 질감)."""
    n = D.n_of(sec)
    t = D.tvec(n)
    f = D.curve(sec, f0, f1, 'log')
    x = sum(D.sine_f(f * d, rng.uniform(0, 6.28)) for d in (1.0, 1.007, 0.993, 2.0)) / 4
    x += shimmer * np.sin(D.phase_of(f * 3.0) + 1.5 * np.sin(D.phase_of(f * 1.5)))
    if grit:
        x += grit * D.crackle(sec, rng, 300 + 2500 * (t / t[-1]), 0.001, 5000)
    return x * (t / t[-1]) ** 1.3


def tick(sec, f, tau=0.006, ratio=2.76, index=1.5):
    """아주 작은 유리·금속 '틱' (구슬·탄피·메뉴)."""
    return D.fm(sec, f, ratio, index, 0.01) * D.env_exp(sec, tau, 0.0002)


def note(step, base=None):
    return K4.scale_note(step, base)
