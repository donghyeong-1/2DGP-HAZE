"""N2 (2026-12-11) 최종보스 N-00 원형의 검 세 번째 손질 시트 (haze-fx 절차, fxkit). 보스만 쓴다(주인공 무기는 n1·origin 시트를 빌려 쓴다).

사용자(12/11): "그리고 이펙트도 좀더 있어야할듯 보스의 원형의검이랑 일반 원형의검". 앞선 말: "현재 너무 그냥 무기 픽셀만 움직이는 느낌이다.
최종보스 다운 그런 포스가 없음. 이펙트가 너무 적음." N1·N1-fix는 '사건이 일어나는 순간'에 시트를 더했다. N2는 각도를 바꾼다:
검이 늘 살아 있고(기운·심·리본), 사건과 사건 사이가 비지 않고(공기 원뿔·불티·꽂힌 자리·접힘), 닿은 뒤에 남고(그을음·잔불),
방이 반응한다(천장 먼지·가장자리 붉은 기운).

  n2-blade-aura   검 몸을 감싸는 진홍 불길 (반복 6장). 줄 = 16방향 x 단계 4 (1·2·3페이즈, 고른 검 'hot')
                  불길 혀가 코등이에서 칼끝 쪽으로 칼등을 타고 흐른다. 검 그림 뒤에 깐다.
  n2-blade-core   검 안쪽 심의 박동 (반복 8장, 16방향): 게임이 검 그림 위에 더하기로 그린다 (밝아졌다 가라앉음)
  n2-ribbon       끊기지 않는 리본 꼬리 조각 (32방향 x 굵기 5장). 게임이 지나온 길 위에 겹쳐 잇는다
  n2-bow          나는 검 앞머리의 공기 원뿔 (반복 4장, 16방향)
  n2-sparks       옆으로 떨어져 나가는 불티 (한 번, 줄 3)
  n2-fold         돌아가는 검이 빛줄기로 접힘 (한 번, 16방향)
  n2-reform       제자리에서 다시 맺힘 (한 번)
  n2-stuck        꽂힌 자리에서 번지는 금과 새어 나오는 빛 (반복 8장)
  n2-pull         뽑힐 때 딸려 올라오는 파편 (한 번)
  n2-thorns       검 비: 꽂힌 자리의 결정 가시 다발 (한 번)
  n2-shaft        검 비: 떨어지는 검 위 세로 빛줄기 (세로 타일, 장 4)
  n2-rise-dust    기둥·조각: 솟는 자리의 돌 파편과 먼지 기둥 (한 번, 빛 없음)
  n2-meteor-tail  낙하 결정이 떨어지는 동안 위로 끌리는 불길 (반복 4장)
  n2-scorch       닿은 자리의 그을음 + 잔불 + 연기 (한 번 3초, 마지막 장은 남는 자국). 줄 0 작음 / 1 큼
  n2-hero-cut     주인공 몸 위를 스치는 진홍 베인 줄 (한 번, 줄 2)
  n2-ceiling      천장에서 떨어지는 먼지·조각 (한 번, 줄 2)
  n2-flare        큰 공격이 닿은 자리에서 바닥을 따라 번지는 빛 (빛 층만. N2-fix: 화면 가장자리 붉은 기운 n2-vignette를 대신)
  n2-cast         기술을 쓸 때 발밑에서 치솟는 기운 (한 번)
  n2-qi-warn      검기 예고: 바닥을 따라 달려올 길의 빛 장막 (가로 타일, 장 dim/fill0/fill1/lock0/lock1/calm, 높이 = 판정 72px)
  n2-burst        오버로드 폭발: 찢어진 불길 덩어리가 여러 겹으로 밀려 나간다 (한 번, 반지름 = 판정 400px)
  n2-fire         폭발이 지나간 자리에 남는 불 (반복 6장)
  n2-cutin        궁극기 컷인: N-00의 눈 띠 (N2-fix: PixelLab 눈 가까이 그림 origin_v6/raw_cutin/eyes_1x.png, 2배로 놓음)
  n2-cutin-fx     눈 띠를 채우는 찢긴 가장자리 빛·양옆 빛줄기·눈 뜰 때 번쩍임 (진행도 12장, 줄 = P1·2 / P3)

  python tools/fx_n2.py --look [이름...]   모아 보기 (shots/fx/<이름>.png)
  python tools/fx_n2.py [이름...]          assets/effects/<이름>.png·json, assets/light/glow_<이름>.png
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fxkit as fx  # noqa: E402
from fxkit import RAMPS, TAU, WHITE  # noqa: E402

np = fx.np
C = RAMPS['crimson']                 # #4a0a1c #a81430 #ec3a48 #ffb4b4 #ffffff
D = RAMPS['dust']
E = RAMPS['ember']
INK = fx.hexc('#1c0410')
WARN = [fx.hexc(c) for c in ('#4a3606', '#a87e10', '#fad25a', '#fff0b4', '#ffffff')]     # 예고 노랑 (fx_n1과 같다)
SRC = 'tools/fx_n2.py + tools/fxkit.py (code-drawn, numpy, no image model)'
HERO = os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', 'hero6_idle_1.png')
FULL = None


def full(p):
    return (slice(0, p.h), slice(0, p.w))


def hash01(a):
    a = (np.asarray(a, np.int64) * 0x9E3779B1 + 0x7F4A7C15) & 0xFFFFFFFF
    a = (a ^ (a >> 15)) * 0x2C1B3C6D & 0xFFFFFFFF
    a = (a ^ (a >> 12)) * 0x297A2D39 & 0xFFFFFFFF
    return ((a ^ (a >> 15)) & 0xFFFF) / 65535.0


def timed(draw_fn):
    def create(o):
        st = [0.0]

        class F:
            def update(self, dt):
                st[0] += dt

            def draw(self, p):
                draw_fn(p, min(1.0, st[0] / o['life']), o)
        return F()
    return create


def periodic(draw_fn):
    def create(o):
        st = [0.0]

        class F:
            def update(self, dt):
                st[0] += dt

            def draw(self, p):
                draw_fn(p, (st[0] / o['period']) % 1.0, o)
        return F()
    return create


def frames_of(meta, fn, variant, loop):
    return fx.render(meta, periodic(fn) if loop else timed(fn), variant=variant)


def export_json(name, extra):
    jp = os.path.join(fx.ROOT, 'assets', 'effects', name + '.json')
    data = json.load(open(jp, encoding='utf-8'))
    data.update(extra, source=SRC)
    if extra.get('loop'):
        data.pop('duration', None)
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def blade_axes(p, d):
    """16방향 d의 검 좌표: u = 칼끝 쪽(논리 px), v = 옆. 게임 각도(위 +y) d*22.5도."""
    a = math.radians(d * 22.5)
    ux, uy = math.cos(a), -math.sin(a)
    return p.X * ux + p.Y * uy, -p.X * uy + p.Y * ux, (ux, uy)


# ---------------------------------------------------------------------------------------------------------
# 1. 검 몸의 기운 (n2-blade-aura): 칼날(u -7 ~ +23, 반폭 약 4)을 감싸고 칼끝 쪽으로 흐르는 불길 혀.
#    한 줄로: "칼등 양옆에서 진홍 혀가 솟아 칼끝 쪽으로 흘러가며 식고, 칼끝 너머로 짧게 찢겨 날린다".
AURA_META = dict(size=[72, 72], origin=[36, 36], duration=0.4, fps=15, options=dict(period=0.4, seed=2101))
AURA_LV = ({'n': 7, 'h': 6.0, 'k': 0.72}, {'n': 9, 'h': 7.5, 'k': 0.88}, {'n': 10, 'h': 8.5, 'k': 1.0}, {'n': 11, 'h': 9.5, 'k': 1.25})


def _aura(p, ph, o):
    d, lv = o['variant'] // 4, o['variant'] % 4
    L = AURA_LV[lv]
    U, V, (ux, uy) = blade_axes(p, d)
    rng = fx.Rng(o['seed'] + d * 3)
    idx = np.full(U.shape, -1, np.int64)
    hot = lv == 3
    lum = np.zeros(U.shape, np.float32)
    # 칼등을 따라 낮게 깔린 기운 띠 (끊기며 일렁인다): 혀 사이가 비지 않게 검 전체를 감싼다
    band_h = 1.2 + L['h'] * 0.22 * (0.6 + 0.4 * np.sin(U * 0.55 - TAU * ph * 2 + d))
    band = (U > -7) & (U < 24) & (np.abs(V) > 3.0) & (np.abs(V) <= 3.0 + band_h)
    band &= hash01(np.round(U / 2).astype(np.int64) * 11 + (V > 0) * 5 + int(ph * 6) * 3 + d) < 0.55 + 0.1 * lv
    idx = np.where(band, np.where(np.abs(V) > 3.0 + band_h * 0.6, 1, 2), idx)
    for i in range(L['n']):
        side = 1 if i % 2 else -1
        s0 = rng.range(-8, 18)
        q = (ph + i / L['n'] + rng.range(0, 0.2)) % 1.0           # 혀 하나의 일생 (솟음 -> 칼끝 쪽으로 흐르며 식음)
        root = s0 + q * 12.0                                      # 칼끝 쪽으로 흐른다
        if root > 25:
            continue
        h = L['h'] * rng.range(0.55, 1.1) * math.sin(math.pi * min(1.0, q * 1.25)) + 1.5
        w = rng.range(2.2, 3.2)
        lean = 0.6 + 0.6 * q                                       # 끝이 칼끝 쪽으로 눕는다
        t = (side * V - 3.0) / h                                   # 0 = 칼등, 1 = 혀 끝
        sway = np.sin(t * 3.4 + TAU * ph * 2 + i * 1.9) * 1.3 * t  # 혀가 일렁인다 (곧은 가시가 아니게)
        along = U - root - t * h * lean - sway
        prof = w * np.clip(1 - t, 0, 1) ** 0.6 * np.clip(0.55 + t * 2.2, 0, 1)   # 뿌리는 둥글게, 끝은 가늘게
        shape = (t >= 0) & (t <= 1) & (np.abs(along) <= prof + 0.2)
        torn = (t > 0.7) & (hash01(np.round(U).astype(np.int64) * 7 + np.round(V).astype(np.int64) * 13 + i + int(ph * 6)) < 0.45)
        shape &= ~torn
        heat = (1 - q * 0.7) * (1 - t)
        ci = np.where(heat > 0.55, 3, np.where(heat > 0.3, 2, np.where(heat > 0.12, 1, 0)))
        if hot:
            ci = np.where(heat > 0.5, 4, np.where(heat > 0.25, 3, 2))
        idx = np.where(shape & (ci > idx), ci, idx)
        lum += (shape * (0.4 + heat)).astype(np.float32)
    # 칼끝 너머로 찢겨 날리는 불씨 (2~3개)
    for j in range(2 + lv // 2):
        q = (ph * 2 + j * 0.37) % 1.0
        s = 23 + q * (6 + L['h'])
        v = (j - 1) * 2.0 + math.sin(q * 7 + j) * 1.5
        x, y = ux * s - uy * v, uy * s + ux * v
        if q < 0.8:
            p.px(x, y, C[3] if q < 0.3 else C[2] if q < 0.6 else C[1])
    # 칼날 바로 둘레의 얇은 어두운 테 (검과 배경을 가른다: 진홍 불길이 칼 그림에 붙어 보이게)
    near = (U > -8) & (U < 24) & (np.abs(V) > 3.2) & (np.abs(V) <= 4.2) & (idx < 0)
    edge_on = hash01(np.round(U).astype(np.int64) * 7 + d) < (0.35 + 0.12 * lv)
    idx = np.where(near & edge_on, 1, idx)
    p.put_ramp(full(p), idx, C)
    blade = np.clip(1 - np.maximum(np.abs(V) - 3, 0) / (5 + L['h']), 0, 1) * np.clip((U + 12) / 6, 0, 1) * np.clip((30 - U) / 6, 0, 1)
    pulse = 0.85 + 0.15 * math.cos(TAU * ph)
    p.light += (blade ** 2 * 70 * L['k'] * pulse + np.clip(lum, 0, 2) * 40 * L['k'])[..., None] * np.array(C[2], np.float32) / 255.0


# 2. 검 심의 박동 (n2-blade-core): 칼날 가운데 줄. 더하기로 그린다 (색 층 = 심 모양, 게임이 알파로 세기)
CORE_META = dict(size=[64, 64], origin=[32, 32], duration=0.8, fps=10, options=dict(period=0.8, seed=2111))


def _core(p, ph, o):
    d = o['variant']
    U, V, _ = blade_axes(p, d)
    beat = max(0.0, math.sin(TAU * ph)) ** 2                       # 한 번 크게 뛰고 가라앉는다
    run = (ph * 1.6) % 1.0                                        # 코등이 -> 칼끝으로 빛이 달린다
    core = (np.abs(V) <= 0.8) & (U > -5) & (U < 21)
    head = core & (np.abs(U - (-5 + run * 26)) < 2.0)
    idx = np.full(U.shape, -1, np.int64)
    idx = np.where(core & (beat > 0.25), 2, idx)
    idx = np.where(core & (beat > 0.7), 3, idx)
    idx = np.where(head, 4, idx)
    p.put_ramp(full(p), idx, C)
    p.light += (np.clip(1 - np.abs(V) / 4, 0, 1) * core.any() * (U > -6) * (U < 22) * (30 + 70 * beat))[..., None] * np.array(C[3], np.float32) / 255.0


# ---------------------------------------------------------------------------------------------------------
# 3. 리본 조각 (n2-ribbon): 32방향, 굵기 5단(머리 -> 꼬리). 길이 18 논리 px, 게임이 10~14px마다 겹쳐 놓는다.
RIB_META = dict(size=[40, 40], origin=[20, 20], duration=5 / 30, fps=30, options=dict(life=5 / 30, seed=2121))
RIB_HW = (5.0, 4.0, 3.0, 2.0, 1.2)


def _ribbon(p, t, o):
    d = o['variant']
    j = min(4, int(t * 5))
    a = TAU * d / 32
    ux, uy = math.cos(a), -math.sin(a)
    U = p.X * ux + p.Y * uy
    V = -p.X * uy + p.Y * ux
    hw = RIB_HW[j]
    L = 10.0
    cap = np.clip(1 - (np.maximum(np.abs(U) - L + hw, 0) / hw) ** 2, 0, 1)
    rough = hash01(np.round(U * 0.5).astype(np.int64) * 13 + d * 7 + j)
    edge = hw * np.sqrt(cap) - rough * (0.4 + 0.25 * j)
    body = (np.abs(V) <= edge) & (np.abs(U) <= L)
    idx = np.full(U.shape, -1, np.int64)
    idx = np.where(body, 2 if j < 3 else 1, idx)
    idx = np.where(body & (np.abs(V) > edge - 1.0), 1 if j < 3 else 0, idx)
    if j <= 1:
        idx = np.where(body & (np.abs(V) <= hw * 0.35), 3, idx)
    if j == 0:
        idx = np.where(body & (np.abs(V) <= 0.6), 4, idx)
    if j >= 3:                                                    # 꼬리: 군데군데 끊긴다 (찢김)
        idx = np.where(body & (rough < 0.25 + 0.1 * j), -1, idx)
    p.put_ramp(full(p), idx, C)
    p.light += (np.clip(1 - np.abs(V) / (hw * 2.6), 0, 1) ** 2 * (np.abs(U) <= L + 2) * (80 - j * 14))[..., None] * np.array(C[2], np.float32) / 255.0


# 4. 공기 원뿔 (n2-bow): 칼끝(기준점) 앞에서 뒤로 벌어지는 짧은 호 둘·셋 (공기가 밀려 갈라진다)
BOW_META = dict(size=[56, 56], origin=[28, 28], duration=4 / 30, fps=30, options=dict(period=4 / 30, seed=2131))


def _bow(p, ph, o):
    d = o['variant']
    U, V, _ = blade_axes(p, d)
    idx = np.full(U.shape, -1, np.int64)
    for k, off in enumerate((2.0, -3.5)):
        sh = off - ((ph + k * 0.5) % 1.0) * 3.0                   # 호가 뒤로 흘러가며 벌어진다
        curve = U - (sh - V ** 2 * (0.32 - 0.08 * k))
        reach = 3.5 + 3.0 * k + ((ph + k * 0.5) % 1.0) * 2.0
        arc = (np.abs(curve) <= 0.75) & (np.abs(V) <= reach) & (np.abs(V) >= 1.0)
        cut = hash01(np.round(V).astype(np.int64) * 5 + k * 11 + int(ph * 4)) < 0.12
        idx = np.where(arc & ~cut, 4 if k == 0 else 3, idx)
        tail = arc & (np.abs(V) > reach - 1.5)
        idx = np.where(tail, 2, idx)
    nose = (U > -1) & (U < 6) & (np.abs(V) <= 1.2 - U * 0.15)
    idx = np.where(nose, 4, idx)
    p.put_ramp(full(p), idx, C)
    p.light += (np.clip(1 - np.hypot(U - 2, V * 0.7) / 12, 0, 1) ** 2 * 120)[..., None] * np.array(C[3], np.float32) / 255.0


# 5. 옆 불티 (n2-sparks): 꼬리 둘레에서 떨어져 나가 떨어지며 식는다 (0.35초)
SPARKS_META = dict(size=[64, 64], origin=[32, 24], duration=0.35, fps=30, options=dict(seed=2141))


def _sparks_create(o):
    rng = fx.Rng(o['seed'] + o['variant'] * 17)
    ps = fx.Particles(rng, C, ground=None)
    ps.burst(fx.SPARK, 0, 0, 5, (60, 190), (0.18, 0.33), up=60)
    ps.burst(fx.MOTE, 0, 0, 4, (20, 80), (0.2, 0.33), up=20)
    st = [0.0]

    class F:
        def update(self, dt):
            st[0] += dt
            ps.update(dt)

        def draw(self, p):
            ps.draw(p)
    return F()


# 6. 접힘 (n2-fold): 검 모양이 칼 줄기 하나의 빛으로 가늘어지며 칼끝 쪽으로 끌려 간다 (0.18초)
FOLD_META = dict(size=[72, 72], origin=[36, 36], duration=0.2, fps=30, options=dict(life=0.2, seed=2151))


def _fold(p, t, o):
    d = o['variant']
    U, V, (ux, uy) = blade_axes(p, d)
    e = fx.out_cubic(t)
    hw = 3.6 * (1 - e) + 0.6
    lo, hi = -20 + 24 * e, 23 + 6 * e
    body = (np.abs(V) <= hw) & (U >= lo) & (U <= hi)
    idx = np.full(U.shape, -1, np.int64)
    idx = np.where(body, 2, idx)
    idx = np.where(body & (np.abs(V) <= hw * 0.5), 3, idx)
    idx = np.where(body & (np.abs(V) <= 0.7), 4, idx)
    if t > 0.7:
        idx = np.where(body & (hash01(np.round(U).astype(np.int64) * 3 + d) < (t - 0.7) * 2.5), -1, idx)
    p.put_ramp(full(p), idx, C)
    for i in range(5):                                            # 접히며 떨어지는 결정 가루
        s = -14 + i * 8 + t * 6
        v = (1 if i % 2 else -1) * (3 + t * 9)
        if t < 0.85:
            p.px(ux * s - uy * v, uy * s + ux * v, C[3] if i % 2 else C[2])
    span = np.clip(1 - np.abs(U - (lo + hi) / 2) / ((hi - lo) / 2 + 5), 0, 1)
    p.light += (np.clip(1 - np.abs(V) / 7, 0, 1) ** 2 * span * (130 * (1 - t) + 30))[..., None] * np.array(C[3], np.float32) / 255.0


# 7. 다시 맺힘 (n2-reform): 빛 알갱이가 한 점으로 빨려 들고(줄기) -> 작은 별 -> 결정 조각이 맺히는 반짝임 (0.28초)
REFORM_META = dict(size=[64, 64], origin=[32, 32], duration=0.28, fps=30, options=dict(seed=2161))


def _reform_create(o):
    rng = fx.Rng(o['seed'])
    ps = fx.Particles(rng, C)
    for i in range(10):
        a = TAU * i / 10 + rng.range(-0.25, 0.25)
        r = rng.range(16, 24)
        ps.spawn(fx.STREAK, math.cos(a) * r, math.sin(a) * r, -math.cos(a) * 60, -math.sin(a) * 60, 0.13, delay=rng.range(0, 0.03))
    st = [0.0]

    class F:
        def update(self, dt):
            st[0] += dt
            ps.update(dt)

        def draw(self, p):
            t = st[0]
            ps.draw(p)
            if 0.11 < t < 0.22:
                k = 1 - (t - 0.11) / 0.11
                r = 2 + 5 * k
                p.line(-r, 0, r, 0, C[4], 1.0)
                p.line(0, -r * 1.3, 0, r * 1.3, C[3], 1.0)
                p.disc(0, 0, 1.4, C[4])
                p.glow(0, 0, 14, C[2], 120 * k)
            elif t >= 0.22:
                p.px(0, 0, C[3])
                p.glow(0, 0, 8, C[2], 40)
    return F()


# ---------------------------------------------------------------------------------------------------------
# 8. 꽂힌 자리 (n2-stuck): 바닥 윗면 기준. 꽂힌 점에서 금이 번지고, 금 사이로 빛이 숨 쉬듯 샌다 (반복 8장)
STUCK_META = dict(size=[80, 44], origin=[40, 26], duration=0.8, fps=10, options=dict(period=0.8, seed=2171))


def _stuck(p, ph, o):
    rng = fx.Rng(o['seed'])
    breathe = 0.6 + 0.4 * math.sin(TAU * ph)
    idx = np.full(p.X.shape, -1, np.int64)
    for i in range(7):                                            # 금: 꽂힌 점에서 바닥 속으로 꺾이며 번진다 (짧게, 들쭉날쭉)
        a = (-0.15 + 1.3 * ((i + 0.5) / 7)) * math.pi * rng.range(0.9, 1.1)   # 아래쪽 반원 (Y +가 바닥 속)
        x, y = 0.0, 0.0
        n = rng.int(2, 4)
        for j in range(n):
            a += rng.range(-0.6, 0.6)
            step = rng.range(3.0, 6.5)
            nx, ny = x + math.cos(a) * step * 1.6, y + abs(math.sin(a)) * step * 0.7
            hot = j == 0 or (j == 1 and breathe > 0.7)
            p.line(x, y, nx, min(ny, 9.0), C[3] if hot and breathe > 0.8 else C[2] if hot else C[1], 1.0)
            x, y = nx, min(ny, 9.0)
    p.put_ramp(full(p), idx, C)
    for i in range(5):                                            # 금 사이로 새는 빛 알갱이 (위로)
        q = (ph + i * 0.21) % 1.0
        x = (i - 2) * 7 + math.sin(q * 5 + i) * 1.5
        y = -q * 14
        if q < 0.7:
            p.px(x, y, C[3] if q < 0.25 else C[2])
    p.glow(0, 0, 26, C[2], 60 * breathe)
    p.glow(0, -2, 10, C[3], 50 * breathe)


# 9. 뽑힘 (n2-pull): 바닥 기준. 파편·흙이 위로 딸려 올라갔다 떨어진다 (0.45초)
PULL_META = dict(size=[96, 96], origin=[48, 80], duration=0.45, fps=30, options=dict(seed=2181))


def _pull_create(o):
    rng = fx.Rng(o['seed'])
    ps = fx.Particles(rng, C, ground=0.0)
    ps.burst(fx.CHUNK, 0, -1, 9, (90, 200), (0.3, 0.45), spread=1.2, aim=-math.pi / 2, ramp=D)
    ps.burst(fx.SHARD, 0, -1, 5, (110, 230), (0.25, 0.4), spread=0.9, aim=-math.pi / 2)
    ps.burst(fx.SPARK, 0, -2, 6, (120, 260), (0.15, 0.3), spread=0.8, aim=-math.pi / 2)
    ps.burst(fx.PUFF, 0, -2, 3, (20, 50), (0.2, 0.35), spread=2.0, aim=-math.pi / 2, ramp=D, size=0.45)
    st = [0.0]

    class F:
        def update(self, dt):
            st[0] += dt
            ps.update(dt)

        def draw(self, p):
            ps.draw(p)
            if st[0] < 0.08:
                p.glow(0, -4, 18, C[3], 110)
    return F()


# 10. 결정 가시 다발 (n2-thorns): 검 비가 꽂힌 자리 둘레에서 진홍 결정 가시가 솟았다 가라앉는다 (0.5초)
THORNS_META = dict(size=[100, 72], origin=[50, 64], duration=0.5, fps=30, options=dict(life=0.5, seed=2191))


def _thorns(p, t, o):
    rng = fx.Rng(o['seed'])
    grow = fx.out_expo(min(1.0, t / 0.18))
    sink = fx.smooth(0.55, 1.0, t)
    plan = ((-17, -0.55, 11, 2.2, 0.06), (-9, -0.22, 19, 3.0, 0.0), (-3, 0.08, 26, 3.6, 0.03), (4, 0.3, 15, 2.6, 0.01),
            (10, 0.12, 21, 3.2, 0.05), (16, 0.62, 9, 2.0, 0.09), (-13, -0.9, 6, 1.6, 0.11))
    for i, (x, lean, L0, w, dl) in enumerate(plan):
        g = fx.out_expo(min(1.0, max(0.0, t - dl) / 0.18))
        L = (L0 + rng.range(-2, 2)) * g * (1 - fx.smooth(0.5 + dl, 1.0, t))
        if L < 1.5:
            continue
        x1, y1 = x + math.sin(lean) * L, -math.cos(lean) * L
        kx = x + math.sin(lean) * L * 0.55 + rng.range(-1.2, 1.2)        # 결정 마디 (곧은 삼각형이 아니게 한 번 꺾는다)
        ky = -math.cos(lean) * L * 0.55
        p.poly([(x - w, 0), (x + w, 0), (kx + w * 0.45, ky), (x1, y1), (kx - w * 0.55, ky)], C[1])
        p.poly([(x - w * 0.2, 0), (x + w * 0.7, 0), (kx + w * 0.3, ky), (x1, y1)], C[2])
        p.line(kx, ky, x1, y1, C[3], 1.0)
        if t < 0.3 and i < 5:
            p.px(x1, y1, C[4])
    if t < 0.12:
        p.glow(0, -6, 26, C[3], 120)
    p.glow(0, -8, 34, C[2], 70 * (1 - t))


# 11. 세로 빛줄기 타일 (n2-shaft): 폭 14 논리 px, 길이 24 타일. 장: open / full0 / full1 / fade
SHAFT_TILE = 96                         # 길게: 떨어지는 검 여섯 x 빛줄기 타일 수를 줄인다 (프레임 시간)
SHAFT_FRAMES = ('open', 'full0', 'full1', 'fade')


def _shaft_tile(name):
    w = 16
    p = fx.Painter(w, SHAFT_TILE, w // 2, 0, seed=2201 + SHAFT_FRAMES.index(name))
    X, Y = p.X, p.Y
    k = {'open': 0.5, 'full0': 1.0, 'full1': 0.85, 'fade': 0.35}[name]
    hw = {'open': 1.2, 'full0': 2.2, 'full1': 1.8, 'fade': 1.0}[name]
    wob = 0.4 * np.sin(Y * 0.5 + SHAFT_FRAMES.index(name) * 2)
    body = np.abs(X - wob) <= hw
    idx = np.where(body, 2, -1)
    idx = np.where(body & (np.abs(X - wob) <= hw * 0.4), 3 if name != 'fade' else 2, idx)
    if name == 'full0':
        idx = np.where(np.abs(X - wob) <= 0.5, 4, idx)
    cut = hash01((np.floor(Y / 3)).astype(np.int64) * 7 + SHAFT_FRAMES.index(name)) < (0.12 if name != 'fade' else 0.45)
    idx = np.where(cut & body, -1, idx)
    p.put_ramp(full(p), idx, C)
    p.light += (np.clip(1 - np.abs(X) / 7.5, 0, 1) ** 2 * 90 * k)[..., None] * np.array(C[2], np.float32) / 255.0
    return p.images()


def build_shaft(look):
    frames = [_shaft_tile(n) for n in SHAFT_FRAMES]
    path = fx.contact(frames * 3, os.path.join(fx.ROOT, 'shots', 'fx', 'n2-shaft.png'), zoom=4, cols=4, label='n2-shaft 타일 x3')
    if look:
        print('본다', path)
        return
    fx.export('n2-shaft', dict(size=[16, SHAFT_TILE], origin=[8, 0], duration=4 / 30, fps=30), [frames])
    export_json('n2-shaft', {'beam_frames': list(SHAFT_FRAMES)})
    print('구움 n2-shaft')


# 12. 솟는 자리의 돌 파편과 먼지 기둥 (n2-rise-dust): 바닥 기준, 빛 없음 (0.7초)
RISE_META = dict(size=[120, 150], origin=[60, 140], duration=0.7, fps=30, glow=False, options=dict(seed=2211))


def _rise_create(o):
    rng = fx.Rng(o['seed'])
    ps = fx.Particles(rng, D, ground=0.0)
    ps.burst(fx.CHUNK, 0, -2, 12, (120, 300), (0.45, 0.7), spread=0.9, aim=-math.pi / 2)
    ps.burst(fx.CHUNK, 0, -2, 6, (60, 140), (0.3, 0.55), spread=2.6, aim=-math.pi / 2)
    for i in range(40):                                           # 먼지 기둥: 위로 솟는 흙 알갱이 줄기 (덩이 연기는 공처럼 보였다)
        ps.spawn(fx.MOTE, rng.range(-9, 9), -2, rng.range(-25, 25), -rng.range(120, 330), rng.range(0.35, 0.7), delay=rng.range(0, 0.12))
    for i in range(16):                                           # 바닥을 따라 옆으로 퍼지는 먼지
        a = 0.0 if i % 2 else math.pi
        ps.spawn(fx.MOTE, 0, -1, math.cos(a) * rng.range(80, 200), -rng.range(5, 30), rng.range(0.3, 0.55))
    for i in range(5):
        ps.spawn(fx.PUFF, rng.range(-8, 8), -3 - i * 6, rng.range(-10, 10), -rng.range(40, 90), rng.range(0.3, 0.5), size=0.5, delay=i * 0.03)
    st = [0.0]

    class F:
        def update(self, dt):
            st[0] += dt
            ps.update(dt)

        def draw(self, p):
            ps.draw(p)
    return F()


# 13. 낙하 결정의 불길 꼬리 (n2-meteor-tail): 기준점 = 결정 가운데, 위로 끌리는 혀 셋 넷 (반복 4장)
MTAIL_META = dict(size=[80, 140], origin=[40, 128], duration=4 / 15, fps=15, options=dict(period=4 / 15, seed=2221))


def _mtail(p, ph, o):
    rng = fx.Rng(o['seed'])
    X, Y = p.X, p.Y
    idx = np.full(X.shape, -1, np.int64)
    for i, (x0, L, w) in enumerate(((0, 100, 6.5), (-8, 74, 4.5), (8, 80, 4.5), (-15, 46, 3.0), (14, 52, 3.0), (3, 60, 3.5))):
        L = L * (0.85 + 0.2 * math.sin(TAU * ph + i * 1.7))
        t = (-Y + 2) / L                                         # 0 = 결정, 1 = 혀 끝 (위)
        sway = np.sin(t * 5 - TAU * ph * 2 + i * 1.3) * 3.5 * t
        hw = w * (1 - np.clip(t, 0, 1)) ** 0.9
        shape = (t >= 0) & (t <= 1) & (np.abs(X - x0 - sway) <= hw)
        heat = (1 - t) * (1.0 if i == 0 else 0.75)
        ci = np.where(heat > 0.93, 4, np.where(heat > 0.7, 3, np.where(heat > 0.36, 2, np.where(heat > 0.16, 1, 0))))
        idx = np.where(shape & (ci > idx), ci, idx)
    rough = hash01(np.round(X / 2).astype(np.int64) * 31 + np.round(Y / 2).astype(np.int64) * 7 + int(ph * 4))
    idx = np.where((idx <= 1) & (rough < 0.45), -1, idx)
    p.put_ramp(full(p), idx, C)
    for i in range(6):
        q = (ph + i / 6) % 1.0
        x = rng.range(-14, 14) + math.sin(q * 6 + i) * 4
        y = -10 - q * 100
        p.px(x, y, C[3] if q < 0.3 else C[2] if q < 0.7 else C[1])
    p.light += (np.clip(1 - np.abs(X) / 22, 0, 1) * np.clip(1 + Y / 110, 0, 1) * (Y < 6) * 110)[..., None] * np.array(C[2], np.float32) / 255.0


# ---------------------------------------------------------------------------------------------------------
# 14. 그을음 + 잔불 + 연기 (n2-scorch): 바닥 윗면 기준. 3초. 처음 0.3초 달아오른 금 -> 식으며 먹색 -> 잔불이 깜빡이고 연기가 오른다.
#     마지막 장 = 남는 자국 (어둡고 낮다: 노란 예고와 헷갈리지 않게 밝은 색은 0.6초 안에만).
SCORCH_META = dict(size=[120, 80], origin=[60, 70], duration=3.0, fps=10, options=dict(life=3.0, seed=2231))


def _scorch(p, t, o):
    big = o['variant'] == 1
    rng = fx.Rng(o['seed'] + o['variant'])
    W = 44 if big else 26
    X, Y = p.X, p.Y
    sec = t * 3.0
    hot = max(0.0, 1 - sec / 0.6)
    # 그을음: 바닥 윗면에 얇게 깔린 먹색 얼룩 (위 1~2줄, 가장자리 들쭉날쭉)
    r = hash01(np.round(X / 2).astype(np.int64) * 17 + o['variant'])
    ext = W * (0.75 + 0.25 * r)
    soot = (np.abs(X) <= ext) & (Y > -1.5 - r * 1.5) & (Y <= 0.5)
    idx = np.where(soot, 0, -1)
    p.put(full(p), soot, INK)
    cr = (np.abs(X) <= ext * 0.7) & (Y > -0.5) & (Y <= 0.5) & (hash01(np.round(X).astype(np.int64) * 5 + 3) < 0.45)
    if hot > 0:
        p.put(full(p), cr, C[3] if hot > 0.6 else C[2] if hot > 0.3 else C[1])
    else:
        p.put(full(p), cr, C[0])
    # 잔불: 그을음 위에 깜빡이는 점 (2.4초까지, 점점 줄어든다)
    n = 7 if big else 4
    for i in range(n):
        x = rng.range(-W * 0.8, W * 0.8)
        alive = 2.4 * rng.range(0.5, 1.0)
        if sec > alive:
            continue
        flick = (int(sec * 10) + i) % 3
        c = C[2] if flick == 0 and sec < 1.2 else C[1] if flick < 2 else C[0]
        p.px(x, -1, c)
        if sec < 1.2 and flick == 0:
            p.px(x, -2, C[1])
            p.glow(x, -1, 5, C[2], 25 * (1 - sec / 1.2))
    # 연기: 가는 줄기 둘셋이 흔들리며 오른다 (먼지 색, 위로 갈수록 성기게)
    for i in range(3 if big else 2):
        x0 = (i - 1) * W * 0.45
        start = 0.2 + i * 0.35
        if sec < start or sec > 2.8:
            continue
        for j in range(9):
            q = ((sec - start) * 0.6 + j * 0.11)
            if q > 1:
                continue
            y = -2 - q * (50 if big else 34)
            x = x0 + math.sin(q * 6 + i * 2 + sec * 1.5) * 3 * q
            if hash01(int(j * 7 + i * 13 + int(sec * 5))) < 0.75 - 0.5 * q:
                p.px(x, y, D[1] if q > 0.4 else D[2])
    if hot > 0:
        p.glow(0, -2, W * 0.8, C[2], 90 * hot)


# 15. 주인공 몸 위 진홍 베인 줄 (n2-hero-cut): 몸 가운데 기준, 줄 0 = 위에서 아래로 내리긋기 / 1 = 아래에서 위로 (0.22초)
HCUT_META = dict(size=[100, 100], origin=[50, 50], duration=0.22, fps=30, options=dict(life=0.22, seed=2241))


def _hcut(p, t, o):
    up = o['variant'] == 1
    a = math.radians(-35 if not up else 35)
    ux, uy = math.cos(a), math.sin(a)
    U = p.X * ux + p.Y * uy
    V = -p.X * uy + p.Y * ux
    e = fx.out_expo(min(1.0, t / 0.35))
    V = V - 0.012 * U ** 2 + 6.0                                   # 살짝 휜 베기 (곧은 광선이 아니게)
    head = -26 + 52 * e
    tail = -26 + 52 * fx.smooth(0.25, 1.0, t)
    hw = 3.4 * (1 - fx.smooth(0.4, 1.0, t)) + 0.5
    span = np.clip((U + 26) / 52, 0, 1)
    w = hw * np.sin(np.pi * span) + 0.2
    body = (U <= head) & (U >= tail) & (np.abs(V) <= w)
    idx = np.where(body, 2, -1)
    idx = np.where(body & (np.abs(V) <= w * 0.45), 3, idx)
    idx = np.where(body & (np.abs(V) <= 0.6) & (t < 0.4), 4, idx)
    p.put_ramp(full(p), idx, C)
    if t < 0.5:
        for i in range(4):
            s = head - i * 6
            p.px(ux * s - uy * (i - 1.5) * 4, uy * s + ux * (i - 1.5) * 4, C[3])
    p.light += (np.clip(1 - np.abs(V) / 8, 0, 1) ** 2 * (U <= head) * (U >= tail - 6) * 110 * (1 - t))[..., None] * np.array(C[2], np.float32) / 255.0


# 16. 천장 먼지·조각 (n2-ceiling): 기준점 = 천장 아랫면. 먼지 줄기가 흘러내리고 돌 조각이 떨어진다 (1.1초, 빛 없음)
CEIL_META = dict(size=[64, 240], origin=[32, 4], duration=1.1, fps=20, glow=False, options=dict(seed=2251))


def _ceil_create(o):
    rng = fx.Rng(o['seed'] + o['variant'] * 31)
    ps = fx.Particles(rng, D, ground=None)
    for i in range(6 + o['variant'] * 3):
        ps.spawn(fx.CHUNK, rng.range(-14, 14), 0, rng.range(-12, 12), rng.range(10, 60), rng.range(0.7, 1.1), delay=rng.range(0, 0.35))
    for i in range(14):
        ps.spawn(fx.MOTE, rng.range(-6, 6), 0, rng.range(-6, 6), rng.range(30, 90), rng.range(0.6, 1.0), delay=rng.range(0, 0.5))
    st = [0.0]

    class F:
        def update(self, dt):
            st[0] += dt
            ps.update(dt)

        def draw(self, p):
            ps.draw(p)
    return F()


# 17b. 내려친 자리에서 번지는 빛 (n2-flare, N2-fix 4): 빛 층만. 바닥(기준점) 위로 넓게 반달 모양, 바닥을 따라 더 멀리,
#      가장자리는 찢긴 빛살. 화면 가장자리 빛(주인공의 체력 낮음 신호와 같은 꼴)을 대신한다. 게임이 0.35초에 걸쳐 알파를 줄인다.
FLARE_W, FLARE_H, FLARE_OY = 560, 220, 200


def _flare_painter(seed=2265):
    w, h = FLARE_W, FLARE_H
    p = fx.Painter(w, h, w // 2, FLARE_OY, seed=seed)
    X, Y = p.X, -p.Y                                        # Y: 위로 +
    ang = np.arctan2(np.maximum(Y, 0) + 0.5, X)             # 0 = 오른쪽 바닥, pi/2 = 위, pi = 왼쪽 바닥
    rng = np.random.default_rng(seed)
    k = np.arange(1, 9)[:, None, None]
    ph = rng.uniform(0, 2 * np.pi, (8, 1, 1))
    amp = rng.uniform(0.3, 1.0, (8, 1, 1)) / k ** 0.8
    torn = (amp * np.sin(ang[None] * k * 5.3 + ph)).sum(0)  # 불규칙한 빛살 (고른 해살이 아니게)
    rays = 0.82 + 0.16 * torn
    flat = 1 + 1.6 * np.cos(ang) ** 4                       # 바닥을 따라 훨씬 멀리
    r = np.hypot(X / (175 * flat), Y / 165) / rays
    up = np.clip((Y + 6) / 6, 0, 1)                         # 바닥 아래로는 거의 안 번진다
    body = np.clip(1 - r, 0, 1) ** 1.5 * up
    p.light += (body * 160)[..., None] * np.array(C[1], np.float32) / 255.0
    p.light += (np.clip(1 - r * 1.6, 0, 1) ** 1.6 * up * 150)[..., None] * np.array(C[2], np.float32) / 255.0
    p.light += (np.clip(1 - r * 4.0, 0, 1) ** 2 * up * 120)[..., None] * np.array(C[3], np.float32) / 255.0   # 닿은 점의 뜨거운 심
    floor = np.clip(1 - np.abs(Y) / 6, 0, 1) * np.clip(1 - np.abs(X) / 275, 0, 1) ** 1.2   # 바닥 윗면을 달리는 얇은 빛
    p.light += (floor * 150)[..., None] * np.array(C[3], np.float32) / 255.0
    return p


def build_flare(look):
    p = _flare_painter()
    frames = [p.images()]
    if look:
        from PIL import Image
        w, h = FLARE_W, FLARE_H
        base = np.zeros((h, w, 3), np.float32) + np.array((20, 16, 28), np.float32)
        base[FLARE_OY:] = (70, 22, 30)                       # 바닥 칸 자리
        lg = np.asarray(frames[0][1], np.float32)
        out = np.clip(base + lg[..., :3] * lg[..., 3:] / 255.0 * 0.85, 0, 255).astype(np.uint8)
        path = os.path.join(fx.ROOT, 'shots', 'fx', 'n2-flare.png')
        Image.fromarray(out).resize((w * 2, h * 2), Image.NEAREST).save(path)
        print('본다', path)
        return
    fx.export('n2-flare', dict(size=[FLARE_W, FLARE_H], origin=[FLARE_W // 2, FLARE_OY], duration=1 / 30, fps=30), [frames])
    export_json('n2-flare', {})
    print('구움 n2-flare')


# 18. 발밑에서 치솟는 기운 (n2-cast): 바닥 기준. 진홍 혀 여럿이 솟아 흩어진다 (0.5초)
CAST_META = dict(size=[120, 160], origin=[60, 150], duration=0.5, fps=30, options=dict(life=0.5, seed=2271))


def _cast(p, t, o):
    rng = fx.Rng(o['seed'])
    X, Y = p.X, p.Y
    idx = np.full(X.shape, -1, np.int64)
    rise = fx.out_expo(min(1.0, t / 0.4))
    for i in range(5):
        x0 = (i - 2) * 10 + rng.range(-3, 3)
        L = (64 - abs(i - 2) * 14 + rng.range(-8, 8)) * rise
        top = -L
        fall = fx.smooth(0.45, 1.0, t)
        bot = -L * fall
        tt = (bot - Y) / max(1.0, L - L * fall + 1e-3)
        hw = (2.4 - abs(i - 2) * 0.3) * np.clip((Y - top) / max(L, 1) * 1.6, 0.25, 1.0)
        sway = np.sin(-Y * 0.12 + i * 1.3 + t * 9) * 2
        shape = (Y <= bot) & (Y >= top) & (np.abs(X - x0 - sway) <= hw * np.clip((Y - top) / max(L * 0.6, 1), 0, 1) ** 0.7)
        heat = np.clip(1 - (bot - Y) / max(L, 1), 0, 1) * (1 - t)
        ci = np.where(heat > 0.75, 3, np.where(heat > 0.4, 2, np.where(heat > 0.15, 1, 0)))
        idx = np.where(shape & (ci > idx), ci, idx)
    rough = hash01(np.round(X / 2).astype(np.int64) * 13 + np.round(Y / 2).astype(np.int64) * 29 + int(t * 15))
    idx = np.where((idx <= 1) & (rough < 0.55), -1, idx)
    p.put_ramp(full(p), idx, C)
    p.light += (np.clip(1 - np.abs(X) / 46, 0, 1) * np.clip(1 + Y / (120 * rise + 1), 0, 1) * (Y < 2) * 100 * (1 - t))[..., None] * np.array(C[2], np.float32) / 255.0


# ---------------------------------------------------------------------------------------------------------
# 19. 검기 예고 타일 (n2-qi-warn): 바닥 윗면 기준, 폭 24 타일. 검기 판정 높이(72px = 36 논리)의 빛 장막 + 밝은 바닥 줄 + 높이 눈금.
QIW_TILE = 24
QIW_H = 36
QIW_FRAMES = ('dim', 'fill0', 'fill1', 'lock0', 'lock1', 'calm', 'head')


def _qiw_tile(name):
    w, h = QIW_TILE, QIW_H + 10
    j = QIW_FRAMES.index(name)
    p = fx.Painter(w, h, 0, h - 4, seed=2281 + j)
    X, Y = p.X, p.Y
    up = -Y / QIW_H
    k = {'dim': 0.35, 'fill0': 1.0, 'fill1': 0.85, 'lock0': 1.3, 'lock1': 1.0, 'calm': 1.0, 'head': 1.2}[name]
    top = 0.85 + 0.15 * np.sin(X * 0.4 + j * 1.7)
    v = np.clip(1 - up / top, 0, 1) ** 1.6 * (up >= 0)
    streak = 0.75 + 0.25 * hash01(np.round(X / 2).astype(np.int64) * 3 + j)
    p.light += (v * streak * 80 * k)[..., None] * np.array(WARN[2], np.float32) / 255.0
    rim = np.exp(-((up - top) / 0.07) ** 2) * (up >= 0)            # 장막 윗자락: 판정 높이에 맺힌 옅은 빛 (선이 아니라 번짐)
    p.light += (rim * 45 * k)[..., None] * np.array(WARN[2], np.float32) / 255.0
    idx = np.full(X.shape, -1, np.int64)
    line = (Y > -2.0) & (Y <= 0)                                 # 바닥 줄 (달려올 길)
    bright = {'dim': 1, 'fill0': 2, 'fill1': 2, 'lock0': 4, 'lock1': 3, 'calm': 3, 'head': 3}[name]
    idx = np.where(line, bright, idx)
    idx = np.where(line & (Y > -1.0) & (name != 'dim'), min(4, bright + 1), idx)
    for i in range(2):                                            # 판정 높이: 줄이 아니라 장막 윗자락에 뜬 불티 두 점 (뛰어넘어야 할 높이)
        hx = (j * 5 + i * 11 + 3) % w
        hy = -QIW_H * (0.85 + 0.15 * math.sin(hx * 0.4 + j * 1.7))
        p.px(hx, hy, WARN[1] if name == 'dim' else WARN[2])
        if name != 'dim':
            p.px(hx + 1, hy, WARN[1])
    if name != 'dim':
        for i in range(2):                                        # 바닥을 따라 앞으로 달리는 빛 결 (화살 대신 빛의 흐름)
            x0 = (j * 7 + i * 12) % w
            run = (np.abs(X - x0) <= 3.5) & (Y > -4) & (Y <= -2) & (np.abs(X - x0) <= 3.5 - (-Y - 2) * 1.5)
            idx = np.where(run, 3, idx)
    if name == 'head':                                            # 끝(벽·바닥 끝): 솟은 눈금 + 판정 높이까지 옅은 기둥 끝
        tick = (X >= w - 2.5) & (X <= w - 0.5) & (Y <= 0) & (Y >= -QIW_H)
        idx = np.where(tick & (hash01(np.round(Y / 2).astype(np.int64)) < 0.7), 2, idx)
    for i in range(3):
        q = ((j * 0.31 + i * 0.37) % 1.0)
        p.px((i * 9 + j * 3) % w, -QIW_H * 0.8 * q - 2, WARN[3] if q < 0.4 else WARN[2])
    p.put_ramp(full(p), idx, WARN)
    return p.images()


def build_qiw(look):
    frames = [_qiw_tile(n) for n in QIW_FRAMES]
    path = fx.contact([f for f in frames for _ in range(3)], os.path.join(fx.ROOT, 'shots', 'fx', 'n2-qi-warn.png'), zoom=4, cols=9,
                      label='n2-qi-warn ' + ' '.join(QIW_FRAMES), actor=HERO, origin=[0, QIW_H + 6])
    if look:
        print('본다', path)
        return
    fx.export('n2-qi-warn', dict(size=[QIW_TILE, QIW_H + 10], origin=[0, QIW_H + 6], duration=len(QIW_FRAMES) / 30, fps=30), [frames])
    export_json('n2-qi-warn', {'beam_frames': list(QIW_FRAMES)})
    print('구움 n2-qi-warn')


# 20. 오버로드 폭발 (n2-burst): 가운데 기준. 흰 덩어리 -> 진홍 불덩이 몸통이 부풀며 찢긴 혀로 밀려 나감(겹 셋, 어긋난 시각)
#     -> 바깥 가장자리 들쭉날쭉한 불길 띠가 판정 반지름(400px = 200 논리)까지 -> 검붉게 식으며 연기·불티. 0.9초.
BURST_META = dict(size=[480, 480], origin=[240, 240], duration=0.9, fps=30, options=dict(seed=2291))
BURST_R = 200.0


def _band(*hexes):
    """불덩이가 식어 가는 색 띠를 직접 고른다 (흰색에서 시작하지 않는 겹: 가장자리·몸통·그늘)."""
    return [fx.hexc(h) for h in hexes]


BURST_CORE = _band('#ffffff', '#fff0f0', '#ffb4b4', '#ec3a48', '#a81430', '#4a0a1c', '#2a0612')
BURST_PINK = _band('#ffd0d4', '#ffb4b4', '#f46a78', '#ec3a48', '#a81430', '#4a0a1c', '#2a0612')
BURST_BODY = _band('#f2505e', '#ec3a48', '#c82238', '#a81430', '#6e0c24', '#4a0a1c', '#2a0612')
BURST_RIM = _band('#c82238', '#a81430', '#7c0e28', '#4a0a1c', '#33081a', '#2a0612', '#1c0410')
def _shift(band, k):
    """색 띠를 k단 어둡게 시작 (같은 나이의 불덩이라도 색이 갈리게)."""
    return band[k:] + [band[-1]] * k


BURST_SHADE = _band('#5a0c20', '#4a0a1c', '#33081a', '#2a0612', '#1c0410', '#1c0410', '#14030c')


def _burst_create(o):
    """make_fx2.over_create의 짜임(불덩이가 겹쳐 몸통·혀를 만든다)을 따르되, N2-fix: 가장 밝은 순간에도 깊이가 있게.
    겹마다 색 띠를 따로 준다: 흰 심(작게, 덩어리의 1/5 안) -> 밝은 분홍 -> 진홍 몸통 -> 어두운 진홍 가장자리.
    가장자리는 둥근 덩이가 아니라 찢어진 혀(지름 방향으로 작아지는 불덩이 줄), 몸통 안에 어두운 그늘 덩이(불길 사이의 틈).
    빛은 작게 (큰 빛 원판이 '솜'처럼 보였다). 고리 테두리는 그리지 않는다."""
    rng = fx.Rng(o['seed'])
    ps = fx.Particles(rng, C)
    ps.cool_pow = 1.0
    ps.flame_glow = 0.55                                         # 불덩이 빛을 줄여 그늘·어두운 가장자리가 씻기지 않게
    lights = fx.Lights()
    lights.add(0, 0, 90, C[2], 70, 0.4)
    lights.add(0, 0, 34, C[3], 50, 0.12)
    for i in range(90):                                          # 판정 반지름까지 닿는 들쭉날쭉한 어두운 가장자리 (작은 불덩이)
        a = rng.range(0, TAU)
        spd = rng.range(1300, 1950)
        ps.spawn(fx.FLAME, math.cos(a) * 24, math.sin(a) * 24, math.cos(a) * spd, math.sin(a) * spd, rng.range(0.2, 0.4),
                 rng.range(4, 12), rng.range(0.02, 0.05), ramp=BURST_RIM)
    for wave, (d0, n, sp0) in enumerate(((0.0, 11, 700), (0.06, 9, 600), (0.13, 8, 500))):   # 혀 세 겹: 끝은 어둡고 찢긴다
        for j in range(n):
            a = TAU * (j + wave * 0.37) / n + rng.range(-0.25, 0.25)
            reach = rng.range(0.65, 1.3) * (1 - wave * 0.12)
            bend = rng.range(-0.18, 0.18)
            for k in range(16):
                spd = (sp0 + 95 * k + rng.range(-50, 50)) * reach
                bb = a + bend * k / 16 + rng.range(-0.05, 0.05)
                ramp = _shift(BURST_BODY, rng.int(0, 2)) if k < 6 else _shift(BURST_RIM, rng.int(0, 2))
                ps.spawn(fx.FLAME, 0, 0, math.cos(bb) * spd, math.sin(bb) * spd, rng.range(0.22, 0.4),
                         max(2.5, (26 - 1.6 * k) * reach * (1 - wave * 0.15)), d0 + 0.004 * k, ramp=ramp)
    for _ in range(58):                                          # 진홍 몸통 (색 띠를 0~2단 어긋나게 시작: 같은 순간에도 명암이 갈린다)
        a = rng.range(0, TAU)
        sp = rng.range(140, 900)
        ps.spawn(fx.FLAME, math.cos(a) * 8, math.sin(a) * 8, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.26, 0.55),
                 rng.range(14, 34), rng.range(0.0, 0.03), ramp=_shift(BURST_BODY, rng.int(0, 2)))
    for _ in range(26):                                          # 그늘: 몸통 안 불길 사이의 어두운 틈
        a = rng.range(0, TAU)
        sp = rng.range(120, 640)
        r0 = rng.range(10, 40)
        ps.spawn(fx.FLAME, math.cos(a) * r0, math.sin(a) * r0, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.3, 0.6),
                 rng.range(9, 20), rng.range(0.01, 0.05), ramp=BURST_SHADE)
    for _ in range(14):                                          # 밝은 분홍: 가운데 둘레
        a = rng.range(0, TAU)
        sp = rng.range(60, 420)
        ps.spawn(fx.FLAME, math.cos(a) * 6, math.sin(a) * 6, math.cos(a) * sp, math.sin(a) * sp, rng.range(0.16, 0.3),
                 rng.range(12, 22), rng.range(0.0, 0.03), ramp=BURST_PINK)
    for _ in range(6):                                           # 흰 심: 작게, 금방 분홍으로 식는다
        ps.spawn(fx.FLAME, rng.range(-8, 8), rng.range(-8, 8), rng.range(-120, 120), rng.range(-120, 120), rng.range(0.08, 0.14),
                 rng.range(7, 12), ramp=BURST_CORE)
    ps.burst(fx.SPARK, 0, 0, 50, (600, 1700), (0.3, 0.6), up=60, size=(1.4, 2.4))
    ps.burst(fx.CHUNK, 0, 0, 36, (300, 1100), (0.4, 0.75), up=160, size=(2.0, 3.0), ramp=D)
    ps.burst(fx.EMBER, 0, 0, 30, (80, 320), (0.45, 0.8), delay=(0.15, 0.4))
    st = [0.0]

    class F:
        def update(self, dt):
            st[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            ps.draw(p)
            lights.draw(p)
    return F()


# 21. 남는 불 (n2-fire): 바닥 기준, 반복 6장. 낮은 혀 둘셋 + 불티
FIRE_META = dict(size=[40, 56], origin=[20, 50], duration=0.4, fps=15, options=dict(period=0.4, seed=2301))


def _fire(p, ph, o):
    X, Y = p.X, p.Y
    idx = np.full(X.shape, -1, np.int64)
    for i, (x0, L, w) in enumerate(((0, 26, 6), (-6, 16, 4), (6, 18, 4))):
        L = L * (0.8 + 0.25 * math.sin(TAU * ph + i * 2.1))
        t = -Y / L
        sway = np.sin(t * 4 + TAU * ph * 2 + i) * 2 * t
        shape = (t >= 0) & (t <= 1) & (np.abs(X - x0 - sway) <= w * (1 - np.clip(t, 0, 1)) ** 0.8)
        heat = 1 - t
        ci = np.where(heat > 0.7, 3, np.where(heat > 0.45, 2, np.where(heat > 0.2, 1, 0)))
        idx = np.where(shape & (ci > idx), ci, idx)
    p.put_ramp(full(p), idx, C)
    for i in range(2):
        q = (ph + i * 0.5) % 1.0
        p.px(math.sin(q * 6 + i) * 4, -10 - q * 30, C[3] if q < 0.4 else C[2])
    p.glow(0, -6, 16, C[2], 60)


# 22. 궁극기 컷인 눈 띠 (n2-cutin): N2-fix 2부터 PixelLab으로 새로 만든 눈 가까이 그림(1배 396x112, 간수 화풍 기준)을
#     게임이 2배(점 2px)로 놓는다. 예전(N2)은 얼굴 초상(face_a·face_b)의 눈 둘레를 4~5배로 키워 뭉개졌다.
#     양옆 끝은 찢긴 모양으로 지워 띠에 녹아들게 한다 (네모난 끝이 보이지 않게).
CUT_SRC = os.path.join('assets', 'sprites', 'pixellab', 'origin_v6', 'raw_cutin', 'eyes_1x.png')
CUT_IRIS = ((135, 57), (252, 57))         # 1배 그림에서 두 눈동자 가운데 (번쩍임·빛줄기가 여기서 나간다)


def build_cutin(look):
    from PIL import Image
    src = Image.open(os.path.join(fx.ROOT, CUT_SRC)).convert('RGBA')
    w, h = src.size
    a = np.asarray(src).copy()
    xs = np.arange(w)[None, :].repeat(h, 0)
    ys = np.arange(h)[:, None].repeat(w, 1)
    edge = np.minimum(xs, w - 1 - xs).astype(np.float32)            # 양옆 끝까지의 거리
    tear = 10 + 18 * hash01(ys // 3 * 7 + (xs < w // 2) * 1000) + 6 * np.sin(ys * 0.35)
    keep = edge > tear
    keep &= ~((edge < tear + 14) & (hash01(xs // 2 * 131 + ys // 2 * 17) < 0.45))   # 끝 가까이는 조각조각
    a[..., 3] = np.where(keep & (a[..., 3] > 127), 255, 0)
    rgb = Image.fromarray(a[..., :3]).quantize(colors=60, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    out = np.zeros(a.shape, np.uint8)
    out[..., :3] = np.asarray(rgb)
    out[..., 3] = a[..., 3]
    sheet = Image.fromarray(out, 'RGBA')
    if look:
        path = os.path.join(fx.ROOT, 'shots', 'fx', 'n2-cutin.png')
        big = Image.new('RGB', (w * 2 + 80, h * 2 + 40), (8, 2, 6))
        sb = sheet.resize((w * 2, h * 2), Image.NEAREST)
        big.paste(sb, (40, 20), sb)
        big.save(path)
        print('본다', path)
        return
    sheet.save(os.path.join(fx.ROOT, 'assets', 'effects', 'n2-cutin.png'))
    info = {'id': 'fx/n2-cutin', 'frames': 1, 'frameSize': [w, h], 'columns': 1, 'fps': 1, 'loop': False, 'pivot': [w // 2, h // 2],
            'scale': 2, 'source': 'tools/fx_n2.py: ' + CUT_SRC.replace(os.sep, '/') + ' (PixelLab create_image_pro, 간수 화풍 기준) 양옆 끝을 찢어 64색으로'}
    json.dump(info, open(os.path.join(fx.ROOT, 'assets', 'effects', 'n2-cutin.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    gp = os.path.join(fx.ROOT, 'assets', 'light', 'glow_n2-cutin.png')
    if os.path.exists(gp):
        os.remove(gp)
    print('구움 n2-cutin')


# 22b. 눈 띠를 채우는 것 (n2-cutin-fx, N2-fix 2): 띠 전체(960x120 논리 = 1920x240)에 진행도(0~1)에 따라 12장, 줄 = P1·2 / P3.
#      - 띠 위아래 가장자리: 찢긴 진홍 빛 (곧은 테두리 대신)
#      - 눈에서 양옆으로 달려 나가는 진홍 빛줄기·속도선 (눈 그림 밖의 빈 띠를 채운다)
#      - 눈을 뜨는 순간(진행 0.16~0.36) 두 눈동자 높이에서 흰·분홍 빛줄기가 띠 끝까지 번쩍 뻗는다
#      게임은 띠(검은 판) -> 이 시트 -> 눈 그림 -> 눈동자 번쩍임 순서로 그린다.
CUTFX_W, CUTFX_H, CUTFX_N = 960, 120, 12
CUTFX_META = dict(size=[CUTFX_W, CUTFX_H], origin=[CUTFX_W // 2, CUTFX_H // 2], duration=1.0, fps=12)


def _cutfx_frame(t, p3, seed):
    w, h = CUTFX_W, CUTFX_H
    p = fx.Painter(w, h, w // 2, h // 2, seed=seed)
    X, Y = p.X, p.Y
    rng = fx.Rng(seed)
    idx = np.full(X.shape, -1, np.int64)
    lum = np.zeros(X.shape, np.float32)
    life = min(1.0, t / 0.16) * (1.0 if t < 0.82 else max(0.0, (1.0 - t) / 0.18))   # 띠가 열리고 닫히는 것과 같은 박자
    # 1) 위아래 가장자리의 찢긴 빛 (혀가 안쪽으로)
    k = 1.5 if p3 else 1.0
    step = int(t * 24)                                        # 혀는 두 장마다 다시 솟는다 (일렁임)
    cell = np.floor((X + 4 * np.sin(Y * 0.3 + step)) / 9).astype(np.int64)
    for sgn in (-1, 1):
        hsh = hash01(cell * 13 + step * 7 + p3 * 3 + (sgn > 0) * 101)
        hgt = (3 + 11 * hsh ** 1.6 * k) * (0.5 + 0.5 * life)
        cx = (cell + 0.5 + (hash01(cell * 5 + (sgn > 0) * 77) - 0.5) * 0.5) * 9
        hw = 2.5 + 2.5 * hash01(cell * 3 + step)
        d = h / 2 - sgn * Y                                   # 그 가장자리에서 안쪽으로 잰 거리
        f = d / np.maximum(hgt, 1)
        lean = (hash01(cell * 11) - 0.5) * 6 * f              # 혀 끝이 옆으로 눕는다
        on = (d >= 0) & ((f < 1) & (np.abs(X - cx - lean) < hw * np.clip(1 - f, 0, 1) ** 0.8 + 0.3) | (d < 1.5))
        ci = np.where(f < 0.2, 3, np.where(f < 0.55, 2, 1))
        idx = np.where(on & (ci > idx), ci, idx)
        lum += on * np.clip(1 - f, 0, 1) * 0.8
    # 2) 눈에서 양옆으로 달려 나가는 빛줄기 (눈 그림 밖, |x| > 150부터 보인다)
    n = 96 if p3 else 72
    for i in range(n):
        side = 1 if i % 2 else -1
        y = round(rng.range(-50, 50))
        t0 = rng.range(-0.3, 0.75)
        v = rng.range(900, 1600)
        L = rng.range(40, 200) * (1.3 if p3 else 1.0)
        thick = 1.0 if rng.range(0, 1) < 0.3 else 0.5             # 셋에 하나는 두 줄 굵기
        head = 150 + (t - t0) * v
        if head < 150 or head - L > w / 2 + 20:
            continue
        x1, x0 = head, max(150.0, head - L)
        u = side * X
        seg = (np.abs(Y - 0.5 - y) < thick) & (u >= x0) & (u <= x1)
        if not seg.any():
            continue
        q = (u - x0) / max(1.0, x1 - x0)                      # 0 = 꼬리, 1 = 머리
        ci = np.where(q > 0.85, 3, np.where(q > 0.45, 2, 1))
        idx = np.where(seg & (ci > idx), ci, idx)
        lum += seg * (0.6 + 1.2 * q) * life
    # 3) 눈을 뜨는 순간: 두 눈동자 높이(y 1)에서 흰·분홍 빛줄기가 띠 끝까지
    fl = max(0.0, 1 - abs(t - 0.24) / 0.12) if t < 0.4 else 0.0
    if fl > 0:
        reach = 150 + (w / 2 - 150) * min(1.0, (t - 0.12) / 0.14)
        for dy, wid in ((1, 1.6), (-5, 0.6), (7, 0.6)):
            u = np.abs(X)
            q = np.clip(1 - (u - 120) / max(1.0, reach - 120), 0, 1)
            seg = (np.abs(Y - dy) < wid * (0.4 + 0.6 * q) + 0.2) & (u >= 120) & (u <= reach)   # 끝으로 갈수록 가늘게
            ci = np.where(q > 0.6, 4, np.where(q > 0.25, 3, 2))
            idx = np.where(seg & (ci > idx), ci, idx)
            lum += seg * fl * 2.0
        p.light += (np.clip(1 - np.abs(Y - 1) / 26, 0, 1) ** 2 * np.clip(1 - np.abs(X) / (w / 2), 0, 1) * 150 * fl)[..., None] \
            * np.array(C[2], np.float32) / 255.0
    p.put_ramp(full(p), idx, C)
    p.light += (np.clip(lum, 0, 2) * 70)[..., None] * np.array(C[2], np.float32) / 255.0
    return p.images()


def build_cutin_fx(look):
    rows = [[_cutfx_frame((i + 0.5) / CUTFX_N, p3, 2291 + p3 * 7) for i in range(CUTFX_N)] for p3 in (0, 1)]
    if look:
        from PIL import Image
        eye = Image.open(os.path.join(fx.ROOT, 'shots', 'fx', 'n2-cutin.png')) if os.path.exists(os.path.join(fx.ROOT, 'shots', 'fx', 'n2-cutin.png')) else None
        tiles = []
        for r, frames in enumerate(rows):
            for i in (1, 2, 3, 5, 8, 10):
                c, l = frames[i]
                c = np.asarray(c, np.float32)
                l = np.asarray(l, np.float32)
                base = np.zeros((CUTFX_H, CUTFX_W, 3), np.float32) + np.array((8, 2, 6), np.float32)
                al = c[..., 3:] / 255.0
                img = base * (1 - al) + c[..., :3] * al + l[..., :3] * l[..., 3:] / 255.0 * 0.85
                im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((CUTFX_W * 2, CUTFX_H * 2), Image.NEAREST)
                if eye is not None:
                    e = eye.crop((40, 20, eye.width - 40, eye.height - 20))
                    im.paste(e, (CUTFX_W - e.width // 2, CUTFX_H - e.height // 2))
                tiles.append(im)
        out = Image.new('RGB', (CUTFX_W * 2, len(tiles) * (CUTFX_H * 2 + 6)), (40, 40, 40))
        for i, t in enumerate(tiles):
            out.paste(t, (0, i * (CUTFX_H * 2 + 6)))
        path = os.path.join(fx.ROOT, 'shots', 'fx', 'n2-cutin-fx.png')
        out.save(path)
        print('본다', path)
        return
    fx.export('n2-cutin-fx', CUTFX_META, rows)
    export_json('n2-cutin-fx', {})
    print('구움 n2-cutin-fx')


# ---------------------------------------------------------------------------------------------------------
ONCE = {
    'n2-ribbon': (RIB_META, timed(_ribbon), 32),
    'n2-sparks': (SPARKS_META, _sparks_create, 3),
    'n2-fold': (FOLD_META, timed(_fold), 16),
    'n2-reform': (REFORM_META, _reform_create, 1),
    'n2-pull': (PULL_META, _pull_create, 1),
    'n2-thorns': (THORNS_META, timed(_thorns), 1),
    'n2-rise-dust': (RISE_META, _rise_create, 1),
    'n2-scorch': (SCORCH_META, timed(_scorch), 2),
    'n2-hero-cut': (HCUT_META, timed(_hcut), 2),
    'n2-ceiling': (CEIL_META, _ceil_create, 2),
    'n2-cast': (CAST_META, timed(_cast), 1),
    'n2-burst': (BURST_META, _burst_create, 1),
}
LOOPS = {
    'n2-blade-aura': (AURA_META, periodic(_aura), 64),
    'n2-blade-core': (CORE_META, periodic(_core), 16),
    'n2-bow': (BOW_META, periodic(_bow), 16),
    'n2-stuck': (STUCK_META, periodic(_stuck), 1),
    'n2-meteor-tail': (MTAIL_META, periodic(_mtail), 1),
    'n2-fire': (FIRE_META, periodic(_fire), 1),
}
LOOK_ROWS = {'n2-blade-aura': [0, 1, 2, 3, 16, 17, 18, 19, 26, 27], 'n2-blade-core': [0, 4, 6], 'n2-bow': [0, 4, 6, 12],
             'n2-ribbon': [0, 4, 8, 12], 'n2-fold': [0, 4, 6]}
BLADE_UNDER = ('n2-blade-aura', 'n2-blade-core', 'n2-fold')


def build(name, look, loop):
    meta, create, nv = (LOOPS if loop else ONCE)[name]
    rows = [fx.render(meta, create, variant=v) for v in (range(nv) if not look else LOOK_ROWS.get(name, range(nv)))]
    shown = [f for r in rows for f in r]
    if name in BLADE_UNDER:                                       # 모아 보기: 검 그림을 겹쳐 본다 (색 층 위, 기운은 검 뒤)
        shown = [_with_blade(c, l, v, name) for v, r in zip(LOOK_ROWS.get(name, range(nv)), rows) for (c, l) in r]
    path = fx.contact(shown, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=3 if meta['size'][0] < 200 else 1,
                      cols=len(rows[0]), origin=meta['origin'], actor=HERO, label=f'{name} {len(rows[0])}f x {len(rows)}')
    if look:
        print('본다', path)
        return
    fx.export(name, dict(meta), rows)
    export_json(name, {'loop': True} if loop else {})
    print('구움', name)


def _with_blade(color, light, v, name):
    from PIL import Image
    d = v // 4 if name == 'n2-blade-aura' else v
    b = Image.open(os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', f'origin_blade_{d:02d}_1.png')).convert('RGBA')
    b = b.resize((64, 64), Image.NEAREST)                         # 128 그림(2px 도트) -> 논리 64
    w, h = color.size
    out = color.copy()
    if name == 'n2-blade-core':
        under = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        under.alpha_composite(b, ((w - 64) // 2, (h - 64) // 2))
        under.alpha_composite(color)
        return under, light
    out.alpha_composite(b, ((w - 64) // 2, (h - 64) // 2))
    return out, light


OTHER = {'n2-shaft': build_shaft, 'n2-flare': build_flare, 'n2-cutin-fx': build_cutin_fx, 'n2-qi-warn': build_qiw, 'n2-cutin': build_cutin}
ALL = list(LOOPS) + list(ONCE) + list(OTHER)


def main(argv):
    look = '--look' in argv
    names = [a for a in argv if not a.startswith('--')] or ALL
    for name in names:
        if name in OTHER:
            OTHER[name](look)
        elif name in ONCE:
            build(name, look, False)
        elif name in LOOPS:
            build(name, look, True)
        else:
            print('모르는 이름', name)


if __name__ == '__main__':
    main(sys.argv[1:])
