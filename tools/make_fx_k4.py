"""K4 (2026-12-09~10): 철파이프·건틀릿 궁극기 이펙트 다시 + 건틀릿 평타 이펙트. code-drawn(fxkit), 이미지 모델 없음.

사용자: "파이프 건틀릿 하이퍼 다시 수정 파이썬 코드로 쭈욱 이은듯한 이펙트 효과 너무 별로임." / "건틀릿 평타 이펙트 추가"
K3 시트가 받은 지적(두 점을 잇는 곧은 선, 같은 모양을 같은 간격으로, 평평한 면)을 피해, 모든 모양을 손으로 잡은 스미어(smear)로 굽는다:
  - 스미어 = 호를 따라 굵기가 변하는 띠(꼬리는 가늘고 머리 앞에서 가장 굵다가 끝이 모인다). 바깥 가장자리가 가장 뜨겁고(흰색) 안쪽으로 식는다.
    띠 경계는 각도마다 조금씩 흔들리고(손으로 그은 붓 자국), 안쪽 가장자리는 길이가 다른 속도선으로 갈라진다. 꼬리는 2x2 조각으로 부서진다.
  - 한 타격 = 예비(짧은 반짝) -> 늘어난 스미어 -> 흩어짐. 변형을 셋 이상 굽고 게임이 연속으로 같은 것을 고르지 않는다.
만드는 법·기준은 .claude/skills/haze-fx/SKILL.md. 색은 fxkit.RAMPS만.

  python tools/make_fx_k4.py --look k4-pipe-arc    # 모아 보기만 (shots/fx/<이름>.png)
  python tools/make_fx_k4.py                       # 모두 assets/effects·assets/light에 굽는다
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fxkit as fx  # noqa: E402
import make_fx2  # noqa: E402
from fxkit import (CHUNK, EMBER, FLAME, MOTE, PUFF, RAMPS, SPARK, WHITE, Lights, Particles, Rng, out_cubic, out_expo)  # noqa: E402

np = fx.np
TAU = math.tau
SKY = RAMPS['awake']                      # 철파이프 궁극기 (ULT_COLORS pipe 하늘색)
EMB = RAMPS['ember']                      # 건틀릿 (주황)
DUST = RAMPS['dust']
ROCK = [(28, 32, 42), (50, 56, 70), (78, 86, 102), (108, 116, 134), (146, 156, 174)]
WHITE_SKY = [WHITE] * 3 + [(220, 248, 255), (160, 228, 255), (92, 196, 245), (24, 140, 210), (10, 70, 110)]
WHITE_EMB = [WHITE] * 3 + [(255, 236, 200), (255, 210, 150), (255, 160, 80), (220, 96, 30), (120, 44, 12)]


def _fi(t, fps=30):
    return int(round(t * fps))


def _h(i, seed=0.0):
    """정수 i -> 0~1 고정 난수."""
    x = math.sin(i * 12.9898 + seed * 78.233) * 43758.5453
    return x - math.floor(x)


def _wob(a, seed, amp):
    """각도 a(배열, 라디안)에 따라 천천히 흔들리는 값 (붓 자국의 들쭉날쭉함). 진폭 amp."""
    return amp * (np.sin(a * 3.0 + seed * 1.7) * 0.55 + np.sin(a * 7.0 + seed * 3.1) * 0.3 + np.sin(a * 13.0 + seed * 5.3) * 0.15)


# =====================================================================================================
# 스미어 (호를 따라 굵기가 변하는 붓 자국)
# =====================================================================================================
def smear(p, cx, cy, R, a_tail, a_head, thick, ramp, seed=0.0, heat=1.0, fray=0.5, tail_break=0.25, sy=1.0, tip=0.12,
          a=1.0, sym=False):
    """(cx, cy) 둘레 반지름 R(바깥 가장자리)의 호 위 스미어. 각도는 y 위쪽 기준 도(시계 반대 +). a_tail -> a_head로 휘두른 것.
    thick = 가장 굵은 곳의 두께(논리 px). heat 1 = 막 그어짐(흰 가장자리가 넓다) -> 0 = 식음(색만, 가늘다).
    fray = 안쪽 가장자리가 속도선으로 갈라지는 깊이(0~1). tail_break = 꼬리 쪽에서 2x2 조각으로 부서지는 길이(0~1).
    sy < 1이면 세로로 눌린 타원 호. a < 1이면 전체가 조각나며 사라진다. sym이면 가운데가 굵고 두 끝이 같이 모인다(압력 고리 조각)."""
    span = math.radians(a_tail - a_head)
    if abs(span) < 1e-3 or thick <= 0.3:
        return
    sgn = 1.0 if span > 0 else -1.0
    reach = R + 4
    box = p._box(cx - reach, cy - reach * sy, cx + reach, cy + reach * sy)
    if box is None:
        return
    X = p.X[box] - cx
    Y = (p.Y[box] - cy) / sy
    ang = np.arctan2(-Y, X)
    rel = (ang - math.radians(a_head)) * sgn
    rel = (rel + math.pi) % TAU - math.pi                          # 머리에서 꼬리 쪽으로 잰 각도
    u = 1.0 - rel / abs(span)                                      # 꼬리 0 -> 머리 1
    inside = (u >= 0.0) & (u <= 1.0)
    uc = np.clip(u, 0.0, 1.0)
    if sym:
        w = thick * np.sin(math.pi * uc) ** 0.7
    else:
        w = thick * uc ** 1.3 * np.clip((1.0 - uc) / tip, 0.0, 1.0) ** 0.55
    ro = R + _wob(ang, seed, 1.2 + thick * 0.05)
    r = np.hypot(X, Y)
    d = (ro - r) / np.maximum(w, 1e-3)                              # 0 = 바깥 가장자리, 1 = 안쪽 가장자리
    on = inside & (d >= 0.0) & (d <= 1.0) & (w > 0.6)
    # 안쪽 가장자리: 길이가 다른 속도선으로 갈라진다 (2px 줄마다 시작하는 자리가 다르다)
    lane = np.floor((ro - r) / 2.0).astype(np.int64)
    cut = (np.sin(lane * 12.9898 + seed * 7.0) * 43758.5453) % 1.0
    deep = d > (1.0 - fray)
    on &= ~(deep & ((u < 0.2 + cut * 0.75) | ((lane % 4 == 1) & (u < 0.85))))
    # 꼬리는 2x2 조각으로 부서진다
    if tail_break > 0:
        g = p.grain[box]
        on &= ~((u < tail_break) & (g > u / tail_break))
    if a < 1.0:
        on &= p.grain[box] < a
    # 색 띠: 바깥이 흰색, 경계가 각도마다 흔들린다. heat가 내려가면 흰 띠가 줄고 전체가 한 단계씩 식는다
    n = _wob(ang, seed + 9, 0.07)
    hk = max(0.0, heat)
    idx = np.full(d.shape, 0, np.int64)
    idx[d < 0.9 + n] = 1
    idx[d < 0.5 + n] = 2
    idx[d < (0.22 + 0.1 * hk) * (0.6 + 0.4 * uc) + n] = 3
    idx[(d < (0.04 + 0.12 * hk) * uc + n * 0.4)] = 4
    idx -= int(round((1.0 - hk) * 1.4))
    idx = np.where(on, np.clip(idx, 0, len(ramp) - 1), -1)
    p.put_ramp(box, idx, ramp)


def smear_glow(p, cx, cy, R, a_tail, a_head, thick, color, k, sy=1.0, n=10):
    """스미어를 따라 번지는 빛 (머리 쪽이 밝다)."""
    for i in range(n + 1):
        u = i / n
        a = math.radians(a_tail + (a_head - a_tail) * u)
        rr = R - thick * 0.4 * u
        p.glow(cx + math.cos(a) * rr, cy - math.sin(a) * rr * sy, thick * 1.2 + 4, color, k * (0.25 + 0.75 * u))


def arc_point(cx, cy, R, a, sy=1.0):
    r = math.radians(a)
    return cx + math.cos(r) * R, cy - math.sin(r) * R * sy


# =====================================================================================================
# 철파이프 마무리: 머리 위에서 앞 아래로 내려찍는 거대한 호
# =====================================================================================================
ARC_L = 280                  # 손에서 바닥까지 (논리 px, config.PIPE_ULT_GIANT 560 화면 px / 2)
ARC_END = -31.0              # 바닥을 찍는 각도 (y 위 기준 도, PipeUlt.SWING_END = 31 아래)
ARC_START = 104.0            # 쳐든 각도 (머리 위, 살짝 뒤)
ARC_HAND = (-ARC_L * math.cos(math.radians(31)), -ARC_L * math.sin(math.radians(31)))   # 찍은 자리 기준 손 자리 (-240, -144)
ARC_FRAMES = 16              # 0~2 예비(쳐든 파이프 끝 반짝임) / 3~5 휘두름 / 6 찍힘 / 7~15 흩어짐


def pipe_arc_create(o):
    """거대한 호 (16장, 찍은 자리가 기준점): 0~2 쳐든 파이프 끝에 하늘색 빛이 맺혀 반짝인다 -> 3~5 머리 위에서 앞 아래로 휘두르는
    스미어(머리가 앞서고 꼬리가 길게 끌린다) -> 6 바닥을 찍은 순간 가장 굵고 흰 호 -> 7~15 꼬리가 머리 쪽으로 따라잡으며 가늘어지고
    식는다, 조각이 떨어져 나가고 불티가 바깥으로 날린다. 게임(PipeArc)은 단계에 맞춰 프레임을 고른다."""
    rng = Rng(o['seed'])
    cx, cy = ARC_HAND
    R = ARC_L
    ps = Particles(rng, SKY, ground=0)
    lights = Lights()
    t = [0.0]
    shed = [False]

    class F:
        def update(self, dt):
            t[0] += dt
            i = _fi(t[0])
            if i >= 6 and not shed[0]:
                shed[0] = True
                for k in range(26):                                   # 호를 따라 바깥으로 날리는 불티
                    a = ARC_END + (60 - ARC_END) * rng.range(0, 1) ** 0.7
                    x, y = arc_point(cx, cy, R - rng.range(0, 14), a)
                    tang = math.radians(a - 90)
                    sp = rng.range(160, 420)
                    ps.spawn(SPARK, x, y, math.cos(tang) * sp + rng.range(-60, 60), -math.sin(tang) * sp + rng.range(-80, 40),
                             rng.range(0.18, 0.4))
                ps.burst(FLAME, 0, -6, 18, (60, 220), (0.14, 0.32), spread=2.2, aim=-math.pi / 2, size=(2.5, 5.5), ramp=WHITE_SKY)
                lights.add(0, -10, 70, SKY[2], 150, 0.3)
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            i = _fi(t[0])
            if i <= 2:                                                # 예비: 쳐든 파이프 끝 반짝임 (네 갈래 별이 커진다)
                x, y = arc_point(cx, cy, R - 10, ARC_START)
                s = (3, 6, 9)[i]
                p.needle(x, y, x, y - s * 2.2, SKY[3], 2.0, tip=WHITE)
                p.needle(x, y, x, y + s * 1.6, SKY[3], 2.0, tip=WHITE)
                p.needle(x, y, x - s * 1.4, y, SKY[3], 1.6, tip=WHITE)
                p.needle(x, y, x + s * 1.4, y, SKY[3], 1.6, tip=WHITE)
                p.blob(x, y, 2.0 + i, WHITE, 1.0)
                smear(p, cx, cy, R, ARC_START + 14, ARC_START - 2, 4 + 3 * i, SKY, seed=2, heat=0.5, fray=0.3, tail_break=0.6)
                p.glow(x, y, 26 + 10 * i, SKY[2], 70 + 25 * i)
                return
            if i <= 6:                                                # 휘두름 -> 찍힘
                k = (i - 3) / 3.0
                head = ARC_START + (ARC_END - ARC_START) * out_cubic(min(1.0, 0.25 + k * 0.75))
                tail = min(ARC_START + 8, head + 70 + 40 * k)
                thick = 34 + 44 * k
                smear(p, cx, cy, R + 8, tail + 14, head + 7, thick * 0.45, SKY, seed=7, heat=0.3, fray=0.5, tail_break=0.5)   # 뒤 겹 (먼저 지나간 자리)
                smear(p, cx, cy, R, tail, head, thick, SKY, seed=3, heat=1.0, fray=0.3, tail_break=0.3)
                smear(p, cx, cy, R - thick * 0.95, tail - 16, head + 4, thick * 0.3, SKY, seed=11, heat=0.5, fray=0.7, tail_break=0.6)
                smear_glow(p, cx, cy, R, tail, head, thick, SKY[2], 60 + 30 * k)
                if i == 6:
                    p.glow(0, -8, 60, WHITE, 120)
                ps.draw(p)
                lights.draw(p)
                return
            k = (i - 6) / (ARC_FRAMES - 7)                            # 흩어짐: 꼬리가 따라잡고 가늘어지며 식는다
            head = ARC_END
            tail = ARC_END + (130 - 125 * out_expo(k)) * (1 - k * 0.2)
            thick = 78 * (1 - k) ** 1.6 + 3
            smear(p, cx, cy, R, tail, head, thick, SKY, seed=3 + i, heat=1.0 - k, fray=0.3 + 0.4 * k, tail_break=0.3 + 0.6 * k,
                  a=1.0 - max(0.0, k - 0.6) * 2.0)
            smear_glow(p, cx, cy, R, tail, head, thick, SKY[2], 70 * (1 - k))
            ps.draw(p)
            lights.draw(p)
    return F()


# =====================================================================================================
# K4-fix 철파이프 마무리 예비: 쳐든 거대한 파이프 (손이 기준점, 각도 변형 셋)
# =====================================================================================================
# 지휘(12/10): k4-pipe-arc 0~2장(머리 위 104도의 끝 반짝임)은 끝이 손에서 화면 540px 위라 주인공이 높으면 화면 밖에서 잘렸고,
# 끝만 반짝여 "이제 친다"가 K3보다 약했다. -> 파이프 몸통 전체가 빛나는 막대로 보이고, 뒤로 젖혀 든다(각도가 클수록 끝이 낮다).
# 게임(GiantPipe)이 화면 위까지 남은 높이를 보고 변형을 고른다.
RAISE_ANGLES = (112.0, 138.0, 160.0, 178.0)   # src/weapon.py GiantPipe.RAISE_ANGLES와 같다 (y 위 기준 도, 앞 = 0)
RAISE_COCK = 6.0                         # 머무는 동안 더 젖힌다 (도)
RAISE_FRAMES = 4                         # 0~1 솟구치며 맺힘 / 2~3 젖히고 끝이 터질 듯 반짝임


def pipe_raise_create(o):
    """쳐든 거대한 파이프 (4장, 손이 기준점): 0~1 손에서 끝으로 빛 막대가 자라 나온다(길이 0.6 -> 1) -> 2~3 뒤로 조금 더 젖히고
    막대 가운데가 하얗게 달아오르며 끝에 네 갈래 반짝임이 커진다, 막대를 따라 잔불이 뒤로 흩날린다, 끝 쪽으로 기운이 빨려든다."""
    rng = Rng(o['seed'] + o.get('variant', 0) * 17)
    base = RAISE_ANGLES[o.get('variant', 0)]
    L = ARC_L
    ps = Particles(rng, SKY, ground=None)
    ps.cool_pow = 1.4
    t = [0.0]
    last = [-1]

    def pose(i):
        a = base + (RAISE_COCK * min(1.0, (i - 1) / 2.0) if i >= 2 else 0.0)
        n = 0.6 + 0.4 * min(1.0, i / 1.0) if i <= 1 else 1.0
        return math.radians(a), L * n

    class F:
        def update(self, dt):
            t[0] += dt
            i = min(RAISE_FRAMES - 1, _fi(t[0]))
            if i != last[0]:
                last[0] = i
                a, ln = pose(i)
                ux, uy = math.cos(a), -math.sin(a)
                for k in range(10 + 4 * i):                          # 막대를 따라 뒤(휘두를 반대쪽)로 흩날리는 잔불
                    s = rng.range(0.25, 1.0) * ln
                    sp = rng.range(40, 150)
                    ps.spawn(FLAME, ux * s, uy * s, -uy * sp * 0.6 + rng.range(-30, 30), ux * sp * 0.6 - rng.range(10, 60),
                             rng.range(0.08, 0.2), size=rng.range(1.2, 2.6))
            ps.update(dt)

        def draw(self, p):
            i = min(RAISE_FRAMES - 1, _fi(t[0]))
            a, ln = pose(i)
            ux, uy = math.cos(a), -math.sin(a)
            hot = (0.35, 0.55, 0.8, 1.0)[i]
            ps.draw(p)

            def fn(X, Y):                                             # 빛 막대: 손에서 끝으로 굵어졌다가 끝이 둥글게 모인다
                s = X * ux + Y * uy
                d = X * (-uy) + Y * ux                                # + = 휘두를 쪽(앞) 가장자리
                u = np.clip(s / ln, 0.0, 1.0)
                w = (4.0 + 8.0 * u ** 0.6) * (1.0 - np.clip((u - 0.9) / 0.1, 0, 1) ** 2 * 0.65)
                w = w + 1.1 * np.sin(s * 0.19 + i * 1.7) + 0.7 * np.sin(s * 0.47 + i * 2.9)   # 가장자리가 타오르며 흔들린다
                q = d / np.maximum(w, 0.5)                            # -1 뒤 가장자리 ~ +1 앞 가장자리
                on = (s >= -2) & (s <= ln + 1) & (np.abs(q) <= 1.0)
                n = 0.08 * np.sin(s * 0.31 + i * 1.3) + 0.05 * np.sin(s * 0.9 + i)
                idx = np.full(X.shape, -1, np.int64)
                idx = np.where(on, 1, idx)                                               # 뒤 가장자리 (어둡다)
                idx = np.where(on & (q > -0.72 + n), 2, idx)
                idx = np.where(on & (q > 0.15 + n - 0.2 * hot), 3, idx)                  # 앞쪽 몸통이 밝다
                idx = np.where(on & (q > 0.7 - 0.12 * hot + n) & (q < 0.92) & (u > 0.12), 4, idx)   # 앞 가장자리가 하얗게 달아오른다
                idx = np.where(on & (np.abs(q - 0.3) < 0.07 * hot + n * 0.4) & (u > 0.35 + 0.4 * (1 - hot)), 4, idx)  # 가운데 심 줄 (달아오를수록 길다)
                idx = np.where(on & (q < -0.92) & (np.sin(s * 0.7 + i) > 0.2), 0, idx)   # 뒤 가장자리의 가장 어두운 마디
                return idx
            pad = 18
            xs, ys = [0.0, ux * ln], [0.0, uy * ln]
            p.shade(min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad, fn, SKY)
            tx, ty = ux * (ln - 6), uy * (ln - 6)
            if i >= 1:                                                # 끝 반짝임 (네 갈래, 커진다)
                s = (0, 5, 9, 14)[i]
                p.needle(tx, ty, tx - uy * s * 1.8, ty + ux * s * 1.8, SKY[3], 2.0, tip=WHITE)
                p.needle(tx, ty, tx + uy * s * 1.2, ty - ux * s * 1.2, SKY[3], 2.0, tip=WHITE)
                p.needle(tx, ty, tx + ux * s * 2.2, ty + uy * s * 2.2, SKY[3], 1.6, tip=WHITE)
                p.needle(tx, ty, tx - ux * s * 1.0, ty - uy * s * 1.0, SKY[3], 1.6, tip=WHITE)
                p.blob(tx, ty, 2.0 + i * 1.2, WHITE, seed=i, rough=0.2)
            if i >= 2:                                                # 끝 쪽으로 빨려드는 기운 (짧은 줄기, 바깥에서 안으로)
                for k in range(5 + 2 * i):
                    ang = rng.range(0, TAU)
                    r0 = rng.range(26, 44)
                    r1 = r0 * rng.range(0.35, 0.6)
                    p.needle(tx + math.cos(ang) * r1, ty + math.sin(ang) * r1, tx + math.cos(ang) * r0, ty + math.sin(ang) * r0,
                             SKY[2], 1.4, tip=SKY[1])
            for k in range(6):                                        # 막대를 따라 번지는 빛 (끝이 밝다)
                u = (k + 0.5) / 6
                p.glow(ux * ln * u, uy * ln * u, 16 + 6 * u, SKY[2], (30 + 40 * u) * (0.6 + 0.4 * hot))
            p.glow(tx, ty, 22 + 8 * i, SKY[3], 60 + 30 * i)
    return F()


# =====================================================================================================
# 철파이프 마무리: 찍은 자리에서 땅이 터져 오르는 분출 (가운데가 가장 크고 바깥으로 작아진다)
# =====================================================================================================
# 곁 분출: (x, 높이 배율, 기울기 도(바깥으로 +), 늦음 초). 좌우가 같지 않게 손으로 놓았다
ERUPT_JETS = ((0, 1.0, -3, 0.0), (9, 0.82, 6, 0.012), (-12, 0.74, -2, 0.02),
              (34, 0.5, 12, 0.04), (-44, 0.56, 10, 0.034),
              (83, 0.33, 21, 0.075), (-97, 0.27, 17, 0.085),
              (139, 0.19, 29, 0.115), (-162, 0.21, 34, 0.11),
              (213, 0.1, 38, 0.16))
ERUPT_H = 1250.0             # 가운데 분출 불덩이의 처음 속도 (끌림 5 -> 높이 약 v/5 논리 px)


def pipe_erupt_create(o):
    """땅이 터져 오르는 분출 (0.8초, 찍은 자리 = 기준점, 바닥이 y 0): 넓게 눌린 흰 덩이 -> 가운데에서 하늘색 불길이 높이 솟고
    좌우로 낮아지며 바깥으로 기우는 곁 분출이 조금씩 늦게(높이·굵기·기울기가 모두 다르다) -> 돌 조각이 튀어 떨어지고 먼지가 바닥을 따라
    밀려 나간다 -> 잔불이 떠오르며 식는다. 같은 기둥을 늘어놓지 않는다: 불길은 불덩이 수십 개가 줄지어 겹친 혀다."""
    rng = Rng(o['seed'])
    ps = Particles(rng, SKY, ground=0)
    ps.cool_pow = 0.9
    rocks = Particles(rng, ROCK, ground=0)
    dust = Particles(rng, DUST, ground=0)
    lights = Lights()
    lights.add(0, -20, 120, SKY[2], 170, 0.45)
    lights.add(0, -6, 40, WHITE, 200, 0.14)
    ps.burst(FLAME, 0, -3, 26, (80, 340), (0.1, 0.24), spread=0.9, aim=0.0, size=(3.0, 6.0), ramp=WHITE_SKY)
    ps.burst(FLAME, 0, -3, 26, (80, 340), (0.1, 0.24), spread=0.9, aim=math.pi, size=(3.0, 6.0), ramp=WHITE_SKY)
    t = [0.0]
    jets = [dict(x=x + rng.range(-3, 3), k=k, tilt=math.radians(tl), at=dl, done=False, n=0) for x, k, tl, dl in ERUPT_JETS]

    class F:
        def update(self, dt):
            t[0] += dt
            for j in jets:
                age = t[0] - j['at']
                if age < 0 or age > 0.05 + 0.12 * j['k']:
                    continue
                k, side = j['k'], (1 if j['x'] > 0 else -1 if j['x'] < 0 else 0)
                aim = -math.pi / 2 + side * j['tilt'] + rng.range(-0.05, 0.05)
                for _ in range(1 + int(5 * k)):                        # 줄지어 쏜 불덩이 = 불길의 혀
                    sp = ERUPT_H * (0.3 + 0.7 * k) * rng.range(0.45, 1.0)
                    sz = (2.0 + 7.5 * k) * rng.range(0.6, 1.1)
                    hot = WHITE_SKY if (age < 0.06 and rng.chance(0.7)) else None
                    ps.spawn(FLAME, j['x'] + rng.range(-4, 4) * (0.4 + k), -1, math.cos(aim) * sp, math.sin(aim) * sp,
                             rng.range(0.24, 0.46) * (0.55 + 0.45 * k), sz, ramp=hot)
                if not j['done']:
                    j['done'] = True
                    rocks.burst(CHUNK, j['x'], -2, 1 + int(6 * k), (140, 420 * (0.4 + k)), (0.45, 0.8), spread=1.1,
                                aim=aim, size=(1.0, 2.0 + k))
                    ps.burst(SPARK, j['x'], -4, 2 + int(8 * k), (220, 600), (0.2, 0.42), spread=0.9, aim=aim)
                    ps.burst(FLAME, j['x'], -2, 2 + int(6 * k), (90, 260), (0.16, 0.34), spread=0.5,
                             aim=0.0 if j['x'] > 0 else math.pi if j['x'] < 0 else rng.pick((0.0, math.pi)), size=(1.5, 3.5))   # 바닥을 따라 기는 불
                    lights.add(j['x'], -70 * k - 10, 30 + 70 * k, SKY[2], 50 + 80 * k, 0.32)
            if 0.18 < t[0] < 0.5 and rng.chance(0.5):                  # 잔불이 떠오른다
                ps.spawn(EMBER, rng.range(-120, 120), rng.range(-30, -4), rng.range(-20, 20), rng.range(-90, -30), rng.range(0.3, 0.5))
            ps.update(dt)
            rocks.update(dt)
            dust.update(dt)
            lights.update(dt)

        def draw(self, p):
            ps.draw(p)
            rocks.draw(p)
            lights.draw(p)
            if t[0] < 0.07:                                            # 바닥에 눌린 흰 덩이 (울퉁불퉁한 덩이 몇 개)
                w = 1.0 + t[0] / 0.07
                for dx, r, sd in ((-14, 5, 1.0), (0, 8, 2.0), (12, 6, 3.0), (-26, 3, 4.0), (25, 3.5, 5.0)):
                    p.blob(dx * w, -2, r, WHITE, sd, 0.35)
    return F()


# =====================================================================================================
# 철파이프 난무: 큰 초승달 베기 (겹이 있는 스미어), 베인 자국
# =====================================================================================================
# 변형: (가운데 각도 도, 휘두른 쪽 1=시계, 반지름, 휘두른 각 도). 같은 것이 연달아 나오지 않게 게임이 고른다
SLASH_VARIANTS = ((-10, 1, 64, 150), (25, -1, 58, 140), (-50, 1, 70, 130), (215, 1, 60, 140), (60, 1, 56, 160), (150, -1, 66, 135))


def slash_create(o):
    """난무의 베기 한 번 (9장, 맞은 자리 = 기준점): 0 꼬리 자리에 작은 반짝임 -> 1~2 머리가 앞서 나가는 굵은 스미어(뒤에 먼저 지나간
    옅은 겹, 안쪽에 가는 겹) -> 3 다 그어진 초승달 -> 4~8 꼬리가 따라잡으며 가늘어지고 식는다, 조각이 떨어지고 불티가 날린다.
    평타 초승달(pipe-slash)의 말투(흰 바깥 가장자리, 안쪽으로 짙어짐)를 크게 키우고 겹을 더했다."""
    rot, cw, R, sweep = SLASH_VARIANTS[o['variant']]
    rng = Rng(o['seed'] + o['variant'] * 17)
    a0, a1 = rot + cw * sweep / 2, rot - cw * sweep / 2                # 꼬리 -> 머리
    cx = -math.cos(math.radians(rot)) * R * 0.55                       # 호의 가운데가 맞은 자리 근처에 오게
    cy = math.sin(math.radians(rot)) * R * 0.55
    ps = Particles(rng, SKY)
    lights = Lights()
    t = [0.0]
    fired = [False]

    class F:
        def update(self, dt):
            t[0] += dt
            if _fi(t[0]) >= 2 and not fired[0]:
                fired[0] = True
                for _ in range(10):
                    a = a1 + cw * rng.range(0, 40)
                    x, y = arc_point(cx, cy, R, a)
                    tang = math.radians(a - cw * 90)
                    sp = rng.range(140, 340)
                    ps.spawn(SPARK, x, y, math.cos(tang) * sp, -math.sin(tang) * sp, rng.range(0.12, 0.28))
                lights.add(*arc_point(cx, cy, R * 0.8, a1 + cw * 25), 40, SKY[2], 110, 0.22)
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            i = _fi(t[0])
            if i == 0:
                x, y = arc_point(cx, cy, R - 4, a0)
                p.needle(x - 5, y, x + 5, y, SKY[3], 1.5, tip=WHITE)
                p.needle(x, y - 5, x, y + 5, SKY[3], 1.5, tip=WHITE)
                p.glow(x, y, 14, SKY[2], 80)
                return
            if i <= 3:
                k = i / 3.0
                head = a0 + (a1 - a0) * out_cubic(min(1.0, 0.35 + 0.65 * k))
                tail = a0 if k < 1 else a0 - (a0 - head) * 0.08
                thick = 14 + 13 * k
                smear(p, cx, cy, R + 5, tail + cw * 10, head + cw * 8, thick * 0.45, SKY, seed=o['variant'] + 4, heat=0.3, fray=0.5,
                      tail_break=0.5)
                smear(p, cx, cy, R, tail, head, thick, SKY, seed=o['variant'], heat=1.0, fray=0.35, tail_break=0.3)
                smear(p, cx, cy, R - thick * 1.05, tail - cw * 12, head + cw * 4, thick * 0.32, SKY, seed=o['variant'] + 9, heat=0.6,
                      fray=0.7, tail_break=0.6)
                smear_glow(p, cx, cy, R, tail, head, thick, SKY[2], 50 + 30 * k, n=7)
            else:
                k = (i - 3) / 5.0
                head = a1
                tail = a0 + (a1 - a0) * min(0.94, 0.12 + 0.82 * k ** 0.8)
                thick = 27 * (1 - k) ** 1.3 + 1.5
                smear(p, cx, cy, R, tail, head, thick, SKY, seed=o['variant'] + i, heat=1.0 - k, fray=0.4 + 0.3 * k,
                      tail_break=0.3 + 0.6 * k, a=1.0 - max(0.0, k - 0.55) * 2.0)
                smear_glow(p, cx, cy, R, tail, head, thick, SKY[2], 55 * (1 - k), n=6)
            ps.draw(p)
            lights.draw(p)
    return F()


CUT_VARIANTS = ((-35, 1), (20, -1), (-70, 1), (50, 1), (160, -1), (-120, 1))


def cut_mark_create(o):
    """베인 자국 하나 (10장): 0~4 흰 스미어로 그어짐 -> 5~9 하늘색 자국으로 남아 일렁임 (꼬리가 조금씩 부서졌다 이어짐).
    게임(CutMarks)은 그어질 때 앞 절반, 남아 있을 때 뒤 절반을 시간으로 골라 쓴다. 곧은 바늘이 아니라 짧게 휜 붓 자국."""
    rot, cw = CUT_VARIANTS[o['variant']]
    R = 34
    a0, a1 = rot + cw * 38, rot - cw * 38
    cx = -math.cos(math.radians(rot)) * R * 0.85
    cy = math.sin(math.radians(rot)) * R * 0.85
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt

        def draw(self, p):
            i = _fi(t[0])
            if i <= 4:
                k = min(1.0, (i + 1) / 3.0)
                head = a0 + (a1 - a0) * out_cubic(k)
                smear(p, cx, cy, R, a0, head, 6.5 - 0.6 * i, SKY, seed=o['variant'], heat=1.0 - 0.12 * i, fray=0.3, tail_break=0.25)
                smear_glow(p, cx, cy, R, a0, head, 6, SKY[2], 70 - i * 8, n=5)
            else:
                k = i - 5
                smear(p, cx, cy, R, a0 - cw * (k % 3) * 3, a1, 4.0, SKY, seed=o['variant'] + k * 3, heat=0.25, fray=0.3,
                      tail_break=0.45)
                smear_glow(p, cx, cy, R, a0, a1, 4, SKY[2], 32 + 8 * math.sin(k * 1.7), n=4)
    return F()


# =====================================================================================================
# 건틀릿 평타: 주먹 앞에서 터지는 압력 (색은 게임이 입힌다: 두 겹 시트)
# =====================================================================================================
PUNCH_DIRS = 16
PUNCH_LEVELS = 3             # 0 = 1타 잽, 1 = 2타 잽, 2 = 3타 스트레이트 (무겁게)


def _punch_dir(o):
    d = (o['variant'] % PUNCH_DIRS) * TAU / PUNCH_DIRS                  # 0 = 오른쪽, 반시계 (게임 각도)
    return math.cos(d), -math.sin(d), math.degrees(d)                 # 그림 좌표 (y 아래)


def punch_create(o):
    """주먹 한 번의 압력 (7장, 주먹 자리 = 기준점): 0 주먹 앞에 뻗는 쪽으로 눌린 흰 덩이 -> 1~3 뻗는 쪽으로 볼록한 고리 조각이 터져
    나가며 커지고, 주먹 뒤로 기운이 덩이째 끌려 흩어진다 -> 4~6 고리가 가늘어지며 끊어지고 작은 불티. 단계가 오를수록 크고,
    3타는 앞에 고리가 한 겹 더 + 흰 심이 크다. 베기(초승달)와 달리 가운데가 굵고 두 끝이 모이는 짧은 고리 = '치기'.
    o['layer']: 'tint' = 회색 몸통과 빛(게임이 구간 색을 곱한다) / 'core' = 흰 심만."""
    lv = o['variant'] // PUNCH_DIRS
    dx, dy, deg = _punch_dir(o)
    tint = o.get('layer') == 'tint'
    G = fx.GRAY
    rng = Rng(o['seed'] + o['variant'])
    big = (1.0, 1.2, 1.6)[lv]
    t = [0.0]
    ps = Particles(rng, G)
    ps.cool_pow = 1.2
    for _ in range((3, 4, 7)[lv]):
        a = math.atan2(dy, dx) + rng.range(-0.8, 0.8)
        sp = rng.range(160, 360) * big
        ps.spawn(SPARK, dx * 8, dy * 8, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.1, 0.22))
    back = math.atan2(-dy, -dx)
    for _ in range((6, 8, 12)[lv]):                                     # 주먹 뒤로 끌리는 기운 (덩이가 뒤로 밀려 흩어진다)
        a = back + rng.range(-0.28, 0.28)
        sp = rng.range(120, 300) * big
        ps.spawn(FLAME, dx * 2 + rng.range(-2, 2), dy * 2 + rng.range(-2, 2), math.cos(a) * sp, math.sin(a) * sp,
                 rng.range(0.1, 0.2), rng.range(1.6, 3.2) * big)

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)

        def draw(self, p):
            i = _fi(t[0])
            if i == 0:
                for k2, r in ((0, 3.6), (3, 3.0), (6, 2.2)):
                    c = WHITE if not tint else G[2]
                    p.blob(dx * k2 * big, dy * k2 * big, r * big * (1.0 if not tint else 1.4), c, 1.0 + o['variant'] + k2, 0.25)
                if tint:
                    p.glow(dx * 4, dy * 4, 18 * big, G[3], 130)
                return
            k = min(1.0, (i - 1) / 5.0)
            grow = out_expo(min(1.0, (i - 0.5) / 3.0))
            R = (10 + 12 * grow) * big
            push = (4 + 11 * grow) * big
            cx, cy = dx * (push - R), dy * (push - R)                            # 고리 조각의 바깥 가장자리가 주먹 앞 push에 온다
            half = 58 - 12 * k
            thick = (7.5 * (1 - k) ** 1.1 + 1.2) * big
            heat = 1.0 - k
            if tint:
                ps.draw(p)
                smear(p, cx, cy, R, deg + half, deg - half, thick, G, seed=o['variant'], heat=min(0.6, heat), fray=0.25,
                      tail_break=0.15 + 0.45 * k, sym=True, a=1.0 - max(0.0, k - 0.6) * 2.2)
                if lv == 2 and i <= 4:                                          # 3타: 앞에 한 겹 더 (먼저 나간 압력)
                    R2 = R * 1.3
                    smear(p, dx * (push + 9 * big - R2), dy * (push + 9 * big - R2), R2, deg + half * 0.75, deg - half * 0.75,
                          thick * 0.55, G, seed=o['variant'] + 5, heat=0.35, fray=0.3, tail_break=0.35, sym=True)
                smear_glow(p, cx, cy, R, deg + half, deg - half, thick, G[3], 80 * (1 - k), n=5)
            else:
                if i <= 2:
                    smear(p, cx, cy, R - thick * 0.1, deg + half * 0.6, deg - half * 0.6, thick * 0.4, [WHITE] * 5,
                          seed=o['variant'] + 2, heat=1.0, fray=0.0, tail_break=0.3, sym=True)
                if i == 1:
                    p.blob(dx * 3, dy * 3, (2.5 + lv) * big * 0.75, WHITE, 3.0 + o['variant'], 0.3)
    return F()


# =====================================================================================================
# 건틀릿 궁극기 '천 개의 주먹'
# =====================================================================================================
def _depth(m, k):
    """마스크 안 칸마다 가장자리까지의 거리(칸, k까지만). 밝은 심 -> 가장자리 단계를 나누는 데 쓴다."""
    d = np.zeros(m.shape, np.int32)
    cur = m.copy()
    for _ in range(k):
        d += cur
        cur = cur & np.roll(cur, 1, 0) & np.roll(cur, -1, 0) & np.roll(cur, 1, 1) & np.roll(cur, -1, 1)
        if not cur.any():
            break
    return d


FINGERS = (-7.5, -2.5, 2.5, 7.5)


def _fist_mask(U, V, L):
    """+U 쪽이 마디(앞)인 주먹 실루엣과 손가락 마스크들: 둥근 네모 덩이 + 마디 넷 + 감싼 엄지 + 손목."""
    body = (np.abs((U + 1.0 * L) / (9.0 * L))) ** 4 + (np.abs(V / (10.5 * L))) ** 4 <= 1
    fingers = [((U - 6.0 * L) / (4.4 * L)) ** 2 + ((V - v0 * L) / (2.9 * L)) ** 2 <= 1 for v0 in FINGERS]
    thumb = ((U - 2.0 * L) / (5.8 * L)) ** 2 + ((V - 9.0 * L) / (3.3 * L)) ** 2 <= 1
    wrist = (U < -6 * L) & (U > -14 * L) & (np.abs(V) <= 6.5 * L)
    return body | fingers[0] | fingers[1] | fingers[2] | fingers[3] | thumb | wrist, fingers, thumb


def _energy_fist_idx(U, V, L, ph=0.0, core=True):
    """헤이즈 기운으로 된 주먹의 색 띠 번호 (0~4, -1 비움). 큰 면은 진한 건틀릿 주황(2)이고, 가장자리 쪽이 짙고(1) 심이 밝다(3, 흰색은 아주 작게).
    빛은 왼쪽 위에서: 손가락마다 왼쪽 위가 한 단 밝고 오른쪽 아래가 한 단 어둡다(원통으로 읽힌다). 손가락 사이 홈도 한 단 어둡다.
    선이 아니라 밝기의 단이다. 가장자리는 ph(0~1)에 따라 일렁인다."""
    jit = (np.sin(V * (0.9 / L) + ph * TAU) * 0.35 + np.sin(U * (1.3 / L) - ph * TAU * 2) * 0.25) * L * 0.3
    m, fingers, thumb = _fist_mask(U + jit, V, L)
    d = _depth(m, int(5 * L))
    s = max(1.0, L * 0.5)
    idx = np.where(m, 1, -1)
    idx = np.where(d >= 1.6 * s, 2, idx)
    back = m & (U < 2.5 * L)
    idx = np.where(back & (d >= 3 * s) & (V < -1.5 * L + 0.25 * (U + 14 * L)), 3, idx)          # 손등 왼쪽 위가 밝다
    idx = np.where(back & (V > 6.5 * L) & (idx == 2), 1, idx)                                  # 오른쪽 그늘
    for k, v0 in enumerate(FINGERS):
        lu, lv = (U - 6.0 * L) / (4.4 * L), (V - v0 * L) / (2.9 * L)
        f = fingers[k] & (d >= 1)
        idx = np.where(f & (lv > 0.35), 1, idx)                                                  # 손가락 오른쪽 그늘
        idx = np.where(f & (lv < -0.05) & (lv > -0.75) & (lu > -0.6) & (lu < 0.75), 3, idx)      # 왼쪽 위 빛
        if core:
            idx = np.where(f & (lv < -0.2) & (lv > -0.55) & (lu > 0.1) & (lu < 0.55), 4, idx)    # 마디 끝 작은 흰 빛
    for vg in (-5.0, 0.0, 5.0):
        groove = m & (np.abs(V - vg * L) < 0.75 * L) & (U > 2.6 * L)
        idx = np.where(groove, np.minimum(idx, 1), idx)
    thumb_in = thumb & m & (((U - 2.0 * L) / (5.8 * L)) ** 2 + ((V - 9.0 * L) / (3.3 * L)) ** 2 <= 0.55)
    idx = np.where(thumb_in & (V < 9.0 * L), 3, idx)
    flow = (np.sin(V * (0.5 / L) + np.sin(U * (0.12 / L) + ph * TAU) * 1.6) > 0.93) & (np.sin(U * (0.35 / L) + ph * TAU * 2) > 0.3)
    idx = np.where(flow & back & (idx == 2), 3, idx)                                           # 손등 위로 흐르는 밝은 결
    if core:
        hot = (((U + 2.0 * L) / (4.5 * L)) ** 2 + ((V + 2.0 * L) / (3.2 * L)) ** 2 <= 1) & (d >= 3 * s)
        idx = np.where(hot, 4, idx)                                                            # 손등 가운데 작은 흰 심
    return idx


FIST_DIRS = 8
FIST_SIZES = 2                # K4-fix: 큰 주먹 / 작은 주먹 (변형 = 크기 x 8 + 방향)


def fist_smear_create(o):
    """난타의 주먹 하나 (6장, 맞은 자리 = 기준점, 변형 = 날아오는 방향 8개): 0~2 주먹이 뒤에서 앞으로 뛰어든다
    (뒤로 길게 끌리며 식는 기운 덩이가 남는다) -> 3 마디가 닿는 순간 흰 마디 -> 4~5 주먹이 기운으로 풀리며 앞으로 흩어진다.
    게임은 날아오는 시간(ULT_FISTS_FLIGHT) 동안 0~3, 꽂힌 뒤 4~5를 그린다. 주먹은 시트 안에서만 움직인다(실행 중 선을 긋지 않는다)."""
    a = math.radians((o['variant'] % FIST_DIRS) * 45.0)
    dx, dy = math.cos(a), -math.sin(a)
    rng = Rng(o['seed'] + o['variant'] * 5)
    ps = Particles(rng, EMB)
    ps.cool_pow = 0.8
    small = o['variant'] // FIST_DIRS                                       # K4-fix: 변형 8~15 = 작은 주먹 (크기가 섞여 겹쳐도 모양이 읽힌다)
    L = 0.74 if small else 1.05
    t = [0.0]
    path = tuple(v * (0.8 if small else 1.0) for v in (-44.0, -26.0, -12.0, -3.0, 2.0, 4.0))

    def at(i):
        return path[min(i, len(path) - 1)]

    class F:
        def update(self, dt):
            t[0] += dt
            i = _fi(t[0])
            u = at(i)
            if i <= 3:
                for _ in range(2):                                         # 지나간 자리에 기운 덩이가 떨어져 남는다 (K4-fix: 4 -> 2, 겹쳐도 주먹이 읽히게)
                    back = rng.range(6, 14)
                    ps.spawn(FLAME, dx * (u - back) + rng.range(-3, 3) * -dy, dy * (u - back) + rng.range(-3, 3) * dx,
                             -dx * rng.range(20, 90), -dy * rng.range(20, 90), rng.range(0.08, 0.18), rng.range(1.8, 3.6),
                             ramp=WHITE_EMB if i >= 2 else None)
            if i == 3 and not getattr(self, 'hit', False):
                self.hit = True
                ps.burst(SPARK, dx * 4, dy * 4, 4, (160, 380), (0.1, 0.22), spread=1.6, aim=math.atan2(dy, dx))
                ps.burst(FLAME, dx * 2, dy * 2, 4, (60, 200), (0.1, 0.2), spread=2.2, aim=math.atan2(dy, dx), size=(2, 4), ramp=WHITE_EMB)
            ps.update(dt)

        def draw(self, p):
            i = _fi(t[0])
            ps.draw(p)
            if i <= 4:
                u0 = at(i)
                ox, oy = dx * u0, dy * u0
                k = 1.0 if i <= 3 else 0.55

                def fn(X, Y):
                    U = (X - ox) * dx + (Y - oy) * dy - 9.5 * L
                    V = -(X - ox) * dy + (Y - oy) * dx
                    idx = _energy_fist_idx(U / k, V / k, L, ph=i / 6.0, core=i >= 2)
                    if i == 3:
                        idx = np.where(idx >= 2, np.minimum(4, idx + 1), idx)
                    return idx
                p.shade(ox - 26, oy - 26, ox + 26, oy + 26, fn, EMB, a=1.0 if i <= 3 else 0.55)
                p.glow(ox, oy, 22, EMB[2], 60 + 20 * min(i, 3))
                if i == 3:
                    p.glow(dx * 4, dy * 4, 16, WHITE, 120)
    return F()


GIANT_L = 8.0                # 거대한 주먹 배율 (폭 약 21*L = 168 논리 px, 화면 340px)
GIANT_FRAMES = 12            # 정적(ULT_FISTS_HUSH 0.3) + 내리꽂힘(ULT_FISTS_FALL 0.08) 동안 한 번 재생한다
# 위로 끌리는 불의 혀: (뿌리 x(L), 뿌리 y(L), 길이(논리 px), 뿌리 반너비(L), 기울기, 박자 위상). 높이·굵기를 고르지 않게 손으로 놓았다
GIANT_TONGUES = ((-9.5, -14.0, 70, 2.6, -0.30, 0.1), (-5.5, -18.0, 150, 3.8, -0.12, 0.55), (-0.5, -19.5, 215, 4.6, 0.02, 0.3),
                 (4.5, -18.5, 170, 4.0, 0.10, 0.8), (8.8, -15.5, 105, 3.0, 0.22, 0.05), (11.5, -9.5, 52, 2.0, 0.35, 0.65),
                 (-11.5, -8.0, 40, 1.8, -0.40, 0.4), (2.0, -17.0, 120, 2.4, -0.05, 0.95))


def _tongue(p, x0, y0, length, w0, lean, ph, t, cut=1.0):
    """뿌리에서 끝으로 가늘어지는 덩이의 줄 (위로 끌리는 불의 혀). 바깥 짙은 주황 -> 몸 -> 뿌리 쪽 밝은 심. 끝은 떨어져 나간 덩이로 끊긴다."""
    n = max(6, int(length / 7))
    for layer, col, kw in ((0, EMB[1], 1.0), (1, EMB[2], 0.68), (2, EMB[3], 0.36)):
        for j in range(n):
            q = j / (n - 1)
            if q > cut or (layer == 2 and q > 0.45) or (layer == 1 and q > 0.8):
                continue
            yy = q * length
            sway = lean * yy + (5 + 9 * q) * math.sin(TAU * (t * 2.3 + ph) - q * 3.2) * q
            r = w0 * (1 - q) ** 0.8 * kw + (0.8 if layer == 0 else 0)
            gap = q > 0.7 and _h(j, ph * 7) > 0.55                                       # 끝 쪽은 덩이가 떨어져 나가 끊긴다
            if r < 0.8 or gap:
                continue
            p.blob(x0 + sway, y0 - yy, r, col, seed=j * 1.7 + ph * 9 + int(t * 30) * 0.21, rough=0.22)


def giant_fist_create(o):
    """하늘에서 떨어지는 헤이즈 기운의 거대한 주먹 (12장, 한 번 재생, 기준점 = 마디 끝, 마디가 아래).
    굵은 윤곽선 없이 밝기의 단으로만: 가장자리 한 겹은 짙은 주황, 몸은 건틀릿 주황, 안쪽 깊은 곳이 밝다(밝은 심 -> 가장자리).
    가장자리는 장마다 일렁인다. 손가락 넷은 앞(아래)쪽에 밝은 덩이와 작은 흰 점, 손가락 사이는 짧은 어두운 홈.
    손목은 없다: 손등 윗면에서 높이·굵기가 다른 불의 혀가 위로 길게 끌린다(떨어지는 중). 가장자리에서 작은 불덩이가 떨어져 나가고
    잔불이 흩어진다. 마지막 두 장(내리꽂힘)은 마디가 흰빛으로 달아오른다."""
    L = GIANT_L
    tip = 10.4 * L
    rng = Rng(o['seed'])
    rim = Particles(rng, EMB)
    rim.cool_pow = 0.7
    t = [0.0]

    def emit():
        for _ in range(int(rng.range(0, 2.6))):
            a = rng.range(-math.pi * 0.95, -math.pi * 0.05)
            x, y = math.cos(a) * 11 * L, -tip - L + math.sin(a) * 10 * L * 0.9
            rim.spawn(FLAME, x, y, rng.range(-30, 30), -rng.range(150, 380), rng.range(0.12, 0.24), rng.range(2.5, 5.0))
        if rng.range(0, 1) < 0.35:
            rim.spawn(EMBER, rng.range(-13, 13) * L, rng.range(-24, -14) * L, rng.range(-50, 50), -rng.range(200, 420),
                      rng.range(0.3, 0.6))

    for _ in range(40):
        emit()
        rim.update(1 / 120)

    class F:
        def update(self, dt):
            t[0] += dt
            emit()
            rim.update(dt)

        def draw(self, p):
            i = _fi(t[0])
            hot = i >= GIANT_FRAMES - 2
            tt = t[0]
            p.glow(0, -tip * 0.6, 130, EMB[2], 80)
            for x0, y0, ln, w0, lean, ph in GIANT_TONGUES:
                _tongue(p, x0 * L, (y0 + 4.5) * L, ln * (0.85 + 0.15 * math.sin(TAU * (tt * 3 + ph))), w0 * L, lean, ph, tt)

            def fn(X, Y):
                U, V = Y + tip, X
                jit = (np.sin(V * (0.9 / L) + tt * 19) * 0.4 + np.sin(U * (1.3 / L) - tt * 27) * 0.3 + np.sin(V * (2.1 / L) - U * (0.7 / L)) * 0.3) * L * 0.4
                m, fingers, thumb = _fist_mask(U + jit, V, L)
                top = -10.0 * L - 2.2 * L * np.sin(V * (0.42 / L) + 0.7) - 1.2 * L * np.sin(V * (1.1 / L) + tt * 17)
                m = m & (U > top)                                            # 손목은 없다: 윗면은 혀 뿌리로 녹아드는 울퉁불퉁한 가장자리
                d = _depth(m, int(6 * L))
                idx = np.where(m, 1, -1)
                idx = np.where(d >= 0.22 * L, 2, idx)
                idx = np.where(m & (U < top + 1.6 * L), np.minimum(idx, 1), idx)        # 윗면은 혀처럼 짙게 식는다
                wav = 0.22 * np.sin(V * (0.55 / L) + U * (0.3 / L) + tt * 13) + 0.14 * np.sin(V * (1.3 / L) - U * (0.8 / L) - tt * 9)
                c1 = ((U + 1.0 * L) / (5.2 * L)) ** 2 + ((V + 1.5 * L) / (5.0 * L)) ** 2
                c2 = ((U - 2.0 * L) / (3.4 * L)) ** 2 + ((V - 3.0 * L) / (4.2 * L)) ** 2
                c3 = ((U + 5.0 * L) / (2.6 * L)) ** 2 + ((V - 1.0 * L) / (3.0 * L)) ** 2
                core = np.minimum(np.minimum(c1, c2 * 1.1), c3 * 1.2) + wav
                idx = np.where(m & (d >= 0.9 * L) & (core < 1.0), 3, idx)                # 손등 깊은 곳이 밝다 (고르지 않은 덩이)
                for k, v0 in enumerate(FINGERS):
                    lu, lv = (U - 6.0 * L) / (4.4 * L), (V - v0 * L) / (2.9 * L)
                    f = fingers[k] & (d >= 0.22 * L)
                    off = (0.18, -0.05, 0.1, -0.12)[k]
                    front = (lu - 0.2) ** 2 / 0.38 + (lv + off) ** 2 / (0.22 + 0.05 * k % 2) + 0.18 * np.sin(lv * 7 + lu * 5 + tt * 21 + k) < 1
                    idx = np.where(f & front, 3, idx)                                     # 손가락 앞쪽이 밝다 (손가락마다 조금씩 다르게)
                    w = 0.09 if hot else 0.025
                    dot = (lu - 0.42) ** 2 / (w * 2.2) + (lv + off * 1.5) ** 2 / w + 0.4 * np.sin(lu * 11 + k) * w < 1
                    idx = np.where(f & dot, 4, idx)
                for vg in (-5.0, 0.0, 5.0):                                               # 손가락 사이: 앞쪽에만 짧게 한 단 어둡게
                    q = np.clip((U - 4.5 * L) / (4.5 * L), 0, 1)                         # 뒤에서 0 -> 마디 앞에서 가장 넓다 (끝이 가늘게 사라지는 홈)
                    g = m & (np.abs(V - vg * L + 0.25 * L * np.sin(U * (0.9 / L) + vg)) < 0.62 * L * q ** 1.5) & (U > 4.5 * L)
                    idx = np.where(g, np.minimum(idx, 1), idx)
                if hot:                                                                   # 내리꽂힐 때만 손등 심이 하얗게 달아오른다
                    hc = ((U + 1.8 * L) / (1.3 * L)) ** 2 + ((V + 0.8 * L) / (1.7 * L)) ** 2 + 0.35 * np.sin(V * (1.7 / L) + U * (1.1 / L))
                    idx = np.where(m & (hc + wav * 2.5 < 1), 4, idx)
                return idx
            p.shade(-110, -tip - 14 * L, 110, 4, fn, EMB)
            p.glow(0, -tip * 0.5, 60, EMB[3], 60 + (70 if hot else 0))
            rim.draw(p)
    return F()


# =====================================================================================================
# K4-fix 거대한 주먹: PixelLab 그림 한 장 + 코드로 흔들림·스미어·잔불·빛
# =====================================================================================================
# 지휘(12/10): 코드로 그린 주먹(giant_fist_create)은 "평평한 3~4단 불덩이, 불붙은 발바닥"으로 읽혔다. -> PixelLab create_image_pro로
# 그린 주먹(assets/sprites/pixellab/k4_fist/base.png, 1배 원본, 프롬프트는 docs/image_prompts.md)을 쓴다. 코드는 그림을 그리지 않고
# 원본 칸을 옮기기만 한다: 불길 줄을 좌우로 흔들고(마디 쪽은 그대로), 내리꽂힐 때 윗부분을 세로로 늘인다(최근접, 칸 복제).
GIANT_ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'sprites', 'pixellab', 'k4_fist', 'base.png')
GIANT_ART_KNUCKLE = (116, 389)   # 원본에서 마디 줄 가운데 x(주먹 몸통 가운데) / 가장 아래 칸 y -> 시트 기준점(찍는 자리)
GIANT_ART_SOLID = 250            # 원본에서 이 y 아래는 주먹 몸통 (흔들지 않는다)
GIANT_HOT = 10                   # 이 장부터 내리꽂힘: 늘어난 스미어 + 달아오른 마디


def _giant_art():
    from PIL import Image
    a = np.asarray(Image.open(GIANT_ART).convert('RGBA'))
    return a


def _art_palette(a):
    """원본의 색(밝기 순)과 칸마다의 색 번호(-1 = 빈 칸). 달아오름은 이 색 줄에서 밝은 쪽으로 몇 칸 옮기는 것
    (새 색을 만들지 않는다: 시트 64색 규칙)."""
    on = a[..., 3] > 0
    cols, inv = np.unique(a[..., :3][on].reshape(-1, 3), axis=0, return_inverse=True)
    order = np.argsort(cols.astype(np.float32) @ np.array([0.3, 0.55, 0.15], np.float32))
    rank = np.argsort(order)
    idx = np.full(on.shape, -1, np.int64)
    idx[on] = rank[inv.reshape(-1)]
    return cols[order], idx


def _shift_rows(a, i):
    """불길 줄을 좌우로 흔든다 (몸통 아래는 그대로, 혀 끝으로 갈수록 크게). a는 (H, W, ...) 배열, 칸을 옮기기만 한다."""
    H, W = a.shape[:2]
    ph = i * 0.9
    out = np.zeros_like(a) if a.dtype == np.uint8 else np.full_like(a, -1)
    for y in range(H):
        h = max(0.0, (GIANT_ART_SOLID - y) / GIANT_ART_SOLID)       # 몸통 0 -> 혀 끝 1
        dx = int(round((2.6 * h ** 1.4) * math.sin(y * 0.11 - ph * 2.1) + (1.4 * h ** 2) * math.sin(y * 0.29 + ph * 3.3)))
        if dx > 0:
            out[y, dx:] = a[y, :W - dx]
        elif dx < 0:
            out[y, :W + dx] = a[y, -dx:]
        else:
            out[y] = a[y]
    return out


def giant_fist_art_create(o):
    """거대한 주먹 (12장, 마디 아래 = 기준점): 0~9 정적 - 불길 혀가 위로 갈수록 크게 일렁이고 잔불이 꼬리처럼 위로 흩날린다,
    끝으로 갈수록 마디가 달아오른다 -> 10~11 내리꽂힘 - 윗부분이 위로 늘어난 스미어(1.3배 -> 1.55배), 속도선, 마디가 하얗게 달아오른다."""
    art = _giant_art()
    H, W = art.shape[:2]
    pal, pidx = _art_palette(art)
    kx, ky = GIANT_ART_KNUCKLE
    rng = Rng(o['seed'])
    ps = Particles(rng, EMB, ground=None)
    ps.cool_pow = 1.2
    lights = Lights()
    t = [0.0]
    last = [-1]
    tips = []                                                     # 불길 혀 끝 (원본 좌표): 줄마다 가장 위 칸
    on = art[..., 3] > 0
    for x in range(0, W, 6):
        col = np.nonzero(on[:, x])[0]
        if len(col) and col[0] < GIANT_ART_SOLID - 40:
            tips.append((x - kx, col[0] - ky))

    def frame_art(i):
        """i장의 원본 칸 배치 (H', W) RGBA와 위로 늘어난 높이."""
        a = art.copy()
        if i < GIANT_HOT:
            a = _shift_rows(a, i)
            heat = 1 if i >= 8 else 0                                   # 끝으로 갈수록 마디가 달아오른다 (색 줄에서 밝은 쪽으로 칸 수)
            stretch = 1.0
        else:
            heat = 2 if i == GIANT_HOT else 3
            stretch = 1.25 if i == GIANT_HOT else 1.45
        if heat > 0:                                                   # 아래(마디)일수록 더 옮긴다: 몸통 아래 -> heat칸, 그 위 띠 -> 한 칸 덜
            pi = pidx
            f = heat * np.clip((np.arange(H) - (GIANT_ART_SOLID - 30)) / 150.0, 0, 1)[:, None]   # 마디 쪽으로 갈수록 많이
            bayer = np.array([[0.125, 0.625], [0.875, 0.375]], np.float32)                     # 2x2 순서 디더 (띠 경계 대신)
            th = np.tile(bayer, (H // 2 + 1, W // 2 + 1))[:H, :W]
            sh = np.floor(f).astype(np.int64) + ((f - np.floor(f)) > th)
            sh = np.where(pi >= 4, sh, 0)                                  # 가장 어두운 테두리 색은 그대로 (윤곽이 산다)
            shifted = np.where(pi >= 0, np.clip(pi + sh, 0, len(pal) - 1), -1)
            if i < GIANT_HOT:                                          # 흔든 그림에 맞춰 같은 줄 이동을 색 번호에도
                shifted = _shift_rows(shifted, i)
            m = shifted >= 0
            a[..., :3][m] = pal[shifted[m]]
        if stretch > 1.0:                                              # 몸통 아래(마디)는 그대로, 위로 갈수록 칸을 복제해 늘인다
            cut = GIANT_ART_SOLID + 40
            top = a[:cut]
            nh = int(round(cut * stretch))
            rows = np.clip((np.arange(nh) / stretch).astype(np.int64), 0, cut - 1)
            a = np.concatenate([top[rows], a[cut:]], axis=0)
        return a

    class F:
        def update(self, dt):
            t[0] += dt
            i = _fi(t[0])
            if i != last[0]:
                last[0] = i
                if i < GIANT_HOT:
                    for _ in range(5):                                # 혀 끝에서 위로 흩날리는 잔불 (꼬리)
                        x, y = rng.pick(tips)
                        ps.spawn(FLAME, x + rng.range(-4, 4), y + rng.range(0, 10), rng.range(-30, 30), -rng.range(90, 220),
                                 rng.range(0.12, 0.3), size=rng.range(1.6, 3.4))
                    for _ in range(2):
                        x, y = rng.pick(tips)
                        ps.spawn(EMBER, x, y, rng.range(-40, 40), -rng.range(60, 160), rng.range(0.25, 0.5))
                else:
                    for _ in range(14):                               # 내리꽂힘: 뒤(위)로 길게 끌리는 불덩이
                        x, y = rng.pick(tips)
                        ps.spawn(FLAME, x + rng.range(-6, 6), y * 1.4, rng.range(-20, 20), -rng.range(300, 520),
                                 rng.range(0.06, 0.14), size=rng.range(2.0, 4.0))
                    lights.add(0, -30, 90, EMB[3], 120, 0.12)
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            i = min(GIANT_FRAMES - 1, _fi(t[0]))
            a = frame_art(i)
            ps.draw(p)                                                # 잔불은 주먹 뒤
            h = a.shape[0]
            x0 = -kx
            y0 = -(h - (H - ky))                                       # 마디 아래 칸이 기준점(0)에 온다
            box = p._box(x0, y0, x0 + W - 1, y0 + h - 1)
            if box is not None:
                r0, c0 = box[0].start - int(math.floor(y0 + p.oy)), box[1].start - int(math.floor(x0 + p.ox))
                sub = a[r0:r0 + (box[0].stop - box[0].start), c0:c0 + (box[1].stop - box[1].start)]
                p.put(box, sub[..., 3] > 0, sub[..., :3].copy())
            if i >= GIANT_HOT:                                         # 속도선: 주먹 위로 길게 (가장자리에서만, 몸통을 가리지 않게)
                for k in range(9):
                    x = rng.pick((-1, 1)) * rng.range(86, 112)
                    y = -rng.range(120, 260) * (1.2 if i > GIANT_HOT else 1.0)
                    p.needle(x, y, x, y - rng.range(50, 120), EMB[4], 1.6, tip=EMB[2])
            p.glow(0, -150, 120, EMB[2], 55 + (40 if i >= GIANT_HOT else 6 * min(i, 6)))
            p.glow(0, -30, 70, EMB[3], 30 + (90 if i >= GIANT_HOT else 8 * max(0, i - 4)))
            lights.draw(p)
    return F()


# =====================================================================================================
# 굽기
# =====================================================================================================
COLOR = {
    # 이름: (meta, create, 변형 수)
    'k4-pipe-arc': (dict(size=[390, 450], origin=[325, 440], duration=ARC_FRAMES / 30, fps=30, options=dict(seed=601)), pipe_arc_create, 1),
    'k4-pipe-raise': (dict(size=[350, 360], origin=[318, 300], duration=RAISE_FRAMES / 30, fps=30, options=dict(seed=611)), pipe_raise_create,
                      len(RAISE_ANGLES)),
    'k4-pipe-erupt': (dict(size=[520, 340], origin=[260, 328], duration=0.8, fps=30, options=dict(seed=602)), pipe_erupt_create, 1),
    'k4-slash': (dict(size=[190, 190], origin=[95, 95], duration=9 / 30, fps=30, options=dict(seed=603)), slash_create, len(SLASH_VARIANTS)),
    'k4-cut-mark': (dict(size=[80, 80], origin=[40, 40], duration=10 / 30, fps=30, options=dict(seed=604)), cut_mark_create, len(CUT_VARIANTS)),
    'k4-fist': (dict(size=[120, 120], origin=[60, 60], duration=6 / 30, fps=30, options=dict(seed=606)), fist_smear_create, FIST_DIRS * FIST_SIZES),
    'k4-giant-fist': (dict(size=[300, 560], origin=[150, 540], duration=GIANT_FRAMES / 30, fps=30, options=dict(seed=607)), giant_fist_art_create, 1),
}
TINT = {
    'k4-punch': (dict(size=[120, 120], origin=[60, 60], duration=7 / 30, fps=30, options=dict(seed=605)), punch_create,
                 PUNCH_DIRS * PUNCH_LEVELS),
}
LOOK_COLOR = {'k4-punch': (46, 230, 214)}
SOURCE = {'k4-giant-fist': 'assets/sprites/pixellab/k4_fist/base.png (PixelLab create_image_pro) + tools/make_fx_k4.py '
                           'giant_fist_art_create (warp/stretch/embers/light, fxkit)'}


def build_color(name, look):
    meta, create, nv = COLOR[name]
    rows = [fx.render(meta, create, variant=v) for v in range(nv)]
    frames = [f for row in rows for f in row]
    cols = len(rows[0]) if nv > 1 else min(8, len(frames))
    zoom = 1 if meta['size'][0] >= 260 else 2 if meta['size'][0] >= 120 else 3
    path = fx.contact(frames, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=zoom, cols=cols, actor=make_fx2.HERO,
                      origin=meta['origin'], label=f"{name}  {meta['size'][0]}x{meta['size'][1]}  {len(rows[0])}f x {nv}")
    if look:
        print('본다', path)
        return
    info = fx.export(name, meta, rows)
    info['source'] = SOURCE.get(name, 'tools/make_fx_k4.py + tools/fxkit.py (code-drawn, numpy, no image model)')
    import json
    with open(os.path.join(fx.ROOT, 'assets', 'effects', name + '.json'), 'w', encoding='utf-8') as fp:
        json.dump(info, fp, indent=1)
    print('구움', name, info['frames'], '프레임')


def build_tint(name, look):
    meta, create, nv = TINT[name]
    tint = [fx.render(meta, create, variant=v, layer='tint') for v in range(nv)]
    core = [fx.render(meta, create, variant=v, layer='core') for v in range(nv)]
    show = []
    col = np.array(LOOK_COLOR[name], np.float32) / 255.0
    pick = [v for v in range(nv) if v % PUNCH_DIRS in (0, 2, 4, 12)] if name == 'k4-punch' else range(nv)
    for r in pick:
        for (tc, tl), (cc, _) in zip(tint[r], core[r]):
            arr = np.asarray(tc, np.float32)
            arr[..., :3] *= col
            body = fx.Image.fromarray(arr.astype(np.uint8), 'RGBA')
            body.paste(cc, (0, 0), cc)
            la = np.asarray(tl, np.float32)
            la[..., :3] *= col
            show.append((body, fx.Image.fromarray(la.astype(np.uint8), 'RGBA')))
    path = fx.contact(show, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=3, cols=len(tint[0]), origin=meta['origin'],
                      label=f"{name}  {meta['size'][0]}x{meta['size'][1]}  {len(tint[0])}f x {nv}")
    if look:
        print('본다', path)
        return
    info = fx.export_tint(name, meta, tint, core)
    info['source'] = 'tools/make_fx_k4.py + tools/fxkit.py (code-drawn, numpy, no image model)'
    import json
    with open(os.path.join(fx.ROOT, 'assets', 'effects', name + '.json'), 'w', encoding='utf-8') as fp:
        json.dump(info, fp, indent=1)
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
