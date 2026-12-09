"""투사체. 지금은 고철 투척병이 던지는 고철 조각 하나뿐이다.

실행 중 회전하지 않으므로(docs/pixel_rules.md 규칙 5) 가로로만 날고, 왼쪽은 좌우 반전으로 그린다.
"""
import assets
import config
import effects
import game_world
import room as room_module


def overlap(a, b):
    """두 사각형 (left, bottom, right, top)이 겹치는가."""
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Scrap:
    def __init__(self, x, y, direction, speed, damage, room, player):
        self.x, self.y = x, y            # 투사체 중심
        self.dir = direction
        self.speed = speed
        self.damage = damage
        self.room = room
        self.player = player

    def rect(self):
        w, h = config.PROJECTILE_HB
        return (self.x - w / 2, self.y - h / 2, self.x + w / 2, self.y + h / 2)

    def update(self, dt):
        self.x += self.dir * self.speed * dt
        if self.room.tile_at_world(self.x, self.y) == room_module.SOLID or not (0 <= self.x <= self.room.width):
            game_world.remove_object(self)
            return
        p = self.player
        # 대시 무적 중에는 그대로 통과한다 (맞지 않고 사라지지도 않는다)
        if p.hit_test(self.rect(), self):
            p.take_hit(self.damage, source=self)
            game_world.remove_object(self)

    def draw(self):
        """E1: 도는 고철 조각 + 짧은 불티 꼬리 (구운 32방향 시트 scrap-spin)."""
        self.t = getattr(self, 't', 0.0) + 1 / 60
        effects.draw_loop('scrap-spin', int(self.x), int(self.y), self.t, variant=0 if self.dir > 0 else 16)


class Shockwave:
    """보스의 바닥 충격파. 바닥을 따라 퍼져 가고 점프나 대시로 피한다. 맞으면 게이지가 크게 내려간다(기획 3.2)."""

    def __init__(self, x, y, direction, speed, damage, gauge_delta, room, player, life=1.5, owner=None, sheet='shockwave',
                 ledge_stop=False):
        self.x, self.y = x, y              # y는 바닥 윗면
        self.owner = owner                 # 쏜 적(크래셔·간수·문지기). 사망 원인 이름에 쓴다 (U1, killers.describe)
        self.sheet = sheet                 # 그림: 불길(shockwave) / 게이지를 깎는 보라 물결(shockwave-drain, 크래셔, E2)
        self.ledge_stop = ledge_stop       # 바닥이 끝나면 사라진다 (발판 위에서 낸 충격파가 허공을 달리지 않게, E2)
        self.dir = direction
        self.speed = speed
        self.damage = damage
        self.gauge_delta = gauge_delta
        self.room = room
        self.player = player
        self.life = life
        self.time = 0.0

    def rect(self):
        return (self.x - 36, self.y, self.x + 36, self.y + 56)

    def update(self, dt):
        self.x += self.dir * self.speed * dt
        self.life -= dt
        self.time += dt
        off_floor = self.ledge_stop and self.room.tile_at_world(self.x, self.y - 4) not in (room_module.SOLID, room_module.ONEWAY)
        if self.life <= 0 or off_floor or self.room.tile_at_world(self.x + self.dir * 36, self.y + 20) == room_module.SOLID:
            game_world.remove_object(self)
            return
        p = self.player
        if p.hit_test(self.rect(), self):
            p.take_hit(self.damage, gauge_delta=self.gauge_delta, source=self)
            game_world.remove_object(self)

    def draw(self):
        effects.draw_loop(self.sheet, self.x, self.y, self.time, flip=self.dir < 0)   # 바닥을 달리는 물결


LOB_TIME = 0.85          # 포물선 고철이 플레이어 자리에 닿기까지 걸리는 시간(초)
LOB_GRAVITY = 1800.0     # 포물선 고철에 걸리는 중력(px/s^2). 게임 중력보다 약해 높이 떠서 날아간다


class Lob:
    """고철 투척병이 높이 던지는 고철. 포물선으로 날아가 낮은 엄폐물을 넘어온다. 바닥이나 벽에 닿으면 사라진다."""

    def __init__(self, x, y, vx, vy, damage, room, player, sheet='scrap-spin'):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.damage = damage
        self.room = room
        self.player = player
        self.life = 3.0
        self.sheet = sheet           # E2-fx: 크래셔는 더 크고 달군 고철(scrap-toss), 투척병은 그대로 scrap-spin

    def rect(self):
        w, h = config.PROJECTILE_HB
        return (self.x - w / 2, self.y - h / 2, self.x + w / 2, self.y + h / 2)

    def update(self, dt):
        self.vy -= LOB_GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        if (self.life <= 0 or self.room.tile_at_world(self.x, self.y) == room_module.SOLID
                or not (0 <= self.x <= self.room.width) or self.y < 0):
            if self.sheet == 'scrap-toss':                 # E3: 크래셔가 던진 달군 고철은 부서지며 불티가 튄다 (투척병 것은 그대로)
                effects.spawn('scrap-impact', int(self.x) // 2 * 2, int(self.y) // 2 * 2, duration=0.4)
            else:
                effects.spawn('puff', self.x, self.y, duration=0.3)
            game_world.remove_object(self)
            return
        p = self.player
        if p.hit_test(self.rect(), self):
            p.take_hit(self.damage, source=self)
            game_world.remove_object(self)

    def draw(self):
        """E1: 날아가는 방향으로 도는 고철 (scrap-spin)."""
        self.t = getattr(self, 't', 0.0) + 1 / 60
        effects.draw_loop(self.sheet, int(self.x), int(self.y), self.t, variant=effects.dir_variant(self.vx, self.vy))


def floor_below(room, x, y):
    """(x, y)에서 아래로 내려가며 처음 만나는 바닥(벽·발판) 윗면의 y. 없으면 None."""
    row = room.row_of(y)
    col = room.col_of(x)
    for r in range(max(row, 0), room.nrows):
        if room.tile_at(col, r) in (room_module.SOLID, room_module.ONEWAY):
            return room.tile_top(r)
    return None


class Debris:
    """보스가 발을 구르면 천장에서 떨어지는 고철 더미. 떨어질 자리 바닥에 먼저 붉은 표시가 깜빡이고(예고), 그다음 떨어진다."""
    WARN = 0.75          # 표시가 깜빡이는 시간(초)
    WARN_COLOR = config.FALL_WARN_COLOR      # 낙하 예고 노랑 (색 언어)
    FALL_FROM = 760      # 바닥 위 이 높이에서 떨어지기 시작한다(px)
    FALL_SPEED = 1500.0

    def __init__(self, x, floor_y, delay, damage, gauge_delta, room, player):
        self.x, self.floor_y = x, floor_y
        self.wait = delay
        self.warn = self.WARN
        self.y = floor_y + self.FALL_FROM
        self.falling = False
        self.damage, self.gauge_delta = damage, gauge_delta
        self.room, self.player = room, player
        self.time = 0.0

    def rect(self):
        return (self.x - 30, self.y, self.x + 30, self.y + 50)

    def update(self, dt):
        self.time += dt
        if self.wait > 0:
            self.wait -= dt
            return
        if self.warn > 0:
            self.warn -= dt
            return
        if not self.falling:
            self.falling = True
        self.y -= self.FALL_SPEED * dt
        p = self.player
        if p.hit_test(self.rect(), self):
            p.take_hit(self.damage, gauge_delta=self.gauge_delta, source=self)
            self._land()
            return
        if self.y <= self.floor_y:
            self._land()

    def _land(self):
        effects.spawn('rubble-impact', int(self.x) // 2 * 2, int(self.floor_y), duration=0.6)    # E3: 쇳덩이가 부서진다 (예전 연기 한 장)
        effects.add_trauma(0.15)
        game_world.remove_object(self)

    def draw(self):
        if self.wait > 0:
            return
        if not self.falling:                                # 떨어질 자리 표시 (E2: 구운 시트, 실행 중 사각형 없음)
            # 바닥에 노란 낙하 표시가 조여 들고, 천장에서 가루가 흘러내린다 (어디로 떨어지는지 위아래 두 곳에서 읽힌다)
            t = self.WARN - self.warn
            effects.draw_loop('rubble-mark', int(self.x) // 2 * 2, int(self.floor_y), t)
            effects.draw_loop('dust-fall', int(self.x) // 2 * 2, int(self.floor_y + self.FALL_FROM), t)
            return
        img = assets.image('sprites/unified/proj_scrap.png')
        for ox, oy in ((-14, 0), (12, 16), (0, 30)):        # 고철 세 조각이 뭉쳐 떨어진다
            assets.draw_image(img, self.x + ox, self.y + oy, '')


class SteamVent:
    """보스의 헤이즈 증기 분출. 바닥에 청록 표시가 먼저 깜빡이고(예고), 그다음 증기 기둥이 솟는다.
    닿으면 게이지가 오른다(한 번만, HP 피해 없음). 대시 무적 중에는 닿지 않는다."""
    WARN = 0.6           # 표시가 깜빡이는 시간(초)
    ERUPT = 0.8          # 기둥이 솟아 있는 시간(초)
    W, H = 70, 260       # 기둥 크기(px)

    def __init__(self, x, floor_y, delay, gauge_delta, room, player):
        self.x, self.floor_y = x, floor_y
        self.wait = delay
        self.warn = self.WARN
        self.left = self.ERUPT
        self.erupting = False
        self.used = False
        self.gauge_delta = gauge_delta
        self.room, self.player = room, player
        self.time = 0.0
        self.tick, self.puffs = 0.0, 0

    def rect(self):
        return (self.x - self.W / 2, self.floor_y, self.x + self.W / 2, self.floor_y + self.H)

    def update(self, dt):
        self.time += dt
        if self.wait > 0:
            self.wait -= dt
            return
        if self.warn > 0:
            self.warn -= dt
            return
        if not self.erupting:
            self.erupting = True
            effects.spawn('puff', self.x, self.floor_y + 20, duration=0.35)    # 작은 분출 (큰 폭발은 플레이어를 가린다)
            assets.play_sound('enhance')
        self.left -= dt
        self.tick -= dt
        if self.tick <= 0 and self.left > 0.25:              # 청록 증기 기둥을 이어 붙인다 (구운 시트, 공장 분출구와 같은 방식)
            self.tick = 0.2
            effects.spawn('steam-jet-haze', self.x, self.floor_y + 6, duration=0.46, variant=self.puffs % 2)
            self.puffs += 1
        p = self.player
        if (not self.used and p.hit_test(self.rect(), self)):
            self.used = True
            p.gauge.add(self.gauge_delta, 'steam')
        if self.left <= 0:
            game_world.remove_object(self)

    def draw(self):
        if self.wait > 0:
            return
        x, y = int(self.x), int(self.floor_y)
        n = 3 if self.erupting or self.warn < self.WARN / 3 else 2                     # 용광로 배기구 (Codex T43): 빨간 예고 -> 분출
        assets.draw_image(assets.image(f'props/boss/furnace_vent_{n}.png'), x, y)
        if not self.erupting:                                # 솟을 자리 표시: 점점 빨리 깜빡인다 (고철의 노란 표시와 구분되는 청록)
            rate = 8 if self.warn > self.WARN / 2 else 16
            if int(self.time * rate) % 2 == 0:               # E2: 솟을 높이를 보여 주던 실행 중 가는 줄은 뺐다 (배기구 그림과 바닥 띠로 충분)
                effects.draw_warn(x - 40, y, 80, (140, 255, 245))
            return                                           # 솟는 기둥은 구운 시트(steam-jet-haze)가 그린다 (update에서 이어 띄운다)


# ----- 최종 보스 아크의 패턴 (src/ark.py). 그림은 모두 코드로 그린 정수 좌표 사각형 -----
def _gauge_delta(net):
    """'맞았을 때 최종 게이지 변화'(net)를 take_hit의 gauge_delta로: 피격 기본 손실(LOSS_DAMAGED)을 빼 준다."""
    return net - config.LOSS_DAMAGED


class HazeBullet:
    """헤이즈 탄막의 탄환 한 발. 맞으면 게이지가 오른다(최종 +5%). 벽에 닿으면 사라진다."""
    R = 12               # 판정 반지름(px). E2: 7 -> 12 (탄이 화면에서 점처럼 작았다, 그림 orb-ark와 맞춘다)

    def __init__(self, x, y, dx, dy, room, player):
        n = max((dx * dx + dy * dy) ** 0.5, 1e-6)
        self.x, self.y = x, y
        self.vx, self.vy = dx / n * config.ARK_BULLET_SPEED, dy / n * config.ARK_BULLET_SPEED
        self.room, self.player = room, player
        self.life = 2.5
        self.time = 0.0

    def rect(self):
        return (self.x - self.R, self.y - self.R, self.x + self.R, self.y + self.R)

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        self.time += dt
        if self.life <= 0 or self.room.tile_at_world(self.x, self.y) == room_module.SOLID:
            game_world.remove_object(self)
            return
        p = self.player
        if p.hit_test(self.rect(), self):
            p.take_hit(config.ARK_BULLET_DAMAGE, gauge_delta=_gauge_delta(config.ARK_BULLET_NET), source=self)
            game_world.remove_object(self)

    def draw(self):
        v = effects.dir_variant(self.vx, self.vy)                 # 나는 방향으로 꼬리가 끌리는 큰 탄 (E2, 구운 32방향 시트)
        effects.draw_loop('orb-ark', int(self.x) // 2 * 2, int(self.y) // 2 * 2, self.time, variant=v)


WAVE_COLORS = {'absorb': ((120, 80, 210), (200, 170, 255)),       # 흡수: 어두운 보라 (게이지를 빨아들인다)
               'overcharge': ((90, 235, 220), (255, 250, 200))}   # 과충전: 밝은 청록·흰빛 (게이지를 밀어 넣는다)


class GaugeWave:
    """아크의 게이지 파동. 바닥을 따라 움직이는 낮은 벽이라 점프·대시로 피한다.
    absorb(흡수)는 맞으면 최종 -25%, overcharge(과충전)는 +25%. stop_x에 닿으면(흡수는 아크 자리) 사라진다."""

    def __init__(self, x, y, direction, speed, kind, room, player, stop_x=None, life=3.0):
        self.x, self.y = x, y              # y는 바닥 윗면
        self.dir = direction
        self.speed = speed
        self.kind = kind
        self.room, self.player = room, player
        self.stop_x = stop_x
        self.life = life
        self.time = 0.0

    def rect(self):
        return (self.x - 26, self.y, self.x + 26, self.y + config.ARK_WAVE_H)

    def update(self, dt):
        self.x += self.dir * self.speed * dt
        self.life -= dt
        self.time += dt
        reached = self.stop_x is not None and (self.x - self.stop_x) * self.dir >= 0
        if self.life <= 0 or reached or self.room.tile_at_world(self.x + self.dir * 26, self.y + 20) == room_module.SOLID:
            game_world.remove_object(self)
            return
        p = self.player
        if p.hit_test(self.rect(), self):
            net = config.ARK_ABSORB_NET if self.kind == 'absorb' else config.ARK_OVERCHARGE_NET
            p.take_hit(config.ARK_WAVE_DAMAGE, gauge_delta=_gauge_delta(net), source=self)
            game_world.remove_object(self)

    def draw(self):
        # 바닥을 달리는 벽 (구운 반복 시트, E2). 흡수 = 보라, 안으로 빨려 드는 꺾쇠 / 과충전 = 노란 흰빛, 밖으로 터지는 가시
        effects.draw_loop('wave-' + self.kind + '-2', int(self.x) // 2 * 2, int(self.y), self.time, flip=self.dir < 0)


class PollutionField:
    """아크의 오염 장판. 바닥에 깔리고, 위에 서 있으면 초당 +5% 게이지가 오른다(피해 없음). 시간이 지나면 걷힌다."""

    def __init__(self, x, floor_y, width, duration, room, player):
        self.x, self.floor_y = x, floor_y
        self.w = width
        self.left = self.total = duration
        self.room, self.player = room, player
        self.acc = 0.0                        # 1%씩 모아서 올린다 (게이지 변화 횟수를 줄인다)
        self.time = 0.0

    def contains(self, p):
        return (abs(p.x - self.x) <= self.w / 2 and abs(p.y - self.floor_y) < 30 and p.on_ground)

    def update(self, dt):
        self.left -= dt
        self.time += dt
        if self.left <= 0:
            game_world.remove_object(self)
            return
        p = self.player
        if p.state != 'DEAD' and self.contains(p):
            self.acc += config.ARK_FIELD_RATE * dt
            while self.acc >= 1.0:
                self.acc -= 1.0
                p.gauge.add(1.0, 'field')

    def draw(self):
        fade = min(1.0, self.left / 0.5, self.time / 0.25)   # 깔릴 때와 걷힐 때 옅게
        effects.draw_strip('pollution', self.x - self.w / 2, self.floor_y, self.w, self.time, alpha=fade)   # 출렁이는 얕은 액체와 거품 (타일)
