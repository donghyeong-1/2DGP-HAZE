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
    """머리 위 '!' (N1: 예고 노랑 한 띠, 흰 끝 -> 노랑 -> 호박, 흰 반짝임이 위에서 아래로 흐른다. tools/fx_n1.py)."""
    effects.draw_loop('n1-bang-big' if big else 'n1-bang', int(x) // 2 * 2, int(y) // 2 * 2, t)


def draw_rush(x0, y, length, direction, t):
    """돌진 바닥 띠: 얇은 띠(흰 심) 위로 화살 무늬가 가는 쪽으로 흐르고, 앞 끝에 화살촉 (N1: 예고 노랑 띠로 다시 구움)."""
    length = int(length) // 2 * 2
    if length < 8:
        return
    if direction >= 0:
        effects.draw_strip('n1-rush-r', x0, y, length, t)
        tip = x0 + length
    else:
        effects.draw_strip('n1-rush-l', x0 - length, y, length, t)
        tip = x0 - length
    effects.draw_loop('n1-rush-head', int(tip) // 2 * 2, int(y) // 2 * 2, t, flip=direction < 0)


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


# ----- E3 (2026-12-10) 무거운 기술·폭발의 블러와 보스 전용 땅 강타 -----
def heavy_blur(x, y, color, strength=0.5, life=0.22, reach=280):
    """무거운 일격의 짧은 블러: 빛 띠가 양옆으로 번졌다 모이고(BlurSmear, 곧은 흰 속도선 없이) 화면이 한 번 볼록하게 휜다(postfx.pulse).
    번쩍임 줄이기를 켜면 둘 다 하지 않는다."""
    if options.reduce_flash:
        return
    import camera
    import game_world
    import postfx
    game_world.add_object(effects.BlurSmear(x, y, color, None, life=life, reach=reach, lines=False), game_world.LAYER_EFFECT)
    postfx.pulse(*camera.to_screen(x, y), strength=strength, life=0.32)


def boss_slam(sheet, x, floor_y, power=1.6, color=(255, 200, 140), flip=False, duration=None, blur=0.5):
    """보스가 땅을 친다 (effects.ground_slam 대신): 그 보스의 재질로 구운 시트 한 장 + 흔들림(ground_slam과 같은 값) + 바닥 빛 번짐
    + 맵 번쩍임 + 짧은 블러. 일반 quake-blast(가시 별)·dust-land는 쓰지 않는다 (보스마다 재질이 다르게, E3)."""
    import light
    effects.add_trauma(config.SHAKE_SLAM * power)
    effects.spawn(sheet, int(x) // 2 * 2, floor_y, flip=flip, duration=duration or effects.sheet_info(sheet).get('duration', 0.6))
    effects.spawn_bloom(x, floor_y + 20, color, big=power >= 1.2, life=0.22, strength=0.7)
    light.on_slam(x, floor_y, power, color)
    if blur:
        heavy_blur(x, floor_y + 60, color, strength=blur)


def blast_fx(sheet, x, y, floor_y=None, color=(255, 150, 60)):
    """터지는 적의 폭발 (E3): 오므라듦·흰 덩어리·찢긴 불덩이·검은 연기가 구워진 시트 + 바닥 그을음(몸 가운데가 바닥 가까이일 때만)
    + 흰 빛 번짐 + 짧은 블러 + 짧은 흔들림. 맵 번쩍임은 light.SHEET_FLASH가 시트 이름으로 건다."""
    effects.spawn(sheet, int(x) // 2 * 2, int(y) // 2 * 2, duration=effects.sheet_info(sheet).get('duration', 1.0))
    if floor_y is not None and 0 <= y - floor_y <= BLAST_SCORCH_REACH:
        effects.spawn('blast-scorch', int(x) // 2 * 2, int(floor_y), duration=effects.sheet_info('blast-scorch').get('duration', 1.5))
    effects.spawn_bloom(x, y, (255, 255, 255), big=True, life=0.16, strength=0.8)
    effects.add_trauma(0.45)
    heavy_blur(x, y, color, strength=0.45, life=0.18, reach=220)


BLAST_SCORCH_REACH = 140      # 몸 가운데가 바닥에서 이만큼(px) 안일 때만 그을음을 남긴다 (떠 있는 적이 허공을 그을리지 않게)
