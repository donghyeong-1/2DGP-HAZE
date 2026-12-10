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
  n1-qi-wave     검기 파도 (반복): 바닥을 달리는 진홍 초승달 (N1-fix: 흰 심 앞날 = 판정 72x56 안, 뒤로 약 220px 찢기는 꼬리·위 옅은 불꽃 = 판정 밖)
  n1-qi-slam     검기 내리찍음 (한 번): 바닥에서 솟는 결정 가시 여섯 + 흰 별 + 바닥 충격 물결 (N1-fix)
  n1-qi-scar     검기가 지나간 바닥의 달아오른 금 (한 번, 96px 칸을 잇는다) (N1-fix)
  n1-orbit-glow  맴도는 검의 칼끝 잔광 점 (큰 점 -> 작은 점, 줄 = 페이즈) (N1-fix)
  n1-arc         검과 검 사이의 꺾인 진홍 불꽃 (128방향 마디, 장 셋) (N1-fix)
  (n1-burst-ring은 N1-fix에서 고른 고리 -> 일그러진 충격파, 줄 셋)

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
    """N1-fix: 고른 흰 고리(조준경처럼 읽혔다) 대신 일그러진 충격파. 반지름이 각도마다 다르고(울퉁불퉁),
    앞머리는 밖으로 튀는 결정 가시, 몸은 두께가 고르지 않은 진홍, 꼬리는 안쪽으로 찢긴다. 사라질 때 고른 토막이 아니라 조각으로 흩어진다."""
    v = o['variant']
    X, Y = p.X, p.Y
    r = np.hypot(X, Y)
    th = np.arctan2(Y, X)
    e = fx.out_expo(t)
    R0 = 30 + 172 * e
    wob = (0.05 * np.sin(th * 3 + v * 2.1) + 0.04 * np.sin(th * 7 - v * 1.3 + t * 4) + 0.025 * np.sin(th * 13 + v))
    R = R0 * (1 + wob)
    bucket = np.floor((th + np.pi) * 26).astype(np.int64)
    hb = hash01(bucket * 7 + v * 31)
    w = (18 * (1 - t) ** 0.8 + 2.5) * (0.5 + 0.9 * hb)
    spike = np.where(hb > 0.72, (hb - 0.72) * 40 * (1 - t), 0.0)        # 밖으로 튀는 가시 (앞머리 쪽)
    d = R - r
    body = (d >= -spike * (np.abs(((th + np.pi) * 26) % 1.0 - 0.5) < 0.22)) & (d <= w)
    if t > 0.35:                                                        # 조각나며 사라진다 (고른 끊김이 아니게: 2px 알갱이)
        body &= p.grain > (t - 0.35) * 1.5 * (0.6 + 0.8 * hb)
    idx = np.full(X.shape, -1, np.int64)
    idx = np.where(body, 2, idx)
    idx = np.where(body & (d < w * 0.3), 3, idx)
    idx = np.where(body & (d < 0) & (t < 0.5), 4 if t < 0.2 else 3, idx)
    idx = np.where(body & (d > w * 0.72), 1, idx)
    idx = np.where(body & (d > w * 0.92), 0, idx)
    p.put_ramp(full(p), idx, C)
    k = (1 - t) ** 1.5
    p.light += (np.clip(1 - np.abs(d - w * 0.3) / (w + 12), 0, 1) ** 2)[..., None] * np.array(C[2], np.float32) * 0.65 * k
    if t < 0.2:
        p.glow(0, 0, 60, C[3], 180 * (1 - t / 0.2))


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
# 10. 검기 파도 (n1-qi-wave). N1-fix: '허리 높이의 반달 하나'(54x44)가 약하다 -> 이 싸움에서 가장 눈에 띄는 날아가는 것.
#     바닥 윗면 기준, 오른쪽으로 달린다(왼쪽은 게임이 뒤집는다). 그림 1px = 화면 2px.
#     맞는 부분: 짙고 불투명한 초승달 앞날 = 판정 상자(폭 QW, 높이 QH) 안에만 있다.
#     안 맞는 부분: 뒤로 찢어지는 꼬리 여러 겹(약 200px) + 위로 흩어지는 옅은 불꽃 + 튀는 파편·불티 (판정 상자 밖, 성기고 어둡게)
QH, QW = 36.0, 14.0                    # 판정 높이 72px·반폭 28px (config.ORIGIN qi_h·qi_w의 절반)
QI_WAVE_META = dict(size=[176, 96], origin=[140, 86], duration=0.3, fps=30, options=dict(period=0.3, seed=971))


def _qi_wave(p, ph, o):
    X, Y = p.X, p.Y
    rng = fx.Rng(o['seed'])
    wob = math.sin(TAU * ph)
    # ① 앞날 초승달: 바깥 원 앞끝이 판정 앞끝(QW), 위끝이 판정 높이(QH)
    R, cy = 20.0, -16.0
    cx = QW - R + 0.4 * wob
    d1 = np.hypot(X - cx, (Y - cy) * 1.0)
    d2 = np.hypot(X - (cx - 10.0), (Y - cy) * 1.0)
    cres = (d1 <= R) & (d2 > R - 1.0) & (Y <= 0) & (Y >= -QH) & (X >= -QW)
    edge = R - d1                                              # 앞날에서 안쪽으로
    inner = d2 - (R - 1.0)                                     # 안쪽 면에서 바깥으로
    idx = np.full(X.shape, -1, np.int64)
    idx = np.where(cres, 2, idx)
    idx = np.where(cres & (edge > 6.5), 1, idx)
    idx = np.where(cres & (edge <= 3.2), 3, idx)
    idx = np.where(cres & (edge <= 2.4) & (Y < -3) & (Y > -QH + 6), 4, idx)          # 흰 심
    idx = np.where(cres & (inner < 1.2) & (edge > 3.2), 0, idx)                      # 안쪽 짙은 테 (밝은 바닥에서도 읽히게)
    # 앞날 안의 결: 위아래로 흐르는 밝은 줄 몇 가닥
    flow = cres & (np.abs(edge - 4.6 - 0.8 * np.sin(Y * 0.5 + TAU * ph * 2)) < 0.55) & (idx == 2)
    idx = np.where(flow, 3, idx)
    # ② 꼬리: 앞날 안쪽 면에서 뒤로 찢어지는 가는 결 (1~2px 줄마다 길이가 다르다, 아래가 길고 위로 갈수록 짧고 떠오른다)
    inner_x = cx - 10.0 + np.sqrt(np.clip((R - 1.0) ** 2 - (Y - cy) ** 2, 0, None)) + 0.5   # 줄마다 꼬리가 시작하는 x
    row = np.floor(-Y / 1.5).astype(np.int64)
    hrow = hash01(row * 37 + 11)
    h2 = hash01(row * 53 + 5)
    hgt = np.clip(-Y / QH, 0, 1.4)
    L = (62 + 58 * hrow) * (1.2 - 0.55 * hgt) * (0.85 + 0.15 * np.sin(TAU * ph + row * 1.3))   # 아래 줄일수록 길다 (최대 약 110 = 220px)
    h3 = hash01(row * 71 + int(ph * 9) // 3 * 13 + 2)
    start = inner_x - (1.0 + 12.0 * h3 ** 2)                   # 줄마다 꼬리가 앞날에서 조금씩 떨어져 시작한다 (한 덩이 판이 아니게)
    dist = start - X
    u = dist / np.maximum(L, 1)
    lift = Y + u * 6 * hgt                                     # 위쪽 결은 뒤로 가며 떠오른다
    wake = (X < start) & (u >= 0) & (u <= 1) & (Y <= 0) & (Y >= -QH - 2) & ~cres & (h2 < 0.62 - 0.22 * hgt)
    torn = hash01(np.floor((X + ph * 60) / (3 + 4 * h2)).astype(np.int64) * 7 + row) < 0.12 + 0.7 * u ** 1.4
    wake &= ~torn & (lift <= 0)
    col = np.where(dist < 9, 3, np.where(dist < 40, 2, np.where(dist < 78, 1, 0)))
    col = np.where(u > 0.82, 0, col)
    idx = np.where(wake & (idx < 0), col, idx)
    p.light += (wake * (1 - u) ** 1.3)[..., None] * np.array(C[2], np.float32) * 0.75
    # ③ 위로 흩어지는 옅은 불꽃 (판정 위: 가는 결과 불티만, 성기고 어둡게 = 맞지 않는 부분)
    for i in range(3):
        q = (ph + i / 3) % 1.0
        x0 = cx + 2 - i * 9
        pts = []
        for j in range(7):
            v = j / 6
            pts.append((x0 - v * (24 + 12 * q), -QH + 1 - v * (7 + 7 * q) - q * 4 + math.sin(v * 5 + TAU * ph + i) * 1.5))
        for j in range(len(pts) - 1):
            if (j + i) % 3 == 2 or j / 6 > 1 - q * 0.6:
                continue
            (xa, ya), (xb2, yb2) = pts[j], pts[j + 1]
            p.line(xa, ya, xb2, yb2, C[2] if j < 2 else C[1] if j < 4 else C[0], 1.0)
        p.glow(pts[1][0], pts[1][1], 8, C[2], 26 * (1 - q))
    # ④ 바닥 그을림·달아오른 줄 (앞날 뒤로)
    scorch = (Y > -1.5) & (Y <= 0) & (X < cx + 2) & (X > cx - 120) & (hash01(np.round(X / 2).astype(np.int64) + int(ph * 9) * 5) < 0.8)
    idx = np.where(scorch & (idx < 0), np.where(X > cx - 30, 3, np.where(X > cx - 70, 2, 1)), idx)
    p.put_ramp(full(p), idx, C)
    # ⑤ 앞날 밑에서 솟는 파편(어두운 돌)과 불티 (뒤로 떨어진다)
    for k in range(9):
        q = (ph + k / 9) % 1.0
        x = QW - 2 - q * (46 + (k % 3) * 14)
        y = -math.sin(q * math.pi) * (12 + (k % 4) * 6)
        if k % 3 == 0:
            p.line(x, y, x + 2, y - 1, INK, 1.6)
        elif k % 3 == 1:
            p.line(x, y, x + 1, y, D[1], 1.4)
        else:
            p.px(x, y, C[3])
            p.glow(x, y, 3, C[2], 30)
    for k in range(12):
        x0 = rng.range(-110, QW)
        q = (ph * 2 + rng.range(0, 1)) % 1.0
        x = x0 + math.sin(q * 6 + k) * 2
        y = -q * rng.range(30, 62)
        if q < 0.9:
            p.px(x, y, C[4] if q < 0.15 else C[3] if q < 0.5 else C[2])
    # 빛: 앞날이 가장 밝다
    lit = cres
    p.light += (lit * np.clip(1 - edge / 14.0, 0, 1))[..., None] * np.array(C[3], np.float32) * 0.6
    p.glow(QW - 3, -QH * 0.45, 36, C[3], 140)
    p.glow(-30, -12, 46, C[2], 75)
    p.glow(-80, -8, 40, C[2], 45)


# ---------------------------------------------------------------------------------------------------------
# 11. 검기 내리찍음 (n1-qi-slam): 여섯 자루가 한꺼번에 바닥에 박히는 순간. 바닥에서 솟는 진홍 분출 + 여섯 칼날 빛 + 바닥 충격선.
#     앞(오른쪽)으로 치우친다. 먼지·금은 origin_fx.impact('big')가 따로 낸다.
QI_SLAM_META = dict(size=[200, 140], origin=[96, 128], duration=0.5, fps=30, options=dict(life=0.5, seed=981))


def _qi_slam(p, t, o):
    rng = fx.Rng(o['seed'])
    grow = fx.out_expo(min(1.0, t * 3.2))                       # 0.15초 안에 다 솟는다
    sink = smooth(0.35, 0.9, t)                                 # 그 뒤 가라앉으며 부서진다
    k = (1 - t) ** 1.4
    if t < 0.1:                                                 # 닿는 순간: 들쭉날쭉한 흰 별 (둥근 원판이 아니게)
        q = 1 - t / 0.1
        for i in range(7):
            a = -math.pi + i * math.pi / 6 + rng.range(-0.15, 0.15)
            ln = (10 + 9 * (i % 2)) * q + 3
            p.poly([(math.cos(a - 0.5) * 3, -2 + math.sin(a - 0.5) * 3), (math.cos(a) * ln, -2 + math.sin(a) * ln),
                    (math.cos(a + 0.5) * 3, -2 + math.sin(a + 0.5) * 3)], WHITE)
        p.disc(0, -2, 3.5, WHITE)
        p.glow(0, -6, 46, C[3], 190 * q)
    # 결정 가시 여섯: 여섯 자루가 박힌 자리에서 진홍 결정이 부채꼴로 솟는다 (앞쪽으로 기운다)
    spikes = []
    for i in range(6):
        a = -math.pi / 2 + (-0.62 + 1.24 * i / 5) + 0.14 + rng.range(-0.06, 0.06)
        ln = (40 + 18 * ((i * 7) % 3) / 2 + rng.range(-4, 4)) * grow * (1 - 0.85 * sink)
        bw = 4.2 + rng.range(-0.6, 0.8)
        spikes.append((a, ln, bw, rng.range(0, 1)))
    for a, ln, bw, r in spikes:                                 # 짙은 테
        if ln < 2:
            continue
        nx, ny = -math.sin(a), math.cos(a)
        tx, ty = math.cos(a) * (ln + 1.5), math.sin(a) * (ln + 1.5)
        p.poly([(-nx * (bw + 1.3), 0), (tx, ty), (nx * (bw + 1.3), 0)], C[0])
    for a, ln, bw, r in spikes:
        if ln < 2:
            continue
        nx, ny = -math.sin(a), math.cos(a)
        tx, ty = math.cos(a) * ln, math.sin(a) * ln
        p.poly([(-nx * bw, 0), (tx, ty), (nx * bw, 0)], C[1])
        p.poly([(-nx * bw * 0.15, 0), (tx, ty), (nx * bw, 0)], C[2])          # 빛 받는 면
        if t < 0.45:
            p.poly([(nx * bw * 0.2, 0), (tx * 0.96, ty * 0.96), (nx * bw * 0.7, 0)], C[3] if t > 0.12 else WHITE)
        p.glow_line(0, -2, tx, ty, 7, C[2], 60 * k)
    # 부서져 튀는 결정 조각 (가라앉기 시작하면)
    if sink > 0:
        for i in range(12):
            ang = -math.pi / 2 + rng.range(-1.1, 1.3)
            sp = rng.range(60, 150)
            tt = max(0.0, t - 0.35) * o['life']
            x = math.cos(ang) * sp * tt + rng.range(-8, 12)
            y = -rng.range(10, 36) * (1 - sink * 0.5) + math.sin(ang) * sp * tt + 300 * tt * tt
            if y < 0 and t < 0.95:
                p.poly([(x - 1.5, y), (x, y - 2.5), (x + 1.5, y), (x, y + 1)], C[2] if i % 2 else C[1])
    # 바닥 충격: 앞(오른쪽)으로 길게 달리는 낮은 빛 물결 (가운데가 높고 끝으로 갈수록 낮고 가늘다)
    for side, reach in ((1, 100), (-1, 56)):
        e = fx.out_expo(min(1.0, t * 2.2))
        x1 = side * reach * e
        if t < 0.6 and abs(x1) > 4:
            n = 10
            for j in range(n):
                f0, f1 = j / n, (j + 1) / n
                hgt = 3.2 * (1 - f0) * (1 - t) + 0.6
                if hash01(j * 13 + (side > 0) * 5 + int(t * 20)) < 0.2 + 0.5 * f0:
                    continue
                p.poly([(x1 * f0, 0), (x1 * (f0 + f1) / 2, -hgt), (x1 * f1, 0)], C[3] if f0 < 0.3 and t < 0.3 else C[2] if f0 < 0.7 else C[1])
            p.glow_line(0, -1, x1, -1, 8, C[2], 70 * k)
    p.glow(12, -20, 56, C[2], 100 * k)


# ---------------------------------------------------------------------------------------------------------
# 12. 검기가 지나간 바닥의 달아오른 금 (n1-qi-scar): 한 칸 폭 48(화면 96px)을 이어 놓는다. 붉게 달았다가 식고 사라진다.
QI_SCAR_META = dict(size=[60, 18], origin=[30, 14], duration=0.9, fps=15, options=dict(life=0.9, seed=991))


def _qi_scar(p, t, o):
    """구불구불한 금 한 줄 + 짧은 갈래. 달아오른 진홍(흰 점 몇 개) -> 짙은 진홍 -> 검은 금 -> 부서지며 사라진다. 매끈한 줄이 아니게."""
    v = o['variant']
    rng = fx.Rng(o['seed'] + v * 17)
    heat = (1 - smooth(0.0, 0.8, t)) ** 1.2
    fade = 1.0 - smooth(0.55, 1.0, t)
    hot = C[2] if heat > 0.5 else C[1] if heat > 0.22 else INK
    x, y = -25.0, -1.0
    pts = [(x, y)]
    while x < 25:
        x += rng.range(2.5, 5.5)
        y = max(-3.2, min(-0.2, y + rng.range(-1.4, 1.4)))
        pts.append((min(x, 25.0), y))
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        w = 1.6 if i % 3 else 1.1
        p.line(x0, y0, x1, y1, INK, w + 0.8, a=max(0.0, fade))
        if heat > 0.08:
            p.line(x0, y0, x1, y1, hot, w * 0.7)
        if heat > 0.7 and i % 4 == 1:
            p.px(x0, y0, C[3])
        if i % 3 == 0 and rng.chance(0.6):                     # 짧은 갈래
            bx, by = x0 + rng.range(-3, 3), y0 - rng.range(1.5, 3.5)
            p.line(x0, y0, bx, by, INK if heat < 0.4 else C[1], 1.0, a=max(0.0, fade))
        if heat > 0.15:
            p.glow_line(x0, y0, x1, y1, 4, C[2], 45 * heat)


# ---------------------------------------------------------------------------------------------------------
# 13. 맴도는 검의 칼끝 잔광 (n1-orbit-glow): 큰 점 -> 작은 점 6장 (게임이 지나온 자리마다 나이로 고른다). 줄 = 페이즈 1·2·3 (갈수록 짙다)
ORBIT_GLOW_META = dict(size=[28, 28], origin=[14, 14], duration=0.2, fps=30, options=dict(life=0.2, seed=1001))


def _orbit_glow(p, t, o):
    ph = o['variant']
    j = min(5, int(t * 6))
    r = (4.6, 3.6, 2.8, 2.0, 1.4, 0.8)[j]
    k = (0.55, 0.8, 1.0)[ph]
    if r >= 3.5:
        p.disc(0, 0, r * 0.45, C[4] if ph == 2 else C[3])
        p.line(-r, 0, r, 0, C[3], 1.0)
        p.line(0, -r * 0.7, 0, r * 0.7, C[2], 1.0)
    elif r >= 2.5:
        p.disc(0, 0, 1.2, C[3])
        p.line(-r * 0.8, 0, r * 0.8, 0, C[2], 1.0)
    elif r >= 1.6:
        p.disc(0, 0, 1.0, C[2])
    else:
        p.px(0, 0, C[1])
    p.glow(0, 0, r * 3 + 3, C[2], (90 - j * 12) * k)


# ---------------------------------------------------------------------------------------------------------
# 14. 검과 검 사이를 잇는 가는 진홍 불꽃 (n1-arc): 128방향 마디, 장 arc0·arc1·arc2 (꺾임이 다르다, 게임이 번갈아 그린다)
ARC_FRAMES = ('arc0', 'arc1', 'arc2')


def _arc_tile(v, name):
    import make_enemy_fx as E
    S = E.SEG_SIZE
    j = ARC_FRAMES.index(name)
    p = fx.Painter(S, S, S // 2, S // 2, seed=v * 5 + j)
    inside, sg, vs = E._seg_grid(p, v)
    u = sg + 0.5                                              # 마디 안 0 -> 1 (양끝에서 줄 위로 돌아와 이어진다)
    rng = fx.Rng(1100 + j * 13)
    a1 = rng.range(-1, 1)
    knots = [0.0] + [rng.range(-4.5, 4.5) for _ in range(4)] + [0.0]    # 꺾인 번개 (양끝은 줄 위)
    xs = np.linspace(0, 1, len(knots))
    jag = np.interp(np.clip(u, 0, 1), xs, knots)
    dd = np.abs(vs - jag)
    idx = np.full(dd.shape, -1, np.int64)
    idx = np.where(dd <= 1.3, 1, idx)
    idx = np.where(dd <= 0.6, 3 if j != 1 else 2, idx)
    idx = np.where((dd <= 0.35) & (np.abs(u - 0.5) < 0.2), 4, idx)
    br = (np.abs(vs - jag - (u - 0.55) * 6 * np.sign(a1 + 0.01)) <= 0.5) & (u > 0.55) & (u < 0.8)   # 짧은 갈래
    idx = np.where(br & (idx < 0), 1, idx)
    idx = np.where(inside, idx, -1)
    p.put_ramp(full(p), idx, C)
    lum = np.clip(1 - dd / 6.0, 0, 1) ** 1.5 * 0.7
    p.light[...] = np.where(inside[..., None], lum[..., None] * np.array(C[2], np.float32), 0.0)
    return p.images()


def build_arc(look):
    import make_enemy_fx as E
    rows = [[_arc_tile(v, n) for n in ARC_FRAMES] for v in range(E.SEG_N)]
    path = E._seg_look('n1-arc', rows, list(ARC_FRAMES), list(ARC_FRAMES))
    if look:
        print('본다', path)
        return
    E._export_segments('n1-arc', rows, list(ARC_FRAMES))
    export_json('n1-arc', {})
    print('구움 n1-arc')


# ---------------------------------------------------------------------------------------------------------
ONCE = {
    'n1-fan-qi': (FAN_QI_META, _fan_qi, 2),
    'n1-crack': (CRACK_META, _crack, 2),
    'n1-dust': (DUST_META, _dust, 2),
    'n1-burst-ring': (BURST_RING_META, _burst_ring, 3),
    'n1-qi-slam': (QI_SLAM_META, _qi_slam, 1),
    'n1-qi-scar': (QI_SCAR_META, _qi_scar, 2),
    'n1-orbit-glow': (ORBIT_GLOW_META, _orbit_glow, 3),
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


OTHER = {'n1-qi': build_qi, 'n1-pillar': build_pillar, 'n1-arc': build_arc}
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
