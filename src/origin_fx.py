"""N1 (2026-12-11) N-00 공격 연출의 세 겹 (모음 -> 날아감 -> 닿음과 남음) + 궁극기 연출. 시트는 tools/fx_n1_atk.py가 굽는다.

사용자(12/11): "현재 너무 그냥 무기 픽셀만 움직이는 느낌이다. 그리고 최종보스 다운 그런 포스가 없음. 막 검기를 날린다거나,
주인공 처럼 궁극기를 쓴다고 해도 화려함이 없음. 이펙트가 너무 적음."

- 모음: 예고 동안 쓰이는 검이 떨며 달아오른다(n1-blade-glow), N-00 발밑 바닥 빛이 짙어진다(n1-floor-glow).
- 날아감: 나는 검 뒤로 굵은 검기 꼬리(n1-qi 마디). 지나간 마디부터 가늘어지고 찢겨 사라진다(마디마다 지나간 뒤의 시간으로 장을 고른다).
  찌르기는 출발 순간 줄 전체가 한 번 번쩍인다. 부채 베기는 어긋난 겹 검기 셋(n1-fan-qi).
- 닿음과 남음: 바닥 금(n1-crack, 오래 남는다) + 먼지 고리·파편·불티(n1-dust) + 무게만큼의 흔들림·멈춤.
  멈춤은 effects.request_hit_stop(가장 긴 것 하나만: 주인공의 타격 멈춤과 쌓이지 않는다).
- 궁극기(대검·오버로드): 시작에 화면이 멈추고 어두워진다(멈춘 동안은 예고 시간이 흐르지 않는다: 피할 시간이 줄지 않는다).
  대검은 하늘에서 빛 기둥(n1-pillar), 오버로드는 겹 고리(n1-burst-ring)와 재(n1-ash).
번쩍임 줄이기(options.reduce_flash)면 흰 번쩍임(찌르기 줄 번쩍임·화면 반전 대신)은 빼고, 멈춤·어둠은 짧게.
"""
import math

import config
import effects
import game_world
import options

QI_LIFE = (0.05, 0.12, 0.2, 0.3)     # 마디가 지나간 뒤 fresh / mid / old / torn 으로 바뀌는 때 (그 뒤 사라진다)
QI_MIN_SPEED = 900.0                 # 이보다 빨리 날 때만 검기 꼬리 (돌아오는 검·자리 잡는 검에는 없다)
HITSTOP = {'small': 0.0, 'mid': 0.035, 'big': 0.07, 'ult': 0.09}
TRAUMA = {'small': 0.12, 'mid': 0.3, 'big': 0.55, 'ult': 0.9}


# ----- 날아감: 검기 꼬리 -----
class QiPath:
    """검 한 번 날기의 길: 출발점, 방향, 빠르기, 시작 시각(owner.time). 멈춘 뒤에도 꼬리가 다 사라질 때까지 그린다."""
    __slots__ = ('x0', 'y0', 'ang', 'speed', 't0', 'length', 'end_t', 'flash')

    def __init__(self, x0, y0, ang_deg, speed, t0, flash=False):
        self.x0, self.y0, self.ang, self.speed, self.t0 = x0, y0, ang_deg, speed, t0
        self.length = 0.0
        self.end_t = None
        self.flash = flash

    def done(self, now):
        if self.end_t is None:
            return False
        return now - self.end_t > QI_LIFE[-1]


def draw_qi(path, now):
    """path를 now 시각으로 그린다: 마디 d가 지나간 시각 = t0 + d / speed, 나이로 장을 고른다 (새 마디가 검 쪽)."""
    import assets
    import enemy_fx
    info = effects.sheet_info('n1-qi')
    names = info['beam_frames']
    a = math.radians(path.ang)
    v = enemy_fx.seg_variant(a)
    fw, fh = info['frameSize']
    px, py = info['pivot']
    s = info.get('scale', config.EFFECT_SCALE)
    sa, sb = info['steps'][v]
    step = (sa * s, -sb * s)
    seg = math.hypot(*step)
    img = assets.image('effects/n1-qi.png')
    glow = assets.image('light/glow_n1-qi.png')
    ga = effects.GLOW_ALPHA * (0.5 if options.reduce_flash else 1.0)
    bx, by = int(path.x0) // 2 * 2, int(path.y0) // 2 * 2
    spots = []
    n = int(path.length // seg)
    for i in range(n):
        d = (i + 0.5) * seg
        age = now - (path.t0 + d / max(1.0, path.speed))
        if path.flash and now - path.t0 < 0.06 and not options.reduce_flash:
            nm = 'flash'
        elif age < 0 or age >= QI_LIFE[-1]:
            continue
        else:
            nm = 'fresh' if age < QI_LIFE[0] else 'mid' if age < QI_LIFE[1] else 'old' if age < QI_LIFE[2] else 'torn'
        spots.append((bx + int(round((i + 0.5) * step[0])) // 2 * 2 - px * s,
                      by + int(round((i + 0.5) * step[1])) // 2 * 2 - (fh - py) * s, names.index(nm)))
    for x, y, f in spots:
        assets.draw_clip_added(glow, f * fw, glow.h - (v + 1) * fh, fw, fh, x, y, '', s, ga)
    for x, y, f in spots:
        assets.draw_clip(img, f * fw, img.h - (v + 1) * fh, fw, fh, x, y, '', s)


class LineFlash:
    """찌르기 출발 순간: 날아갈 줄 전체가 한 번 번쩍인다 (가는 흰 심, 두 프레임). 번쩍임 줄이기면 만들지 않는다."""

    def __init__(self, x, y, ang_deg, length, life=0.05):
        self.x, self.y, self.ang, self.length, self.life = x, y, ang_deg, length, life
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= self.life:
            game_world.remove_object(self)

    def draw(self):
        import enemy_fx
        enemy_fx.draw_segments('n1-qi', 'flash', self.x, self.y, math.radians(self.ang), self.length)


def line_flash(x, y, ang_deg, length):
    if options.reduce_flash or length < 40:
        return
    game_world.add_object(LineFlash(x, y, ang_deg, length), game_world.LAYER_EFFECT)


# ----- 늦게 내기 -----
class Later:
    def __init__(self, delay, fn):
        self.t, self.fn = delay, fn

    def update(self, dt):
        self.t -= dt
        if self.t <= 0:
            game_world.remove_object(self)
            self.fn()

    def draw(self):
        pass


def later(delay, fn):
    if delay <= 0:
        fn()
    else:
        game_world.add_object(Later(delay, fn), game_world.LAYER_EFFECT)


# ----- 부채 베기: 겹 검기 -----
def fan_layers(cx, cy, flip):
    """어긋난 겹 검기 셋: 바깥 큰 겹(곧바로) -> 안쪽 겹(조금 아래, 0.03초 뒤) -> 바깥 겹(조금 위, 0.07초 뒤)."""
    for delay, dy, v in ((0.0, 0, 0), (0.03, -14, 1), (0.07, 14, 0)):
        later(delay, lambda dy=dy, v=v: effects.spawn('n1-fan-qi', int(cx) // 2 * 2, int(cy + dy) // 2 * 2, flip=flip,
                                                      duration=0.36, variant=v))


# ----- 닿음과 남음 -----
def impact(x, floor_y, weight='mid', crack=True):
    """바닥에 닿은 자리: 금(오래 남는다) + 먼지 고리·파편·불티 + 흔들림·멈춤 (무게만큼). weight: small / mid / big / ult."""
    big = weight in ('big', 'ult')
    x, y = int(x) // 2 * 2, int(floor_y) // 2 * 2
    if crack:
        effects.spawn('n1-crack', x, y, duration=1.6, variant=1 if big else 0)
    effects.spawn('n1-dust', x, y, duration=0.6, variant=1 if big else 0)
    effects.add_trauma(TRAUMA[weight])
    stop = HITSTOP[weight] * (0.6 if options.reduce_flash else 1.0)
    if stop > 0:
        effects.request_hit_stop(stop)


# ----- 모음: 검이 떨며 달아오른다 -----
def blade_gather(blade, k, now):
    """k(0~1) = 예고 진행. 검 둘레 진홍 빛 (반복 시트), k가 클수록 자주 보인다(숨). 떨림은 Blade.draw가 자리를 흔든다."""
    if k <= 0.05:
        return
    if k < 0.5 and int(now * 20) % 3 == 0:
        return
    effects.draw_loop('n1-blade-glow', int(blade.x) // 2 * 2, int(blade.y) // 2 * 2, now + blade.i * 0.07)


def tremble(k, now, i):
    """예고 막바지의 검 떨림 (2px 칸)."""
    if k < 0.45:
        return 0, 0
    amp = 2 if k < 0.8 else 4
    j = int(now * 40 + i * 3)
    return (amp if j % 2 else -amp) // 2 * 2, (2 if (j // 2) % 2 else 0)


# ----- 발밑 빛 (평소 존재감 + 모을 때 짙게) -----
def floor_glow(owner, floor_y, boost=0.0):
    import options as _o
    v = max(0, min(2, owner.phase - 1 + (1 if boost > 0.5 else 0)))
    effects.draw_loop('n1-floor-glow', int(owner.x) // 2 * 2, int(floor_y) // 2 * 2, owner.time, variant=v)
    if boost > 0.3 and not _o.reduce_flash:
        effects.draw_loop_added('n1-floor-glow', int(owner.x) // 2 * 2, int(floor_y) // 2 * 2, owner.time * 1.7, alpha=0.5 * boost)


# ----- 궁극기 -----
def ult_start(cx, cy, freeze=0.45, dim_life=1.2):
    """멈춤 + 어두워짐(타일 층에 그려 보스·주인공·이펙트는 밝게 남는다, weapon.ExecDim을 그대로 쓴다) + 흔들림.
    멈춘 동안 세계 시간이 흐르지 않으므로 예고 시간(피할 시간)은 그대로다."""
    import weapon
    game_world.add_object(weapon.ExecDim(color=(30, 0, 10), strength=0.62 if not options.reduce_flash else 0.45,
                                         life=dim_life + freeze, instant=True), game_world.LAYER_TILES)
    effects.request_hit_stop(freeze * (0.6 if options.reduce_flash else 1.0))
    effects.add_trauma(0.35)


class PillarBeam:
    """대검이 떨어질 때 하늘에서 바닥까지 내리는 진홍 빛 기둥 (n1-pillar 세로 타일): 열림 -> 가득(번갈아) -> 옅어짐."""
    LIFE = 0.55

    def __init__(self, x, floor_y, top_y):
        self.x, self.floor, self.top = x, floor_y, top_y
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= self.LIFE:
            game_world.remove_object(self)

    def draw(self):
        import assets
        info = effects.sheet_info('n1-pillar')
        names = info['beam_frames']
        fw, fh = info['frameSize']
        s = info.get('scale', config.EFFECT_SCALE)
        k = self.t / self.LIFE
        nm = 'open' if k < 0.1 else ('full0' if int(self.t * 30) % 2 == 0 else 'full1') if k < 0.6 else 'fade'
        if options.reduce_flash and nm.startswith('full'):
            nm = 'full0'
        f = names.index(nm)
        img = assets.image('effects/n1-pillar.png')
        glow = assets.image('light/glow_n1-pillar.png')
        ga = effects.GLOW_ALPHA * (0.5 if options.reduce_flash else 1.0) * (1.0 if k < 0.6 else (1 - k) / 0.4)
        x = int(self.x) // 2 * 2 - info['pivot'][0] * s
        y = int(self.floor) // 2 * 2
        top = int(self.top) // 2 * 2
        while y < top:
            rows = min(fh, (top - y) // s)
            if rows <= 0:
                break
            assets.draw_clip_added(glow, f * fw, 0, fw, rows, x, y, '', s, ga)
            assets.draw_clip(img, f * fw, 0, fw, rows, x, y, '', s)
            y += rows * s


def great_pillar(x, floor_y, room_h):
    game_world.add_object(PillarBeam(x, floor_y, min(room_h, floor_y + 1400)), game_world.LAYER_EFFECT)


def burst_rings(cx, cy):
    """오버로드 겹 고리 셋 (0 / 0.08 / 0.17초) + 재가 흩날린다."""
    for d in (0.0, 0.08, 0.17):
        later(d, lambda: effects.spawn('n1-burst-ring', int(cx) // 2 * 2, int(cy) // 2 * 2, duration=0.5))
    game_world.add_object(Ash(cx, cy), game_world.LAYER_EFFECT)


class Ash:
    """오버로드 뒤 재·꺼져 가는 불티가 넓게 내려앉는다 (n1-ash 반복 시트를 여러 자리에, 1.8초)."""
    LIFE = 1.8
    SPOTS = ((-260, 120), (-120, 220), (40, 160), (200, 240), (320, 100), (-340, -20), (120, 20), (-40, 300))

    def __init__(self, cx, cy):
        self.cx, self.cy = cx, cy
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= self.LIFE:
            game_world.remove_object(self)

    def draw(self):
        n = len(self.SPOTS) if self.t < self.LIFE * 0.6 else len(self.SPOTS) // 2
        for i, (dx, dy) in enumerate(self.SPOTS[:n]):
            effects.draw_loop('n1-ash', int(self.cx + dx) // 2 * 2, int(self.cy + dy - self.t * 40) // 2 * 2, self.t + i * 0.3)
