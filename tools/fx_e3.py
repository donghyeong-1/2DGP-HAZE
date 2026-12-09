"""E3 (2026-12-10) 보스 공격 이펙트·터지는 적 폭발: tools/make_fx2.py에 레시피를 더한다 (haze-fx 절차, code-drawn, 이미지 모델 없음).

  python tools/make_fx2.py --look crasher-swing cart-blast     # 모아 보기 (shots/fx/<이름>.png)
  python tools/make_fx2.py --e3                               # E3 이펙트 전부를 게임 파일로 굽는다

사용자 지적(12/10): "파이썬 코드로 쭈욱 이은 듯한 이펙트가 너무 별로". 그래서 여기 있는 것은 모두
- 같은 굵기의 곧은 선, 같은 간격으로 늘어선 모양, 민짜 면을 쓰지 않는다 (금은 끝으로 가늘어지고 꺾이며, 고리는 불덩이 입자로).
- 보스마다 재질이 다르다: 크래셔 = 녹은 쇳물·불티·무거운 쇳덩이, 문지기 = 방패 쇠·흙먼지, 아크 = 결정 조각·청록 헤이즈.
- 네 박자: 출발(힘이 터지는 순간) -> 지나감(스미어) -> 닿음(충격·파편·먼지) -> 여운(잔불·연기·식어 가는 금).
폭발은 오므라듦(한 장) -> 흰 덩어리 -> 찢긴 불덩이 혀와 밝은 심 -> 파편·불티 -> 흩어지는 검은 연기, 바닥 그을음은 따로 바닥에 둔다.
"""
import math

import numpy as np

M = None          # make_fx2 모듈 (register에서 받는다)

E3_NAMES = ('crasher-swing', 'crasher-swing-s', 'crasher-heave', 'crasher-stomp', 'crasher-land', 'crasher-takeoff',
            'rubble-impact', 'scrap-impact', 'gk-slam', 'gk-charge-dust', 'gk-takeoff', 'gk-wall',
            'ark-cast', 'ark-cast-violet', 'ark-cast-solar',
            'cart-blast', 'volatile-blast', 'blast-scorch', 'blast-warn-cart', 'blast-warn-volatile')

TAU = math.tau
WHITE = (255, 255, 255)

CART_DELAY = 0.45            # src/enemy_kinds.CART_DEATH_DELAY와 같다 (예고 시트 길이)
VOLATILE_DELAY = 0.6         # config.ELITE_BURST_DELAY와 같다
BLAST_R = 85                 # 폭발 반경 170px = 85도트 (수레 blast_r, config.ELITE_BURST_RADIUS)


def _hex(*cs):
    return [M.fx.hexc(c) for c in cs]


def register(mod):
    global M
    M = mod
    R = mod.RAMPS
    _simple = mod._simple
    E = mod.EFFECTS
    R.setdefault('solar', _hex('#5a3e0a', '#c08a1c', '#ffd75a', '#fff6c8', '#ffffff'))
    R.setdefault('frost', _hex('#1c2452', '#3c56a8', '#8eb2f2', '#dfeaff', '#ffffff'))
    # 크래셔 휘두르기 (shade 색 띠 5단: 어두운 쇳빛 -> 녹은 쇳물 흰빛)
    R.setdefault('molten', _hex('#3a1210', '#8e2a1c', '#e8682a', '#ffc66a', '#fff6de'))
    E['crasher-swing'] = (dict(size=[200, 150], origin=[70, 128], duration=0.32, fps=30,
                               options=dict(ramp='molten', seed=401, k=1.0, up=False)), _simple(_swing_setup, _swing_draw))
    E['crasher-swing-s'] = (dict(size=[170, 130], origin=[60, 112], duration=0.28, fps=30,
                                 options=dict(ramp='molten', seed=402, k=0.82, up=False)), _simple(_swing_setup, _swing_draw))
    E['crasher-heave'] = (dict(size=[150, 140], origin=[60, 104], duration=0.3, fps=30,
                               options=dict(ramp='molten', seed=403, k=0.8, up=True)), _simple(_swing_setup, _swing_draw))
    E['crasher-stomp'] = (dict(size=[300, 170], origin=[150, 152], duration=0.95, fps=30,
                               options=dict(ramp='blaze', seed=404, k=1.0, land=False, ground=0)), _simple(_stomp_setup, _stomp_draw))
    E['crasher-land'] = (dict(size=[340, 190], origin=[170, 172], duration=1.0, fps=30,
                              options=dict(ramp='blaze', seed=405, k=1.2, land=True, ground=0)), _simple(_stomp_setup, _stomp_draw))
    E['crasher-takeoff'] = (dict(size=[170, 90], origin=[85, 80], duration=0.5, fps=30,
                                 options=dict(ramp='blaze', seed=406, kind='crasher', ground=0)), _simple(_takeoff_setup, _takeoff_draw))
    E['rubble-impact'] = (dict(size=[150, 110], origin=[75, 96], duration=0.6, fps=30,
                               options=dict(ramp='ember', seed=407, k=1.0, ground=0)), _simple(_impact_setup, _impact_draw))
    E['scrap-impact'] = (dict(size=[96, 80], origin=[48, 56], duration=0.4, fps=30,
                              options=dict(ramp='ember', seed=408, k=0.55, ground=8)), _simple(_impact_setup, _impact_draw))
    E['gk-slam'] = (dict(size=[250, 150], origin=[110, 134], duration=0.8, fps=30,
                         options=dict(ramp='ember', seed=409, ground=0)), _simple(_gkslam_setup, _gkslam_draw))
    E['gk-charge-dust'] = (dict(size=[96, 52], origin=[60, 48], duration=0.34, fps=30,
                                options=dict(ramp='ember', seed=410)), _simple(_gkdust_setup, _none))
    E['gk-takeoff'] = (dict(size=[170, 90], origin=[85, 80], duration=0.5, fps=30,
                            options=dict(ramp='ember', seed=411, kind='gk', ground=0)), _simple(_takeoff_setup, _takeoff_draw))
    E['gk-wall'] = (dict(size=[130, 150], origin=[96, 76], duration=0.45, fps=30,
                         options=dict(ramp='ember', seed=412)), _simple(_gkwall_setup, _gkwall_draw))
    for name, ramp, seed in (('ark-cast', 'toxic', 413), ('ark-cast-violet', 'violet', 414), ('ark-cast-solar', 'solar', 415)):
        E[name] = (dict(size=[190, 210], origin=[95, 192], duration=0.55, fps=30, options=dict(ramp=ramp, seed=seed)),
                   _simple(_cast_setup, _cast_draw))
    E['cart-blast'] = (dict(size=[250, 250], origin=[125, 140], duration=1.05, fps=30,
                            options=dict(ramp='ember', seed=416, accent='blaze')), _simple(_blast_setup, _blast_draw))
    E['volatile-blast'] = (dict(size=[250, 250], origin=[125, 140], duration=1.05, fps=30,
                                options=dict(ramp='ember', seed=417, accent='haze')), _simple(_blast_setup, _blast_draw))
    E['blast-scorch'] = (dict(size=[180, 40], origin=[90, 30], duration=1.5, fps=30, glow=True,
                              options=dict(ramp='ember', seed=418)), _simple(_scorch_setup, _scorch_draw))
    E['blast-warn-cart'] = (dict(size=[200, 200], origin=[100, 100], duration=CART_DELAY, fps=30,
                                 options=dict(ramp='blaze', seed=419, shrink=0.7, delay=CART_DELAY)), _simple(_warn_setup, _warn_draw))
    E['blast-warn-volatile'] = (dict(size=[200, 200], origin=[100, 100], duration=VOLATILE_DELAY, fps=30,
                                     options=dict(ramp='ember', seed=420, shrink=0.75, delay=VOLATILE_DELAY, accent='haze')),
                                _simple(_warn_setup, _warn_draw))


def _K():
    from fxkit import CHUNK, EMBER, FLAME, MOTE, PUFF, SHARD, SPARK, STREAK  # noqa: F401
    return dict(CHUNK=CHUNK, EMBER=EMBER, FLAME=FLAME, MOTE=MOTE, PUFF=PUFF, SHARD=SHARD, SPARK=SPARK, STREAK=STREAK)


def _oe(t):
    return 1 - 2 ** (-10 * max(0.0, min(1.0, t)))


def _none(p, u, R, o, x):
    pass


def _hash(X, Y, s=0.0):
    """칸마다 고정된 0~1 난수 (numpy). 가장자리를 찢고 구멍을 내는 데 쓴다."""
    v = np.sin(X * 12.9898 + Y * 78.233 + s * 37.719) * 43758.5453
    return v - np.floor(v)


def _metal():
    return _hex('#14171c', '#2a3038', '#4a525c', '#727c88', '#a0a8b2')


def _dusty():     # 흙먼지 (뜨거움 -> 식음 순서의 불덩이 색: 밝은 흙빛 -> 어두운 회갈색)
    return _hex('#f2e6cc', '#dcc8a4', '#bea886', '#9c886c', '#7c6c56', '#5e5244', '#463e34', '#322c26', '#221e1a')


def _smoke():     # 검은 연기 (불덩이 색 순서: 그을린 회색 -> 거의 검정)
    return _hex('#3e3734', '#332d2a', '#2a2522', '#221e1c', '#1b1816', '#151311', '#100e0d', '#0c0a0a', '#080707')


def _hot(R):
    return [WHITE] * 3 + [(255, 240, 210), (255, 206, 130), R[3], R[2], R[1]]


def _crack(rng, x0, side, n, step=(5.0, 9.0), dy=1.6, lim=3.0, slope=0.0):
    """끝으로 가며 가늘어지는 금 하나 (꺾인 점 목록). 옆에서 보는 바닥이라 바닥 윗면(y=0)에서 시작해 바닥 면 안쪽(아래)으로
    지그재그로 파고든다 (바닥 윗면을 따라 길게 그으면 곧은 선 한 줄로 읽혔다). 가로 걸음도 마디마다 들쭉날쭉."""
    pts = [(x0, 0.0)]
    xx, yy = x0, 0.0
    for i in range(n):
        xx += side * rng.range(*step) * (0.5 if i % 3 == 2 else 1.0)
        yy = max(0.0, min(lim * 3.0, yy + rng.range(-dy * 0.6, dy * 1.6) + slope))
        pts.append((xx, yy))
    return pts


def _draw_crack(p, pts, grow, heat, dark, w0=2.6, glow=None, k=0.0):
    """금: 마디마다 굵기가 줄고(끝은 1칸), 어두운 틈 안에 식어 가는 불빛. grow(0~1)만큼 달려 나간다."""
    m = max(2, int(len(pts) * grow + 0.999))
    n = len(pts) - 1
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(pts[:m - 1], pts[1:m])):
        w = max(1.0, w0 * (1 - i / max(1, n)) + 0.6)
        p.line(x0, y0, x1, y1, dark, w + 1.4)
        if heat is not None:
            p.line(x0, y0, x1, y1, heat, max(1.0, w - 0.4))
            if glow is not None and k > 0:
                p.glow_line(x0, y0, x1, y1, 6 + w, glow, k * (1 - i / max(1, n)))


# =====================================================================================================================
# 크래셔 휘두르기 (기준점 = 발밑 가운데, 오른쪽을 본다. k = 크기, up = 아래에서 위로 퍼 올리는 던지기)
#   쇠망치 머리가 어깨를 축으로 큰 호를 그린다: 머리 쪽이 굵고 흰 녹은 쇳물 빛, 꼬리로 가며 가늘고 어둡게 찢어진다 (가장자리는 칸마다 찢김).
#   지나간 자리에서 쇳물 방울과 불티가 바깥으로 튀고, 끝(바닥 앞)에서 짧은 흙먼지. 몸 판정(앞 25~107도트) 안에서 끝난다.
# =====================================================================================================================
def _swing_geom(o):
    k = o['k']
    if o['up']:
        return (6 * k, -58 * k), 46 * k, math.radians(150), math.radians(-38), 16 * k
    return (16 * k, -56 * k), 62 * k, math.radians(-125), math.radians(58), 26 * k


SWEEP = 0.075                # 머리가 호를 다 그리는 시간(초)


def _head_angle(o, t):
    _, _, a0, a1, _ = _swing_geom(o)
    return a0 + (a1 - a0) * _oe(t / SWEEP)


def _swing_setup(ps, lights, rng, R, o):
    k = _K()
    (px, py), L, a0, a1, W = _swing_geom(o)
    sgn = 1 if a1 > a0 else -1
    hot = [WHITE] * 2 + [(255, 236, 196), R[3], R[2], R[1], R[0]]
    METAL = _metal()
    ps.cool_pow = 1.2
    for _ in range(int(26 * o['k'])):                              # 머리가 지나간 자리에서 바깥·앞으로 튀는 불티 (늦게 지나간 쪽이 많다)
        d = SWEEP * rng.range(0.15, 1.0) ** 0.6
        a = _head_angle(o, d)
        r = L + rng.range(-3, 2)
        tx, ty = -math.sin(a) * sgn, math.cos(a) * sgn               # 호를 따라 가는 방향
        sp = rng.range(220, 560) * o['k']
        out = rng.range(0.1, 0.6)
        ps.spawn(k['SPARK'], px + math.cos(a) * r, py + math.sin(a) * r, (tx + math.cos(a) * out) * sp, (ty + math.sin(a) * out) * sp,
                 rng.range(0.14, 0.3), rng.range(1.0, 1.8), delay=d)
    for _ in range(int(9 * o['k'])):                               # 쇳물 방울: 바깥으로 떨어져 나가 식는다
        d = SWEEP * rng.range(0.3, 1.0)
        a = _head_angle(o, d)
        sp = rng.range(140, 320) * o['k']
        ps.spawn(k['FLAME'], px + math.cos(a) * (L + 2), py + math.sin(a) * (L + 2), math.cos(a) * sp - math.sin(a) * sgn * sp * 0.6,
                 math.sin(a) * sp + math.cos(a) * sgn * sp * 0.6, rng.range(0.12, 0.24), rng.range(1.4, 2.6), delay=d, ramp=hot)
    ex, ey = px + math.cos(a1) * L, py + math.sin(a1) * L
    if not o['up']:                                                # 망치 끝이 바닥 앞을 긁는다: 흙먼지·고철 부스러기
        D = M.RAMPS['dust']
        ps.burst(k['MOTE'], ex, -2, int(10 * o['k']), (80, 260), (0.2, 0.36), spread=1.0, aim=-0.3, up=50, delay=(SWEEP, SWEEP + 0.02), ramp=D)
        ps.burst(k['CHUNK'], ex, -3, int(4 * o['k']), (120, 260), (0.3, 0.45), spread=1.2, aim=-0.8, up=60, delay=(SWEEP, SWEEP + 0.02),
                 ramp=METAL)
    else:                                                          # 퍼 올리기: 발치 흙이 같이 딸려 올라간다
        D = M.RAMPS['dust']
        ps.burst(k['MOTE'], px - 10, -2, 10, (90, 240), (0.2, 0.34), spread=0.9, aim=-1.1, up=40, ramp=D)
        ps.burst(k['CHUNK'], px, -3, 4, (160, 300), (0.3, 0.45), spread=0.8, aim=-1.0, up=50, ramp=METAL)
    lights.add((px + ex) / 2, (py + ey) / 2, 46 * o['k'], R[2], 110, 0.2)
    lights.add(ex, ey, 22 * o['k'], R[3], 120, 0.12)
    return dict(px=px, py=py, L=L, a0=a0, a1=a1, W=W, sgn=sgn)


def _swing_draw(p, u, R, o, x):
    t = u
    px, py, L, a0, a1, W, sgn = x['px'], x['py'], x['L'], x['a0'], x['a1'], x['W'], x['sgn']
    head = a0 + (a1 - a0) * _oe(t / SWEEP)
    tail_k = _oe(max(0.0, t - SWEEP * 0.6) / 0.16)                 # 머리가 멈추면 꼬리가 따라와 닫힌다
    span = (a1 - a0) * (0.82 - 0.82 * tail_k) + (head - a0) * 0.18 * (1 - min(1.0, t / SWEEP))
    tail = head - min(abs(head - a0), abs(span)) * sgn
    if abs(head - tail) < 0.05 or t > SWEEP + 0.17:
        return
    age = max(0.0, t - SWEEP) / 0.17                               # 0 막 휘두름 -> 1 사라짐
    seed = o['seed']

    def fn(X, Y):
        dx, dy = X - px, Y - py
        r = np.hypot(dx, dy)
        ang = np.arctan2(dy, dx)
        s = (ang - tail) / (head - tail)                           # 0 꼬리 -> 1 머리
        inside = (s >= 0) & (s <= 1)
        n1 = _hash(np.floor(X / 2), np.floor(Y / 2), seed)
        wob = np.sin(ang * 23 + seed) * 1.2 + np.sin(ang * 9 - t * 30) * 1.4
        outer = L + 1.5 + wob * 0.6
        w = W * (0.18 + 0.82 * np.clip(s, 0, 1) ** 0.8) * (1 - 0.55 * age)
        jag = 0.16 * np.sin(ang * 7.3 + seed) + 0.1 * np.sin(ang * 17.9 - seed * 1.7) + 0.14 * (_hash(np.floor(ang * 40), 0, seed) - 0.5)
        inner = outer - w * (0.82 + jag)
        band = inside & (r <= outer) & (r >= inner)
        band &= n1 > (0.55 - s) * 1.3 + age * 0.9 - 0.25          # 꼬리·사라지는 쪽은 칸마다 찢긴다
        q = (r - inner) / np.maximum(1.0, outer - inner)           # 0 안쪽 -> 1 바깥(망치 머리 궤도)
        idx = np.where(q > 0.72, 4, np.where(q > 0.42, 3, np.where(q > 0.16, 2, 1)))
        idx = idx - (s < 0.45) - (s < 0.18) - int(age * 2.4)
        idx = np.where(band, np.clip(idx, 0, 4), -1)
        return idx

    m = L + W + 4
    p.shade(px - m, py - m, px + m, py + m, fn, R)
    hx, hy = px + math.cos(head) * L, py + math.sin(head) * L      # 망치 머리 자리의 빛
    p.glow(hx, hy, 16 * o['k'], R[3], 130 * (1 - age))
    if t < SWEEP + 0.03:                                           # 머리 앞에 작은 흰 덩이 (닿기 직전의 쇳물 머리)
        p.blob(hx, hy, 4.5 * o['k'], WHITE, seed=seed * 0.1, rough=0.3)


# =====================================================================================================================
# 크래셔 땅 강타·착지 (기준점 = 바닥, k = 크기, land = 도약 착지(직격 반경 210px = 105도트까지 흙먼지 벽))
#   첫 두 장: 바닥에 납작한 흰 쇳물 덩이가 터진다 -> 진한 주황 불길이 돔으로 솟고, 바닥을 따라 불길·흙먼지 띠가 양옆으로 구른다
#   -> 고철 덩이·불티가 튀어 떨어진다 -> 여운: 끝으로 가늘어지는 금이 바닥을 달리고 틈에서 불빛이 0.8초 동안 식는다,
#   잿불이 오르고 검은 연기가 흩어진다. (예전: 일반 quake-blast 별 모양 + dust-land 두 장)
# =====================================================================================================================
def _stomp_setup(ps, lights, rng, R, o):
    k = _K()
    s = o['k']
    D = M.RAMPS['dust']
    METAL = _metal()
    dusty = _dusty()
    smoke = _smoke()
    hot = _hot(R)
    half = 58 * s
    ps.cool_pow = 1.5
    for _ in range(int(20 * s)):                                   # 1) 흰 쇳물 덩이: 바닥에 납작하게 (첫 두세 장)
        ps.spawn(k['FLAME'], rng.range(-18, 18) * s, rng.range(-7, -1), rng.range(-1, 1) * 380 * s, -rng.range(30, 200) * s,
                 rng.range(0.07, 0.14), rng.range(5.0, 8.5) * s, ramp=hot)
    for _ in range(int(30 * s)):                                   # 2) 돔: 위로 솟는 진한 불길 (높이·폭 제각각, 크게 뭉쳐서)
        a = -math.pi / 2 + rng.range(-1.15, 1.15)
        sp = rng.range(0.2, 0.8) * 5 * half * 0.8 * (1 + 0.3 * math.sin(a * 5 + o['seed']))
        ps.spawn(k['FLAME'], rng.range(-14, 14) * s, -3, math.cos(a) * sp * 1.2, math.sin(a) * sp * 1.25, rng.range(0.2, 0.4),
                 rng.range(4.5, 8.5) * s, delay=rng.range(0.0, 0.05))
    for j in range(5):                                             # 2-2) 찢긴 불 혀: 몇 줄기만 길게 (길이·각도 제각각)
        a = -math.pi / 2 + (j - 2) * 0.42 + rng.range(-0.18, 0.18)
        reach = rng.range(0.55, 1.15)
        for i in range(9):
            sp = (260 + 70 * i + rng.range(-25, 25)) * reach * s
            b = a + rng.range(-0.05, 0.05)
            ps.spawn(k['FLAME'], 0, -4, math.cos(b) * sp, math.sin(b) * sp, rng.range(0.16, 0.3), max(1.6, 5.2 - 0.4 * i) * s * reach,
                     delay=0.01 + 0.004 * i, ramp=hot[2:] + [R[0]])
    for side in (-1, 1):                                           # 3) 바닥을 구르는 불길 띠·흙먼지 벽
        for _ in range(int(14 * s)):
            ps.spawn(k['FLAME'], side * rng.range(4, 20) * s, -rng.range(1, 6), side * rng.range(0.35, 1.0) * 5 * half * 1.1,
                     -rng.range(20, 140), rng.range(0.16, 0.32), rng.range(2.8, 5.2) * s, delay=rng.range(0.01, 0.06))
        n_wall = int((22 if o['land'] else 12) * s)
        for _ in range(n_wall):
            sp = rng.range(0.3, 1.0) * 5 * (105 if o['land'] else half) * 1.0
            ps.spawn(k['FLAME'], side * rng.range(8, 26) * s, -rng.range(1, 4), side * sp, -rng.range(120, 420) * (1.2 - sp / 600),
                     rng.range(0.3, 0.55), rng.range(3.6, 6.6) * s, delay=rng.range(0.02, 0.08), ramp=dusty)
        ps.burst(k['MOTE'], side * 12 * s, -2, int(10 * s), (140, 420 * s), (0.25, 0.45), spread=0.5, aim=0 if side > 0 else math.pi, up=60,
                 ramp=D)
    ps.burst(k['CHUNK'], 0, -6, int(12 * s), (200, 480 * s), (0.45, 0.8), spread=2.3, aim=-math.pi / 2, up=90, size=(2.0, 3.2), ramp=METAL)
    ps.burst(k['CHUNK'], 0, -6, int(6 * s), (160, 380 * s), (0.35, 0.6), spread=2.5, aim=-math.pi / 2, up=60, size=(1.5, 2.5))
    ps.burst(k['SPARK'], 0, -6, int(24 * s), (280, 720 * s), (0.22, 0.5), spread=2.5, aim=-math.pi / 2, size=(1.0, 1.8))
    if o['land']:                                                  # 착지: 내리꽂힌 무게로 고철이 아래로·옆으로 더 많이
        ps.burst(k['CHUNK'], 0, -3, 10, (260, 560), (0.4, 0.7), spread=0.6, aim=0.0, up=120, size=(2.0, 3.0), ramp=METAL)
        ps.burst(k['CHUNK'], 0, -3, 10, (260, 560), (0.4, 0.7), spread=0.6, aim=math.pi, up=120, size=(2.0, 3.0), ramp=METAL)
    for _ in range(int(10 * s)):                                   # 4) 여운: 검은 연기가 늦게 피어올라 흩어진다
        ps.spawn(k['FLAME'], rng.range(-40, 40) * s, -rng.range(4, 16) * s, rng.range(-50, 50), -rng.range(40, 110),
                 rng.range(0.5, 0.8), rng.range(4.0, 7.5) * s, delay=rng.range(0.14, 0.3), ramp=smoke)
    ps.burst(k['EMBER'], 0, -14 * s, int(16 * s), (30, 140), (0.5, 0.85), spread=2.6, aim=-math.pi / 2, delay=(0.12, 0.3))
    lights.add(0, -10 * s, 40 * s, R[3], 160, 0.12)
    lights.add(0, -18 * s, 82 * s, R[2], 100, 0.4)
    cracks = []
    for side in (-1, 1):
        for b in range(3):
            n = (int(8 * s) if b == 0 else int(rng.range(3, 6) * s))
            x0 = side * rng.range(3, 10 + 16 * b) * s
            cracks.append(_crack(rng, x0, side, n, step=(3.5 * s, 7.0 * s), dy=2.6, lim=3.4))
    return dict(cracks=cracks)


def _stomp_draw(p, u, R, o, x):
    grow = _oe(u / 0.16)
    if u < 0.7:                                                    # 금: 흰빛 -> 노랑 -> 주황 -> 검붉음, 마지막엔 어두운 틈만 남았다 부서진다
        heat = R[4] if u < 0.1 else R[3] if u < 0.22 else R[2] if u < 0.36 else R[1] if u < 0.5 else None
        a = 1.0 if u < 0.5 else 1.0 - (u - 0.5) / 0.2
        for i, pts in enumerate(x['cracks']):
            if a < 1.0:
                m = max(2, int(len(pts) * a + 0.5))
                pts = pts[:m]
            _draw_crack(p, pts, grow, heat, R[0], w0=2.8 * o['k'], glow=R[2], k=90 * max(0.0, 1 - u / 0.5))


# ----- 이륙 (크래셔 도약·돌진 출발, 문지기 뛰어오르기·돌진 출발. 기준점 = 발밑) -----
#   발이 바닥을 박차는 순간: 발밑 흙먼지가 납작한 고리로 퍼지며 일어나고, 크래셔는 쇳물 불티가 뒤·아래로 튄다,
#   문지기는 굵은 흙덩이·돌 부스러기가 위로 튄다. 작은 금 두 줄.
def _takeoff_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    dusty = _dusty()
    METAL = _metal()
    for side in (-1, 1):
        for _ in range(16):
            sp = rng.range(160, 460)
            ps.spawn(k['FLAME'], side * rng.range(6, 18), -rng.range(1, 4), side * sp, -rng.range(40, 200) * (1.1 - sp / 600),
                     rng.range(0.24, 0.42), rng.range(2.2, 4.2), delay=rng.range(0.0, 0.04), ramp=dusty)
        ps.burst(k['MOTE'], side * 10, -2, 8, (120, 340), (0.2, 0.36), spread=0.5, aim=0 if side > 0 else math.pi, up=40, ramp=D)
    for _ in range(8):                                             # 박찬 자리에서 흰 흙먼지 덩이
        ps.spawn(k['FLAME'], rng.range(-14, 14), -rng.range(1, 4), rng.range(-90, 90), -rng.range(30, 120), rng.range(0.08, 0.14),
                 rng.range(3.5, 5.5), ramp=[WHITE] * 2 + dusty[:5])
    if o['kind'] == 'crasher':
        ps.burst(k['SPARK'], 0, -3, 16, (240, 560), (0.16, 0.34), spread=2.4, aim=-math.pi / 2, size=(1.0, 1.6))
        ps.burst(k['CHUNK'], 0, -3, 6, (160, 340), (0.3, 0.5), spread=2.0, aim=-math.pi / 2, up=60, ramp=METAL)
        lights.add(0, -6, 30, R[2], 110, 0.18)
    else:
        ps.burst(k['CHUNK'], 0, -3, 10, (160, 380), (0.32, 0.55), spread=1.8, aim=-math.pi / 2, up=80, size=(1.5, 2.6), ramp=dusty[2:7])
        ps.burst(k['SPARK'], 0, -3, 6, (200, 420), (0.12, 0.24), spread=2.0, aim=-math.pi / 2)
        lights.add(0, -6, 26, R[2], 70, 0.14)
    cracks = [_crack(rng, side * rng.range(3, 6), side, int(rng.range(4, 7)), step=(4, 7), dy=1.1, lim=2) for side in (-1, 1)]
    return dict(cracks=cracks)


def _takeoff_draw(p, u, R, o, x):
    if u < 0.4:
        heat = (R[3] if u < 0.1 else R[2] if u < 0.22 else None) if o['kind'] == 'crasher' else None
        a = 1.0 if u < 0.3 else 1 - (u - 0.3) / 0.1
        for pts in x['cracks']:
            _draw_crack(p, pts[:max(2, int(len(pts) * a + 0.5))], _oe(u / 0.1), heat, (40, 30, 26), w0=1.8)


# ----- 떨어진 고철 (rubble-impact, 기준점 = 바닥, 판정 60px = 30도트) / 던진 고철이 닿음 (scrap-impact, k 작게) -----
#   쇳덩이가 부서진다: 납작한 흰 불꽃이 한 장 -> 쇳조각이 위·옆으로 튀어 바닥에서 튀고, 흙먼지가 기둥처럼 오르다 퍼진다
#   -> 연기 몇 덩이가 남아 흩어진다. 작은 금 둘.
def _impact_setup(ps, lights, rng, R, o):
    k = _K()
    s = o['k']
    D = M.RAMPS['dust']
    dusty = _dusty()
    METAL = _metal()
    smoke = _smoke()
    hot = _hot(R)
    ps.cool_pow = 1.3
    for _ in range(int(10 * s) + 3):
        ps.spawn(k['FLAME'], rng.range(-12, 12) * s, rng.range(-5, -1), rng.range(-220, 220) * s, -rng.range(20, 140) * s,
                 rng.range(0.06, 0.12), rng.range(3.0, 5.2) * s, ramp=hot)
    for _ in range(int(26 * s) + 4):                               # 흙먼지 기둥·옆 벽
        a = -math.pi / 2 + rng.range(-1.3, 1.3)
        sp = rng.range(120, 420) * s
        ps.spawn(k['FLAME'], rng.range(-10, 10) * s, -rng.range(1, 5), math.cos(a) * sp * 1.3, math.sin(a) * sp, rng.range(0.24, 0.46),
                 rng.range(2.4, 4.6) * s, delay=rng.range(0.0, 0.05), ramp=dusty)
    ps.burst(k['CHUNK'], 0, -4, int(14 * s) + 2, (180, 460 * s), (0.4, 0.7), spread=2.4, aim=-math.pi / 2, up=100, size=(1.6, 3.0),
             ramp=METAL)
    ps.burst(k['SPARK'], 0, -4, int(16 * s) + 3, (220, 560 * s), (0.16, 0.36), spread=2.6, aim=-math.pi / 2, size=(1.0, 1.6))
    ps.burst(k['MOTE'], 0, -2, int(12 * s), (100, 300), (0.2, 0.4), spread=2.8, aim=-math.pi / 2, up=40, ramp=D)
    for _ in range(int(4 * s) + 1):
        ps.spawn(k['FLAME'], rng.range(-16, 16) * s, -rng.range(6, 14) * s, rng.range(-30, 30), -rng.range(30, 80),
                 rng.range(0.3, 0.45), rng.range(3.0, 5.0) * s, delay=rng.range(0.1, 0.18), ramp=smoke)
    lights.add(0, -6 * s, 30 * s, R[3], 130, 0.12)
    lights.add(0, -10 * s, 50 * s, R[2], 80, 0.28)
    cracks = [] if o.get('ground', 0) else [_crack(rng, side * rng.range(3, 6), side, int(rng.range(4, 7)), step=(4, 7), dy=1.2, lim=2)
                                            for side in (-1, 1)]
    return dict(cracks=cracks)


def _impact_draw(p, u, R, o, x):
    if x['cracks'] and u < 0.5:
        heat = R[3] if u < 0.1 else R[2] if u < 0.24 else None
        for pts in x['cracks']:
            _draw_crack(p, pts, _oe(u / 0.1), heat, (40, 30, 26), w0=2.0, glow=R[2], k=60 * max(0.0, 1 - u / 0.3))


# =====================================================================================================================
# 문지기 방패 내려찍기 (기준점 = 방패 끝이 닿는 바닥, 오른쪽이 앞)
#   방패 모서리가 바닥을 찍는다: 세로로 흰 쇠 불꽃이 한 장 (덩이 셋이 위로 줄어든다) -> 쇠 불티가 앞·위로 부채처럼 긁혀 나가고
#   흙먼지 벽이 앞쪽은 크게, 뒤쪽은 작게 치솟는다 -> 돌·쇳조각이 떨어지고 -> 흙먼지가 천천히 내려앉는다 (여운). 금은 앞으로 길게.
# =====================================================================================================================
def _gkslam_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    dusty = _dusty()
    METAL = _metal()
    pale = [WHITE] * 2 + [(255, 246, 220), (255, 222, 160), R[3], R[2]]
    ps.cool_pow = 1.2
    for _ in range(14):                                            # 방패 모서리의 흰 충격 (납작)
        ps.spawn(k['FLAME'], rng.range(-10, 14), rng.range(-6, -1), rng.range(-120, 240), -rng.range(10, 90), rng.range(0.06, 0.11),
                 rng.range(3.0, 5.4), ramp=pale)
    for side, n, reach in ((1, 46, 1.0), (-1, 22, 0.55)):          # 흙먼지 벽 (앞이 크다)
        for _ in range(n):
            sp = rng.range(0.25, 1.0) * 520 * reach
            ps.spawn(k['FLAME'], side * rng.range(4, 20), -rng.range(1, 5), side * sp, -rng.range(150, 460) * (1.15 - sp / 640),
                     rng.range(0.32, 0.6), rng.range(2.6, 5.0) * (0.7 + 0.3 * reach), delay=rng.range(0.0, 0.07), ramp=dusty)
        ps.burst(k['MOTE'], side * 10, -2, int(14 * reach), (140, 420), (0.25, 0.45), spread=0.5, aim=0 if side > 0 else math.pi, up=50,
                 ramp=D)
    for i in range(30):                                            # 쇠 불티: 앞·위로 부채 (긁힌 방패 모서리). 각도는 고르게 나눈 뒤 흔든다
        a = -1.5 + 1.45 * (i + rng.range(0, 1)) / 30
        sp = rng.range(180, 820) * (0.6 + 0.4 * rng.range(0, 1))
        ps.spawn(k['SPARK'], rng.range(-2, 8), -rng.range(1, 10), math.cos(a) * sp, math.sin(a) * sp, rng.range(0.12, 0.46),
                 rng.range(0.8, 2.0), delay=rng.range(0.0, 0.06), ramp=pale[1:])
    ps.burst(k['CHUNK'], 6, -4, 14, (180, 460), (0.45, 0.75), spread=1.9, aim=-1.1, up=90, size=(1.6, 3.0), ramp=dusty[2:7])
    ps.burst(k['CHUNK'], 6, -4, 6, (160, 380), (0.4, 0.65), spread=1.6, aim=-1.3, up=70, size=(1.6, 2.6), ramp=METAL)
    for _ in range(9):                                             # 여운: 흙먼지 구름이 늦게 내려앉는다 (천천히 커지며 옅어짐)
        ps.spawn(k['FLAME'], rng.range(-20, 70), -rng.range(8, 30), rng.range(-30, 60), -rng.range(0, 30), rng.range(0.45, 0.7),
                 rng.range(4.0, 7.0), delay=rng.range(0.16, 0.3), ramp=dusty[3:])
    lights.add(4, -10, 34, R[3], 150, 0.12)
    lights.add(20, -14, 70, R[2], 90, 0.34)
    cracks = [_crack(rng, rng.range(2, 8), 1, int(rng.range(6, 9)), step=(4, 8), dy=2.4, lim=3.2) for _ in range(2)]
    cracks += [_crack(rng, -rng.range(2, 5), -1, int(rng.range(3, 5)), step=(3, 6), dy=2.0, lim=2.4) for _ in range(2)]
    return dict(cracks=cracks)


def _gkslam_draw(p, u, R, o, x):
    if u < 0.09:                                                   # 방패 모서리의 세로 흰 쇠 불꽃 (덩이 셋, 위로 작아진다)
        f = 1.0 if u < 0.055 else 0.6
        p.blob(2, -6, 8 * f, WHITE, seed=0.7, rough=0.3)
        p.blob(1, -17 * f, 5.5 * f, WHITE, seed=1.9, rough=0.35)
        p.blob(3, -27 * f, 3.2 * f, (255, 240, 200), seed=3.1, rough=0.4)
    if u < 0.6:
        heat = R[4] if u < 0.08 else R[3] if u < 0.2 else R[2] if u < 0.34 else None
        a = 1.0 if u < 0.42 else 1 - (u - 0.42) / 0.18
        for pts in x['cracks']:
            _draw_crack(p, pts[:max(2, int(len(pts) * a + 0.5))], _oe(u / 0.14), heat, (40, 32, 26), w0=2.4, glow=R[2],
                        k=70 * max(0.0, 1 - u / 0.3))


# ----- 문지기 돌진 흙먼지 (오른쪽으로 달린다, 기준점 = 뒤꿈치 바닥): 낮게 밀려나는 흙먼지 덩이, 방패 끝이 긁는 쇠 불티 몇 개 -----
def _gkdust_setup(ps, lights, rng, R, o):
    k = _K()
    D = M.RAMPS['dust']
    dusty = _dusty()
    for _ in range(7):
        ps.spawn(k['FLAME'], rng.range(-8, 4), -rng.range(1, 5), -rng.range(100, 260), -rng.range(20, 90), rng.range(0.18, 0.3),
                 rng.range(2.2, 4.0), delay=rng.range(0.0, 0.03), ramp=dusty[1:])
    ps.burst(k['MOTE'], -4, -2, 6, (60, 200), (0.14, 0.26), spread=0.6, aim=math.pi + 0.25, up=30, ramp=D)
    ps.burst(k['CHUNK'], 0, -2, 2, (100, 220), (0.2, 0.32), spread=0.8, aim=math.pi + 0.5, up=90, ramp=dusty[3:8])
    if rng.chance(0.7):
        ps.burst(k['SPARK'], 18, -2, 3, (200, 380), (0.1, 0.2), spread=0.8, aim=math.pi + 0.3, up=40)
    lights.add(0, -4, 14, R[2], 30, 0.12)


# ----- 문지기 돌진이 벽에 막힘 (기준점 = 방패가 닿은 벽 면, 오른쪽 벽) -----
#   방패가 벽을 들이받는다: 벽 면에 세로로 흰 쇠 불꽃 -> 쇠 불티가 왼쪽으로 튀고 벽을 따라 위아래로 금이 간다
#   -> 벽에서 떨어진 돌 부스러기·흙먼지가 바닥으로 쏟아진다.
def _gkwall_setup(ps, lights, rng, R, o):
    k = _K()
    dusty = _dusty()
    METAL = _metal()
    pale = [WHITE] * 2 + [(255, 246, 220), (255, 222, 160), R[3], R[2]]
    for _ in range(14):
        ps.spawn(k['FLAME'], -rng.range(0, 6), rng.range(-34, 34), -rng.range(40, 200), rng.range(-40, 40), rng.range(0.05, 0.1),
                 rng.range(3.0, 5.0), ramp=pale)
    ps.burst(k['SPARK'], -2, 0, 26, (260, 680), (0.16, 0.4), spread=2.0, aim=math.pi, up=60, size=(1.0, 1.8), ramp=pale[1:])
    ps.burst(k['CHUNK'], -2, -10, 10, (120, 320), (0.4, 0.65), spread=1.6, aim=math.pi, up=60, size=(1.5, 2.6), ramp=dusty[2:7])
    ps.burst(k['CHUNK'], -2, 0, 4, (120, 280), (0.35, 0.55), spread=1.4, aim=math.pi, up=40, ramp=METAL)
    for _ in range(14):                                            # 벽에서 쏟아지는 흙먼지
        ps.spawn(k['FLAME'], -rng.range(2, 14), rng.range(-30, 20), -rng.range(30, 160), rng.range(40, 220), rng.range(0.28, 0.48),
                 rng.range(2.4, 4.4), delay=rng.range(0.02, 0.1), ramp=dusty)
    lights.add(-8, 0, 40, R[3], 130, 0.14)
    cracks = []
    for sgn, n in ((-1, int(rng.range(4, 6))), (1, int(rng.range(3, 5))), (-1, 2)):     # 벽을 타는 금: 위아래로 지그재그, 길이 제각각
        pts, xx, yy = [(0.0, 0.0)], 0.0, 0.0
        for i in range(n):
            xx = min(16.0, xx + rng.range(0.5, 4.5))                  # 벽 면 안쪽(오른쪽)으로 파고든다 (벽 면을 따라 곧게 그으면 선 한 줄로 읽힌다)
            yy += sgn * rng.range(2, 8)
            pts.append((xx, yy))
        cracks.append(pts)
    return dict(cracks=cracks)


def _gkwall_draw(p, u, R, o, x):
    if u < 0.07:
        p.blob(-3, 0, 9, WHITE, seed=0.4, rough=0.35)
        p.blob(-2, -13, 5, WHITE, seed=2.2, rough=0.4)
        p.blob(-2, 12, 5.5, WHITE, seed=3.6, rough=0.4)
    if u < 0.36:
        heat = R[3] if u < 0.08 else R[2] if u < 0.16 else None
        a = 1.0 if u < 0.24 else 1 - (u - 0.24) / 0.12
        for pts in x['cracks']:
            _draw_crack(p, pts[:max(2, int(len(pts) * a + 0.5))], _oe(u / 0.12), heat, (40, 32, 26), w0=2.2)


# =====================================================================================================================
# 아크 시전 (흡수 파동·과충전 파동·오염 장판·결정 벽을 내는 순간. 기준점 = 발밑, 몸 가운데는 37도트 위)
#   손을 든 가슴 앞에서 흰 결정 빛이 한 장 -> 서리 결정 조각이 사방으로 돌며 흩어지고, 시전 색(청록·보라·노란 흰빛) 헤이즈가
#   몸 둘레에 납작한 고리로 번져 나간다 (작은 불덩이, 각도 무작위) -> 발밑에서 헤이즈 기둥이 짧게 솟고 -> 알갱이가 떠올라 사라진다.
# =====================================================================================================================
def _cast_setup(ps, lights, rng, R, o):
    k = _K()
    F = M.RAMPS['frost']
    cy = -40
    glint = [WHITE] * 3 + [R[3], R[2], R[1]]
    for _ in range(12):                                            # 가슴 앞 흰 결정 빛
        ps.spawn(k['FLAME'], rng.range(-8, 8), cy + rng.range(-10, 10), rng.range(-160, 160), rng.range(-160, 160), rng.range(0.06, 0.12),
                 rng.range(3.0, 5.4), ramp=glint)
    ps.burst(k['SHARD'], 0, cy, 22, (180, 520), (0.32, 0.55), up=40, size=(0.8, 1.8), delay=(0.0, 0.03), ramp=F)
    for _ in range(110):                                           # 헤이즈 고리: 납작하게 번진다 (각도 무작위, 속도 비슷하게)
        a = rng.range(0, TAU)
        sp = rng.range(220, 470) * (1.0 + 0.25 * math.sin(a * 3 + o['seed']))
        ps.spawn(k['FLAME'], math.cos(a) * 8, cy + math.sin(a) * 4 + rng.range(-4, 4), math.cos(a) * sp,
                 math.sin(a) * sp * rng.range(0.25, 0.55) - rng.range(0, 60), rng.range(0.14, 0.32), rng.range(1.0, 3.0),
                 delay=rng.range(0.02, 0.07))
    for _ in range(26):                                            # 발밑 헤이즈 기둥 (높이 제각각)
        ps.spawn(k['FLAME'], rng.range(-14, 14), -rng.range(0, 6), rng.range(-30, 30), -rng.range(200, 560), rng.range(0.16, 0.32),
                 rng.range(2.0, 3.8), delay=rng.range(0.03, 0.09))
    ps.burst(k['MOTE'], 0, cy, 18, (60, 220), (0.35, 0.6), up=80, delay=(0.05, 0.2))
    ps.burst(k['EMBER'], 0, -10, 12, (20, 90), (0.4, 0.6), spread=2.4, aim=-math.pi / 2, delay=(0.1, 0.25))
    lights.add(0, cy, 34, WHITE, 120, 0.1)
    lights.add(0, cy, 74, R[2], 100, 0.36)
    return {}


def _cast_draw(p, u, R, o, x):
    if u < 0.07:
        f = 1.0 if u < 0.04 else 0.55
        p.blob(0, -40, 7 * f, WHITE, seed=o['seed'] * 0.3, rough=0.4)
        for a, ln in ((-1.35, 16), (0.3, 11), (2.1, 13), (3.6, 9)):  # 결정 가시 넷 (길이·각도 제각각)
            p.needle(0, -40, math.cos(a) * ln * f, -40 + math.sin(a) * ln * f, R[3], 2.6 * f, tip=WHITE)


# =====================================================================================================================
# 터지는 적 폭발 (수레 cart-blast / 폭발 정예 volatile-blast. 기준점 = 몸 가운데, 반경 170px = 85도트)
#   1장: 오므라듦 (작고 단단한 흰 심과 어두운 테두리) -> 2~3장: 꽉 찬 흰 덩어리가 부푼다 -> 밝은 심이 커지며 찢긴 불덩이 혀(길이·각도 제각각)가
#   뻗고, 가는 충격 띠가 빠르게 반경까지 -> 파편·불티 -> 검은 연기가 피어올라 흩어진다 (1초). 바닥 그을음은 blast-scorch가 따로.
#   volatile은 몸통 색이 주황, 혀와 충격 띠가 헤이즈 청록 (정예 색 규칙: 폭발 정예 = 주황 + 헤이즈가 스며든다).
# =====================================================================================================================
def _blast_setup(ps, lights, rng, R, o):
    k = _K()
    A = M.RAMPS[o['accent']]
    METAL = _metal()
    smoke = _smoke()
    white = [WHITE] * 5 + [(255, 240, 220), (255, 214, 160), R[3], R[2]]
    accent_heat = [WHITE, A[3], A[3], A[2], A[2], A[1], A[1], A[0], A[0]]
    ps.cool_pow = 1.05
    d0 = 0.028                                                     # 첫 장은 오므라듦만
    for _ in range(20):                                            # 검은 연기 (먼저 뿌려 불 아래에 그린다): 늦게 피어 위로 흩어진다
        a = rng.range(0, TAU)
        r = rng.range(10, 46)
        ps.spawn(k['FLAME'], math.cos(a) * r, math.sin(a) * r * 0.6 - 10, math.cos(a) * rng.range(20, 80), -rng.range(60, 150),
                 rng.range(0.5, 0.8), rng.range(7, 15), delay=rng.range(0.22, 0.36), ramp=smoke)
    for _ in range(16):                                            # 꽉 찬 흰 덩어리
        ps.spawn(k['FLAME'], rng.range(-14, 14), rng.range(-14, 14), rng.range(-240, 240), rng.range(-240, 240), rng.range(0.1, 0.18),
                 rng.range(14, 24), delay=d0, ramp=white)
    ps.burst(k['CHUNK'], 0, 0, 22, (200, 480), (0.4, 0.7), up=150, size=(2.0, 3.2), delay=(d0 + 0.03, d0 + 0.05), ramp=METAL)
    ph1, ph2 = rng.range(0, TAU), rng.range(0, TAU)
    for _ in range(44):                                            # 몸통: 둘레가 들쭉날쭉 (각도마다 멀리 가는 정도가 다르다)
        a = rng.range(0, TAU)
        lobe = 1 + 0.38 * math.sin(3 * a + ph1) + 0.22 * math.sin(5 * a + ph2)
        sp = rng.range(130, 380) * lobe
        ps.spawn(k['FLAME'], math.cos(a) * 6, math.sin(a) * 6, math.cos(a) * sp, math.sin(a) * sp - 40, rng.range(0.24, 0.44),
                 rng.range(5, 12), delay=d0 + rng.range(0.0, 0.04))
    core = [WHITE, (255, 246, 200), R[3], R[3], R[2], R[2], R[1], R[0], R[0]]
    for _ in range(14):                                            # 밝은 심: 가운데에 오래 남아 속을 채운다 (가운데가 뚫려 고리처럼 보이지 않게)
        ps.spawn(k['FLAME'], rng.range(-12, 12), rng.range(-12, 8), rng.range(-70, 70), rng.range(-110, 30), rng.range(0.3, 0.46),
                 rng.range(9, 17), delay=d0 + rng.range(0.02, 0.06), ramp=core)
    for j in range(9):                                             # 찢긴 혀: 한 방향으로 겹쳐 쏜다 (길이·굵기·출발 제각각)
        a = TAU * j / 9 + rng.range(-0.3, 0.3)
        reach = rng.range(0.55, 1.15)
        ramp = accent_heat if (o['accent'] != 'blaze' and j % 3 != 0) else None
        for i in range(12):
            sp = (180 + 30 * i + rng.range(-20, 20)) * reach * 1.6
            b = a + rng.range(-0.06, 0.06)
            ps.spawn(k['FLAME'], 0, 0, math.cos(b) * sp, math.sin(b) * sp, rng.range(0.22, 0.36), max(2.0, 9.5 - 0.6 * i) * reach,
                     delay=d0 + 0.006 + 0.004 * i + rng.range(0, 0.01), ramp=ramp)
    ring_ramp = accent_heat if o['accent'] != 'blaze' else None
    for _ in range(100):                                           # 가는 충격 띠: 작은 불덩이가 빠르게 반경까지 (각도 무작위, 띠 폭 들쭉날쭉)
        a = rng.range(0, TAU)
        sp = rng.range(4.3, 5.9) * BLAST_R * 1.1
        ps.spawn(k['FLAME'], math.cos(a) * 10, math.sin(a) * 10, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.13, 0.22),
                 rng.range(1.6, 3.2), delay=d0 + rng.range(0.0, 0.012), ramp=ring_ramp)
    ps.burst(k['SPARK'], 0, 0, 40, (360, 820), (0.24, 0.5), up=80, size=(1.2, 2.2), delay=(d0, d0 + 0.02))
    ps.burst(k['CHUNK'], 0, 0, 10, (180, 420), (0.35, 0.55), up=120, size=(1.5, 2.4), delay=(d0, d0 + 0.02))
    ps.burst(k['EMBER'], 0, -10, 26, (60, 260), (0.5, 0.85), delay=(0.2, 0.4))
    lights.add(0, 0, 60, WHITE, 170, 0.12)
    lights.add(0, 0, 110, R[2], 130, 0.36)
    lights.add(0, 0, 150, A[2], 70, 0.5)
    return {}


def _blast_draw(p, u, R, o, x):
    if u < 0.034:                                                  # 오므라듦: 작고 단단한 흰 심과 어두운 테두리
        p.blob(0, 0, 12, (60, 26, 20), seed=1.1, rough=0.2)
        p.blob(0, 0, 8, WHITE, seed=2.3, rough=0.18)


# ----- 바닥 그을음 (기준점 = 바닥 가운데): 검게 탄 얼룩(가장자리 들쭉날쭉) 위에서 잿불 알갱이가 깜빡이며 식고, 끝에 조각나며 사라진다 -----
def _scorch_setup(ps, lights, rng, R, o):
    k = _K()
    ps.burst(k['EMBER'], 0, -2, 14, (10, 50), (0.5, 1.1), spread=2.0, aim=-math.pi / 2, delay=(0.05, 0.6))
    blots = []
    for i in range(14):                                            # 얼룩 덩이: 가운데가 진하고 넓게, 양끝은 작고 듬성
        t = rng.range(-1, 1)
        blots.append((t * 66 * (0.4 + 0.6 * abs(t)), rng.range(-2.5, 2.5), (1 - abs(t) * 0.6) * rng.range(5.5, 9.0), rng.range(0, 9)))
    sparks = [(rng.range(-50, 50), rng.range(-2, 1), rng.range(0, 1)) for _ in range(18)]
    return dict(blots=blots, sparks=sparks)


def _scorch_draw(p, u, R, o, x):
    a = 1.0 if u < 0.9 else max(0.0, 1 - (u - 0.9) / 0.6)
    if a <= 0:
        return
    for bx, by, r, sd in x['blots']:                               # 납작한 얼룩 (덩이를 세로로 눌러 바닥에 눕힌다)
        for j in range(3):
            p.blob(bx + (j - 1) * r * 0.7, by, r * (0.55 + 0.2 * j), (26, 20, 18) if j != 1 else (16, 12, 11), seed=sd + j, rough=0.4, a=a)
    for sx, sy, ph in x['sparks']:                                 # 식어 가는 불씨 (깜빡이며 어두워진다)
        hot = u < 0.4 + 0.5 * ph
        if hot and int((u + ph) * 22) % 3 != 0:
            p.px(sx, sy, R[3] if u < 0.25 else R[2] if u < 0.6 else R[1])
            p.glow(sx, sy, 4, R[2], 30 * (1 - u))


# ----- 폭발 예고 (부서진 수레 0.45초 / 폭발 정예 0.6초, 기준점 = 몸 가운데. 예전 점 16개 고리와 같은 반경으로 조여 든다) -----
#   굵기·길이가 제각각인 끊어진 호들이 서로 다른 속도로 돌며 반경에서 안쪽으로 조여 들고, 바깥에서 불티 줄기가 빨려 든다.
#   가운데 심은 숨 쉬듯 커지다 마지막 두 장에 하얗게 달아오른다.
def _warn_setup(ps, lights, rng, R, o):
    k = _K()
    T = o['delay']
    for _ in range(40):
        a = rng.range(0, TAU)
        d = rng.range(70, 96)
        delay = rng.range(0.0, T * 0.7)
        life = T - delay
        v0 = d / max(0.05, life) * 0.36
        ps.spawn(k['STREAK'] if rng.chance(0.6) else k['MOTE'], math.cos(a) * d, math.sin(a) * d, -math.cos(a) * v0, -math.sin(a) * v0,
                 life * rng.range(0.8, 1.0), rng.range(1.0, 1.8), delay)
    arcs = []
    n = 7
    for i in range(n):
        a0 = TAU * i / n + rng.range(-0.35, 0.35)
        arcs.append(dict(a0=a0, ln=rng.range(0.35, 0.8), w=rng.range(1.2, 2.8), spin=rng.range(1.2, 3.6) * (1 if i % 3 else -0.6),
                         dr=rng.range(-4, 4)))
    return dict(arcs=arcs)


def _warn_draw(p, u, R, o, x):
    T = o['delay']
    kk = min(1.0, (u - 0.02) / T)
    r = BLAST_R * (1.0 - o['shrink'] * kk)                          # 예전과 같은 조여 듦 (반경 -> 반경 x (1 - shrink))
    A = M.RAMPS.get(o.get('accent', ''), R)
    for i, a in enumerate(x['arcs']):
        st = a['a0'] + a['spin'] * kk * 2
        rr = r + a['dr'] * (1 - kk)
        w = a['w'] * (0.7 + 0.6 * kk)
        c = (A if i % 2 else R)[3 if kk > 0.6 else 2]
        ln = a['ln']
        p.ring(0, 0, rr, w + 1.2, (R[0]), a0=st + ln * 0.08, a1=st + ln * 0.92)
        p.ring(0, 0, rr, max(1.0, w * 0.45), c, a0=st, a1=st + ln)                       # 끝은 가늘게
        p.ring(0, 0, rr, w, c, a0=st + ln * 0.2, a1=st + ln * 0.8)                       # 가운데만 굵게
        p.ring(0, 0, rr - w * 0.5, 1, WHITE if kk > 0.7 else R[3], a0=st + a['ln'] * 0.3, a1=st + a['ln'] * 0.8)
        p.glow(rr * math.cos(st + a['ln'] / 2), rr * math.sin(st + a['ln'] / 2), 10, c, 40 + 50 * kk)
    pulse = 0.5 + 0.5 * math.sin(kk * 22)
    core = 3 + 5 * kk + pulse * 1.5
    p.blob(0, 0, core + 1.5, R[1], seed=o['seed'], rough=0.3)
    p.blob(0, 0, core, R[3] if kk < 0.8 else WHITE, seed=o['seed'] + 1, rough=0.3)
    p.glow(0, 0, 26 + 20 * kk, R[2], 70 + 90 * kk)
