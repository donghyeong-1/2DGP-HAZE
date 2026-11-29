"""효과음 v5 ② 몸과 적: 맞는 쪽 재질, 주인공 움직임·맞음, 적 예고·처치·함정, 보상·게이지 (W-F, 2026-11-29).

짜임(docs/sfx_reference.md 2절):
- 재질 소리는 앞소리를 같게 두고 몸통만 바꾼다(메이플: 몬스터마다 '맞음·죽음' 소리를 따로 둔다).
- 움직임은 폴리 질감(실크송: 옷자락으로 점프·착지, 종이로 날개, 가죽으로 삐걱).
- 적 예고는 적마다 다른 음색 + 공격 직전으로 갈수록 오른다(하데스: 소리는 '상황 인지'를 준다).
"""
import numpy as np

from sfx_v4 import dsp as D
from .kit import (HAZE_HZ, VK, bell, boom, bubbles, burst, cloth, crack, crystal_ring, debris, haze_tone, leather, note, nz,
                  paper, plate_ring, rattle, rise_hum, semi, sound, sub, thump, tick, whoosh, zap)

MAT_REF = '메이플(몬스터마다 맞음·죽음 소리), 공통 타격 짜임(앞소리는 두고 몸통만 바꾼다)'
MOVE_REF = '실크송·할로우 나이트(옷자락·천으로 만든 점프·착지 폴리)'


# ======================= 맞는 쪽 재질 =======================
def _mat(rng, v, sec, body, w=None, top=0.7, tone=2000.0):
    """앞소리(모든 재질 같은 짜임) + 재질 몸통 + (무게)."""
    k = VK[v]
    x = top * crack(rng, sec, 1500, 9000, 0.0018, tone * k, 0.35) + body
    if w is not None:
        x = x + 0.6 * w                                   # 맞는 쪽은 몸통이 얼굴, 무게는 조금
    return D.saturate(x, 1.8)


def _flesh(rng, v, sec, lo=140, hi=1300, tau=0.035, squish=0.5):
    """살: 둔한 퍽(분홍 잡음) + 젖은 짓눌림(음이 내려가는 좁은 띠 잡음 20ms)."""
    k = VK[v]
    thud = nz(burst(rng, sec, lo * k, hi * k, tau, color='pink'))
    sq = D.sweep_bandpass(D.white(sec, rng), D.curve(sec, 1800 * k, 500 * k, 'exp', 8), 4) * D.env_exp(sec, 0.02, 0.001)
    return thud + squish * nz(sq)


@sound('enemy_hit', 'material', -13.0, 0.20, variants=3, ref=MAT_REF, note='재질이 없는 적이 맞음(공통)')
def enemy_hit(rng, v):
    """앞소리 + 살 몸통 + 작은 쿵."""
    return _mat(rng, v, 0.20, _flesh(rng, v, 0.20), sub(0.20, 150 * VK[v], 60, 0.03, 1.2))


@sound('hit_flesh', 'material', -13.0, 0.20, variants=3, ref=MAT_REF + ', 할로우 나이트 벌레 적(맞으면 짧게 짓눌린다)',
       note='사람(죄수·투척병·무당)이 맞음: 둔한 퍽 + 짧은 짓눌림')
def hit_flesh(rng, v):
    """앞소리 + 살 몸통(퍽 35ms + 짓눌림) + 쿵 140->55Hz. 0.20초."""
    return _mat(rng, v, 0.20, _flesh(rng, v, 0.20), sub(0.20, 140 * VK[v], 55, 0.035, 1.3))


@sound('hit_beast', 'material', -13.0, 0.22, variants=3, ref=MAT_REF + ', 하데스 짐승형 적(맞으면 짧게 깽)', note='사냥개가 맞음: 퍽 + 짧은 깽')
def hit_beast(rng, v):
    """살 몸통 + 짧은 짐승 울음(톱니 420->260Hz 60ms, 모음 '아'->'우')."""
    k = VK[v]
    sec = 0.22
    n = D.n_of(0.07)
    yelp = D.formant(D.saw_f(D.curve(0.07, 430 * k, 260 * k, 'lin'), 25), 'a') * np.linspace(1, 0, n) ** 1.5
    out = _mat(rng, v, sec, _flesh(rng, v, sec, 160, 1400, 0.03), sub(sec, 150 * k, 60, 0.03, 1.2))
    return D.place(out, nz(yelp), 0.012, 0.45)


@sound('hit_small', 'material', -13.0, 0.16, variants=3, ref=MAT_REF + ' (작은 몬스터는 높고 짧게)', note='쥐 떼가 맞음: 작고 높은 톡 + 찍')
def hit_small(rng, v):
    """앞소리 밝게 + 작은 퍽(400~2.5kHz 15ms) + 짧은 찍 소리(사인 2.2->1.4kHz 25ms)."""
    k = VK[v]
    sec = 0.16
    squeak = D.sine_sweep(0.03, 2300 * k, 1400 * k, 'lin') * D.env_ad(0.03, 0.004, 0.026)
    out = _mat(rng, v, sec, nz(burst(rng, sec, 400 * k, 2500 * k, 0.015)), None, 0.8, 3000)
    return D.place(out, squeak, 0.008, 0.4)


@sound('hit_armor', 'material', -13.0, 0.24, variants=3, ref=MAT_REF + ', 하데스 방패병(쇠가 막는 쨍)', note='간수·문지기(갑옷)가 맞음: 쇠판 쨍 + 둔한 쿵')
def hit_armor(rng, v):
    """앞소리 + 철판 울림(비배음 일곱, 90ms) + 몸 안쪽 둔한 쿵."""
    k = VK[v]
    sec = 0.24
    body = nz(plate_ring(rng, sec, k, 0.08, 1.1)) + 0.5 * nz(burst(rng, sec, 200 * k, 1200 * k, 0.025, color='pink'))
    return _mat(rng, v, sec, body, sub(sec, 130 * k, 55, 0.04, 1.4), 0.8, 2600)


@sound('hit_mech', 'material', -13.0, 0.24, variants=3, ref=MAT_REF + ' (기계형 적: 쇠통 덜컹 + 전기 지직)', note='드론·수레(기계)가 맞음: 속 빈 쇠통 덜컹 + 지직')
def hit_mech(rng, v):
    """앞소리 + 속 빈 쇠통 울림(낮은 비배음 셋, 60ms) + 짧은 전기 지직 + 나사 딸깍."""
    k = VK[v]
    sec = 0.24
    can = nz(D.modal(sec, [380 * k, 910 * k, 1530 * k, 2650 * k], [0.06, 0.04, 0.03, 0.02], [1, 0.7, 0.5, 0.3], rng=rng, detune=0.02))
    body = can + 0.35 * zap(rng, sec, 200 * k, 120, 600, 0.03) + 0.3 * tick(sec, 3200 * k, 0.006)
    return _mat(rng, v, sec, body, sub(sec, 160 * k, 70, 0.03, 1.2), 0.8, 2800)


@sound('hit_armor_crystal', 'material', -13.0, 0.26, ref=MAT_REF, note='결정 기사가 맞음: 쇠판 + 결정 쨍')
def hit_armor_crystal(rng, v):
    """앞소리 + 철판 울림 + 결정 울림(1.5kHz 유리 모드, 120ms)."""
    sec = 0.26
    body = nz(plate_ring(rng, sec, 1.1, 0.07)) + 0.6 * nz(crystal_ring(rng, sec, 1.0, 0.12))
    return _mat(rng, 0, sec, body, sub(sec, 130, 55, 0.04, 1.3), 0.8, 2800)


@sound('hit_crystal', 'material', -13.0, 0.26, ref=MAT_REF, note='감시 눈(결정)이 맞음: 유리가 쨍 + 잘게 부서짐')
def hit_crystal(rng, v):
    """앞소리 밝게 + 결정 울림(160ms) + 잔 파편(3~8kHz)."""
    sec = 0.26
    body = nz(crystal_ring(rng, sec, 1.0, 0.16)) + 0.35 * debris(rng, sec, 10, 3000, 8000, 0.01, 0.1, 0.003)
    return _mat(rng, 0, sec, body, None, 0.9, 3400)


@sound('hit_ethereal', 'material', -13.0, 0.28, ref=MAT_REF + ', 할로우 나이트 유령형(숨결 같은 쉬익 + 흩어지는 결)',
       note='망령·보호막이 맞음: 속이 빈 숨결 + 흩어지는 방울')
def hit_ethereal(rng, v):
    """앞소리 작게 + 숨결 쓸기(분홍 잡음 띠 2.5k->700Hz) + 낮은 유령 음(모음 '우' 떨림) + 방울 꼬리."""
    sec = 0.28
    breath = nz(whoosh(rng, sec, 2500, 2000, peak=0.08, q=1.4, start=0.8, end_f=700))
    n = D.n_of(sec)
    moan = D.formant(D.saw_f(np.full(n, 180.0) * (1 + 0.03 * np.sin(D.tvec(sec) * 2 * np.pi * 6)), 20), 'u') * D.env_exp(sec, 0.08, 0.004)
    return _mat(rng, 0, sec, breath + 0.4 * nz(moan) + 0.3 * bubbles(rng, sec, 8, 0.02, 0.18, 900, 2600), None, 0.45, 1500)


@sound('hit_boss_metal', 'material', -13.0, 0.32, room='hall', ref=MAT_REF + ', 하데스 큰 적(맞아도 무게가 남는다)', note='크래셔(큰 쇠 기계)가 맞음: 무거운 쇠 쿵 + 긴 쇠 울림')
def hit_boss_metal(rng, v):
    """앞소리 + 낮은 철판 울림(0.7배, 150ms) + 큰 쿵 100->40Hz."""
    sec = 0.32
    body = nz(plate_ring(rng, sec, 0.7, 0.15)) + 0.4 * nz(burst(rng, sec, 150, 900, 0.03, color='pink'))
    return _mat(rng, 0, sec, body, sub(sec, 100, 40, 0.06, 1.8), 0.8, 2000)


@sound('hit_boss_crystal', 'material', -13.0, 0.32, room='hall', ref=MAT_REF, note='아크(큰 결정)가 맞음: 낮은 결정 쨍 + 쿵')
def hit_boss_crystal(rng, v):
    """앞소리 + 낮은 결정 울림(0.6배, 220ms) + 쿵 + 잔 파편."""
    sec = 0.32
    body = nz(crystal_ring(rng, sec, 0.6, 0.22)) + 0.3 * debris(rng, sec, 8, 2500, 7000, 0.01, 0.1, 0.003)
    return _mat(rng, 0, sec, body, sub(sec, 110, 45, 0.05, 1.5), 0.8, 2400)


@sound('hit_organic', 'material', -13.0, 0.30, room='hall', ref=MAT_REF + ', 할로우 나이트 살덩이 보스(젖은 낮은 퍽)', note='심장(살덩이 보스)이 맞음: 젖고 낮은 퍽 + 끈적임')
def hit_organic(rng, v):
    """앞소리 어둡게 + 낮은 살 몸통(80~700Hz) + 짓눌림 크게 + 끈적한 방울."""
    sec = 0.30
    body = _flesh(rng, 0, sec, 80, 700, 0.05, 0.8) + 0.3 * bubbles(rng, sec, 6, 0.02, 0.15, 300, 900, 0.02)
    return _mat(rng, 0, sec, body, sub(sec, 90, 38, 0.07, 1.8), 0.5, 1200)


# ======================= 주인공 움직임 =======================
@sound('dash', 'move', -16.0, 0.22, variants=3, ref=MOVE_REF + ', 하데스 대시(짧고 가벼운 순간 이동 같은 쉭)', note='대시: 옷자락이 휙 + 압축 바람 + 헤이즈 잔광')
def dash(rng, v):
    """빠른 바람 650->2800Hz(꼭대기 20%) + 옷자락 펄럭임 + 헤이즈 음 A5 한 번 스침."""
    k = VK[v]
    sec = 0.22
    air = nz(whoosh(rng, sec, 650 * k, 2800 * k, peak=0.2, q=1.6, start=0.5, end_f=900 * k))
    glint = haze_tone(sec, semi(HAZE_HZ * 8, 0), rng, 0.3) * D.env_points(sec, [(0, 0), (0.03, 1), (0.15, 0)])
    return air + 0.6 * cloth(rng, sec, 0.2, 800 * k, 4500 * k) + 0.08 * glint


@sound('jump', 'move', -21.0, 0.16, variants=3, ref=MOVE_REF, note='점프: 발로 바닥을 차는 툭 + 옷자락 휙(위로)')
def jump(rng, v):
    """발 구름(사인 110->60Hz 25ms) + 신발 끌림(띠 잡음 6ms) + 옷자락 펄럭임(위로 밝아짐)."""
    k = VK[v]
    sec = 0.16
    push = thump(sec, 110 * k, 60 * k, 0.025)
    scuff = nz(burst(rng, sec, 1500, 5000, 0.006))
    return 0.8 * push + 0.4 * scuff + 0.9 * cloth(rng, sec, 0.35, 900 * k, 5000 * k)


@sound('double_jump', 'move', -19.0, 0.26, ref=MOVE_REF + ', 실크송 호넷(공중에서 한 번 더: 천이 크게 펄럭인다)', note='2단 점프: 공중에서 헤이즈를 터뜨려 한 번 더')
def double_jump(rng, v):
    """헤이즈 터짐(분홍 잡음 띠 800->3000Hz) + 큰 옷자락 펄럭임 + 오르는 FM 음 A4->E5 + 작은 낮은 폭."""
    sec = 0.26
    pop = nz(D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 800, 3000, 'log'), 1.5) * D.env_exp(sec, 0.06, 0.002))
    up = D.fm(sec, 440, 2.0, 1.0, 0.05, fc1=660) * D.env_exp(sec, 0.08, 0.004)
    return pop + 0.9 * cloth(rng, sec, 0.3) + 0.25 * up + 0.4 * thump(sec, 90, 50, 0.03)


@sound('land', 'move', -21.0, 0.18, variants=3, ref=MOVE_REF, note='착지: 발이 닿는 툭 + 옷자락이 내려앉음')
def land(rng, v):
    """발 쿵(사인 120->50Hz 35ms) + 밑창 툭(분홍 잡음 250~1400Hz) + 옷자락이 짧게 툭 떨어짐(꼭대기 10%) + 먼지 쉬."""
    k = VK[v]
    sec = 0.18
    body = thump(sec, 120 * k, 50 * k, 0.035) + 0.7 * nz(burst(rng, sec, 250 * k, 1400 * k, 0.012, color='pink'))
    dust = D.highpass(D.pink(sec, rng), 3000) * D.env_points(sec, [(0, 0), (0.01, 1), (sec, 0)])
    return body + 0.5 * cloth(rng, sec, 0.1, 600 * k, 3000 * k) + 0.15 * nz(dust)


@sound('step', 'move', -24.0, 0.13, variants=6, ref=MOVE_REF + ' (변주가 비슷하되 달라야 한다)', note='달리기 발소리(발이 닿는 장마다): 작은 툭 + 모래 사각')
def step(rng, v):
    """뒤꿈치 툭(사인 140->70Hz 15ms) + 밑창(분홍 잡음 300~1600Hz) + 모래 사각(잔 알갱이 넷) + 옷 스침. 여섯 변주."""
    k = VK[v]
    sec = 0.13
    heel = thump(sec, 140 * k, 70 * k, 0.015)
    sole = nz(burst(rng, sec, 300 * k, 1600 * k, 0.01, color='pink'))
    grit = debris(rng, sec, 4, 2500, 7000, 0.004, 0.03, 0.002)
    return 0.7 * heel + 0.7 * sole + 0.5 * nz(grit) + 0.25 * cloth(rng, sec, 0.2, 1000, 4000)


@sound('hit', 'hurt', -9.5, 0.30, variants=3, ref='하데스(맞으면 확실히 알아야 한다: 둔한 몸 충격 + 짧은 울림), 메이플(맞음은 짧게)',
       note='주인공이 맞음: 몸에 박히는 쿵 + 찢김 + 헤이즈가 새는 쉿 + 내려가는 음')
def hit(rng, v):
    """앞소리 + 쿵 130->55Hz(포화) + 중음 퍽 + 찢김(0.5~3kHz) + 30ms 뒤 쉿 + 짧게 내려가는 음(E5->A4, 아픔의 신호)."""
    k = VK[v]
    sec = 0.30
    x = crack(rng, sec, 1500, 10000, 0.0015, 2200 * k, 0.4) + thump(sec, 130 * k, 55 * k, 0.05, k=12, drive=2.5)
    x += 0.9 * nz(burst(rng, sec, 150 * k, 1200 * k, 0.035, color='pink')) + 0.5 * nz(burst(rng, sec, 500, 3000, 0.02))
    hiss = D.highpass(D.white(0.15, rng), 4000) * D.env_points(0.15, [(0, 0), (0.01, 1), (0.15, 0)])
    drop = D.sine_sweep(0.12, semi(HAZE_HZ * 4, 7) * k, HAZE_HZ * 2 * k, 'log') * D.env_exp(0.12, 0.05, 0.003)
    x = D.place(D.place(x, hiss, 0.03, 0.25), drop, 0.02, 0.18)
    return D.compress(x, -14, 3, 0.001, 0.05)


# ======================= 적 =======================
def _voice(rng, sec, f0, f1, vowels, rough=0.0, breath=0.3, jitter=0.02):
    n = D.n_of(sec)
    t = D.tvec(n)
    f = D.curve(sec, f0, f1, 'lin') * (1 + jitter * np.sin(2 * np.pi * 5.3 * t) + jitter * 0.5 * D.lowpass(rng.standard_normal(n), 30) * 8)
    src = D.saw_f(f, 40)
    if rough:
        src *= 1 + rough * np.sign(np.sin(2 * np.pi * 33 * t)) * D.lowpass(np.abs(rng.standard_normal(n)), 60) * 3
    u = t / t[-1]
    x = D.formant(src, vowels[0]) * (1 - u) + D.formant(src, vowels[1]) * u
    return nz(x) + breath * D.bandpass(D.white(sec, rng), 800, 4000) * 0.6


WIND_REF = '하데스(적마다 다른 예고 음색, 공격 직전으로 갈수록 커진다), 메이플(몬스터 공격 소리)'


@sound('windup_slum', 'windup', -14.0, 0.30, ref=WIND_REF, note='죄수(슬럼)·망령 예고(0.45초): 힘을 모으는 신음 "으읍" + 옷 스침')
def windup_slum(rng, v):
    """톱니 100->135Hz(오름) -> 모음 '어'->'오' + 숨 + 옷자락. 끝(공격 직전)이 가장 크다."""
    sec = 0.30
    x = _voice(rng, sec, 100, 135, ('uh', 'o'), 0.0, 0.3) * D.env_points(sec, [(0, 0.3), (0.22, 1), (sec, 0)])
    return x + 0.3 * cloth(rng, sec, 0.7)


@sound('windup_thrower', 'windup', -15.0, 0.26, ref=WIND_REF, note='투척병 예고(0.55초): 고철을 집어 드는 짤그락 + 작은 끙')
def windup_thrower(rng, v):
    """쇠 조각 딸깍 아홉(1.1~1.6kHz 판 모드) + 작은 끙(톱니 140Hz '어')."""
    sec = 0.26
    out = D.zeros(sec)
    for i in range(9):
        f = rng.uniform(1100, 1600)
        D.place(out, nz(D.modal(0.04, [f, f * 1.7, f * 2.6], [0.012, 0.008, 0.005], rng=rng)), 0.018 * i + (rng.uniform(0, 0.006) if i else 0.0), rng.uniform(0.4, 0.9) if i else 1.0)
    return out + 0.4 * _voice(rng, sec, 140, 150, ('uh', 'uh'), 0, 0.2) * D.env_points(sec, [(0, 0), (0.1, 1), (sec, 0)])


@sound('windup_hound', 'windup', -14.0, 0.30, ref=WIND_REF + ', 하데스 짐승형(덤비기 직전 낮게 으르렁)', note='사냥개·쥐 예고(0.28초): 낮은 으르렁 (덤비기 직전)')
def windup_hound(rng, v):
    """톱니 78->100Hz에 거친 떨림 -> 모음 '우'->'아' + 숨, 포화. 예고 시간(0.28초)에 맞춰 0.30초."""
    sec = 0.30
    x = _voice(rng, sec, 78, 100, ('u', 'a'), 0.6, 0.4) * D.env_points(sec, [(0, 0.4), (0.25, 1), (sec, 0)])
    return D.saturate(x, 2.5)


@sound('windup_guard', 'windup', -13.0, 0.42, ref=WIND_REF + ', 하데스 방패병(무거운 갑옷이 움직이는 소리)', note='간수·결정 기사·문지기 예고: 갑옷 삐걱 + 철컥(곤봉을 든다)')
def windup_guard(rng, v):
    """가죽·쇠 이음매 삐걱(leather 30Hz) + 갑옷 스침 + 0.32초에 철판 철컥."""
    sec = 0.42
    out = 0.6 * leather(rng, sec, 30, 1500) * D.env_points(sec, [(0, 0.5), (0.3, 1), (sec, 0)])
    out = D.place(out, nz(burst(rng, 0.03, 1200, 5000, 0.004)), 0.0, 0.5)   # 첫 순간 갑옷이 스치는 소리 (예고가 바로 들리게)
    out += 0.3 * cloth(rng, sec, 0.6, 1200, 5000)
    return D.place(out, nz(plate_ring(rng, 0.1, 1.3, 0.04)) + 0.5 * nz(burst(rng, 0.1, 1500, 6000, 0.005)), 0.32, 0.9)


@sound('windup_drone', 'windup', -15.0, 0.50, ref=WIND_REF + ', 실크송 날벌레(종이 날갯짓) + 충전음', note='드론·감시 눈 예고: 날갯짓이 빨라지며 충전 윙(음이 오른다)')
def windup_drone(rng, v):
    """종이 날갯짓(초당 30->60번으로 빨라짐 흉내: 두 겹) + FM 음 420->1600Hz로 오름."""
    sec = 0.50
    wings = 0.5 * paper(rng, sec, 30) + 0.5 * paper(rng, sec, 55) * np.linspace(0, 1, D.n_of(sec))
    charge = D.fm(sec, 420, 1.5, 1.5, None, fc1=1600) * D.env_points(sec, [(0, 0.2), (0.42, 1), (sec, 0)])
    return 0.6 * wings + 0.6 * nz(charge)


@sound('windup_cart', 'windup', -14.0, 0.80, ref=WIND_REF + ' (기계형: 엔진 회전이 오른다)', note='수레 예고(0.8초): 엔진이 부르릉 회전을 올린다 + 덜컹')
def windup_cart(rng, v):
    """점화 펄스열(초당 16->48번, 낮은 몸통 + 잡음) + 우르릉(갈색 잡음) + 차체 덜컹(쇠 딸깍 여섯)."""
    sec = 0.80
    n = D.n_of(sec)
    rate = D.curve(sec, 16, 48, 'lin')
    ph = np.cumsum(rate) / D.RATE
    pulse = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    eng = D.lowpass(pulse, 400) * 30 + 0.3 * D.bandpass(pulse, 800, 3000) * 10
    x = nz(eng) * D.env_points(sec, [(0, 0.3), (0.7, 1), (sec, 0)]) + 0.4 * D.lowpass(D.brown(sec, rng), 200)
    for i in range(6):
        D.place(x, nz(D.modal(0.05, [900, 1530, 2300], [0.015, 0.01, 0.007], rng=rng)), 0.08 + 0.11 * i, 0.4)
    return x


@sound('enemy_die', 'enemy', -11.0, 0.40, ref='메이플(몬스터 쓰러짐 소리), 할로우 나이트(쓰러지면 터지며 흩어진다)', note='적 처치(연속 처치 소리가 없을 때): 퍽 + 헤이즈가 방울로 흩어짐')
def enemy_die(rng, v):
    """앞소리 + 짧은 쿵 + 퍽 + 흩어지는 바람(2.5k->300Hz) + 위로 휘는 방울 열(헤이즈 조각)."""
    sec = 0.40
    x = crack(rng, sec, 1500, 8000, 0.002, 1800, 0.4) + thump(sec, 110, 55, 0.06, k=12, drive=2.0)
    x += 0.8 * nz(burst(rng, sec, 150, 1100, 0.04, color='pink'))
    return x + 0.45 * nz(whoosh(rng, sec, 2500, 1800, peak=0.12, q=1.3, end_f=300, start=0.6)) + 0.3 * bubbles(rng, sec, 10, 0.05, 0.25)


TRAP_REF = '하데스(함정이 적도 다치게 한다: 함정마다 제 소리), 메이플(맞는 몬스터 소리와 겹친다)'


@sound('enemy_trap_spike', 'material', -14.0, 0.26, ref=TRAP_REF, note='적이 가시를 밟음: 쇠 가시가 찌르는 칙 + 튕겨 오름 (재질 소리와 겹친다)')
def enemy_trap_spike(rng, v):
    """앞소리 날카롭게 + 쇠 가시 높은 울림 셋(2.8~5kHz) + 찌르는 짓눌림 + 튕겨 오르는 짧은 바람."""
    sec = 0.26
    stab = nz(D.modal(sec, [2800, 3900, 5100], [0.03, 0.02, 0.015], [1, 0.7, 0.5], rng=rng, detune=0.02))
    up = nz(whoosh(rng, sec, 500, 1800, peak=0.5, q=1.6, start=0.1))
    return crack(rng, sec, 2500, 11000, 0.0015, 3500, 0.4) + 0.6 * stab + 0.35 * up


@sound('enemy_trap_vent', 'material', -14.0, 0.40, ref=TRAP_REF, note='적이 증기에 데임: 뜨거운 쉬익 + 치익(지글)')
def enemy_trap_vent(rng, v):
    """증기 쉬익(높은 띠 잡음, 빠르게 솟음) + 데는 지글(잘게 딱딱, 3~7kHz) + 떠오르는 바람."""
    sec = 0.40
    steam = D.bandpass(D.white(sec, rng), 2500, 9000) * D.env_points(sec, [(0, 0.5), (0.02, 1), (sec, 0)])
    sizzle = D.crackle(sec, rng, 1500 * np.exp(-D.tvec(sec) / 0.15), 0.0007, 7000)
    return nz(steam) + 0.5 * nz(sizzle) + 0.3 * nz(whoosh(rng, sec, 400, 1500, peak=0.4, q=1.4))


@sound('enemy_trap_laser', 'material', -14.0, 0.30, ref=TRAP_REF, note='적이 레이저에 닿음: 지직 타는 소리 + 높은 삐')
def enemy_trap_laser(rng, v):
    """전기 지직 + 높은 FM 삐(2.4kHz, 짧게) + 타는 치익."""
    sec = 0.30
    beep = D.fm(sec, 2400, 1.0, 1.2, 0.05) * D.env_exp(sec, 0.06, 0.001)
    burn = D.highpass(D.white(sec, rng), 5000) * D.env_exp(sec, 0.08, 0.001)
    return zap(rng, sec, 220, 120, 1400, 0.08, 4000) + 0.35 * beep + 0.3 * nz(burn)


# ======================= 보상·게이지 =======================
REWARD_REF = '메이플(아이템 줍기·레벨 업처럼 짧고 밝은 음: 보상은 귀로 바로 안다), 할로우 나이트(소울을 모으는 맑은 소리)'


@sound('pickup', 'reward', -15.0, 0.30, ref=REWARD_REF, note='줍기·보상(조각·열쇠·문 열림 등): 밝은 두 음 띠링')
def pickup(rng, v):
    """FM 벨 두 음(헤이즈 음계 A5 -> E6, 45ms 간격, 위로) + 작은 반짝."""
    sec = 0.30
    out = D.zeros(sec)
    D.place(out, bell(0.22, note(5), 0.07, 3.0, 2.0), 0.0, 0.9)
    D.place(out, bell(0.25, note(8), 0.09, 3.0, 2.0), 0.045, 1.0)
    return out + 0.08 * D.highpass(D.white(sec, rng), 7000) * D.env_exp(sec, 0.03)


def _absorb(rng, step):
    sec = 0.14
    f = note(4 + step)
    return tick(sec, f, 0.035, 2.0, 1.2) + 0.4 * tick(sec, f * 2, 0.02, 2.0, 0.8)


@sound('absorb_1', 'reward', -18.0, 0.14, ref=REWARD_REF, note='처치 조각 흡수 1번째: 작은 유리 틱(음계를 올라간다)')
def absorb_1(rng, v):
    """헤이즈 음계 5번째 음의 FM 틱 + 옥타브 위."""
    return _absorb(rng, 1)


@sound('absorb_2', 'reward', -18.0, 0.14, ref=REWARD_REF, note='흡수 2번째')
def absorb_2(rng, v):
    """6번째 음."""
    return _absorb(rng, 2)


@sound('absorb_3', 'reward', -18.0, 0.14, ref=REWARD_REF, note='흡수 3번째')
def absorb_3(rng, v):
    """7번째 음."""
    return _absorb(rng, 3)


@sound('absorb_4', 'reward', -18.0, 0.14, ref=REWARD_REF, note='흡수 4번째')
def absorb_4(rng, v):
    """8번째 음."""
    return _absorb(rng, 4)


@sound('absorb_5', 'reward', -18.0, 0.14, ref=REWARD_REF, note='흡수 5번째(이후 같은 음)')
def absorb_5(rng, v):
    """9번째 음."""
    return _absorb(rng, 5)


@sound('absorb_done', 'reward', -14.0, 0.45, ref=REWARD_REF, note='흡수 끝: 모은 화음이 한 번 울림')
def absorb_done(rng, v):
    """헤이즈 음계 화음 셋(A5·C6·E6)을 FM 벨로 거의 함께 + 빨려 드는 짧은 바람."""
    sec = 0.45
    out = D.zeros(sec)
    for i, s in enumerate((5, 6, 8)):
        D.place(out, bell(0.4, note(s), 0.14, 2.0, 1.4), 0.012 * i, 0.8)
    return out + 0.2 * nz(whoosh(rng, sec, 2500, 900, peak=0.1, q=1.5, start=0.7))


@sound('orb_absorb', 'reward', -24.0, 0.20, variants=3, ref=REWARD_REF + ' (자주 나므로 아주 작고 짧게)',
       note='게이지 구슬이 몸에 닿음(타격 한 번의 구슬 묶음 마지막): 작은 청록 반짝 + 빨려 드는 숨')
def orb_absorb(rng, v):
    """짧게 빨려 드는 바람(3k->6kHz, 30ms) + 유리 틱 둘(헤이즈 음계, 변주마다 다른 음) + 아주 작은 방울."""
    sec = 0.20
    out = D.zeros(sec)
    suck = D.sweep_bandpass(D.white(0.05, rng), D.curve(0.05, 3000, 6000, 'log'), 3) * D.env_points(0.05, [(0, 0.6), (0.04, 1), (0.05, 0)])
    D.place(out, nz(suck), 0.0, 0.4)
    base = [6, 7, 8][v % 3]
    D.place(out, tick(0.12, note(base), 0.03, 2.0, 1.0), 0.03, 1.0)
    D.place(out, tick(0.12, note(base + 2), 0.025, 2.0, 0.8), 0.06, 0.7)
    return out + 0.15 * bubbles(rng, sec, 3, 0.05, 0.08, 1500, 3500, 0.008)


@sound('orb_swoop', 'reward', -27.0, 0.28, ref=REWARD_REF + ' (자주 나므로 아주 작게, 묶음마다 한 번)',
       note='H8 게이지 구슬이 멈칫했다가 주인공에게 빨려 들기 시작: 가속하는 슈웅 (첫 구슬이 닿는 0.2초 근처가 꼭대기)')
def orb_swoop(rng, v):
    """빨려 드는 바람(띠 잡음 900 -> 5.5kHz, 0.2초에 꼭대기, 가까워질수록 커지고 높아진다) + 아주 작게 따라 오르는
    헤이즈 음(음계 2번째 -> 6번째, 구슬 빛). 끝은 짧게 사라져 묶음의 마지막에 나는 orb_absorb(유리 틱)에 자리를 비켜 준다."""
    sec = 0.28
    air = whoosh(rng, sec, 900, 5500, peak=0.72, q=2.2, start=0.4, end_f=4200, color='white')
    hum = rise_hum(rng, sec, note(1), note(5), shimmer=0.2)
    hum = hum * D.env_points(sec, [(0, 0), (0.18, 1), (0.21, 0.6), (sec, 0)])
    return nz(air) + 0.18 * nz(hum)


def _streak(rng, k):
    """연속 처치 k단계: 처치 퍽 + 음계가 k만큼 올라간 벨 화음. 단계마다 높고 두껍다."""
    sec = 0.40 + 0.04 * k
    x = crack(rng, sec, 1500, 8000, 0.002, 1800, 0.4) + thump(sec, 120, 50, 0.05, drive=2.0) + 0.6 * nz(burst(rng, sec, 150, 1200, 0.035, color='pink'))
    for i in range(min(3, 1 + k // 2)):
        D.place(x, bell(0.3, note(k + 2 * i), 0.1 + 0.02 * k, 3.0, 1.8), 0.02 + 0.03 * i, 0.4)
    return x + 0.2 * bubbles(rng, sec, 6 + k, 0.04, 0.25)


STREAK_REF = '메이플(콤보·처치가 이어질수록 소리가 오른다), 하데스(연속 처치의 쾌감)'


@sound('kill_streak_1', 'enemy', -11.0, 0.44, ref=STREAK_REF, note='처치 1번째')
def kill_streak_1(rng, v):
    """처치 퍽 + 벨 한 음(음계 3)."""
    return _streak(rng, 1)


@sound('kill_streak_2', 'enemy', -11.0, 0.48, ref=STREAK_REF, note='연속 처치 2')
def kill_streak_2(rng, v):
    """벨 두 음."""
    return _streak(rng, 2)


@sound('kill_streak_3', 'enemy', -10.5, 0.52, ref=STREAK_REF, note='연속 처치 3')
def kill_streak_3(rng, v):
    """벨 두 음, 더 높게."""
    return _streak(rng, 3)


@sound('kill_streak_4', 'enemy', -10.5, 0.56, ref=STREAK_REF, note='연속 처치 4')
def kill_streak_4(rng, v):
    """벨 세 음."""
    return _streak(rng, 4)


@sound('kill_streak_5', 'enemy', -10.0, 0.60, ref=STREAK_REF, note='연속 처치 5')
def kill_streak_5(rng, v):
    """벨 세 음, 더 높게."""
    return _streak(rng, 5)


@sound('kill_streak_6', 'enemy', -10.0, 0.64, ref=STREAK_REF, note='연속 처치 6 이상')
def kill_streak_6(rng, v):
    """벨 세 음, 가장 높게."""
    return _streak(rng, 6)


@sound('kill_last', 'big', -9.0, 0.95, room='hall', ref='하데스(방의 마지막 적: 느려짐과 함께 깊은 일격 + 종)', note='방의 마지막 적: 깊은 일격 + 종소리')
def kill_last(rng, v):
    """폭발 겹(70->28Hz) + 처치 퍽 + 큰 종(헤이즈 음 A4, 비배음) + 긴 방울 꼬리."""
    sec = 0.95
    x = boom(rng, sec, 70, 28, 0.3, 0.5) + 0.7 * nz(burst(rng, sec, 150, 1500, 0.04, color='pink')) + crack(rng, sec, 1200, 8000, 0.002, 1600, 0.4)
    gong = D.modal(sec, [HAZE_HZ * 2, HAZE_HZ * 2 * 2.76, HAZE_HZ * 2 * 5.4], [0.5, 0.3, 0.15], [1, 0.5, 0.25], rng=rng, detune=0.004)
    return x + 0.45 * nz(gong) + 0.15 * bubbles(rng, sec, 14, 0.08, 0.5)


def _enhance(rng, level, sec):
    """E 강화: 누른 순간 팅 -> 기운이 차오름(오르는 헤이즈 음 + 빨려 드는 바람) -> 철컥 잠김 + 화음."""
    lock_at = 0.16 + 0.05 * level
    out = D.zeros(sec)
    D.place(out, tick(0.1, note(5 + level), 0.03, 2.0, 1.5), 0, 0.6)
    D.place(out, nz(rise_hum(rng, lock_at, HAZE_HZ / 2, semi(HAZE_HZ, [0, 0, 3, 7][level]), 0.35, 0.05 * level)), 0, 0.7)
    suck = D.sweep_bandpass(D.pink(lock_at, rng), D.curve(lock_at, 800, 4000, 'log'), 2) * np.linspace(0, 1, D.n_of(lock_at))
    D.place(out, nz(suck), 0, 0.4)
    lock = crack(rng, 0.2, 1500, 8000, 0.002, 2000, 0.4)[:D.n_of(0.2)] + nz(plate_ring(rng, 0.2, 1.4, 0.04))
    D.place(out, lock, lock_at, 0.8)
    for i in range(min(3, level + 1)):
        D.place(out, bell(sec - lock_at, note(3 + level + 2 * i), 0.15, 2.0, 1.2), lock_at + 0.01 * i, 0.4)
    if level >= 3:
        D.place(out, boom(rng, sec - lock_at, 70, 30, 0.2, 0.4), lock_at, 0.6)
    return out


@sound('enhance', 'gauge', -12.0, 0.55, ref='스컬(바꾸기·각성: 차오르고 잠긴다), 하데스 신의 축복',
       note='기운 차오름(공통: 형태 바꾸기·크래셔 배기 가동): 오름 -> 철컥')
def enhance(rng, v):
    """팅 + 오르는 헤이즈 음 + 빨려 드는 바람 -> 0.21초 철컥 + 화음 둘."""
    return _enhance(rng, 1, 0.55)


@sound('enhance_1', 'gauge', -12.0, 0.62, ref='스컬(바꾸기·각성), 하데스 신의 축복', note='E 강화 1단계 준비')
def enhance_1(rng, v):
    """1단계: 0.21초에 잠김, 화음 둘."""
    return _enhance(rng, 1, 0.62)


@sound('enhance_2', 'gauge', -11.0, 0.78, ref='스컬(바꾸기·각성), 하데스 신의 축복', note='E 강화 2단계 준비(더 길고 높다)')
def enhance_2(rng, v):
    """2단계: 0.26초에 잠김, 화음 셋."""
    return _enhance(rng, 2, 0.78)


@sound('enhance_3', 'gauge', -10.0, 0.92, room='hall', ref='스컬(바꾸기·각성), 하데스 신의 축복', note='E 강화 3단계(궁극기 준비)·건틀릿 궁극기 모으기(예전): 가장 크게, 잠길 때 작은 폭발')
def enhance_3(rng, v):
    """3단계: 0.31초에 잠김, 화음 셋 + 폭발 겹."""
    return _enhance(rng, 3, 0.92)
