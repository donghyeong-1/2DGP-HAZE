"""Y3 (2026-11-29): 무기마다 다른 찍기(점프 차징 내려찍기)·대시 3타(표식 처형) 이펙트. code-drawn, 자체 제작 (이미지 모델 없음).

사용자: "각 무기 별로 찍기( 공중 차징 공격)과 대시 평타 3타효과를 변경하자."
만드는 법·기준은 .claude/skills/haze-fx/SKILL.md (fxkit 입자 구성, 모아 보기를 세 번 이상 보고 고친다).
make_fx2.py의 굽는 틀(main)을 그대로 쓰고, 레시피만 이 파일에 둔다 (다른 작업과 같은 파일을 고치지 않게).

  python tools/make_fx_y3.py --look plunge-pipe        # 모아 보기만 (shots/fx/<이름>.png)
  python tools/make_fx_y3.py                           # 다섯 장 모두 assets/effects·assets/light에 굽는다

  plunge-pipe      철파이프 찍기: 앞뒤로 갈라지는 바닥 균열(회백·청) + 튀는 돌 조각 + 굴러 나가는 먼지 파도
  plunge-gauntlet  건틀릿 찍기: 주먹 자리에서 솟는 주황 충격파 기둥 + 들리는 바닥 조각 + 바닥을 타고 퍼지는 불 띠
  plunge-pistol    쌍권총 찍기: 위쪽 반원에 둘러 터지는 총구 섬광 고리(민트) + 튀는 탄피(금) + 바닥에 눕는 민트 띠
  exec-uppercut    건틀릿 대시 3타: 적 발밑에서 위로 치솟는 주황 불기둥(어퍼컷) + 위로 튀는 불티
  seed-pop         쌍권총 대시 3타: 적에 박힌 탄 자국 하나가 터지는 작은 민트 폭발 (X3 기탄 포격의 씨앗 폭발과 같은 문법)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_fx2  # noqa: E402
from fxkit import (CHUNK, EMBER, FLAME, MOTE, PUFF, RAMPS, SHARD, SPARK, WHITE, Lights, Particles, Rng,  # noqa: E402
                   out_cubic, out_expo)

STEEL = RAMPS['fade']                     # 회백·청 (철파이프)
DUST = RAMPS['dust']
ROCK = [(28, 32, 42), (50, 56, 70), (78, 86, 102), (108, 116, 134), (146, 156, 174)]   # 돌 조각 (먼지보다 어둡다)
EMBER_R = RAMPS['ember']                  # 주황 (건틀릿)
MINT = RAMPS['mint']                      # 청록 민트 (쌍권총)
GOLD = RAMPS['gold']                      # 탄피
WHITE_EMBER = [WHITE] * 4 + [(255, 236, 200), (255, 210, 150), (255, 160, 80), (220, 96, 30), (120, 44, 12)]
WHITE_MINT = [WHITE] * 4 + [(220, 255, 246), (170, 250, 228), (110, 226, 200), (40, 168, 144), (16, 84, 72)]
WHITE_STEEL = [WHITE] * 4 + [(232, 240, 255), (200, 216, 244), (150, 176, 220), (90, 112, 160), (40, 50, 80)]


def _crack(rng, side, length):
    """바닥 속을 따라 한쪽으로 뻗는 들쭉날쭉한 균열 점들 (x는 바깥으로, y는 바닥 표면 아래 3 ~ 12: 바닥 윗선과 겹치지 않게).
    가지는 (시작 번호, 점들)."""
    pts, x, y = [(0.0, 2.0)], 0.0, 2.0
    while x < length:
        x += rng.range(5, 11)
        y = max(3.0, min(12.0, y + rng.range(-3.0, 3.0)))
        pts.append((side * min(x, length), y))
    branches = []
    for i in range(2, len(pts) - 2, 3):
        if rng.chance(0.75):
            bx, by = pts[i]
            seg = [(bx, by)]
            for _ in range(rng.int(2, 3)):
                bx += side * rng.range(3, 7)
                by += rng.range(1, 5)                                           # 가지는 바닥 속으로 내려간다
                seg.append((bx, max(2.0, min(18.0, by))))
            branches.append((i, seg))
    return pts, branches


# ----- 철파이프 찍기: 흰 충격 덩이 -> 바닥이 앞뒤로 쩍 갈라지며(흰 심 -> 회청) 갈라진 자리마다 돌 조각이 튀고
#       먼지 파도가 바깥으로 굴러 나간다 -> 균열이 식어 끊어지며 사라진다 -----
def pipe_plunge_create(o):
    rng = Rng(o['seed'])
    L = o.get('reach', 128)
    ps = Particles(rng, STEEL, ground=0)
    dust = Particles(rng, DUST, ground=0)
    lights = Lights()
    lights.add(0, -6, 70, STEEL[2], 130, 0.34)
    lights.add(0, -6, 26, WHITE, 170, 0.14)
    ps.burst(FLAME, 0, -4, 14, (60, 260), (0.1, 0.2), spread=2.6, aim=-math.pi / 2, size=(3.0, 6.0), ramp=WHITE_STEEL)
    ps.burst(SPARK, 0, -3, 14, (240, 620), (0.18, 0.36), spread=2.0, aim=-math.pi / 2)
    cracks = [_crack(rng, side, L * rng.range(0.92, 1.0)) for side in (-1, 1)]
    grow = 0.16
    for side in (-1, 1):
        for k in range(10):                                                     # 갈라진 자리마다 돌 조각 (균열이 지나갈 때)
            d = L * (k + rng.range(0.2, 0.9)) / 10
            dl = grow * (d / L) ** 1.5
            up = 1.2 - 0.6 * d / L
            for _ in range(rng.int(1, 2)):
                ps.spawn(CHUNK, side * d, -1, side * rng.range(20, 150), -rng.range(200, 400) * up,
                         rng.range(0.42, 0.62), rng.range(1.6, 2.6), dl, ramp=ROCK if rng.chance(0.7) else STEEL)
            ps.spawn(SHARD, side * d, -2, side * rng.range(40, 180), -rng.range(150, 320) * up, rng.range(0.32, 0.5),
                     rng.range(0.9, 1.6), dl, ramp=ROCK)
        for k in range(12):                                                     # 먼지 파도: 낮게 깔려 바깥으로 굴러 나간다 (작은 덩이만)
            d = L * k / 12
            dust.spawn(PUFF, side * d, -2, side * rng.range(110, 240), -rng.range(0, 22), rng.range(0.22, 0.36),
                       rng.range(0.35, 0.6) * (0.8 + 0.4 * d / L), grow * (d / L) ** 1.5)
            dust.spawn(MOTE, side * d, -2, side * rng.range(60, 200), -rng.range(20, 90), rng.range(0.25, 0.45), 1.5,
                       grow * (d / L) ** 1.5)
        ps.burst(MOTE, side * 8, -2, 8, (80, 260), (0.2, 0.4), spread=0.8, aim=0 if side > 0 else math.pi, up=60)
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
            reach = 0.08 + 0.92 * out_cubic(min(1.0, u / grow))                 # 균열이 뻗은 비율 (석 장에 걸쳐 뻗는다)
            fade = 1.0 if u < 0.38 else max(0.0, 1.0 - (u - 0.38) / 0.22)
            for pts, branches in cracks:
                n = max(2, int(len(pts) * reach))
                hot = u < 0.1
                col = WHITE if hot else STEEL[3] if u < 0.22 else STEEL[2]
                w = 3.0 if u < 0.16 else 2.0 if u < 0.32 else 1.0
                for i in range(n - 1):
                    (x0, y0), (x1, y1) = pts[i], pts[i + 1]
                    near = 1.0 - i / len(pts)                                   # 가운데 쪽이 굵고 오래 남는다
                    a = min(1.0, fade * (0.6 + 0.8 * near))
                    if a <= 0.02:
                        continue
                    p.line(x0, y0 + 1, x1, y1 + 1, (14, 16, 26), w + 2.0, a=a)  # 갈라진 틈 (어두운 그늘)
                    p.line(x0, y0, x1, y1, col, w, a=a)
                    if i % 2 == 0 and u < 0.45:
                        p.glow(x1, y1, 9, STEEL[2], 75 * fade * near)
                for i, seg in branches:
                    if i < n - 1 and u > 0.02 + i * 0.006:
                        for (x0, y0), (x1, y1) in zip(seg, seg[1:]):
                            p.line(x0, y0 + 1, x1, y1 + 1, (14, 16, 26), 2.0, a=fade)
                            p.line(x0, y0, x1, y1, STEEL[3] if u < 0.2 else STEEL[2], 1.0, a=fade)
            ps.draw(p)
            lights.draw(p)
    return F()


# ----- 건틀릿 찍기: 흰 덩이 -> 주먹 자리에서 주황 불덩이가 위로 촘촘히 치솟아 기둥이 되고(충격파 기둥), 둘레 바닥 조각이
#       들렸다 떨어지며, 작은 불덩이 띠가 바닥을 타고 양옆으로 퍼진다 -> 기둥이 위에서부터 식어 잿불로 흩어진다 -----
def gauntlet_plunge_create(o):
    rng = Rng(o['seed'])
    H = o.get('height', 200)
    ps = Particles(rng, EMBER_R, ground=0)
    rocks = Particles(rng, DUST, ground=0)
    ps.cool_pow = 0.9
    lights = Lights()
    lights.add(0, -40, 80, EMBER_R[2], 140, 0.4)
    lights.add(0, -8, 30, WHITE, 180, 0.16)
    ps.burst(FLAME, 0, -6, 16, (40, 200), (0.1, 0.2), size=(4.0, 7.0), ramp=WHITE_EMBER)          # 첫 흰 덩이
    for i in range(150):                                                                        # 기둥: 높이마다 고르게 (속도를 넓게 흩는다)
        d = rng.range(0.0, 0.2) ** 1.4
        sp = rng.range(0.12, 1.0) * H * 5.0                                                     # 끌림 5: 멈추는 높이 = 속도 / 5
        ps.spawn(FLAME, rng.range(-20, 20), -4, rng.range(-30, 30), -sp, rng.range(0.24, 0.42), rng.range(3.2, 6.6) * (1.1 - d * 2.5),
                 d, ramp=WHITE_EMBER if d < 0.03 else None)
    ps.burst(SPARK, 0, -10, 18, (300, 760), (0.25, 0.5), spread=0.7, aim=-math.pi / 2)
    ps.burst(EMBER, 0, -60, 14, (30, 140), (0.4, 0.62), delay=(0.15, 0.3))
    for side in (-1, 1):
        for k in range(9):                                                                      # 바닥 불 띠 (양옆으로 눕는다)
            ps.spawn(FLAME, side * rng.range(4, 12), -3, side * rng.range(260, 520), -rng.range(0, 40), rng.range(0.18, 0.3),
                     rng.range(1.6, 3.2), rng.range(0.0, 0.05))
        for k in range(6):                                                                      # 들리는 바닥 조각
            rocks.spawn(CHUNK, side * rng.range(10, 46), -1, side * rng.range(10, 90), -rng.range(220, 420), rng.range(0.45, 0.6),
                        rng.range(1.6, 2.8), rng.range(0.02, 0.07), ramp=ROCK)
            rocks.spawn(PUFF, side * rng.range(14, 40), -2, side * rng.range(60, 160), -rng.range(0, 24), rng.range(0.24, 0.34),
                        rng.range(0.35, 0.55), rng.range(0.03, 0.08))
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            rocks.update(dt)
            lights.update(dt)

        def draw(self, p):
            u = t[0] + 0.02
            rocks.draw(p)
            if u < 0.34:                                                                        # 기둥 둘레 빛 (몇 군데 크게: 구슬처럼 줄짓지 않게)
                k = 1.0 - u / 0.34
                h = H * out_expo(min(1.0, u / 0.12))
                for f_ in (0.15, 0.45, 0.8):
                    p.glow(0, -h * f_, 34, EMBER_R[2], 55 * k)
            if u < 0.2:                                                                         # 땅이 눌리는 낮은 흰 줄 (첫 장)
                w = 10 + 44 * out_expo(u / 0.14)
                p.line(-w, -1, w, -1, WHITE if u < 0.08 else EMBER_R[3], 2.0, a=1.0 if u < 0.12 else 1.0 - (u - 0.12) / 0.08)
            ps.draw(p)
            lights.draw(p)
    return F()


# ----- 쌍권총 찍기: 위쪽 반원에 둘러 총구 섬광이 차례로 번쩍(민트, 흰 심) -> 짧은 탄 줄기가 바깥으로 쏘아지고 탄피(금)가 튄다
#       -> 바닥에 눕는 민트 띠가 퍼진다 -----
def pistol_plunge_create(o):
    rng = Rng(o['seed'])
    ps = Particles(rng, MINT, ground=0)
    shells = Particles(rng, GOLD, ground=0)
    lights = Lights()
    lights.add(0, -24, 64, MINT[2], 120, 0.3)
    n = o.get('shots', 9)
    flashes = []
    for i in range(n):
        a = math.pi + math.pi * (i + 0.5) / n + rng.range(-0.08, 0.08)         # 위쪽 반원 (y가 아래라 sin<0이 위)
        flashes.append((a, rng.range(0.0, 0.05), rng.range(0.85, 1.15)))
        c, s = math.cos(a), math.sin(a)
        ps.burst(FLAME, c * 36, -10 + s * 36, 4, (40, 180), (0.06, 0.13), spread=0.9, aim=a, size=(2.4, 4.0), ramp=WHITE_MINT,
                 delay=(flashes[-1][1], flashes[-1][1]))
        ps.burst(SPARK, c * 40, -10 + s * 40, 3, (320, 660), (0.16, 0.28), spread=0.3, aim=a)
    for k in range(10):                                                         # 탄피
        side = -1 if k % 2 else 1
        shells.spawn(CHUNK, side * rng.range(2, 10), -14, side * rng.range(40, 150), -rng.range(180, 340), rng.range(0.4, 0.55),
                     1.0, rng.range(0.0, 0.08))
    for side in (-1, 1):                                                        # 바닥에 눕는 민트 띠
        for k in range(14):
            ps.spawn(FLAME, side * rng.range(4, 14), -2, side * rng.range(200, 480), -rng.range(0, 24), rng.range(0.16, 0.28),
                     rng.range(1.2, 2.4), rng.range(0.02, 0.06))
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            shells.update(dt)
            lights.update(dt)

        def draw(self, p):
            u = t[0] + 0.02
            for a, d, ln in flashes:                                            # 총구 섬광: 짧은 빛살 셋 (흰 심 -> 민트)
                v = (u - d) / 0.1
                if 0 <= v < 1:
                    c, s = math.cos(a), math.sin(a)
                    r0 = 26 + 12 * v
                    r1 = r0 + (24 + 40 * out_expo(v)) * ln * (1 - v * 0.5)
                    x0, y0, x1, y1 = c * r0, -10 + s * r0, c * r1, -10 + s * r1
                    p.needle(x0, y0, x1, y1, WHITE if v < 0.4 else MINT[3], 6.0 * (1 - v) + 1.2, tip=WHITE)
                    for off in (-0.32, 0.32):
                        ca, sa = math.cos(a + off), math.sin(a + off)
                        p.needle(x0, y0, x0 + ca * (r1 - r0) * 0.55, y0 + sa * (r1 - r0) * 0.55, MINT[2], 2.0 * (1 - v) + 0.6)
                    p.glow(x0, y0, 12, MINT[2], 100 * (1 - v))
            if u < 0.26:                                                        # 반원 고리 빛
                v = u / 0.26
                p.glow_ring(0, -10, 30 + 40 * out_expo(v), 6, MINT[2], 70 * (1 - v), sy=0.9)
            shells.draw(p)
            ps.draw(p)
            lights.draw(p)
    return F()


# ----- 건틀릿 대시 3타 어퍼컷: 흰 덩이 -> 적 발밑에서 주황 불덩이가 비스듬히 위로 치솟는 혀(어퍼컷의 궤적) -> 불티가 위로 흩어지며
#       혀가 위에서부터 식는다 -----
def uppercut_create(o):
    rng = Rng(o['seed'])
    H = o.get('height', 220)
    ps = Particles(rng, EMBER_R)
    ps.cool_pow = 0.85
    lights = Lights()
    lights.add(0, -70, 76, EMBER_R[2], 140, 0.4)
    lights.add(0, -40, 30, WHITE, 180, 0.14)
    ps.burst(FLAME, 0, -36, 18, (60, 220), (0.1, 0.18), size=(4.0, 7.5), ramp=WHITE_EMBER)
    for i in range(80):                                                         # 혀: 발밑에서 위로 살짝 휘며 (어퍼컷 궤적)
        d = rng.range(0.0, 0.12)
        k = rng.range(0.0, 1.0)
        x0 = -10 + 18 * k
        sp = rng.range(0.15, 1.0) * H * 5.0
        ps.spawn(FLAME, x0 + rng.range(-6, 6), -4 - 30 * k, rng.range(10, 60), -sp, rng.range(0.2, 0.4),
                 rng.range(2.6, 6.2) * (1.1 - d * 3), d, ramp=WHITE_EMBER if d < 0.025 else None)
    ps.burst(SPARK, 0, -40, 22, (320, 820), (0.24, 0.5), spread=0.9, aim=-math.pi / 2 + 0.15)
    ps.burst(SHARD, 0, -40, 8, (200, 460), (0.3, 0.46), spread=1.2, aim=-math.pi / 2, size=(1.0, 2.0))
    ps.burst(EMBER, 0, -120, 16, (40, 150), (0.4, 0.66), delay=(0.14, 0.28))
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            u = t[0] + 0.02
            if u < 0.32:
                k = 1.0 - u / 0.32
                h = H * out_expo(min(1.0, u / 0.1))
                for f_ in (0.2, 0.55, 0.9):
                    p.glow(4 * f_, -h * f_, 36, EMBER_R[2], 60 * k)
            ps.draw(p)
            lights.draw(p)
    return F()


Y3 = {
    'plunge-pipe': (dict(size=[300, 120], origin=[150, 100], duration=0.6, fps=30, options=dict(seed=301, reach=128)), pipe_plunge_create),
    'plunge-gauntlet': (dict(size=[200, 250], origin=[100, 232], duration=0.56, fps=30, options=dict(seed=302, height=200)),
                        gauntlet_plunge_create),
    'plunge-pistol': (dict(size=[300, 180], origin=[150, 160], duration=0.46, fps=30, options=dict(seed=303, shots=11)), pistol_plunge_create),
    'exec-uppercut': (dict(size=[160, 290], origin=[80, 270], duration=0.5, fps=30, options=dict(seed=304, height=230)), uppercut_create),
    'seed-pop': (dict(size=[96, 96], origin=[48, 52], duration=0.5, fps=30, options=dict(ramp='mint', seed=305, k=0.5)), make_fx2.blast_create),
}


def main(argv):
    make_fx2.EFFECTS.update(Y3)
    names = [a for a in argv if not a.startswith('--')] or list(Y3)
    make_fx2.main(names + [a for a in argv if a.startswith('--')])


if __name__ == '__main__':
    main(sys.argv[1:])
