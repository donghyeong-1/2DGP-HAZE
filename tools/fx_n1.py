"""N1 (2026-12-11) 보스 공격 예고(노랑)와 N-00 공격 연출 시트 (haze-fx 절차, fxkit).

예고 시트는 '진행 단계' 시트다: 한 줄 = [진행 NP장 (k = 0 -> 1)] + [잠김 NL장]. 게임(src/warn_fx.py)이 남은 시간으로 고른다:
  시작(옅게 번지며 나타남) -> 진행(줄어드는 시간이 보인다: 휩쓸며 채워짐·조여 듦·끝에서 끝으로 달림) -> 잠김(마지막 0.1초, 흰 심이 번쩍이며 수축).
줄 0 = 보통, 줄 1 = 번쩍임 줄이기(잠김에 흰 번쩍임이 없다). 방향이 있는 시트는 줄을 (방향 x 2)로 늘린다.
색은 예고 노랑 띠 하나(WARN: 짙은 호박 -> 노랑 -> 흰 심, fx_e2_boss의 'warn'과 같은 색). 맞는 곳의 안쪽은 빛 층의 옅은 덧셈 빛으로만 채운다
(색 층은 가장자리·결만: 뒤의 주인공·적이 가려지지 않게).

  python tools/fx_n1.py --look n1-fan-warn     모아 보기 (shots/fx/<이름>.png, 게임 파일은 그대로)
  python tools/fx_n1.py n1-fan-warn            assets/effects/<이름>.png·json, assets/light/glow_<이름>.png
  python tools/fx_n1.py                        전부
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
WARN = [fx.hexc(c) for c in ('#4a3606', '#a87e10', '#fad25a', '#fff0b4', '#ffffff')]
RAMPS.setdefault('warn', WARN)
NP, NL = 10, 3                       # 진행 장 수, 잠김 장 수
SRC = 'tools/fx_n1.py + tools/fxkit.py (code-drawn, numpy, no image model)'


def smooth(a, b, x):
    return fx.smooth(a, b, x)


def light_fill(p, mask, color, k):
    """mask(그림 전체 크기) 칸에 고른 밝기 k(0~255)의 빛을 더한다 (옅은 면)."""
    if k <= 0:
        return
    p.light[mask] += np.array(color, np.float32) * (k / 255.0)


def put_idx(p, idx, ramp=WARN, a=1.0):
    p.put_ramp((slice(0, p.h), slice(0, p.w)), idx, ramp, a)


# ---------------------------------------------------------------------------------------------------------
# 진행 단계 시트 굽기
def staged_frames(meta, draw, variant=None):
    """draw(p, stage, k, calm, o): stage 'prog'(k 0~1) / 'lock'(k 0~1). 돌려줌: [보통 줄, 줄이기 줄] (각 NP+NL장)."""
    w, h = meta['size']
    ox, oy = meta['origin']
    o = dict(meta.get('options', {}))
    if variant is not None:
        o['variant'] = variant
    rows = []
    for calm in (False, True):
        frames = []
        for i in range(NP + NL):
            p = fx.Painter(w, h, ox, oy, seed=o.get('seed', 1) * 131 + i * 7)
            if i < NP:
                draw(p, 'prog', i / (NP - 1), calm, o)
            else:
                draw(p, 'lock', (i - NP) / max(1, NL - 1), calm, o)
            frames.append(p.images())
        rows.append(frames)
    return rows


def export_staged(name, meta, rows, extra=None):
    m = dict(meta, duration=(NP + NL) / 30)
    fx.export(name, m, rows)
    jp = os.path.join(fx.ROOT, 'assets', 'effects', name + '.json')
    data = json.load(open(jp, encoding='utf-8'))
    data.update(staged=[NP, NL], source=SRC)
    data.update(extra or {})
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def look_staged(name, meta, rows, zoom=3):
    frames = rows[0] + rows[1][NP:]
    path = fx.contact(frames, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=zoom, cols=NP + NL,
                      origin=meta['origin'], actor=HERO, label=f'{name} 진행 {NP} + 잠김 {NL} (+ 줄이기 잠김 {NL})')
    return path


HERO = os.path.join(fx.ROOT, 'assets', 'sprites', 'unified', 'hero6_idle_1.png')
if not os.path.exists(HERO):
    import glob
    _c = sorted(glob.glob(os.path.join(fx.ROOT, 'assets', 'sprites', '**', 'hero6_idle*.png'), recursive=True))
    HERO = _c[0] if _c else None


# ---------------------------------------------------------------------------------------------------------
# 1. N-00 부채 베기 예고 (n1-fan-warn): 판정 상자(Origin.fan_box) 그대로의 면.
#    기준점 = 몸 가운데(body_center). 상자: x 0.3*hb_w(19px) ~ fan_reach(250px), y 발 -30 ~ 머리 +60
#    -> 논리 px: x 10 ~ 125, Y(아래 +) -68 ~ +61. 칼날이 지나갈 길(위 뒤 -> 앞 아래)을 시곗바늘처럼 휩쓸며 면이 차오른다.
FAN_BOX = (10.0, -68.0, 125.0, 61.0)


def box_sdf(X, Y, box, r):
    """둥근 사각형의 부호 거리 (안쪽 -, 논리 px)."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hx, hy = (x1 - x0) / 2 - r, (y1 - y0) / 2 - r
    qx, qy = np.abs(X - cx) - hx, np.abs(Y - cy) - hy
    out = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
    return out + np.minimum(np.maximum(qx, qy), 0) - r


def hash01(a):
    """정수 배열 -> 0~1 고정 난수."""
    n = (a.astype(np.int64) * 374761393 + 668265263) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0


def zone_edge(p, d, bright, appear=1.0, seed=0, broken=None):
    """면의 가장자리: 바깥 1칸 짙은 호박 테, 그 안 1칸 노랑(bright면 흰 노랑), 안쪽으로 번지는 빛(가장자리가 밝고 가운데는 옅다).
    broken(칸 마스크)이면 그 칸들의 테를 고르지 않게 끊는다."""
    idx = np.full(d.shape, -1, np.int64)
    outer = (d > -1.0) & (d <= 0.0)
    inner = (d > -2.0) & (d <= -1.0)
    idx = np.where(outer, 1 if bright < 2 else 2, idx)
    idx = np.where(inner, min(4, bright + 1), idx)
    if broken is not None:
        cut = broken & (outer | inner)
        idx = np.where(cut, -1, idx)
    glow = np.clip(np.exp(np.minimum(d, 0) / 7.0), 0, 1) * (d <= 0)
    if broken is not None:
        glow = glow * np.where(broken, 0.18, 1.0)
    p.light += glow[..., None] * np.array(WARN[2], np.float32) * (0.16 * appear * (1 + 0.5 * (bright >= 3)))
    return idx


def curtain(p, x0, x1, yb, H, k, appear, mask=None, seed=0, filaments=2, embers=6, bright=0.22, fall=1.7):
    """N1-fix: 면 예고를 '빛의 꼴'로 (닫힌 테·둥근 모서리 없이). 사용자 쪽 지적: 상자에 노란 테 = 선택 상자·UI 창처럼 읽힌다.
    - 바닥(시작하는 쪽) 줄 yb에서 위로(Y 작아지는 쪽) 옅어지는 빛의 장막 (빛 층만, 꼭대기는 불꽃처럼 높낮이가 다르다)
    - 좌우 끝은 흔들리는 가는 빛줄기 몇 가닥 (색 층, 성기게), 안쪽에는 위로 오르는 불티
    돌려줌: 칸마다 색 번호(idx). 바닥 줄·끝 표시는 부르는 쪽이 더한다."""
    X, Y = p.X, p.Y
    up = (yb - Y) / H
    inside = (X >= x0) & (X <= x1) & (up >= 0)
    soft = np.clip(np.minimum(X - x0, x1 - X) / 3.0, 0, 1)
    top = 0.8 + 0.12 * np.sin(X * 0.21 + k * 7 + seed) + 0.08 * np.sin(X * 0.53 - k * 11)
    v = np.clip(1 - up / top, 0, 1) ** fall * inside
    col2 = np.round(X / 2).astype(np.int64)
    streak = 0.7 + 0.18 * hash01(col2 * 3 + seed * 7 + int(k * 4)) + 0.12 * np.sin(X * 0.23 + k * 4) * np.sin(X * 0.071 - k * 3 + seed)
    lum = v * soft * streak
    if mask is not None:
        lum = lum * mask
    p.light += lum[..., None] * np.array(WARN[2], np.float32) * (bright * appear)
    idx = np.full(X.shape, -1, np.int64)
    for side, xe in ((-1, x0), (1, x1)):
        for i in range(filaments):
            off = 1.0 + i * 2.6
            hf = H * (0.32 + 0.22 * ((i * 0.61 + seed * 0.37) % 1.0)) * (0.55 + 0.45 * k)
            fx_ = xe - side * off + np.sin(Y * 0.3 + k * 6 + i * 2 + seed) * 1.1
            fil = (np.abs(X - fx_) <= 0.55) & (up >= 0) & (up * H <= hf)
            fil &= hash01(np.round(Y / 2).astype(np.int64) * 7 + i * 13 + (side > 0) * 5 + int(k * 6)) < 0.85 - 0.6 * (up * H / max(hf, 1))
            if mask is not None:
                fil &= mask > 0.5
            idx = np.where(fil, np.where(up * H < hf * 0.4, 2, 1), idx)
    for i in range(embers):
        q = (k * 1.3 + i * 0.173 + seed * 0.11) % 1.0
        x = x0 + (x1 - x0) * ((i * 0.618 + seed * 0.29) % 1.0)
        y = yb - H * 0.75 * q
        if mask is None or mask[int(min(p.h - 1, max(0, y + p.oy))), int(min(p.w - 1, max(0, x + p.ox)))] > 0.5:
            p.px(x, y, WARN[3] if q < 0.4 else WARN[2])
            p.glow(x, y, 4, WARN[2], 22 * (1 - q))
    return idx


def base_line(p, idx, x0, x1, yb, k, bright, cap=5.0, fill_from_ends=True):
    """바닥 줄 + 또렷한 좌우 끝 표시(짧게 솟은 눈금). 끝은 처음부터 보이고, 줄은 시간만큼 양끝에서 가운데로 밝아진다."""
    X, Y = p.X, p.Y
    line = (Y > yb - 2.0) & (Y <= yb) & (X >= x0) & (X <= x1)
    idx = np.where(line, np.maximum(idx, 1), idx)
    half = (x1 - x0) / 2
    lit = line & ((np.minimum(X - x0, x1 - X) <= half * k) if fill_from_ends else True)
    idx = np.where(lit, np.maximum(idx, bright), idx)
    idx = np.where(line & (Y > yb - 1.0) & lit, np.maximum(idx, min(4, bright + 1)), idx)
    for xe, sd in ((x0, 1), (x1, -1)):
        tick = (Y <= yb) & (Y > yb - cap) & (X >= xe + (0 if sd > 0 else -1.6)) & (X <= xe + (1.6 if sd > 0 else 0))
        idx = np.where(tick, min(4, bright + 1), idx)
        p.glow(xe, yb - 2, 7, WARN[2], 60)
    return idx


def _fan_draw(p, stage, k, calm, o):
    """N1-fix: 상자 대신 베는 방향이 읽히는 꼴. 판정 상자 아래 변(발 -30px)이 바닥 줄, 거기서 위로 빛의 장막,
    장막은 칼길(위 뒤 -> 앞 아래)을 따라 휩쓸며 차오른다. 휘두를 호를 따라 가는 빛 결 셋. 좌우 끝(19px·250px)은 또렷하다."""
    X, Y = p.X, p.Y
    x0, y0, x1, y1 = FAN_BOX
    H = y1 - y0
    rr = np.hypot(X, Y)
    ang = np.degrees(np.arctan2(Y, X))
    A0, A1 = -112.0, 78.0
    if stage == 'prog':
        appear = smooth(0.0, 0.25, k)
        th = A0 + (A1 - A0) * (k ** 0.9)
        lead = np.clip((th - ang) / 14.0 + 0.0, 0, 1)                 # 칼끝 바로 뒤는 부드럽게
        mask = np.where(ang <= th, 0.35 + 0.65 * lead, 0.12)            # 아직 안 휩쓴 쪽도 아주 옅게 (어디까지인지)
        idx = curtain(p, x0, x1, y1, H, k, appear, mask=mask, seed=1, filaments=2, embers=8, bright=0.3, fall=1.1)
        inbox = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
        soft = np.clip(np.minimum.reduce([X - x0, x1 - X, Y - y0, y1 - Y]) / 10.0, 0, 1)      # 휩쓴 곳의 옅은 빛 (테 없이 가장자리가 스러진다)
        p.light += ((ang <= th) * soft * (0.5 + 0.5 * lead))[..., None] * np.array(WARN[2], np.float32) * (0.09 * appear)
        lag = th - ang
        for r0, span, c in ((48.0, 40, 1), (82.0, 55, 2), (114.0, 70, 2)):     # 휘두를 호를 따라 가는 빛 결 (칼끝 뒤로 짧게 남는다)
            wob = 0.8 * math.sin(k * 9 + r0)
            arc = (np.abs(rr - r0 - wob) <= 0.6) & inbox & (lag >= 0) & (lag <= span)
            arc &= hash01(np.round(ang / 3).astype(np.int64) * 5 + int(r0)) < 0.92 - 0.6 * np.clip(lag / span, 0, 1)
            idx = np.where(arc, np.where(lag < span * 0.3, c + 1, c), idx)
        hx, hy = math.cos(math.radians(th)), math.sin(math.radians(th))
        for dd in (40, 70, 100, 125):                                     # 칼끝이 지금 지나갈 줄: 빛만 (UI 시곗바늘 대신)
            if x0 <= hx * dd <= x1 and y0 <= hy * dd <= y1:
                p.glow(hx * dd, hy * dd, 12, WARN[2], 46 * appear)
        put_idx(p, idx, a=0.35 + 0.65 * appear)
        put_idx(p, base_line(p, np.full(X.shape, -1, np.int64), x0, x1, y1, k, 2 if k > 0.5 else 1))   # 바닥 줄은 늘 또렷 (점선이 되지 않게)
        p.glow(0, 0, 22, WARN[2], 50 * appear * (0.6 + 0.4 * k))
    else:
        flash = (1.0 - k) * (0.3 if calm else 1.0)
        sh = 1.5 * k
        idx = curtain(p, x0 + sh, x1 - sh, y1, H, 1.0, 1.0 + 0.8 * flash, seed=1, filaments=3, embers=10, bright=0.34, fall=1.1)
        idx = base_line(p, idx, x0 + sh, x1 - sh, y1, 1.0, 3 if (calm or k >= 0.6) else 4)
        put_idx(p, idx)
        p.glow(0, 0, 26, WARN[3], 60 + 50 * flash)


FAN_META = dict(size=[140, 150], origin=[10, 75], options=dict(seed=801))


# ---------------------------------------------------------------------------------------------------------
# 2. 둥근 면: 검 감옥(n1-prison-warn)·오버로드 폭발(n1-burst-warn).
#    감옥: 판정 = 주인공 가운데가 반지름 prison_r - 40(190px = 95 논리) 안. 검이 선 자리(230px = 115)에서 판정 끝(95)까지 조여 드는 고리가 시간.
#    폭발: 판정 = 반지름 burst_r(400px = 200). 테두리가 위에서 시계 방향으로 차오르고, 방의 빛 알갱이가 몸 쪽으로 빨려 든다.
def disc_edge(p, d, perim, R0, k, bright, appear, seed=0):
    """N1-fix: 둥근 면의 가장자리를 고른 2px 테(선택 원) 대신 일렁이는 불꽃 가장자리로.
    고르지 않게 끊긴 테 + 안쪽으로 짧게 핥는 불꽃 혀 + 안쪽으로 번지는 빛. 끝(어디까지 맞는지)은 지금만큼 읽힌다."""
    span = np.maximum(1.0, perim * R0 / 5.0)
    bucket = np.floor(perim * R0 / (3.0 + 6.0 * hash01(np.floor(perim * R0 / 9.0).astype(np.int64) + seed))).astype(np.int64)
    keep = hash01(bucket * 7 + seed + int(k * 5)) < 0.8
    outer = (d > -1.0) & (d <= 0.0)
    inner = (d > -2.0) & (d <= -1.0)
    idx = np.full(d.shape, -1, np.int64)
    idx = np.where(outer & keep, 1 if bright < 2 else 2, idx)
    idx = np.where(inner & keep & (hash01(bucket * 3 + seed) < 0.55), min(4, bright + 1), idx)
    tb = np.floor(perim * R0 / 4.0).astype(np.int64)                   # 불꽃 혀: 둘레 4칸마다 1칸 폭, 길이가 다르고 깜박인다
    thin = ((perim * R0 / 4.0) % 1.0) < 0.3
    ln = 2.0 + 7.0 * hash01(tb * 5 + seed + int(k * 7) * 3) * (0.6 + 0.4 * k)
    tongue = thin & (d <= -1.0) & (d >= -ln) & (hash01(tb * 11 + seed) < 0.4)
    idx = np.where(tongue & (idx < 0), np.where(d > -ln * 0.5, bright, 1), idx)
    glow = np.clip(np.exp(np.minimum(d, 0) / 7.0), 0, 1) * (d <= 0)
    p.light += glow[..., None] * np.array(WARN[2], np.float32) * (0.15 * appear * (1 + 0.5 * (bright >= 3)))
    return idx


def _disc_zone(p, R0, k, appear, calm, stage, closing=None, clock=False, motes=0, seed=0):
    X, Y = p.X, p.Y
    rr = np.hypot(X, Y)
    ang = np.arctan2(X, -Y)                                   # 위 0 -> 시계 방향 + (그림 좌표)
    u = (ang % TAU) / TAU
    perim = np.arctan2(Y, X)
    if stage == 'prog':
        d = rr - R0 + 0.4 * np.sin(perim * 13 + k * 8.0) + 0.25 * np.sin(perim * 29 - k * 11.0)
        area = d <= 0
        light_fill(p, area, WARN[2], (5 if R0 > 150 else 9) * appear + (6 if R0 > 150 else 10) * k)
        broken = None
        if clock:
            broken = u > k
        idx = disc_edge(p, d, perim, R0, k, 2 if k > 0.5 else 1, appear * (0.7 if R0 > 150 else 1.0), seed=seed)
        if clock:
            idx = np.where(broken & (idx >= 0), 0, idx)                   # 아직 안 찬 쪽은 짙은 호박 (끝은 보인다)
            # 아직 안 찬 쪽도 경계는 처음부터 보인다 (어디까지 달아나야 하는지): 짙은 호박 테 한 줄, 고르지 않게 조금 끊김
            p.light += ((u > k) * np.clip(np.exp(np.minimum(d, 0) / 5.0), 0, 1) * (d <= 0))[..., None] * np.array(WARN[2], np.float32) * 0.1 * appear
            hx, hy = math.sin(k * TAU), -math.cos(k * TAU)            # 차오르는 끝의 밝은 점
            p.glow(hx * R0, hy * R0, 14, WARN[3], 110 * appear)
            p.disc(hx * (R0 - 1.5), hy * (R0 - 1.5), 2.2, WHITE)
        if closing is not None:                                   # 조여 드는 고리: 바깥(검 자리)에서 판정 끝까지
            rc = closing + (R0 - closing) * (k ** 0.85)
            cb = np.floor(perim * rc / (5.0 + 9.0 * hash01(np.floor(perim * 4).astype(np.int64) + 3))).astype(np.int64)
            band = (np.abs(rr - rc + 0.8 * np.sin(perim * 7 + k * 9)) <= 0.9) & (hash01(cb * 13 + int(k * 6)) < 0.62)   # 고르지 않게 끊긴 불꽃 고리
            idx = np.where(band, 3, idx)
            idx = np.where(band & (hash01(cb * 5) < 0.25), 4, idx)
            p.light += (np.clip(1 - np.abs(rr - rc) / 6, 0, 1) ** 2)[..., None] * np.array(WARN[2], np.float32) * 0.5 * appear
            # 고리와 판정 끝 사이: 아직 남은 시간만큼 옅은 결

        put_idx(p, idx, a=0.3 + 0.7 * appear)
        rng = np.random.default_rng(seed)
        for i in range(motes):                                     # 빨려 드는 빛 알갱이 (바깥 -> 가운데)
            a0 = rng.uniform(0, TAU)
            sp = rng.uniform(0.7, 1.3)
            q = (k * sp * 1.6 + rng.uniform(0, 1)) % 1.0
            r = R0 * 1.02 * (1 - q) ** 1.6
            x, y = math.cos(a0) * r, math.sin(a0) * r
            tail = 4 + 10 * q
            p.line(x, y, x + math.cos(a0) * tail, y + math.sin(a0) * tail, WARN[2] if q < 0.7 else WARN[3], 1)
            p.glow(x, y, 6, WARN[2], 26)
    else:
        shrink = 4.0 * k
        flash = (1.0 - k) * (0.3 if calm else 1.0)
        d = rr - R0 + shrink
        area = d <= 0
        light_fill(p, area, WARN[2], (7 if R0 > 150 else 14) + (14 if R0 > 150 else 30) * flash)
        idx = disc_edge(p, d, np.arctan2(Y, X), R0, 1.0, 3 if (calm or k >= 0.6) else 4, 0.8 + 0.6 * flash, seed=seed)
        put_idx(p, idx)


def _prison_draw(p, stage, k, calm, o):
    appear = smooth(0.0, 0.25, k) if stage == 'prog' else 1.0
    _disc_zone(p, 95.0, k, appear, calm, stage, closing=115.0, motes=10, seed=5)
    if stage == 'lock' and not calm:
        p.glow(0, 0, 30, WARN[3], 80 * (1 - k))


def _burst_draw(p, stage, k, calm, o):
    appear = smooth(0.0, 0.08, k) if stage == 'prog' else 1.0
    _disc_zone(p, 200.0, k, appear, calm, stage, clock=True, motes=26, seed=9)


PRISON_META = dict(size=[226, 226], origin=[113, 113], options=dict(seed=811))
BURST_META = dict(size=[412, 412], origin=[206, 206], options=dict(seed=812))


# ---------------------------------------------------------------------------------------------------------
# 3. 바닥 표시 (n1-mark): 떨어질·솟을 자리. 판정 폭 그대로의 바닥 꺾쇠 + 위로 옅어지는 빛 기둥(위에서 떨어진다는 뜻).
#    진행: 바깥에서 판정 폭까지 꺾쇠가 조여 들고 기둥이 짙어진다. 줄(폭): 0 검 비 32px / 1 기둥·조각 60px / 2 낙하 90px.
MARK_W = (16.0, 30.0, 45.0)          # 논리 px (화면 32·60·90)


def _mark_draw(p, stage, k, calm, o):
    """N1-fix: 바닥 줄(판정 폭 그대로, 끝 눈금) + 위로 옅어지는 빛의 장막 + 가장자리 빛줄기 + 위에서 흘러내리는 가루.
    네모 기둥·옆 테를 없앴다(UI 창처럼 읽혔다). 시간: 바닥 줄이 양끝에서 가운데로 밝아지고 장막이 높아진다."""
    hw = MARK_W[o['variant']] / 2
    H = 70.0 + hw * 1.2
    if stage == 'prog':
        appear = smooth(0.0, 0.1, k)
        idx = curtain(p, -hw, hw, 0.0, H * (0.6 + 0.4 * k), k, appear, seed=o['variant'] + 2, filaments=1 if hw < 10 else 2,
                      embers=3 if hw < 10 else 5, bright=0.16 + 0.12 * k)
        put_idx(p, idx, a=0.4 + 0.6 * appear)
        put_idx(p, base_line(p, np.full(idx.shape, -1, np.int64), -hw, hw, 0.0, k, 2 if k > 0.5 else 1, cap=4.0 if hw < 10 else 5.0))
        for i in range(4):                                     # 위에서 흘러내리는 가루 (위에서 떨어진다는 뜻)
            q = (k * 1.5 + i * 0.29) % 1.0
            x = (((i * 0.37) % 1.0) - 0.5) * hw * 1.6
            y = -H * (1 - q)
            p.px(x, y, WARN[2] if q < 0.8 else WARN[3])
    else:
        flash = (1.0 - k) * (0.3 if calm else 1.0)
        sh = 1.0 * k
        idx = curtain(p, -hw + sh, hw - sh, 0.0, H, 1.0, 1.0 + 0.8 * flash, seed=o['variant'] + 2, filaments=2, embers=5, bright=0.3)
        idx = base_line(p, idx, -hw + sh, hw - sh, 0.0, 1.0, 3 if (calm or k >= 0.6) else 4)
        put_idx(p, idx)
        p.glow(0, -2, hw + 10, WARN[3], 60 + 60 * flash)


MARK_META = dict(size=[96, 140], origin=[48, 136], options=dict(seed=821))


# ---------------------------------------------------------------------------------------------------------
# 4. 짧은 손·검의 기운 (n1-charge): 보스의 손·무기·N-00의 검에 맺히는 노란 빛. 둘레의 불티가 빨려 들고 심이 커진다.
def _charge_draw(p, stage, k, calm, o):
    rng = np.random.default_rng(31)
    if stage == 'prog':
        appear = smooth(0.0, 0.3, k)
        core = 1.5 + 3.5 * k
        for i in range(9):
            a0 = rng.uniform(0, TAU)
            q = (k * rng.uniform(1.4, 2.2) + rng.uniform(0, 1)) % 1.0
            r = 22 * (1 - q) ** 1.4 + core
            x, y = math.cos(a0) * r, math.sin(a0) * r
            tl = 3 + 5 * q
            p.line(x, y, x + math.cos(a0) * tl, y + math.sin(a0) * tl, WARN[2] if q < 0.6 else WARN[3], 1, a=appear)
        p.blob(0, 0, core + 1.0, WARN[1], seed=k * 3, rough=0.2, a=appear)
        p.blob(0, 0, core, WARN[2], seed=k * 5, rough=0.2, a=appear)
        p.disc(0, 0, max(0.8, core * 0.45), WARN[3] if k < 0.7 else WHITE)
        p.glow(0, 0, 10 + 10 * k, WARN[2], (60 + 70 * k) * appear)
    else:
        flash = (1.0 - k) * (0.3 if calm else 1.0)
        r = 6.0 - 3.5 * k
        if flash > 0.5:
            for i in range(4):                                   # 네 갈래 반짝임
                a = i * TAU / 4 + 0.3
                p.needle(0, 0, math.cos(a) * 14 * flash, math.sin(a) * 14 * flash, WARN[3], 2, tip=WHITE)
        p.disc(0, 0, r, WARN[3])
        p.disc(0, 0, r * 0.55, WHITE if not calm else WARN[3])
        p.glow(0, 0, 18, WARN[3], 90 + 90 * flash)


CHARGE_META = dict(size=[56, 56], origin=[28, 28], options=dict(seed=831))


STAGED_DIRS = {}


# ---------------------------------------------------------------------------------------------------------
# 5. 줄 예고 (n1-aim): 찌르기·일제 관통. 판정 폭(검 상자 +-16 + 칼끝)의 띠를 128방향 마디로 굽고 게임이 줄 위에 이어 놓는다.
#    프레임: dim(아직 안 찬 곳) / fill0·fill1(찬 곳, 결이 흐른다) / lock0·lock1(잠김: 흰 심 -> 수축) / calm(줄이기 잠김)
AIM_HW = 10.0                        # 띠 반폭 (논리 px = 화면 20)
AIM_FRAMES = ['dim', 'fill0', 'fill1', 'lock0', 'lock1', 'calm']


def _aim_tile(v, name):
    import make_enemy_fx as E
    S = E.SEG_SIZE
    p = fx.Painter(S, S, S // 2, S // 2, seed=v * 13 + AIM_FRAMES.index(name))
    inside, s, vs = E._seg_grid(p, v)
    vv = np.abs(vs)
    idx = np.full(vv.shape, -1, np.int64)
    hw = AIM_HW
    if name == 'dim':
        edge = (vv > hw - 1.0) & (vv <= hw) & (((s * 3) % 1.0) < 0.55)
        idx = np.where(edge, 0, idx)
        lum = (vv <= hw) * 0.05
    elif name.startswith('fill'):
        ph = 0.0 if name == 'fill0' else 0.5
        idx = np.where((vv > hw - 1.0) & (vv <= hw), 2, idx)
        idx = np.where((vv > hw - 2.0) & (vv <= hw - 1.0), 1, idx)
        streak = (np.abs(vs - 3.5) <= 0.5) & (((s + ph) % 1.0) < 0.35) | (np.abs(vs + 4.5) <= 0.5) & (((s + ph + 0.45) % 1.0) < 0.25)
        idx = np.where(streak, 1, idx)
        lum = (vv <= hw) * (0.10 + 0.22 * np.clip(vv / hw, 0, 1) ** 3)
    elif name in ('lock0', 'calm'):
        hot = name == 'lock0'
        idx = np.where((vv > hw - 1.0) & (vv <= hw), 4 if hot else 3, idx)
        idx = np.where((vv > hw - 2.0) & (vv <= hw - 1.0), 3 if hot else 2, idx)
        idx = np.where(vv <= (1.2 if hot else 0.6), 4 if hot else 3, idx)
        lum = (vv <= hw) * (0.5 if hot else 0.22)
    else:                                                       # lock1: 수축 (테가 안으로 2칸)
        h2 = hw - 2.0
        idx = np.where((vv > h2 - 1.0) & (vv <= h2), 3, idx)
        idx = np.where(vv <= 0.6, 3, idx)
        lum = (vv <= h2) * 0.3
    idx = np.where(inside, idx, -1)
    p.put_ramp((slice(0, S), slice(0, S)), idx, WARN)
    p.light[...] = np.where(inside[..., None], lum[..., None] * np.array(WARN[2], np.float32), 0.0)
    return p.images()


def build_aim(look):
    import make_enemy_fx as E
    rows = [[_aim_tile(v, nm) for nm in AIM_FRAMES] for v in range(E.SEG_N)]
    path = E._seg_look('n1-aim', rows, AIM_FRAMES, AIM_FRAMES)
    if look:
        print('본다', path)
        return
    E._export_segments('n1-aim', rows, AIM_FRAMES)
    jp = os.path.join(fx.ROOT, 'assets', 'effects', 'n1-aim.json')
    data = json.load(open(jp, encoding='utf-8'))
    data['source'] = SRC
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('구움 n1-aim')


# ---------------------------------------------------------------------------------------------------------
# 6. 대검 기둥 (n1-column): 폭 great_w(110px = 55 논리)의 세로 타일. 게임이 위에서부터 '찬 곳'을 진행만큼 내려 그린다
#    (하늘에서 내려온다). 프레임: dim / fill0·fill1 / lock0·lock1 / calm. 바닥 표적은 n1-mark의 넓은 줄을 같이 쓴다.
COL_HW, COL_TILE = 27.5, 24
COL_FRAMES = ['dim', 'fill0', 'fill1', 'lock0', 'lock1', 'calm']


def _column_tile(name):
    w = int(COL_HW * 2 + 6)
    p = fx.Painter(w, COL_TILE, w / 2, 0)
    X, Y = p.X, p.Y
    vv = np.abs(X)
    idx = np.full(X.shape, -1, np.int64)
    hw = COL_HW
    if name == 'dim':
        idx = np.where((vv > hw - 1) & (vv <= hw) & ((Y % 8) < 6), 1, idx)
        lum = (vv <= hw) * (0.06 + 0.1 * np.clip(vv / hw, 0, 1) ** 4)
    elif name.startswith('fill'):
        ph = 0 if name == 'fill0' else COL_TILE / 2
        idx = np.where((vv > hw - 1) & (vv <= hw), 3, idx)
        idx = np.where((vv > hw - 2) & (vv <= hw - 1), 2, idx)
        for xo, off, ln in ((-9.5, 0, 7), (6.5, 11, 5), (14.5, 5, 9), (-19.5, 17, 4)):   # 내려오는 속도선 (고르지 않게)
            streak = (np.abs(X - xo) <= 0.5) & (((Y + ph + off) % COL_TILE) < ln)
            idx = np.where(streak, 2, idx)
        lum = (vv <= hw) * (0.16 + 0.34 * np.clip(vv / hw, 0, 1) ** 3)
    elif name in ('lock0', 'calm'):
        hot = name == 'lock0'
        idx = np.where((vv > hw - 1) & (vv <= hw), 4 if hot else 3, idx)
        idx = np.where((vv > hw - 2) & (vv <= hw - 1), 3 if hot else 2, idx)
        idx = np.where(vv <= (1.5 if hot else 0.6), 4 if hot else 3, idx)
        lum = (vv <= hw) * (0.45 if hot else 0.2)
    else:
        h2 = hw - 3
        idx = np.where((vv > h2 - 1) & (vv <= h2), 3, idx)
        idx = np.where(vv <= 0.6, 3, idx)
        lum = (vv <= h2) * 0.28
    p.put_ramp((slice(0, p.h), slice(0, p.w)), idx, WARN)
    p.light[...] = lum[..., None] * np.array(WARN[2], np.float32)
    return p.images()


def build_column(look):
    frames = [_column_tile(n) for n in COL_FRAMES]
    meta = dict(size=[frames[0][0].width, COL_TILE], origin=[frames[0][0].width // 2, 0], duration=len(frames) / 30, fps=30)
    path = fx.contact(frames, os.path.join(fx.ROOT, 'shots', 'fx', 'n1-column.png'), zoom=6, cols=len(frames),
                      label='n1-column ' + ' '.join(COL_FRAMES))
    if look:
        print('본다', path)
        return
    fx.export('n1-column', meta, [frames])
    jp = os.path.join(fx.ROOT, 'assets', 'effects', 'n1-column.json')
    data = json.load(open(jp, encoding='utf-8'))
    data.update(beam_frames=COL_FRAMES, tile=COL_TILE, source=SRC)
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('구움 n1-column')


# ---------------------------------------------------------------------------------------------------------
# 7. 바닥 띠 (n1-strip, effects.draw_warn 대신): 가로 타일 x 4장 반복 x 색 줄 셋(예고 노랑 / 붉음 / 청록).
#    짙은 테 -> 색 띠 -> 흰 심이 흐르고 위로 옅은 빛. 길이는 게임이 타일을 이어 맞춘다.
STRIP_TILE = 24
STRIP_RAMPS = ('warn', 'crimson', 'haze')


def _strip_tile(ramp, i):
    R = RAMPS[ramp]
    p = fx.Painter(STRIP_TILE, 12, 0, 10)
    X, Y = p.X, p.Y
    ph = i / 4
    idx = np.full(X.shape, -1, np.int64)
    idx = np.where((Y > -3) & (Y <= 0), 1, idx)
    idx = np.where((Y > -2) & (Y <= -1), 2, idx)
    core = (Y > -2) & (Y <= -1) & ((((X / STRIP_TILE) + ph) % 0.5) < 0.2)
    idx = np.where(core, 4, idx)
    ticks = (Y > -5) & (Y <= -3) & (np.abs(((X + ph * STRIP_TILE) % 12) - 6) <= 0.6)
    idx = np.where(ticks, 2, idx)
    p.put_ramp((slice(0, p.h), slice(0, p.w)), idx, R)
    up = np.clip(-Y / 10, 0, 1)
    p.light[...] = ((Y <= 0) * (1 - up) ** 2 * 0.35)[..., None] * np.array(R[2], np.float32)
    return p.images()


def build_strip(look):
    rows = [[_strip_tile(r, i) for i in range(4)] for r in STRIP_RAMPS]
    meta = dict(size=[STRIP_TILE, 12], origin=[0, 10], duration=4 / 15, fps=15)
    path = fx.contact(rows[0] + rows[1] + rows[2], os.path.join(fx.ROOT, 'shots', 'fx', 'n1-strip.png'), zoom=8, cols=4,
                      label='n1-strip warn / crimson / haze')
    if look:
        print('본다', path)
        return
    fx.export('n1-strip', meta, rows)
    jp = os.path.join(fx.ROOT, 'assets', 'effects', 'n1-strip.json')
    data = json.load(open(jp, encoding='utf-8'))
    data.update(loop=True, tile=STRIP_TILE, ramps=list(STRIP_RAMPS), source=SRC)
    data.pop('duration', None)
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('구움 n1-strip')


# ---------------------------------------------------------------------------------------------------------
STAGED = {
    'n1-fan-warn': (FAN_META, _fan_draw),
    'n1-prison-warn': (PRISON_META, _prison_draw),
    'n1-burst-warn': (BURST_META, _burst_draw),
    'n1-charge': (CHARGE_META, _charge_draw),
}
VARIANT_STAGED = {
    'n1-mark': (MARK_META, _mark_draw, 3),
}


def build_staged(name, look):
    if name in VARIANT_STAGED:
        meta, draw, nv = VARIANT_STAGED[name]
        rows = []
        for v in range(nv):
            rows += staged_frames(meta, draw, variant=v)
        path = fx.contact([f for r in rows for f in r], os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=3, cols=NP + NL,
                          origin=meta['origin'], actor=HERO, label=f'{name} 줄마다 보통/줄이기 x {nv}')
        if look:
            print('본다', path)
            return
        export_staged(name, meta, rows, dict(rows_per_variant=2))
        print('구움', name)
        return
    meta, draw = STAGED[name]
    rows = staged_frames(meta, draw)
    path = look_staged(name, meta, rows)
    if look:
        print('본다', path)
        return
    export_staged(name, meta, rows)
    print('구움', name)


# ---------------------------------------------------------------------------------------------------------
# 8. 머리 위 '!' (n1-bang / n1-bang-big) 와 돌진 바닥 띠 (n1-rush-*): 예전 붉음 <-> 노랑 번갈이 대신 예고 노랑 한 띠의 층.
#    '!'은 위가 밝고(흰 끝) 아래로 노랑 -> 호박으로 짙어지고, 짙은 호박 테두리. 한 주기에 흰 반짝임이 위에서 아래로 한 번 흐르고
#    둘레 빛이 숨 쉰다. 모양(글자 마스크)과 돌진 띠의 그리기는 E1(make_enemy_fx)의 것을 그대로 쓴다.
def _bang_draw(p, ph, R, o):
    import make_enemy_fx as me
    k = o['k']
    mask = me._bang_mask(p.X, p.Y, k)
    edge = me._dilate(mask) & ~mask
    f = np.clip((p.Y + 27.0 * k) / (17.0 * k), 0.0, 1.0)           # 막대 위 0 -> 아래 1
    lit = (p.X < -0.6 * k) & (p.X > -2.4 * k)                         # 빛 받은 왼쪽 줄
    shade = p.X > 0.9 * k                                             # 오른쪽 그늘
    body = np.full(p.X.shape, 2)
    body = np.where(lit, 3, body)
    body = np.where(shade, 1, body)
    body = np.where((f < 0.28) & ~shade, body + 1, body)              # 위는 한 단 밝게 (흰 끝)
    body = np.where((f > 0.72) & (p.Y < -9.0 * k) & ~lit, np.maximum(body - 1, 1), body)   # 막대 아래는 한 단 짙게
    dot = p.Y > -9.0 * k
    body = np.where(dot, np.where(p.X < -0.4 * k, 3, np.where(p.X > 0.9 * k, 1, 2)), body)
    sweep = -30.0 * k + 30.0 * k * ph                                 # 흰 반짝임이 비스듬히 위에서 아래로
    glint = (np.abs(p.Y - sweep - 0.6 * p.X) < 0.75) & ~shade
    body = np.where(glint, 4, body)
    body = np.where(mask, np.clip(body, 1, 4), -1)
    full = (slice(0, p.h), slice(0, p.w))
    p.put(full, edge, WARN[0])
    p.put_ramp(full, body, WARN)
    pulse = 0.5 + 0.5 * math.cos(TAU * ph)
    p.glow(0, -15 * k, 15 * k, WARN[2], 80 + 50 * pulse)
    p.glow(0, -20 * k, 6 * k, WARN[3], 40 + 30 * pulse)


def _loop_meta():
    import make_enemy_fx as me
    import make_fx2 as m
    return {
        'n1-bang': (dict(size=[16, 32], origin=[8, 31], duration=0.5, fps=30, options=dict(ramp='warn', seed=71, period=0.5, k=1.0)),
                    m._periodic(_bang_draw)),
        'n1-bang-big': (dict(size=[24, 50], origin=[12, 48], duration=0.5, fps=30,
                             options=dict(ramp='warn', seed=72, period=0.5, k=1.65)), m._periodic(_bang_draw)),
        'n1-rush-r': (dict(size=[me.STRIP_TILE, 14], origin=[0, 12], duration=0.4, fps=30,
                           options=dict(ramp='warn', seed=73, period=0.4, dir=1, tile=me.STRIP_TILE)), m._periodic(me._rush_strip_draw)),
        'n1-rush-l': (dict(size=[me.STRIP_TILE, 14], origin=[me.STRIP_TILE, 12], duration=0.4, fps=30,
                           options=dict(ramp='warn', seed=74, period=0.4, dir=-1, tile=me.STRIP_TILE)), m._periodic(me._rush_strip_draw)),
        'n1-rush-head': (dict(size=[14, 22], origin=[2, 16], duration=0.4, fps=30, options=dict(ramp='warn', seed=75, period=0.4)),
                         m._periodic(me._rush_head_draw)),
    }


LOOP_NAMES = ('n1-bang', 'n1-bang-big', 'n1-rush-r', 'n1-rush-l', 'n1-rush-head')


def build_loop(name, look):
    meta, create = _loop_meta()[name]
    frames = fx.render(meta, create)
    w, h = meta['size']
    path = fx.contact(frames, os.path.join(fx.ROOT, 'shots', 'fx', name + '.png'), zoom=6, cols=len(frames), origin=meta['origin'],
                      actor=HERO, label=f'{name} {w}x{h} {len(frames)}f loop')
    if look:
        print('본다', path)
        return
    fx.export(name, dict(meta), [frames])
    jp = os.path.join(fx.ROOT, 'assets', 'effects', name + '.json')
    data = json.load(open(jp, encoding='utf-8'))
    data.update(loop=True, source=SRC)
    data.pop('duration', None)
    if meta['options'].get('tile'):
        data['tile'] = meta['options']['tile']
    json.dump(data, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('구움', name)


OTHER = {'n1-aim': build_aim, 'n1-column': build_column, 'n1-strip': build_strip}
OTHER.update({n: (lambda look, n=n: build_loop(n, look)) for n in LOOP_NAMES})
ALL = list(STAGED) + list(VARIANT_STAGED) + list(OTHER)


def main(argv):
    look = '--look' in argv
    names = [a for a in argv if not a.startswith('--')] or ALL
    for name in names:
        if name in STAGED or name in VARIANT_STAGED:
            build_staged(name, look)
        elif name in OTHER:
            OTHER[name](look)
        else:
            print('모르는 이름', name)


if __name__ == '__main__':
    main(sys.argv[1:])
