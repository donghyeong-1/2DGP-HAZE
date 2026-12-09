"""카메라: 방이 화면보다 클 때 플레이어(와 조준 방향)를 부드럽게 따라간다. pico2d와 무관한 순수 로직.

카메라 위치(x, y)는 화면 왼쪽 아래가 가리키는 세계 좌표다. 그릴 때는 항상 정수로 반올림해서 쓴다
(docs/pixel_rules.md 3번: 카메라와 모든 위치는 정수 픽셀). 방이 화면보다 작으면 가운데에 놓는다.
"""
import math

import config

x = 0.0
y = 0.0
LEAN = 0.18          # 마우스 쪽으로 카메라가 기우는 정도 (조준 방향을 더 많이 보여 준다)
LEAN_MAX = 220       # 기우는 최대 거리(px)
FOLLOW_SPEED = 9.0   # 따라가는 속도 (클수록 빠르다)
focus = None         # (세계 x, y): 잠깐 화면을 끌어갈 곳 (W-A 11/29 건틀릿 궁극기: 날아가는 적이 벽에 부딪히는 곳). 없으면 None
FOCUS_PULL = 0.6     # 플레이어에서 focus 쪽으로 끌려가는 비율


def _bounds(room):
    max_x = room.width - config.SCREEN_W
    max_y = room.height - config.SCREEN_H
    return ((max_x / 2, max_x / 2) if max_x < 0 else (0.0, float(max_x)),
            (max_y / 2, max_y / 2) if max_y < 0 else (0.0, float(max_y)))


def target_for(player, room):
    """플레이어를 화면 가운데에 두되 마우스 쪽으로 조금 기울이고, 방 가장자리를 넘지 않게 자른다."""
    cx, cy = player.center
    lean_x = max(-LEAN_MAX, min(LEAN_MAX, (player.mouse_x - cx) * LEAN))
    lean_y = max(-LEAN_MAX, min(LEAN_MAX, (player.mouse_y - cy) * LEAN))
    (x0, x1), (y0, y1) = _bounds(room)
    return (max(x0, min(x1, cx + lean_x - config.SCREEN_W / 2)),
            max(y0, min(y1, cy + lean_y - config.SCREEN_H / 2)))


def look_at(room, wx, wy):
    """세계 좌표 (wx, wy)를 화면 가운데에 두는 카메라 위치. 방 가장자리를 넘지 않게 자른다 (보스 등장씬, boss_intro)."""
    (x0, x1), (y0, y1) = _bounds(room)
    return (max(x0, min(x1, wx - config.SCREEN_W / 2)), max(y0, min(y1, wy - config.SCREEN_H / 2)))


def snap(player, room):
    """방에 들어간 직후 카메라를 바로 맞춘다 (부드럽게 날아오지 않는다)."""
    global x, y, focus
    focus = None
    x, y = target_for(player, room)


KEEP_MARGIN = 200     # O4: 화면 안에 들일 상자(말하는 보스)와 화면 가장자리 사이 (오른쪽 아래 무기 HUD 판에 가리지 않을 만큼)
KEEP_PLAYER = 120     # O4: 그때도 플레이어 가운데는 화면 가장자리에서 이만큼 안쪽에 둔다 (플레이어가 먼저)


def _keep_axis(t, lo_box, hi_box, c, size, span):
    """한 축: 카메라 t를 상자 [lo_box, hi_box]가 보이고 플레이어 가운데 c도 보이는 범위로 가장 적게 옮긴다.
    둘 다 담을 수 없으면 플레이어가 보이는 범위 안에서 상자 쪽 끝으로."""
    p_lo, p_hi = c - size + KEEP_PLAYER, c - KEEP_PLAYER
    b_lo, b_hi = hi_box + KEEP_MARGIN - size, lo_box - KEEP_MARGIN
    lo, hi = max(p_lo, b_lo), min(p_hi, b_hi)
    if lo > hi:
        lo, hi = p_lo, p_hi
        t = max(lo, min(hi, (b_lo + b_hi) / 2))
    t = max(lo, min(hi, t))
    return max(span[0], min(span[1], t))


def keep_target(tx, ty, player, room, box):
    """O4: 목표 카메라 위치를 상자 box(x0, y0, x1, y1)가 화면 안에 들도록 고친다 (보스의 한 줄 대사 동안)."""
    cx, cy = player.center
    bx, by = _bounds(room)
    return (_keep_axis(tx, box[0], box[2], cx, config.SCREEN_W, bx),
            _keep_axis(ty, box[1], box[3], cy, config.SCREEN_H, by))


def update(player, room, dt, keep=None):
    """keep(O4): 화면 안에 들일 상자 (보스의 한 줄 대사 동안 말하는 보스, boss_intro.bark_box). 없으면 None."""
    global x, y
    tx, ty = target_for(player, room)
    if focus is not None:
        cx, cy = player.center
        tx, ty = look_at(room, cx + (focus[0] - cx) * FOCUS_PULL, cy + (focus[1] - cy) * FOCUS_PULL)
    if keep is not None:
        tx, ty = keep_target(tx, ty, player, room, keep)
    k = 1.0 - math.exp(-FOLLOW_SPEED * dt)
    x += (tx - x) * k
    y += (ty - y) * k


def offset():
    """그리기 오프셋 (정수). 세계 좌표 + offset = 화면 좌표."""
    return (-int(round(x)), -int(round(y)))


def to_world(screen_x, screen_y):
    return (screen_x + int(round(x)), screen_y + int(round(y)))


def to_screen(world_x, world_y):
    return (world_x - int(round(x)), world_y - int(round(y)))
