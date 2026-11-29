"""효과음 v5 ④ K2 새 동작 (2026-11-29). 사용자: "새 동작에 맞는 소리들 제작해줘."

W-F 뒤에 생긴 동작(X1~X4, Y1~Y3, H1~H3: 사슬 채찍·serpent·처형, 무기별 찍기·대시 3타, 궁극기 넷의 새 단계, 대시 표식)의 소리.
W-F와 같은 원칙: 외부 음원·AI 생성 없이 코드로만 합성하고, 같은 무기는 v5에서 쓰던 재료(앞소리 crack, 무게 sub, 사슬 고리
rattle·link_clink·whip, 쇠파이프 pipe_ring, 총 _shot, 주먹 knuckle, 헤이즈 음)를 그대로 나눠 써서 한 벌로 들리게 한다.
소리마다 사건을 코드로 읽어 길이·꼭대기 시각을 그 동작의 시간(config 수치)에 맞췄다. 표는 docs/opus/TASKS.md 'K2'.
"""
import numpy as np

from sfx_v4 import dsp as D
from .kit import (HAZE_HZ, VK, bell, boom, bubbles, burst, chain_body, cloth, crack, debris, haze_tone, knuckle, leather,
                  link_clink, note, nz, pipe_ring, rattle, rise_hum, semi, sound, sub, thread, thump, tick, whip, whoosh, zap)
from .weapons import CHAIN_REF, FIST_REF, GUN_REF, PIPE_REF, _shot

WHIP_REF = '메이플 카데나(채찍처럼 뻗는 사슬), 채찍 끝이 소리보다 빨라지는 순간의 짧은 파열(고역 앞소리 + 아주 짧은 꼬리)'
EXEC_REF = '하데스·스컬(마무리 일격은 예고 -> 큰 일격, 예고는 짧고 높게 모은다)'
KI_REF = GUN_REF + ', 메이플 하이퍼·5차(조준 -> 모으기 -> 큰 포 -> 연쇄 폭발: 단계마다 다른 소리)'


def fit(x, sec):
    """x를 길이 sec로 (모자라면 0을 붙이고 넘치면 자른다)."""
    n = D.n_of(sec)
    x = np.asarray(x, dtype=float)
    return np.concatenate([x, np.zeros(max(0, n - len(x)))])[:n]


# ======================= 새 조각 =======================
def snap(rng, sec, at=0.0, k=1.0, bright=1.0):
    """채찍 끝 '딱'(크랙): 0.4ms짜리 양극 펄스(공기가 터지는 순간) + 2.5~12kHz 띠 잡음 1.2ms + 4kHz 근처 작은 울림 4ms.
    whip(v5)보다 짧고 날카롭다 - 몸통 없이 앞소리만."""
    out = D.zeros(sec)
    s = 0.02
    t = D.tvec(s)
    w = 0.00022 / max(0.5, bright)
    pulse = -(t - 0.0006) / w * np.exp(-((t - 0.0006) / w) ** 2)          # 가우스 미분 = 짧은 양극 파열
    hiss = D.bandpass(D.white(s, rng), 2500 * bright, min(15000, 12000 * bright)) * D.env_exp(s, 0.0012, 0.00005)
    ring = D.modal(s, [3900 * k, 6100 * k, 8300 * k], [0.004, 0.003, 0.002], [1, 0.6, 0.4], rng=rng, detune=0.02)
    D.place(out, nz(pulse) + 0.8 * nz(hiss) + 0.35 * nz(ring), at, 1.0)
    return out


def scrape(rng, sec, lo=900, hi=3200, grit=1.0, env=None):
    """쇠가 돌바닥을 긁는 소리: 좁은 띠 잡음(쓸리는 쇳소리) + 거친 알갱이(돌) + 낮은 웅(땅). env로 크기 모양."""
    n = D.n_of(sec)
    fc = D.curve(sec, lo, hi, 'lin') + 300 * np.sin(np.linspace(0, 9 * np.pi, n) + rng.uniform(0, 6))
    metal = D.sweep_bandpass(D.white(sec, rng), np.clip(fc, 300, 9000), 5)
    stone = D.crackle(sec, rng, 900 * grit + 1, 0.0009, 3500)
    low = D.lowpass(D.brown(sec, rng), 260)
    x = nz(metal) + 0.6 * nz(stone) + 0.35 * nz(low)
    return x * (env if env is not None else 1.0)


def stone_crack(rng, sec, at=0.0, k=1.0, count=14):
    """돌바닥이 갈라지는 '빠직': 짧은 중음 파열 여럿이 20ms 안에 몰리고 + 갈라지는 낮은 쿵 + 돌 조각 후드득."""
    out = D.zeros(sec)
    for i in range(count):
        a = at + 0.022 * rng.random() ** 1.4
        f = rng.uniform(600, 3200) * k
        D.place(out, burst(rng, 0.012, f * 0.7, f * 1.4, 0.0025), a, rng.uniform(0.4, 1.0))
    D.place(out, 0.7 * nz(thump(0.12, 160 * k, 60, 0.03, drive=2.0)), at, 1.0)
    return out


def coil(rng, sec, turns=2.0, lo=420, hi=1600, links=18, k=1.0):
    """사슬이 몸 둘레를 도는 '휙휙': 바람 띠가 도는 빠르기로 오르내리고(돌 때마다 가까워졌다 멀어짐) + 고리 짤랑이 이어짐."""
    n = D.n_of(sec)
    u = np.linspace(0, 1, n)
    swirl = 0.5 - 0.5 * np.cos(2 * np.pi * turns * u ** 0.85)
    fc = (lo + (hi - lo) * swirl) * k
    air = D.sweep_bandpass(D.pink(sec, rng), fc, 1.6) * (0.25 + 0.75 * swirl)
    ring = rattle(rng, sec, links, k, 0.011, spread=sec * 0.9, decay=3.0)
    return nz(air) + 0.45 * nz(ring)


def ki_hum(rng, sec, f, rise=0.0, tau=None):
    """쌍권총 궁극기의 기운 음 (ult_ki_shot와 같은 재료: 헤이즈 음의 배음 셋 + 반 옥타브 아래 톱니)."""
    t = D.tvec(sec)
    fr = f * (1 + rise * (t / t[-1]) ** 1.4)
    x = D.sine_f(fr) + 0.5 * D.sine_f(fr * 1.5) + 0.3 * D.saw_f(fr * 0.5, 8)
    if tau:
        x = x * np.exp(-t / tau)
    return x


# ======================= 사슬: 채찍 '딱' (Y2·H2·H3) =======================
@sound('chain_crack', 'chain', -13.0, 0.12, variants=3, ref=WHIP_REF,
       note='사슬 평타 1·2타·점프 평타: 끝이 다 펴져 튕기는 순간(ChainSwing._crack, 1타 0.10초·2타 0.11·0.20초)')
def chain_crack(rng, v):
    """크랙(양극 파열 + 고역 띠 잡음 + 4kHz 작은 울림) + 끝 고리 딸깍 둘(8ms 안) + 아주 짧은 쉬(25ms). 몸통·무게 없음, 0.12초."""
    k = VK[v]
    sec = 0.12
    out = snap(rng, sec, 0.0, k, 1.0 + 0.08 * v)
    D.place(out, link_clink(rng, 0.04, 1.15 * k, 0.006), 0.003, 0.35)
    D.place(out, link_clink(rng, 0.04, 1.3 * k, 0.005), 0.008, 0.22)
    tail = D.bandpass(D.white(0.03, rng), 4000, 11000) * D.env_exp(0.03, 0.008, 0.0005)
    return out + D.place(D.zeros(sec), 0.3 * nz(tail), 0.002)


@sound('chain_crack_ground', 'chain', -12.0, 0.30, ref=WHIP_REF + ', 하데스(땅을 친 공격은 바닥 쪽 짧은 쿵이 붙는다)',
       note='사슬 점프 평타 채찍이 땅 윗면에 닿아 튕김(H3, ChainSwing._crack의 땅 자리)')
def chain_crack_ground(rng, v):
    """같은 크랙 + 쇠가 돌바닥을 때리는 짧은 쿵(150->60Hz) + 돌 알갱이 + 튕겨 오르는 고리 짤랑 (먼지가 이는 자리)."""
    sec = 0.30
    out = snap(rng, sec, 0.0, 0.95, 0.9)
    out += 0.55 * stone_crack(rng, sec, 0.001, 1.0, 8)
    out += 0.45 * sub(sec, 150, 60, 0.04, 2.0)                       # 사슬 소리 한 벌(저음이 적다)에 맞춰 무게는 작게
    out += 0.45 * nz(rattle(rng, sec, 7, 0.95, 0.011, spread=0.12, decay=0.8, start=0.015))
    return out + 0.25 * debris(rng, sec, 10, 900, 4000, 0.02, 0.14)


@sound('chain_cinch', 'chain', -11.0, 0.34, ref=CHAIN_REF + ' (감은 것을 한 번에 조인다)',
       note='사슬 3타 회오리 끝 조임(Chain._finisher_snap): 감긴 적을 한 번에 조여 침')
def chain_cinch(rng, v):
    """앞소리 + 팽팽해지는 쇠 울림(파이프 1.5배, 위로 살짝 휨) + 고리가 한꺼번에 물리는 짤랑 몰림(30ms) + 쿵 + 가죽 같은 삐걱."""
    sec = 0.34
    out = crack(rng, sec, 1300, 9000, 0.002, 2300, 0.5)
    out += 0.8 * nz(pipe_ring(rng, sec, 1.5, 0.09, 1.0))
    out += 0.6 * nz(rattle(rng, sec, 14, 1.05, 0.01, spread=0.03, decay=0.6))
    out += 0.45 * sub(sec, 140, 55, 0.05, 2.2)                       # 사슬 소리 한 벌에 맞춰 무게는 작게
    return out + 0.2 * leather(rng, sec, 70, 700, tau=0.08)


# ======================= 사슬: 지상 차징 serpent (H2·H3) =======================
@sound('chain_serpent', 'chain', -12.0, 0.62, ref=CHAIN_REF + ', 실크송(땅을 기는 실), 하데스(무거운 쇠가 바닥을 끈다)',
       note='사슬 지상 차징 serpent: 발 앞 땅에 내리꽂혀 바닥을 따라 0.43초 기어감(ChainSerpent, 속도 1300px/s·사거리 560)')
def chain_serpent(rng, v):
    """내리꽂는 쇠 탁(앞소리 + 쿵 + 짤랑) -> 0.03~0.45초 바닥을 긁으며 기는 소리(쇠 긁힘 + 돌 알갱이, 꿈틀대며 크기가 출렁) +
    고리가 땅을 차례로 치는 딸깍 열 -> 멈추는 자리에서 작은 탁."""
    sec = 0.62
    out = crack(rng, sec, 1200, 8000, 0.002, 2000, 0.4)
    out += 0.7 * sub(sec, 150, 55, 0.05, 2.0)
    out += 0.5 * nz(rattle(rng, sec, 8, 0.95, 0.011, spread=0.05))
    crawl_t = 0.43
    t = D.tvec(sec)
    wig = 0.65 + 0.35 * np.sin(2 * np.pi * 9.0 * t)                     # 꿈틀거림 (wiggle 주기와 비슷하게)
    env = np.clip((t - 0.02) / 0.04, 0, 1) * np.clip((crawl_t + 0.04 - t) / 0.06, 0, 1) * wig
    out += 0.75 * scrape(rng, sec, 1600, 900, 1.2, env)
    for i in range(16):                                                 # 고리가 땅을 차례로 친다 (머리가 지나가며)
        D.place(out, link_clink(rng, 0.05, 0.8 + 0.01 * i, 0.009), 0.04 + i * 0.025, 0.35)
    D.place(out, nz(thump(0.1, 190, 80, 0.02)) + 0.5 * nz(rattle(rng, 0.1, 4, 0.9, 0.01, spread=0.03)), crawl_t, 0.5)
    return out


@sound('chain_bite', 'chain', -11.0, 0.24, ref=CHAIN_REF + ' (갈고리로 붙잡기)', note='serpent 머리가 지나는 적을 물어 그 자리에 묶음(첫 물기)')
def chain_bite(rng, v):
    """물어뜯는 철컥: 앞소리 + 높은 쇠 울림 짧게 + 쇠 이빨 맞물림(틱 둘 6ms) + 감기는 짤랑."""
    sec = 0.24
    out = crack(rng, sec, 1500, 9500, 0.0018, 2600, 0.5)
    out += 0.6 * nz(pipe_ring(rng, sec, 2.0, 0.05, 1.1))
    D.place(out, tick(0.04, 2900, 0.005, 3.1, 2.2), 0.0, 0.7)
    D.place(out, tick(0.04, 2300, 0.006, 2.7, 2.0), 0.006, 0.6)
    out += 0.5 * nz(rattle(rng, sec, 8, 1.0, 0.01, spread=0.1, start=0.01))
    return out + 0.5 * sub(sec, 160, 70, 0.03, 1.6)


@sound('chain_squeeze', 'chain', -10.5, 0.40, ref=CHAIN_REF + ', 실크송(실로 묶어 당김)',
       note='serpent가 멈춘 뒤 묶인 적을 한꺼번에 조이며 0.22초 끌어옴(ChainSerpent._squeeze_hit)')
def chain_squeeze(rng, v):
    """팽팽한 철컹(낮은 쇠 울림 + 쿵) + 조여 드는 삐걱(가죽 결, 음이 올라감) + 끌려오는 짧은 긁힘(0.22초) + 고리 몰림."""
    sec = 0.40
    out = crack(rng, sec, 1100, 7500, 0.002, 1800, 0.5)
    out += 0.9 * nz(pipe_ring(rng, sec, 1.2, 0.12, 1.0)) + sub(sec, 120, 45, 0.05, 2.4)
    groan = leather(rng, sec, 45, 650, tau=0.18) * D.env_points(sec, [(0, 0.5), (0.05, 1), (0.25, 0.6), (sec, 0)])
    t = D.tvec(sec)
    drag_env = np.clip(t / 0.02, 0, 1) * np.clip((0.26 - t) / 0.05, 0, 1)
    out += 0.4 * groan + 0.4 * scrape(rng, sec, 1200, 700, 0.8, drag_env)
    return out + 0.5 * nz(rattle(rng, sec, 12, 0.95, 0.011, spread=0.06, decay=0.7))


# ======================= 사슬: 지상 차징 spread (H4, 2026-11-29 / H7 공중 길에 맞춰 다시 설계) =======================
@sound('chain_spread', 'chain', -12.0, 0.46, ref=CHAIN_REF + ', 실크송(실이 양쪽으로 풀려 나감), 메이플 카데나(사슬을 멀리 던짐)',
       note='사슬 지상 차징 spread: 손(가슴 높이)에서 두 줄이 양옆 공중으로 0.31초 날아감(ChainSpreadAirArm, H7, 1800px/s·사거리 560)')
def chain_spread(rng, v):
    """양손에서 사슬이 풀려 나가는 쇠 '촤락'(앞소리 + 고리 짤랑 몰림, 무게 쿵 없음) -> 두 줄이 공기를 가르는 빠른 휙 둘(바람 띠,
    0.06·0.075초에 가장 크고 밝게, 음을 조금 다르게) + 끝 갈고리가 공기를 찢는 가는 쓸림 둘(3->9kHz) + 날아가며 풀리는 고리 짤랑
    (빽빽하다 성기게) - 멀어질수록 작고 어둡게 -> 0.31초 두 줄이 다 뻗어 팽팽해지는 작은 '칭' 둘(엇갈려)."""
    sec = 0.46
    t = D.tvec(sec)
    out = crack(rng, sec, 2000, 10000, 0.0018, 2600, 0.4)
    out += 0.5 * nz(rattle(rng, sec, 10, 1.1, 0.008, spread=0.03, decay=0.6))           # 손에서 풀리는 몰림
    away = np.exp(-np.clip(t - 0.07, 0, None) / 0.11)                                # 날아가 멀어진다
    for peak, f_hi, g in ((0.13, 3400, 0.9), (0.16, 2900, 0.75)):                    # 왼쪽·오른쪽 두 줄의 바람
        air = whoosh(rng, sec, 900, f_hi, peak=peak, q=1.8, start=0.3, end_f=1300, color='white')
        out += g * nz(air) * (0.35 + 0.65 * away)
    for a, f1 in ((0.004, 9000), (0.012, 8000)):                                     # 끝 갈고리가 공기를 찢는다
        D.place(out, nz(thread(rng, 0.26, 3000, f1, 0.22, 7.0)), a, 0.55)
    links = D.zeros(sec)
    for i in range(26):                                                             # 날아가며 풀리는 고리 (점점 성기고 작게)
        u = (i / 25) ** 1.5
        D.place(links, link_clink(rng, 0.04, 1.05 - 0.12 * u, 0.006), 0.01 + 0.28 * u, 0.5 * (1 - 0.75 * u))
    out += 0.6 * nz(links)
    run = 0.31
    for a, k in ((run - 0.004, 1.2), (run + 0.016, 1.08)):                           # 두 줄이 다 뻗어 팽팽해진다
        D.place(out, nz(snap(rng, 0.03, 0.0, k, 0.8)) + 0.5 * nz(link_clink(rng, 0.03, k, 0.008)), a, 0.3)
    return D.highpass(out, 160)


@sound('chain_reel_in', 'chain', -11.0, 0.36, ref=CHAIN_REF + ', 실크송(실로 묶어 당김)',
       note='spread 두 줄이 팽팽해져 걸린 적을 주인공 앞까지 끌어옴(ChainSpread pull, 2400px/s·최대 0.26초, H7부터 공중에서 감겨 옴)')
def chain_reel_in(rng, v):
    """팽팽해지는 철컹(앞소리 + 쇠 울림 1.3배 + 작은 쿵) -> 0.02~0.26초 공중으로 빠르게 감겨 드는 좌르륵(고리 짤랑이 점점 빽빽하고
    높게) + 다가오는 공기 쓸림(바람 띠가 가까워질수록 크고 밝게) -> 다 감겨 와 고리가 몰리는 짧은 짤랑."""
    sec = 0.36
    out = crack(rng, sec, 1200, 8000, 0.002, 1900, 0.5)
    out += 0.7 * nz(pipe_ring(rng, sec, 1.3, 0.07, 1.0)) + 0.35 * sub(sec, 130, 55, 0.03, 2.0)
    for i in range(18):                                                   # 감겨 드는 고리: 간격이 좁아지고 음이 오른다
        u = (i / 17) ** 0.8
        D.place(out, link_clink(rng, 0.04, 0.85 + 0.35 * u, 0.007), 0.02 + 0.24 * u, 0.25 + 0.15 * u)
    t = D.tvec(sec)
    fc = 900 * (5200 / 900) ** np.clip(t / 0.26, 0, 1)                             # 감겨 다가올수록 밝게
    env = np.clip((t - 0.02) / 0.04, 0, 1) * np.clip((0.27 - t) / 0.03, 0, 1) * (0.25 + 0.75 * np.clip(t / 0.25, 0, 1) ** 1.5)
    rush = D.sweep_bandpass(D.white(sec, rng), fc, 2.2) * env                    # 다가오는 공기
    out += 0.55 * nz(rush)
    return out + 0.4 * nz(rattle(rng, sec, 8, 1.05, 0.01, spread=0.04, start=0.26, decay=0.6))


# ======================= 사슬: 찍기 균열 사슬 (Y2 ChainQuake) =======================
@sound('chain_quake', 'chain', -10.0, 0.60, room='hall', ref=CHAIN_REF + ', 하데스(땅을 찍으면 둘레가 갈라진다)',
       note='사슬 점프 차징 착지: 박힌 사슬이 땅을 가르며 여덟 줄로 뻗고(0.12초) 적을 묶었다가 0.34초부터 땅으로 감겨 듦')
def chain_quake(rng, v):
    """땅이 갈라지는 빠직(돌 파열 몰림) + 쿵(90->34Hz) -> 0~0.12초 사방으로 뻗는 쇳소리(띠 잡음 위로 쓸림 넷, 엇갈려) +
    끝마다 갈고리 탁 -> 0.34~0.55초 땅으로 끌려 들어가는 낮은 긁힘 + 짤랑."""
    sec = 0.60
    out = stone_crack(rng, sec, 0.0, 0.9, 18)
    out += sub(sec, 90, 34, 0.05, 2.6) + 0.5 * boom(rng, sec, 70, 30, 0.2, 0.3)
    for i in range(4):
        z = thread(rng, 0.14, 900 + 300 * i, 4500, 0.5, 4)
        D.place(out, z, 0.005 + 0.01 * i, 0.35)
        D.place(out, link_clink(rng, 0.05, 0.9 + 0.05 * i, 0.012), 0.11 + 0.012 * i, 0.4)
    t = D.tvec(sec)
    sink = np.clip((t - 0.32) / 0.05, 0, 1) * np.clip((0.56 - t) / 0.08, 0, 1)
    out += 0.35 * scrape(rng, sec, 800, 500, 0.7, sink)
    return out + 0.4 * nz(rattle(rng, sec, 12, 0.9, 0.012, spread=0.2, start=0.33, decay=1.0)) * (t > 0.3)


# ======================= 대시 3타 처형 (H1·Y2·Y3) =======================
@sound('exec_start', 'accent', -14.0, 0.30, ref=EXEC_REF, note='대시 3타 처형 예고(초승달이 적을 감쌈, 0~0.14초) - 철파이프·공통')
def exec_start(rng, v):
    """높은 쇠를 가는 '스릉'(좁은 띠 잡음 3->7kHz, 0.14초에 꼭대기) + 숨을 들이쉬듯 오르는 바람 + 작은 헤이즈 음(위로)."""
    sec = 0.30
    shing = thread(rng, sec, 3000, 7500, 0.47, 9)
    inhale = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 500, 2600, 'log'), 1.6) * D.env_points(sec, [(0, 0), (0.14, 1), (0.2, 0.2), (sec, 0)])
    tone = haze_tone(sec, HAZE_HZ * 4, rng, 0.4, rise=0.5) * D.env_points(sec, [(0, 0), (0.14, 1), (sec, 0)])
    glint = D.place(D.zeros(sec), tick(0.06, 3300, 0.01, 2.76, 1.2), 0.0, 1.0)          # 초승달이 뜨는 순간 작은 쇳소리
    return 0.7 * shing + 0.6 * nz(inhale) + 0.25 * tone + 0.35 * glint


@sound('exec_chain_wrap', 'chain', -13.0, 0.30, ref=CHAIN_REF + ' (사슬을 던져 휘감는다)',
       note='사슬 처형 예고: 손에서 사슬이 뻗어(0.06초) 적 몸을 고리 넷으로 휘감음(0~0.24초)')
def exec_chain_wrap(rng, v):
    """뻗는 쉬익(실 쓸림 0.06초) + 몸 둘레를 감는 짤랑 소용돌이(고리 딸깍이 점점 빽빽하고 높아짐) + 바람 한 바퀴."""
    sec = 0.30
    out = 0.6 * thread(rng, sec, 1500, 6500, 0.2, 5)
    for i in range(20):
        at = 0.05 + 0.19 * (i / 20) ** 0.8
        D.place(out, link_clink(rng, 0.05, 0.85 + 0.015 * i, 0.01), at, 0.3 + 0.3 * i / 20)
    return out + 0.4 * coil(rng, sec, 1.0, 600, 1800, 6)


@sound('exec_chain_cinch', 'chain', -9.5, 0.46, room='hall', ref=CHAIN_REF + ', ' + EXEC_REF,
       note='사슬 처형 둘째 일격(0.24초): 감은 고리 넷이 한꺼번에 조여 몸에 붙음 + 떨림')
def exec_chain_cinch(rng, v):
    """조임(chain_cinch 짜임을 크게) + 철판 울림 + 고리 넷이 몸에 붙는 짤랑(4ms 간격) + 떨리는 고리(90Hz 결) 0.25초."""
    sec = 0.46
    out = crack(rng, sec, 1200, 9000, 0.002, 2100, 0.55)
    out += nz(pipe_ring(rng, sec, 1.35, 0.14, 1.0)) + 0.4 * nz(D.strike(sec, 640, D.PLATE[:5], 0.08, rng, 0.8, 0.8))
    out += sub(sec, 120, 40, 0.05, 2.6)
    for i in range(4):
        D.place(out, link_clink(rng, 0.05, 1.0 + 0.06 * i, 0.012), 0.004 * i, 0.6)
    t = D.tvec(sec)
    trem = (0.5 + 0.5 * np.sin(2 * np.pi * 45 * t)) * np.clip((0.3 - t) / 0.3, 0, 1)
    jitter = rattle(rng, sec, 18, 1.05, 0.006, spread=0.26, decay=2.0, start=0.02) * trem
    return out + 0.35 * nz(jitter)


@sound('exec_pipe_clang', 'impact', -8.0, 0.56, room='hall', ref=PIPE_REF + ', ' + EXEC_REF,
       note='철파이프 처형 둘째 일격: 금속 섬광(흰 별 + 회청 방사선) + 짧은 정지 0.07초')
def exec_pipe_clang(rng, v):
    """쇠파이프 타격(impact_pipe_heavy 재료) + 길게 우는 높은 쇠 '쨍'(막대 1.8배, 0.3초 = 섬광이 보이는 시간) + 반짝 FM 벨."""
    sec = 0.56
    k = 1.0
    t = crack(rng, sec, 1800, 11000, 0.002, 3000, 0.5)
    thw = nz(burst(rng, sec, 160, 1200, 0.028, color='pink'))
    clang = nz(pipe_ring(rng, sec, 1.8 * k, 0.3, 1.2)) + 0.5 * nz(pipe_ring(rng, sec, 1.0, 0.18, 0.9))
    shine = bell(sec, 2637, 0.22, 3.0, 1.6, 0.03)
    return D.saturate(1.1 * t + 0.8 * thw + 1.1 * clang + sub(sec, 130, 40, 0.06, 2.0), 2.2) + 0.25 * shine


@sound('exec_pistol_seeds', 'shot', -14.0, 0.30, ref=KI_REF + ' (지나치며 쏜 탄이 몸에 박힌다)',
       note='쌍권총 처형 예고: 탄 자국(기운 씨앗) 여섯이 0.24초 동안 차례로 적 몸에 박힘')
def exec_pistol_seeds(rng, v):
    """짧은 소음 총성(작은 _shot) 여섯이 0.04초 간격 + 박힐 때마다 기운의 '툭'(헤이즈 음 짧게, 차례로 조금씩 높아짐)."""
    sec = 0.30
    out = D.zeros(sec)
    for i in range(6):
        at = 0.24 * i / 6
        D.place(out, 0.7 * _shot(rng, i % 3, 0.06, 1.15, 0.2, 0.0, dark=6000), at, 0.8 - 0.04 * i)
        D.place(out, ki_hum(rng, 0.05, semi(HAZE_HZ * 4, 2 * i), 0.0, 0.012), at + 0.004, 0.35)
    return out


@sound('exec_pistol_pop', 'impact', -8.5, 0.70, room='hall', ref=KI_REF,
       note='쌍권총 처형 둘째 일격: 박힌 씨앗 여섯이 0.025초 간격으로 터지고(펑펑) 기탄 포격 끝과 같은 민트 광역 폭발')
def exec_pistol_pop(rng, v):
    """작은 기운 폭발 여섯(앞소리 + 퍽 + 기운 음, 25ms 간격, 음이 조금씩 오름) -> 0.23초에 큰 쾅(70->28Hz) + 방울 꼬리."""
    sec = 0.70
    out = D.zeros(sec)
    for i in range(6):
        pop = crack(rng, 0.12, 1500, 8000, 0.0018, 1700 + 140 * i, 0.4) + 0.8 * nz(burst(rng, 0.12, 300, 2600, 0.018))
        pop = pop + 0.4 * ki_hum(rng, 0.12, semi(HAZE_HZ * 2, 2 * i), 0.0, 0.03)
        D.place(out, pop, 0.025 * i, 0.75)
    D.place(out, boom(rng, 0.46, 70, 28, 0.3, 0.6), 0.23, 1.0)
    D.place(out, 0.25 * haze_tone(0.46, HAZE_HZ * 2, rng, 0.5, tau=0.2), 0.23)
    return out + 0.15 * bubbles(rng, sec, 10, 0.26, 0.3, 700, 2400)


@sound('exec_gauntlet_pulse', 'gauge', -13.0, 0.30, ref=FIST_REF + ', 메이플 하이퍼 매그넘 펀치(박동하며 모은다)',
       note='건틀릿 처형 예고: 주황 충격 고리가 세 번 박동하며 좁혀 듦(0·0.08·0.16초)')
def exec_gauntlet_pulse(rng, v):
    """박동 셋: 낮은 둥(80Hz 사인, 단계마다 세고 높게) + 기운 쉬(높은 띠가 좁아지듯 2k->5kHz) + 가죽 삐걱(주먹을 쥔다)."""
    sec = 0.30
    out = D.zeros(sec)
    for i in range(3):
        beat = thump(0.1, 110 + 20 * i, 55, 0.035, drive=1.5) + 0.4 * nz(burst(rng, 0.1, 400, 1800, 0.01))
        D.place(out, nz(beat), 0.08 * i, 0.6 + 0.2 * i)
    hiss = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 2000, 5000, 'log'), 3) * D.env_points(sec, [(0, 0.2), (0.22, 1), (sec, 0)])
    return out + 0.3 * nz(hiss) + 0.25 * leather(rng, sec, 55, 900, tau=0.1)


@sound('exec_gauntlet_uppercut', 'impact', -8.0, 0.66, room='hall', ref=FIST_REF + ', 스컬 미노타우로스(올려치기), 메이플 버닝 브레이커(불기둥)',
       note='건틀릿 처형 둘째 일격: 돌진 어퍼컷 - 적 발밑에서 주황 불기둥이 비스듬히 치솟고 적이 떠오름')
def exec_gauntlet_uppercut(rng, v):
    """주먹 타격(knuckle + 앞소리 + 쿵) + 치솟는 불기둥(불길 지직 + 아래에서 위로 오르는 넓은 쉬익 300->4kHz, 0.4초) + 폭발 겹."""
    sec = 0.66
    t = crack(rng, sec, 1000, 7000, 0.002, 1900, 0.5)
    body = knuckle(rng, sec, 1.2, 0.025)
    roar = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 300, 4000, 'log'), 1.4) * D.env_points(sec, [(0, 0), (0.03, 1), (0.4, 0.5), (sec, 0)])
    fire = zap(rng, sec, 140, 70, 1400, 0.25, 3500)
    x = 1.2 * t + 0.9 * body + sub(sec, 130, 40, 0.05, 2.6) + 0.8 * nz(roar) + 0.4 * fire
    return x + 0.6 * boom(rng, sec, 70, 30, 0.25, 0.5)


# ======================= 대시 표식 쌓임 (H1 다이아몬드) =======================
def _mark(rng, level):
    """표식 한 칸: 작은 유리·결정 '팅'(헤이즈 음계로 단계마다 오름) + 붉은 기운의 짧은 지직. 3칸째는 두 음 + 낮은 박동(처형 예고)."""
    sec = 0.26 if level < 3 else 0.34
    out = D.zeros(sec)
    f = note(2 + 2 * level)
    D.place(out, tick(0.2, f, 0.06, 2.0, 1.2) + 0.4 * tick(0.2, f * 2.0, 0.03, 2.76, 1.0), 0.0, 1.0)
    D.place(out, 0.25 * zap(rng, 0.08, 220, 120, 500, 0.02, 4000), 0.0)
    if level >= 3:
        D.place(out, tick(0.2, f * 1.5, 0.07, 2.0, 1.2), 0.045, 0.9)
        D.place(out, sub(0.2, 120, 60, 0.05, 1.5), 0.0, 1.5)
    return out


@sound('mark_1', 'accent', -19.0, 0.26, ref='메이플(표식·중첩 수가 오를 때 음이 오르는 작은 반짝), 하데스(중첩 표시음)', note='대시 공격 표식 1칸째(적 머리 위 마름모)')
def mark_1(rng, v):
    """헤이즈 음계 넷째 음의 유리 '팅' + 높은 배음 + 작은 지직."""
    return _mark(rng, 1)


@sound('mark_2', 'accent', -18.0, 0.26, ref='메이플(표식·중첩 수가 오를 때 음이 오르는 작은 반짝)', note='대시 공격 표식 2칸째(하나만 더: 몸에 금빛 마름모가 뜬다)')
def mark_2(rng, v):
    """1칸보다 두 음 높게."""
    return _mark(rng, 2)


@sound('mark_3', 'accent', -16.0, 0.34, ref='메이플(중첩이 다 차면 다른 소리로 알린다)', note='대시 공격 표식 3칸째 = 처형이 시작되는 순간')
def mark_3(rng, v):
    """두 음(5도 위) + 낮은 박동: 다 찼음을 알린다. 바로 뒤에 처형 예고 소리가 이어진다."""
    return _mark(rng, 3)


# ======================= 철파이프 (Y3 찍기, X1 궁극기 경로 빛줄기) =======================
@sound('charge_land_pipe', 'impact', -11.0, 0.55, ref=PIPE_REF + ', 하데스(큰 일격은 땅이 울리고 꼬리가 길다)',
       note='철파이프 점프 차징 착지 덧붙임(Y3 plunge-pipe): 앞뒤로 갈라지는 바닥 균열 + 튀는 돌 조각 + 먼지 파도')
def charge_land_pipe(rng, v):
    """공통 착지(charge_land) 위에 겹친다: 돌이 갈라지는 빠직 몰림 + 쇠 울림 낮게 + 0.03~0.4초 튀어 떨어지는 돌 조각 + 먼지 쉬."""
    sec = 0.55
    out = stone_crack(rng, sec, 0.0, 0.85, 20)
    out += 0.4 * nz(pipe_ring(rng, sec, 0.9, 0.15, 0.8))
    out += 0.6 * debris(rng, sec, 30, 500, 3200, 0.04, 0.36, 0.008)
    dust = D.bandpass(D.pink(sec, rng), 1500, 6000) * D.env_points(sec, [(0, 0), (0.04, 1), (0.3, 0.3), (sec, 0)])
    return out + 0.25 * nz(dust)


@sound('pipe_ult_blink', 'boss', -11.5, 0.30, variants=3, ref=PIPE_REF + ', 메이플(순간이동 연격: 짧게 사라지는 쉬-익 + 베기)',
       note='철파이프 궁극기 순간이동 베기 한 번(0.085초마다): 구간이 빛줄기로 쏘아지듯 그어짐 + 벰')
def pipe_ult_blink(rng, v):
    """앞소리 + 아주 빠른 빛줄기 쉬익(실 쓸림 4->10kHz, 0.05초 = 구간이 뻗는 시간) + 베기 쓸기 + 쇠 쨍 짧게 + 작은 쿵.
    0.085초 간격으로 이어져도 앞소리가 또렷하게 꼬리를 짧게."""
    k = VK[v]
    sec = 0.30
    t = crack(rng, sec, 2200, 11000, 0.0018, 3000 * k, 0.45)
    zipx = thread(rng, 0.08, 4000 * k, 10000, 0.3, 8)
    slash = D.sweep_bandpass(D.white(sec, rng), D.curve(sec, 6000 * k, 1800), 3) * D.env_exp(sec, 0.03)
    ring = nz(pipe_ring(rng, sec, 1.6 * k, 0.05, 1.1))
    return t + 0.6 * fit(zipx, sec) + 0.7 * nz(slash) + 0.35 * ring + sub(sec, 150, 60, 0.03, 1.6)


@sound('pipe_ult_surge', 'boss', -12.0, 0.50, room='hall', ref='메이플 5차(지나온 자리가 한꺼번에 빛나며 터진다), 실크송(실이 번지는 가는 소리)',
       note='철파이프 궁극기 마무리: 제자리로 돌아온 순간 경로 전체가 0.18초 한꺼번에 빛나고 0.45초 끊어지며 사라짐(PipeUltPath)')
def pipe_ult_surge(rng, v):
    """빛이 차오르는 높은 쉬이잉(띠 잡음 위로 쓸림 + 헤이즈 음 둘이 5도로 겹쳐 오름, 0.18초 꼭대기) ->
    끊어지며 사라지는 잘게 부서지는 반짝(작은 틱 여럿, 점점 드물게)."""
    sec = 0.50
    rise = D.sweep_bandpass(D.white(sec, rng), D.curve(sec, 2500, 9000, 'log'), 6) * D.env_points(sec, [(0, 0), (0.05, 0.6), (0.18, 1), (0.3, 0.3), (sec, 0)])
    tone = (haze_tone(sec, HAZE_HZ * 4, rng, 0.5) + 0.6 * haze_tone(sec, semi(HAZE_HZ * 4, 7), rng, 0.4)) * D.env_points(sec, [(0, 0), (0.18, 1), (sec, 0)])
    out = 0.7 * nz(rise) + 0.35 * nz(tone)
    D.place(out, tick(0.08, 2640, 0.02, 2.0, 1.4) + 0.4 * nz(burst(rng, 0.08, 2500, 9000, 0.003)), 0.0, 0.6)   # 제자리에 내려선 착
    for i in range(14):
        at = 0.18 + 0.3 * (i / 14) ** 0.7
        D.place(out, tick(0.05, rng.uniform(3500, 7000), 0.008, 2.76, 1.0), at, 0.35 * (1 - i / 16))
    return out


# ======================= 쌍권총 (Y3 찍기, 처형 위, X3 궁극기 '기탄 포격') =======================
@sound('pistol_dive_volley', 'shot', -12.0, 0.26, ref=GUN_REF + ', 실크송 호넷 아래 찍기',
       note='쌍권총 점프 차징 낙하 시작: 두 총으로 아래를 한 묶음(여섯 줄기) 난사(Pistols.charge_plunge)')
def pistol_dive_volley(rng, v):
    """짧은 한 발 여섯을 12ms 간격으로 좌우 번갈아(음 높이 둘) - 한 묶음이 '드르륵'으로 붙는다."""
    sec = 0.26
    out = D.zeros(sec)
    for i in range(6):
        D.place(out, _shot(rng, i % 3, 0.17, 1.05 if i % 2 else 0.95, 0.35, 0.15 if i == 5 else 0.0), 0.012 * i, 1.0 - 0.07 * i)
    return out


@sound('pistol_dive_shot', 'shot', -17.0, 0.12, variants=3, ref=GUN_REF, note='쌍권총 찍기: 떨어지는 동안 0.045초마다 아래로 쏘는 탄 줄기 한 발(연출)')
def pistol_dive_shot(rng, v):
    """평사(shot)보다 작고 짧게: 총구 파열 + 퍽, 노리쇠 소리 없음. 0.12초."""
    return _shot(rng, v, 0.12, 1.1, 0.3, 0.0)


@sound('ult_ki_sight', 'gauge', -17.0, 0.34, ref=KI_REF + ' (조준 고정: 높은 조준음이 이어진다)',
       note='쌍권총 궁극기 조준 고정 0.3초: 두 총을 들고 마우스 쪽으로 조준선(KiSight)이 흐르며 깜빡임')
def ult_ki_sight(rng, v):
    """조준 잠금 '삐빅'(FM 틱 둘, 30ms 간격) + 0.3초 동안 이어지는 가는 기운 음(민트, 빠르게 떨림 = 점이 흐른다) + 노리쇠 착."""
    sec = 0.34
    out = D.zeros(sec)
    D.place(out, tick(0.05, 2640, 0.012, 2.0, 1.4), 0.0, 1.0)
    D.place(out, tick(0.05, 3520, 0.012, 2.0, 1.4), 0.03, 0.9)
    t = D.tvec(sec)
    hum = ki_hum(rng, sec, HAZE_HZ * 4, 0.06) * (0.6 + 0.4 * np.sin(2 * np.pi * 30 * t)) * D.env_points(sec, [(0, 0), (0.04, 1), (0.28, 0.8), (sec, 0)])
    D.place(out, tick(0.04, 1900, 0.006, 2.7, 2.0) + 0.4 * nz(burst(rng, 0.04, 2500, 8000, 0.003)), 0.06, 0.5)
    return out + 0.35 * nz(hum)


@sound('ult_ki_seed', 'impact', -13.0, 0.18, variants=3, ref=KI_REF, note='쌍권총 궁극기 기 탄이 적에 맞아 기운 씨앗이 박힘(피해가 들어가는 탄마다)')
def ult_ki_seed(rng, v):
    """앞소리 톡 + 기운이 박히는 '툭-웅'(헤이즈 음 짧게 아래로 휨) + 작은 퍽. ult_hit보다 작고 짧다(난사 중 자주 난다)."""
    k = VK[v]
    sec = 0.18
    t = crack(rng, sec, 1800, 9000, 0.0015, 2400 * k, 0.5)
    f = D.curve(sec, HAZE_HZ * 4 * k, HAZE_HZ * 2.5 * k, 'exp', 6)
    tone = (D.sine_f(f) + 0.5 * D.sine_f(f * 1.5)) * D.env_exp(sec, 0.04, 0.001)
    return t + 0.6 * nz(tone) + 0.6 * nz(burst(rng, sec, 300, 2200, 0.015)) + 0.4 * sub(sec, 160, 70, 0.03, 1.5)


@sound('ult_ki_gather', 'gauge', -11.5, 0.30, room='hall', ref=KI_REF + ' (큰 포 전에 두 총구로 기운을 모은다)',
       note='쌍권총 궁극기 모으기 0.22초: 두 총구에 기운이 모이고(ki-gather) 조준선이 굵고 하얘짐')
def ult_ki_gather(rng, v):
    """빨려드는 바람(높은 쪽이 커짐 600->5kHz) + 기운 음이 A3->A5로 빠르게 오름(0.22초 꼭대기) + 지직 + 두 총을 모으는 철컥."""
    sec = 0.30
    hum = ki_hum(rng, sec, HAZE_HZ, 2.6) * D.env_points(sec, [(0, 0.2), (0.22, 1), (sec, 0)])
    suck = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 600, 5000, 'log'), 2.2) * D.env_points(sec, [(0, 0), (0.22, 1), (sec, 0)])
    clack = D.place(D.zeros(sec), tick(0.04, 2100, 0.006, 3.1, 2.2) + 0.5 * nz(burst(rng, 0.04, 2500, 8000, 0.003)), 0.0, 1.0)
    grit = zap(rng, sec, 120, 240, 900, 0.3, 3500) * D.env_points(sec, [(0, 0), (0.22, 1), (sec, 0)])
    return 0.8 * nz(hum) + 0.6 * nz(suck) + 0.5 * clack + 0.2 * grit


@sound('ult_ki_lance', 'shot', -8.5, 0.92, room='hall', ref=KI_REF + ', 하데스 레일(크게 한 방), 공간이 찢어지는 균열음(낮은 굉음 + 고역 지직)',
       note='쌍권총 궁극기 기탄포(H6 다시 설계): 두 총구 폭발 + 일자 빛줄기 + 빛줄기 위아래로 공간이 찢어졌다(0.035초) 닫힘(0.26초), 느려짐 0.28초')
def ult_ki_lance(rng, v):
    """H6: 마지막 발사 = 총구 폭발 + 공간이 찢어지는 소리.
    1 총구 폭발: 큰 한 발 둘(4ms 엇갈림) + 폭발 쿵(65->26Hz).
    2 낮게 찢어지는 굉음: 30~150Hz 갈색 잡음을 거칠게(14~31Hz로 들쭉날쭉) 떨게 해 '그르르륵' + 75->34Hz로 내려앉는 사인. 틈이 벌어진 0.04~0.26초가 가장 크고
      0.27초에 틈이 닫히는 낮은 쿵, 그 뒤 0.9초까지 낮게 울리는 꼬리.
    3 고역 지직: 4~12kHz 딱딱 알갱이가 처음 빽빽하다 드물어지고(찢긴 가장자리의 색 번짐), 6->1.6kHz로 내려 긋는 찢김 쓸기(0.03~0.3초).
    4 기운 음(헤이즈 음 A2·E3, 예전 기탄포 재료)을 작게, 화면을 가르는 쉬익(2->9kHz)을 짧게."""
    sec = 0.92
    t = D.tvec(sec)
    a = _shot(rng, 0, sec, 0.8, 1.3, 0.0)
    b = _shot(rng, 1, sec, 0.7, 1.3, 0.0)
    blast = a + D.place(D.zeros(sec), b, 0.004, 0.9) + boom(rng, sec, 65, 26, 0.3, 0.7)
    # 2 낮게 찢어지는 굉음
    rough = D.lowpass(D.white(sec, rng), 30, 1)                               # 느린 들쭉날쭉 (찢김의 결)
    rough = 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * np.cumsum(14 + 17 * np.abs(nz(rough))) / D.RATE)) * np.abs(np.sin(2 * np.pi * 22 * t))
    roar = D.bandpass(D.brown(sec, rng), 30, 150) * rough
    roar_env = D.env_points(sec, [(0, 0), (0.025, 1.0), (0.24, 0.85), (0.29, 0.45), (0.55, 0.22), (sec, 0)])
    drop = D.sine_f(D.curve(sec, 75, 34, 'exp', 3)) * D.env_points(sec, [(0, 0), (0.03, 1), (0.26, 0.7), (0.6, 0.15), (sec, 0)])
    close = D.place(D.zeros(sec), sub(0.4, 110, 38, 0.07, 2.4), 0.27, 1.0)    # 틈이 닫히는 낮은 쿵
    low = D.saturate(nz(roar) * roar_env * 1.2 + 0.7 * drop, 1.6) + 0.5 * close
    # 3 고역 지직 + 찢김 쓸기
    rate = 3200 * np.exp(-np.maximum(0, t - 0.03) / 0.2) * (t > 0.02) + 220 * (t < 0.7)
    grit = D.highpass(D.crackle(sec, rng, rate, 0.0007, 9000, 0.8), 3800)
    rip = D.sweep_bandpass(D.white(sec, rng), D.curve(sec, 6000, 1600, 'exp', 5), 3.5)
    rip = rip * D.env_points(sec, [(0, 0), (0.03, 1), (0.12, 0.7), (0.3, 0), (sec, 0)]) * (0.6 + 0.4 * rough)
    # 4 기운 음 + 짧은 쉬익
    f = D.curve(sec, HAZE_HZ * 1.5, HAZE_HZ, 'exp', 4)
    tone = (D.sine_f(f) + 0.6 * D.sine_f(f * 1.5) + 0.3 * D.saw_f(f * 0.5, 10)) * D.env_exp(sec, 0.22, 0.004)
    streak = fit(thread(rng, 0.32, 2000, 9000, 0.15, 6), sec)
    return blast + 0.95 * low + 1.5 * nz(grit) + 0.32 * nz(rip) + 0.35 * nz(tone) + 0.25 * streak


@sound('ult_ki_burst', 'impact', -10.0, 0.36, variants=3, room='hall', ref=KI_REF, note='쌍권총 궁극기 연쇄 폭발: 씨앗이 박힌 적이 0.07초 간격으로 하나씩 터짐(첫 폭발은 마무리 소리)')
def ult_ki_burst(rng, v):
    """앞소리 + 기운 폭발(80->32Hz, 중음 파열) + 기운 음이 짧게 퍼짐 + 방울. 0.07초 간격으로 이어져도 앞이 또렷하게."""
    k = VK[v]
    sec = 0.36
    t = crack(rng, sec, 1400, 8000, 0.002, 1800 * k, 0.45)
    x = t + 0.8 * boom(rng, sec, 80 * k, 32, 0.18, 0.6) + 0.35 * fit(ki_hum(rng, 0.2, HAZE_HZ * 2 * k, 0.5, 0.05), sec)
    return x + 0.12 * bubbles(rng, sec, 6, 0.04, 0.2, 800, 2600)


# ======================= 건틀릿 (Y3 찍기, 처형 위, X4 궁극기 v3) =======================
@sound('charge_land_gauntlet', 'impact', -8.0, 0.66, room='hall', ref=FIST_REF + ', 메이플 파이널 디스트로이어(땅을 찍어 기둥이 솟는다)',
       note='건틀릿 점프 차징 착지(Y3 plunge-gauntlet): 주먹을 내리꽂은 자리에서 주황 충격파 기둥이 솟고 바닥이 들림')
def charge_land_gauntlet(rng, v):
    """주먹이 땅에 박히는 쾅(앞소리 + knuckle + 쿵 100->32Hz) + 위로 치솟는 충격파 기둥(넓은 쉬익 200->3.5kHz 오름 + 불길 지직) +
    들리는 바닥(돌 균열 + 조각)."""
    sec = 0.66
    t = crack(rng, sec, 900, 6500, 0.002, 1700, 0.5)
    body = knuckle(rng, sec, 1.0, 0.03)
    pillar = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 200, 3500, 'log'), 1.3) * D.env_points(sec, [(0, 0), (0.02, 1), (0.35, 0.4), (sec, 0)])
    x = 1.2 * t + 0.8 * body + sub(sec, 100, 32, 0.05, 2.8) + 0.7 * boom(rng, sec, 60, 26, 0.3, 0.4)
    x += 0.7 * nz(pillar) + 0.3 * zap(rng, sec, 150, 70, 1000, 0.2, 3000)
    return x + 0.4 * stone_crack(rng, sec, 0.005, 0.8, 12) + 0.3 * debris(rng, sec, 20, 600, 3500, 0.05, 0.3, 0.007)


@sound('ult_gauntlet_pulse_1', 'gauge', -14.0, 0.22, room='hall', ref=FIST_REF + ', 메이플 하이퍼 매그넘 펀치(3단 박동으로 모은다)',
       note='건틀릿 궁극기 모으기 박동 1(0.1초): 주먹 둘레 고리')
def ult_gauntlet_pulse_1(rng, v):
    """낮은 둥(사인 100->50Hz) + 고리가 퍼지는 쉬(띠 잡음) + 헤이즈 음 A3 짧게."""
    return _gpulse(rng, 0)


@sound('ult_gauntlet_pulse_2', 'gauge', -12.5, 0.24, room='hall', ref=FIST_REF + ', 메이플 하이퍼 매그넘 펀치', note='건틀릿 궁극기 모으기 박동 2(0.25초): 고리가 커진다')
def ult_gauntlet_pulse_2(rng, v):
    """1보다 세고 한 음 높게(헤이즈 음 C4) + 지직 조금."""
    return _gpulse(rng, 1)


@sound('ult_gauntlet_pulse_3', 'gauge', -10.5, 0.42, room='hall', ref=FIST_REF + ', 메이플 파이널 디스트로이어(셋째 박동에 발밑이 갈라진다)',
       note='건틀릿 궁극기 모으기 박동 3(0.4초): 가장 큰 고리 + 땅에 있으면 발밑이 갈라짐(그 뒤 0.1초에 돌진)')
def ult_gauntlet_pulse_3(rng, v):
    """가장 센 둥 + 헤이즈 음 E4(5도) + 땅이 갈라지는 빠직 + 돌 조각. 예전 v5는 여기서 차징 가득 참(charge_full)을 빌렸다."""
    x = _gpulse(rng, 2)
    return x + 0.6 * stone_crack(rng, 0.42, 0.005, 0.8, 14) + 0.3 * debris(rng, 0.42, 14, 600, 3500, 0.04, 0.22, 0.007)


def _gpulse(rng, k):
    sec = (0.22, 0.24, 0.42)[k]
    beat = thump(sec, 110 + 15 * k, 48, 0.05 + 0.015 * k, drive=1.6 + 0.5 * k)
    ring = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 900, 3500 + 800 * k, 'log'), 2.5) * D.env_exp(sec, 0.06 + 0.02 * k, 0.002)
    tone = haze_tone(sec, semi(HAZE_HZ, (0, 3, 7)[k]) * 2, rng, 0.4, tau=0.08 + 0.03 * k)
    knock = nz(burst(rng, sec, 300, 1500, 0.012 + 0.004 * k, color='pink'))   # 작은 스피커에서도 박동이 들리게 중음 '톡'
    x = nz(beat) + 0.5 * nz(ring) + 0.3 * tone + (0.45 + 0.1 * k) * knock
    if k:
        x += 0.2 * k * zap(rng, sec, 170, 80, 600, 0.05)
    return x


def _combo(rng, n):
    """연쇄 수 n(2~5)의 알림음: 헤이즈 음계를 n에 따라 오르는 밝은 FM 벨 + 작은 쇳소리 (추돌 소리 위에 얹힌다)."""
    sec = 0.30
    f = note(3 + 2 * (n - 2))
    out = bell(sec, f, 0.12, 3.0, 1.4, 0.03) + 0.5 * bell(sec, f * 1.5, 0.08, 3.0, 1.0, 0.02)
    return out + 0.25 * fit(tick(0.06, f * 2.0, 0.01, 2.76, 1.2), sec)


@sound('ult_gauntlet_combo_2', 'accent', -17.0, 0.30, ref='메이플(연쇄 수가 오를 때 음이 오른다), 하데스(콤보 수는 귀로도 센다)', note='건틀릿 궁극기 연쇄 추돌 \'2 연쇄\' 글자와 같이')
def ult_gauntlet_combo_2(rng, v):
    """헤이즈 음계 넷째 음 + 5도 위 벨."""
    return _combo(rng, 2)


@sound('ult_gauntlet_combo_3', 'accent', -16.5, 0.30, ref='메이플(연쇄 수가 오를 때 음이 오른다)', note='\'3 연쇄\'')
def ult_gauntlet_combo_3(rng, v):
    """2보다 두 음 높게."""
    return _combo(rng, 3)


@sound('ult_gauntlet_combo_4', 'accent', -16.0, 0.30, ref='메이플(연쇄 수가 오를 때 음이 오른다)', note='\'4 연쇄\'')
def ult_gauntlet_combo_4(rng, v):
    """3보다 두 음 높게."""
    return _combo(rng, 4)


@sound('ult_gauntlet_combo_5', 'accent', -15.5, 0.30, ref='메이플(연쇄 수가 오를 때 음이 오른다)', note='\'5 연쇄\' 이상(그 위는 같은 음)')
def ult_gauntlet_combo_5(rng, v):
    """4보다 두 음 높게, 가장 밝다."""
    return _combo(rng, 5)


@sound('ult_gauntlet_collapse', 'impact', -8.5, 0.70, room='hall', ref='메이플 근원의 기억(여러 번 터지는 마무리), 하데스(벽꽝 + 돌 부스러기)',
       note='건틀릿 궁극기 마무리 벽 붕괴: 벽을 따라 세로 균열 빛 + 아래에서 위로 폭발 셋(0.06초 간격) (ult_final_gauntlet 위에 겹친다)')
def ult_gauntlet_collapse(rng, v):
    """세로로 갈라지는 빠직(돌 파열) -> 폭발 셋(0·0.06·0.12초, 음이 위로: 위쪽 벽이 터진다) -> 무너지는 돌 조각 후드득 0.45초."""
    sec = 0.70
    out = stone_crack(rng, sec, 0.0, 0.9, 16)
    for i in range(3):
        D.place(out, boom(rng, 0.5, 70 + 18 * i, 30 + 6 * i, 0.2, 0.5) + 0.5 * crack(rng, 0.5, 900, 6000, 0.002, 1500 + 300 * i, 0.4),
                0.06 * i, 0.8)
    return out + 0.55 * debris(rng, sec, 40, 400, 3200, 0.1, 0.5, 0.009)


# ======================= 사슬 궁극기 '사슬 감옥' (X2·Y2·G1) =======================
@sound('ult_chain_unbind', 'chain', -13.0, 0.26, room='hall', ref=CHAIN_REF + ' (5차 퓨리: 양손으로 사슬을 풀어 낸다)',
       note='사슬 궁극기 해방 0.2초: 두 손에서 빛나는 사슬이 풀려 몸 곁에서 반대로 돈다(그 끝에 첫 방출 ult_chain_release)')
def ult_chain_unbind(rng, v):
    """양손에서 풀리는 짤랑 둘(좌우 엇갈림) + 몸 곁을 도는 휙휙(coil 두 바퀴, 음이 위로) + 빛나는 사슬의 가는 헤이즈 음(오름)."""
    sec = 0.26
    out = 0.7 * coil(rng, sec, 2.0, 500, 2000, 16)
    out += 0.5 * nz(rattle(rng, sec, 10, 1.05, 0.01, spread=0.15, decay=1.5))
    glow = haze_tone(sec, HAZE_HZ * 4, rng, 0.5, rise=0.5) * D.env_points(sec, [(0, 0), (0.2, 1), (sec, 0.3)])
    return out + 0.3 * glow


@sound('ult_chain_gather', 'boss', -9.0, 0.56, room='hall', ref=CHAIN_REF + ', 메이플 5차(모은 것이 몸에 닿는 순간 한 번 더 번진다)',
       note='사슬 궁극기 둘째 블러: 땅을 따라 감겨 온 사슬이 다 몸에 닿고 끌려온 적들이 번지는 순간(G1, 그 뒤 0.18초에 조임)')
def ult_chain_gather(rng, v):
    """사슬 여럿이 한꺼번에 몸에 붙는 철컹 몰림(쇠 울림 둘 + 고리 몰림 15ms) + 번지는 블러 '후웅'(거꾸로 커지는 바람) +
    공간 굴절의 낮은 떨림 + 헤이즈 음(조임으로 이어진다)."""
    sec = 0.56
    out = crack(rng, sec, 1200, 8000, 0.002, 1900, 0.5)
    out += 0.8 * nz(pipe_ring(rng, sec, 1.3, 0.14, 1.0)) + 0.5 * nz(pipe_ring(rng, sec, 1.7, 0.08, 1.0))
    out += 0.7 * nz(rattle(rng, sec, 24, 1.0, 0.011, spread=0.03, decay=0.5)) + sub(sec, 110, 40, 0.05, 2.4)
    blur = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 3500, 500, 'log'), 1.5) * D.env_points(sec, [(0, 0.2), (0.06, 1), (0.3, 0.3), (sec, 0)])
    t = D.tvec(sec)
    warp = D.sine_f(60 * (1 + 0.2 * np.sin(2 * np.pi * 6 * t))) * D.env_points(sec, [(0, 0), (0.03, 1), (0.35, 0.3), (sec, 0)])
    return out + 0.5 * nz(blur) + 0.3 * warp + 0.25 * haze_tone(sec, HAZE_HZ * 2, rng, 0.5, tau=0.2)
