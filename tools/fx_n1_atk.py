"""N1 (2026-12-11) 최종보스 N-00 공격 연출 시트 (haze-fx 절차, fxkit). 예고(노랑)는 tools/fx_n1.py, 여기는 진홍(공격 자체).

사용자(12/11): "현재 너무 그냥 무기 픽셀만 움직이는 느낌이다 ... 검기를 날린다거나 ... 이펙트가 너무 적음."
그래서 공격을 세 겹으로 본다: ① 모음(검이 떨며 달아오름, 빛이 빨려 듦) ② 날아감(굵은 검기 꼬리·공기 갈라짐) ③ 닿음과 남음(바닥 금·파편·먼지 고리·불티).

  n1-qi          검기 꼬리 마디 (128방향 타일, 게임이 날아간 길 위에 잇는다). 장: fresh / mid / old / torn / flash
                 굵은 진홍 몸 + 흰 심 + 짙은 테, 바깥으로 짧은 공기 갈라짐 결. 오래된 마디일수록 가늘고 끝이 찢긴다.
  n1-fan-qi      부채 베기의 겹 검기 (초승달, 한 번 재생). 줄 0 바깥 큰 겹 / 줄 1 안쪽 겹 (게임이 시간·자리를 어긋나게 세 번 낸다)
  n1-crack       바닥 금 (오래 남고 식는다): 줄 0 작은 것(검 비·조각) / 줄 1 큰 것(대검·낙하·검기 파도)
  n1-dust        닿는 순간 먼지 고리 + 파편 + 불티 (한 번 재생): 줄 0 작은 것 / 줄 1 큰 것
  n1-blade-glow  모음: 검 둘레가 달아오르는 진홍 빛 (반복, 게임이 예고 진행에 맞춰 세기를 고른다)
  n1-floor-glow  N-00 아래 바닥의 진홍 빛 + 먼지 (반복): 줄 = 페이즈 1·2·3 (갈수록 진하다)
  n1-pillar      대검 궁극기의 빛 기둥 (세로 타일): 장 open / full0 / full1 / fade
  n1-burst-ring  오버로드 겹 고리 (한 번 재생, 게임이 세 번 어긋나게 낸다)
  n1-ash         재 (반복, 화면 여기저기에 흩뿌린다)
  n1-qi-wave     검기 파도 (반복): 바닥을 달리는 진홍 초승달 물결 (뛰어넘을 높이)

  python tools/fx_n1_atk.py --look [이름...]   모아 보기 (shots/fx/<이름>.png)
  python tools/fx_n1_atk.py [이름...]          assets/effects/<이름>.png·json, assets/light/glow_<이름>.png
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
C = RAMPS['crimson']                 # #4a0a1c #a81430 #ec3a48 #ffb4b4 #ffffff (N-00 검과 같은 진홍)
D = RAMPS['dust']
INK = fx.hexc('#1c0410')
SRC = 'tools/fx_n1_atk.py + tools/fxkit.py (code-drawn, numpy, no image model)'
HERO = os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', 'hero6_idle_1.png')


def smooth(a, b, x):
    return fx.smooth(a, b, x)


def hash01(a):
    a = (np.asarray(a, np.int64) * 0x9E3779B1 + 0x7F4A7C15) & 0xFFFFFFFF
    a = (a ^ (a >> 15)) * 0x2C1B3C6D & 0xFFFFFFFF
    a = (a ^ (a >> 12)) * 0x297A2D39 & 0xFFFFFFFF
    return ((a ^ (a >> 15)) & 0xFFFF) / 65535.0


def full(p):
    return (slice(0, p.h), slice(0, p.w))


def timed(draw_fn):
    """draw_fn(p, t, o) (t = 0~1 진행)로 그리는 한 번 재생 이펙트."""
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


def export_json(name, extra):
    jp = os.path.join(fx.ROOT, 'assets', 'effects', name + '.json')
    data = json.load(open(jp, encoding='utf-8'))
    data.update(extra, source=SRC)
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


# ---------------------------------------------------------------------------------------------------------
# 1. 검기 꼬리 마디 (n1-qi)
QI_FRAMES = ('fresh', 'mid', 'old', 'torn', 'flash')
QI_HW = {'fresh': 8.0, 'mid': 6.5, 'old': 4.5, 'torn': 3.0, 'flash': 2.5}


def _qi_tile(v, name):
    import make_enemy_fx as E
    S = E.SEG_SIZE
    p = fx.Painter(S, S, S // 2, S // 2, seed=v * 7 + QI_FRAMES.index(name))
    inside, s, vs = E._seg_grid(p, v)
    hw = QI_HW[name]
    vv = np.abs(vs)
    cell = np.floor(s * 9).astype(np.int64)                 # 마디 안 9칸: 가장자리를 칸마다 고르지 않게
    rough = hash01(cell * 31 + (vs > 0) * 7 + v * 3)
    edge = hw - (rough * (2.2 if name in ('old', 'torn') else 1.8)) + (0.6 if name == 'fresh' else 0.0)
    if name == 'torn':
        edge = np.where(rough < 0.3, edge * 0.35, edge)        # 찢긴 끝: 군데군데 끊긴다
    body = vv <= edge
    idx = np.full(vv.shape, -1, np.int64)
    if name == 'flash':                                      # 찌르기 순간 한 번 번쩍이는 줄: 가는 흰 심 + 분홍 테
        idx = np.where(vv <= 2.5, 3, idx)
        idx = np.where(vv <= 1.2, 4, idx)
        lum = np.clip(1 - vv / 9.0, 0, 1) ** 1.5 * 0.9
        light = C[3]
    else:
        idx = np.where(body, 2, idx)
        idx = np.where(body & (vv > edge - 1.0), 1, idx)
        idx = np.where(body & (vv > edge - 0.0001) & (vv > edge - 0.5), 0, idx)
        core = {'fresh': 2.2, 'mid': 1.6, 'old': 0.9, 'torn': 0.0}[name]
        idx = np.where(body & (vv <= core * 1.8), 3, idx)
        idx = np.where(body & (vv <= core), 4, idx)
        # 몸 안의 결: 진행 방향으로 흐르는 밝은 줄 (고르지 않게)
        streak = body & (np.abs(vs - (rough - 0.5) * hw) < 0.6) & (((s * 3 + rough) % 1.0) < 0.45)
        idx = np.where(streak & (idx == 2), 3, idx)
        rough2 = hash01(np.floor(s * 5).astype(np.int64) * 17 + v * 5 + 3)
        dark = body & (np.abs(vs - (rough2 - 0.5) * hw * 1.2) < 0.7) & (((s * 2 + rough2) % 1.0) < 0.5) & (vv > core * 1.8)
        idx = np.where(dark & (idx == 2), 1, idx)                # 짙은 결: 매끈한 광선이 아니라 찢긴 기운으로
        if name == 'fresh':                                  # 공기 갈라짐: 몸 바깥 짧은 결 (양쪽, 마디마다 다르게)
            for side in (-1, 1):
                off = hw + 3.0 + rough * 2.0
                split = (np.abs(vs - side * off) <= 0.5) & (((s + rough * 0.5) % 1.0) < 0.38)
                idx = np.where(split & (idx < 0), 2, idx)
        lum = np.clip(1 - vv / (hw * 2.2), 0, 1) ** 1.4 * {'fresh': 0.75, 'mid': 0.55, 'old': 0.35, 'torn': 0.2}[name]
        light = C[2]
    idx = np.where(inside, idx, -1)
    p.put_ramp(full(p), idx, C)
    p.light[...] = np.where(inside[..., None], lum[..., None] * np.array(light, np.float32), 0.0)
    return p.images()


def build_qi(look):
    import make_enemy_fx as E
    rows = [[_qi_tile(v, n) for n in QI_FRAMES] for v in range(E.SEG_N)]
    path = E._seg_look('n1-qi', rows, list(QI_FRAMES), list(QI_FRAMES))
    if look:
        print('본다', path)
        return
    E._export_segments('n1-qi', rows, list(QI_FRAMES))
    export_json('n1-qi', {})
    print('구움 n1-qi')


# ---------------------------------------------------------------------------------------------------------
# 2. 부채 겹 검기 (n1-fan-qi): 판정 상자 쪽(오른쪽)으로 휘어 나가는 큰 초승달. 위에서 아래로 휩쓸고 끝이 찢기며 사라진다.
FAN_QI_META = dict(size=[170, 170], origin=[30, 85], duration=0.36, fps=30, options=dict(life=0.36, seed=901))


def _fan_qi(p, t, o):
    layer = o['variant']
    X, Y = p.X, p.Y
    R = 88.0 if layer == 0 else 64.0
    th = np.arctan2(Y, X)                                   # 그림 좌표: 오른쪽 0, 아래 +
    r = np.hypot(X, Y)
    sweep = -1.25 + 2.45 * fx.out_cubic(min(1.0, t * 1.7))   # 칼날 끝의 각도 (위 -> 아래, 판정 상자 안)
    tail = max(-1.35, -1.25) + 0 * t if False else sweep - (1.5 if layer == 0 else 1.15) * (1.0 - 0.5 * t)
    a = (th <= sweep) & (th >= max(tail, -1.4))
    u = np.clip((th - tail) / np.maximum(sweep - tail, 1e-3), 0, 1)   # 꼬리 0 -> 칼끝 1
    thick = (15.0 if layer == 0 else 10.0) * (0.25 + 0.75 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.7) * (1.0 - 0.6 * t)
    d = np.abs(r - R + (1 - u) * 6)
    rough = hash01(np.floor(th * 40).astype(np.int64) * 13 + layer)
    thick = thick * (0.85 + 0.3 * rough)
    torn = t > 0.45
    if torn:                                                 # 찢김: 길이 방향 결을 따라 가늘게 갈라진다 (가로 토막이 아니라)
        rr = hash01(np.floor(d * 1.5).astype(np.int64) * 7 + np.floor(th * 9).astype(np.int64) * 3 + layer)
        thick = np.where(rr < (t - 0.45) * 1.6, thick * 0.35, thick)
    body = a & (d <= thick)
    idx = np.full(X.shape, -1, np.int64)
    idx = np.where(body, 2, idx)
    idx = np.where(body & (d > thick - 1.2), 1, idx)
    inner = body & (r < R) & (d > thick * 0.5)
    idx = np.where(inner & (idx == 2), 1, idx)
    core = body & (d <= thick * 0.3) & (u > 0.25)
    idx = np.where(core, 3, idx)
    idx = np.where(core & (d <= thick * 0.14) & (u > 0.5) & (t < 0.6), 4, idx)
    # 칼끝 앞의 공기 갈라짐: 바깥쪽 가는 호 둘 (고르지 않게 끊김)
    for off, ln in ((thick.max() * 0 + 7.0, 0.5), (13.0, 0.3)):
        arc = (th <= sweep + 0.05) & (th >= sweep - ln) & (np.abs(r - (R + off + 6)) <= 0.55) & (rough > 0.25) & (t < 0.7)
        idx = np.where(arc & (idx < 0), 2 if off < 10 else 1, idx)
    p.put_ramp(full(p), idx, C)
    k = (1.0 - t) ** 1.3
    p.light += (body * np.clip(1 - d / (thick + 6), 0, 1))[..., None] * np.array(C[2], np.float32) * 0.6 * k
    hx, hy = math.cos(sweep) * R, math.sin(sweep) * R
    if t < 0.6:
        p.glow(hx, hy, 14, C[3], 120 * k)
        rng = fx.Rng(o['seed'] + int(t * 30) + layer * 5)
        for i in range(5):                                   # 칼끝에서 튀는 불티
            q = rng.range(0, 1)
            sx, sy = hx + math.cos(sweep + 1.57) * q * 16, hy + math.sin(sweep + 1.57) * q * 16
            p.px(sx + rng.range(-3, 3), sy + rng.range(-3, 3), C[3] if q < 0.5 else C[2])


# ---------------------------------------------------------------------------------------------------------
# 3. 바닥 금 (n1-crack): 닿은 자리에서 양옆으로 갈라지는 금 + 금 속의 진홍 빛(식는다) + 들뜬 바닥 조각. 오래 남는다.
CRACK_META = dict(size=[200, 40], origin=[100, 30], duration=1.6, fps=15, options=dict(life=1.6, seed=911))


def _crack(p, t, o):
    big = o['variant'] == 1
    rng = fx.Rng(o['seed'] + (77 if big else 0))
    reach = (92 if big else 44) * fx.out_expo(min(1.0, t * 7))
    heat = (1.0 - smooth(0.05, 1.0, t)) ** 1.2
    fade = 1.0 - smooth(0.7, 1.0, t)
    branches = 7 if big else 4
    for b in range(branches):
        side = -1 if b % 2 else 1
        ln = reach * rng.range(0.55, 1.0)
        x, y = 0.0, 0.0
        ang = rng.range(-0.35, 0.05)
        seg = 0.0
        pts = [(x, y)]
        while seg < ln:
            st = rng.range(4, 8)
            ang = max(-0.6, min(0.25, ang + rng.range(-0.45, 0.45)))
            x += side * math.cos(ang) * st
            y += math.sin(ang) * st * 0.45
            seg += st
            pts.append((x, y))
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            w = (2.0 if big else 1.4) * (1 - i / len(pts)) + 0.6
            if fade > 0.05:
                p.line(x0, y0, x1, y1, INK, w + 1.0, a=fade)
            hot = heat * (1 - i / len(pts))
            if hot > 0.12:
                p.line(x0, y0, x1, y1, C[3] if hot > 0.6 else C[2] if hot > 0.3 else C[1], max(0.6, w - 0.6))
                p.glow_line(x0, y0, x1, y1, 5, C[2], 60 * hot)
    p.glow(0, -2, 26 if big else 14, C[2], 150 * heat)
    if t < 0.15:                                             # 닿는 순간 흰 점
        p.disc(0, -1, 4 if big else 2.5, WHITE)
    # 들뜬 바닥 조각 (작은 판)
    for i in range(6 if big else 3):
        sx = rng.range(-reach, reach)
        if fade > 0.1:
            p.line(sx - 2, -1, sx + 2, -2 - rng.range(0, 2), D[1], 1.6, a=fade)


# ---------------------------------------------------------------------------------------------------------
# 4. 닿는 순간 (n1-dust): 바닥을 따라 퍼지는 먼지 고리 + 튀는 파편(포물선) + 떠오르는 불티
DUST_META = dict(size=[240, 120], origin=[120, 100], duration=0.6, fps=30, options=dict(life=0.6, seed=921))


def _dust(p, t, o):
    big = o['variant'] == 1
    rng = fx.Rng(o['seed'] + (31 if big else 0))
    W = 104 if big else 56
    e = fx.out_expo(t)
    k = 1 - t
    # 먼지 고리: 바닥을 따라 말려 나가는 덩이 (짙은 몸 -> 밝은 윗면 -> 작은 밝은 점). 투명도 대신 크기로 사라진다
    shrink = 1.0 - smooth(0.45, 1.0, t)
    n = 4 if big else 3
    for side in (-1, 1):
        for j in range(n):
            q = j / n
            x = side * (8 + W * e * (0.45 + 0.55 * q))
            y = -4 - (9 if big else 6) * e * (1 - q)
            r = (7.5 if big else 5.0) * (0.5 + 0.7 * e) * (1 - 0.35 * q) * shrink
            if r < 1.2:
                continue
            p.blob(x, y, r, D[0], seed=j * 3 + side, rough=0.18)
            p.blob(x - side * r * 0.2, y - r * 0.3, r * 0.7, D[1], seed=j * 5 + side, rough=0.18)
            if r > 3:
                p.blob(x - side * r * 0.35, y - r * 0.5, r * 0.3, D[2], seed=j * 7, rough=0.1)
    # 파편: 포물선
    for i in range(14 if big else 7):
        ang = rng.range(-2.7, -0.45)
        sp = rng.range(70, 200 if big else 130)
        tt = t * o['life']
        x = math.cos(ang) * sp * tt
        y = math.sin(ang) * sp * tt + 260 * tt * tt
        if y < 2 and t < 0.92:
            col = INK if i % 3 == 0 else C[1] if i % 3 == 1 else D[1]
            p.line(x, y, x - math.cos(ang) * 3, y - math.sin(ang) * 3 + 1, col, 1.6 if big else 1.2)
    # 불티: 위로 흔들리며 떠오른다
    for i in range(10 if big else 5):
        x0 = rng.range(-W * 0.5, W * 0.5)
        sp = rng.range(30, 80)
        y = -t * sp - rng.range(0, 8)
        x = x0 + math.sin(t * 9 + i) * 4
        if rng.chance(0.85) and t < 0.95:
            p.px(x, y, C[3] if t < 0.4 else C[2])
            p.glow(x, y, 3, C[2], 40 * k)
    p.glow(0, -6, (40 if big else 22) * (0.5 + 0.5 * e), C[2], 90 * k ** 2)


# ---------------------------------------------------------------------------------------------------------
# 5. 모음 (n1-blade-glow): 검(가운데 기준) 둘레가 달아오른다. 반복 (떨리는 빛, 안으로 빨려 드는 작은 빛 알갱이)
BLADE_GLOW_META = dict(size=[64, 64], origin=[32, 32], duration=0.4, fps=30, options=dict(period=0.4, seed=931))


def _blade_glow(p, ph, o):
    rng = fx.Rng(o['seed'])
    pulse = 0.5 + 0.5 * math.cos(TAU * ph * 2)
    p.glow(0, 0, 22, C[2], 70 + 40 * pulse)
    p.glow(0, 0, 9, C[3], 50 + 40 * pulse)
    for i in range(7):
        a0 = rng.range(0, TAU)
        q = (ph + i / 7) % 1.0
        r = 28 * (1 - q) ** 1.3 + 3
        x, y = math.cos(a0) * r, math.sin(a0) * r
        p.line(x, y, x + math.cos(a0) * (2 + 4 * q), y + math.sin(a0) * (2 + 4 * q), C[3] if q > 0.6 else C[2], 1)


# ---------------------------------------------------------------------------------------------------------
# 6. 발밑 진홍 빛 (n1-floor-glow): 바닥 윗면 기준. 납작한 빛 웅덩이 + 바닥을 핥는 낮은 빛 + 떠오르는 먼지·불티. 줄 = 페이즈.
FLOOR_GLOW_META = dict(size=[220, 70], origin=[110, 60], duration=1.6, fps=15, options=dict(period=1.6, seed=941))


def _floor_glow(p, ph, o):
    ph_n = o['variant']                                     # 0·1·2 = 페이즈 1·2·3
    rng = fx.Rng(o['seed'] + ph_n)
    breathe = 0.5 + 0.5 * math.sin(TAU * ph)
    k = (0.55, 0.8, 1.0)[ph_n] * (0.75 + 0.25 * breathe)
    X, Y = p.X, p.Y
    W = (70, 85, 100)[ph_n]
    pool = np.clip(1 - (X / W) ** 2 - (Y / 7) ** 2, 0, 1) * (Y <= 1)
    p.light += pool[..., None] ** 1.5 * np.array(C[2], np.float32) * 0.55 * k
    wash = np.clip(1 - np.abs(X) / (W * 1.2), 0, 1) * np.clip(1 + Y / 26, 0, 1) * (Y <= 0)
    p.light += wash[..., None] ** 2 * np.array(C[1], np.float32) * 0.5 * k
    edge = (Y > -1.5) & (Y <= 0) & (np.abs(X) < W * (0.6 + 0.15 * breathe))
    rough = hash01(np.round(X).astype(np.int64) // 3)
    p.put(full(p), edge & (rough < 0.55 * k + 0.15), C[1], a=0.8)
    p.put(full(p), edge & (rough < 0.18 * k) & (np.abs(X) < W * 0.35), C[2])
    for i in range(4 + 4 * ph_n):
        x0 = rng.range(-W, W)
        q = (ph + rng.range(0, 1)) % 1.0
        y = -q * rng.range(25, 50)
        x = x0 + math.sin(q * 6 + i) * 3
        if q < 0.85:
            p.px(x, y, C[3] if q < 0.3 else C[2] if i % 2 else D[2])


# ---------------------------------------------------------------------------------------------------------
# 7. 대검 빛 기둥 (n1-pillar): 세로 타일 (위아래로 같은 결). 폭 = 대검 판정 폭(110px)보다 조금 넓게
PILLAR_TILE = 24
PILLAR_HW = 32.0
PILLAR_FRAMES = ('open', 'full0', 'full1', 'fade')


def _pillar_tile(name):
    w = int(PILLAR_HW * 2 + 8)
    p = fx.Painter(w, PILLAR_TILE, w / 2, 0)
    X, Y = p.X, p.Y
    vv = np.abs(X)
    hw = {'open': 8.0, 'full0': PILLAR_HW, 'full1': PILLAR_HW - 2, 'fade': PILLAR_HW * 0.55}[name]
    idx = np.full(X.shape, -1, np.int64)
    ph = 0 if name != 'full1' else PILLAR_TILE / 2
    body = vv <= hw
    idx = np.where(body, 2, idx)
    idx = np.where(body & (vv > hw - 1.5), 1, idx)
    idx = np.where(body & (vv <= hw * 0.55), 3, idx)
    idx = np.where(body & (vv <= hw * 0.25), 4, idx)
    for xo, off, ln in ((-0.7, 0, 9), (0.45, 7, 6), (0.8, 13, 11), (-0.35, 17, 5)):
        st = (np.abs(X - xo * hw) <= 0.6) & (((Y + ph + off) % PILLAR_TILE) < ln) & body
        idx = np.where(st, np.where(np.abs(X) < hw * 0.55, 4, 3), idx)
    if name == 'fade':
        idx = np.where(body & (hash01(np.round(Y).astype(np.int64) * 5 + np.round(X).astype(np.int64)) < 0.35), -1, idx)
    p.put_ramp(full(p), idx, C)
    lum = np.clip(1 - vv / (hw + 6), 0, 1) ** 1.2 * (0.9 if name.startswith('full') else 0.5)
    p.light[...] = lum[..., None] * np.array(C[3], np.float32)
    return p.images()


def build_pillar(look):
    frames = [_pillar_tile(n) for n in PILLAR_FRAMES]
    w = int(PILLAR_HW * 2 + 8)
    meta = dict(size=[w, PILLAR_TILE], origin=[w // 2, 0], duration=len(frames) / 30, fps=30)
    path = fx.contact(frames * 3, os.path.join(fx.ROOT, 'shots', 'fx', 'n1-pillar.png'), zoom=4, cols=4, label='n1-pillar')
    if look:
        print('본다', path)
        return
    fx.export('n1-pillar', meta, [frames])
    export_json('n1-pillar', dict(beam_frames=list(PILLAR_FRAMES), tile=PILLAR_TILE))
    print('구움 n1-pillar')


# ---------------------------------------------------------------------------------------------------------
# 8. 오버로드 겹 고리 (n1-burst-ring): 흰 앞머리 + 진홍 몸 + 찢긴 꼬리의 굵은 고리가 퍼진다 (한 번 재생)
BURST_RING_META = dict(size=[420, 420], origin=[210, 210], duration=0.5, fps=30, options=dict(life=0.5, seed=951))


def _burst_ring(p, t, o):
    X, Y = p.X, p.Y
    r = np.hypot(X, Y)
    th = np.arctan2(Y, X)
    R = 30 + 172 * fx.out_expo(t)
    w = 16 * (1 - t) ** 0.8 + 2
    rough = hash01(np.floor((th + np.pi) * 30).astype(np.int64) * 7)
    w = w * (0.7 + 0.6 * rough)
    d = R - r
    body = (d >= 0) & (d <= w)
    if t > 0.4:
        body &= rough > (t - 0.4) * 1.4
    idx = np.full(X.shape, -1, np.int64)
    idx = np.where(body, 2, idx)
    idx = np.where(body & (d < w * 0.25), 3, idx)
    idx = np.where(body & (d < 1.2) & (t < 0.6), 4, idx)
    idx = np.where(body & (d > w * 0.8), 1, idx)
    p.put_ramp(full(p), idx, C)
    k = (1 - t) ** 1.5
    p.light += (np.clip(1 - np.abs(d - w * 0.3) / (w + 10), 0, 1) ** 2)[..., None] * np.array(C[2], np.float32) * 0.7 * k
    if t < 0.2:
        p.glow(0, 0, 60, C[3], 200 * (1 - t / 0.2))


# ---------------------------------------------------------------------------------------------------------
# 9. 재 (n1-ash): 회색 재 조각과 꺼져 가는 불티가 흔들리며 내려앉는다 (반복)
ASH_META = dict(size=[160, 120], origin=[80, 60], duration=2.0, fps=15, options=dict(period=2.0, seed=961))


def _ash(p, ph, o):
    rng = fx.Rng(o['seed'])
    for i in range(16):
        x0 = rng.range(-78, 78)
        q = (ph + rng.range(0, 1)) % 1.0
        y = -60 + q * 120
        x = x0 + math.sin(q * 7 + i) * 5
        ember = i % 4 == 0
        col = (C[2] if q < 0.5 else C[1]) if ember else (D[1] if i % 2 else D[2])
        p.px(x, y, col)
        if i % 3 == 0:
            p.px(x + 1, y, col)
        if ember:
            p.glow(x, y, 3, C[2], 30 * (1 - q))


# ---------------------------------------------------------------------------------------------------------
# 10. 검기 파도 (n1-qi-wave): 바닥 윗면 기준, 오른쪽으로 달리는 진홍 물결 (높이 판정 QI_H와 같다, 왼쪽은 게임이 뒤집는다)
QI_WAVE_META = dict(size=[112, 72], origin=[80, 66], duration=0.2, fps=30, options=dict(period=0.2, seed=971))


def _qi_wave(p, ph, o):
    """서 있는 초승달 검기: 앞으로 불룩한 초승달(흰 앞날 -> 분홍 -> 진홍 -> 짙은 뒤), 뒤로 끌리는 불꽃 혀, 바닥을 그을린 줄.
    높이 H = 판정 높이(qi_h 54px = 논리 27). 기준점 = 바닥 윗면, 앞날 x≈6."""
    X, Y = p.X, p.Y
    H = 27.0
    wob = math.sin(TAU * ph) * 0.8
    R = 30.0
    cx = 6.0 - R + wob                                         # 바깥 원의 가운데 (앞날이 x=6 근처)
    cy = -H * 0.42
    d1 = np.hypot(X - cx, (Y - cy) * 1.05)
    d2 = np.hypot(X - (cx - 9.0), (Y - cy) * 1.05)
    cres = (d1 <= R) & (d2 > R - 1.5) & (X > cx - 2) & (Y <= 0) & (Y >= -H - 1)
    edge_d = R - d1                                            # 앞날에서 안쪽으로의 거리
    idx = np.full(X.shape, -1, np.int64)
    idx = np.where(cres, 2, idx)
    idx = np.where(cres & (edge_d > 5.5), 1, idx)
    idx = np.where(cres & (edge_d <= 2.6), 3, idx)
    idx = np.where(cres & (edge_d <= 1.1) & (Y < -1.5) & (Y > -H + 2), 4, idx)
    # 뒤로 끌리는 불꽃 혀: 줄마다 길이가 다르고 주기마다 출렁인다
    rng = fx.Rng(o['seed'])
    back = cx - 9.0 + (R - 1.5)                                 # 초승달 안쪽 면 근처
    for i in range(5):
        y0 = -3.0 - i * (H - 6) / 4.0 + rng.range(-1.5, 1.5)
        ln = rng.range(10, 40) * (0.7 + 0.3 * math.sin(TAU * (ph + i * 0.37)))
        th = 2.6 if i in (1, 2, 3) else 1.8
        xb = back - 2 - np.sqrt(max(0.0, R * R - ((y0 - cy) / 1.05) ** 2)) * 0.15
        tongue = (np.abs(Y - y0 - (X - xb) * 0.05) <= th * np.clip(1 + (X - xb) / ln, 0, 1) ** 1.6) & (X <= xb) & (X >= xb - ln) & ~cres
        idx = np.where(tongue & (idx < 0), np.where(X > xb - ln * 0.45, 2, 1), idx)
        tip = tongue & (X < xb - ln * 0.8)
        idx = np.where(tip, 0, idx)
    # 바닥 그을림 (뒤로 길게, 옅어지며 끊긴다)
    scorch = (Y > -1.5) & (Y <= 0) & (X < cx + 4) & (X > cx - 60) & (hash01(np.round(X).astype(np.int64) + int(ph * 4) * 7) < 0.75)
    idx = np.where(scorch & (idx < 0), np.where(X > cx - 25, 2, 1), idx)
    p.put_ramp(full(p), idx, C)
    lit = cres | (idx >= 1)
    p.light += (lit * np.clip(1 - (6.0 - X) / 70.0, 0, 1))[..., None] * np.array(C[2], np.float32) * 0.5
    p.glow(2, -H * 0.45, 20, C[3], 110)
    p.glow(-20, -2, 24, C[2], 60)
    rng2 = fx.Rng(o['seed'] + int(ph * 6) * 3)
    for i in range(7):                                          # 앞날에서 튀는 불티
        y = -rng2.range(1, H)
        x = 6 + rng2.range(0, 8)
        p.px(x, y, C[4] if i % 3 == 0 else C[3])


# ---------------------------------------------------------------------------------------------------------
ONCE = {
    'n1-fan-qi': (FAN_QI_META, _fan_qi, 2),
    'n1-crack': (CRACK_META, _crack, 2),
    'n1-dust': (DUST_META, _dust, 2),
    'n1-burst-ring': (BURST_RING_META, _burst_ring, 1),
}
LOOPS = {
    'n1-blade-glow': (BLADE_GLOW_META, _blade_glow, 1),
    'n1-floor-glow': (FLOOR_GLOW_META, _floor_glow, 3),
    'n1-ash': (ASH_META, _ash, 1),
    'n1-qi-wave': (QI_WAVE_META, _qi_wave, 1),
}


def build_once(name, look, loop=False):
    meta, fn, nv = (LOOPS if loop else ONCE)[name]
    rows = []
    for v in range(nv):
        rows.append(fx.render(meta, periodic(fn) if loop else timed(fn), variant=v))
    shown = [f for r in rows for f in r]
    path = fx.contact(shown, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=3 if meta['size'][0] < 200 else 2,
                      cols=len(rows[0]), origin=meta['origin'], actor=HERO, label=f'{name} {len(rows[0])}f x {nv}')
    if look:
        print('본다', path)
        return
    fx.export(name, dict(meta), rows)
    extra = {'loop': True} if loop else {}
    export_json(name, extra)
    if loop:
        jp = os.path.join(fx.ROOT, 'assets', 'effects', name + '.json')
        data = json.load(open(jp, encoding='utf-8'))
        data.pop('duration', None)
        json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('구움', name)


OTHER = {'n1-qi': build_qi, 'n1-pillar': build_pillar}
ALL = list(OTHER) + list(ONCE) + list(LOOPS)


def main(argv):
    look = '--look' in argv
    names = [a for a in argv if not a.startswith('--')] or ALL
    for name in names:
        if name in OTHER:
            OTHER[name](look)
        elif name in ONCE:
            build_once(name, look)
        elif name in LOOPS:
            build_once(name, look, loop=True)
        else:
            print('모르는 이름', name)


if __name__ == '__main__':
    main(sys.argv[1:])
