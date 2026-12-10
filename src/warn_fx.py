"""N1 (2026-12-11) 적 공격 예고(노랑)를 그리는 도우미. 시트는 tools/fx_n1.py가 굽는다 (실행 중 사각형 없음).

사용자(12/11): "보스 공격 전에 나오는 노란색 효과 개선하자." 색은 예고 노랑 하나(config.FALL_WARN_COLOR, O7)를 지키고 만듦새를 올린다.
예고는 세 박자로 읽힌다:
  ① 시작: 옅게 번지며 나타난다 (진행 시트의 앞 장들)
  ② 진행: 남은 시간이 보인다 (휩쓸며 채워짐 / 조여 듦 / 끝에서 끝으로 달림). 진행 k = 지난 시간 / (예고 - LOCK)
  ③ 잠김: 마지막 LOCK초, 흰 심이 번쩍이며 수축한다 ("지금 피해라"). 번쩍임 줄이기면 흰 번쩍임이 없는 줄을 쓴다.
판정·예고 시간은 그대로다: 그림만 예고 시간에 맞춰 고른다.

  draw(name, x, y, t, total, flip=False, row=0)   진행 단계 시트 한 장 (t = 예고가 시작된 뒤 지난 초, total = 예고 길이)
  stage(t, total) -> ('prog'|'lock', k)            지금 단계와 그 안의 진행 0~1
"""
import math

import config
import effects
import options

LOCK = 0.1                       # 잠김 (마지막 이만큼은 흰 심이 번쩍이며 수축)
WARN = config.FALL_WARN_COLOR


def stage(t, total):
    """('prog', k) 또는 ('lock', k). 예고가 아주 짧으면(LOCK의 두 배 아래) 잠김을 그 절반으로 줄인다."""
    lock = min(LOCK, max(0.0, total) * 0.5)
    if t >= total - lock:
        return 'lock', max(0.0, min(1.0, (t - (total - lock)) / max(lock, 1e-3)))
    return 'prog', max(0.0, min(1.0, t / max(total - lock, 1e-3)))


def frame_of(name, t, total):
    """진행 단계 시트에서 쓸 장 번호 (줄 안에서)."""
    np_, nl = effects.sheet_info(name)['staged']
    st, k = stage(t, total)
    if st == 'lock':
        return np_ + min(nl - 1, int(k * nl))
    return min(np_ - 1, int(k * np_))


def row_of(row=0):
    """방향 줄 row의 보통/줄이기 줄 번호."""
    return row * 2 + (1 if options.reduce_flash else 0)


def draw(name, x, y, t, total, flip=False, row=0, glow=1.0):
    info = effects.sheet_info(name)
    n = info['frames'] // info.get('variants', 1)
    i = frame_of(name, t, total)
    effects.draw_sheet_frame(name, int(x) // 2 * 2, int(y) // 2 * 2, (i + 0.5) / n, flip=flip, variant=row_of(row), glow=glow)


def locked(t, total):
    return stage(t, total)[0] == 'lock'


def pulse(t, rate=6.0):
    """예고 테두리 빛의 숨 (0.55~1)."""
    return 0.775 + 0.225 * math.sin(t * rate * math.tau)


# ----- 줄 예고 (찌르기·일제 관통): n1-aim 마디를 실제 줄 위에 이어 놓는다 -----
def draw_line(x0, y0, ang_deg, length, t, total, room=None, start=0.0):
    """(x0, y0)에서 ang_deg 방향(위가 +y) start~length px에 n1-aim 마디를 틈 없이 잇는다(enemy_fx.draw_segments와 같은 걸음).
    진행 k만큼 검 쪽부터 '찬 마디'가 달려 나가고 나머지는 옅은 마디, 마지막 0.1초는 잠김 마디. room을 주면 벽 칸에서 멈춘다."""
    import assets
    import enemy_fx
    import room as room_module
    info = effects.sheet_info('n1-aim')
    names = info['beam_frames']
    a = math.radians(ang_deg)
    v = enemy_fx.seg_variant(a)
    fw, fh = info['frameSize']
    px, py = info['pivot']
    s = info.get('scale', config.EFFECT_SCALE)
    sa, sb = info['steps'][v]
    step = (sa * s, -sb * s)
    seg = math.hypot(*step)
    st, k = stage(t, total)
    img = assets.image('effects/n1-aim.png')
    glow = assets.image('light/glow_n1-aim.png')
    ga = effects.GLOW_ALPHA * (0.5 if options.reduce_flash else 1.0)
    fill_to = start + (length - start) * (k ** 0.8) if st == 'prog' else length
    ux, uy = step[0] / seg, step[1] / seg
    bx, by = int(x0 + ux * start) // 2 * 2, int(y0 + uy * start) // 2 * 2
    spots = []
    i = 0
    while start + (i + 0.5) * seg < length:
        cx, cy = bx + (i + 0.5) * step[0], by + (i + 0.5) * step[1]
        if room is not None and room.tile_at_world(cx, cy) == room_module.SOLID:
            break
        d = start + (i + 0.5) * seg
        if st == 'lock':
            nm = 'calm' if options.reduce_flash else ('lock0' if k < 0.5 else 'lock1')
        elif d <= fill_to:
            nm = 'fill0' if (i + int(t * 10)) % 2 == 0 else 'fill1'
        else:
            nm = 'dim'
        spots.append((int(round(cx)) // 2 * 2 - px * s, int(round(cy)) // 2 * 2 - (fh - py) * s, names.index(nm)))
        i += 1
    for x, y, f in spots:
        assets.draw_clip_added(glow, f * fw, glow.h - (v + 1) * fh, fw, fh, x, y, '', s, ga)
    for x, y, f in spots:
        assets.draw_clip(img, f * fw, img.h - (v + 1) * fh, fw, fh, x, y, '', s)
    if st == 'prog' and spots:                                   # 차오르는 끝의 밝은 점 (달리는 머리)
        dd = min(fill_to, start + len(spots) * seg) - start
        draw('n1-charge', bx + ux * dd, by + uy * dd, 0.62 * total, total)


# ----- 대검 기둥: 위에서부터 진행만큼 '찬 타일' (하늘에서 내려온다) + 바닥 표적 -----
def draw_column(cx, floor_y, top_y, t, total):
    import assets
    info = effects.sheet_info('n1-column')
    names = info['beam_frames']
    fw, fh = info['frameSize']
    s = info.get('scale', config.EFFECT_SCALE)
    px = info['pivot'][0]
    st, k = stage(t, total)
    img = assets.image('effects/n1-column.png')
    glow = assets.image('light/glow_n1-column.png')
    ga = effects.GLOW_ALPHA * (0.5 if options.reduce_flash else 1.0)
    x = int(cx) // 2 * 2 - px * s
    y = int(top_y) // 2 * 2
    floor_y = int(floor_y) // 2 * 2
    fill_to = top_y - (top_y - floor_y) * (k ** 0.85) if st == 'prog' else floor_y
    i = 0
    while y > floor_y:
        rows = min(fh, (y - floor_y) // s)
        if rows <= 0:
            break
        if st == 'lock':
            nm = 'calm' if options.reduce_flash else ('lock0' if k < 0.5 else 'lock1')
        elif y - rows * s >= fill_to:
            nm = 'fill0' if (i + int(t * 12)) % 2 == 0 else 'fill1'
        else:
            nm = 'dim'
        f = names.index(nm)
        assets.draw_clip_added(glow, f * fw, fh - rows, fw, rows, x, y - rows * s, '', s, ga)
        assets.draw_clip(img, f * fw, fh - rows, fw, rows, x, y - rows * s, '', s)
        y -= rows * s
        i += 1
    draw('n1-mark', cx, floor_y, t, total, row=2)


# ----- 바닥 띠 (effects.draw_warn 대신): n1-strip 타일을 이어 맞춘다 -----
STRIP_COLORS = ((250, 220, 90), (255, 90, 70), (140, 255, 245))


def strip_row(color):
    return min(range(len(STRIP_COLORS)), key=lambda i: sum((a - b) ** 2 for a, b in zip(STRIP_COLORS[i], color)))


def draw_strip(x0, y, w, color, t, alpha=1.0):
    import assets
    info = effects.sheet_info('n1-strip')
    fw, fh = info['frameSize']
    s = info.get('scale', config.EFFECT_SCALE)
    per = info['frames'] // info.get('variants', 1)
    f = int(t * info['fps']) % per
    row = strip_row(color)
    img = assets.image('effects/n1-strip.png')
    glow = assets.image('light/glow_n1-strip.png')
    left, bottom = f * fw, img.h - (row + 1) * fh
    py = info['pivot'][1]
    x, end = int(x0) // 2 * 2, int(x0 + w) // 2 * 2
    dy = int(y) // 2 * 2 - (fh - py) * s
    ga = effects.GLOW_ALPHA * alpha * (0.5 if options.reduce_flash else 1.0)
    img.opacify(alpha)
    try:
        while x < end:
            cols = min(fw, (end - x) // s)
            if cols <= 0:
                break
            assets.draw_clip_added(glow, left, bottom, cols, fh, x, dy, '', s, ga)
            assets.draw_clip(img, left, bottom, cols, fh, x, dy, '', s)
            x += cols * s
    finally:
        img.opacify(1.0)


# ----- 몸: 단색 깜빡임 대신 노란 테두리 빛 + 짧은 번쩍임 두 번(시작·잠김) + 손·무기에 맺히는 기운 -----
FLASH = 0.05                     # 흰 번쩍임 길이 (시작 때 한 번, 잠김 때 한 번)


def body(enemy, name, n, x, y, t, total):
    """예고 중인 몸 위에 그린다 (본 그림 다음). 테두리 빛은 Enemy.draw가 본 그림 앞에 깐다(outline_alpha)."""
    import sprites
    st, k = stage(t, total)
    if not options.reduce_flash and (t < FLASH or (st == 'lock' and t < total - min(LOCK, total * 0.5) + FLASH)):
        sprites.draw_white(name, n, x, y, enemy.face_dir)
    pt = getattr(enemy, 'warn_point', None)
    if pt is not None:
        p = pt()
        if p is not None:
            draw('n1-charge', p[0], p[1], t, total)


def outline_alpha(t, total):
    """테두리 빛의 세기: 진행할수록 진해지고 숨 쉬듯 깜빡인다, 잠기면 가장 진하다."""
    st, k = stage(t, total)
    if st == 'lock':
        return 1.0
    return min(1.0, 0.45 + 0.5 * k) * pulse(t, 3.0 + 5.0 * k)


# ----- N2 (2026-12-11) 검기 길: 노란 화살 띠 대신 바닥을 따라 달려올 길의 빛 장막 (n2-qi-warn 가로 타일) -----
def draw_run(x0, floor_y, reach, d, t, total):
    """x0에서 d(+1/-1) 쪽으로 reach px. 장막의 높이 = 검기 판정 높이(qi_h). 진행 k만큼 x0 쪽부터 '찬 타일'이 달려 나가고
    나머지는 옅은 타일, 끝에는 머리 타일, 마지막 0.1초는 잠김 타일(번쩍임 줄이기면 calm)."""
    import assets
    info = effects.sheet_info('n2-qi-warn')
    names = info['beam_frames']
    fw, fh = info['frameSize']
    s = info.get('scale', config.EFFECT_SCALE)
    py = info['pivot'][1]
    st, k = stage(t, total)
    img = assets.image('effects/n2-qi-warn.png')
    glow = assets.image('light/glow_n2-qi-warn.png')
    ga = effects.GLOW_ALPHA * (0.5 if options.reduce_flash else 1.0)
    flip = '' if d > 0 else 'h'
    reach = int(reach) // 2 * 2
    fill_to = reach * (k ** 0.8) if st == 'prog' else reach
    dy = int(floor_y) // 2 * 2 - (fh - py) * s
    x0 = int(x0) // 2 * 2
    spots = []
    dist, i = 0, 0
    while dist < reach:
        cols = min(fw, (reach - dist) // s)
        if cols <= 0:
            break
        if st == 'lock':
            nm = 'calm' if options.reduce_flash else ('lock0' if k < 0.5 else 'lock1')
        elif dist + cols * s * 0.5 <= fill_to:
            nm = 'fill0' if (i + int(t * 10)) % 2 == 0 else 'fill1'
        else:
            nm = 'dim'
        x = x0 + dist if d > 0 else x0 - dist - cols * s
        left = names.index(nm) * fw
        spots.append((left, cols, x))
        dist += cols * s
        i += 1
    for left, cols, x in spots:
        assets.draw_clip_added(glow, left, 0, cols, fh, x, dy, flip, s, ga)
    for left, cols, x in spots:
        assets.draw_clip(img, left, 0, cols, fh, x, dy, flip, s)
    if st == 'prog' and spots:                                   # 차오르는 끝의 머리 (달려오는 검기의 앞)
        hx = x0 + int(fill_to) * d
        f = names.index('head')
        x = hx - fw * s if d > 0 else hx
        assets.draw_clip_added(glow, f * fw, 0, fw, fh, x // 2 * 2, dy, flip, s, ga)
        assets.draw_clip(img, f * fw, 0, fw, fh, x // 2 * 2, dy, flip, s)
