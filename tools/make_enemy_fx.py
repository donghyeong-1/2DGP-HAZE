"""E1 (2026-12-09) 적 예고·이펙트를 굽는다 (haze-fx 절차, fxkit). 실행 중 사각형으로 그리던 것을 구운 시트로 바꾼다.

  warn-bang / warn-bang-big  강한 기술의 머리 위 '!' (작은 적용 / 큰 몸·보스용). 붉은 몸 <-> 노란 몸이 번갈아 깜빡이는 반복 시트.
  rush-strip-r / rush-strip-l 돌진 바닥 띠: draw_warn과 같은 얇은 띠(흰 심) 위로 화살 무늬가 가는 쪽으로 흐르는 가로 타일.
  rush-head                   돌진 띠의 앞 끝 화살촉 (왼쪽은 게임이 뒤집는다).
  eye-beam                    감시 눈 레이저 본 광선: 128방향 마디(타일)를 게임이 한 직선 위에 이어 붙인다 (ki-beam과 같은 방식).
                              몸 폭 약 34px(판정 beam_w 34와 같다), 흰 심지·청록 면·어두운 외곽선, 면 안의 기류가 앞으로 흐른다.
  eye-aim                     감시 눈 예고 조준선: 가는 점선이 목표 쪽으로 흐른다. 앞 4장 노랑(따라감), 뒤 4장 빨강(고정, 피할 때).
  scrap-spin                  고철 탄: 도는 고철 조각 + 짧은 꼬리 (32방향, 반복).
  knight-shards               결정 기사 순간이동: 결정 조각이 흩어지며 사라진다 (한 번 재생).
  alert-ping                  전투가 시작돼 깨어난 적의 머리 위 짧은 표시: 아래를 가리키는 박하색 갈매기표가 튀어나왔다가
                              옅어지고 둥근 물결이 한 번 퍼진다 ('!'와 색·모양이 달라 공격 예고로 읽히지 않는다).

  python tools/make_enemy_fx.py --look [이름...]   모아 보기만 (shots/fx/<이름>.png)
  python tools/make_enemy_fx.py [이름...]          assets/effects/<이름>.png·json, assets/light/glow_<이름>.png

make_fx2.py는 보스 이펙트(E2)도 고치는 파일이라 건드리지 않고, 그 도구(fxkit·RAMPS·_periodic)만 가져다 쓴다.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fxkit as fx  # noqa: E402
import make_fx2 as m  # noqa: E402
from fxkit import CHUNK, RAMPS, SHARD, SPARK, TAU, WHITE, Lights, Particles, Rng  # noqa: E402

np = fx.np
INK = (22, 8, 16)                    # '!' 외곽선 (예전 사각형 '!'의 테두리 색)


# ----- 1. 머리 위 '!' -----
def _bang_mask(X, Y, k):
    """'!' 글자 모양 (논리 px, 기준점 = 글자 아래 가운데, y 아래가 +). k = 크기 배율. 막대는 위가 넓고 아래로 좁아진다."""
    top, bar_bot = -27.0 * k, -10.0 * k
    dot_c, dot_r = -4.5 * k, 2.6 * k
    f = np.clip((Y - top) / (bar_bot - top), 0.0, 1.0)
    half = (3.0 - 1.3 * f) * k                                       # 위 3 -> 아래 1.7
    bar = (Y >= top) & (Y <= bar_bot) & (np.abs(X) <= half)
    bar &= ~((Y < top + 1.2 * k) & (np.abs(X) > half - 0.9 * k))    # 위 모서리를 깎는다 (둥근 머리)
    dot = (np.abs(X) <= dot_r) & (np.abs(Y - dot_c) <= dot_r)
    dot &= ~((np.abs(X) > dot_r - 0.9 * k) & (np.abs(Y - dot_c) > dot_r - 0.9 * k))
    return bar | dot


def _dilate(mask):
    out = mask.copy()
    out[1:, :] |= mask[:-1, :]
    out[:-1, :] |= mask[1:, :]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def _bang_draw(p, ph, R, o):
    k = o['k']
    mask = _bang_mask(p.X, p.Y, k)
    edge = _dilate(mask) & ~mask
    red = ph < 0.5                                                    # 반 주기씩 붉은 몸 / 노란 몸 (예전 깜빡임과 같은 박자)
    ramp = RAMPS['crimson'] if red else RAMPS['gold']
    body = np.where(mask, 2, -1)
    hi = mask & (p.X < -0.6 * k) & (p.X > -2.4 * k)                  # 왼쪽 밝은 줄 (빛을 받은 면)
    body = np.where(hi, 3, body)
    shade = mask & (p.X > 1.0 * k)                                    # 오른쪽 그늘
    body = np.where(shade, 1, body)
    glint = mask & (np.abs(p.X + 1.5 * k) < 0.6) & (p.Y < -20 * k) & (p.Y > -25.5 * k)   # 위쪽에만 짧은 흰 반짝임
    body = np.where(glint, 4, body)
    body = np.where(mask & (p.Y > -6.6 * k) & (p.X < -0.9 * k) & (p.Y < -3.5 * k), 3, body)   # 점의 밝은 면
    full = (slice(0, p.h), slice(0, p.w))
    p.put(full, edge, INK)
    p.put_ramp(full, body, ramp)
    pulse = 0.5 + 0.5 * math.cos(TAU * ph * 2)
    p.glow(0, -15 * k, 15 * k, ramp[2], 95 + 45 * pulse)
    p.glow(0, -15 * k, 6 * k, ramp[3], 45 + 25 * pulse)


# ----- 2. 돌진 바닥 띠 -----
STRIP_TILE = 24


def _rush_strip_draw(p, ph, R, o):
    """오른쪽으로 가는 띠 한 칸 (y=0이 바닥 윗면). 얇은 띠(흰 심) + 흐르는 화살 무늬 둘. 왼쪽 띠는 좌우를 뒤집어 그린다."""
    d = o['dir']
    X = p.X * d                                                       # 왼쪽 띠: 그림 좌표를 뒤집어 같은 식으로
    Y = p.Y
    full = (slice(0, p.h), slice(0, p.w))
    idx = np.full(X.shape, -1)
    band = (Y >= -2.0) & (Y < 0.0)
    idx = np.where(band, 1, idx)
    idx = np.where((Y >= -1.0) & (Y < 0.0), 2, idx)
    core = (Y >= -2.0) & (Y < -1.0) & (((X + STRIP_TILE * ph) % 6.0) < 4.0)
    idx = np.where(core, 4, idx)
    for j in range(2):                                                # 화살 무늬 둘 (한 칸에 12px 간격, 한 주기에 한 칸 앞으로)
        cx = (j * 12.0 + ph * 12.0) % STRIP_TILE
        for wrap in (-STRIP_TILE, 0.0, STRIP_TILE):
            u = X - (cx + wrap)
            arm = u + np.abs(Y + 5.0) * 0.75                          # '>' 모양: 가운데(y=-5)가 앞으로 나온 두 팔 (굵기 2)
            chev = (arm > -2.0) & (arm <= 0.0) & (Y >= -8.0) & (Y < -2.0)
            lead = chev & (arm > -1.0)
            idx = np.where(chev, 2, idx)
            idx = np.where(lead, 3, idx)
            idx = np.where(lead & (np.abs(Y + 5.0) < 1.0), 4, idx)
    p.put_ramp(full, idx, R)
    for gx in range(2, STRIP_TILE, 6):
        p.glow(gx * d, -3.0, 5.0, R[2], 26)


def _rush_head_draw(p, ph, R, o):
    """띠의 앞 끝 화살촉 (오른쪽으로). 커졌다 작아지며 깜빡인다."""
    s = 1.0 + 0.12 * math.sin(TAU * ph)
    X, Y = p.X, p.Y
    full = (slice(0, p.h), slice(0, p.w))
    shape = (X >= -1.0) & (np.abs(Y + 5.5) <= (7.5 * s - X * 0.95)) & (X <= 7.5 * s)
    edge = _dilate(shape) & ~shape
    idx = np.where(shape, 2, -1)
    idx = np.where(shape & (np.abs(Y + 5.5) <= (3.0 * s - X * 0.5)), 3, idx)
    idx = np.where(shape & (np.abs(Y + 5.5) < 1.0) & (X < 4.5 * s), 4, idx)
    p.put(full, edge & (Y < 0.5), INK)
    p.put_ramp(full, idx, R)
    p.glow(2.0, -5.5, 9.0, R[2], 90)


# ----- 3. 감시 눈 레이저 (마디 타일, ki-beam과 같은 이음 방식) -----
SEG_N = 128                          # 방향 수 (2.8도 간격). 게임은 조준을 가장 가까운 방향으로 맞춘다 (판정도 같은 방향)
SEG_P = 36                           # 마디 길이 (논리 px, 화면 72px)
SEG_SIZE = 76


def seg_step(v, n=SEG_N, P=SEG_P):
    a = TAU * v / n
    return int(round(P * math.cos(a))), int(round(-P * math.sin(a)))


def _seg_grid(p, v):
    a, b = seg_step(v)
    L2 = a * a + b * b
    L = math.sqrt(L2)
    X2 = (2 * p.X).round().astype(np.int64)
    Y2 = (2 * p.Y).round().astype(np.int64)
    U2 = X2 * a + Y2 * b
    inside = (U2 >= -L2) & (U2 < L2)
    s = U2 / (2.0 * L2)
    vs = (-X2 * b + Y2 * a) / (2.0 * L)
    return inside, s, vs


def _eye_beam_tile(v, w, ph, burst):
    R = RAMPS['haze']
    S = SEG_SIZE
    p = fx.Painter(S, S, S // 2, S // 2, seed=v * 17 + int(ph * 8))
    inside, s, vs = _seg_grid(p, v)
    vv = np.abs(vs)
    k = w
    edges = [(max(0.9, (2.6 if burst else 1.6) * k), 4), (max(1.4, (4.4 if burst else 3.0) * k), 3), (max(2.0, 5.6 * k), 2),
             (12.0 * k, 1), (13.2 * k, 2), (14.2 * k, 0)]
    idx = np.full(vv.shape, -1, np.int64)
    for r, c in reversed(edges):
        idx = np.where(vv <= r, c, idx)
    if w >= 0.4 and not burst:
        for side, off in ((1, 0.0), (-1, 0.5)):
            band = np.abs(vs * side - 8.6 * k) <= 0.7
            f = (s - ph + off) % 1.0
            dash = (f < 0.3) | ((f >= 0.5) & (f < 0.62))
            idx = np.where(band & dash & (f < 0.06), 3, np.where(band & dash, 2, idx))
    idx = np.where(inside, idx, -1)
    full = (slice(0, S), slice(0, S))
    p.put_ramp(full, idx, R)
    hg = 24.0 * w + 6.0
    g = np.clip(1.0 - vv / hg, 0.0, 1.0) ** 2 * (150.0 if not burst else 210.0) * min(1.0, 0.45 + 0.55 * w / 0.6)
    core = np.clip(1.0 - vv / max(2.0, 5.0 * w), 0.0, 1.0) * (90.0 if not burst else 150.0)
    lum = (g[..., None] * np.array(R[2], np.float32) + core[..., None] * np.array(R[3], np.float32)) / 255.0
    p.light[...] = np.where(inside[..., None], np.minimum(lum, 255.0), 0.0)
    return p.images()


EYE_BEAM_W = 0.6                     # 바깥 외곽선 14.2 x 0.6 = 8.5 논리 px -> 화면 폭 약 34px (판정 beam_w 34)
EYE_BEAM_FRAMES = [('burst', EYE_BEAM_W * 1.25, 0.0, True), ('full0', EYE_BEAM_W, 0.0, False), ('full1', EYE_BEAM_W, 0.25, False),
                   ('full2', EYE_BEAM_W, 0.5, False), ('full3', EYE_BEAM_W, 0.75, False), ('w66', EYE_BEAM_W * 0.66, 0.0, False),
                   ('w40', EYE_BEAM_W * 0.4, 0.5, False), ('w20', EYE_BEAM_W * 0.2, 0.0, False)]


def _eye_aim_tile(v, ph, ramp):
    """가는 조준선 한 마디: 폭 2 논리 px의 점선이 목표 쪽으로 흐른다 (흰 심 + 색 가장자리 + 옅은 빛)."""
    R = RAMPS[ramp]
    S = SEG_SIZE
    p = fx.Painter(S, S, S // 2, S // 2, seed=v * 5 + int(ph * 4))
    inside, s, vs = _seg_grid(p, v)
    vv = np.abs(vs)
    f = (s - ph) % 1.0
    dash = (f % 0.5) < 0.34                                            # 한 마디에 토막 둘
    idx = np.full(vv.shape, -1, np.int64)
    idx = np.where((vv <= 1.25) & dash, 2, idx)
    idx = np.where((vv <= 0.55) & dash, 4, idx)
    idx = np.where(inside, idx, -1)
    full = (slice(0, S), slice(0, S))
    p.put_ramp(full, idx, R)
    g = np.clip(1.0 - vv / 5.0, 0.0, 1.0) ** 2 * 70.0
    lum = g[..., None] * np.array(R[2], np.float32) / 255.0
    p.light[...] = np.where(inside[..., None], lum, 0.0)
    return p.images()


EYE_AIM_FRAMES = [(f'aim{i}', i / 4, 'gold') for i in range(4)] + [(f'lock{i}', i / 4, 'crimson') for i in range(4)]


def _seg_look(name, rows, frame_names, order):
    """마디를 이어 붙인 모습 (여러 방향 x 프레임), 화면 크기(2배). 주인공 그림을 옆에 둔다."""
    from PIL import Image
    shows = [0, 6, 16, 42, 64, 100]
    W, H = 300, 150
    canvas = Image.new('RGB', (W * len(order), H * len(shows)), (9, 14, 24))
    hero = Image.open(m.HERO).convert('RGBA')
    for r, v in enumerate(shows):
        a, b = seg_step(v)
        for c, nm in enumerate(order):
            color, light = rows[v][frame_names.index(nm)]
            cell = Image.new('RGB', (W, H), (9, 14, 24))
            cell.paste(hero, (W // 2 - hero.width // 2, max(0, H - hero.height - 4)), hero)
            glow = np.zeros((H, W, 3), np.float32)
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            sx = 30 if a >= 0 else W - 30
            sy = H // 2
            if abs(b) > abs(a) * 0.3:
                sy = H - 10 if b < 0 else 10
            larr = np.array(light).astype(np.float32)
            for i in range(0, 24):
                ox, oy = sx + round(a / 2) + i * a - SEG_SIZE // 2, sy + round(b / 2) + i * b - SEG_SIZE // 2
                x0, y0 = max(0, ox), max(0, oy)
                x1, y1 = min(W, ox + SEG_SIZE), min(H, oy + SEG_SIZE)
                if x0 >= x1 or y0 >= y1:
                    continue
                lay.alpha_composite(color.crop((x0 - ox, y0 - oy, x1 - ox, y1 - oy)), (x0, y0))
                sub = larr[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
                glow[y0:y1, x0:x1] += sub[..., :3] * (sub[..., 3:4] / 255.0)
            base = np.array(cell).astype(np.float32) + glow * 0.85
            cell = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
            cell.paste(lay, (0, 0), lay)
            canvas.paste(cell, (c * W, r * H))
    canvas = canvas.resize((canvas.width * 2, canvas.height * 2), Image.NEAREST)
    path = os.path.join(fx.ROOT, 'shots', 'fx', name + '.png')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    canvas.save(path)
    return path


def _export_segments(name, rows, frame_names):
    meta = dict(size=[SEG_SIZE, SEG_SIZE], origin=[SEG_SIZE // 2, SEG_SIZE // 2], duration=len(frame_names) / 30, fps=30)
    fx.export(name, meta, rows)
    jp = os.path.join(fx.ROOT, 'assets', 'effects', name + '.json')
    data = json.load(open(jp, encoding='utf-8'))
    data.update(directions=SEG_N, steps=[list(seg_step(v)) for v in range(SEG_N)], beam_frames=frame_names, segment=SEG_P,
                source='tools/make_enemy_fx.py + tools/fxkit.py (code-drawn, numpy, no image model)')
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def build_eye_beam(look):
    rows = [[_eye_beam_tile(v, w, ph, burst) for _, w, ph, burst in EYE_BEAM_FRAMES] for v in range(SEG_N)]
    names = [f[0] for f in EYE_BEAM_FRAMES]
    path = _seg_look('eye-beam', rows, names, ['burst', 'full0', 'full2', 'w66', 'w40', 'w20'])
    if look:
        print('본다', path)
        return
    _export_segments('eye-beam', rows, names)
    print('구움 eye-beam', len(names), '프레임', SEG_N, '방향')


def build_eye_aim(look):
    rows = [[_eye_aim_tile(v, ph, ramp) for _, ph, ramp in EYE_AIM_FRAMES] for v in range(SEG_N)]
    names = [f[0] for f in EYE_AIM_FRAMES]
    path = _seg_look('eye-aim', rows, names, ['aim0', 'aim2', 'lock0', 'lock2'])
    if look:
        print('본다', path)
        return
    _export_segments('eye-aim', rows, names)
    print('구움 eye-aim', len(names), '프레임', SEG_N, '방향')


# ----- 4. 고철 탄 (돌며 꼬리) -----
def _scrap_draw(p, ph, R, o):
    """도는 고철 조각: 녹슨 철판 삼각·사각 조각이 한 주기에 반 바퀴 돌고(대칭이라 이어진다), 뒤로 짧은 불티 꼬리."""
    dx, dy = m._dir(o)
    ang = TAU * ph * 0.5
    rust = [fx.hexc(c) for c in ('#2a1a14', '#5a3a2a', '#8a6a52', '#c8ae8e', '#f4e6d0')]
    for i in range(5):                                                # 꼬리: 뒤로 갈수록 작고 어둡다
        t = (i + 1) * 3.2
        x, y = -dx * t, -dy * t
        r = max(0.6, 2.6 - i * 0.45)
        p.disc(x, y, r, RAMPS['ember'][max(0, 3 - i)])
        p.glow(x, y, r + 4, RAMPS['ember'][2], 40 - i * 7)
    pts = []
    for j, (rr, aa) in enumerate(((7.0, 0.0), (4.2, 1.9), (6.0, 3.3), (3.6, 4.6))):
        a = aa + ang
        pts.append((math.cos(a) * rr, math.sin(a) * rr * 0.8))
    p.poly(pts, rust[1])
    inner = [(x * 0.6, y * 0.6) for x, y in pts]
    p.poly(inner, rust[2])
    hx, hy = pts[0]
    p.line(hx * 0.3, hy * 0.3, hx * 0.9, hy * 0.9, rust[3], 1)
    p.px(hx * 0.6, hy * 0.6, rust[4])


# ----- 5. 결정 기사 순간이동 조각 -----
def _shards_create(o):
    """결정 조각 흩어짐: 청보라 결정 파편(SHARD)이 사방으로 튀며 돌고, 작은 알갱이(CHUNK)와 짧은 불티, 가운데 잠깐 빛."""
    R = RAMPS['violet']
    rng = Rng(o['seed'])
    ps = Particles(rng, R, ground=None)
    lights = Lights()
    lights.add(0, -30, 30, R[2], 110, 0.3)
    ps.burst(SHARD, 0, -30, 14, (90, 260), (0.3, 0.55), up=60)
    ps.burst(CHUNK, 0, -30, 10, (60, 200), (0.25, 0.5), up=40)
    ps.burst(SPARK, 0, -30, 8, (140, 320), (0.15, 0.3), up=50)
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt
            ps.update(dt)
            lights.update(dt)

        def draw(self, p):
            if t[0] < 0.05:
                p.blob(0, -30, 6, WHITE, o['seed'], rough=0.3)
            ps.draw(p)
            lights.draw(p)
    return F()


# ----- 6. 깨어남 표시 -----
def _alert_create(o):
    """갈매기표 V(아래 끝 = 기준점 위 4px)가 0.08초 동안 커지며 위로 튀고, 0.3초부터 옅어진다. 둥근 물결 하나가 퍼진다."""
    R = RAMPS['mint']
    t = [0.0]

    class F:
        def update(self, dt):
            t[0] += dt

        def draw(self, p):
            k = t[0]
            grow = min(1.0, k / 0.08)
            fade = 1.0 if k < 0.32 else max(0.0, 1.0 - (k - 0.32) / 0.2)     # 옅어지는 대신 작아진다 (점으로 부서지지 않게)
            if fade <= 0.05:
                return
            size = grow * (0.4 + 0.6 * fade)
            lift = -4.0 - 3.0 * grow - 3.0 * (1 - fade)
            w, h = 6.0 * size, 5.0 * size
            if k < 0.12:                                                       # 튀어나올 때 한 번 터지는 빛
                p.disc(0, lift - h * 0.5, 2 + 5 * (k / 0.12), R[3], 1.0 - k / 0.12)
            for side in (-1, 1):
                p.line(side * (w + 1), lift - h - 1, 0, lift + 1, INK, 3.4)
            for side in (-1, 1):
                p.line(side * w, lift - h, 0, lift, R[2], 2.4)
                p.line(side * w * 0.8, lift - h * 0.8, side * 1.0, lift - 1, R[3], 1.0)
            p.px(0, lift - 1, R[4] if k < 0.15 else R[3])
            p.glow(0, lift - h * 0.5, 10, R[2], 70 * fade)
    return F()


LOOPS = {
    'warn-bang': (dict(size=[16, 32], origin=[8, 31], duration=6 / 30, fps=30, options=dict(ramp='crimson', seed=61, period=6 / 30, k=1.0)),
                  m._periodic(_bang_draw)),
    'warn-bang-big': (dict(size=[24, 50], origin=[12, 48], duration=6 / 30, fps=30,
                           options=dict(ramp='crimson', seed=62, period=6 / 30, k=1.65)), m._periodic(_bang_draw)),
    'rush-strip-r': (dict(size=[STRIP_TILE, 14], origin=[0, 12], duration=0.4, fps=30,
                          options=dict(ramp='crimson', seed=63, period=0.4, dir=1, tile=STRIP_TILE)), m._periodic(_rush_strip_draw)),
    'rush-strip-l': (dict(size=[STRIP_TILE, 14], origin=[STRIP_TILE, 12], duration=0.4, fps=30,
                          options=dict(ramp='crimson', seed=64, period=0.4, dir=-1, tile=STRIP_TILE)), m._periodic(_rush_strip_draw)),
    'rush-head': (dict(size=[14, 22], origin=[2, 16], duration=0.4, fps=30, options=dict(ramp='crimson', seed=65, period=0.4)),
                  m._periodic(_rush_head_draw)),
}
DIRS = {
    'scrap-spin': (dict(size=[36, 36], origin=[18, 18], duration=4 / 30, fps=30, options=dict(ramp='ember', seed=66, period=4 / 30)),
                   m._periodic(_scrap_draw)),
}
ONCE = {
    'knight-shards': (dict(size=[96, 96], origin=[48, 70], duration=0.5, fps=30, options=dict(ramp='violet', seed=67)), _shards_create),
    'alert-ping': (dict(size=[28, 28], origin=[14, 26], duration=0.55, fps=30, options=dict(ramp='mint', seed=68)), _alert_create),
}


def build_loop(name, look):
    meta, create = LOOPS[name]
    frames = fx.render(meta, create)
    w, h = meta['size']
    path = fx.contact(frames, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=6, cols=len(frames), origin=meta['origin'],
                      actor=m.HERO, label=f'{name} {w}x{h} {len(frames)}f loop')
    if look:
        print('본다', path)
        return
    fx.export(name, dict(meta), [frames])
    jp = os.path.join(fx.ROOT, 'assets', 'effects', name + '.json')
    data = json.load(open(jp, encoding='utf-8'))
    data.update(loop=True, source='tools/make_enemy_fx.py + tools/fxkit.py (code-drawn, numpy, no image model)')
    data.pop('duration', None)
    if meta['options'].get('tile'):
        data['tile'] = meta['options']['tile']
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('구움', name, len(frames), '프레임 (반복)')


def build_dir(name, look):
    meta, create = DIRS[name]
    variants = [fx.render(meta, create, variant=v) for v in range(m.DIR_N)]
    show = [f for v in (0, 4, 8, 12, 16, 24) for f in variants[v][:4]]
    path = fx.contact(show, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=5, cols=8, origin=meta['origin'],
                      actor=m.HERO, label=f'{name} {len(variants[0])}f x {m.DIR_N} dirs')
    if look:
        print('본다', path)
        return
    fx.export(name, dict(meta), variants)
    jp = os.path.join(fx.ROOT, 'assets', 'effects', name + '.json')
    data = json.load(open(jp, encoding='utf-8'))
    data.update(directions=m.DIR_N, loop=True, source='tools/make_enemy_fx.py + tools/fxkit.py (code-drawn, numpy, no image model)')
    data.pop('duration', None)
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('구움', name, m.DIR_N, '방향')


def build_once(name, look):
    meta, create = ONCE[name]
    frames = fx.render(meta, create)
    path = fx.contact(frames, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=4, cols=8, origin=meta['origin'],
                      actor=m.HERO, label=f'{name} {len(frames)}f')
    if look:
        print('본다', path)
        return
    fx.export(name, dict(meta), [frames])
    jp = os.path.join(fx.ROOT, 'assets', 'effects', name + '.json')
    data = json.load(open(jp, encoding='utf-8'))
    data['source'] = 'tools/make_enemy_fx.py + tools/fxkit.py (code-drawn, numpy, no image model)'
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('구움', name, len(frames), '프레임')


ALL = list(LOOPS) + list(DIRS) + list(ONCE) + ['eye-beam', 'eye-aim']


def main(argv):
    look = '--look' in argv
    names = [a for a in argv if not a.startswith('--')] or ALL
    for name in names:
        if name in LOOPS:
            build_loop(name, look)
        elif name in DIRS:
            build_dir(name, look)
        elif name in ONCE:
            build_once(name, look)
        elif name == 'eye-beam':
            build_eye_beam(look)
        elif name == 'eye-aim':
            build_eye_aim(look)
        else:
            print('모르는 이름', name)


if __name__ == '__main__':
    main(sys.argv[1:])
