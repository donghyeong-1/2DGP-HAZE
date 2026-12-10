"""W2 (2026-12-10) 원형의 검 증강 이펙트: N-00의 검 비 착탄(origin-rain-impact)·감옥 닫힘(origin-prison-close)의 말을 주인공 크기로
다시 굽는다 (N-00 쪽은 보스 크기라 주인공 진화에 그대로 쓰면 보스 기술처럼 보인다). 색은 같은 진홍 띠(ruby·garnet).
검 자체는 게임이 주인공 검 그림(blades_blade_XX)으로 그린다: 시트는 닿는 순간의 빛·결정 조각·금만.

  python tools/make_fx2.py --look blades-rain       # 모아 보기 (shots/fx/<이름>.png)
  python tools/make_fx2.py --w2                     # 전부 굽기

  blades-rain     검 비 한 자루가 땅에 꽂힘 (기준점 = 꽂힌 자리 바닥): 흰 X -> 위로 V자 결정 조각 -> 바닥을 따라 짧은 금 -> 낮은 먼지
  blades-prison   검 감옥이 닫힘 (기준점 = 갇힌 적 가운데): 여섯 갈래 결정 그림자가 조여 듦 -> 흰 X -> 진홍 불덩이·조각이 바깥으로
"""
import math

import fx_o3_origin as O

M = None
TAU = math.tau
WHITE = (255, 255, 255)
W2_NAMES = ('blades-rain', 'blades-prison')


# ----- 검 비 착탄 (N-00 _rain의 0.6배): 꽂힌 자리 흰 X -> 양옆 위로 튀는 결정 조각 -> 바닥을 달리는 짧은 금 -> 낮은 먼지 -----
def _rain_setup(ps, lights, rng, R, o):
    k = O._K()
    D = M.RAMPS['dust']
    G = M.RAMPS['garnet']
    for side in (-1, 1):
        ps.burst(k['SHARD'], side * 1.5, -2, 4, (80, 190), (0.2, 0.32), spread=0.7, aim=-math.pi / 2 + side * rng.range(0.4, 0.7),
                 size=(0.5, 0.9), ramp=G)
        ps.burst(k['FLAME'], side * 2, -1, 4, (70, 170), (0.08, 0.16), spread=0.3, aim=math.pi if side < 0 else 0.0,
                 size=(0.8, 1.5), up=6, ramp=O._hot(R))
        ps.spawn(k['PUFF'], side * rng.range(4, 9), -1, side * rng.range(40, 90), -rng.range(4, 14), rng.range(0.18, 0.26),
                 rng.range(0.35, 0.5), ramp=D)
    ps.burst(k['SPARK'], 0, -2, 7, (120, 300), (0.12, 0.26), spread=1.3, aim=-math.pi / 2)
    lights.add(0, -5, 20, R[2], 120, 0.22)
    cracks = []
    for side in (-1, 1):
        pts, xx, yy = [(0.0, 0.0)], 0.0, 0.0
        for _ in range(6):
            xx += side * rng.range(1.5, 3.0)
            yy = max(-1.0, min(1.0, yy + rng.range(-0.6, 0.6)))
            pts.append((xx, yy))
        cracks.append(pts)
    return dict(cracks=cracks)


def _rain_draw(p, u, R, o, x):
    if u < 0.07:
        O._glint(p, 0, -4, 10 * (1 - u / 0.07) + 4, WHITE, 1.3)
    if u < 0.3:
        grow = O._oe(u / 0.1)
        hot = R[3] if u < 0.12 else R[2] if u < 0.22 else R[1]
        for pts in x['cracks']:
            m = max(2, int(len(pts) * grow))
            for (x0, y0), (x1, y1) in zip(pts[:m], pts[1:m]):
                fade = 1.0 if u < 0.16 else 1 - (u - 0.16) / 0.14   # 끝은 조각나며 사라진다
                p.line(x0, y0 + 0.5, x1, y1 + 0.5, R[0], 1.6, a=fade)
                p.line(x0, y0, x1, y1, hot, 1.2, a=fade)
                p.glow_line(x0, y0, x1, y1, 4, R[2], 50 * (1 - u / 0.3))


# ----- 감옥 닫힘 (N-00 _prison의 0.6배, 그림자 열둘 -> 여섯: 주인공 검 수) -----
def _prison_setup(ps, lights, rng, R, o):
    k = O._K()
    ps.burst(k['FLAME'], 0, 0, 26, (30, 170), (0.1, 0.26), size=(1.2, 2.8), delay=(0.13, 0.16), ramp=O._hot(R))
    ps.burst(k['FLAME'], 0, 0, 10, (10, 50), (0.08, 0.14), size=(2.4, 3.6), delay=(0.13, 0.14), ramp=[WHITE] * 4 + [R[3]])
    ps.burst(k['SHARD'], 0, 0, 14, (110, 250), (0.2, 0.32), size=(0.5, 1.0), delay=(0.13, 0.15), ramp=M.RAMPS['garnet'])
    ps.burst(k['SPARK'], 0, 0, 10, (150, 340), (0.14, 0.26), delay=(0.13, 0.15))
    ps.burst(k['MOTE'], 0, 0, 8, (30, 90), (0.25, 0.4), delay=(0.16, 0.2))
    jit = [rng.range(-0.18, 0.18) for _ in range(6)]
    return dict(jit=jit)


def _prison_draw(p, u, R, o, x):
    n = 6
    v = u / 0.13
    if v < 1:
        r_out = 58 * (1 - O._oe(v) * 0.82)
        for i in range(n):
            a = TAU * i / n + 0.26 + x['jit'][i]
            c, s = math.cos(a), math.sin(a)
            O._shard(p, c * (r_out + 18), s * (r_out + 18), c * r_out, s * r_out, 5, R, 0.0)
            p.glow_line(c * (r_out + 16), s * (r_out + 16), c * r_out, s * r_out, 4, R[2], 35)
    w = (u - 0.13) / 0.22
    if 0 <= w < 1:
        p.glow(0, 0, 34, R[2], 120 * (1 - w))                 # 빛은 닫히는 순간부터 (모이는 동안 둥근 빛이 원반처럼 보였다)
        if w < 0.22:
            O._glint(p, 0, 0, 16 * (1 - w / 0.22) + 6, WHITE, 1.8)
        if w < 0.6:                                          # 결정 가시는 짧게 (몸통은 불덩이 입자가 맡는다)
            O._spikes(p, 0, 0, 6, 3 + 10 * w, 14 + 18 * O._oe(w), 6 * (1 - 0.4 * w), R, w / 0.6, seed=5.0)


def register(mod):
    global M
    M = mod
    _simple = mod._simple
    mod.EFFECTS['blades-rain'] = (dict(size=[60, 44], origin=[30, 38], duration=0.34, fps=30,
                                       options=dict(ramp='ruby', seed=751, ground=0)), _simple(_rain_setup, _rain_draw))
    mod.EFFECTS['blades-prison'] = (dict(size=[150, 150], origin=[75, 75], duration=0.42, fps=30,
                                         options=dict(ramp='ruby', seed=752)), _simple(_prison_setup, _prison_draw))
