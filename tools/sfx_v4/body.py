"""효과음 v4 ②~⑤: 주인공 움직임, 적, 게이지, 줍기·보상 (S4, 2026-11-29)."""
import numpy as np

from . import dsp as D
from .kit import (HAZE_HZ, SOUNDS, VK, bell, boom, burst, click, debris, haze_tone, plate_ring, rattle, scale_note, semi,
                  sound, thump, whoosh, zap)


# ======================= ② 주인공 움직임 =======================
@sound('dash', 'move', -16.0, 0.24, variants=3, note='대시(무적 순간이동 같은 돌진): 짧은 압축 바람 + 헤이즈 잔광')
def dash(rng, v):
    """빠른 바람 쓸기 600->2600->900Hz(꼭대기 22%) + 낮은 공기 밀림(분홍 잡음 150~600Hz) + 헤이즈 음 A5 한 번 스침."""
    k = VK[v]
    air = whoosh(rng, 0.24, 600 * k, 2600 * k, peak=0.22, q=1.8, end_f=900, start=0.3)
    push = burst(rng, 0.24, 150, 600, 0.05, 0.003, color='pink')
    glint = haze_tone(0.24, semi(HAZE_HZ * 4, [0, 3, -2][v]), rng, 0.5, tau=0.06, rise=0.2)
    return air + 0.5 * push / (np.abs(push).max() + 1e-9) + 0.12 * glint


@sound('jump', 'move', -21.0, 0.18, variants=3, note='점프: 발로 바닥을 차는 작은 툭 + 옷자락 휙(위로)')
def jump(rng, v):
    """발 구름(사인 110->60Hz 25ms) + 신발 끌림(띠 잡음 1.5~5kHz 6ms) + 위로 오르는 짧은 바람 400->1500Hz."""
    k = VK[v]
    push = thump(0.18, 110 * k, 60, 0.025)
    scuff = burst(rng, 0.18, 1500, 5000, 0.006)
    air = whoosh(rng, 0.18, 400 * k, 1500 * k, peak=0.35, q=1.2, start=0.25)
    return push + 0.5 * scuff + 0.6 * air


@sound('double_jump', 'move', -19.0, 0.28, note='2단 점프: 공중에서 헤이즈를 터뜨려 한 번 더(푸슉 + 위로 가는 음)')
def double_jump(rng, v):
    """헤이즈 터짐(분홍 잡음 띠 쓸기 800->3000Hz) + FM 음 A4->E5로 오름 + 작은 낮은 폭(90Hz)."""
    puff = whoosh(rng, 0.28, 800, 3000, peak=0.2, q=1.4, start=0.5)
    rise = D.fm(0.28, semi(HAZE_HZ * 2, 0), 2.0, 1.2, 0.08, fc1=semi(HAZE_HZ * 2, 7)) * D.env_exp(0.28, 0.1, 0.003)
    return puff + 0.25 * rise + 0.4 * thump(0.28, 140, 70, 0.03)


@sound('land', 'move', -21.0, 0.20, variants=3, note='착지: 두 발이 콘크리트에 쿵 + 모래 긁힘')
def land(rng, v):
    """짧은 쿵(115->55Hz) + 밑창 툭(분홍 잡음 200~1200Hz) + 긁힘(띠 잡음 1~4kHz 15ms) + 잔 모래 알갱이 6개."""
    k = VK[v]
    nz = lambda a: a / (np.abs(a).max() + 1e-9)  # noqa: E731
    body = thump(0.20, 115 * k, 55, 0.035, k=12, drive=1.4)
    sole = burst(rng, 0.20, 200 * k, 1200 * k, 0.025, color='pink')
    grit = burst(rng, 0.20, 1000 * k, 4000 * k, 0.015)
    return body + 0.8 * nz(sole) + 0.45 * nz(grit) + 0.25 * nz(debris(rng, 0.2, 6, 2000, 6000, 0.01, 0.06, 0.002))


@sound('step', 'move', -24.0, 0.15, variants=6, note='발소리(달리는 동안 0.27초마다): 신발 뒤꿈치 톡 + 콘크리트 사각')
def step(rng, v):
    """뒤꿈치(사인 140->75Hz 18ms) + 밑창 툭(분홍 잡음 250~1400Hz 12ms) + 앞꿈치가 닿는 두 번째 작은 톡(12~22ms 뒤) + 모래 사각(띠 잡음, 변주마다 다른 띠) + 작은 방 잔향.
    변주 여섯: 음 높이 0.9~1.11배, 사각임 띠·크기, 두 번째 톡의 시각이 다르다."""
    k = VK[v]
    heel = thump(0.15, 140 * k, 75 * k, 0.018, k=12)
    toe = thump(0.15, 180 * k, 95 * k, 0.012, k=12)
    lo = [1400, 1800, 1200, 2200, 1600, 2000][v]
    grit = burst(rng, 0.15, lo, lo * 3.2, 0.008 + 0.002 * (v % 3))
    tap = click(rng, 0.003, 2500, 9000, 0.0008)
    gap = 0.012 + 0.002 * v
    nz = lambda a: a / (np.abs(a).max() + 1e-9)  # noqa: E731
    sole = burst(rng, 0.15, 250 * k, 1400 * k, 0.012, color='pink')            # 고무 밑창이 닿는 중음 '툭'
    return D.mix(0.15, (heel, 0, 0.55), (nz(sole), 0, 0.8), (nz(tap), 0, 0.5), (nz(grit), 0.001, 0.55 + 0.08 * (v % 2)),
                 (toe, gap, 0.3), (nz(burst(rng, 0.06, lo, lo * 2.5, 0.006)), gap, 0.3))


@sound('hit', 'hurt', -9.5, 0.30, variants=3, note='주인공이 맞음: 몸에 박히는 쿵 + 짧은 찢김 + 헤이즈가 새는 쉿')
def hit(rng, v):
    """짧은 쿵(사인 130->55Hz, 포화 2.5) + 중음 퍽 + 날카로운 앞소리 + 파열(0.5~3kHz) + 짧은 쉿(4kHz 위, 30ms 뒤)."""
    k = VK[v]
    body = thump(0.30, 130 * k, 55 * k, 0.05, k=12, drive=2.5)
    thw = burst(rng, 0.30, 150 * k, 1200 * k, 0.035, color='pink')
    body = body + 0.9 * thw / (np.abs(thw).max() + 1e-9)
    crack = burst(rng, 0.30, 500, 3000, 0.02)
    crack = crack / (np.abs(crack).max() + 1e-9) * 0.5
    hiss = D.highpass(D.white(0.15, rng), 4000) * D.env_points(0.15, [(0, 0), (0.01, 1), (0.15, 0)])
    x = D.mix(0.30, (body, 0, 1.0), (click(rng, 0.005, 1500, 10000, 0.0015), 0, 1.0), (crack, 0, 0.9), (hiss, 0.03, 0.25))
    return D.compress(x, -14, 3, 0.001, 0.05)


@sound('death', 'big', -8.5, 0.98, room='hall', note='주인공 사망: 큰 쿵 -> 헤이즈가 빠져나가며 음이 무너진다')
def death(rng, v):
    """몸통 100->30Hz(250ms) + 파열 + 음 A3->A1로 무너지는 헤이즈 음(톱니 저역 통과) + 빠져나가는 바람(3k->200Hz) + 큰 방 잔향."""
    sec = 0.98
    hitx = thump(sec, 100, 30, 0.25, drive=2.5) + 0.8 * burst(rng, sec, 300, 3000, 0.04)
    fall = D.lowpass(D.saw_f(D.curve(sec, HAZE_HZ, HAZE_HZ / 4, 'log'), 12), 1200) * D.env_points(sec, [(0, 0), (0.05, 1), (0.6, 0.6), (sec, 0)])
    out = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 3000, 200, 'log'), 1.5) * D.env_points(sec, [(0, 0.3), (0.1, 1), (sec, 0)])
    return hitx + 0.35 * fall + 0.4 * out / (np.abs(out).max() + 1e-9) + 0.8 * click(rng)


@sound('potion', 'move', -14.0, 0.45, note='물약 마시기: 코르크 퐁 + 꿀꺽 셋 + 회복 음')
def potion(rng, v):
    """코르크(사인 500->1100Hz 15ms + 앞소리) + 꿀꺽(공명 사인 280->520Hz 짧게 셋, 0.07~0.2초) + FM 벨 두 음(E5·A5, 0.24초)."""
    sec = 0.45
    pop = D.sine_sweep(0.03, 500, 1100, 'lin') * D.env_exp(0.03, 0.012, 0.0005)
    out = D.mix(sec, (pop, 0, 1.0), (click(rng, 0.003, 2000, 8000), 0, 0.6))
    for i, at in enumerate((0.07, 0.13, 0.19)):
        g = D.sine_sweep(0.05, 280 + 30 * i, 520 + 40 * i, 'lin') * D.env_ad(0.05, 0.005, 0.045)
        D.place(out, g + 0.3 * burst(rng, 0.05, 300, 1200, 0.015), at, 0.6)
    D.place(out, bell(0.2, semi(HAZE_HZ * 4, 7), 0.12, 2.0, 1.2), 0.24, 0.35)
    D.place(out, bell(0.18, semi(HAZE_HZ * 4, 12), 0.12, 2.0, 1.2), 0.30, 0.3)
    return out


# ======================= ③ 적 =======================
@sound('enemy_die', 'enemy', -11.0, 0.42, note='적 처치(연속 처치 소리가 없을 때): 쓰러지는 쿵 + 헤이즈가 흩어지는 쉬익')
def enemy_die(rng, v):
    """짧은 쿵(110->55Hz) + 중음 퍽(분홍 잡음 150~1100Hz) + 파열 + 흩어지는 바람(분홍 잡음 띠 2.5k->300Hz, 꼭대기 15%)."""
    thw = burst(rng, 0.42, 150, 1100, 0.04, color='pink')
    body = thump(0.42, 110, 55, 0.06, k=12, drive=2.0) + 0.8 * thw / (np.abs(thw).max() + 1e-9) + 0.6 * burst(rng, 0.42, 300, 2500, 0.025)
    puff = whoosh(rng, 0.42, 2500, 1800, peak=0.15, q=1.3, end_f=300, start=0.6)
    return body + 0.5 * puff


def _voice(rng, sec, f0, f1, vowels, rough=0.0, breath=0.3, jitter=0.02):
    """목소리 비슷한 소리: 톱니(음 높이 f0->f1, 흔들림) -> 모음 봉우리 둘을 시간 따라 섞음 + 숨소리 잡음."""
    n = D.n_of(sec)
    t = D.tvec(n)
    f = D.curve(sec, f0, f1, 'lin') * (1 + jitter * np.sin(2 * np.pi * 5.3 * t) + jitter * 0.5 * D.lowpass(rng.standard_normal(n), 30) * 8)
    src = D.saw_f(f, 40)
    if rough:
        src *= 1 + rough * np.sign(np.sin(2 * np.pi * 33 * t)) * D.lowpass(np.abs(rng.standard_normal(n)), 60) * 3
    u = t / t[-1]
    a = D.formant(src, vowels[0])
    b = D.formant(src, vowels[1])
    x = a * (1 - u) + b * u
    x += breath * D.bandpass(D.white(sec, rng), 800, 4000) * np.abs(x).max() * 0.6
    return x


@sound('windup_slum', 'windup', -14.0, 0.29, note='죄수(슬럼) 공격 예고: 힘을 모으는 신음 "으읍"')
def windup_slum(rng, v):
    """톱니 105->125Hz(흔들림) -> 모음 '어'->'오' 봉우리 + 숨소리, 앞 3ms에 솟는다."""
    x = _voice(rng, 0.29, 105, 125, ('uh', 'o'), breath=0.25)
    return x * D.env_points(0.29, [(0, 0.3), (0.03, 1.0), (0.22, 0.9), (0.29, 0)])


@sound('windup_thrower', 'windup', -15.0, 0.26, note='투척병 예고: 고철 조각을 집어 드는 짤그락')
def windup_thrower(rng, v):
    """쇠 조각 딸깍 9번(1.1~1.6kHz 판 모드, 0.02~0.18초) + 작은 끙(톱니 140Hz '어')."""
    scrap = rattle(rng, 0.26, 9, 0.55, 0.02, spread=0.16, start=0.0)
    grunt = _voice(rng, 0.12, 140, 130, ('uh', 'uh'), breath=0.4) * D.env_ad(0.12, 0.01, 0.1)
    return scrap + D.mix(0.26, (grunt / (np.abs(grunt).max() + 1e-9), 0.08, 0.3), (click(rng, 0.003, 1500, 6000), 0, 0.5))


@sound('windup_hound', 'windup', -14.0, 0.36, note='사냥개 예고: 낮은 으르렁 (덤비기 직전)')
def windup_hound(rng, v):
    """톱니 78->95Hz에 거친 떨림(33Hz) -> 모음 '우'->'아' + 숨, 포화."""
    x = _voice(rng, 0.36, 78, 95, ('u', 'a'), rough=0.6, breath=0.35, jitter=0.04)
    return D.saturate(x, 2.2) * D.env_points(0.36, [(0, 0.35), (0.04, 1), (0.3, 0.9), (0.36, 0)])


@sound('windup_guard', 'windup', -13.0, 0.40, note='간수·문지기 예고: 갑옷이 삐걱 + 철컥(곤봉을 든다)')
def windup_guard(rng, v):
    """마찰 삐걱(띠 잡음 1.4~3.5kHz를 붙었다 미끄러지는 22Hz 떨림으로) + 판 모드 철컥(0.3초)."""
    sec = 0.40
    t = D.tvec(sec)
    stick = (np.sin(2 * np.pi * 22 * t + 3 * np.sin(2 * np.pi * 3 * t)) > 0.2).astype(float)
    creak = D.peak(D.bandpass(D.white(sec, rng), 1400, 3500), 2300, 8, 10) * D.lowpass(stick, 300)
    creak *= D.env_points(sec, [(0, 0.5), (0.03, 1), (0.28, 0.7), (0.32, 0)])
    clank = plate_ring(rng, 0.12, 1.4, 0.04) + click(rng, total=0.12)
    return D.mix(sec, (creak, 0, 1.0), (clank, 0.3, 1.0))


@sound('windup_drone', 'windup', -15.0, 0.50, note='드론 예고: 충전 윙 (음이 오른다)')
def windup_drone(rng, v):
    """FM 음 420->1600Hz로 오름(변조 비 1.5, 깊이 늘어남) + 날개 윙윙(110Hz 떨림)."""
    sec = 0.50
    t = D.tvec(sec)
    whine = D.fm(sec, 420, 1.5, 1.0, None, fc1=1600) * (0.75 + 0.25 * np.sin(2 * np.pi * 110 * t))
    return whine * D.env_points(sec, [(0, 0.3), (0.05, 0.7), (0.45, 1), (0.5, 0)]) + 0.1 * D.bandpass(D.white(sec, rng), 2000, 6000) * 0.5


@sound('windup_cart', 'windup', -14.0, 0.80, note='수레 예고: 엔진이 부르릉 회전을 올린다 + 덜컹')
def windup_cart(rng, v):
    """점화 펄스열(초당 16->48번, 낮은 몸통 + 잡음) = 엔진 회전 + 우르릉(갈색 잡음) + 차체 덜컹(쇠 딸깍 6번)."""
    sec = 0.80
    rate = D.curve(sec, 16, 48, 'lin')
    ph = np.cumsum(rate) / D.RATE
    pulses = np.diff(np.floor(ph), prepend=0) > 0
    idx = np.nonzero(pulses)[0]
    out = D.zeros(sec)
    for i in idx:
        D.place(out, thump(0.05, 140, 70, 0.012) + 0.6 * burst(rng, 0.05, 300, 2500, 0.006), i / D.RATE, 1.0)
    rum = D.lowpass(D.brown(sec, rng), 250) * D.env_points(sec, [(0, 0.5), (0.7, 1), (0.8, 0)])
    out = D.mix(sec, (out, 0, 1.0), (click(rng, 0.004, 600, 5000), 0, 0.6))          # 시동을 거는 첫 딸깍
    return D.saturate(out + 0.3 * rum, 2.0) + 0.4 * rattle(rng, sec, 6, 0.4, 0.02, spread=0.6)


@sound('drone_torch', 'enemy', -14.0, 0.60, note='드론 화염·감시 레이저 장치: 불이 붙는 화륵 + 타오르는 쉬이')
def drone_torch(rng, v):
    """점화(띠 잡음 터짐) + 불길(분홍 잡음 300~2.5kHz, 천천히 일렁임) + 갈색 잡음 우르릉 + 불티 딱딱(초당 60)."""
    sec = 0.60
    t = D.tvec(sec)
    flame = D.bandpass(D.pink(sec, rng), 300, 2500) * (0.8 + 0.2 * np.sin(2 * np.pi * 9 * t + rng.uniform(0, 6)))
    flame *= D.env_points(sec, [(0, 0.4), (0.05, 1), (0.5, 0.8), (sec, 0)])
    roar = D.lowpass(D.brown(sec, rng), 300) * D.env_points(sec, [(0, 0.3), (0.05, 1), (sec, 0)])
    ign = burst(rng, sec, 800, 5000, 0.02)
    return flame / (np.abs(flame).max() + 1e-9) + 0.6 * roar + 0.8 * ign + 0.3 * D.crackle(sec, rng, 60, 0.002, 2500)


def _throw(rng, v, lo, hi, lp=None, drive=0.0, energy=0.0, scrap=0.4):
    """던지기: 팔을 휘두르는 짧은 바람 + 손을 떠나는 고철 딸깍."""
    k = VK[v]
    air = whoosh(rng, 0.20, lo * k, hi * k, peak=0.3, q=1.5, start=0.35)
    rel = rattle(rng, 0.20, 3, 0.6 * k, 0.015, spread=0.04, start=0.0)
    x = air + scrap * rel
    if energy:
        x += energy * haze_tone(0.2, HAZE_HZ * 2, rng, 0.5, tau=0.08)
    if lp:
        x = D.lowpass(x, lp)
    return D.saturate(x, drive) if drive else x


@sound('throw', 'enemy', -16.0, 0.20, variants=3, note='투척병이 고철을 던짐(포물선·직선): 휙 + 손을 떠나는 딸깍')
def throw(rng, v):
    """바람 쓸기 500->2000Hz + 쇠 딸깍 셋(1.4kHz 둘레)."""
    return _throw(rng, v, 500, 2000)


@sound('throw_fade', 'enemy', -17.0, 0.20, note='던지기(페이드 구간): 먹먹한 휙')
def throw_fade(rng, v):
    """같은 설계, 1.6kHz 저역 통과."""
    return _throw(rng, 0, 380, 1300, lp=1600)


@sound('throw_awake', 'enemy', -15.0, 0.20, note='던지기(각성 구간): 빠르고 밝은 휙')
def throw_awake(rng, v):
    """쓸기 650->2800Hz + 헤이즈 음 조금."""
    return _throw(rng, 1, 650, 2800, energy=0.1)


@sound('throw_critical', 'enemy', -15.0, 0.20, note='던지기(위험 구간): 거친 휙')
def throw_critical(rng, v):
    """같은 설계 + 포화 2.5."""
    return _throw(rng, 2, 550, 2400, drive=2.5)


@sound('throw_enhanced', 'enemy', -14.0, 0.20, note='던지기(강화): 무거운 휙 + 기운 음')
def throw_enhanced(rng, v):
    """낮은 쓸기 300->1400Hz + 헤이즈 음 A3 + 포화."""
    return _throw(rng, 0, 300, 1400, drive=1.8, energy=0.3, scrap=0.25)


# ======================= ④ 게이지 =======================
@sound('warn_low', 'gauge', -15.0, 0.50, note='게이지가 페이드로 내려감(다음 물결 예고에도): 낮게 내려가는 두 음, 먹먹')
def warn_low(rng, v):
    """사인 + 약한 3배음, E4 -> B3 두 음(0, 0.2초), 1.2kHz 저역 통과, 끝에 낮은 웅."""
    out = D.zeros(0.5)
    for at, f in ((0.0, semi(HAZE_HZ, 7) * 1.5), (0.2, semi(HAZE_HZ, 2) * 1.5)):
        n = D.sine_sweep(0.26, f, f * 0.97, 'lin') + 0.25 * D.sine_sweep(0.26, f * 3, f * 2.9, 'lin')
        D.place(out, n * D.env_ad(0.26, 0.004, 0.25, 1.5), at, 1.0)
    return D.lowpass(out, 1200) + 0.3 * thump(0.5, 70, 50, 0.2, attack=0.004)


@sound('warn_high', 'gauge', -14.0, 0.36, note='위험 구간 진입·폭발 정예의 헤이즈 덩어리: 다급한 높은 삑삑')
def warn_high(rng, v):
    """FM 삑(1320Hz, 변조 비 1, 깊이 1.5 = 사각파에 가까움) 두 번(0, 0.14초) + 지직 조금."""
    out = D.zeros(0.36)
    for at in (0.0, 0.14):
        b = D.fm(0.12, 1320, 1.0, 1.5) * D.env_ad(0.12, 0.002, 0.11, 0.8)
        D.place(out, b, at, 1.0)
    return out + 0.15 * zap(rng, 0.36, 200, 150, 300, 0.2, 3000)


@sound('zone_awake', 'gauge', -15.0, 0.55, note='각성 구간 진입: 기운이 솟는 반짝 화음(오름)')
def zone_awake(rng, v):
    """헤이즈 음계 화음(A4·C5·E5·A5)을 차례로 FM 벨로 + 오르는 바람 + 헤이즈 음이 위로 미끄러짐."""
    sec = 0.55
    out = D.zeros(sec)
    for i, st in enumerate((0, 3, 7, 12)):
        D.place(out, bell(0.4, semi(HAZE_HZ * 2, st), 0.2, 2.0, 1.5, 0.08), 0.04 * i, 0.6)
    up = whoosh(rng, sec, 500, 4000, peak=0.6, q=1.2, start=0.3)
    return out + 0.25 * up + 0.3 * haze_tone(sec, HAZE_HZ, rng, 0.4, rise=1.0) * D.env_points(sec, [(0, 0.2), (0.3, 1), (sec, 0)])


@sound('heartbeat', 'gauge', -15.0, 0.42, note='심장 소리(체력 30% 이하·위험 구간): 쿵-쿵 (두 번째는 작게)')
def heartbeat(rng, v):
    """사인 62->38Hz 쿵 두 번(0, 0.16초, 둘째 0.65배) + 아주 낮은 잡음 질감, 300Hz 저역 통과."""
    beat = thump(0.2, 62, 38, 0.05, attack=0.003, drive=1.6) + 0.2 * D.lowpass(burst(rng, 0.2, 40, 400, 0.04, color='pink'), 300)
    return D.lowpass(D.mix(0.42, (beat, 0, 1.0), (beat, 0.16, 0.65)), 300)


@sound('overload', 'big', -7.5, 0.98, room='hall', note='오버로드 폭발(100%) · 크래셔 페이즈 전환·땅 찍기·기둥: 큰 쾅')
def overload(rng, v):
    """폭발(땅울림 사인 150->28Hz 400ms + 중음 파열 + 갈색 잡음 꼬리) + 전기 방전 + 파편 후드득 20개 + 큰 방 잔향."""
    sec = 0.98
    x = boom(rng, sec, 70, 28, 0.4, 0.8, 0.1, 2.8)
    x += 0.45 * zap(rng, sec, 160, 50, 1200, 0.15)
    x += 0.35 * debris(rng, sec, 20, 600, 4000, 0.05, 0.5, 0.008)
    return x + click(rng, 0.006, 800, 8000, 0.002)


@sound('overload_zap', 'gauge', -10.0, 0.40, note='헤이즈 방전(건틀릿 큰 충전 돌진·감전 장치·폭발 효과): 지지직')
def overload_zap(rng, v):
    """낮은 톱니 웅웅(130->70Hz) + 빽빽한 딱딱(초당 2500, 3.5kHz 아래) + 띠 잡음 파열 + 짧은 쿵, 포화."""
    z = D.lowpass(zap(rng, 0.40, 130, 70, 2500, 0.1, 2500), 3500)
    return z + 0.5 * burst(rng, 0.4, 800, 5000, 0.03) + 0.6 * thump(0.4, 150, 60, 0.04, drive=2.0)


@sound('stun_end', 'gauge', -14.0, 0.25, note='오버로드 기절에서 깨어남: 머리를 터는 휙 + 맑은 두 음')
def stun_end(rng, v):
    """짧은 오르는 바람 600->2500Hz + FM 벨 E5->A5."""
    up = whoosh(rng, 0.25, 600, 2500, peak=0.4, q=1.5, start=0.4)
    b = D.mix(0.25, (bell(0.15, semi(HAZE_HZ * 4, 7), 0.07, 2, 1), 0.0, 1.0), (bell(0.15, semi(HAZE_HZ * 4, 12), 0.08, 2, 1), 0.07, 0.9))
    return 0.6 * up + 0.5 * b


def _enhance(rng, level, sec):
    """E 강화: 누른 순간 '팅' -> 기운이 차오름(헤이즈 음이 오르고 바람이 빨려 든다, 0.18~0.3초) -> '철컥' 잠김 + 화음이 남는다.
    단계마다 차오름이 길고 음이 높고 겹이 두꺼워진다(3단계는 잠길 때 작은 폭발)."""
    root = semi(HAZE_HZ, [0, 0, 3, 7][level])
    lock_at = 0.14 + 0.05 * level
    t = D.tvec(sec)
    grow = (0.15 + 0.85 * np.clip(t / lock_at, 0, 1) ** 1.5) * (t < lock_at)
    rise = haze_tone(sec, root, rng, 0.4 + 0.1 * level, rise=0.5) * grow
    suck = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 300, 3000, 'log'), 2) * grow ** 1.3
    suck = suck / (np.abs(suck).max() + 1e-9)
    lock = thump(sec, 160, 50, 0.08, drive=2.0) + plate_ring(rng, sec, 1.6, 0.08) * 0.4 + click(rng)
    notes = [0, 7] + ([12] if level >= 2 else []) + ([3] if level >= 3 else [])
    chord = sum(bell(sec, semi(root * 4, s), 0.25 + 0.05 * level, 2.0, 1.5, 0.1) for s in notes)
    press = bell(0.12, root * 4, 0.035, 2.0, 1.5, 0.02) + click(rng, 0.004, 2000, 8000, total=0.12)
    x = D.mix(sec, (rise, 0, 0.5), (suck, 0, 0.3), (lock, lock_at, 1.0), (chord, lock_at, 0.25),
              (press / (np.abs(press).max() + 1e-9), 0, 0.45))
    if level >= 3:
        x = x + D.mix(sec, (boom(rng, sec * 0.5, 60, 30, 0.15, 0.3), lock_at, 0.5))
    return x


@sound('enhance', 'gauge', -12.0, 0.60, note='기운 차오름(공통: 형태 바꾸기·크래셔 배기 가동): 오름 -> 철컥')
def enhance(rng, v):
    """누른 순간 팅 + 헤이즈 음 A3이 오르고 띠 잡음이 빨려 든 뒤 0.19초에 철컥(몸통 + 판 모드) + 5도 화음."""
    return _enhance(rng, 1, 0.60)


@sound('enhance_1', 'gauge', -12.0, 0.70, note='E 강화 1단계(보라): 오름 -> 철컥 + 5도')
def enhance_1(rng, v):
    """팅 + 헤이즈 음 A3 오름 + 빨아들임 + 0.19초 잠김 + A5·E6."""
    return _enhance(rng, 1, 0.70)


@sound('enhance_2', 'gauge', -11.0, 0.85, note='E 강화 2단계(금): 더 높은 C4에서 오름, 화음 셋')
def enhance_2(rng, v):
    """팅 + 헤이즈 음 C4 오름 + 0.24초 잠김 + C6·G6·C7."""
    return _enhance(rng, 2, 0.85)


@sound('enhance_3', 'gauge', -10.0, 0.95, room='hall', note='E 강화 3단계(진홍, 궁극기 준비): 가장 길고 잠길 때 작은 폭발')
def enhance_3(rng, v):
    """팅 + 헤이즈 음 E4 오름 + 0.29초 잠김 + 폭발 겹 + 화음 넷(단3도까지)."""
    return _enhance(rng, 3, 0.95)


# ======================= ⑤ 줍기·보상 =======================
@sound('pickup', 'reward', -15.0, 0.35, note='줍기·형태 얻기·NPC 확인·크레딧: 밝은 두 음 띵-딩')
def pickup(rng, v):
    """FM 벨(변조 비 3.5) E6 -> B6, 두 번째는 60ms 뒤 + 작은 반짝 잡음."""
    a = bell(0.3, semi(HAZE_HZ * 4, 19 - 12), 0.12, 3.5, 1.8, 0.03)
    b = bell(0.28, semi(HAZE_HZ * 4, 14), 0.14, 3.5, 1.8, 0.03)
    return D.mix(0.35, (a, 0, 1.0), (b, 0.06, 0.9), (D.highpass(D.white(0.05, rng), 7000) * D.env_exp(0.05, 0.01), 0, 0.2))


def _absorb(rng, step_i):
    f = scale_note(step_i, HAZE_HZ * 4)
    tink = D.fm(0.16, f, 2.0, 1.3, 0.02) * D.env_exp(0.16, 0.045, 0.0008)
    glass = D.modal(0.16, [f * 2.32, f * 4.25], [0.03, 0.02], [0.3, 0.15], rng=rng)
    return tink + glass + 0.15 * click(rng, 0.002, 4000, 12000)


@sound('absorb_1', 'reward', -18.0, 0.16, note='헤이즈 조각이 몸에 닿음(1번째): 작은 띵, 차례로 음이 오른다')
def absorb_1(rng, v):
    """헤이즈 음계(단조 5음) 1번째 음 A4: FM 띵 + 유리 부분음 둘."""
    return _absorb(rng, 0)


@sound('absorb_2', 'reward', -18.0, 0.16, note='흡수 2번째: 한 음 위')
def absorb_2(rng, v):
    """음계 2번째 C5."""
    return _absorb(rng, 1)


@sound('absorb_3', 'reward', -18.0, 0.16, note='흡수 3번째')
def absorb_3(rng, v):
    """음계 3번째 D5."""
    return _absorb(rng, 2)


@sound('absorb_4', 'reward', -18.0, 0.16, note='흡수 4번째')
def absorb_4(rng, v):
    """음계 4번째 E5."""
    return _absorb(rng, 3)


@sound('absorb_5', 'reward', -18.0, 0.16, note='흡수 5번째(그 뒤로는 이 음)')
def absorb_5(rng, v):
    """음계 5번째 G5."""
    return _absorb(rng, 4)


@sound('absorb_done', 'reward', -14.0, 0.50, note='흡수 마무리(마지막 조각이 닿음): 화음이 피어오름')
def absorb_done(rng, v):
    """FM 벨 화음 A4·E5·A5 + 헤이즈 음 일렁임 + 작은 낮은 폭(몸에 스며듦)."""
    sec = 0.5
    ch = sum(bell(sec, semi(HAZE_HZ * 2, s), 0.22, 2.0, 1.2, 0.08) for s in (0, 7, 12))
    return 0.5 * ch + 0.3 * haze_tone(sec, HAZE_HZ * 2, rng, 0.5, tau=0.2) + 0.5 * thump(sec, 120, 60, 0.05, attack=0.002)


def _streak(rng, level):
    """연속 처치: 처치의 쿵(몸통) + 오르는 짧은 음(단계마다 음계가 오르고 겹이 많아진다) + 흩어지는 바람."""
    sec = 0.36 + 0.04 * (level - 1)
    thw = burst(rng, sec, 150, 1100, 0.04, color='pink')
    body = thump(sec, 120, 55, 0.05, k=12, drive=2.0) + 0.8 * thw / (np.abs(thw).max() + 1e-9) + 0.6 * burst(rng, sec, 300, 2500, 0.02) + 0.8 * click(rng)
    f = scale_note(level - 1, HAZE_HZ * 2)
    sting = D.fm(sec, f, 2.0, 1.0 + 0.25 * level, 0.08) * D.env_exp(sec, 0.12 + 0.02 * level, 0.002)
    if level >= 3:
        sting += 0.6 * D.fm(sec, f * 1.5, 2.0, 1.0, 0.08) * D.env_exp(sec, 0.12, 0.002)
    if level >= 5:
        sting += 0.5 * D.fm(sec, f * 2, 3.0, 1.5, 0.05) * D.env_exp(sec, 0.15, 0.002)
    puff = whoosh(rng, sec, 2200, 1500, peak=0.12, q=1.3, end_f=300, start=0.5)
    return body + (0.25 + 0.03 * level) * D.mix(sec, (sting, 0.01, 1.0)) + 0.3 * puff


for _lv in range(1, 7):
    sound(f'kill_streak_{_lv}', 'reward', -15.0 + 0.5 * _lv, round(0.36 + 0.04 * (_lv - 1), 2),
          note=f'연속 처치 {_lv}단계(2.2초 안에 이어 잡을 때): 처치 쿵 + 음계 {_lv}번째 음' + (' + 5도' if _lv >= 3 else '') + (' + 옥타브' if _lv >= 5 else ''))(
        (lambda lv: (lambda rng, v: _streak(rng, lv)))(_lv))
    SOUNDS[f'kill_streak_{_lv}']['technique'] = ('처치 쿵(사인 120->55Hz + 중음 퍽 + 파열) + FM 음(헤이즈 음계 단계마다 한 칸 위, 변조 깊이 늘어남)'
                                            ' + 3단계부터 5도, 5단계부터 옥타브 + 흩어지는 바람')


@sound('kill_last', 'big', -9.0, 0.95, room='hall', note='방의 마지막 적(잠깐 멈춤): 깊은 쾅 + 큰 종 + 길게 퍼지는 꼬리')
def kill_last(rng, v):
    """땅울림 사인 90->26Hz(350ms) + 파열 + 종 모드(220Hz, 비율 D.BELL, 감쇠 500ms) + 헤이즈 음 A2 + 큰 방 잔향."""
    sec = 0.95
    x = thump(sec, 90, 26, 0.35, drive=2.5) + 0.7 * burst(rng, sec, 300, 3000, 0.04) + 0.9 * click(rng)
    b = D.strike(sec, HAZE_HZ * 2, D.BELL, 0.5, rng, 0.85, 0.8, 0.003)
    return x + 0.35 * b + 0.3 * haze_tone(sec, HAZE_HZ / 2, rng, 0.3, tau=0.4)
