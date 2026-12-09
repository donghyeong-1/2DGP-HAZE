"""E1 (2026-12-09) 적 예고·이펙트를 구운 시트로 그리는 도우미 (tools/make_enemy_fx.py가 굽는다). 실행 중 사각형 없음.

보스(E2)도 같은 것을 쓴다:
  draw_bang(x, y, t, big=False)          강한 기술의 머리 위 '!'. (x, y) = 글자 아래 가운데. big은 큰 몸·보스용.
  draw_rush(x0, y, length, direction, t) 돌진 바닥 띠: 몸 앞 끝 x0에서 direction(1/-1) 쪽으로 length px, y = 바닥 윗면.
  spawn_alert(e)                         깨어난 적 머리 위 짧은 표시 (공격 예고가 아니다).
  snap_angle(angle) / draw_segments(...)  감시 눈 레이저처럼 방향이 실행 중에 정해지는 곧은 광선 (128방향 마디를 이어 붙임).
"""
import math

import assets
import config
import effects
import options

SEG_N, SEG_P = 128, 36                 # tools/make_enemy_fx.py의 SEG_N, SEG_P와 같다


def draw_bang(x, y, t, big=False):
    """머리 위 '!' (붉은 몸 <-> 노란 몸이 번갈아 깜빡인다)."""
    effects.draw_loop('warn-bang-big' if big else 'warn-bang', int(x) // 2 * 2, int(y) // 2 * 2, t)


def draw_rush(x0, y, length, direction, t):
    """돌진 바닥 띠: 얇은 띠(흰 심) 위로 화살 무늬가 가는 쪽으로 흐르고, 앞 끝에 화살촉."""
    length = int(length) // 2 * 2
    if length < 8:
        return
    if direction >= 0:
        effects.draw_strip('rush-strip-r', x0, y, length, t)
        tip = x0 + length
    else:
        effects.draw_strip('rush-strip-l', x0 - length, y, length, t)
        tip = x0 - length
    effects.draw_loop('rush-head', int(tip) // 2 * 2, int(y) // 2 * 2, t, flip=direction < 0)


def seg_step(v):
    """v번 방향의 마디 간격 (그림 좌표: 아래가 +y). 굽는 쪽과 같은 식."""
    a = math.tau * v / SEG_N
    return int(round(SEG_P * math.cos(a))), int(round(-SEG_P * math.sin(a)))


def seg_variant(angle):
    """게임 각도(라디안, 위가 +y)에 가장 가까운 마디 방향 번호."""
    return int(round(angle / (math.tau / SEG_N))) % SEG_N


def snap_angle(angle):
    """마디가 틈 없이 이어지는 정확한 방향으로 맞춘 각도 (판정도 이 방향을 쓰면 그림과 어긋나지 않는다)."""
    a, b = seg_step(seg_variant(angle))
    return math.atan2(-b, a)


def draw_segments(sheet, frame, x, y, angle, length):
    """(x, y)에서 angle 방향으로 length px만큼 마디(sheet의 frame 이름)를 이어 붙인다. 빛 층을 먼저 다 깐다."""
    info = effects.sheet_info(sheet)
    v = seg_variant(angle)
    fw, fh = info['frameSize']
    px, py = info['pivot']
    s = info.get('scale', config.EFFECT_SCALE)
    a, b = info['steps'][v]
    step = (a * s, -b * s)
    half = (int(round(a / 2)) * s, -int(round(b / 2)) * s)
    seg = math.hypot(*step)
    n = max(1, int(math.ceil(length / seg)))
    img = assets.image(f'effects/{sheet}.png')
    glow = assets.image(f'light/glow_{sheet}.png')
    left, bottom = info['beam_frames'].index(frame) * fw, img.h - (v + 1) * fh
    x0, y0 = int(x) // 2 * 2, int(y) // 2 * 2
    spots = [(x0 + half[0] + i * step[0] - px * s, y0 + half[1] + i * step[1] - (fh - py) * s) for i in range(n)]
    ga = effects.GLOW_ALPHA * (0.5 if options.reduce_flash else 1.0)
    for sx, sy in spots:
        assets.draw_clip_added(glow, left, bottom, fw, fh, sx, sy, '', s, ga)
    for sx, sy in spots:
        assets.draw_clip(img, left, bottom, fw, fh, sx, sy, '', s)


def spawn_alert(e):
    """전투가 시작돼(방 잠김) 깨어난 적의 머리 위 짧은 표시 (박하색 갈매기표, '!'와 다르다)."""
    effects.spawn('alert-ping', int(e.x) // 2 * 2, int(e.y + e.hb_h + 10) // 2 * 2, duration=0.55)
