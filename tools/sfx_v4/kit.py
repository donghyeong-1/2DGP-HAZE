"""효과음 v4 공통 재료와 등록표 (S4, 2026-11-29).

같은 계열은 한 벌로 들리게 재료를 나눠 쓴다:
- 쇠파이프 PIPE_HZ(막대 모드), 사슬 고리 LINK_HZ, 철판·갑옷 PLATE_HZ, 결정 CRYSTAL_HZ, 헤이즈 기운 HAZE_HZ(강화·흡수·각성의 음)
- 방: ROOMS(작은 콘크리트 방 / 보스 방 / 동굴 물방울 / 메뉴는 마른 소리). 합성 임펄스 응답 하나를 같은 방의 소리가 나눠 쓴다.

등록: @sound('이름', group, target, sec, variants=1, room='room', wet=None, note='설계 한 줄')
  함수는 fn(rng, v) -> 배열. v는 변주 번호(0, 1, 2...), rng는 이름·변주로 고정한 난수.
"""
import numpy as np

from . import dsp as D

SOUNDS = {}          # 이름 -> dict(fn, group, target, sec, variants, room, wet, note)

# 변주마다 음 높이 배율 (같은 소리가 기관총처럼 반복되지 않게)
VK = [1.0, 0.94, 1.065, 0.9, 1.11, 0.97]

# ----- 재료 -----
PIPE_HZ = 312.0                  # 쇠파이프의 바닥 울림 (막대 모드 비율 D.BAR를 곱한다)
LINK_HZ = 2350.0                 # 사슬 고리 하나가 부딪히는 울림
PLATE_HZ = 410.0                 # 철판·갑옷
CRYSTAL_HZ = 1480.0              # 결정
HAZE_HZ = 220.0                  # 헤이즈 기운의 음 (A3). 강화 단계·흡수 음계가 이 음에서 올라간다
PENTA = [0, 3, 5, 7, 10, 12, 15, 17]       # 단조 5음 음계 (반음)


def semi(base, s):
    return base * 2 ** (s / 12.0)


ROOMS = {'room': dict(sec=0.45, decay=0.075, tone=5200, wet=0.16),          # 감옥 안 작은 콘크리트 방
         'hall': dict(sec=1.0, decay=0.2, tone=4200, wet=0.22, early=(0.013, 0.027, 0.041, 0.06)),   # 보스 방·큰 사건
         'cave': dict(sec=1.0, decay=0.26, tone=3600, wet=0.42, early=(0.021, 0.037, 0.055, 0.08)),  # 슬럼 물방울
         'open': dict(sec=0.8, decay=0.18, tone=2600, wet=0.18),                # 탑 바람
         'dry': None}
_IR = {}


def room_ir(name):
    if name not in _IR:
        r = ROOMS[name]
        _IR[name] = D.make_ir(r['sec'], D.make_rng('room', name), r['decay'], tone=r['tone'],
                              early=r.get('early', (0.007, 0.013, 0.021, 0.029)))
    return _IR[name]


def sound(name, group, target, sec, variants=1, room='room', wet=None, note=''):
    def deco(fn):
        assert name not in SOUNDS, name
        SOUNDS[name] = dict(fn=fn, group=group, target=target, sec=sec, variants=variants, room=room, wet=wet,
                            note=note, technique=(fn.__doc__ or '').strip())
        return fn
    return deco


# ----- 조각 (여러 소리가 나눠 쓴다) -----
def thump(sec, f0, f1, tau, k=9.0, attack=0.0008, drive=0.0):
    """몸통의 '쿵': 빨리 떨어지는 음 높이의 사인. drive로 포화를 걸면 단단해진다."""
    x = D.sine_sweep(sec, f0, f1, k=k) * D.env_exp(sec, tau, attack)
    return D.saturate(x, drive) if drive else x


CTX = {'sec': None}      # 지금 만드는 소리의 길이 (make_sfx_v4.render가 정한다). click은 이 길이로 채워 돌려준다


def click(rng, sec=0.004, lo=1500, hi=9000, tau=0.0012, total=None):
    """앞소리 '탁': 아주 짧은 띠 잡음. 결과는 total(없으면 지금 만드는 소리 길이)만큼 뒤를 0으로 채운다(바로 더할 수 있게)."""
    x = D.bandpass(D.white(sec, rng), lo, hi) * D.env_exp(sec, tau, 0.0001)
    total = total if total is not None else CTX['sec']
    if total:
        x = np.concatenate([x, np.zeros(max(0, D.n_of(total) - len(x)))])[:max(len(x), D.n_of(total))]
    return x


def burst(rng, sec, lo, hi, tau, attack=0.0005, color='white'):
    """잡음 터짐 (몸통의 잡음, 파열)."""
    n = D.pink(sec, rng) if color == 'pink' else D.white(sec, rng)
    return D.bandpass(n, lo, hi) * D.env_exp(sec, tau, attack)


def whoosh(rng, sec, f_lo, f_hi, peak=0.35, q=1.6, start=0.18, end_f=None, color='pink', body=0.0, body_hz=110):
    """휘두르는 바람: 잡음이 띠 필터를 지나며 가운데 주파수가 f_lo -> f_hi(peak 자리) -> end_f로 쓸리고,
    크기도 같은 자리에서 솟았다 사라진다. body > 0이면 무거운 물건이 공기를 미는 낮은 '부웅'을 더한다."""
    n = D.n_of(sec)
    t = D.tvec(n)
    u = t / t[-1]
    end_f = end_f or f_lo * 0.8
    up = np.clip(u / peak, 0, 1)
    dn = np.clip((u - peak) / (1 - peak), 0, 1)
    fc = np.where(u < peak, f_lo + (f_hi - f_lo) * np.sin(up * np.pi / 2) ** 2, f_hi + (end_f - f_hi) * dn ** 0.7)
    src = D.pink(sec, rng) if color == 'pink' else D.white(sec, rng)
    x = D.sweep_bandpass(src, fc, q)
    env = np.where(u < peak, start + (1 - start) * np.sin(up * np.pi / 2) ** 1.5, (1 - dn) ** 2.2)
    x = x * env
    x = x / (np.abs(x).max() + 1e-9)
    if body:
        b = D.sine_f(body_hz * (0.8 + 0.4 * env)) * env ** 1.5
        x = x + body * b
    return x


def pipe_ring(rng, sec, k=1.0, tau=0.12, bright=1.0, detune=0.012):
    """쇠파이프 울림: 막대 모드 다섯(감쇠가 다르다)."""
    return D.strike(sec, PIPE_HZ * k, D.BAR, tau, rng, tau_fall=0.62, amp_fall=0.62, detune=detune, bright=bright)


def plate_ring(rng, sec, k=1.0, tau=0.1, bright=1.0):
    """철판·갑옷 울림: 촘촘한 비배음 일곱."""
    return D.strike(sec, PLATE_HZ * k, D.PLATE, tau, rng, tau_fall=0.82, amp_fall=0.82, detune=0.02, bright=bright)


def crystal_ring(rng, sec, k=1.0, tau=0.25, bright=1.0):
    return D.strike(sec, CRYSTAL_HZ * k, D.GLASS, tau, rng, tau_fall=0.7, amp_fall=0.6, detune=0.004, bright=bright)


def link_clink(rng, sec=0.06, k=1.0, tau=0.012):
    """사슬 고리 하나가 딸깍: 높은 비배음 셋 + 아주 짧은 잡음."""
    f = LINK_HZ * k * rng.uniform(0.85, 1.18)
    ring = D.modal(sec, [f, f * 1.83, f * 2.71], [tau, tau * 0.7, tau * 0.45], [1.0, 0.6, 0.35], rng=rng, detune=0.03)
    return ring + 0.4 * click(rng, min(sec, 0.003), 3000, 12000, total=sec)


def rattle(rng, sec, count, k=1.0, tau=0.012, spread=None, decay=0.5, start=0.0):
    """사슬 짤랑임: 고리 딸깍을 count번, 앞쪽에 몰리게 흩뿌린다(점점 작게)."""
    out = D.zeros(sec)
    spread = spread or sec * 0.7
    for i in range(count):
        at = start + spread * (rng.random() ** 1.6)
        g = np.exp(-(at - start) / max(decay * spread, 1e-3)) * rng.uniform(0.4, 1.0)
        D.place(out, link_clink(rng, 0.06, k, tau), at, g)
    return out


def debris(rng, sec, count, lo=1500, hi=6000, start=0.02, spread=0.25, size=0.004):
    """작은 파편 후드득: 짧은 띠 잡음 알갱이를 흩뿌린다."""
    out = D.zeros(sec)
    for _ in range(count):
        at = start + spread * rng.random() ** 1.3
        f = rng.uniform(lo, hi)
        g = rng.uniform(0.2, 1.0) * np.exp(-(at - start) / (spread * 0.6 + 1e-3))
        D.place(out, burst(rng, size * 3, f * 0.7, f * 1.3, size), at, g)
    return out


def haze_tone(sec, f, rng, shimmer=0.3, tau=None, rise=0.0):
    """헤이즈 기운의 음: 살짝 어긋난 사인 셋 + 비배음 FM 반짝임(합창처럼 일렁인다). rise > 0이면 음이 그만큼(배) 오른다."""
    n = D.n_of(sec)
    t = D.tvec(n)
    f_arr = f * (1 + rise * (t / t[-1]) ** 1.5)
    x = sum(D.sine_f(f_arr * d, rng.uniform(0, 6.28)) for d in (1.0, 1.006, 0.994)) / 3
    x += shimmer * D.sine_f(f_arr * 2.0) * 0.5 + shimmer * 0.35 * np.sin(D.phase_of(f_arr * 3.01) + 2 * np.sin(D.phase_of(f_arr * 1.41)))
    if tau:
        x *= np.exp(-t / tau)
    return x


def zap(rng, sec, f0=180, f1=60, density=900, tau=0.12, bright=3000):
    """전기 방전 '지직': 낮게 웅웅대는 톱니 + 빽빽한 딱딱 소리."""
    buzz = D.saw_f(D.curve(sec, f0, f1, 'exp', 4) * (1 + 0.03 * rng.standard_normal(D.n_of(sec)).cumsum() / 300), 30)
    buzz = D.bandpass(buzz, 150, 6000) * D.env_exp(sec, tau, 0.0005)
    tt = D.tvec(sec)
    cr = D.crackle(sec, rng, density * np.exp(-tt / (tau * 0.8)) * (tt < tau * 3), 0.0012, bright)   # 늦게 혼자 튀는 딱 소리는 뺀다
    cr = D.lowpass(cr, 7000)
    return D.saturate(buzz * 0.7 + cr * 1.2, 2.0)


def boom(rng, sec, f0=70, f1=30, tau=0.35, crunch=0.6, crunch_tau=0.08, drive=2.5):
    """폭발 '쾅': 땅울림 사인 + 중음 파열 잡음 + 갈색 잡음 꼬리."""
    sub = D.sine_sweep(sec, f0 * 2.2, f1, k=7) * D.env_exp(sec, tau, 0.001)
    mid = burst(rng, sec, 250, 3500, crunch_tau, 0.0005)
    tail = D.lowpass(D.brown(sec, rng), 500) * D.env_exp(sec, tau * 1.2, 0.004)
    x = sub * 1.0 + mid * crunch * 2.2 + tail * 0.8
    return D.saturate(x, drive)


def bell(sec, f, tau=0.25, ratio=3.5, index=2.0, index_tau=0.05):
    """짧고 깨끗한 FM 벨 (메뉴·보상)."""
    return D.fm(sec, f, ratio, index, index_tau) * D.env_exp(sec, tau, 0.0006)


def scale_note(step, base=None):
    """헤이즈 음계(단조 5음)의 step번째 음."""
    base = base or HAZE_HZ * 4
    octv, i = divmod(step, len(PENTA) - 1)
    return semi(base, PENTA[i] + 12 * octv)
