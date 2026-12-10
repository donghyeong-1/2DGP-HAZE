"""B1 (2026-12-11) 원형의 검 전용 연출: 구운 b1-* 시트(tools/fx_b1_blades.py)를 기술의 자리·방향·시각에 맞춰 띄운다.

사용자 (12/11) "이펙트도 좀더 있어야할듯 보스의 원형의검이랑 일반 원형의검". 칸마다 세 겹:
  1. 모임·출발  b1-flow (손 쪽 번쩍 + 조준 쪽으로 흐르는 기운)
  2. 지나간 자리 b1-slash·b1-lance·b1-pierce (두께 있는 진홍 베기 자국), b1-fan (3타 어긋난 세 겹)
  3. 닿음·남는 것 b1-hit (베인 줄 + 결정 파편), b1-stick (바닥·벽에 금이 가고 붉게 식는다)
판정·피해는 무기(blades.py)가 정한다. 여기는 그림만 띄운다. 실행 중 사각형·선으로 그리지 않는다 (시트와 빛 그림만).
보스 N-00의 시트(origin-*·n1-*)는 쓰지 않는다.
"""
import math

import config
import effects
import game_world
import options

SLASH_LEN = {'b1-slash': 300, 'b1-lance': 460, 'b1-pierce': 560, 'b1-shot': 540}    # 시트 자국 길이 (화면 px)
FLASHY = ('b1-burst', 'b1-storm', 'b1-ult-swell', 'b1-ult-beam', 'b1-ult-great')    # 번쩍임 줄이기면 흰 첫 장면을 건너뛴다
FLASH_SKIP = 0.12


SHEETS = ('b1-slash', 'b1-lance', 'b1-pierce', 'b1-fan', 'b1-burst', 'b1-storm', 'b1-hit', 'b1-stick', 'b1-flow',
          'b1-ult-swell', 'b1-ult-beam', 'b1-ult-crack', 'b1-ult-ray', 'b1-ult-mark', 'b1-ult-great', 'b1-shot')
# B1-fix: 원형의 검 기술이 함께 띄우는 공통 시트 (처음 쓸 때 빛 시트를 읽느라 궁극기 첫 시전이 90ms 끊겼다, shots/review/B1_frame_time.json)
SHARED = ('origin-phase', 'blades-launch', 'blades-smear', 'blades-wake', 'blades-ghost', 'blades-shard', 'hit-enhanced', 'hit-enhanced2',
          'hit-enhanced3', 'impact-rays-big', 'cut-mark-big', 'haze-blast', 'flare', 'quake-blast', 'fin-burst', 'shock-ring-m', 'surge')
_warm = [False]


def warm():
    """b1 시트의 빛 시트(assets/light, assets.preload가 읽지 않는다)와 떠 있는 검 빛 그림을 미리 읽는다 (처음 쓰는 프레임이 끊기지 않게).
    창(렌더러)이 없으면(창 없는 시험·봇) 읽지 않는다. 한 번만."""
    import pico2d.pico2d as p2
    if _warm[0] or getattr(p2, 'renderer', None) is None:
        return
    _warm[0] = True
    import assets
    import sprites
    for name in SHEETS + SHARED:
        effects.sheet_info(name)
        assets.image(f'effects/{name}.png')
        g = effects.glow_of(name)
        if g is not None:
            assets.image(g)
    for path in ('light/bloom_128.png', 'light/dot_48.png', 'sprites/unified/b1_greatblade_1.png'):
        assets.image(path)
    for name in [f'blades_blade_{v:02d}' for v in range(16)] + ['blades_blade_stuck', 'b1_greatblade']:   # 검은 테두리 판 (처음 그릴 때 만든다)
        try:
            black, rim = (0, sprites.OWN_RIM) if name in sprites.OWN_OUTLINE else (sprites.OUTLINE_WIDTH, sprites.RIM_WIDTH)
            assets.outline_image(sprites.path(name, 1), black, sprites.OUTLINE_COLOR, rim, sprites.RIM_COLOR)
        except Exception:                                           # 테두리 미리 읽기는 덤이다: 못 해도 게임은 그대로
            pass


def v16(angle):
    return int(round(angle / 22.5)) % 16


def deg(dx, dy):
    return math.degrees(math.atan2(dy, dx))


class Later:
    """t초 뒤에 할 일 한 번 (이펙트 층: 방을 옮기면 같이 지워진다)."""

    def __init__(self, t, action):
        self.t, self.action = t, action

    def update(self, dt):
        self.t -= dt
        if self.t <= 0:
            game_world.remove_object(self)
            self.action()

    def draw(self):
        pass


def later(t, action):
    if t <= 0:
        action()
    else:
        game_world.add_object(Later(t, action), game_world.LAYER_EFFECT)


def sheet(name, x, y, variant=0, flip=False):
    fx = effects.SheetEffect(name, int(x) // 2 * 2, int(y) // 2 * 2, flip, 0.3, variant)
    if options.reduce_flash and name in FLASHY:
        fx.time = fx.duration * FLASH_SKIP
    game_world.add_object(fx, game_world.LAYER_EFFECT)
    return fx


def flow(x, y, angle):
    """출발: 손 쪽 번쩍 + 조준 쪽으로 흐르는 기운."""
    sheet('b1-flow', x, y, v16(angle))


def slash(x0, y0, x1, y1, name='b1-slash', delay=0.0):
    """(x0, y0) -> (x1, y1)로 지나간 두께 있는 베기 자국. 시트 길이보다 짧으면 끝(x1, y1) 쪽에 맞춘다."""
    ang = deg(x1 - x0, y1 - y0)
    d = math.hypot(x1 - x0, y1 - y0)
    L = SLASH_LEN[name]
    if d < 1:
        return
    ux, uy = (x1 - x0) / d, (y1 - y0) / d
    if d >= L:
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    else:
        mx, my = x1 - ux * L / 2, y1 - uy * L / 2
    later(delay, lambda: sheet(name, mx, my, v16(ang)))


def fan(cx, cy, ax, ay, delay=0.0):
    """3타: 어긋난 세 겹 부채 (오른쪽 반구 9방향, 왼쪽을 겨누면 좌우를 뒤집는다)."""
    ang = deg(ax, ay)
    flip = ax < 0
    if flip:
        ang = 180.0 - ang
        ang = (ang + 180.0) % 360.0 - 180.0
    v = max(0, min(8, int(round((ang + 90.0) / 22.5))))
    later(delay, lambda: sheet('b1-fan', cx, cy, v, flip))


def hit(ex, ey, angle):
    """원형의 검 타격: 베인 줄 + 결정 파편."""
    sheet('b1-hit', ex, ey, v16(angle))


def stick(x, y, normal=0):
    """검이 꽂힌 자리 (normal 0 바닥, 1 오른벽, 2 왼벽, 3 천장): 금이 가고 붉게 식는다."""
    sheet('b1-stick', x, y, normal)


def air_shot(weapon, cx, cy, ax, ay, length, lanes, delays):
    """공중 평타 '검 쏘기' (B1-fix): 손 쪽 출발 + 판정 띠 폭에 나란한 줄기 여섯(lanes = 조준선에서 옆으로 비킨 px, delays = 늦춤).
    보이는 줄기들이 덮는 곳이 맞는 곳이다. 가운데 줄기 끝이 벽·바닥에 닿으면 꽂힌 자리."""
    ang = deg(ax, ay)
    nx, ny = -ay, ax
    flow(cx + ax * 30, cy + ay * 30, ang)
    for off, dl in zip(lanes, delays):
        x0, y0 = cx + nx * off, cy + ny * off
        slash(x0, y0, x0 + ax * length, y0 + ay * length, 'b1-shot', delay=0.04 + dl)
    wall = _first_solid(weapon, cx, cy, ax, ay, length)
    if wall is not None:
        x, y, normal = wall
        later(0.12, lambda: stick(x, y, normal))


def _first_solid(weapon, cx, cy, ax, ay, length):
    """조준선 위 처음 닿는 벽·바닥 칸의 겉면 (x, y, 법선 번호). 없으면 None."""
    room = getattr(weapon.owner, 'room', None)
    if room is None:
        return None
    import room as room_module
    step = config.TILE / 4
    n = int(length / step)
    px, py = cx, cy
    for i in range(1, n + 1):
        x, y = cx + ax * step * i, cy + ay * step * i
        if room.tile_at_world(x, y) == room_module.SOLID:
            if room.tile_at_world(px, y) != room_module.SOLID:          # 옆에서 들어왔다: 벽
                return (int(px), int(y), 1 if ax > 0 else 2)
            return (int(x), int(py if ay < 0 else py), 0 if ay < 0 else 3)
        px, py = x, y
    return None


def aura_glow(blade, color, k):
    """떠 있는 검에 맺힌 단계 색 기운 (빛 층 그림 bloom, 검 뒤에 더하기)."""
    import assets
    g = assets.image('light/bloom_128.png')
    g.opacify(k)
    x, y = int(blade.x) // 2 * 2, int(blade.y) // 2 * 2
    assets.draw_image_added(g, x, y - g.h // 2, color=color, times=1)
    g.opacify(1.0)


def tip_glow(blade, color, k):
    """칼끝의 옅은 잔광 (빛 층 그림 dot_48). 떠 있는 동안 늘 (강화 단계면 그 색)."""
    import assets
    g = assets.image('light/dot_48.png')
    g.opacify(k)
    x, y = blade.tip()
    x, y = int(x) // 2 * 2, int(y) // 2 * 2
    assets.draw_image_added(g, x, y - g.h // 2, color=color, times=1)
    g.opacify(1.0)
