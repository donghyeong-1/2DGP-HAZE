"""화면 후처리 (2026-11-24 사용자 요청): 큰 폭발의 순간 **배경까지 화면 전체가 렌즈처럼 휘고**, 가장자리에서 빨강·초록·파랑이
갈라지는 색 번짐(사용자가 준 INARI 화면처럼).

pico2d에는 이런 효과가 없어서, 연출하는 짧은 동안만 세계 층을 화면 대신 그림판(렌더 타깃 텍스처)에 그린 뒤 그 그림판을
**그물망(삼각형)으로 나눠** 화면에 다시 그린다 (SDL_RenderGeometry). 그물의 꼭짓점마다 그림판의 어느 자리를 가져올지를 옮겨서:
  - 볼록 렌즈(bulge): 중심 둘레가 부풀어 보인다 (기운이 모일 때 빨려드는 느낌, 터질 때 튕겨 나오는 느낌)
  - 굴절 고리(ring): 중심에서 퍼져 나가는 고리가 지나가는 자리의 배경이 밀렸다 돌아온다 (충격파가 공간을 일그러뜨리는 느낌)
  - 색 번짐(chroma): 빨강·초록·파랑을 따로 세 번, 조금씩 다르게 휘어 더한다 -> 가장자리와 고리에서 색이 갈라진다
UI 층은 그림판 밖(화면)에 그대로 그린다. 연출이 없으면 아무것도 하지 않는다 (평소 그리기 경로 그대로).
픽셀 규칙의 '확대·회전 금지'는 평소 그림에 대한 것이고, 이것은 1초 안팎의 화면 연출이다. 설정의 '번쩍임 줄이기'면 켜지 않는다.
"""
import math
import time

import config

COLS, ROWS = 32, 18                 # 그물 칸 수 (60px 칸)
_tex = None
_keys = []            # [(시각, bulge, chroma px, ring px)] 실제 시간 기준
_start = 0.0
_center = (config.SCREEN_W // 2, config.SCREEN_H // 2)     # 화면 좌표 (왼쪽 아래 기준)
_ring = None          # (시작 시각, 속도 px/s, 두께 px): 퍼져 나가는 굴절 고리
_drawing = False
_mesh = None          # (꼭짓점 배열 셋, 색인 배열)
_zoom = None          # O6 보스 막타 줌: (시작 시각, 화면 x, 화면 y). 볼록 렌즈와 달리 화면 전체를 같은 비율로 당긴다
zoom_requests = 0     # 받아들인 줌 요청 수 (테스트·확인용)
_tear = None          # H6 쌍권총 기탄포: 빔 축을 따라 공간이 위아래로 찢어짐 (dict, 세계 좌표·실제 시간). 없으면 평소 그대로
_tear_mesh = None     # 찢기용 그물 (빔 축에 맞춘 줄, 축 가까이 촘촘하게). 찢기가 걸릴 때마다 새로 만든다


def reset_zoom():
    global _zoom, zoom_requests
    _zoom, zoom_requests = None, 0


def zoom(cx, cy, now=None):
    """화면(세계 층)을 (cx, cy) 쪽으로 고르게 당겼다가 돌아온다 (config.BOSS_KILL_ZOOM). 번쩍임 줄이기와 상관없이
    config.BOSS_KILL_ZOOM_ON으로만 끈다. 실제 시간으로 잰다 (타격 멈춤·슬로모션과 상관없이)."""
    global _zoom, zoom_requests
    if not getattr(config, 'BOSS_KILL_ZOOM_ON', False):
        return
    _zoom = (time.monotonic() if now is None else now, cx, cy)
    zoom_requests += 1


def zoom_scale(now=None):
    """지금 당긴 배율 (1 = 그대로). 빠르게 당기고(t_in) 부드럽게 돌아온다(t_out)."""
    global _zoom
    if _zoom is None:
        return 1.0
    a, t_in, t_out = config.BOSS_KILL_ZOOM
    t = (time.monotonic() if now is None else now) - _zoom[0]
    if t < 0:
        return 1.0
    if t < t_in:
        k = t / t_in
        return 1.0 + a * (1.0 - (1.0 - k) ** 2)
    if t < t_in + t_out:
        k = (t - t_in) / t_out
        return 1.0 + a * (1.0 - k * k * (3 - 2 * k))
    _zoom = None
    return 1.0


def boss_kill(boss):
    """보스를 쓰러뜨렸다: 그 보스 쪽으로 줌 (보스마다 한 번). 일반 적은 부르지 않는다."""
    if getattr(boss, '_kill_zoomed', False):
        return
    boss._kill_zoomed = True
    import camera
    cx, cy = getattr(boss, 'center', (boss.x, boss.y))
    zoom(*camera.to_screen(cx, cy))


def play(keys, cx, cy, ring=None):
    """연출을 시작한다. keys: [(t초, bulge 0~0.5, chroma px, ring px)] (사이는 곧게 잇는다). (cx, cy)는 화면 좌표의 중심.
    ring=(t0, 속도, 두께)를 주면 t0부터 고리가 퍼져 나가며 지나가는 자리를 ring px만큼 굴절시킨다."""
    global _keys, _start, _center, _ring
    import options
    if options.reduce_flash:
        return
    _keys, _start, _center, _ring = list(keys), time.monotonic(), (cx, cy), ring


def pulse(cx, cy, strength=1.0, life=0.5):
    """한 번 터지는 굴절: 볼록하게 부풀었다 꺼지고, 색이 갈라지고, 고리가 퍼진다 (처형·궁극기 마무리)."""
    s = strength
    play([(0.0, 0.0, 0.0, 0.0), (0.04, 0.16 * s, 14 * s, 26 * s), (life * 0.5, 0.04 * s, 7 * s, 16 * s), (life, 0.0, 0.0, 0.0)],
         cx, cy, ring=(0.0, 2600.0, 220.0))


def stop():
    global _keys
    _keys = []


TEAR_ROWS = (0, 3, 6, 10, 15, 20, 26, 32, 39, 47, 57, 70, 86, 106, 132, 165, 206, 258, 322, 402, 500, 620, 770, 950, 1170, 1440,
             1780, 2200)                                       # 찢기 그물의 줄: 축에서 떨어진 거리(px). 틈 가장자리가 또렷하게 축 가까이 촘촘
TEAR_COL = 32                                                  # 축 방향 칸 간격(px). 48이면 찢긴 가장자리가 칸마다 꺾여 보였다


def tear(wx, wy, dx, dy, length, life=None, amp=None, chroma=None, falloff=None, now=None):
    """H6 쌍권총 기탄포: (wx, wy)(세계 좌표, 총구)에서 (dx, dy)(y 위쪽, 단위 벡터) 방향으로 length만큼 뻗은 빛줄기를 따라
    화면이 위아래로 벌어진다 (빔 위쪽 그림은 위로, 아래쪽 그림은 아래로 = 축에 수직). 틈(반폭 amp px)에는 빔 한가운데 빛이 늘어나 차고,
    가장자리는 빨강이 더·파랑이 덜 벌어져 색이 갈라진다. 축에서 멀어질수록(falloff px) 약하고, 총구 뒤는 찢지 않는다.
    빠르게 벌어졌다(0.035초) 닫힌다(life초, 실제 시간). 기본값은 config.PISTOL_ULT_TEAR. 번쩍임 줄이기면 켜지 않는다.
    평소 연출(play·pulse·zoom)은 바뀌지 않고, 같이 걸리면 둘 다 더해진다."""
    global _tear, _tear_mesh
    import options
    if options.reduce_flash:
        return
    d_life, d_amp, d_chroma, d_fall = config.PISTOL_ULT_TEAR
    n = math.hypot(dx, dy) or 1.0
    _tear = {'wx': float(wx), 'wy': float(wy), 'dx': dx / n, 'dy': dy / n, 'length': float(length),
             'life': d_life if life is None else life, 'amp': d_amp if amp is None else amp,
             'chroma': d_chroma if chroma is None else chroma, 'falloff': d_fall if falloff is None else falloff,
             'start': time.monotonic() if now is None else now, 'phase': (wx * 0.37 + wy * 0.11) % 6.283}
    _tear_mesh = None


def _tear_open(t, life):
    """찢긴 틈이 벌어진 정도 0~1: 0.035초에 다 벌어지고 0.07초까지 머문 뒤 life에 닫힌다."""
    if t < 0 or t >= life:
        return 0.0
    if t < 0.035:
        k = t / 0.035
        return 1.0 - (1.0 - k) ** 2
    if t < 0.07:
        return 1.0
    k = (t - 0.07) / max(1e-6, life - 0.07)
    return 1.0 - k * k * (3 - 2 * k)


def tear_state(now=None):
    """지금 걸린 찢기: {'x','y'(화면 좌표, y 위쪽: 카메라·흔들림을 뺀 총구), 'dx','dy','length','open','start',...}. 없으면 None."""
    global _tear
    if _tear is None:
        return None
    now = time.monotonic() if now is None else now
    t = now - _tear['start']
    if t >= _tear['life']:
        _tear = None
        return None
    import camera
    import effects
    sx, sy = camera.to_screen(_tear['wx'], _tear['wy'])
    ox, oy = effects.shake_offset()
    return dict(_tear, x=sx + ox, y=sy + oy, open=_tear_open(t, _tear['life']), t=t)


def _smooth(a, b, v):
    k = min(1.0, max(0.0, (v - a) / (b - a)))
    return k * k * (3 - 2 * k)


def _tear_shifts(px, py, st):
    """화면 점 (px, py)(y 위쪽)에서 그림을 가져올 자리를 빨강·초록·파랑 셋으로. 축에 수직으로만 옮긴다."""
    x0, y0, dx, dy = st['x'], st['y'], st['dx'], st['dy']
    nx, ny = -dy, dx
    rx, ry = px - x0, py - y0
    u = rx * dx + ry * dy
    s = rx * nx + ry * ny
    L = st['length']
    w = st['open'] * _smooth(40.0, 210.0, u) * (1.0 - _smooth(L - 40.0, L + 80.0, u))   # 총구 뒤·빔 끝 너머는 찢지 않는다
    if w <= 0.0 or s == 0.0:
        return [(px, py)] * 3
    r = abs(s)
    h = math.exp(-r / st['falloff'])
    if (st['amp'] * 1.4 + st['chroma']) * w * h < 0.2:      # 멀리는 옮길 것이 없다 (빠르게 넘긴다)
        return [(px, py)] * 3
    ph = st['phase']
    rag = 1.0 + 0.2 * math.sin(u / 61.0 + ph) + 0.1 * math.sin(u / 37.0 + ph * 2.3)   # 틈이 고르지 않게 (찢긴 가장자리, 칸 32px로 부드럽게 이어진다)
    sign = 1.0 if s > 0 else -1.0
    out = []
    for k in (1.0, 0.0, -1.0):                                # 빨강은 더, 파랑은 덜 벌어진다 = 틈 가장자리의 색 번짐
        a = max(0.0, (st['amp'] * rag + k * st['chroma']) * w)
        shift = r * a * h / (r + a * h)                       # 가져올 거리 r' = r^2 / (r + a h): 멀리는 r - a h(밀려남), 틈 안은 빔 한가운데가
        #                                                       고르게 늘어나 찬다 (한 줄만 늘이면 빔 무늬가 세로 막대로 보였다)
        out.append((px - sign * nx * shift, py - sign * ny * shift))
    return out


def tear_sample(x, y, channel=1, now=None):
    """화면 점 (x, y)(y 위쪽)에 그릴 그림을 그림판의 어느 자리에서 가져오는지 (channel 0 빨강, 1 초록, 2 파랑). 찢기가 없으면 그 자리."""
    st = tear_state(now)
    if st is None:
        return (x, y)
    return _tear_shifts(x, y, st)[channel]


def clear():
    """남은 연출을 모두 끈다 (색 번짐·렌즈·고리와 보스 막타 줌). 새 판·구역 이동·방 이동 때 play_mode가 부른다.
    연출은 실제 시간으로 약 1초 돌다 스스로 꺼지지만, 그 사이 화면이 바뀌면 새 화면이 갈라진 채 보였다 (U1-3)."""
    global _zoom, _tear
    stop()
    _zoom = None
    _tear = None


def state():
    """지금의 (bulge, chroma, ring, 지난 시간). 연출 중이 아니면 None."""
    if not _keys:
        return None
    t = time.monotonic() - _start
    if t >= _keys[-1][0]:
        stop()
        return None
    for (t0, *a), (t1, *b) in zip(_keys, _keys[1:]):
        if t0 <= t < t1:
            k = (t - t0) / max(1e-6, t1 - t0)
            return tuple(x + (y - x) * k for x, y in zip(a, b)) + (t,)
    return tuple(_keys[0][1:]) + (t,)


def begin():
    """세계 층을 그리기 직전에 부른다: 연출 중이면 그림판에 그리게 돌린다."""
    global _tex, _drawing
    _drawing = False
    if state() is None and zoom_scale() == 1.0 and tear_state() is None:
        return
    import pico2d.pico2d as p2
    import sdl2
    if not hasattr(sdl2, 'SDL_RenderGeometry'):
        stop()
        return
    if _tex is None:
        _tex = sdl2.SDL_CreateTexture(p2.renderer, sdl2.SDL_PIXELFORMAT_RGBA8888, sdl2.SDL_TEXTUREACCESS_TARGET,
                                      config.SCREEN_W, config.SCREEN_H)
        if not _tex:
            stop()
            return
    if sdl2.SDL_SetRenderTarget(p2.renderer, _tex) != 0:
        stop()
        return
    sdl2.SDL_SetRenderDrawColor(p2.renderer, 0, 0, 0, 255)
    sdl2.SDL_RenderClear(p2.renderer)
    _drawing = True


def _build_mesh():
    """그물의 꼭짓점 배열(빨강·초록·파랑용 셋)과 삼각형 색인. 자리는 고정이고, 가져올 그림판 자리(tex_coord)만 프레임마다 바꾼다."""
    import ctypes

    import sdl2
    n = (COLS + 1) * (ROWS + 1)
    sets = []
    for color in ((255, 0, 0), (0, 255, 0), (0, 0, 255)):
        verts = (sdl2.SDL_Vertex * n)()
        for j in range(ROWS + 1):
            for i in range(COLS + 1):
                v = verts[j * (COLS + 1) + i]
                v.position.x = i * config.SCREEN_W / COLS
                v.position.y = j * config.SCREEN_H / ROWS
                v.color.r, v.color.g, v.color.b, v.color.a = (*color, 255)
        sets.append(verts)
    idx = []
    for j in range(ROWS):
        for i in range(COLS):
            a = j * (COLS + 1) + i
            idx += [a, a + 1, a + COLS + 1, a + 1, a + COLS + 2, a + COLS + 1]
    return sets, (ctypes.c_int * len(idx))(*idx), len(idx), n


def _tear_grid(st):
    """찢기용 그물 (찢기마다 한 번 만든다): 빔이 수평 쪽(45도 안)이면 세로줄은 화면과 나란히(48px), 가로줄은 빔과 나란히
    (축에서 TEAR_ROWS만큼, 축 가까이 촘촘). 가파르면 둘을 바꾼다. 줄을 화면 안으로 눌러 담아 칸이 늘 볼록(평행한 두 변의 사다리꼴)이라
    접히거나 겹치지 않고, 꼭짓점이 모두 화면 안이라 그림판 좌표가 [0, 1]을 넘지 않는다 (SDL이 넘는 값을 거절한다)."""
    global _tear_mesh
    if _tear_mesh is not None and _tear_mesh[0] == st['start']:
        return _tear_mesh[1:]
    import ctypes

    import sdl2
    w, h = config.SCREEN_W, config.SCREEN_H
    X0, Y0 = st['x'], h - st['y']                                # SDL 좌표 (y 아래로)
    ax, ay = st['dx'], -st['dy']
    steep = abs(ay) > abs(ax)
    side, other = (h, w) if steep else (w, h)                    # side = 화면과 나란한 줄의 방향 길이
    lines = [float(c) for c in range(0, int(side), TEAR_COL)] + [float(side)]
    m = (ax / ay) if steep else (ay / ax)                        # 빔의 기울기 (가파르면 x/y)
    cosv = abs(ay) if steep else abs(ax)                         # 화면 축으로 잰 거리 -> 축에 수직인 거리
    need = (other + abs(m) * side) * 1.05 + 4 * TEAR_COL
    rows = []
    for r_ in TEAR_ROWS + (2600, 3200, 4000):
        rows.append(r_)
        if r_ / cosv > need:
            break
    vs = sorted({-r_ / cosv for r_ in rows} | {r_ / cosv for r_ in rows})
    pos = []
    for v in vs:
        for c in lines:
            if steep:                                            # 가로줄 y = c, 빔과 나란한 세로줄 x = X0 + m (y - Y0) + v
                pos.append((min(float(w), max(0.0, X0 + m * (c - Y0) + v)), c))
            else:
                pos.append((c, min(float(h), max(0.0, Y0 + m * (c - X0) + v))))
    nc, n = len(lines), len(pos)
    sets = []
    for color in ((255, 0, 0), (0, 255, 0), (0, 0, 255)):
        verts = (sdl2.SDL_Vertex * n)()
        for v_, (x, y) in zip(verts, pos):
            v_.position.x, v_.position.y = x, y
            v_.color.r, v_.color.g, v_.color.b, v_.color.a = (*color, 255)
        sets.append(verts)
    idx = []
    for k in range(len(vs) - 1):
        for i in range(nc - 1):
            a = k * nc + i
            idx += [a, a + 1, a + nc, a + 1, a + nc + 1, a + nc]
    _tear_mesh = (st['start'], sets, (ctypes.c_int * len(idx))(*idx), len(idx), n, pos)
    return _tear_mesh[1:]


def end():
    """세계 층을 다 그린 뒤(UI 전에) 부른다: 그림판을 그물로 휘고 색을 갈라 화면에 그린다."""
    global _drawing, _mesh
    if not _drawing:
        return
    _drawing = False
    import pico2d.pico2d as p2
    import sdl2
    sdl2.SDL_SetRenderTarget(p2.renderer, None)
    bulge, chroma, ring_amp, t = state() or (0.0, 0.0, 0.0, 0.0)
    w, h = config.SCREEN_W, config.SCREEN_H
    st = tear_state()                                         # H6: 기탄포 찢기가 걸려 있으면 빔에 맞춘 그물로
    if st is not None:
        sets, idx, n_idx, n, pos = _tear_grid(st)
    else:
        if _mesh is None:
            _mesh = _build_mesh()
        sets, idx, n_idx, n = _mesh
        pos = [(i * w / COLS, j * h / ROWS) for j in range(ROWS + 1) for i in range(COLS + 1)]
    zs = zoom_scale()                                         # O6 보스 막타 줌: 그림판의 가운데 쪽 자리를 가져와 고르게 커 보인다
    zx, zy = (_zoom[1], h - _zoom[2]) if _zoom is not None else (w / 2, h / 2)
    cx, cy = _center[0], h - _center[1]                       # SDL은 y가 아래로
    ring_r = ring_w = None
    if _ring is not None and t >= _ring[0] and ring_amp > 0.5:
        ring_r, ring_w = (t - _ring[0]) * _ring[1], _ring[2]
    # 꼭짓점마다 그림판에서 가져올 자리: 중심 방향으로 d만큼 당겨 온다 (당겨 오면 그 자리가 부풀어 보인다)
    base = []
    for x, y in pos:
        dx, dy = x - cx, y - cy
        r = math.hypot(dx, dy) or 1.0
        ux, uy = dx / r, dy / r
        d = bulge * r * math.exp(-(r / 520.0) ** 2)           # 볼록 렌즈
        if ring_r is not None:
            q = (r - ring_r) / ring_w
            if -1.0 < q < 1.0:
                d += ring_amp * math.cos(q * math.pi / 2) ** 2 * (1.0 if q < 0 else -0.6)   # 굴절 고리 (앞은 밀고 뒤는 당긴다)
        base.append((x, y, ux, uy, d, r))
    tears = [_tear_shifts(x, h - y, st) for x, y in pos] if st is not None else None
    sdl2.SDL_SetTextureBlendMode(_tex, sdl2.SDL_BLENDMODE_ADD)   # 세 색을 더해 원래 그림이 된다
    sdl2.SDL_SetRenderDrawColor(p2.renderer, 0, 0, 0, 255)
    sdl2.SDL_RenderClear(p2.renderer)
    for c, (verts, k) in enumerate(zip(sets, (1.0, 0.0, -1.0))):   # 빨강은 더, 파랑은 덜 휜다 = 색 번짐
        for vi, (v, (x, y, ux, uy, d, r)) in enumerate(zip(verts, base)):
            e = d + k * chroma * (0.12 + min(1.6, r / 600.0)) + k * abs(d) * 0.1   # 중심(주인공)은 덜, 가장자리는 크게 갈라진다
            tx, ty = x - ux * e, y - uy * e
            if tears is not None:                             # H6: 빔 축에 수직으로 벌어진 자리 (y 위쪽 좌표로 계산했다)
                px, py = tears[vi][c]
                tx += px - x
                ty -= py - (h - y)
            if zs != 1.0:
                tx, ty = zx + (tx - zx) / zs, zy + (ty - zy) / zs
            v.tex_coord.x = min(1.0, max(0.0, tx / w))
            v.tex_coord.y = min(1.0, max(0.0, ty / h))
        sdl2.SDL_RenderGeometry(p2.renderer, _tex, verts, n, idx, n_idx)
    sdl2.SDL_SetTextureBlendMode(_tex, sdl2.SDL_BLENDMODE_BLEND)
