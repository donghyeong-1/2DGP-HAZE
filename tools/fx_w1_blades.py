"""W1 (2026-12-10) 원형의 검 이펙트: N-00 검 날리기(O4, tools/fx_o3_origin.py)의 말 — 잔상·스미어·출발 터짐·지나간 길 빛줄기·
닿는 순간 결정 파편·자리에 꽂히는 반짝임 — 을 주인공 크기 검(blades_blade_XX, 32도트)에 맞춰 다시 굽는다. 색은 같은 진홍 띠(ruby·garnet).
같은 굵기의 곧은 선·같은 모양을 같은 간격으로 늘어놓기를 피한다 (사용자: "파이썬 코드로 쭈욱 이은듯한 이펙트 효과 너무 별로임").

  python tools/make_fx2.py --look blades-smear      # 모아 보기 (shots/fx/<이름>.png)
  python tools/make_fx2.py --w1                     # 전부 굽기 (assets/effects/blades-*.png·json)

  blades-ghost   검 잔상 (16방향 x 가까움 -> 멂 3단계. 게임이 그릴 때 불투명도를 준다)
  blades-smear   출발 직후의 스미어 (16방향 x 2장)
  blades-launch  출발 터짐 (16방향 한 번 재생, 기준점 = 검 꼬리)
  blades-wake    지나간 길의 빛줄기 한 토막 (16방향 x 모양 3가지)
  blades-shard   닿는 순간의 결정 파편 (16방향, 날던 반대쪽 부채꼴)
  blades-dock    돌아온 검이 자리에 꽂히는 반짝임
  blades-pierce  여러 자루가 한 점에 꽂히는 순간 (강화·내려찍기·착지): 흰 X -> 결정 가시 고리 -> 흩어지는 조각
"""
import math
import os
import random

import fx_o3_origin as O

M = None
TAU = math.tau
WHITE = (255, 255, 255)
W1_NAMES = ('blades-ghost', 'blades-smear', 'blades-launch', 'blades-wake', 'blades-shard', 'blades-dock', 'blades-pierce')
BUILDERS = {}
SIMPLE = {}
STATES = {}
HALF_LEN = 16          # 1배 검의 가운데에서 끝까지 (도트)


def _blade_px(k):
    """주인공 검 그림 k(0~15)를 시트 크기(1배)로: RGBA 배열 40x40."""
    fx = M.fx
    path = os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', f'blades_blade_{k:02d}_1.png')
    im = fx.Image.open(path).convert('RGBA')
    im = im.resize((im.width // 2, im.height // 2), fx.Image.NEAREST)
    return fx.np.asarray(im).copy()


def _axis(k):
    a = math.radians(k * 22.5)
    return math.cos(a), -math.sin(a)


def _ghost_frame(meta, k, level):
    """잔상 한 장: 가까운 것(0)은 장밋빛 몸 + 밝은 윤곽, 먼 것(2)은 한 칸 깎여 가늘고 어둡다."""
    fx = M.fx
    R, G = M.RAMPS['ruby'], M.RAMPS['garnet']
    arr = _blade_px(k)
    rgb, a, edge = O._recolor(arr, [G[0], G[1], R[1], R[2], R[3]], shift=(0, 1, 1)[level])
    if level == 2:
        a = O._erode(a)
    w, h = meta['size']
    ox, oy = meta['origin']
    p = fx.Painter(w, h, ox, oy, seed=740 + k)
    bh, bw = arr.shape[:2]
    y0, x0 = oy - bh // 2, ox - bw // 2
    sub = fx.np.zeros((h, w), bool)
    sub[y0:y0 + bh, x0:x0 + bw] = a
    p.rgb[y0:y0 + bh, x0:x0 + bw][a] = rgb[a]
    p.on |= sub
    dx, dy = _axis(k)
    p.glow_line(dx * 12, dy * 12, -dx * 11, -dy * 11, 5, R[2], (44, 28, 16)[level])
    return p.images()


def _smear_frame(meta, k, step):
    """스미어 한 장: 검의 칸마다 진행 반대쪽으로 꼬리를 끈다 (가운데 줄이 길고 가장자리가 짧고, 칸마다 조금씩 다르게)."""
    fx = M.fx
    np = fx.np
    R, G = M.RAMPS['ruby'], M.RAMPS['garnet']
    arr = _blade_px(k)
    w, h = meta['size']
    ox, oy = meta['origin']
    p = fx.Painter(w, h, ox, oy, seed=750 + k)
    dx, dy = _axis(k)
    nx, ny = -dy, dx
    bh, bw = arr.shape[:2]
    ys, xs = np.nonzero(arr[..., 3] > 0)
    rng = random.Random(760 + k * 7 + step)
    tail = (34.0, 18.0)[step]
    pts = []
    for y, x in zip(ys, xs):
        cx, cy = x - bw / 2 + 0.5, y - bh / 2 + 0.5
        side = cx * nx + cy * ny
        along = cx * dx + cy * dy
        ln = tail * max(0.2, 1.0 - abs(side) / 5.0) * (0.72 + 0.56 * rng.random()) * (0.65 + 0.35 * (along + HALF_LEN) / (2 * HALF_LEN))
        pts.append((cx, cy, ln))
    for cx, cy, ln in sorted(pts, key=lambda t: -t[2]):
        n = int(ln)
        for s in range(n, 0, -1):
            u = s / max(ln, 1)
            c = R[3] if u < 0.18 else R[2] if u < 0.45 else R[1] if u < 0.8 else G[1]
            if step == 1:
                c = R[2] if u < 0.25 else R[1] if u < 0.6 else G[1]
            p.px(cx - dx * s, cy - dy * s, c)
    rgb, a, edge = O._recolor(arr, [R[1], R[2], R[3], R[4], R[4]], shift=0 if step == 0 else 1)
    y0, x0 = oy - bh // 2, ox - bw // 2
    for back, col in ((6, R[1]),) if step == 0 else ((4, G[2]),):     # 검 모양이 뒤로 한 겹 (두 겹은 코등이 둘레가 울퉁불퉁했다)
        sx, sy = int(round(-dx * back)), int(round(-dy * back))
        ys2, xs2 = np.nonzero(a)
        for yy, xx in zip(ys2, xs2):
            p.px(xx - bw / 2 + 0.5 + sx, yy - bh / 2 + 0.5 + sy, col)
    a0 = np.zeros((h, w), bool)
    a0[y0:y0 + bh, x0:x0 + bw] = a
    p.rgb[y0:y0 + bh, x0:x0 + bw][a] = rgb[a]
    p.on |= a0
    p.glow_line(dx * 11, dy * 11, -dx * (tail + 6), -dy * (tail + 6), 7, R[2], (100, 56)[step])
    p.glow(dx * 7, dy * 7, 7, R[3], (80, 36)[step])
    return p.images()


# ----- 출발 터짐 (기준점 = 검 꼬리): 흰 점 -> 진행에 수직인 끊어진 고리 조각 -> 뒤로 뿜는 결정 가루 -----
def _launch_setup(ps, lights, rng, R, o):
    k = O._K()
    a = math.radians(o.get('dir', 0.0))
    dx, dy = math.cos(a), -math.sin(a)
    nx, ny = -dy, dx
    for i in range(10):
        s = rng.range(-1, 1)
        sp = rng.range(50, 160) * (1 - 0.5 * abs(s))
        ps.spawn(k['MOTE'], -dx * 2, -dy * 2, (-dx + nx * s * 0.9) * sp, (-dy + ny * s * 0.9) * sp, rng.range(0.12, 0.24),
                 rng.range(0.9, 1.5))
    for i in range(3):
        s = rng.range(-1, 1)
        sp = rng.range(40, 110)
        ps.spawn(k['CHUNK'], 0, 0, (-dx + nx * s) * sp, (-dy + ny * s) * sp, rng.range(0.16, 0.26), rng.range(0.5, 0.8),
                 ramp=M.RAMPS['garnet'])
    lights.add(0, 0, 14, R[2], 100, 0.14)
    arcs = []
    for j in range(4):
        c = (j + rng.range(-0.3, 0.3)) / 4 * TAU
        arcs.append((c, rng.range(0.4, 0.85), rng.range(0.0, 0.05)))
    return dict(d=(dx, dy), n=(nx, ny), arcs=arcs)


def _launch_draw(p, u, R, o, x):
    dx, dy = x['d']
    nx, ny = x['n']
    if u < 0.07:
        p.glow(0, 0, 7, WHITE, 140)
        O._glint(p, 0, 0, 5, WHITE, 1.0)
    r = 3 + 10 * O._oe(u / 0.26)
    for c, span, delay in x['arcs']:
        v = (u - delay) / 0.26
        if not 0 <= v < 1:
            continue
        pts = []
        for i in range(6):
            t = c + (i / 5 - 0.5) * span
            ex, ey = math.cos(t) * r * 0.32, math.sin(t) * r
            pts.append((-dx * (2 + 3 * v) + dx * ex + nx * ey, -dy * (2 + 3 * v) + dy * ex + ny * ey))
        col = R[3] if v < 0.3 else R[2] if v < 0.65 else R[1]
        for j, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
            mid = 1.0 - abs((j + 0.5) / 5 - 0.5) * 2
            p.line(x0, y0, x1, y1, col, (2.0 * (1 - v) + 0.5) * (0.35 + 0.65 * mid), a=1.0 - max(0.0, v - 0.6) / 0.4)
        p.glow(*pts[2], 4, R[2], 44 * (1 - v))


# ----- 지나간 길의 빛줄기 한 토막 (기준점 = 머리, 뒤로 뻗는다) -----
def _wake_paint(meta, k, shape, u):
    fx = M.fx
    R = M.RAMPS['ruby']
    w, h = meta['size']
    ox, oy = meta['origin']
    p = fx.Painter(w, h, ox, oy, seed=780 + k * 5 + shape)
    rng = random.Random(790 + shape * 13)
    dx, dy = _axis(k)
    nx, ny = -dy, dx
    ln = (28.0, 38.0, 22.0)[shape]
    w0 = (3.8, 3.2, 4.2)[shape]
    cuts = sorted(rng.uniform(0.3, 0.85) for _ in range((1, 2, 1)[shape]))
    wob = [rng.uniform(-1.0, 1.0) for _ in range(6)]
    keep = 1.0 - 0.8 * u ** 1.6
    thin = (1.0 - u) ** 0.9
    n = 12
    prev = None
    for i in range(n + 1):
        s = i / n
        if s > keep:
            break
        off = wob[min(5, int(s * 5))] * s * (1 - s) * 2.4
        pt = (-dx * ln * s + nx * off, -dy * ln * s + ny * off)
        cut = any(abs(s - c) < 0.05 for c in cuts) or (u > 0.45 and any(abs(s - c - 0.12) < 0.05 for c in cuts))
        if prev is not None and not cut:
            head = min(1.0, s / 0.14)
            wid = max(0.6, w0 * (0.35 + 0.65 * head) * (1 - s) ** 0.8 * thin * (0.75 + 0.25 * math.sin(s * 9 + shape)))
            col = R[3] if (s < 0.14 and u < 0.3) else R[2] if s < 0.55 and u < 0.65 else R[1]
            p.line(prev[0], prev[1], pt[0], pt[1], col, wid)
        prev = pt
    if u < 0.6:
        p.glow_line(0, 0, -dx * ln * keep * 0.8, -dy * ln * keep * 0.8, 6, R[2], 70 * (1 - u / 0.6))
    return p.images()


# ----- 닿는 순간의 결정 파편 (기준점 = 칼끝, dir = 날던 방향) -----
def _shard_setup(ps, lights, rng, R, o):
    k = O._K()
    a = math.radians(o.get('dir', 0.0))
    dx, dy = math.cos(a), -math.sin(a)
    back = math.atan2(-dy, -dx)
    G = M.RAMPS['garnet']
    for i in range(9):                                            # 날던 반대쪽 부채꼴: 가운데가 빠르고 옆이 느리다
        s_ = i / 8 - 0.5
        t = back + s_ * math.radians(100) + rng.range(-0.1, 0.1)
        sp = rng.range(160, 300) * (1.0 - 0.6 * abs(s_))
        ps.spawn(k['SHARD'], 0, 0, math.cos(t) * sp, math.sin(t) * sp - 30, rng.range(0.18, 0.32), rng.range(0.6, 1.1), ramp=G)
    for i in range(3):
        t = back + rng.range(-0.6, 0.6)
        sp = rng.range(80, 170)
        ps.spawn(k['CHUNK'], 0, 0, math.cos(t) * sp, math.sin(t) * sp - 50, rng.range(0.24, 0.34), rng.range(0.6, 0.9), ramp=G)
    ps.burst(k['FLAME'], 0, 0, 5, (24, 90), (0.06, 0.12), size=(1.2, 2.0), ramp=O._hot(R))
    ps.burst(k['SPARK'], 0, 0, 6, (130, 300), (0.08, 0.18))
    lights.add(0, 0, 22, R[2], 120, 0.18)
    return {}


def _shard_draw(p, u, R, o, x):
    if u < 0.1:
        O._glint(p, 0, 0, 10 * (1 - u / 0.1) + 3, WHITE if u < 0.05 else R[3], 1.4)
        p.glow(0, 0, 12, R[3], 100 * (1 - u / 0.1))


def _dock_setup(ps, lights, rng, R, o):
    k = O._K()
    ps.burst(k['MOTE'], 0, 0, 3, (16, 46), (0.08, 0.16))
    lights.add(0, 0, 10, R[3], 80, 0.1)
    return {}


def _dock_draw(p, u, R, o, x):
    if u < 0.5:
        v = u / 0.5
        O._glint(p, 0, 0, 5 * (1 - v) + 2, WHITE if v < 0.3 else R[3], 1.0)


# ----- 여러 자루가 한 점에 꽂힘: 흰 X -> 안쪽을 향했던 가시가 바깥으로 갈라지는 고리 -> 조각 -----
def _pierce_setup(ps, lights, rng, R, o):
    k = O._K()
    G = M.RAMPS['garnet']
    for i in range(14):
        t = rng.range(0, TAU)
        sp = rng.range(120, 300)
        ps.spawn(k['SHARD'], 0, 0, math.cos(t) * sp, math.sin(t) * sp, rng.range(0.2, 0.36), rng.range(0.7, 1.2), ramp=G)
    ps.burst(k['FLAME'], 0, 0, 8, (30, 120), (0.07, 0.14), size=(1.4, 2.4), ramp=O._hot(R))
    ps.burst(k['SPARK'], 0, 0, 10, (160, 380), (0.1, 0.22))
    lights.add(0, 0, 40, R[2], 150, 0.22)
    seeds = [rng.range(0, 10) for _ in range(2)]
    return dict(seeds=seeds)


def _pierce_draw(p, u, R, o, x):
    if u < 0.12:
        O._glint(p, 0, 0, 22 * (1 - u / 0.12) + 6, WHITE, 2.2)
        p.glow(0, 0, 26, R[3], 140 * (1 - u / 0.12))
    if u < 0.7:
        v = u / 0.7
        r0 = 6 + 26 * O._oe(v)
        O._spikes(p, 0, 0, 7, r0, r0 + 22 * (1 - v) + 6, 5.5 * (1 - v) + 1.5, R, v, seed=x['seeds'][0])
        O._spikes(p, 0, 0, 5, r0 * 0.6, r0 * 0.6 + 14 * (1 - v) + 4, 4 * (1 - v) + 1, M.RAMPS['garnet'], v, seed=x['seeds'][1],
                  a0=0.4)


def register(mod):
    global M
    M = mod
    _simple = mod._simple
    SIMPLE['blades-launch'] = (dict(size=[56, 56], origin=[28, 28], duration=0.26, fps=30, options=dict(ramp='ruby', seed=741)),
                               _simple(_launch_setup, _launch_draw))
    SIMPLE['blades-shard'] = (dict(size=[90, 84], origin=[45, 42], duration=0.36, fps=30, options=dict(ramp='ruby', seed=742, ground=30)),
                              _simple(_shard_setup, _shard_draw))
    mod.EFFECTS['blades-dock'] = (dict(size=[20, 20], origin=[10, 10], duration=0.2, fps=30, options=dict(ramp='ruby', seed=743)),
                                  _simple(_dock_setup, _dock_draw))
    mod.EFFECTS['blades-pierce'] = (dict(size=[130, 130], origin=[65, 65], duration=0.4, fps=30, options=dict(ramp='ruby', seed=744)),
                                    _simple(_pierce_setup, _pierce_draw))
    STATES['blades-ghost'] = dict(size=[40, 40], origin=[20, 20], duration=3 / 30, fps=30, glow=True)
    STATES['blades-smear'] = dict(size=[76, 76], origin=[38, 38], duration=2 / 30, fps=30, glow=True)
    STATES['blades-wake'] = dict(size=[92, 92], origin=[46, 46], duration=0.3, fps=30, glow=True)
    for name in SIMPLE:
        BUILDERS[name] = _build_dir
    for name in STATES:
        BUILDERS[name] = _build_states


def _build_dir(name, look):
    fx = M.fx
    meta, create = SIMPLE[name]
    variants = [fx.render(meta, create, dir=v * 22.5) for v in range(16)]
    show = [f for v in (0, 2, 4, 6, 8, 12) for f in variants[v][::2]]
    path = fx.contact(show, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=4, cols=len(variants[0][::2]),
                      origin=meta['origin'], label=f"{name}  {meta['size'][0]}x{meta['size'][1]}  {len(variants[0])}f x 16 dirs")
    if look:
        print('본다', path)
        return
    info = fx.export(name, dict(meta), variants)
    print('구움', name, info['frames'], '프레임 16방향')


def _build_states(name, look):
    fx = M.fx
    meta = STATES[name]
    if name == 'blades-ghost':
        variants = [[_ghost_frame(meta, k, lv) for lv in range(3)] for k in range(16)]
        show = [f for k in (0, 2, 4, 6, 8, 12) for f in variants[k]]
        zoom, cols = 6, 6
    elif name == 'blades-smear':
        variants = [[_smear_frame(meta, k, s) for s in range(2)] for k in range(16)]
        show = [f for k in (0, 2, 4, 6, 8, 12) for f in variants[k]]
        zoom, cols = 4, 6
    else:
        n = int(round(meta['duration'] * meta['fps']))
        variants = [[_wake_paint(meta, k, s, i / max(1, n - 1)) for i in range(n)] for k in range(16) for s in range(3)]
        show = [f for v in (0, 1, 2, 6, 13, 25) for f in variants[v][::2]]
        zoom, cols = 4, len(variants[0][::2])
    path = fx.contact(show, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=zoom, cols=cols, origin=meta['origin'],
                      label=f"{name}  {meta['size'][0]}x{meta['size'][1]}  {len(variants[0])}f x {len(variants)}")
    if look:
        print('본다', path)
        return
    info = fx.export(name, dict(meta, options={}), variants)
    print('구움', name, info['frames'], '프레임')
