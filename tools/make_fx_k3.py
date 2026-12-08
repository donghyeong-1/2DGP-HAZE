"""K3 (2026-12-09): 철파이프 궁극기 마무리와 건틀릿 궁극기 '천 개의 주먹'의 이펙트. code-drawn, 자체 제작 (이미지 모델 없음).

사용자: "파이프, 건틀릿 지금 대쉬 처형이랑 비슷한 느낌이거나 너무 단조로움. 메이플 스토리 하이퍼나 5차 스킬보고 반영해서 제작하자."
만드는 법·기준은 .claude/skills/haze-fx/SKILL.md (선과 빛, 단계가 있는 연출, 점무늬 금지, RAMPS 색만, 모아 보기를 세 번 이상).
fxkit으로 색 시트와 빛 시트를 굽는다. 게임은 src/weapon.py의 PipeUlt·FistsUlt·CutMarks·GiantPipe·FloorCrack이 부른다.
궁극기의 가로 빛줄기(대시 3타와 같은 말투)를 피해 세로·원·바닥을 쓴다.

  python tools/make_fx_k3.py --look k3-fist        # 모아 보기만 (shots/fx/<이름>.png, 게임 파일은 그대로)
  python tools/make_fx_k3.py                       # 모두 assets/effects·assets/light에 굽는다

  철파이프 (하늘색 awake)
  k3-cut-mark      베인 자국 6각도: 흰 섬광으로 그어짐 -> 파란 빛 자국으로 남아 일렁임 (게임이 앞 절반/뒤 절반을 골라 쓴다)
  k3-cut-burst     쌓인 자국이 한꺼번에 터짐: 엇갈린 흰 베기 넷이 벌어지며 -> 하늘색 불덩이 -> 파편
  k3-pipe-giant    거대한 헤이즈 파이프: 손 위로 세로로 맺힘 -> 쳐든 채 빛남 -> 앞 아래로 내려찍음(호 자취) -> 찍힌 뒤 흩어짐
  k3-pipe-slam     내려찍은 자리: 납작한 흰 덩이 -> 위로 솟는 하늘색 가시·불덩이 -> 낮게 깔리는 먼지와 돌 조각
  k3-pillar        헤이즈 기둥 3높이: 바닥에서 흰 줄이 쏘아 오름 -> 굵은 기둥(위로 흐르는 결) -> 아래부터 가늘어지며 알갱이로
  건틀릿 (주황 ember)
  k3-fist          헤이즈 주먹 8방향(나아가는 쪽): 마디가 앞인 단순한 주먹 덩이 + 뒤로 가늘어지는 기운 꼬리
  k3-fist-hit      주먹이 꽂힌 자리 8방향: 흰 덩이 -> 나아가는 쪽으로 퍼지는 짧은 가시와 반 고리 -> 불티
  k3-fist-arms     팔 잔상(반복): 앞으로 내지른 주먹 셋이 높이를 달리해 뻗었다 들어간다
  k3-giant-fist    하늘에서 떨어지는 거대한 주먹(반복, 마디가 아래) + 위로 끌리는 기운
  k3-giant-impact  거대한 주먹이 닿은 자리: 넓은 흰 덩이 -> 주황 돔 -> 파편·먼지
  k3-ground-wave   바닥을 달리는 충격파 앞머리(반복, 오른쪽으로): 뒤로 기운 불 벽 + 바닥에 끌리는 불티
  둘 다
  k3-crack         바닥 균열 (두 겹 시트, 게임이 색을 입힌다) 2폭: 쩍 갈라짐 -> 빛나는 틈 -> 식어 끊어짐
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fxkit as fx  # noqa: E402
import make_fx2  # noqa: E402
from fxkit import (CHUNK, EMBER, FLAME, GRAY, MOTE, PUFF, RAMPS, SHARD, SPARK, STREAK, WHITE, Lights, Particles, Rng,  # noqa: E402
                   out_cubic, out_expo)

np = fx.np
TAU = math.tau
SKY = RAMPS['awake']                      # 철파이프 궁극기 (ULT_COLORS pipe 하늘색, ULT_DEEP 진한 파랑)
EMB = RAMPS['ember']                      # 건틀릿 궁극기 (ULT_COLORS gauntlet 주황)
DUST = RAMPS['dust']
ROCK = [(28, 32, 42), (50, 56, 70), (78, 86, 102), (108, 116, 134), (146, 156, 174)]
WHITE_SKY = [WHITE] * 4 + [(220, 248, 255), (160, 228, 255), (92, 196, 245), (24, 140, 210), (10, 70, 110)]
WHITE_EMB = [WHITE] * 4 + [(255, 236, 200), (255, 210, 150), (255, 160, 80), (220, 96, 30), (120, 44, 12)]


def _fi(t, fps):
    return int(round(t * fps))


# =====================================================================================================
# 철파이프
# =====================================================================================================
CUT_ANGLES = (-58, -26, 14, 44, 78, -82)          # 베인 자국 각도 (그림 좌표, 도). 겹쳐도 엇갈려 보이게


def cut_mark_create(o):
    """베인 자국 하나 (10장): 0~4 흰 섬광으로 그어짐(굵게 -> 가늘게, 끝에 불티) / 5~9 파란 빛 자국으로 남아 일렁임(심이 끊겼다 이어짐).
    게임(CutMarks)은 그어질 때 앞 절반, 남아 있을 때 뒤 절반을 시간으로 골라 쓴다."""
    a = math.radians(CUT_ANGLES[o['variant']])
    c, s = math.cos(a), math.sin(a)
    L = 30
    rng = Rng(o['seed'] + o['variant'])
    ps = Particles(rng, SKY)
    for side in (-1, 1):
        ps.burst(SPARK, side * c * L, side * s * L, 3, (120, 260), (0.08, 0.16), spread=0.9, aim=math.atan2(side * s, side * c))
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)

        def draw(self, p):
            i = _fi(t[0], 30)
            if i <= 4:
                w = (7.0, 5.0, 4.0, 3.4, 3.0)[i]
                ln = L * (0.7 + 0.3 * min(1.0, i / 2))
                body = WHITE if i == 0 else SKY[2] if i < 3 else SKY[1]
                for side in (-1, 1):
                    p.needle(0, 0, side * c * ln, side * s * ln, SKY[0], w + 2.0)
                for side in (-1, 1):
                    p.needle(0, 0, side * c * ln, side * s * ln, body, w, tip=WHITE if i < 3 else SKY[2])
                if i >= 1:
                    for side in (-1, 1):
                        p.needle(0, 0, side * c * ln * 0.8, side * s * ln * 0.8, WHITE, max(1.0, w - 3.0))
                p.glow(0, 0, 26, SKY[2], 120 - i * 14)
                p.glow_line(-c * ln, -s * ln, c * ln, s * ln, 8, SKY[3], 70 - i * 6)
                ps.draw(p)
            else:
                k = i - 5
                ln = L * 0.92
                for side in (-1, 1):
                    p.needle(0, 0, side * c * ln, side * s * ln, SKY[0], 5.0)
                for side in (-1, 1):
                    p.needle(0, 0, side * c * ln, side * s * ln, SKY[2], 3.0, tip=SKY[3])
                gap = (k * 7) % 5                                       # 흰 심이 군데군데 끊겼다 이어진다 (일렁임)
                for j in range(-4, 4):
                    if (j + gap) % 5 == 0:
                        continue
                    u0, u1 = j / 4.0 * ln * 0.7, (j + 1) / 4.0 * ln * 0.7
                    p.line(c * u0, s * u0, c * u1, s * u1, WHITE, 1.0)
                p.glow_line(-c * ln, -s * ln, c * ln, s * ln, 7, SKY[2], 36 + 10 * math.sin(k * 1.7))
    return F()


def cut_burst_create(o):
    """쌓인 자국이 한꺼번에 터진다: 흰 섬광 -> 엇갈린 흰 베기 넷이 바깥으로 벌어지며 하늘색으로 식는다 -> 하늘색 불덩이 몸통
    -> 파편과 불티가 흩어지며 사라진다."""
    rng = Rng(o['seed'])
    ps = Particles(rng, SKY)
    lights = Lights()
    lights.add(0, 0, 60, SKY[2], 140, 0.3)
    lights.add(0, 0, 24, WHITE, 180, 0.12)
    ps.burst(FLAME, 0, 0, 22, (60, 260), (0.12, 0.3), size=(3.0, 6.5), ramp=WHITE_SKY)
    ps.burst(FLAME, 0, 0, 30, (120, 320), (0.2, 0.4), size=(2.0, 4.0))
    ps.burst(SPARK, 0, 0, 22, (260, 640), (0.2, 0.42))
    ps.burst(SHARD, 0, 0, 10, (160, 380), (0.3, 0.5), size=(1.0, 2.0))
    cuts = [math.radians(a + rng.range(-8, 8)) for a in (-50, -14, 30, 70)]
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            u = t[0] + 0.02
            if u < 0.07:
                p.blob(0, 0, 14, WHITE, seed=0.3, rough=0.22)
            ps.draw(p)
            if u < 0.3:
                v = u / 0.3
                for k, a in enumerate(cuts):
                    c, s = math.cos(a), math.sin(a)
                    off = 10 * out_expo(v) * (1 if k % 2 else -1)      # 베기들이 서로 벌어진다
                    ox, oy = -s * off, c * off
                    ln = 40 + 26 * out_expo(v)
                    col = WHITE if v < 0.3 else SKY[3] if v < 0.6 else SKY[2]
                    w = 4.0 * (1 - v) + 1.0
                    for side in (-1, 1):
                        p.needle(ox, oy, ox + side * c * ln, oy + side * s * ln, col, w, tip=WHITE if v < 0.5 else None)
            lights.draw(p)
    return F()


GIANT_L = 280                       # 거대한 파이프 길이 (논리 px, 화면 560px. PipeUlt: config.PIPE_ULT_GIANT)
GIANT_W = 17                        # 반굵기 (논리 px)
GIANT_END = 31.0                    # 마지막 각도 (수평 아래로, 도. PipeUlt.SWING_END)
GIANT_START = 96.0                  # 쳐든 각도 (수평 위로, 도: 살짝 뒤로)
GIANT_N = 20


def _pipe_rod(p, ang_deg, length, grow=1.0, a=1.0, hot=False, seed=0.0):
    """손(0,0)에서 ang_deg(위로 +, 앞이 0) 방향으로 뻗은 헤이즈 파이프 한 자루. grow는 손에서부터 맺힌 비율.
    단면: 어두운 테 -> 진한 하늘색 몸 -> 밝은 줄 -> 흰 심. 길이의 2/3와 끝에 이음쇠(고리)가 있어 파이프로 읽힌다.
    가장자리는 기운이 일렁이며 들쭉날쭉하다."""
    a_ = math.radians(ang_deg)
    dx, dy = math.cos(a_), -math.sin(a_)                       # 그림 좌표 (y 아래)
    nx, ny = -dy, dx
    Lg = length * grow
    R = GIANT_W + 6

    def fn(X, Y):
        u = X * dx + Y * dy
        v = X * nx + Y * ny
        inside = (u >= 0) & (u <= Lg)
        wob = 1.4 * np.sin(u * 0.08 + seed * 5.0) + 0.8 * np.sin(u * 0.19 + seed * 9.0)
        half = GIANT_W + wob * (u > 8)
        joint = (np.abs(u - length * 0.66) < 5) | (np.abs(u - (Lg - 4)) < 5)   # 이음쇠: 조금 더 굵다
        half = np.where(joint, half + 3, half)
        tip = np.clip((Lg - u) / 14.0, 0, 1)                    # 끝이 둥글게 좁아진다 (맺히는 중이면 기운의 머리)
        half = half * np.where(u > Lg - 14, 0.55 + 0.45 * tip, 1.0)
        av = np.abs(v)
        idx = np.full(X.shape, -1)
        idx = np.where(inside & (av <= half), 0, idx)
        idx = np.where(inside & (av <= half - 2.5), 1, idx)
        idx = np.where(inside & (av <= half - 5) & (v < 2), 2, idx)
        idx = np.where(inside & (v > -half * 0.55) & (v < -half * 0.15), 3, idx)          # 한쪽으로 치우친 밝은 줄 (둥근 쇠)
        idx = np.where(inside & joint & (av <= half), np.maximum(idx, 2), idx)
        idx = np.where(inside & (np.abs(v + half * 0.35) < 1.0) & (u > 10) & (u < Lg - 10), 4, idx)   # 흰 심
        if hot:                                                     # 달아오름: 심과 밝은 줄이 넓어진다 (통째로 희면 막대로 보인다)
            idx = np.where(inside & (av <= half * 0.45), 4, idx)
            idx = np.where(inside & (av > half * 0.45) & (av <= half - 2.5), np.maximum(idx, 3), idx)
        return idx
    ext = length + R
    p.shade(-R - 4, -ext - 4, ext + 4, ext + 4, fn, SKY, a)
    p.glow_line(0, 0, dx * Lg, dy * Lg, 22, SKY[2], 46 if not hot else 120)
    return dx, dy


def pipe_giant_create(o):
    """거대한 헤이즈 파이프 (GIANT_N장, 게임이 t로 고른다):
      0~8  맺힘: 둘레의 기운(줄기)이 손 위로 빨려들며 파이프가 손에서 위로 자란다 (세로, 살짝 뒤로)
      9~11 쳐든 채 빛남: 다 맺힌 파이프의 심이 밝아진다
      12~17 내려찍기: 앞 아래로 휘두른다. 지나간 자리에 호 자취(진한 하늘색 면, 바깥 테 밝게)
      18~19 찍힌 뒤: 하얗게 번쩍 -> 헤이즈로 부서지며 흩어진다."""
    rng = Rng(o['seed'])
    ps = Particles(rng, SKY)
    for _ in range(90):                                          # 맺힘: 기운이 파이프 자리로 빨려든다
        u = rng.range(0.1, 1.0) * GIANT_L
        a_ = math.radians(GIANT_START)
        tx, ty = math.cos(a_) * u, -math.sin(a_) * u
        ang = rng.range(0, TAU)
        d = rng.range(40, 110)
        delay = rng.range(0.0, 0.18)
        life = 0.28 - delay * 0.6
        v0 = d / life * 0.36
        ps.spawn(STREAK if rng.chance(0.75) else MOTE, tx + math.cos(ang) * d, ty + math.sin(ang) * d,
                 -math.cos(ang) * v0, -math.sin(ang) * v0, life, rng.range(1.2, 2.6), delay)
    dust = Particles(rng, SKY)
    t = [0.0]
    state = {'spawned': False}

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            dust.update(dt)

        def draw(self, p):
            i = _fi(t[0], 30)
            if i <= 8:
                g = out_cubic(min(1.0, (i + 1) / 9))
                ps.draw(p)
                _pipe_rod(p, GIANT_START, GIANT_L, grow=max(0.08, g), seed=i * 0.3)
                p.glow(0, 0, 30, WHITE, 90)
            elif i <= 11:
                _pipe_rod(p, GIANT_START, GIANT_L, seed=i * 0.3, hot=(i == 11))
                p.glow(0, 0, 30, WHITE, 120)
            elif i <= 17:
                k = (i - 11) / 6.0
                ang = GIANT_START + (-GIANT_END - GIANT_START) * (k ** 1.6)
                prev = GIANT_START + (-GIANT_END - GIANT_START) * (max(0.0, k - 0.5) ** 1.6)
                r1 = GIANT_L + 8                                     # 호 자취: 초승달 (파이프 쪽이 두껍고 꼬리로 갈수록 바깥 테만 남는다)
                lo, hi = math.radians(ang), math.radians(prev)

                def fn(X, Y, lo=lo, hi=hi, k=k):
                    d = np.hypot(X, Y)
                    th = np.arctan2(-Y, X)
                    span = np.clip((th - lo) / max(1e-3, hi - lo), 0, 1)     # 0 = 파이프 쪽, 1 = 꼬리
                    thick = GIANT_L * 0.3 * (1 - span) ** 0.8 + 2
                    rag = 6 * np.sin(d * 0.09 + th * 7) * span                  # 안쪽 가장자리가 꼬리 쪽에서 찢어진다
                    inside = (th >= lo) & (th <= hi) & (d <= r1) & (d >= r1 - thick + rag)
                    depth = (r1 - d) / np.maximum(1.0, thick)                   # 0 = 바깥 테, 1 = 안쪽
                    idx = np.where(inside, 1, -1)
                    idx = np.where(inside & (depth < 0.55) & (span < 0.7), 2, idx)
                    idx = np.where(inside & (depth < 0.22), 3, idx)
                    idx = np.where(inside & (r1 - d < 2.5) & (span < 0.55), 4, idx)
                    idx = np.where(inside & (depth > 0.8) & (span > 0.3), 0, idx)
                    return idx
                p.shade(-GIANT_L - 8, -GIANT_L - 8, GIANT_L + 8, GIANT_L + 8, fn, SKY)
                p.glow(math.cos((lo + hi) / 2) * GIANT_L * 0.7, -math.sin((lo + hi) / 2) * GIANT_L * 0.7, 70, SKY[2], 60)
                _pipe_rod(p, ang, GIANT_L, seed=i * 0.3, hot=(i == 17))
            else:
                a_ = math.radians(-GIANT_END)
                dx, dy = math.cos(a_), -math.sin(a_)
                if not state['spawned']:
                    state['spawned'] = True
                    for j in range(70):
                        u = rng.range(0.05, 1.0) * GIANT_L
                        dust.spawn(FLAME if rng.chance(0.5) else MOTE, dx * u + rng.range(-8, 8), dy * u + rng.range(-8, 8),
                                   rng.range(-60, 60), rng.range(-160, -20), rng.range(0.2, 0.4), rng.range(1.5, 3.5),
                                   ramp=WHITE_SKY if j % 4 == 0 else None)
                if i == 18:
                    _pipe_rod(p, -GIANT_END, GIANT_L, hot=True)
                dust.draw(p)
    return F()


def pipe_slam_create(o):
    """내려찍은 자리 (바닥 위가 위쪽): 납작하고 넓은 흰 덩이 -> 위로 솟는 하늘색 가시 다섯(가운데가 가장 높다)과 불덩이 혀
    -> 낮게 깔리며 좌우로 굴러 나가는 먼지 + 튀는 돌 조각 -> 가시가 위에서부터 식으며 끊어진다."""
    rng = Rng(o['seed'])
    ps = Particles(rng, SKY, ground=0)
    dust = Particles(rng, DUST, ground=0)
    lights = Lights()
    lights.add(0, -30, 110, SKY[2], 150, 0.42)
    lights.add(0, -10, 40, WHITE, 190, 0.14)
    ps.burst(FLAME, 0, -6, 26, (80, 300), (0.1, 0.22), spread=2.8, aim=-math.pi / 2, size=(4.0, 8.0), ramp=WHITE_SKY)
    for k in range(70):                                         # 위로 솟는 불덩이 혀 (가운데가 높다)
        x0 = rng.range(-50, 50)
        sp = (1.0 - abs(x0) / 60.0) * rng.range(500, 1100)
        ps.spawn(FLAME, x0, -4, x0 * 1.2, -sp, rng.range(0.2, 0.38), rng.range(2.4, 5.0), rng.range(0.0, 0.06))
    ps.burst(SPARK, 0, -6, 26, (300, 820), (0.22, 0.5), spread=2.2, aim=-math.pi / 2)
    for side in (-1, 1):
        for k in range(10):
            d = rng.range(10, 120)
            ps.spawn(CHUNK, side * d, -2, side * rng.range(40, 200), -rng.range(220, 520), rng.range(0.4, 0.6), rng.range(1.6, 2.8),
                     rng.range(0.0, 0.08), ramp=ROCK)
        for k in range(5):
            dust.spawn(PUFF, side * rng.range(8, 50), -4, side * rng.range(120, 320), -rng.range(10, 50), rng.range(0.3, 0.46),
                       rng.range(0.9, 1.4), rng.range(0.02, 0.1))
    spikes = [(-44, 0.55), (-22, 0.8), (0, 1.0), (22, 0.82), (46, 0.5)]
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            dust.update(dt)
            lights.update(dt)

        def draw(self, p):
            u = t[0] + 0.02
            dust.draw(p)
            if u < 0.08:
                p.blob(0, -8, 24, WHITE, seed=0.7, rough=0.1)
                for side in (-1, 1):
                    p.needle(side * 14, -3, side * 110, -2, WHITE, 6.0)
            if u < 0.34:
                v = u / 0.34
                for x0, h in spikes:
                    top = 190 * h * out_expo(min(1.0, u / 0.1))
                    cut = top * max(0.0, (v - 0.4) / 0.6)              # 위에서부터 식어 끊어진다
                    col = WHITE if u < 0.1 else SKY[3] if v < 0.5 else SKY[2]
                    w = (11 if x0 == 0 else 7) * (1 - v * 0.6)
                    p.needle(x0, -2, x0 * 1.1, -top + cut * 0.2, SKY[0], w + 2)
                    p.needle(x0, -2, x0 * 1.1, -top + cut * 0.2, col, w, tip=WHITE)
                    p.glow(x0, -top * 0.5, 26, SKY[2], 60 * (1 - v))
            ps.draw(p)
            lights.draw(p)
    return F()


PILLAR_H = (190, 160, 128)


def pillar_create(o):
    """헤이즈 기둥 (바닥 = 기준점, 위로 솟는다). 15장:
      0   바닥에서 흰 줄이 쏘아 오르고 발밑이 하얗게 번쩍
      1~3 굵은 기둥이 차오른다: 어두운 테 -> 진한 하늘색 몸 -> 밝은 결 -> 흰 심, 꼭대기는 불꽃처럼 갈라진 머리
      4~9 유지: 위로 흐르는 밝은 결(줄무늬가 위로 움직인다), 가장자리가 일렁인다, 꼭대기에서 알갱이가 솟는다
      10~14 사라짐: 아래부터 가늘어지며 위로 빠져나가고, 조각으로 부서진다."""
    H = PILLAR_H[o['variant']]
    W = 15 - o['variant'] * 2
    rng = Rng(o['seed'] + o['variant'] * 7)
    ps = Particles(rng, SKY)
    ps.burst(MOTE, 0, -H, 10, (40, 140), (0.2, 0.4), spread=1.4, aim=-math.pi / 2, delay=(0.1, 0.3))
    ps.burst(SPARK, 0, -4, 8, (160, 400), (0.12, 0.26), spread=2.4, aim=-math.pi / 2)
    ps.burst(EMBER, 0, -H * 0.8, 10, (30, 90), (0.25, 0.4), delay=(0.15, 0.35))
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)

        def draw(self, p):
            i = _fi(t[0], 30)
            if i == 0:
                p.needle(0, 0, 0, -H * 0.9, WHITE, 6.0)
                p.blob(0, -3, 10, WHITE, seed=0.5, rough=0.2)
                p.glow(0, -H * 0.4, 40, SKY[2], 110)
                ps.draw(p)
                return
            grow = min(1.0, i / 3.0)
            top = H * out_cubic(grow)
            bottom = 0.0
            w = W
            fade = 0.0
            if i >= 10:
                fade = (i - 9) / 5.0
                bottom = top * fade * 0.9                               # 아래부터 빠져나간다
                w = W * (1 - fade * 0.65)
            ph = i * 0.9

            def fn(X, Y, top=top, bottom=bottom, w=w, ph=ph):
                h = -Y
                head = np.clip((h - (top - 30)) / 30.0, 0, 1)                       # 꼭대기 30px는 불꽃 끝처럼 좁아진다
                sway = 2.5 * head * np.sin(h * 0.25 + ph * 2)
                Xs = X - sway
                wob = 1.4 * np.sin(h * 0.09 + ph) + 0.8 * np.sin(h * 0.23 - ph * 1.7)
                half = (w + wob) * (1 - head ** 1.6)
                inside = (h >= bottom) & (h <= top) & (np.abs(Xs) <= half)
                av = np.abs(Xs)
                idx = np.where(inside, 0, -1)
                idx = np.where(inside & (av <= half - 2), 1, idx)
                idx = np.where(inside & (av <= half * 0.55), 2, idx)
                strand = (np.sin(Xs * 1.1 + np.sin(h * 0.045 - ph * 1.3) * 2.2) > 0.82) & (np.sin(h * 0.075 - ph * 2.4) > -0.25)
                idx = np.where(inside & strand & (av <= half - 2.5), 3, idx)      # 위로 흐르는 가는 결
                idx = np.where(inside & (av <= 1.2) & (fade < 0.5) & (head < 0.8), 4, idx)
                return idx
            p.shade(-W - 8, -H - 10, W + 8, 2, fn, SKY, a=1.0 if fade < 0.6 else 1.0 - (fade - 0.6) * 2.2)
            for f_ in (0.25, 0.55, 0.85):
                p.glow(0, -top * f_, W * 2.6, SKY[2], 46 * (1 - fade))
            if i <= 3:
                p.glow(0, -2, 18, WHITE, 120)
            ps.draw(p)
    return F()


# =====================================================================================================
# 건틀릿 '천 개의 주먹'
# =====================================================================================================
def _erode(m, k):
    """마스크를 k칸 깎는다 (네 방향). 테두리·안쪽 단계를 나누는 데 쓴다."""
    for _ in range(k):
        m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    return m


def _fist_idx(U, V, L=1.0, core=True):
    """나아가는 쪽이 +U인 주먹 (U, V는 칸마다의 좌표, V < 0 쪽이 빛을 받는다). 색 띠 번호를 돌려준다:
    0 어두운 테, 1 그늘, 2 몸, 3 빛 받은 마디·손가락 등, 4 흰 심(마디 끝).
    모양: 둥근 네모 덩이 + 앞의 손가락 넷(둥근 마디가 물결진다) + 아래쪽을 감싸는 엄지 + 뒤의 손목(소매 줄)."""
    body = (np.abs((U + 1.0 * L) / (9.0 * L))) ** 4 + (np.abs(V / (10.5 * L))) ** 4 <= 1
    fingers = [((U - 6.0 * L) / (4.4 * L)) ** 2 + ((V - v0 * L) / (2.9 * L)) ** 2 <= 1 for v0 in (-7.5, -2.5, 2.5, 7.5)]
    fing = fingers[0] | fingers[1] | fingers[2] | fingers[3]
    thumb = ((U - 2.0 * L) / (5.8 * L)) ** 2 + ((V - 9.0 * L) / (3.3 * L)) ** 2 <= 1
    wrist = (U < -6 * L) & (U > -15 * L) & (np.abs(V) <= 6.5 * L)
    m = body | fing | thumb | wrist
    ko = max(1, int(round(L * 0.22)))
    inner = _erode(m, ko)
    deep = _erode(m, ko + max(1, int(round(L * 0.55))))
    idx = np.full(U.shape, -1)
    idx = np.where(m, 0, idx)
    idx = np.where(inner, 1, idx)
    idx = np.where(deep, 2, idx)
    idx = np.where(deep & (V < -2.5 * L) & (U > -6 * L), 3, idx)                    # 빛 받는 쪽 등
    gw = max(0.55, 0.3 * L)
    for k, v0 in enumerate((-7.5, -2.5, 2.5, 7.5)):                                 # 손가락마다 빛 줄 (원통으로 읽힌다)
        idx = np.where(inner & fingers[k] & (np.abs(V - (v0 - 1.1) * L) < gw) & (U > 3 * L), 3, idx)
    for v0 in (-5.0, 0.0, 5.0):                                                      # 손가락 사이 홈
        idx = np.where(inner & (np.abs(V - v0 * L) < gw) & (U > 2.5 * L), 0, idx)
    edge_t = thumb & ~_erode(thumb, ko) & inner & ~wrist                             # 엄지 윤곽 (손가락과 나뉘게)
    idx = np.where(edge_t & (U > -4 * L), 0, idx)
    idx = np.where(inner & (np.abs(U + 7.0 * L) < max(0.55, 0.35 * L)) & (np.abs(V) < 6.5 * L), 0, idx)   # 소매 줄
    if core:
        idx = np.where(inner & fing & (U > 8.6 * L), 4, idx)                        # 마디 끝이 하얗게 달아오른다
    return idx


def _rot(o_variant):
    a = math.radians(o_variant * 45.0)
    return math.cos(a), -math.sin(a)                                 # 그림 좌표의 나아가는 방향 (y 아래)


def _fist_trail(p, dx, dy, back, length, w, k=1.0):
    """주먹 뒤로 끌리는 기운: 가는 줄 셋 (가운데가 길다) + 옅은 빛."""
    nx, ny = -dy, dx
    for off, ln, col in ((-5, 0.6, EMB[1]), (0, 1.0, EMB[2]), (5, 0.7, EMB[1])):
        x0, y0 = -dx * back + nx * off * 0.8, -dy * back + ny * off * 0.8
        p.needle(x0, y0, x0 - dx * length * ln * k, y0 - dy * length * ln * k, col, w)
    p.glow_line(-dx * back, -dy * back, -dx * (back + length * k), -dy * (back + length * k), 9, EMB[1], 40)


def fist_create(o):
    """헤이즈 주먹 (나아가는 방향 줄 8개, 3장: 날아오는 동안 게임이 t로 고른다). 0장은 작게 맺히고, 1~2장은 꽉 찬 주먹 + 꼬리가 길어진다.
    실루엣이 단순해야 수십 개가 떠도 뭉개지지 않는다: 둥근 덩이 + 손가락 넷 + 엄지 + 손목, 뒤로 가는 줄 셋."""
    dx, dy = _rot(o['variant'])
    nx, ny = -dy, dx
    if dx < -0.1:                                                     # 왼쪽으로 가는 주먹은 위아래를 뒤집어 엄지가 늘 아래에 오게
        nx, ny = dy, -dx
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt

        def draw(self, p):
            i = _fi(t[0], 30)
            L = (1.05, 1.3, 1.3)[min(2, i)]
            _fist_trail(p, dx, dy, 13 * L, 26, 3.6, k=(0.6, 1.0, 1.25)[min(2, i)])

            def fn(X, Y):
                return _fist_idx(X * dx + Y * dy, X * nx + Y * ny, L, core=i >= 1)
            p.shade(-46, -46, 46, 46, fn, EMB)
            p.glow(dx * 3, dy * 3, 30, EMB[2], 60 + 30 * i)
            p.glow(dx * 9, dy * 9, 10, WHITE, 50 * i)
    return F()


def fist_hit_create(o):
    """주먹이 꽂힌 자리 (나아가는 방향 줄 8개, 6장 0.2초): 흰 덩이 -> 나아가는 쪽으로 펼쳐지는 짧은 가시 다섯과 반 고리 -> 불티."""
    dx, dy = _rot(o['variant'])
    aim = math.atan2(dy, dx)
    rng = Rng(o['seed'] + o['variant'] * 3)
    ps = Particles(rng, EMB)
    ps.burst(SPARK, 0, 0, 9, (220, 520), (0.1, 0.2), spread=1.6, aim=aim)
    ps.burst(FLAME, 0, 0, 8, (40, 180), (0.08, 0.16), spread=2.4, aim=aim, size=(2.0, 4.0), ramp=WHITE_EMB)
    rays = [aim + rng.range(-0.9, 0.9) for _ in range(5)]
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)

        def draw(self, p):
            u = t[0] + 0.015
            v = u / 0.2
            if u < 0.05:
                p.blob(0, 0, 9, WHITE, seed=o['variant'] * 0.3, rough=0.22)
            if v < 0.8:
                for k, a in enumerate(rays):
                    r0 = 8 + 14 * out_expo(v)
                    r1 = r0 + (16 + 10 * (k % 2)) * (1 - v)
                    c, s = math.cos(a), math.sin(a)
                    p.needle(c * r0, s * r0, c * r1, s * r1, WHITE if v < 0.3 else EMB[3], 3.0 * (1 - v) + 0.8)
                if v < 0.55:
                    p.ring(0, 0, 8 + 12 * out_expo(v), 2.0 * (1 - v) + 0.8, WHITE if v < 0.2 else EMB[3], a0=aim - 0.9, a1=aim + 0.9)
            ps.draw(p)
            p.glow(0, 0, 22, EMB[2], 110 * (1 - v))
    return F()



def fist_arms_create(o):
    """팔 잔상 (반복 6장, 오른쪽을 본다, 기준점 = 어깨): 주먹 셋이 높이를 달리해 차례로 뻗었다 들어간다. 뻗은 주먹 뒤로 팔이 빛줄기로 끌린다.
    한 주기에 각 주먹이 한 번씩, 시작 시각이 엇갈린다 (주기 함수만 써서 처음과 끝이 이어진다)."""
    t = [0.0]
    lanes = [(-14, 0.0), (2, 0.34), (16, 0.67)]

    class F:
        def update(self, dt):
            t[0] += dt

        def draw(self, p):
            ph = (_fi(t[0], 30) % 6) / 6.0
            for y0, off in lanes:
                k = (ph + off) % 1.0
                ext = math.sin(k * math.pi)                               # 0 -> 1 -> 0
                if ext < 0.2:
                    continue
                x = 18 + 88 * ext
                p.needle(x - 12, y0, 4, y0, EMB[1], 8.0 * ext)
                p.line(8, y0 - 1, x - 14, y0 - 1, EMB[3], 1.0)
                p.glow_line(6, y0, x, y0, 10, EMB[1], 40 * ext)

                def fn(X, Y, x=x, y0=y0, ext=ext):
                    return _fist_idx(X - x, Y - y0, 0.72, core=ext > 0.75)
                p.shade(x - 18, y0 - 12, x + 12, y0 + 12, fn, EMB)
                p.glow(x + 5, y0, 16, EMB[2], 70 * ext)
    return F()


GIANT_FIST_L = 10.2                 # 거대한 주먹 배율: 폭 약 23*L = 235 논리 px (화면 470px, 화면 폭 1/4)


def giant_fist_create(o):
    """하늘에서 떨어지는 거대한 주먹 (반복 4장, 기준점 = 마디 끝, 마디가 아래). 주먹 위로 손목에서 하늘까지 기운 기둥이 끌린다.
    손가락마다 둥근 빛과 그늘, 등에는 위로 흐르는 밝은 결(헤이즈 기운), 기둥의 결도 위로 흘러 떨어지는 속도가 보인다."""
    t = [0.0]
    L = GIANT_FIST_L
    tip = 10.4 * L
    top_wrist = -tip - 15 * L

    class F:
        def update(self, dt):
            t[0] += dt

        def draw(self, p):
            i = _fi(t[0], 30) % 4
            ph = i / 4.0 * TAU

            def col(X, Y):                                                                # 손목 위 기운 기둥 (위로 좁아지며 일렁인다)
                h = (top_wrist + 4) - Y
                half = 6.8 * L * (1 - np.clip(h / 330.0, 0, 1) * 0.55) + 5 * np.sin(h * 0.045 + ph) + 3 * np.sin(h * 0.11 - ph * 2)
                inside = (h >= 0) & (np.abs(X) <= half)
                idx = np.where(inside, 0, -1)
                idx = np.where(inside & (np.abs(X) <= half - 3), 1, idx)
                flow = (np.sin(X * 0.16 + np.sin(h * 0.02) * 1.5) > 0.55) & (np.sin(h * 0.05 + ph) > -0.3)
                idx = np.where(inside & flow & (np.abs(X) <= half - 6), 2, idx)
                idx = np.where(inside & (np.abs(X + 0.25 * half) < 2.0) & (np.sin(h * 0.07 + ph) > 0), 3, idx)
                return idx
            p.shade(-90, -450, 90, top_wrist + 8, col, EMB)

            def fn(X, Y):
                U, V = Y + tip, X
                idx = _fist_idx(U, V, L, core=True)
                body = idx >= 1
                idx = np.where(body & (idx == 3), 2, idx)                                 # 납작한 빛 면을 지우고 다시 칠한다
                for v0 in (-7.5, -2.5, 2.5, 7.5):
                    hi = ((U - 7.0 * L) / (2.6 * L)) ** 2 + ((V - (v0 - 0.9) * L) / (1.05 * L)) ** 2 <= 1
                    sh = (((U - 6.0 * L) / (4.4 * L)) ** 2 + ((V - v0 * L) / (2.9 * L)) ** 2 <= 1) & (V > (v0 + 1.4) * L) & (U > 3 * L)
                    idx = np.where(body & sh & (idx == 2), 1, idx)
                    idx = np.where(body & hi & (idx >= 1) & (idx < 4), 3, idx)
                back = body & (U < 2.5 * L) & (U > -15 * L)                               # 손등: 왼쪽 위가 밝고 오른쪽이 그늘
                idx = np.where(back & (V < -5.0 * L + 0.18 * (U + 15 * L)) & (idx == 2), 3, idx)
                idx = np.where(back & (V > 6.0 * L) & (idx == 2), 1, idx)
                flow = (np.sin(V * 0.22 + np.sin(U * 0.035 + ph) * 1.8) > 0.92) & (np.sin(U * 0.09 + ph * 2) > 0.1)   # 위로 흐르는 결
                idx = np.where(back & flow & (idx >= 1) & (idx <= 2), 3, idx)
                thumb_hi = ((U - 1.0 * L) / (3.2 * L)) ** 2 + ((V - 8.4 * L) / (1.2 * L)) ** 2 <= 1
                idx = np.where(body & thumb_hi & (idx >= 1), 3, idx)
                return idx
            p.shade(-140, top_wrist - 4, 140, 4, fn, EMB)
            p.glow(0, -tip * 0.6, 150, EMB[2], 70)
            p.glow(0, -10, 70, WHITE, 70)
            p.glow_line(0, -440, 0, top_wrist, 60, EMB[1], 45)
    return F()


def giant_impact_create(o):
    """거대한 주먹이 닿은 자리 (바닥 = 기준점): 넓고 납작한 흰 덩이 -> 주황 불덩이 돔이 부풀고 좌우로 낮게 퍼지는 불 띠
    -> 돌 조각·불티가 튀고 먼지가 굴러 나간다 -> 돔이 식어 내려앉는다."""
    rng = Rng(o['seed'])
    ps = Particles(rng, EMB, ground=0)
    ps.cool_pow = 0.8
    dust = Particles(rng, DUST, ground=0)
    lights = Lights()
    lights.add(0, -50, 150, EMB[2], 160, 0.5)
    lights.add(0, -20, 60, WHITE, 200, 0.16)
    ps.burst(FLAME, 0, -10, 40, (80, 380), (0.12, 0.26), spread=3.0, aim=-math.pi / 2, size=(5.0, 10.0), ramp=WHITE_EMB)
    for _ in range(170):                                             # 돔: 위쪽 반원으로 비슷한 속도
        a = -math.pi / 2 + rng.range(-1.5, 1.5)
        sp = rng.range(420, 760)
        ps.spawn(FLAME, 0, -6, math.cos(a) * sp, math.sin(a) * sp * 0.8, rng.range(0.24, 0.46), rng.range(3.0, 6.5))
    for side in (-1, 1):                                             # 바닥 불 띠
        for _ in range(26):
            ps.spawn(FLAME, side * rng.range(10, 40), -3, side * rng.range(400, 900), -rng.range(0, 40), rng.range(0.18, 0.32),
                     rng.range(1.6, 3.2), rng.range(0.0, 0.05))
        for _ in range(12):
            ps.spawn(CHUNK, side * rng.range(10, 120), -2, side * rng.range(60, 260), -rng.range(260, 620), rng.range(0.45, 0.65),
                     rng.range(1.8, 3.0), rng.range(0.0, 0.08), ramp=ROCK)
        for k in range(6):
            dust.spawn(PUFF, side * rng.range(10, 70), -4, side * rng.range(140, 380), -rng.range(10, 60), rng.range(0.34, 0.5),
                       rng.range(1.0, 1.6), rng.range(0.02, 0.12))
    ps.burst(SPARK, 0, -10, 40, (400, 1000), (0.25, 0.55), spread=2.6, aim=-math.pi / 2)
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            dust.update(dt)
            lights.update(dt)

        def draw(self, p):
            u = t[0] + 0.02
            dust.draw(p)
            if u < 0.09:
                p.blob(0, -12, 34, WHITE, seed=0.9, rough=0.1)
                for side in (-1, 1):
                    p.needle(side * 20, -3, side * 150, -2, WHITE, 8.0)
            ps.draw(p)
            lights.draw(p)
    return F()


def ground_wave_create(o):
    """바닥을 달리는 충격파 앞머리 (반복 4장, 오른쪽으로 달린다, 기준점 = 바닥의 앞머리). 뒤로 기운 불 혀 셋(높이가 다르다)과
    바닥에 끌리는 밝은 띠, 앞쪽으로 튀는 불티. 주기 함수로만 그려 처음과 끝이 이어진다."""
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt

        def draw(self, p):
            ph = (_fi(t[0], 30) % 4) / 4.0
            for k, (x0, h, w) in enumerate(((-6, 96, 16), (-42, 70, 14), (-76, 48, 11), (-104, 28, 8))):
                hh = h * (0.85 + 0.15 * math.sin(TAU * (ph + k * 0.3)))

                def fn(X, Y, x0=x0, hh=hh, w=w, k=k):
                    hgt = -Y
                    q = np.clip(hgt / hh, 0, 1)
                    cx = x0 - hgt * 0.5 - 4 * q * q * np.sin(TAU * ph + k)          # 뒤로 기울고 끝이 말린다
                    half = w * (1 - q) ** 0.75 * (1 + 0.18 * np.sin(hgt * 0.35 + TAU * ph * 2 + k))
                    dxx = np.abs(X - cx)
                    inside = (hgt >= 0) & (hgt <= hh) & (dxx <= half)
                    idx = np.where(inside, 0, -1)
                    idx = np.where(inside & (dxx <= half - 1.6), 1, idx)
                    idx = np.where(inside & (dxx <= half * 0.6) & (q < 0.8), 2, idx)
                    idx = np.where(inside & (dxx <= half * 0.4) & (q < 0.45), 3, idx)
                    idx = np.where(inside & (dxx <= half * 0.3) & (q < 0.15), 4, idx)
                    return idx
                p.shade(-170, -110, 30, 2, fn, EMB)
            p.needle(8, -1, -160, -1, EMB[1], 7.0)
            p.needle(10, -2, -110, -2, EMB[3], 3.4)
            p.needle(12, -2, -50, -2, WHITE, 2.0)
            for j in range(5):
                q = (ph + j / 5.0) % 1.0
                x = 6 + 46 * q
                y = -8 - 40 * q * (1 - q) * 2
                p.line(x - 5, y + 2, x, y, EMB[3] if q < 0.6 else EMB[2], 1.5)
            p.glow(-16, -38, 70, EMB[2], 90)
            p.glow(0, -6, 24, WHITE, 70)
    return F()


# =====================================================================================================
# 둘 다: 바닥 균열 (두 겹 시트, 색은 게임이 입힌다)
# =====================================================================================================
CRACK_REACH = (38, 150)


def _crack_path(rng, side, length):
    pts, x, y = [(0.0, 2.0)], 0.0, 2.0
    while x < length:
        x += rng.range(4, 9)
        y = max(2.0, min(9.0, y + rng.range(-2.5, 2.5)))
        pts.append((side * min(x, length), y))
    branches = []
    for i in range(2, len(pts) - 2, 3):
        if rng.chance(0.7):
            bx, by = pts[i]
            seg = [(bx, by)]
            for _ in range(rng.int(2, 3)):
                bx += side * rng.range(3, 6)
                by += rng.range(-3, 4)
                seg.append((bx, max(1.0, min(14.0, by))))
            branches.append((i, seg))
    return pts, branches


def crack_create(o):
    """바닥 균열 (기준점 = 바닥 윗면 가운데, 균열은 바닥 속 2~12칸). variant 0 = 작은(기둥 발밑), 1 = 큰(내려찍은 자리·거대한 주먹).
    0~10% 쩍 갈라지며 좌우로 뻗음(흰 심) -> 40%까지 빛나는 틈 -> 식어 가늘어짐 -> 끝 25%에 군데군데 끊어지며 사라짐."""
    core = o['layer'] == 'core'
    L = CRACK_REACH[o['variant']]
    rng = Rng(o['seed'] + o['variant'] * 11)
    cracks = [_crack_path(rng, side, L * rng.range(0.9, 1.0)) for side in (-1, 1)]
    n_frames = 30
    t = [0.0]
    G = GRAY

    class F:
        def update(self, dt):
            t[0] += dt

        def draw(self, p):
            i = _fi(t[0], 30)
            v = i / max(1, n_frames - 1)
            reach = out_cubic(min(1.0, v / 0.1))
            gone = max(0.0, (v - 0.75) / 0.25)
            for pts, branches in cracks:
                n = max(2, int(len(pts) * reach))
                for j in range(n - 1):
                    if gone > 0 and ((j * 37 + 11) % 13) / 13.0 < gone:
                        continue                                    # 끊어지며 사라진다 (고정된 순서)
                    (x0, y0), (x1, y1) = pts[j], pts[j + 1]
                    near = 1.0 - j / len(pts)
                    w = (3.0 if v < 0.15 else 2.0 if v < 0.45 else 1.0) * (0.6 + 0.6 * near)
                    if core:
                        if v < 0.4 and near > 0.25:
                            p.line(x0, y0, x1, y1, WHITE, max(1.0, w - 1.0))
                        continue
                    p.line(x0, y0 + 1, x1, y1 + 1, (20, 20, 20), w + 2.0)
                    p.line(x0, y0, x1, y1, G[3] if v < 0.45 else G[2] if v < 0.7 else G[1], w)
                    if j % 2 == 0:
                        p.glow(x1, y1, 10, G[3], (90 if v < 0.45 else 45) * near * (1 - gone))
                for j, seg in branches:
                    if j >= n - 1 or core:
                        continue
                    for (x0, y0), (x1, y1) in zip(seg, seg[1:]):
                        if gone > 0 and ((j * 17 + 5) % 11) / 11.0 < gone:
                            continue
                        p.line(x0, y0, x1, y1, G[2] if v < 0.5 else G[1], 1.0)
            if not core and v < 0.12:
                p.glow(0, 2, L * 0.6, G[3], 120)
    return F()


# =====================================================================================================
# 굽기
# =====================================================================================================
COLOR = {
    # 이름: (meta, create, 변형 수)
    'k3-cut-mark': (dict(size=[72, 72], origin=[36, 36], duration=10 / 30, fps=30, options=dict(seed=501)), cut_mark_create, 6),
    'k3-cut-burst': (dict(size=[150, 150], origin=[75, 75], duration=0.45, fps=30, options=dict(seed=502)), cut_burst_create, 1),
    'k3-pipe-giant': (dict(size=[340, 470], origin=[40, 300], duration=GIANT_N / 30, fps=30, options=dict(seed=503)), pipe_giant_create, 1),
    'k3-pipe-slam': (dict(size=[300, 230], origin=[150, 214], duration=0.55, fps=30, options=dict(seed=504)), pipe_slam_create, 1),
    'k3-pillar': (dict(size=[60, 212], origin=[30, 204], duration=0.5, fps=30, options=dict(seed=505)), pillar_create, 3),
    'k3-fist': (dict(size=[100, 100], origin=[50, 50], duration=3 / 30, fps=30, options=dict(seed=506)), fist_create, 8),
    'k3-fist-hit': (dict(size=[96, 96], origin=[48, 48], duration=0.2, fps=30, options=dict(seed=507)), fist_hit_create, 8),
    'k3-fist-arms': (dict(size=[140, 70], origin=[8, 35], duration=6 / 30, fps=30, options=dict(seed=508)), fist_arms_create, 1),
    'k3-giant-fist': (dict(size=[284, 450], origin=[142, 444], duration=4 / 30, fps=30, options=dict(seed=509)), giant_fist_create, 1),
    'k3-giant-impact': (dict(size=[380, 260], origin=[190, 244], duration=0.6, fps=30, options=dict(seed=510)), giant_impact_create, 1),
    'k3-ground-wave': (dict(size=[210, 130], origin=[150, 124], duration=4 / 30, fps=30, options=dict(seed=511)), ground_wave_create, 1),
}
TINT = {
    'k3-crack': (dict(size=[320, 32], origin=[160, 6], duration=1.0, fps=30, options=dict(seed=512)), crack_create, 2),
}
LOOK_COLOR = {'k3-crack': (40, 190, 255)}


def build_color(name, look):
    meta, create, nv = COLOR[name]
    rows = [fx.render(meta, create, variant=v) for v in range(nv)]
    frames = [f for row in rows for f in row]
    cols = len(rows[0]) if nv > 1 else min(10, len(frames))
    zoom = 1 if meta['size'][0] >= 260 else 2 if meta['size'][0] >= 120 else 3
    path = fx.contact(frames, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=zoom, cols=cols, actor=make_fx2.HERO,
                      origin=meta['origin'], label=f"{name}  {meta['size'][0]}x{meta['size'][1]}  {len(rows[0])}f x {nv}")
    if look:
        print('본다', path)
        return
    info = fx.export(name, meta, rows)
    print('구움', name, info['frames'], '프레임')


def build_tint(name, look):
    meta, create, nv = TINT[name]
    tint = [fx.render(meta, create, variant=v, layer='tint') for v in range(nv)]
    core = [fx.render(meta, create, variant=v, layer='core') for v in range(nv)]
    show = []
    col = np.array(LOOK_COLOR[name], np.float32) / 255.0
    for r in range(nv):
        for (tc, tl), (cc, _) in zip(tint[r], core[r]):
            arr = np.asarray(tc, np.float32)
            arr[..., :3] *= col
            body = fx.Image.fromarray(arr.astype(np.uint8), 'RGBA')
            body.paste(cc, (0, 0), cc)
            la = np.asarray(tl, np.float32)
            la[..., :3] *= col
            show.append((body, fx.Image.fromarray(la.astype(np.uint8), 'RGBA')))
    path = fx.contact(show, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=2, cols=6, origin=meta['origin'],
                      label=f"{name}  {meta['size'][0]}x{meta['size'][1]}  {len(tint[0])}f x {nv}")
    if look:
        print('본다', path)
        return
    info = fx.export_tint(name, meta, tint, core)
    print('구움', name, info['frames'], '프레임')


def main(argv):
    look = '--look' in argv
    names = [a for a in argv if not a.startswith('--')] or list(COLOR) + list(TINT)
    for name in names:
        if name in TINT:
            build_tint(name, look)
        else:
            build_color(name, look)


if __name__ == '__main__':
    main(sys.argv[1:])
