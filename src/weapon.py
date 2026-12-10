"""무기. 철파이프(기본), 투척용 식칼 묶음(구간 연동형), 헤이즈 건틀릿(소모형), 헤이즈 사슬(제어형).
장착 2칸(철파이프 + 하나), Q·1·2로 바꾼다. 식칼·건틀릿·사슬은 아래쪽 클래스를 본다.

공격은 이동 상태 머신 밖의 겹침(overlay)이다. 어떤 공격이 나가는지는 상황으로 정해진다:
  대시 평타(대시 중·직후) > 점프 평타(공중: 회전 베기, 아래를 겨누면 내려찍기) > 기본 3연타.
**강화(E)는 공격 종류를 바꾸지 않고 지금 나가는 공격에 얹힌다 (1회성).** 강화된 기본 공격은 X자 일격, 강화된 대시 평타는
지나온 경로를 넓고 크게 베고, 강화된 점프 평타는 더 큰 회전 베기, 강화된 내려찍기는 더 길고 넓다. 모두 대미지가 크고
맞은 적마다 안개 폭발이 퍼지며, 쓰고 나면 강화는 사라진다.

대시 평타는 **대시가 지나온 직선 경로**를 한 번에 벤다(관통): 대시 중에 누르면 대시가 끝나는 순간, 끝난 직후(0.22초)에
누르면 바로 터진다. 모든 근접 판정은 **시야선**을 본다: 벽(#) 너머의 적은 맞지 않는다.
대미지는 항상 기본 x 게이지 구간 배율 x 공격력 보너스 x 공격 종류 배율이다.
"""
import math
import random
import time

import sprites

import assets
import config
import effects
import game_world


def _enemy_points(enemy):
    """적에게 닿는 시야선을 확인할 몸의 세 지점 (아래, 가운데, 위)."""
    left, bottom, right, top = enemy.rect()
    x = (left + right) / 2
    return [(x, bottom + 12), (x, (bottom + top) / 2), (x, top - 12)]


# ----- v7 증강 v2 진화·합성의 색과 장면 물체 (판정은 무기 메서드가 한다) -----
FRENZY_COLOR = (240, 248, 255)     # 난타: 흰 회전 궤적
BOLT_COLOR = (110, 240, 230)       # 낙뢰 내려찍기: 청록 번개
FLASH_COLOR = (150, 255, 245)      # 섬광 베기
ECHO_COLOR = (170, 205, 255)       # 잔영 대시 분신
VORTEX_COLOR = (190, 140, 255)     # 소용돌이 (보라)
NET_COLOR = (235, 150, 235)        # 사슬 묶기·헤이즈 그물


class DelayedFlash:
    """섬광 베기: 대시 공격이 지난 직선에 가는 빛줄이 남았다가, delay 뒤 번쩍이며 다시 벤다."""

    def __init__(self, weapon, path, half, damage, delay, net):
        self.weapon, self.path, self.half, self.damage, self.net = weapon, path, half, damage, net
        self.delay = self.left = delay

    def update(self, dt):
        self.left -= dt
        if self.left <= 0:
            game_world.remove_object(self)
            self.weapon.flash_strike(self.path, self.half, self.damage, self.net)

    def draw(self):
        x0, y0, x1, y1 = self.path
        k = 1.0 - max(0.0, self.left) / self.delay      # 터질 때가 가까울수록 진해진다
        length = math.hypot(x1 - x0, y1 - y0)
        for i in range(int(length // 14) + 1):          # 빛나는 둥근 점의 줄: 터질 때가 가까울수록 굵고 밝다
            t = i * 14 / max(length, 1.0)
            effects.draw_dot(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, FLASH_COLOR, 0 if k < 0.7 else 1, 0.3 + 0.7 * k, glow=k > 0.4)


class DashEcho:
    """잔영 대시: 대시를 시작한 자리에 분신이 남아, 잠시 뒤 대시 방향으로 기본 공격을 한 번 휘두른다.
    합성 '분신 연타'면 대신 난타 회전 베기 (몸 둘레)."""

    def __init__(self, player, path, spin):
        import mutations
        x0, y0, x1, y1 = path
        length = math.hypot(x1 - x0, y1 - y0)
        self.aim = ((x1 - x0) / length, (y1 - y0) / length) if length > 1 else (float(player.face_dir), 0.0)
        self.player, self.spin = player, spin
        self.cx, self.cy = x0, y0
        self.foot_y = y0 - (player.center[1] - player.y)
        self.face = 1 if self.aim[0] >= 0 else -1
        self.left = mutations.ECHO[0]
        game_world.add_object(effects.BodyGhost(('n09_dash', 1), x0, self.foot_y, self.face, ECHO_COLOR, 0.55, life=0.22),
                              game_world.LAYER_EFFECT)

    def update(self, dt):
        self.left -= dt
        if self.left <= 0:
            game_world.remove_object(self)
            self._swing()

    def _swing(self):
        import mutations
        p = self.player
        w = p.weapons[0] if getattr(p, 'weapons', None) else p.weapon        # 분신은 늘 철파이프를 휘두른다
        cx, cy = self.cx, self.cy
        ax, ay = self.aim
        fx = w._fx(False)
        game_world.add_object(effects.BodyGhost(('n09_swing_side', 2), cx, self.foot_y, self.face, ECHO_COLOR, 0.6, life=0.24),
                              game_world.LAYER_EFFECT)
        assets.play_sound('swing_2')
        if self.spin:
            reach = config.PIPE_REACH * mutations.FRENZY_REACH
            effects.spawn(effects.special_sheet('spin', False)[0], cx, cy, duration=0.26)
            effects.spawn_ring(cx, cy, FRENZY_COLOR, radius_max=int(reach), life=0.24)
            damage = w._damage(mutations.FRENZY_MULT[1] * mutations.ECHO[1])

            def test(e):
                return Pipe._within(e, cx, cy, reach)
        else:
            variant, flip = effects.slash_variant(ax, ay)
            effects.spawn(effects.slash_sheet(p.gauge.zone, False), cx, cy, flip=flip, duration=0.22, variant=variant)
            damage = w._damage(mutations.ECHO[1])

            def test(e):
                return Pipe._in_arc(e, cx, cy, ax, ay)
        for enemy in list(game_world.world[game_world.LAYER_ENEMY]):
            if enemy.alive and test(enemy) and w._visible(enemy, cx, cy):
                w._hit(enemy, damage, config.GAIN_HIT, fx, big=self.spin, color=ECHO_COLOR, extra=False)

    def draw(self):
        pass


class SwordWave:
    """v8 연타 '검기': 3타의 베기가 조준 방향으로 날아간다. 지나가며 닿은 적을 한 번씩 베고(휘두르기에 이미 맞은 적은 빼고),
    벽에 닿거나 COMBO_WAVE[2]만큼 날면 사라진다. 그림은 3타 베기 시트를 지나간 자리에 짧게 남긴다."""

    def __init__(self, weapon, x, y, ax, ay, damage, skip=()):
        import mutations
        self.weapon, self.x, self.y = weapon, x, y
        n = math.hypot(ax, ay) or 1.0
        self.dx, self.dy = ax / n, ay / n
        self.damage = damage
        _mult, self.speed, self.reach, self.half = mutations.COMBO_WAVE
        self.travel = 0.0
        self.trail = 0.0
        self.hit = set(id(e) for e in skip)
        self.variant, self.flip = effects.slash_variant(ax, ay)

    def update(self, dt):
        step = self.speed * dt
        self.x += self.dx * step
        self.y += self.dy * step
        self.travel += step
        self.trail -= dt
        p = self.weapon.owner
        if self.trail <= 0:
            self.trail = 0.035
            effects.spawn(effects.slash_sheet(p.gauge.zone, True), self.x, self.y, flip=self.flip, duration=0.12,
                          variant=self.variant)
        room = p.room
        if self.travel > self.reach or (room is not None and room.tile_at_world(self.x, self.y) == '#'):
            effects.spawn_bloom(self.x, self.y, FRENZY_COLOR, life=0.1, strength=0.5)
            game_world.remove_object(self)
            return
        fx = self.weapon._fx(False)
        for enemy in list(game_world.world[game_world.LAYER_ENEMY]):
            if not enemy.alive or id(enemy) in self.hit:
                continue
            left, bottom, right, top = enemy.rect()
            if left - self.half < self.x < right + self.half and bottom - self.half < self.y < top + self.half:
                self.hit.add(id(enemy))
                self.weapon._hit(enemy, self.damage, config.GAIN_HIT, fx, color=FRENZY_COLOR, shake=0.5, stop=0.5, extra=False)

    def draw(self):
        pass


class Vortex:
    """소용돌이 (사슬 진화): 끌어온 자리(플레이어 둘레)에 보라 소용돌이. 둘레 적을 pull초 동안 빨아들이고,
    끝나는 순간 작은 피해와 함께 hold_time초 묶는다. 보스는 끌려오지 않는다."""

    def __init__(self, weapon, damage):
        import mutations
        self.weapon = weapon
        self.radius, self.pull, self.hold_time, mult = mutations.VORTEX
        self.base_damage = damage
        self.damage = damage * mult
        self.age = 0.0
        self.fired = False                               # 다 빨아들여 묶었다. 그 뒤 hold_time 동안 남아 '묶인 적'을 알려 준다 (합성 '집중 탄막')
        self.caught = []
        p = weapon.owner
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            ex, ey = e.center
            if e.alive and getattr(e, 'pullable', True) and math.hypot(ex - p.x, ey - p.center[1]) <= self.radius:
                self.caught.append(e)
                e.hold(self.pull + 0.1)
        assets.play_sound('chain_clash')

    def update(self, dt):
        import mutations
        p = self.weapon.owner
        self.age += dt
        if self.fired:
            if self.age >= self.pull + self.hold_time:
                game_world.remove_object(self)
            return
        for e in self.caught:
            if not e.alive:
                continue
            want = p.x + (60 if e.x >= p.x else -60) - e.x
            if abs(want) > 1.0:
                e.pull_step(max(-700.0 * dt, min(700.0 * dt, want)))
        if self.age >= self.pull:
            self.fired = True
            for e in self.caught:
                if e.alive:
                    self.weapon._hit(e, self.damage, config.CHAIN_GAIN * 0.5, self.weapon._fx(False), color=VORTEX_COLOR,
                                     shake=0.6, stop=0.4, extra=False)
                    e.hold(self.hold_time)
            effects.spawn_ring(p.x, p.center[1], VORTEX_COLOR, radius_max=self.radius, life=0.3)
            effects.add_trauma(config.SHAKE_FINISHER * 0.5)
            if mutations.has(p, 'duo_vortex_collapse'):          # v8 합성 '끌어모아 한 방': 모인 자리에서 붕괴가 터진다
                _collapse_burst(self.weapon, (p.x, p.center[1]), self.base_damage * mutations.DUO_PULL_BLAST,
                                self.weapon._fx(False))

    def bound(self):
        """소용돌이에 묶여 있는 (살아 있는) 적들. 빨아들이는 동안은 아직 없다."""
        return [e for e in self.caught if e.alive] if self.fired else []

    def draw(self):
        if self.fired:
            return
        p = self.weapon.owner
        cx, cy = p.x, p.center[1]
        k = min(1.0, self.age / self.pull)
        for ring in range(3):
            r = self.radius * (1.0 - k) * (1.0 - ring * 0.28) + 24
            for i in range(14):
                a = self.age * (9 + ring * 3) + i * math.tau / 14 + ring
                effects.draw_dot(cx + math.cos(a) * r, cy + math.sin(a) * r * 0.55, VORTEX_COLOR, 2 - ring, 0.9 - ring * 0.2,
                                 glow=i % 2 == 0)


class LinkNet:
    """사슬 묶기 / 헤이즈 그물: 묶인 적들 사이에 사슬이 이어진다. 하나를 치면 나머지가 피해를 나눠 받는다
    (mutations.on_linked_hit). LINK_TIME이 지나거나 묶인 적이 하나만 남으면 풀린다."""

    def __init__(self, members):
        import mutations
        self.members = list(members)
        self.life = mutations.LINK_TIME
        self.active = True
        for e in self.members:
            old = getattr(e, 'haze_link', None)
            if old is not None and old is not self:
                old.release(e)
            e.haze_link = self

    def release(self, enemy):
        if enemy in self.members:
            self.members.remove(enemy)
        if getattr(enemy, 'haze_link', None) is self:
            enemy.haze_link = None

    def alive_members(self):
        return [e for e in self.members if e.alive]

    def update(self, dt):
        self.life -= dt
        if self.life <= 0 or len(self.alive_members()) < 2:
            self.active = False
            for e in list(self.members):
                self.release(e)
            game_world.remove_object(self)

    def draw(self):
        alive = self.alive_members()
        if self.life < 1.0 and int(self.life * 10) % 2:      # 풀리기 직전 깜빡인다
            return
        for a, b in zip(alive, alive[1:]):
            (ax, ay), (bx, by) = a.center, b.center
            length = math.hypot(bx - ax, by - ay)
            for i in range(int(length // 6) + 1):                  # 적 몸 위에서도 보이게 옅은 빛 띠를 먼저 깐다
                t = i * 6 / max(length, 1.0)
                x, y = int(ax + (bx - ax) * t), int(ay + (by - ay) * t)
                assets.draw_rect_color(x - 4, y - 4, 8, 8, NET_COLOR, 0.35)
            draw_chain_line(int(ax), int(ay), int(bx), int(by), (255, 210, 255), link=14)
        for e in alive:                                            # 묶인 적 머리 위 고리 표시 (붙어 서 있어도 보이게)
            left, _bottom, right, top = e.rect()
            mx, my = int((left + right) / 2), int(top) + 50          # 체력 바 위
            assets.draw_rect_color(mx - 9, my - 9, 18, 18, (12, 14, 22))
            assets.draw_rect_color(mx - 7, my - 7, 14, 14, NET_COLOR)
            assets.draw_rect_color(mx - 3, my - 3, 6, 6, (12, 14, 22))


class LinkSlam:
    """W3 '끌어 맞대기': 교체기를 쓰는 순간 묶인 적들이 가운데로 끌려와 부딪힌다 (피해 + 기절). 그림은 LinkNet의 사슬이 맡는다."""

    MEET = 70.0                      # 이만큼 가까워지면 부딪힌다 (px)
    LIMIT = 0.45                     # 끌려가는 시간이 이보다 길면 그 자리에서 부딪힌다 (벽에 막힘 등)

    def __init__(self, chain, members):
        import mutations
        self.chain, self.members = chain, list(members)
        self.time = 0.0
        self.speed = mutations.LINK_SLAM[2]
        self.mid = sum(e.x for e in self.members) / len(self.members)
        for e in self.members:
            if not getattr(e, 'BOSS', False):
                e.hold(self.LIMIT + 0.1)
        assets.play_new('mut_link_pull', 'chain_cinch')

    def update(self, dt):
        self.time += dt
        alive = [e for e in self.members if e.alive]
        movers = [e for e in alive if not getattr(e, 'BOSS', False)]
        for e in movers:
            gap = self.mid - e.x
            if abs(gap) > self.MEET / 2:
                e.pull_step(math.copysign(min(abs(gap) - self.MEET / 2, self.speed * dt), gap))
        span = (max(e.x for e in alive) - min(e.x for e in alive)) if len(alive) >= 2 else 0.0
        if len(alive) < 2 or span <= self.MEET or self.time >= self.LIMIT:
            self._slam(alive)
            game_world.remove_object(self)

    def _slam(self, alive):
        import mutations
        mult, stun, _speed = mutations.LINK_SLAM
        w = self.chain
        fx = w._fx(False)
        damage = w._damage(mult)
        color = mutations.FAMILIES['chain_link']['color']
        for e in alive:
            killed = w._hit(e, damage, config.GAIN_HIT, fx, big=True, shake=1.4, stop=1.2, extra=False)
            if not killed and e.alive:
                e.hold(stun)
        if alive:
            y = sum(e.center[1] for e in alive) / len(alive)
            effects.spawn_ring(self.mid, y, color, radius_max=120)
            effects.spawn_flare(self.mid, y, color)
            effects.add_trauma(config.SHAKE_FINISHER * 0.7)
            assets.play_new('mut_link_slam', 'impact_gauntlet')

    def draw(self):
        pass


class ExtraHits:
    """첫 타격 뒤에 같은 적에게 이어지는 추가 타격 (게이지 구간·강화로 타수가 늘어난다). 짧은 간격으로 작은 불꽃과 숫자가 튄다."""

    def __init__(self, owner, enemy, damage, fx, count, big):
        self.owner, self.enemy, self.damage, self.fx = owner, enemy, damage, fx
        self.left, self.big = count, big
        self.index = 0
        self.timer = config.EXTRA_HIT_INTERVAL

    def update(self, dt):
        self.timer -= dt
        if self.timer > 0:
            return
        self.timer += config.EXTRA_HIT_INTERVAL
        enemy, p = self.enemy, self.owner
        if not enemy.alive or p.state == 'DEAD':
            game_world.remove_object(self)
            return
        import drama
        with drama.hit_style(color=self.fx['damage_color']):
            killed = enemy.take_damage(self.damage, from_x=p.x)
        p.gauge.add(config.EXTRA_HIT_GAIN, 'hit')
        ex, ey = enemy.center
        jx, jy = ((-1) ** self.index) * (10 + 6 * self.index), (self.index % 2) * 14 - 7      # 불꽃이 조금씩 다른 자리에 튄다
        effects.spawn(self.fx['spark'], ex + jx, ey + jy, duration=self.fx['spark_time'])
        effects.spawn_impact(ex + jx, ey + jy, ex - p.x, ey - p.center[1], config.IMPACT_RAYS_EXTRA, self.fx['damage_color'])
        effects.spawn_slash_marks(ex + jx, ey + jy, ex - p.x, ey - p.center[1], self.fx['damage_color'])   # 다단 히트 자국
        effects.add_trauma(config.SHAKE_HIT * 0.5)       # 소리는 적이 재질 소리를 낸다 (v7)
        if killed:
            p.gauge.add(p.kill_gain(), 'kill')
            effects.add_trauma(config.SHAKE_KILL)
        self.index += 1
        self.left -= 1
        if killed or self.left <= 0:
            game_world.remove_object(self)

    def draw(self):
        pass


# ----- 대시 공격 v2 (2026-11-24 사용자 요청 "이나리 같은 대시 공격"): 표식 3개 -> 처형, 맞히면 대시 회복, 붉은 궤적 -----
EXEC_COLOR = (255, 64, 78)           # 표식·처형·대시 궤적 (진홍)


def dash_mark(weapon, enemy, killed):
    """대시 공격이 적을 맞혔다 (Pipe._hit이 부른다): 이 대시의 첫 적중이면 대시 한 칸 회복, 적마다 표식 하나(같은 대시로는 하나),
    표식이 DASH_MARKS개면 처형. 대시 공격이 아니면 아무것도 안 한다."""
    p = weapon.owner
    if getattr(p, 'dash_attack_left', 0.0) <= 0 or id(enemy) in p.dash_marked:
        return
    p.dash_marked.add(id(enemy))
    if not p.dash_refunded:
        p.dash_refunded = True
        if p.dash_slots < p.dash_max:
            p.dash_slots += 1                                        # 대시 -> 베기 -> 대시
        effects.spawn_bloom(*p.center, (150, 230, 255), life=0.12, strength=0.5)
    if killed or not enemy.alive:
        return
    import mutations
    stack_mark(weapon, enemy, mutations.dash_mark_count(p, weapon.weapon_id))   # v7 '깊은 낙인', W3 '벼랑 끝 베기' (철파이프만)


def stack_mark(weapon, enemy, add):
    """표식 add개를 쌓는다 (대시 공격, W3 '꿰는 표식'). DASH_MARKS개가 되면 그 무기의 처형."""
    enemy.dash_marks = min(config.DASH_MARKS, getattr(enemy, 'dash_marks', 0) + add)
    enemy.dash_mark_left = config.DASH_MARK_TIME
    tag = getattr(enemy, 'mark_tag', None)
    if tag is None or tag.gone:
        enemy.mark_tag = MarkTag(enemy)
        game_world.add_object(enemy.mark_tag, game_world.LAYER_EFFECT)
    enemy.mark_tag.pop = 0.12
    assets.play_new(f'mark_{enemy.dash_marks}')                      # K2: 표식 1·2·3칸 (예전 묶음은 조용히)
    if enemy.dash_marks >= config.DASH_MARKS:
        enemy.dash_marks = 0
        make = getattr(weapon, 'make_execution', None)               # Y2: 사슬은 자기 처형(ChainExecution)
        game_world.add_object(make(enemy) if make else weapon.dash_execution(enemy), game_world.LAYER_EFFECT)   # Y3: 그 밖의 무기도 무기마다 다른 처형


class MarkTag:
    """적 머리 위 표식(1~3개, 모양은 config.MARK_STYLE). 쌓일 때 잠깐 번쩍인다. 시간이 다 되거나 적이 죽으면 사라진다."""

    def __init__(self, enemy):
        self.enemy = enemy
        self.pop = 0.0
        self.gone = False

    def update(self, dt):
        e = self.enemy
        self.pop = max(0.0, self.pop - dt)
        e.dash_mark_left = getattr(e, 'dash_mark_left', 0.0) - dt
        if e.dash_mark_left <= 0:
            e.dash_marks = 0
        if not e.alive or getattr(e, 'dash_marks', 0) <= 0:
            self.gone = True
            game_world.remove_object(self)

    def draw(self):
        """H1 (11/29 사용자 "x 표시 대신에 다른 거 ... 다른 모양이면 좋을듯"): 구운 그림 한 장 (assets/ui/mark_<모양>_<n>.png,
        tools/make_dash_marks.py). 모양은 config.MARK_STYLE. 막 쌓인 순간은 새 칸이 흰 _pop 그림. 실행 중 사각형으로 그리지 않는다."""
        e = self.enemy
        n = max(1, min(config.DASH_MARKS, e.dash_marks))
        left, bottom, right, top = e.rect()
        cx = _snap((left + right) / 2)
        y0 = _snap(top + 40)                                          # 체력 막대보다 위
        img = assets.image(f'ui/mark_{config.MARK_STYLE}_{n}{"_pop" if self.pop > 0 else ""}.png')
        glow = assets.image('light/dot_48.png')                       # 표식 뒤 붉은 빛
        glow.opacify(0.5)
        assets.draw_image_added(glow, cx, y0 + img.h // 2 - glow.h // 2, color=EXEC_COLOR, times=1)
        glow.opacify(1.0)
        assets.draw_image(img, cx, y0)
        if n >= config.DASH_MARKS - 1:                                # 하나만 더: 몸에 금빛 마름모 (처형 예고)
            warn = assets.image('ui/mark_warn.png')
            assets.draw_image(warn, cx, _snap((bottom + top) / 2) - warn.h // 2)


class Shatter:
    """조각나는 처치 (v8 4-3): 큰 공격으로 죽은 적의 그림을 몇 칸으로 잘라 공격 방향으로 흩뿌린다 (새 그림 없이 그 자리의 그림을 자른다).
    조각은 돌지 않고(픽셀 규칙: 회전 없음) 포물선으로 날아가다 깜빡이며 사라진다."""

    def __init__(self, frame, x, y, face, side):
        self.frame, self.x, self.y, self.face, self.side = frame, x, y, face, side
        self.t = 0.0
        cols, rows = config.SHATTER_PIECES
        rng = random.Random(int(x) * 31 + int(y))
        self.pieces = []                      # (칸 x, 칸 y, 속도 x, 속도 y)
        for r in range(rows):
            for c in range(cols):
                up = 200 + 300 * (r + 1) / rows + rng.uniform(-90, 90)       # 위쪽 조각일수록 높이 튄다
                out = (c - (cols - 1) / 2) * 260                             # 가운데에서 바깥으로 벌어진다
                self.pieces.append((c, r, side * rng.uniform(140, 380) + out + rng.uniform(-60, 60), up))

    def update(self, dt):
        self.t += dt
        if self.t >= config.SHATTER_LIFE:
            game_world.remove_object(self)

    def draw(self):
        name, n = sprites.resolve(*self.frame)
        img = assets.image(sprites.path(name, n))
        dx, foot = sprites.place(name, n, img.w, img.h, self.face)
        flip = 'h' if self.face < 0 else ''
        k = self.t / config.SHATTER_LIFE
        if k > 0.6 and int(self.t * 30) % 2 == 0:                       # 끝에는 깜빡이며 사라진다
            return
        cols, rows = config.SHATTER_PIECES
        pw, ph = img.w // cols, img.h // rows
        bx, by = self.x + dx, self.y - foot
        for c, r, vx, vy in self.pieces:
            ox = vx * self.t
            oy = vy * self.t - 0.5 * config.GRAVITY * 0.55 * self.t * self.t
            src_c = (cols - 1 - c) if self.face < 0 else c              # 좌우 반전된 그림은 칸도 뒤집힌 자리에 놓인다
            assets.draw_clip(img, src_c * pw, r * ph, pw, ph, int(bx + c * pw + ox), int(max(self.y - 4, by + r * ph + oy)), flip)
        if k < 0.18:                                                    # 갈라지는 순간의 흰 금
            a = 1.0 - k / 0.18
            assets.draw_rect_color(int(bx), int(by + img.h // 2) - 2, img.w, 4, (255, 255, 255), a)
            assets.draw_rect_color(int(bx + img.w // 2) - 2, int(by), 4, img.h, (255, 255, 255), a)


class CutHalves:
    """처형으로 쓰러진 적이 두 동강 난다: 그림을 위아래로 잘라 위쪽은 베인 방향으로 미끄러져 올라가고 아래쪽은 주저앉으며 사라진다."""
    LIFE = 0.7

    def __init__(self, frame, x, y, face, side):
        self.frame, self.x, self.y, self.face, self.side = frame, x, y, face, side
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= self.LIFE:
            game_world.remove_object(self)

    def draw(self):
        name, n = sprites.resolve(*self.frame)
        img = assets.image(sprites.path(name, n))
        dx, foot = sprites.place(name, n, img.w, img.h, self.face)
        flip = 'h' if self.face < 0 else ''
        k = self.t / self.LIFE
        if k > 0.6 and int(self.t * 30) % 2 == 0:                       # 끝에는 깜빡이며 사라진다
            return
        half = img.h // 2
        slide = 1 - (1 - min(1.0, k * 1.6)) ** 2
        bx, by = self.x + dx, self.y - foot
        assets.draw_clip(img, 0, 0, img.w, half, bx - self.side * 6 * slide, by - 10 * slide, flip)                  # 아래쪽
        assets.draw_clip(img, 0, half, img.w, img.h - half, bx + self.side * 46 * slide, by + half + 26 * slide - 60 * k * k, flip)   # 위쪽
        if k < 0.25:                                                    # 잘린 자리의 흰 선
            assets.draw_rect_color(int(bx), int(by + half) - 2, img.w, 4, (255, 255, 255), 1.0 - k / 0.25)


def _deep(color, k=1.6):
    """그 색의 진한 면 색: 가장 밝은 성분은 두고 나머지를 더 낮춰 채도를 올린다 (옅은 색이 원반에서 뿌옇게 보이지 않게)."""
    top = max(color)
    return tuple(max(0, int(top - (top - c) * k)) for c in color)


def _enemy_snap(e):
    """적의 지금 모습 (그림, 발 x, 발 y, 보는 쪽). 그림을 알 수 없으면 None."""
    frame = enemy_frame(e)
    return (frame, e.x, e.y, e.face_dir) if frame else None


def enemy_frame(e):
    """적이 지금 그리는 그림 (세트, 번호). 동작 그림이 없는 순간((None, 0))은 Enemy.draw처럼 정지 그림 한 장으로 바꾼다.
    그림을 알 수 없으면 None (실루엣·두 동강을 건너뛴다)."""
    if e is None or not hasattr(e, '_body_frame'):
        return None
    name, n = e._body_frame()
    if name is None:
        name = (getattr(e, 'stats', None) or {}).get('sprite')
    return (name, n) if name else None


class FinisherCut:
    """큰 마무리 연출 (v3, 2026-11-24 사용자가 준 INARI 영상을 프레임별로 분석해 같은 순서로). 처형과 궁극기 마무리가 쓴다.
      0.00  예고 초승달이 적을 감싼다: 회색 -> 흰색 -> 진한 색 -> 가늘어진다. 배경이 어두워지고 시간이 느려진다
      0.14  첫 일격: 화면을 가르는 흰 빛줄기 + 위아래로 긴 색 가시. 주인공은 흰 실루엣, 적은 검은 실루엣
      0.17  작은 진한 원반 -> 0.20 빛줄기 자리에 **검은 띠** (잔상)
      0.24  둘째 일격(on_hit): 흰 빛줄기 + 큰 색 네 갈래 별
      0.27  색 빛줄기 + **크고 진한 원반**(흰 부분은 가운데 작은 별과 불티뿐) -> 0.34 원반이 고리로 비워지고 검은 선
      0.40  가는 흰 선과 고리가 스러지고 조각이 흩어진다 -> 0.45 가로로 번지는 블러. 주인공은 0.5초쯤 색이 돌아온다
    색은 부르는 쪽이 준다 (처형 = 게이지 구간·강화 단계 색, 궁극기 = 무기 색). 시간은 실제 시간으로 흐른다
    (느려진 dt를 시간 배율로 나눈다). 화면을 완전히 멈추지 않는다. start를 주면 그 시점부터(궁극기는 예고 없이 0.14부터)."""
    T1, T2, END = 0.14, 0.24, 0.68
    MAX_VICTIMS = 6
    CLEAR = ('TintFx', 'Bloom', 'SheetEffect', 'SlashMark', 'ImpactBurst', 'ImpactRing', 'DashStreak', 'PathSlash', 'BlurSmear',
             'ExtraHits', 'BodyGhost', 'LightPillar')

    SPEED_LINES = ('DashStreak', 'PathSlash', 'ScreenLine')

    def __init__(self, x, y, color, player, enemy=None, start=0.0, slow=(0.42, 0.12), clear=True, victims=(), ghosts=True,
                 lines=True, speed_lines=None):
        self.ex, self.ey, self.color, self.player, self.enemy = x, y, color, player, enemy
        self.ghosts = ghosts                     # 끝의 블러가 주인공도 양옆으로 번지게 하는가 (W-D: 철파이프 처형·궁극기는 False)
        # 화면을 가르는 긴 가로 빛줄기·검은 띠와 대시 궤적을 그리는가 (X1: 철파이프 궁극기는 False. 처형은 H1에서 되돌림)
        self.lines = lines
        # 끝 블러의 짧고 가는 흰 가로 속도선(BlurSmear.lines·vlines)을 그리는가. 주지 않으면 lines를 따른다
        # (H1: 11/29 사용자 "내가 삭제하라는 건 긴 파랑 줄이 아니라 ... 흰색 줄 여러개랑 주인공 잔상들임" -> 처형은 긴 줄만 남기고 False)
        self.speed_lines = lines if speed_lines is None else speed_lines
        # 맞은 적 {id: [적, (그림, 발 x, 발 y, 보는 쪽), (가운데 x, y)]}: 폭발이 적마다 터지고, 끝의 블러가 이들도 번지게 한다
        self.victims = {}
        near = sorted(victims, key=lambda v: abs(v.x - x))[:self.MAX_VICTIMS]      # 많으면 가운데에서 가까운 적부터
        for v in ([enemy] if enemy is not None else []) + list(near):
            snap = _enemy_snap(v)
            if snap:
                self.victims[id(v)] = [v, snap, v.center]
        self.deep = _deep(color)
        self.rt = start
        self.fresh = True
        self.clear = clear
        self.step = 0 if start < self.T1 else 1
        self.frame = enemy_frame(enemy)
        self.efoot, self.eface = ((enemy.x, enemy.y), enemy.face_dir) if enemy is not None else ((x, y), 1)
        effects.request_slow_motion(*slow)
        game_world.add_object(ExecDim(color=(8, 4, 12), strength=0.72, life=0.14), game_world.LAYER_TILES)

    def update(self, dt):
        if self.fresh:                                                 # 만든 프레임의 dt는 느려지기 전 값이라 건너뛴다
            self.fresh = False
        else:
            self.rt += dt / max(0.05, effects.time_scale())
        if not self.lines:                                             # X1: 가로 속도선(대시 궤적 등)은 연출 내내 걷어 낸다
            for o in list(game_world.world[game_world.LAYER_EFFECT]):
                if type(o).__name__ in self.SPEED_LINES:
                    game_world.remove_object(o)
        if self.clear and self.rt < 0.45:                              # 연출 동안은 다른 타격 이펙트를 걷어 낸다 (느려진 시간에 남아 그림을 덮는다)
            layer = game_world.world[game_world.LAYER_EFFECT]
            for o in list(layer):
                if type(o).__name__ in self.CLEAR:
                    game_world.remove_object(o)
            if layer and layer[-1] is not self and self in layer:      # 늘 맨 위에 그린다
                layer.remove(self)
                layer.append(self)
        e = self.enemy
        if e is not None and e.alive:
            self.ex, self.ey = e.center
            self.frame = enemy_frame(e) or self.frame
            self.efoot, self.eface = (e.x, e.y), e.face_dir
        for pair in self.victims.values():                             # 살아 있는 동안은 지금 자리·그림을 따라간다 (죽으면 마지막 모습)
            if pair[0].alive:
                pair[1] = _enemy_snap(pair[0]) or pair[1]
                pair[2] = pair[0].center
        if self.step == 0 and self.rt >= self.T1:
            self.step = 1
            effects.add_trauma(config.SHAKE_FINISHER)
            assets.play_sound('ult_hit')
            self._warp(0.6)                                             # 첫 일격: 화면이 살짝 휜다
        if self.step == 1 and self.rt >= self.T2:
            self.step = 2
            self.on_hit()
            self._warp(1.0)                                             # 둘째 일격: 배경까지 크게 휘고 색이 갈라진다
            effects.add_trauma(config.SHAKE_FINISHER * 1.6)
        if self.step == 2 and self.rt >= 0.45:                         # 원반이 사라진 뒤에 가로로 번지는 블러 (영상의 순서)
            self.step = 3
            effects.spawn_blur(self.ex, self.ey, self.deep, self.player if self.ghosts else None,
                               victims=[v[1] for v in self.victims.values()],
                               centers=[v[2] for v in self.victims.values()], lines=self.speed_lines)
        if self.rt >= self.END:
            game_world.remove_object(self)

    def _warp(self, strength):
        import camera
        import postfx
        postfx.pulse(*camera.to_screen(self.ex, self.ey), strength=strength, life=0.5)

    def on_hit(self):
        """둘째 일격 순간에 할 일 (처형은 여기서 피해를 준다)."""

    # ----- 그리기 -----
    def _band(self, y, h, color, alpha=1.0):
        import camera
        left, _ = camera.to_world(0, 0)
        assets.draw_rect_color(left - 16, int(y - h / 2) // 2 * 2, config.SCREEN_W + 32, max(2, int(h) // 2 * 2), color, alpha)

    def _glow_row(self, y, color, alpha):
        """빛줄기를 따라 화면 끝까지 번지는 빛 (빛 층)."""
        import camera
        import options
        left, _ = camera.to_world(0, 0)
        img = assets.image('light/bloom_256.png')
        img.opacify(alpha * (0.5 if options.reduce_flash else 1.0))
        for off in range(0, config.SCREEN_W + 1, 96):
            assets.draw_image_added(img, int(left + off), int(y - img.h // 2), color=color, times=1)
        img.opacify(1.0)

    def _stamp(self, name, i, color):
        n = effects.sheet_info(name)['columns']
        effects.draw_tint_sheet(name, self.ex, self.ey, (i + 0.5) / n, color)

    def _spots(self):
        """폭발이 터지는 자리들: 맞은 적이 있으면 그 적들의 가운데(처형은 그 적 하나, 궁극기는 맞은 적마다), 없으면 연출의 중심."""
        return [v[2] for v in self.victims.values()] or [(self.ex, self.ey)]

    def _rows(self):
        """빛줄기가 지나는 높이들: 폭발 자리의 높이를 가까운 것끼리 묶는다 (같은 바닥의 적들은 한 줄)."""
        rows = []
        for _, y in sorted(self._spots(), key=lambda s: s[1]):
            if not rows or y - rows[-1] > 60:
                rows.append(y)
        return rows[:3]

    def draw(self):
        rt, ex, ey = self.rt, self.ex, self.ey
        p, e = self.player, self.enemy
        white, deep = (255, 255, 255), self.deep
        if rt < self.T1:                                               # 예고 초승달
            i = min(4, int(rt / (self.T1 / 5)))
            self._stamp('exec-crescent', i, (150, 150, 162) if i == 0 else white if i == 1 else self.color)
            return
        if rt < 0.34:                                                  # 맞은 적은 검은 실루엣 (처형의 적, 궁극기에 맞은 적들)
            for v, (frame, vx, vy, face), _ in self.victims.values():
                if v.alive:
                    sprites.draw_silhouette(*frame, vx, vy, face, (10, 6, 12), 0.9)
        if rt < 0.52:                                                  # 주인공은 흰 실루엣 (끝에서 색이 돌아온다). 별·원반보다 아래에
            a = 1.0 if rt < 0.42 else 1.0 - (rt - 0.42) / 0.1
            sprites.draw_silhouette(*p._body_frame(), p.x, p.y, p.draw_face(), white, a)
        # 가운데 폭발은 구운 시트 fin-burst 한 장이 흐른다 (haze-fx 스킬로 제작: 가시 -> 작은 원반 -> 큰 별 -> 진한 원반 -> 고리 -> 토막)
        # 화면 전체를 가르는 빛줄기와 검은 띠만 여기서 그린다 (X1: lines가 꺼지면 그리지 않는다)
        self.draw_band()
        for sx, sy in self._spots():                                   # 폭발은 자리마다 (2026-11-24 사용자: 궁극기도 적마다 대시 마무리처럼)
            if 0.207 <= rt < self.T2:
                assets.draw_rect_color(int(sx) - 2, int(sy) - 150, 4, 300, (2, 0, 2), 0.8)
            effects.draw_tint_sheet('fin-burst', sx, sy, min(0.999, (rt - self.T1) / 0.54), deep)

    def draw_band(self):
        """화면 전체를 가로지르는 긴 빛줄기(흰 심 + 파란 가장자리)와 그 잔상의 검은 띠 (lines가 꺼지면 없다).
        무기마다 다른 처형(Y2 사슬·Y3 건틀릿)도 이것을 불러 같은 긴 줄을 긋는다 (H1)."""
        rt, white, deep = self.rt, (255, 255, 255), self.deep
        if rt < self.T1:
            return
        for ey in (self._rows() if self.lines else ()):
            if rt < 0.173:                                             # 첫 일격의 흰 빛줄기 (위아래 색 가장자리)
                self._glow_row(ey, self.color, 0.5)
                self._band(ey, 22, self.color)
                self._band(ey - 12, 4, (90, 130, 255))
                self._band(ey, 14, white)
            elif 0.207 <= rt < self.T2:                                # 검은 띠 (빛줄기의 잔상)
                self._band(ey, 16, (2, 0, 2), 0.9)
            elif self.T2 <= rt < 0.273:                                # 둘째 일격의 흰 빛줄기
                self._glow_row(ey, self.color, 0.6)
                self._band(ey, 24, self.color)
                self._band(ey - 13, 4, (90, 130, 255))
                self._band(ey, 16, white)
            elif 0.273 <= rt < 0.373:                                  # 진한 원반 동안: 색 빛줄기
                self._glow_row(ey, deep, 0.4)
                self._band(ey, 10, deep)
                self._band(ey, 2, white, 0.6)
            elif 0.373 <= rt < 0.43:                                   # 고리로 비워질 때: 검은 선
                self._band(ey, 6, (2, 0, 2), 0.85)
            elif rt >= 0.43:                                           # 가는 흰 선이 스러진다
                k = max(0.0, 1.0 - (rt - 0.43) / (FinisherCut.END - 0.43))
                self._band(ey, 4 if k > 0.5 else 2, white, k)


class DashExecution(FinisherCut):
    """표식 3개 처형: FinisherCut 연출을 처음(예고 초승달)부터. 둘째 일격에서 피해가 들어가고, 쓰러지면 두 동강.
    색은 그 순간 주인공의 게이지 구간·강화 단계 색 (11/24 사용자: 색만 게이지에 맞게)."""
    START_SOUND = 'exec_start'           # K2: 예고 소리 (무기마다 덮어쓴다. 예전 묶음은 swing_critical 그대로)

    def __init__(self, weapon, enemy, color=None):
        p = weapon.owner
        wid = weapon.weapon_id
        # H1 (11/29 사용자 "내가 삭제하라는 건 긴 파랑 줄이 아니라 ... 흰색 줄 여러개랑 주인공 잔상들임", "사슬, 건틀릿 3타에도"):
        # 철파이프·사슬·건틀릿(config.EXEC_CLEAN)은 블러의 흰 가로 속도선과 주인공 잔상(대시 잔상·블러의 주인공 번짐)을 뺀다
        clean = wid in config.EXEC_CLEAN
        ghosts = not clean and (config.PIPE_EXEC_GHOSTS or wid != 'pipe')     # W-D: 철파이프는 원래 잔상 없음
        # 화면을 가르는 긴 가로 빛줄기·대시 궤적 (X1이 철파이프에서 껐다가 H1에서 되돌림, config.PIPE_EXEC_LINES)
        lines = config.PIPE_EXEC_LINES or wid != 'pipe'
        super().__init__(*enemy.center, color or effects.zone_glow(p), p, enemy, ghosts=ghosts, lines=lines,
                         speed_lines=lines and not clean)
        self.weapon = weapon
        if not ghosts:
            p.afterimages.clear()
        if clean:
            p.clean_dash = p.dash_count          # 이 대시는 남은 동안 청록 잔상을 남기지 않는다 (player._update_afterimages)
        if not lines:
            p.no_streak_dash = p.dash_count      # 끝날 때 궤적(DashStreak)도 남기지 않는다 (player.Dash)
        assets.play_new(self.START_SOUND, 'swing_critical')

    def update(self, dt):
        if not self.ghosts:                      # 처형 동안 대시 청록 잔상도 그리지 않는다 (느려진 시간에 줄지어 남았다)
            self.player.afterimages.clear()
        super().update(dt)

    def on_hit(self):
        e, w = self.enemy, self.weapon
        if not e.alive:
            return
        p = w.owner
        import drama
        import mutations
        damage = (config.DASH_EXEC_DAMAGE * p.gauge.zone_multipliers()['attack'] * p.attack_bonus * mutations.damage_mult(p)
                  * (config.DASH_EXEC_BOSS if getattr(e, 'BOSS', False) else 1.0))
        side = 1 if p.x <= e.x else -1
        before = set(id(o) for o in game_world.world[game_world.LAYER_EFFECT])
        with drama.hit_style(big=True, color=self.color):
            killed = e.take_damage(damage, from_x=p.x, knock=config.KNOCK_BIG)
        p.gauge.add(config.GAIN_HIT * 2, 'hit')
        mutations.on_execution(p, e)                     # W3 '처형의 숨'
        if killed:
            p.gauge.add(p.kill_gain(False), 'kill')
            if self.frame is not None and not getattr(e, 'BOSS', False):       # 쓰러지는 그림 대신 두 동강
                for o in list(game_world.world[game_world.LAYER_EFFECT]):
                    if id(o) not in before and type(o).__name__ == 'Corpse':
                        game_world.remove_object(o)
                game_world.add_object(CutHalves(self.frame, *self.efoot, self.eface, side), game_world.LAYER_EFFECT)
        if config.EXEC_TEXT:                     # H1 (11/29 사용자 "3타 공격시 나오는 처형 문구는 안나오도록"): 기본은 글자 없음
            effects.float_text(self.ex, self.ey + 150, '처형!', self.color, big=True, life=0.7)
        # E3 (11/30 사용자 "대쉬 공격도 너무 작고, 타격감도 안좋고", 쌍권총은 합격): 처형 둘째 일격의 몸통 쾅을 무기마다
        # exec_hit_<무기>로. 쌍권총(과 예전 묶음)은 공통 impact_enh2 그대로
        assets.play_new(f'exec_hit_{w.weapon_id}', 'impact_enh2')


# ----- Y3 (2026-11-29 사용자 "각 무기 별로 찍기( 공중 차징 공격)과 대시 평타 3타효과를 변경하자") 무기마다 다른 처형 -----
# 흐름·시간(예고 -> 0.14 첫 일격 -> 0.24 둘째 일격에서 피해 -> 블러)과 피해는 DashExecution 그대로, 그림만 무기마다 다르다.
# 연출 동안 FinisherCut이 다른 이펙트(시트 포함)를 걷어 내므로 무기 그림은 이 객체가 실제 시간(rt)으로 직접 그린다.
class PipeExecution(DashExecution):
    """철파이프: X1이 정리한 처형(가로 빛줄기·속도선 없음, 초승달 -> 원반 -> 블러)을 회백·청으로, 둘째 일격에 무거운 금속 섬광
    (흰 별 + 회청 방사선) + 짧은 정지."""

    def __init__(self, weapon, enemy):
        super().__init__(weapon, enemy, color=config.Y3_EXEC_COLORS['pipe'])
        self.clang = None                       # 둘째 일격의 시각 (rt)

    def on_hit(self):
        super().on_hit()
        self.clang = self.rt
        if config.Y3_PIPE_EXEC_STOP > 0:
            effects.request_hit_stop(config.Y3_PIPE_EXEC_STOP)
        assets.play_new('exec_pipe_clang', 'impact_pipe_heavy')     # K2: 금속 섬광 (예전 묶음은 3타 마무리 타격)

    def draw(self):
        super().draw()
        if self.clang is None:
            return
        k = (self.rt - self.clang) / config.Y3_PIPE_EXEC_CLANG
        if 0 <= k < 1:
            side = 1 if self.player.x <= self.ex else -1
            effects.draw_tint_sheet('flare', self.ex, self.ey, k, (220, 232, 255), scale=2)
            effects.draw_tint_sheet('impact-rays-big', self.ex, self.ey, k, self.color, 0 if side > 0 else 4)   # 친 쪽으로 긴 방사선


def _exec_silhouettes(ex):
    """처형 동안: 맞은 적은 검은 실루엣(0.14~0.34), 주인공은 흰 실루엣(~0.52). FinisherCut.draw와 같은 그림."""
    rt, p = ex.rt, ex.player
    if ex.T1 <= rt < 0.34:
        for v, (frame, vx, vy, face), _ in ex.victims.values():
            if v.alive:
                sprites.draw_silhouette(*frame, vx, vy, face, (10, 6, 12), 0.9)
    if rt < 0.52:
        a = 1.0 if rt < 0.42 else 1.0 - (rt - 0.42) / 0.1
        sprites.draw_silhouette(*p._body_frame(), p.x, p.y, p.draw_face(), (255, 255, 255), a)


class PistolExecution(DashExecution):
    """쌍권총: 예고 동안 지나치며 쏜 탄 자국(민트 기운 씨앗, X3 기탄 포격과 같은 그림)이 적 몸에 차례로 박히고 ->
    둘째 일격에 한꺼번에 터진다(씨앗마다 작은 민트 폭발, 조금씩 엇갈려) -> 기탄 포격 마무리와 같은 민트 광역 폭발.
    초승달·원반(fin-burst)은 쓰지 않는다."""
    END = 1.12
    START_SOUND = 'exec_pistol_seeds'

    def __init__(self, weapon, enemy):
        super().__init__(weapon, enemy, color=config.Y3_EXEC_COLORS['pistol'])
        rng = random.Random(id(enemy) & 0xffff)
        n = config.Y3_PISTOL_EXEC_SEEDS
        left, bottom, right, top = enemy.rect()
        w, h = right - left, top - bottom
        cx, cy = enemy.center
        # 적 몸 위 자리 (가운데 기준 비율): 박힌 순서대로 위아래를 오간다
        # 가로는 몸 너비를 n칸으로 나눠 칸마다 하나(칸 안에서만 흔든다): 무작위로만 고르면 2px 격자에서 자리가 겹쳤다
        cols = list(range(n))
        rng.shuffle(cols)
        self.seeds = [((-0.55 + 1.1 * (cols[i] + 0.5 + rng.uniform(-0.2, 0.2)) / n) * w,
                       (0.45 - 0.9 * ((i * 3) % n) / max(1, n - 1)) * h * 0.85) for i in range(n)]
        self.anchor = (cx, cy)

    def on_hit(self):
        super().on_hit()
        assets.play_new('exec_pistol_pop')       # K2: 박힌 씨앗이 한꺼번에 터진다 (예전 묶음은 공통 둘째 일격 소리만)

    def _spot(self, i):
        e = self.enemy
        cx, cy = e.center if e.alive else self.anchor
        if e.alive:
            self.anchor = (cx, cy)
        dx, dy = self.seeds[i]
        return int(cx + dx) // 2 * 2, int(cy + dy) // 2 * 2

    def draw(self):
        rt = self.rt
        _exec_silhouettes(self)
        n = len(self.seeds)
        gap = config.Y3_PISTOL_EXEC_POP_GAP
        for i in range(n):
            born = self.T2 * i / n                                     # 예고 동안 차례로 박힌다
            pop = self.T2 + i * gap                                    # 둘째 일격에 거의 한꺼번에 터진다
            sx, sy = self._spot(i)
            if born <= rt < pop:
                effects.draw_dot(sx, sy, self.color, 3)                # 박힌 자리 빛 (주인공 실루엣 위에서도 보이게)
                effects.draw_loop('ki-seed', sx, sy, rt + i * 0.1)
                if rt - born < 0.05:                                   # 막 박힌 순간 흰 점 (총알이 닿음)
                    effects.draw_dot(sx, sy, (255, 255, 255), 3)
            elif rt >= pop:
                k = (rt - pop) / 0.5
                if k < 1:
                    effects.draw_sheet_at('seed-pop', sx, sy, k)
        k = (rt - self.T2 - n * gap - 0.08) / 0.66                     # 씨앗이 다 터진 뒤 마무리 민트 폭발 (기탄 포격 끝과 같다)
        if 0 <= k < 1:
            effects.draw_sheet_at('ult-nova-pistol', *self.anchor, k)


class GauntletExecution(DashExecution):
    """건틀릿: 예고 동안 주황 충격 고리가 세 번 박동하며 좁혀 들고 -> 둘째 일격에 돌진 어퍼컷: 적 발밑에서 주황 불기둥이 비스듬히 치솟고
    적이 떠오른다(combo.launch, 보스는 뜨지 않는다). 초승달·원반(fin-burst)은 쓰지 않는다 (X4 궁극기 색 계열)."""
    END = 0.86
    START_SOUND = 'exec_gauntlet_pulse'

    def __init__(self, weapon, enemy):
        super().__init__(weapon, enemy, color=config.Y3_EXEC_COLORS['gauntlet'])
        self.foot = (enemy.x, enemy.y)
        self.side = 1 if weapon.owner.x <= enemy.x else -1

    def on_hit(self):
        super().on_hit()
        e = self.enemy
        self.foot = (e.x, e.y)
        if e.alive:
            import combo
            combo.launch(e, config.Y3_GAUNTLET_EXEC_LAUNCH)
        effects.add_kick(0, 1, 10)
        assets.play_new('exec_gauntlet_uppercut')                   # K2: 어퍼컷 불기둥 (예전 묶음은 공통 둘째 일격 소리만)

    def draw(self):
        rt = self.rt
        _exec_silhouettes(self)
        self.draw_band()                         # H1: Y3에서 빠진 긴 가로 빛줄기를 되돌림 (config.EXEC_BAND)
        pulses = config.Y3_GAUNTLET_EXEC_PULSES
        for i in range(pulses):                                        # 박동: 큰 고리 -> 작은 고리로 좁혀 든다
            t0 = self.T2 * i / pulses
            k = (rt - t0) / 0.18
            if 0 <= k < 1 and rt < self.T2 + 0.05:
                name = ('shock-ring-l', 'shock-ring-m', 'shock-ring-s')[min(2, i)]
                effects.draw_tint_sheet(name, self.ex, self.ey, k, self.color, scale=2)
        if rt >= self.T2:
            k = (rt - self.T2) / 0.5
            if k < 1:
                effects.draw_sheet_at('exec-uppercut', self.foot[0] + self.side * 10, self.foot[1], k)


class ExecDim:
    """처형 순간 배경을 어둡고 붉게 (타일 층에 그려서 적·주인공·이펙트는 밝게 남는다)."""
    LIFE = 0.45

    def __init__(self, color=(34, 0, 8), strength=0.8, life=None, instant=False):
        self.t = 0.0
        self.color, self.strength, self.life = color, strength, life or self.LIFE     # 궁극기는 푸른 어둠으로 옅게
        self.instant = instant           # K3 시전 정지: 멈춘 첫 장면부터 가장 어둡다 (멈춘 동안은 t가 흐르지 않는다)

    def update(self, dt):
        self.t += dt
        if self.t >= self.life:
            game_world.remove_object(self)

    def alpha(self):
        k = self.t / self.life
        if self.instant:
            return self.strength * (1.0 if k < 0.35 else max(0.0, 1.0 - (k - 0.35) / 0.65))
        return self.strength * (min(1.0, k * 6) if k < 0.2 else 1.0 - (k - 0.2) / 0.8)

    def draw(self):
        import camera
        a = self.alpha()
        left, bottom = camera.to_world(0, 0)
        assets.draw_rect_color(left - 16, bottom - 16, config.SCREEN_W + 32, config.SCREEN_H + 32, self.color, a)


class DashStreak:
    """대시가 지나간 자리에 남는 붉은 궤적: 굵은 빛줄기 + 흰 심, 시간이 지나며 가늘어진다 (2px 칸, 회전 없음)."""

    def __init__(self, path, life=0.6, width=26, color=EXEC_COLOR):
        self.path, self.life, self.width, self.color = path, life, width, color
        self.t = 0.0
        self.seed = random.randint(0, 999)

    def update(self, dt):
        self.t += dt
        if self.t >= self.life:
            game_world.remove_object(self)

    def draw(self):
        """v8 (사용자가 준 INARI 그림): 굵은 흰 속도 줄기 몇 가닥 + 아래로 불꽃처럼 일렁이는 색 띠 + 길을 따라 번지는 빛."""
        x0, y0, x1, y1 = self.path
        k = 1.0 - self.t / self.life
        length = math.hypot(x1 - x0, y1 - y0)
        if length < 4:
            return
        dx, dy = (x1 - x0) / length, (y1 - y0) / length
        nx, ny = -dy, dx
        img = assets.image('light/bloom_256.png')                      # 번지는 빛 (빛 층)
        img.opacify(0.5 * k)
        for s_ in range(0, int(length) + 1, 110):
            assets.draw_image_added(img, int(x0 + dx * s_), int(y0 + dy * s_) - img.h // 2, color=self.color, times=1)
        img.opacify(1.0)
        w = self.width * (k ** 0.6)
        steps = max(1, int(length // 4))
        for i in range(steps + 1):                                      # 색 띠: 뒤쪽일수록 낮고, 가장자리가 일렁인다
            t = i / steps
            x, y = _snap(x0 + dx * length * t), _snap(y0 + dy * length * t)
            wob = 0.55 + 0.45 * math.sin(i * 0.9 + self.seed + self.t * 26) * math.sin(i * 0.37 + self.seed)
            hh = max(2, int(w * (0.35 + 0.65 * t) * (0.7 + 0.5 * wob)) // 2 * 2)
            lift = int(hh * 0.35 * wob) // 2 * 2
            assets.draw_rect_color(x - 2 + int(nx * lift), y - hh // 2 + int(ny * lift), 4, hh, self.color, 0.9 * k)
        for band, (off, a0, a1, th) in enumerate(((0, 0.0, 1.0, 0.34), (-0.42, 0.25, 0.95, 0.16), (0.4, 0.1, 0.8, 0.14),
                                                  (-0.8, 0.45, 1.0, 0.08), (0.78, 0.4, 0.9, 0.08))):   # 흰 속도 줄기
            grow = min(1.0, self.t / 0.05 + 0.3)
            s0, s1 = length * (a0 + (1 - k) * 0.5 * (a1 - a0)), length * a1 * grow
            if s1 - s0 < 6:
                continue
            ww = max(2, int(w * th * 2) // 2 * 2)
            ox, oy = nx * off * w * 0.6, ny * off * w * 0.6
            n = max(1, int((s1 - s0) // 6))
            for q in range(n + 1):
                u = q / n
                taper = math.sin(math.pi * u) ** 0.5
                hw = max(2, int(ww * taper) // 2 * 2)
                x, y = _snap(x0 + dx * (s0 + (s1 - s0) * u) + ox), _snap(y0 + dy * (s0 + (s1 - s0) * u) + oy)
                assets.draw_rect_color(x - 3, y - hw // 2, 6, hw, (255, 255, 255), min(1.0, 1.2 * k))


class Pipe:
    IMPACT = 'impact_pipe'          # 명중할 때 적 피격음 위에 겹치는 무기 소리 (11/21 계획 1-7). 사슬은 갈고리 소리가 따로 있다
    # v7 효과음 v3: 철파이프는 공격 종류마다 다른 타격음 (hit_kind)
    PIPE_IMPACTS = {'finisher': 'impact_pipe_heavy', 'dash': 'impact_pipe_dash', 'air': 'impact_pipe_air',
                    'plunge': 'impact_pipe_plunge'}
    hit_kind = 'normal'
    quiet_frame = False
    quiet_ring = None                # quiet 큰 타격의 고리 색 (None = 주인공 구간 색). B1-fix 원형의 검 강화 기술은 단계 색
    blast_sheet = 'haze-blast'       # 강화 폭발(_blast)의 그림. B1-fix 원형의 검 강화 기술은 잠깐 None (자기 시트가 그린다)             # B1: True인 동안 강화 타격이어도 임팩트 프레임(흰 실루엣)을 띄우지 않는다 (원형의 검 폭풍 중간 타)
    name = '철파이프'
    weapon_id = 'pipe'
    form_state = None            # v8 무기 형태의 진행 중인 동작 (src/forms.py). 없으면 None
    heavy = False                # 철파이프 '중량 타격'을 모으는 중
    jab, jab_left = 0, 0.0       # 건틀릿 '연타'의 잽 번호와 이어지는 시간
    base_damage = config.PIPE_DAMAGE
    enh2_blurred = False         # W-D: 이번 강화 2단계 대시 공격이 블러를 이미 띄웠는가 (한 공격에 한 번)
    s2_struck = ()               # W-D: 2단계 평타 첫 타(올려베기)에 맞은 적들 (내려찍기 때 블러 자리)

    def __init__(self, owner):
        self.owner = owner
        self.cooldown_max = 0.3   # 지금 쿨타임의 처음 길이 (재충전 바 표시용)
        self.combo = 0            # 지금까지 이어 친 횟수 (1~3)
        self.cooldown = 0.0       # 다음 공격까지 남은 시간
        self.combo_left = 0.0     # 이 시간이 지나면 연타가 끊긴다
        self.last_kind = None     # 마지막으로 나간 공격 종류 (pipe / dash / spin / plunge)
        self.last_enhanced = False   # 그 공격이 강화 일격이었는가
        self.level = 0               # 지금 나가는 공격에 쓰인 강화 단계 (0 = 강화 없음, 1~2, 3은 궁극기)
        self.followup = None         # (남은 시간, 할 일): 이어지는 둘째 타 (철파이프 2단계 내려찍기)
        self.pass_hit = set()        # 대시 v2: 이번 대시 베기로 지나가며 이미 벤 적

    def update(self, dt):
        self.cooldown = max(0.0, self.cooldown - dt)
        import forms
        forms.tick_combo(self, dt)
        forms.update(self, dt)                               # v8 무기 형태: 모으는 중·이어치기·갈고리 이동
        p = self.owner
        if p.state == 'DASH' and p.dash_strike_queued:      # 대시 v2: 대시 중 눌렀으면 지나가는 순간 벤다
            self._dash_pass()
        if self.followup is not None:
            left, action = self.followup
            left -= dt
            if left <= 0:
                self.followup = None
                action()
            else:
                self.followup = (left, action)
        if self.combo_left > 0:
            self.combo_left = max(0.0, self.combo_left - dt)
            if self.combo_left == 0:
                self.combo = 0

    @property
    def ready(self):
        return self.cooldown <= 0

    # ----- 내려놓기·방 옮기기 (F1 코드 검토 1-1·1-11) -----
    def on_put_away(self):
        """다른 무기로 바꿨다: 이어지는 둘째 타(followup)를 버린다. 남겨 두면 한참 뒤 다시 들 때 입력 없이 내려쳤다.
        무기마다 덧붙이는 정리(사슬 갈고리·건틀릿 돌진)는 자식 클래스가 이것을 부르고 더한다."""
        self.followup = None

    def on_room_change(self):
        """방을 옮긴다 (Player.on_room_change가 이펙트 층을 비우기 전에 든 무기·넣어 둔 무기 모두에 부른다).
        이펙트와 함께 지워질 동작(휘두르기·갈고리·돌진·형태 동작)을 끊는다."""
        import forms
        forms.cancel(self)
        self.on_put_away()

    # ----- 어떤 공격인가 -----
    def current_kind(self):
        p = self.owner
        if p.dash_window > 0:
            return 'dash'
        if not p.on_ground and p.state in ('JUMP', 'FALL'):
            return 'plunge' if p.aim_vector()[1] < config.PLUNGE_AIM else 'spin'
        return 'pipe'

    def try_attack(self):
        """공격을 시도한다. 공격했으면 True."""
        if not self.ready or getattr(self, 'form_state', None) is not None:    # 형태의 동작(모으는 중 등)이 진행 중이면 받지 않는다
            return False
        if self._try_ultimate():
            return True
        kind = self.current_kind()
        import forms
        if kind == 'pipe' and forms.active(self) and not self.owner.gauge.enhanced:    # v8 형태 '중량 타격'
            return forms.pipe_attack(self)
        enhanced = self._take_level()
        self.last_kind, self.last_enhanced = kind, enhanced
        getattr(self, '_attack_' + kind)(enhanced)
        return True

    # ----- 강화 단계 (E 중첩) -----
    def _take_level(self):
        """이번 공격에 쓰는 강화 단계를 정한다. 강화됐으면 True."""
        g = self.owner.gauge
        self.level = g.enhance_level if g.enhanced else 0
        effects.enh_level = max(1, self.level)          # 이번 공격의 강화 이펙트 색 (1 보라·2 금·3 진홍)
        return self.level > 0

    def _enh(self, key):
        """지금 강화 단계(1~2)의 값: 피해 배율·범위·추가 타격·폭발 반지름 (config.ENHANCE_LEVELS)."""
        return config.ENHANCE_LEVELS[max(1, min(self.level, 2))][key]

    def _stack(self):
        """식칼·건틀릿·사슬의 강화 피해에 곱하는 단계 배율."""
        return config.ENHANCE_STACK_MULT.get(max(1, min(self.level, 2)), 1.0)

    def ult_kind(self):
        """궁극기 종류: 대시 중·직후 = dash, 공중 = jump, 그 밖 = basic (철파이프의 공격 종류 규칙과 같다)."""
        p = self.owner
        if p.dash_window > 0:
            return 'dash'
        if not p.on_ground and p.state in ('JUMP', 'FALL'):
            return 'jump'
        return 'basic'

    def _try_ultimate(self):
        """강화 3단계로 공격하면 궁극기가 나간다. 나갔으면 True."""
        g = self.owner.gauge
        if not (g.enhanced and g.enhance_level >= config.ENHANCE_MAX_LEVEL):
            return False
        p = self.owner
        kind = self.ult_kind()
        ax, ay = p.aim_vector()
        self.level = config.ENHANCE_MAX_LEVEL
        effects.enh_level = self.level
        self.last_kind, self.last_enhanced = 'ult_' + kind, True
        wid = self.weapon_id

        def fire():
            game_world.add_object(ULTIMATES[wid](self, kind, ax, ay), game_world.LAYER_EFFECT)
        import cut_in
        import mutations
        face = 1 if ax >= 0 else -1                        # 실루엣은 조준한 쪽을 본다 (검토 반영)
        actor = ('n09_ult', sprites.count('n09_ult'), face, (config.SCREEN_W * 58 // 100, 140), 3)   # 시전 자세 (해방) 3배
        if not (mutations.has(p, 'ult_awaken') and cut_in.play(ULT_DEEP[wid], [actor], ult_name(wid), on_end=fire)):
            fire()                                         # O1 궁극기 각성: 컷인이 끝난 뒤에 나간다 (없으면 바로)
        g.consume_enhance()
        p.ult_pose_left = config.ULT_POSE_TIME             # 시전 자세: 모으기 -> 해방 (사슬만 끝까지 쓴다, 나머지는 자기 동작)
        p.swing_left = p.punch_left = 0.0
        self.cooldown = self.cooldown_max = config.ULT_COOLDOWN
        return True

    # ----- 공통 -----
    def _fx(self, enhanced):
        p = self.owner
        return config.ENHANCED_FX_BY_LEVEL[max(1, min(3, self.level))] if enhanced else config.ZONE_FX[p.gauge.zone]

    def _visible(self, enemy, cx, cy):
        """(cx, cy)에서 적의 몸 어느 한 곳이라도 벽에 안 막히고 보이는가."""
        room = self.owner.room
        if room is None:
            return True
        return any(not room.line_blocked(cx, cy, px, py) for px, py in _enemy_points(enemy))

    def _targets(self, test, origin=None):
        p = self.owner
        cx, cy = origin or p.center
        return [e for e in list(game_world.world[game_world.LAYER_ENEMY])
                if e.alive and test(e) and self._visible(e, cx, cy)]

    def _hit(self, enemy, damage, gain, fx, big=False, color=None, shake=1.0, stop=1.0, blast=False, extra=True, quiet=False):
        """적 하나에게 피해와 모든 맞는 반응(게이지, 불꽃, 숫자, 흔들림, 멈춤)을 준다. 죽였으면 True.
        quiet(W3): 별 섬광·충격 방사선·베기 자국을 빼고 빛 번짐도 줄인다 (검 비처럼 검 자체가 보여야 하는 타격)."""
        p = self.owner
        import combo
        import drama
        snap = _enemy_snap(enemy) if big else None                  # v8 조각 처치: 죽기 직전의 모습
        before = set(id(o) for o in game_world.world[game_world.LAYER_EFFECT]) if big else ()
        with drama.hit_style(big=big or None, color=color or fx['damage_color']):   # 피해 숫자 모양 (픽셀 글꼴, 하나만)
            killed = enemy.take_damage(damage, from_x=p.x, knock=(config.KNOCK_BIG if big else 1.0) * self.knock_mult())
        combo.juggle(enemy)                                          # v8 공중 연타: 떠 있는 적은 맞으면 조금 다시 뜬다
        import impact_frame
        if (fx.get('enhanced') and not self.quiet_frame) or (killed and impact_frame.is_boss(enemy)):   # v8 4-2 임팩트 프레임: 강화 일격·보스 막타
            impact_frame.trigger(p, enemy, p.x, snap)
        if big:
            ecx, ecy = enemy.center
            effects.add_kick(ecx - p.x, ecy - p.center[1], config.KICK_BIG)     # v8 카메라 킥: 공격 방향으로 한 번 밀린다
            if killed and snap is not None and not getattr(enemy, 'BOSS', False):   # v8 조각 처치: 쓰러지는 그림 대신 흩어진다
                for o in list(game_world.world[game_world.LAYER_EFFECT]):
                    if id(o) not in before and type(o).__name__ == 'Corpse':
                        game_world.remove_object(o)
                frame, fx_, fy_, face = snap
                game_world.add_object(Shatter(frame, fx_, fy_, face, 1 if ecx >= p.x else -1), game_world.LAYER_EFFECT)
        if self.IMPACT and not assets.single_layer():              # S6 v1: 11/18처럼 적 쪽 소리 하나만 (무기 쪽을 겹치지 않는다)
            assets.play_sound(self._impact_sound(fx))
        p.gauge.add(gain, 'hit')
        ex, ey = enemy.center
        effects.spawn(fx['spark'], ex, ey, duration=fx['spark_time'])
        rays = config.IMPACT_RAYS['enhanced' if fx.get('enhanced') else p.gauge.zone]
        if quiet:                                        # W3 검 비·검 감옥: 검이 섬광에 가리지 않게 (큰 타격은 주인공 색 고리 하나)
            if big:
                effects.spawn_ring(ex, ey, self.quiet_ring or effects.zone_glow(p))      # 무기 색이 아니라 주인공 구간 색 (B1-fix: 강화 기술은 단계 색)
        elif big:                                        # 강한 공격: 충격 방사선 + X자 베기 자국 두 개 + 퍼지는 고리 + 별 섬광(v8)
            effects.spawn_impact(ex, ey, ex - p.x, ey - p.center[1], rays, fx['damage_color'], big=big)
            effects.spawn_slash_marks(ex, ey, ex - p.x, ey - p.center[1], fx['damage_color'], big=True, count=2)
            effects.spawn_ring(ex, ey, fx['damage_color'])
            effects.spawn_flare(ex, ey, color or effects.zone_glow(p))
        else:                                            # 맞을 때마다 적을 가로지르는 베기 자국 (다단 히트가 하나하나 보이게)
            effects.spawn_impact(ex, ey, ex - p.x, ey - p.center[1], rays, fx['damage_color'], big=big)       # 충격 방사선
            effects.spawn_slash_marks(ex, ey, ex - p.x, ey - p.center[1], fx['damage_color'])
            effects.spawn_flare(ex, ey, color or effects.zone_glow(p), small=True)      # v8: 작은 별 섬광 (대시 화풍)
        effects.request_hit_stop(config.HIT_STOP * stop * fx['stop'])
        effects.spawn_bloom(ex, ey, fx['damage_color'], big=big, strength=(0.9 if big else 0.6) * (0.4 if quiet else 1.0))   # v7 빛 번짐
        p.swing_connected = True                         # 이번 휘두르기가 맞았다: 몸은 젖힘으로 되돌아가지 않는다
        effects.add_trauma(config.SHAKE_HIT * shake * fx['shake'])
        if killed:
            p.gauge.add(p.kill_gain(bool(fx.get('enhanced'))), 'kill')
            effects.add_trauma(config.SHAKE_KILL)
            effects.spawn_kill(ex, ey, ex - p.x, ey - p.center[1], fx['damage_color'])   # v7 처치 연출
        import mutations
        mutations.on_linked_hit(p, enemy, damage, killed)   # v7 연결 갈래: 묶인 적이 나눠 받고, 죽으면 터진다
        mutations.on_hit(p)                              # 변이 '굶주림'
        dash_mark(self, enemy, killed)                   # 대시 v2: 대시 공격이면 표식·대시 회복
        if self.weapon_id == 'chain':
            mutations.on_chain_hit(p, enemy, killed)     # W3 '꿰는 표식'
        import combo
        combo.on_hit(self, enemy, killed)                # v8 두 무기 조합: 각인을 남기거나, 다른 무기의 각인을 격발
        if fx.get('enhanced'):
            mutations.on_enhanced_hit(p, enemy, damage)  # 변이 '파문'
        if blast:
            self._blast(enemy)
        if not extra:                                    # 식칼·건틀릿은 구간 효과가 발사 수·크기로 따로 있다
            return killed
        extra = max(config.EXTRA_HITS.get(p.gauge.zone, 0), self._enh('extra') if fx.get('enhanced') else 0)
        if extra and not killed:                         # 타수 증가: 첫 타격 뒤에 작은 추가 타격이 이어진다
            game_world.add_object(ExtraHits(p, enemy, damage * config.EXTRA_HIT_RATIO, fx, extra, big), game_world.LAYER_EFFECT)
        return killed

    def knock_mult(self):
        """적을 미는 힘 배율 (v7 건틀릿 '밀어내기')."""
        return 1.0

    def _impact_sound(self, fx):
        """무기 쪽 타격음: 강화면 단계 소리, 철파이프는 공격 종류(1·2타·마무리·이동·공중·찍기)마다, 그 밖은 무기 소리."""
        if fx.get('enhanced'):
            return f'impact_enh{max(1, min(3, self.level))}'
        if self.IMPACT == 'impact_pipe':
            return self.PIPE_IMPACTS.get(self.hit_kind, self.IMPACT)
        return self.IMPACT

    def _swing_sound(self, kind, enhanced):
        """휘두르는 소리 (v7 효과음 v3): 강화는 단계 소리, 페이드는 힘 빠진 소리, 각성·위험은 공격 소리 위에 색 소리를 겹친다.
        S6 v1: 11/18처럼 구간 소리 하나 (강화면 swing_enhanced). 겹치는 색 소리(accent_*)는 내지 않는다."""
        if assets.single_layer():
            zone = self.owner.gauge.zone
            assets.play_sound(config.ENHANCED_FX['sound'] if enhanced else config.ZONE_FX.get(zone, config.ZONE_FX['NORMAL'])['sound'])
            return
        if enhanced:
            assets.play_sound(f'swing_enh{max(1, min(3, self.level))}')
            return
        zone = self.owner.gauge.zone
        if zone == 'FADE':
            assets.play_sound('swing_fade')
            return
        assets.play_sound(kind)
        if zone in ('AWAKE', 'CRITICAL'):
            assets.play_sound('accent_' + zone.lower())

    def _damage(self, mult):
        p = self.owner
        import mutations
        return self.base_damage * p.gauge.zone_multipliers()['attack'] * p.attack_bonus * mult * mutations.damage_mult(p)

    def _weak(self):
        """약해진 상태(페이드)인가. 이때는 모든 공격의 범위가 줄고 대시·점프 공격의 추가 배율이 사라진다."""
        return self.owner.gauge.zone in ('FADE', 'DEAD')

    def _reach(self):
        return config.FADE_REACH if self._weak() else 1.0      # v8: 연타 '긴 손잡이'(사거리)는 '검기'로 바뀌었다

    def _special(self, mult):
        """대시·점프·내려찍기의 추가 피해 배율. 페이드에서는 기본 공격과 같은 1.0."""
        return 1.0 if self._weak() else mult

    @staticmethod
    def _segment_hit(enemy, x0, y0, dx, dy, length, half_width):
        """(x0, y0)에서 단위 방향 (dx, dy)로 length만큼 뻗은 직선(반폭 half_width)이 적의 충돌 박스에 닿는가 (관통 판정)."""
        left, bottom, right, top = enemy.rect()
        steps = max(2, int(length // 20))
        for i in range(steps + 1):
            x, y = x0 + dx * length * i / steps, y0 + dy * length * i / steps
            if left - half_width <= x <= right + half_width and bottom - half_width <= y <= top + half_width:
                return True
        return False

    def _finish(self, enhanced):
        if enhanced:
            self.owner.gauge.consume_enhance()          # 강화는 한 번뿐: 쓴 순간 준비가 끝난다

    # ----- W-A 공통 차징 공격 (2026-11-29, src/charge.py가 부른다) -----
    def hold_repeats(self):
        """누르고 있으면 평타가 이어지는가 (그때는 차징하지 않는다). 기본은 아니다: 누르고 있기 = 차징."""
        return False

    def charge_plunge(self):
        """점프 차징: 곧장 아래로 내리찍는다 (네 무기 공통 동작). 착지는 charge_land."""
        import charge
        self.cooldown = self.cooldown_max = config.CHARGE_COOLDOWN
        charge.start_dive(self.owner)

    def charge_land(self, x, y):
        """점프 차징이 땅에 닿았다: 착지 자리 둘레(CHARGE_PLUNGE[무기]['radius'])를 친다. 무기마다 덧붙이는 것이 다르다."""
        p = self.owner
        spec = config.CHARGE_PLUNGE[self.weapon_id]
        fx = self._fx(False)
        color = fx['damage_color']
        self.hit_kind = 'plunge'
        radius = spec['radius'] * self._reach()
        damage = self._damage(spec['mult'])
        cy = y + config.PLAYER_HB_H / 2
        hit = []
        for e in self._targets(lambda e: self._within(e, x, cy, radius), origin=(x, cy)):
            self._hit(e, damage, config.GAIN_HIT, fx, big=True, shake=1.4, stop=1.4, extra=False)
            hit.append(e)
        self._plunge_fx(x, y, cy, radius, color)
        effects.add_trauma(config.SHAKE_FINISHER)
        assets.play_new('charge_land', 'swing_critical')    # W-F: 점프 차징 착지 (예전 묶음은 위험 구간 휘두르기 소리)
        p.swing_left = min(p.swing_left, p.swing_total * 0.35)
        return hit

    def _plunge_fx(self, x, y, cy, radius, color):
        """점프 차징 착지의 그림 (Y3: 무기마다 다르다. 판정·피해는 charge_land). 철파이프는 앞뒤로 갈라지는 바닥 균열·튀는 돌 조각·
        먼지 파도(plunge-pipe, 회백·청), 그 밖의 무기(사슬)는 예전 공통 그림(바닥 충격·고리)."""
        if self.weapon_id == 'pipe':
            effects.spawn('plunge-pipe', x, y)
            effects.spawn_bloom(x, cy, config.Y3_EXEC_COLORS['pipe'], big=True, life=0.2, strength=0.8)
            effects.add_kick(0, -1, 8)                                  # 내려친 쪽으로 화면이 눌린다
            assets.play_new('charge_land_pipe')                         # K2: 바닥 균열·돌 조각 (공통 착지 소리 위에, 예전 묶음은 조용히)
            return
        effects.spawn('quake-blast', x, y, duration=0.4)
        effects.ground_slam(x, y, power=1.5, color=color)
        effects.spawn_ring(x, cy, color, radius_max=int(radius * 1.2), life=0.24)
        effects.spawn_bloom(x, cy, color, big=True, life=0.2, strength=0.9)

    def dive_tick(self, t, dt):
        """점프 차징으로 떨어지는 동안 매 프레임 (charge._tick_dive). 기본은 아무것도 안 한다 (쌍권총은 아래로 난사 연출)."""

    def dash_execution(self, enemy):
        """대시 표식 3개 처형 객체 (dash_mark가 부른다). Y3: 철파이프는 금속 섬광, 쌍권총·건틀릿은 각자 덮어쓴다, 그 밖(사슬)은 공통."""
        return PipeExecution(self, enemy) if self.weapon_id == 'pipe' else DashExecution(self, enemy)

    def charge_attack(self):
        """철파이프 지상 차징: 두 손으로 들어 크게 내려치는 일격 (2단계 내려찍기 그림 재사용). 앞 부채꼴을 넓게, 바닥 충격."""
        p = self.owner
        ax, _ = p.aim_vector()
        side = 1 if ax >= 0 else -1
        self.combo = 0
        p.start_swing(side * 0.7, -0.6)
        p.set_swing_style(3, side)
        p.swing_dir = 's2slam'                           # 두 손 들고 뜸 -> 45도 -> 바닥 타격 (Codex T24)
        p.swing_total = p.swing_left = config.STAGE2_SLAM_POSE
        if not assets.play_new('charge_pipe', borrow=False):        # W-F: 들어 올리는 소리 (예전 묶음은 3타 휘두르기 그대로)
            self._swing_sound('swing_3', False)
        self.cooldown = self.cooldown_max = config.CHARGE_COOLDOWN + config.STAGE2_SLAM_FRAMES[1]
        self.followup = (config.STAGE2_SLAM_FRAMES[1], lambda: self._charge_smash(side))

    def _charge_smash(self, side):
        p = self.owner
        if p.state == 'DEAD':
            return
        cx, cy = p.center
        fx = self._fx(False)
        self.hit_kind = 'finisher'
        effects.spawn('quake-blast', p.x + side * 150, p.y, duration=0.4)
        effects.ground_slam(p.x + side * 150, p.y, power=1.3, color=fx['damage_color'])
        effects.add_trauma(config.SHAKE_FINISHER * 1.2)
        assets.play_new('charge_pipe_smash')                         # W-F: 바닥을 내려찍는 쾅 (예전 묶음은 맞을 때 소리뿐)
        damage = self._damage(config.CHARGE_PIPE['mult'])
        scale = config.CHARGE_PIPE['reach'] * self._reach()
        for enemy in self._targets(lambda e: self._in_arc(e, cx, cy, side, -0.3, scale=scale)):
            self._hit(enemy, damage, config.PIPE_FINISHER_GAIN, fx, big=True, shake=1.8, stop=1.8, extra=False)
    def _enh2_blur(self, enemies):
        """W-D (2026-11-29 사용자 "강화 공격 2타로 공격시 블러 효과 나오도록. 점프공격, 기본공격, 대시공격에도 적용"):
        철파이프 E 강화 2단계 공격이 적을 맞히면 블러(BlurSmear) 한 번. 맞은 적들의 가운데에서 가로로 번진다.
        자주 나는 공격이라 큰 마무리 블러보다 짧고 좁게, 주인공 잔상 없이. 헛스윙·다른 무기·'번쩍임 줄이기'면 없다."""
        import options
        if (self.weapon_id != 'pipe' or self.level != 2 or not enemies or not config.PIPE_ENH2_BLUR
                or options.reduce_flash):
            return
        spots = [e.center for e in enemies]
        x = sum(s[0] for s in spots) / len(spots)
        y = sum(s[1] for s in spots) / len(spots)
        near = sorted(enemies, key=lambda e: abs(e.x - x))[:FinisherCut.MAX_VICTIMS]
        snaps = [s for s in (_enemy_snap(e) for e in near) if s]        # 맞은 적이 가로로 번졌다 모인다 (처형 블러와 같은 그림)
        effects.spawn_blur(x, y, config.ENHANCE_LEVEL_COLOR[2], None, victims=snaps, centers=[e.center for e in near],
                           life=config.PIPE_ENH2_BLUR_LIFE, reach=config.PIPE_ENH2_BLUR_REACH)
        assets.play_new('pipe_enh2_blur')                            # W-F: 블러가 번지는 쉬이익 (예전 묶음은 조용히)

    # ----- 기본 공격 (3연타, 강화되면 X자 일격) -----
    def _attack_pipe(self, enhanced):
        p = self.owner
        ax, ay = p.aim_vector()
        cx, cy = p.center
        fx = self._fx(enhanced)                          # 게이지 구간(또는 강화)에 따라 모양·색·반응이 다르다
        p.start_swing(ax, ay)                            # 철파이프를 든 공격 자세
        effects.spawn_smear(('n09_swing_' + p.swing_dir, 2), p.x, p.y, p.face_dir, (ax, ay), enhanced)   # 휘두르는 몸의 잔상
        variant, flip = effects.slash_variant(ax, ay)
        if enhanced and self.level >= 2:
            self._stage2_rise(ax, ay)
            return
        if enhanced:
            self.combo = 0
            self._swing_sound('swing_3', True)
            p.set_swing_style(3, ax)                     # 강화 일격은 3타처럼 크게 끌어 내딛는다
            p.swing_anim = 'n09_e1'                      # 공격 v3: X베기
            self.cooldown = config.ENHANCE_STRIKE_COOLDOWN
            effects.spawn(fx['slash'], cx, cy, flip=flip, duration=0.24, variant=variant)
            effects.add_trauma(config.SHAKE_FINISHER)
            damage = self._damage(self._enh('damage'))
            scale = self._reach() * self._enh('reach') / config.ENHANCE_REACH_MULT
            for enemy in self._targets(lambda e: self._in_arc(e, cx, cy, ax, ay, enhanced=True, scale=scale)):
                self._hit(enemy, damage, config.PIPE_FINISHER_GAIN, fx, big=True, shake=2.0, stop=2, blast=True)
            self._finish(True)
            return
        import mutations
        frenzy = mutations.has(p, 'combo_evo') and self.weapon_id == 'pipe'    # v7 진화 '난타': 4·5타가 생긴다
        self.combo = self.combo % (5 if frenzy else 3) + 1
        if self.combo == 5:
            self._frenzy_spin(fx)
            return
        finisher = self.combo == 3
        style = 2 if self.combo == 4 else self.combo     # 4타는 2타처럼 빠른 사선
        self.hit_kind = 'finisher' if finisher else 'normal'
        self._swing_sound(f'swing_{style}', False)
        p.set_swing_style(style, ax)                     # 1타·2타·3타마다 자세 시간과 내딛기가 다르다
        self.cooldown = self.cooldown_max = config.PIPE_COOLDOWN[style - 1] * mutations.attack_speed_mult(p)   # v7 '손목 풀기'
        self.combo_left = self.cooldown + config.PIPE_COMBO_WINDOW
        shape = None                                     # 공격 v3: 그림에 맞춘 모양 (1타 가로 = 납작한 호, 3타 올려베기 = 올라가는 호)
        if p.swing_dir == 'side' and self.combo == 1:
            shape = 'flat'
        elif finisher and p.swing_dir in ('side', 'up', 'upfwd'):
            shape = 'rise'
        lift_y = config.FLAT_SLASH_LIFT if shape == 'flat' else 0     # 납작한 호는 아래 반쪽이라 허리 높이로 올린다
        effects.spawn(effects.slash_sheet(p.gauge.zone, finisher, shape=shape), cx, cy + lift_y, flip=flip, duration=0.22,
                      variant=variant)
        mult = config.PIPE_FINISHER_MULT if finisher else (mutations.FRENZY_MULT[0] if self.combo == 4 else 1.0)
        damage = self._damage(mult) * mutations.pipe_damage_mult(p, finisher=finisher, air=not p.on_ground)   # v7 '마무리'·'낙차'
        gain = config.PIPE_FINISHER_GAIN if finisher else config.GAIN_HIT
        lift = p.on_ground and p.swing_dir in ('up', 'upfwd') and mutations.has(p, 'air_lift')
        color = config.DAMAGE_COLOR_FINISHER if finisher else None
        struck = self._targets(lambda e: self._in_arc(e, cx, cy, ax, ay, scale=self._reach()))
        if finisher and self.weapon_id == 'pipe' and mutations.has(p, 'combo_wave'):     # v8 연타 '검기': 3타가 앞으로 날아간다
            game_world.add_object(SwordWave(self, cx, cy, ax, ay, damage * mutations.COMBO_WAVE[0], struck),
                                  game_world.LAYER_EFFECT)
        for enemy in struck:
            self._hit(enemy, damage, gain, fx, big=finisher, color=color,
                      shake=config.SHAKE_FINISHER / config.SHAKE_HIT if finisher else 1.0, stop=2 if finisher else 1)
            if lift and getattr(enemy, 'alive', False) and not getattr(enemy, 'BOSS', False):
                import combo
                combo.launch(enemy, mutations.LIFT_VY)                               # v7 '띄우기': 높이
            elif finisher and shape == 'rise' and p.on_ground:
                import combo
                combo.launch(enemy, config.JUGGLE_RISE)                              # v8: 3타 올려베기는 적을 띄운다 (공중 연타의 시작)
            if not p.on_ground:
                mutations.on_air_hit(p)                                              # v7 '체공'

    # ----- v7 진화 '난타' 5타: 몸 둘레를 한 바퀴 도는 회전 베기 (흰 원형 궤적) -----
    def _frenzy_spin(self, fx):
        import mutations
        p = self.owner
        cx, cy = p.center
        ax, _ay = p.aim_vector()
        self.hit_kind = 'finisher'
        self._swing_sound('swing_3', False)
        p.set_swing_style(3, ax)
        p.swing_anim = 'n09_air2'                        # 반원 휘두르기 그림을 땅에서도 쓴다
        p.lunge_vx = 0.0                                 # 제자리에서 돈다
        self.cooldown = self.cooldown_max = config.PIPE_COOLDOWN[2] * mutations.attack_speed_mult(p)
        self.combo_left = self.cooldown + config.PIPE_COMBO_WINDOW
        reach = config.PIPE_REACH * mutations.FRENZY_REACH * self._reach()
        effects.spawn(effects.special_sheet('spin', False)[0], cx, cy, duration=0.26)
        effects.spawn_ring(cx, cy, FRENZY_COLOR, radius_max=int(reach), life=0.24)
        effects.add_trauma(config.SHAKE_FINISHER)
        damage = self._damage(mutations.FRENZY_MULT[1])
        for enemy in self._targets(lambda e: self._within(e, cx, cy, reach)):
            self._hit(enemy, damage, config.PIPE_FINISHER_GAIN, fx, big=True, color=FRENZY_COLOR,
                      shake=config.SHAKE_FINISHER / config.SHAKE_HIT, stop=2)

    # ----- v7 진화 '낙뢰 내려찍기': 내려찍고 땅에 닿는 순간 번개 기둥과 충격파 -----
    def bolt_strike(self):
        import mutations
        p = self.owner
        radius, mult, lift = mutations.BOLT
        cx, cy = p.center
        fx = self._fx(False)
        effects.spawn('bolt-pillar', p.x, p.y)                 # 하늘에서 꽂히는 번개 (구운 시트)
        effects.ground_slam(p.x, p.y, power=1.1, color=BOLT_COLOR)
        effects.spawn_ring(p.x, p.y + 20, BOLT_COLOR, radius_max=radius, life=0.3)
        effects.add_trauma(config.SHAKE_FINISHER)
        assets.play_sound('impact_pipe_plunge')
        damage = self._damage(mult) * mutations.pipe_damage_mult(p, air=True)
        bowl = mutations.has(p, 'duo_bolt_bowl')          # v8 합성 '볼링 내려찍기': 띄우는 대신 옆으로 날려 다른 적을 들이받게
        for enemy in self._targets(lambda e: self._within(e, p.x, cy, radius)):
            self._hit(enemy, damage, config.GAIN_HIT, fx, big=True, color=BOLT_COLOR, shake=1.2, extra=False)
            if not getattr(enemy, 'alive', False) or getattr(enemy, 'BOSS', False):
                continue
            if bowl:
                side = 1 if enemy.x >= p.x else -1
                weight = config.ENEMY_WEIGHT.get(getattr(enemy, 'kind', ''), 1.0)
                game_world.add_object(Fling(self, enemy, damage, side * mutations.DUO_BOWL / weight), game_world.LAYER_EFFECT)
            else:
                enemy.vy = max(getattr(enemy, 'vy', 0.0), lift)

    # ----- v7 진화 '섬광 베기': 대시 공격이 지난 직선을 잠시 뒤 번쩍이며 다시 벤다 -----
    def flash_strike(self, path, half, damage, net=False):
        import mutations
        x0, y0, x1, y1 = path
        length = math.hypot(x1 - x0, y1 - y0)
        if length < 8:
            return
        dx, dy = (x1 - x0) / length, (y1 - y0) / length
        fx = self._fx(False)
        effects.spawn_path_slash(x0, y0, x1, y1, True)
        effects.spawn_bloom((x0 + x1) / 2, (y0 + y1) / 2, FLASH_COLOR, big=True)
        effects.add_trauma(config.SHAKE_FINISHER * 0.6)
        assets.play_sound('swing_dash')
        hit = []
        for enemy in list(game_world.world[game_world.LAYER_ENEMY]):
            if not enemy.alive or not self._segment_hit(enemy, x0, y0, dx, dy, length, half):
                continue
            ex, ey = enemy.center
            t = max(0.0, min(length, (ex - x0) * dx + (ey - y0) * dy))
            if not self._visible(enemy, x0 + dx * t, y0 + dy * t):
                continue
            self._hit(enemy, damage, config.GAIN_HIT, fx, big=True, color=FLASH_COLOR, shake=1.0, extra=False)
            hit.append(enemy)
        if net and len(hit) >= 2:                        # 합성 '그물 베기': 벤 적을 모두 그물로 묶는다
            mutations.bind(self.owner, hit, mutations.NET_SIZE)

    # ----- 철파이프 2단계: 올려베기 -> 내려찍기 (11/20) -----
    def _stage2_rise(self, ax, ay):
        """첫 타: 앞을 위로 쳐올린다. 맞은 땅 위 적은 살짝 뜬다. 이어서 내려찍기를 예약한다."""
        p = self.owner
        cx, cy = p.center
        fx = config.ENHANCED_FX_BY_LEVEL[2]             # 2단계: 금색
        side = 1 if ax >= 0 else -1
        self.combo = 0
        p.start_swing(side * 0.45, 0.9)
        p.set_swing_style(2, side)
        p.swing_dir = 's2rise'                           # 전용 그림 (Codex T24): 웅크림 -> 앞 수평 -> 머리 위
        p.swing_total = p.swing_left = config.STAGE2_SLAM_DELAY + 0.01   # 세 장이 내려찍기 전에 모두 보이게
        self.cooldown = config.ENHANCE_STRIKE_COOLDOWN + config.STAGE2_SLAM_DELAY
        variant, flip = effects.slash_variant(side * 0.45, 0.9)
        effects.spawn(fx['slash'], cx, cy + 30, flip=flip, duration=0.2, variant=variant)
        damage = self._damage(config.STAGE2_RISE_MULT)
        scale = self._enh('reach') / config.ENHANCE_REACH_MULT
        self.s2_struck = self._targets(lambda e: self._in_arc(e, cx, cy, side, 0.35, enhanced=True, scale=scale))
        for enemy in self.s2_struck:
            self._hit(enemy, damage, config.GAIN_HIT, fx, shake=1.2, extra=False)
            if enemy.alive and getattr(enemy, 'pullable', True) and getattr(enemy, 'on_ground', False):
                enemy.vy = max(getattr(enemy, 'vy', 0.0), config.STAGE2_RISE_HOP)
        self.followup = (config.STAGE2_SLAM_DELAY, lambda: self._stage2_slam(side))
        self._finish(True)                               # 강화 단계는 지금 쓴다 (둘째 타 사이에 E를 눌러도 쌓이지 않게)

    def _stage2_slam(self, side):
        """둘째 타의 시작: 두 손으로 들고 뛰어올라 내리친다 (그림 1·2번). 피해는 파이프가 바닥에 닿는 3번에서."""
        p = self.owner
        if p.state == 'DEAD':
            return
        p.start_swing(side * 0.7, -0.6)
        p.set_swing_style(3, side)
        p.swing_dir = 's2slam'                           # 전용 그림 (Codex T24): 두 손 들고 뜸 -> 45도 -> 바닥 타격
        p.swing_total = p.swing_left = config.STAGE2_SLAM_POSE
        assets.play_sound('swing_enh2')
        self.followup = (config.STAGE2_SLAM_FRAMES[1], lambda: self._stage2_impact(side))

    def _stage2_impact(self, side):
        """파이프가 바닥에 닿는 순간: 바닥 충격과 큰 피해."""
        p = self.owner
        if p.state == 'DEAD':
            return
        cx, cy = p.center
        fx = config.ENHANCED_FX_BY_LEVEL[2]             # 2단계: 금색
        assets.play_sound('swing_critical')
        effects.spawn('quake-blast', p.x + side * 150, p.y, duration=0.4)
        effects.add_trauma(config.SHAKE_FINISHER * 1.3)
        effects.ground_slam(p.x + side * 150, p.y, power=1.2, color=fx['damage_color'])   # v7 땅 강타
        self.level = 2
        damage = self._damage(config.STAGE2_SLAM_MULT)
        scale = self._enh('reach') / config.ENHANCE_REACH_MULT * config.STAGE2_SLAM_REACH
        slammed = self._targets(lambda e: self._in_arc(e, cx, cy, side, -0.3, enhanced=True, scale=scale))
        for enemy in slammed:
            self._hit(enemy, damage, config.PIPE_FINISHER_GAIN, fx, big=True, shake=2.0, stop=2, blast=True)
        self._enh2_blur(slammed or list(self.s2_struck))    # W-D: 두 타 중 하나라도 맞았으면 내려찍는 순간 블러 한 번
        self.s2_struck = ()

    def _blast(self, hit):
        """강화된 공격에 맞은 적 주위로 안개 폭발이 퍼져 주변 적에게 피해를 준다 (벽 너머에는 닿지 않는다)."""
        p = self.owner
        bx, by = hit.center
        if self.blast_sheet:                             # B1-fix: 원형의 검 강화 기술은 자기 시트가 폭발을 그린다 (None)
            effects.spawn(self.blast_sheet, bx, by, duration=0.45)
        effects.add_trauma(config.SHAKE_FINISHER)
        for other in list(game_world.world[game_world.LAYER_ENEMY]):
            if other.alive and other is not hit:
                ox, oy = other.center
                if math.hypot(ox - bx, oy - by) <= self._enh('blast') and (
                        p.room is None or not p.room.line_blocked(bx, by, ox, oy)):
                    if other.take_damage(config.ENHANCE_BLAST_DAMAGE, from_x=bx):
                        p.gauge.add(p.kill_gain(), 'kill')

    # ----- 대시 평타: 지나온 경로를 한 줄로 베는 직선 베기 (관통) -----
    def _attack_dash(self, enhanced):
        p = self.owner
        self.cooldown = config.ENHANCE_STRIKE_COOLDOWN if enhanced else config.DASH_STRIKE_COOLDOWN
        self.hit_kind = 'dash'
        self._swing_sound('swing_dash', enhanced)
        self.enh2_blurred = False                        # W-D: 이번 대시 공격의 블러는 아직
        if p.state == 'DASH':                            # 대시 중: 지금부터 지나가는 적을 그 순간 벤다 (대시 v2)
            p.dash_strike_queued = True
            p.dash_strike_enhanced = enhanced
            self.pass_hit = set()
            p.start_dash_cut()
            self._dash_pass()
            if enhanced:
                p.gauge.consume_enhance()                # 강화는 이 대시 평타에 쓰인다
            return
        self.pass_hit = set()
        self.resolve_dash_strike(enhanced)               # 막 끝난 직후: 지나온 길을 한 번에 벤다

    @property
    def dash_color(self):
        """이번 대시 공격의 색: 강화 일격이면 강화 단계 색, 아니면 게이지 구간 색."""
        if self.owner.dash_strike_enhanced or self.owner.gauge.enhanced:
            return config.ENHANCE_LEVEL_COLOR[max(1, min(3, self.level or self.owner.gauge.enhance_level))]
        return config.ZONE_GLOW.get(self.owner.gauge.zone, config.ZONE_GLOW['NORMAL'])

    def _dash_strike_stats(self, enhanced):
        """대시 평타의 (반폭, 피해, 이펙트)."""
        import mutations
        half = (self._enh('half') if enhanced else config.DASH_STRIKE_HALF_WIDTH) * self._reach()
        pipe = self.weapon_id == 'pipe'                                          # W3: 철파이프 갈래는 철파이프 대시 공격에만
        if pipe and mutations.has(self.owner, 'dashcut_wide'):
            half *= mutations.DASHCUT_WIDE                                       # v7 '넓은 궤적'
        damage = self._damage(self._enh('damage') if enhanced else self._special(config.DASH_STRIKE_MULT))
        if pipe:
            damage *= mutations.pipe_damage_mult(self.owner, dash=True)           # v7 '돌진 베기'
        return half, damage, self._fx(enhanced)

    def _dash_cut_one(self, enemy, x0, y0, dx, dy, length, damage, fx, enhanced):
        """대시 경로 위 적 하나를 벤다 (벽 너머는 제외). 벴으면 True."""
        ex, ey = enemy.center
        t = max(0.0, min(length, (ex - x0) * dx + (ey - y0) * dy))       # 경로에서 이 적에 가장 가까운 지점
        if not self._visible(enemy, x0 + dx * t, y0 + dy * t):
            return False
        self.pass_hit.add(id(enemy))
        self._hit(enemy, damage, config.PIPE_FINISHER_GAIN if enhanced else config.GAIN_HIT, fx, big=enhanced,
                  shake=1.8 if enhanced else 1.2, blast=enhanced)
        if enhanced and not self.enh2_blurred and self.weapon_id == 'pipe' and self.level == 2:
            self.enh2_blurred = True                                          # W-D: 처음 벤 적에서 블러 한 번 (지나가며 여럿 베도 한 번)
            self._enh2_blur([enemy])
        effects.spawn_slash_marks(ex, ey, dx, dy, (255, 255, 255), big=True)   # 지나가며 긋는 큰 베기 자국
        variant, flip = effects.slash_variant(dx, dy)
        sheet = (('pipe-slash-enhanced' + effects.enh_suffix()) if enhanced else
                 {'NORMAL': 'pipe-slash-awake', 'DEAD': 'pipe-slash-fade', 'OVERLOAD': 'pipe-slash-critical'}.get(
                     self.owner.gauge.zone, config.ZONE_FX[self.owner.gauge.zone]['slash']))
        effects.spawn(sheet, ex - dx * 40, ey - dy * 40, flip=flip, duration=0.26, variant=variant)   # 적을 감싸는 큰 초승달 (구간·강화 색)
        effects.spawn_flare(ex, ey, self.dash_color)                           # 별 섬광 + 큰 빛 (구간·강화 색, 위험은 레드)
        return True

    def _dash_pass(self):
        """대시하는 동안: 출발점에서 지금까지 지나온 길에 들어온 적을 그 순간 벤다 (한 적에 한 번)."""
        p = self.owner
        x0, y0 = p.dash_origin
        x1, y1 = p.center
        length = math.hypot(x1 - x0, y1 - y0)
        if length < 8:
            return
        dx, dy = (x1 - x0) / length, (y1 - y0) / length
        half, damage, fx = self._dash_strike_stats(p.dash_strike_enhanced)
        for enemy in list(game_world.world[game_world.LAYER_ENEMY]):
            if enemy.alive and id(enemy) not in self.pass_hit and self._segment_hit(enemy, x0, y0, dx, dy, length, half):
                self._dash_cut_one(enemy, x0, y0, dx, dy, length, damage, fx, p.dash_strike_enhanced)

    def resolve_dash_strike(self, enhanced, path=None):
        """대시가 지나온 직선(시작 -> 끝)에 있는 적을 모두 벤다. 시야가 벽에 막힌 적은 제외한다."""
        p = self.owner
        path = path or p.last_dash_path
        if path is None:
            self._finish(enhanced)
            return
        x0, y0, x1, y1 = path
        length = math.hypot(x1 - x0, y1 - y0)
        if length < 8:
            self._finish(enhanced)
            return
        dx, dy = (x1 - x0) / length, (y1 - y0) / length
        if self.owner.state != 'DASH':
            self.owner.start_dash_cut()                                   # 공격 v3: 낮은 돌진 가로 베기 자세
        import mutations
        half, damage, fx = self._dash_strike_stats(enhanced)
        if enhanced:                                                      # 강화만 단계 색 궤적 (보통은 붉은 DashStreak, 대시 v2)
            effects.spawn_path_slash(x0, y0, x1, y1, enhanced)
        for enemy in list(game_world.world[game_world.LAYER_ENEMY]):       # 지나가며 아직 못 벤 적 (대시 v2)
            if (enemy.alive and id(enemy) not in self.pass_hit and
                    self._segment_hit(enemy, x0, y0, dx, dy, length, half)):
                self._dash_cut_one(enemy, x0, y0, dx, dy, length, damage, fx, enhanced)
        self.pass_hit = set()
        if enhanced:
            effects.add_trauma(config.SHAKE_FINISHER)
        if mutations.has(self.owner, 'dashcut_evo') and self.weapon_id == 'pipe':    # v7 진화 '섬광 베기'
            delay, mult, wide = mutations.FLASH
            game_world.add_object(DelayedFlash(self, (x0, y0, x1, y1), half * wide, damage * mult, delay,
                                               mutations.has(self.owner, 'duo_flash_net')), game_world.LAYER_EFFECT)
        self._finish(enhanced)

    # ----- 점프 평타: 회전 베기 / 내려찍기 -----
    def _attack_spin(self, enhanced):
        p = self.owner
        self.cooldown = config.ENHANCE_STRIKE_COOLDOWN if enhanced else config.AIR_COOLDOWN
        cx, cy = p.center
        fx = self._fx(enhanced)
        self.hit_kind = 'air'
        self._swing_sound('swing_air', enhanced)
        p.vy = max(p.vy, config.AIR_HOP)                                  # 살짝 떠오르며 한 바퀴 돈다
        ax, ay = p.aim_vector()
        anim = p.start_air_swing(ax, ay)                                  # 공격 v3: 가로 베기 -> 반원, 위로 겨누면 올려베기
        damage = self._damage(self._enh('damage') if enhanced else self._special(config.AIR_SPIN_MULT))
        if self._weak() and not enhanced:
            # 페이드: 한 바퀴 돌 힘이 없다. 기본 공격처럼 조준 앞쪽만 작게 벤다 (2026-11-20 사용자 요청)
            variant, flip = effects.slash_variant(ax, ay)
            effects.spawn(effects.slash_sheet(p.gauge.zone, False), cx, cy, flip=flip, duration=0.22, variant=variant)
            in_range = lambda e: self._in_arc(e, cx, cy, ax, ay, scale=self._reach())
        else:
            if enhanced:
                effects.spawn(effects.special_sheet('spin', enhanced)[0], cx, cy, duration=0.26)
            else:                                                         # 공격 v3: 동작과 같은 모양의 호 (판정은 그대로 몸 둘레)
                variant, flip = effects.slash_variant(ax, ay)
                shape = 'flat' if anim == 'n09_air1' else None
                lift_y = config.FLAT_SLASH_LIFT if shape == 'flat' else 0
                effects.spawn(effects.slash_sheet(p.gauge.zone, shape=shape), cx, cy + lift_y, flip=flip, duration=0.24,
                              variant=variant)
            reach = config.AIR_SPIN_REACH * (self._enh('reach') if enhanced else 1.0)
            in_range = lambda e: self._within(e, cx, cy, reach)
        struck = self._targets(in_range)
        for enemy in struck:
            self._hit(enemy, damage, config.PIPE_FINISHER_GAIN if enhanced else config.GAIN_HIT, fx, big=enhanced,
                      shake=1.8 if enhanced else 1.1, blast=enhanced)
        if struck and not p.on_ground:
            import mutations
            mutations.on_air_hit(p)                                       # W3: 점프 공격도 공중 타격 ('체공'·'구름 밟기')
        if enhanced:
            effects.add_trauma(config.SHAKE_FINISHER)
            self._enh2_blur(struck)                                       # W-D: 강화 2단계 점프 공격이 맞으면 블러
        self._finish(enhanced)

    def _attack_plunge(self, enhanced):
        p = self.owner
        self.cooldown = config.ENHANCE_STRIKE_COOLDOWN if enhanced else config.PLUNGE_COOLDOWN
        cx, cy = p.center
        fx = self._fx(enhanced)
        self.hit_kind = 'plunge'
        self._swing_sound('swing_plunge', enhanced)
        p.start_plunge_pose()
        sheet, _ = effects.special_sheet('plunge', enhanced)
        effects.spawn(sheet, cx, cy, duration=0.26, variant=4)             # 아래 방향 변형
        k = (self._enh('plunge') if enhanced else 1.0) * self._reach()
        damage = self._damage(self._enh('damage') if enhanced else self._special(config.PLUNGE_MULT))
        targets = self._targets(lambda e: self._segment_hit(e, cx, cy, 0.0, -1.0, config.PLUNGE_LENGTH * k,
                                                             config.PLUNGE_HALF_WIDTH * k))
        for enemy in targets:
            self._hit(enemy, damage, config.PIPE_FINISHER_GAIN if enhanced else config.GAIN_HIT, fx, big=enhanced,
                      shake=1.9 if enhanced else 1.5, stop=1.3, blast=enhanced)
        if enhanced:
            self._enh2_blur(targets)                                       # W-D: 강화 2단계 내려찍기가 맞으면 블러
        if targets:                                                        # 맞으면 튕겨 올라 다시 뛸 수 있다
            p.vy = config.PLUNGE_BOUNCE
            p.jump_count = min(p.jump_count, 1)
        import mutations
        if mutations.has(p, 'air_evo') and self.weapon_id == 'pipe':
            p.bolt_armed = True                                            # v7 진화 '낙뢰 내려찍기': 착지할 때 터진다
        self._finish(enhanced)

    # ----- 판정 도형 -----
    @staticmethod
    def _within(enemy, cx, cy, reach):
        left, bottom, right, top = enemy.rect()
        nx, ny = min(max(cx, left), right), min(max(cy, bottom), top)
        return math.hypot(nx - cx, ny - cy) <= reach

    @staticmethod
    def _in_arc(enemy, cx, cy, ax, ay, enhanced=False, scale=1.0):
        """적 충돌 박스가 몸 중심에서 사거리 안에 있고, 중심이 조준 부채꼴 안에 있으면 맞는다."""
        left, bottom, right, top = enemy.rect()
        nearest_x = min(max(cx, left), right)
        nearest_y = min(max(cy, bottom), top)
        reach = config.PIPE_REACH * (config.ENHANCE_REACH_MULT if enhanced else 1.0) * scale
        if math.hypot(nearest_x - cx, nearest_y - cy) > reach:
            return False
        ex, ey = enemy.center
        dx, dy = ex - cx, ey - cy
        dist = math.hypot(dx, dy)
        if dist < 1.0 or (left <= cx <= right and bottom <= cy <= top):
            return True
        cos_angle = (dx * ax + dy * ay) / dist
        arc = config.PIPE_ARC_DEG + (config.ENHANCE_ARC_BONUS_DEG if enhanced else 0)
        return cos_angle >= math.cos(math.radians(arc))


# =====================================================================================================
# 쌍권총 (v7, 2026-11-24, 식칼 대체, docs/plan_v7.md 1절): 좌우 총을 번갈아 쏜다. 쏘면서 움직이고 뛸 수 있다.
# 구간: 노멀 1발 / 각성 2발 / 위험 3발 부채꼴 / 페이드 느리게 1발. 대시 중·직후: 일자로 모은 3발 관통.
# E 강화: 두 총을 모아 큰 한 발(관통)과 반동. 2단계는 큰 한 발이 처음 맞힌 자리에서 사방 8발 파편.
# 총알·총구 섬광은 코드로 그린다 (정수 좌표, 2배 픽셀 격자).
# =====================================================================================================
BULLET_COLORS = {False: [(255, 255, 255), (150, 250, 238), (46, 230, 214), (11, 106, 116)],      # 흰 머리 -> 청록 꼬리
                 True: [(255, 255, 255), (230, 204, 255), (164, 107, 255), (90, 47, 184)]}      # 강화: 보라


class Pistols(Pipe):
    IMPACT = 'impact_pistol'
    name = '쌍권총'
    weapon_id = 'pistol'
    base_damage = config.PISTOL_DAMAGE

    def __init__(self, owner):
        super().__init__(owner)
        self.side = 1                                    # 다음에 쏠 총 (+1 앞손, -1 뒷손). 쏠 때마다 바뀐다
        self.loaded = False                              # v7 '장전 회피': 다음 한 발이 강화탄
        self.after_dash = 0.0                            # v7 '여세': 대시가 끝나고 남은 빠른 연사 시간
        self.auto_left = 0.0                             # v7 '질주 사격': 다음 자동 사격까지
        self.ammo = config.PISTOL_MAG                    # W-C 장전 (2026-11-29): 탄창에 남은 탄
        self.hover_air = 0.0                             # W3 '반동 체공': 이번에 뜬 동안 쓴 시간 (땅에 닿으면 0, mutations.tick)
        self.reload_left = 0.0                           # 장전이 끝나기까지 (0이면 장전 중이 아니다)
        self.kick_left, self.kick_dir = 0.0, 1           # 한 발마다 몸 그림이 뒤로 살짝 밀리는 반동

    # ----- W-C 장전 -----
    @property
    def reloading(self):
        return self.reload_left > 0

    @property
    def reload_ratio(self):
        """장전이 얼마나 됐나 (0~1, HUD 막대)."""
        return 1.0 - self.reload_left / config.PISTOL_RELOAD if self.reloading else 1.0

    def start_reload(self):
        """장전을 시작한다 (탄창이 가득이거나 이미 장전 중이면 아무 일도 없다). 시작했으면 True."""
        if self.reloading or self.ammo >= config.PISTOL_MAG:
            return False
        self.reload_left = config.PISTOL_RELOAD
        assets.play_new('pistol_reload', config.PISTOL_RELOAD_SOUNDS[0])    # W-F: 전용 장전 소리 (예전 묶음은 메뉴 소리를 빌린다)
        return True

    def finish_reload(self, why=None):
        """장전을 바로 끝낸다 (저스트 대시·증강 '대시 장전'). 채웠으면 True."""
        if self.ammo >= config.PISTOL_MAG and not self.reloading:
            return False
        self.ammo, self.reload_left = config.PISTOL_MAG, 0.0
        assets.play_new('pistol_reload_done', config.PISTOL_RELOAD_SOUNDS[1])
        if why:
            p = self.owner
            effects.float_text(p.center[0], p.center[1] + 112, why, (150, 250, 238), life=0.6)
        return True

    def _take_round(self):
        """보통 사격 한 번에 탄 하나. 탄이 없거나 장전 중이면 False (비었으면 저절로 장전을 시작한다)."""
        if self.reloading:
            return False
        if self.ammo <= 0:
            self.start_reload()
            return False
        self.ammo -= 1
        if self.ammo == 0:
            self.start_reload()                          # 마지막 발: 바로 장전을 시작한다
        return True

    @property
    def kick_px(self):
        """몸 그림의 반동 (화면 px, 쏜 반대쪽). player.draw가 더한다."""
        return -self.kick_dir * config.PISTOL_BODY_KICK if self.kick_left > 0 else 0

    def aim_from(self, mx, my):
        """총구 (mx, my)에서 조준점까지 단위 벡터. W-C 조준 버그: 예전에는 몸 가운데->조준점 방향을 총구에서 평행하게 쏘아
        옆 겨눔이면 총알이 조준점보다 46px 위로(위 겨눔은 86px 위로) 지나갔다. 조준점이 총구에 너무 가깝거나 총구 뒤쪽이면 몸 기준 방향."""
        p = self.owner
        ax, ay = p.aim_vector()
        dx, dy = p.mouse_x - mx, p.mouse_y - my
        d = math.hypot(dx, dy)
        if d < config.PISTOL_AIM_MIN or dx * ax + dy * ay <= 0.3 * d:
            return ax, ay
        return dx / d, dy / d

    def _recoil(self, ax, ay):
        """보통 한 발의 타격감 (W-C): 카메라 킥(쏜 반대쪽), 몸 그림 반동 2px, 아주 작은 흔들림."""
        effects.add_kick(-ax, -ay, config.PISTOL_KICK)
        effects.add_trauma(config.PISTOL_SHOT_SHAKE)
        self.kick_left, self.kick_dir = config.PISTOL_BODY_KICK_TIME, (1 if ax >= 0 else -1)

    def _rail_fx(self, bullet, mx, my, ax, ay):
        """강화 2단계 한 발의 연출: 총구 블러(BlurSmear) + 작은 공간 굴절(postfx) + 큰 흔들림·카메라 킥 + 탄이 지나간 빛줄기."""
        import options
        color = config.ENHANCE_LEVEL_COLOR[2]
        effects.add_trauma(config.PISTOL_RAIL_SHAKE)
        effects.add_kick(-ax, -ay, config.PISTOL_RAIL_KICK)
        if not options.reduce_flash:                     # 번쩍임 줄이기: 블러·굴절 없음
            life, reach = config.PISTOL_RAIL_BLUR
            game_world.add_object(effects.BlurSmear(mx, my, color, None, life=life, reach=reach), game_world.LAYER_EFFECT)
            import camera
            import postfx
            postfx.pulse(*camera.to_screen(mx, my), strength=config.PISTOL_RAIL_PULSE, life=0.32)
        game_world.add_object(RailTrail(bullet, mx, my, color), game_world.LAYER_EFFECT)

    def update(self, dt):
        super().update(dt)
        import mutations
        p = self.owner
        if self.reload_left > 0:
            self.reload_left = max(0.0, self.reload_left - dt)
            if self.reload_left == 0:
                self.ammo = config.PISTOL_MAG
                assets.play_new('pistol_reload_done', config.PISTOL_RELOAD_SOUNDS[1])
        self.kick_left = max(0.0, self.kick_left - dt)
        if p.state == 'DASH':
            if mutations.has(p, 'dshot_reload'):        # 증강 '대시 장전': 아무 대시로도 장전이 바로 끝난다
                self.finish_reload('장전')
            self.after_dash = mutations.DSHOT_AFTER[0]
            if mutations.has(p, 'dshot_auto'):          # 대시하는 동안 저절로 쏜다
                self.auto_left -= dt
                if self.auto_left <= 0:
                    self.auto_left = mutations.DSHOT_AUTO[0]
                    self._auto_shot()
        else:
            self.after_dash = max(0.0, self.after_dash - dt)

    def _auto_shot(self):
        import mutations
        p = self.owner
        if not self._take_round():                       # W-C: 질주 사격도 탄을 쓴다
            return
        self.side = -self.side
        mx, my = p.pistol_muzzle()
        my += self.side * 3
        ax, ay = self.aim_from(mx, my)
        dmg = self._damage(mutations.DSHOT_AUTO[1])
        game_world.add_object(Bullet(self, mx, my, ax, ay, dmg, False, self._fx(False), self.side), game_world.LAYER_EFFECT)
        game_world.add_object(MuzzleFlash(mx, my, ax, ay), game_world.LAYER_EFFECT)
        assets.play_sound('shot')

    def ring_burst(self):
        """v7 진화 '탄막 회피': 대시가 끝난 자리에서 사방으로 총알."""
        import mutations
        p = self.owner
        cx, cy = p.center
        n, mult = mutations.DSHOT_RING
        dmg = self._damage(mult)
        for i in range(n):
            a = math.tau * i / n
            game_world.add_object(Bullet(self, cx, cy, math.cos(a), math.sin(a), dmg, False, self._fx(False), 1 if i % 2 else -1),
                                  game_world.LAYER_EFFECT)
        effects.spawn_ring(cx, cy, mutations.FAMILIES['pistol_dash']['color'], radius_max=160, life=0.22)
        effects.spawn_bloom(cx, cy, mutations.FAMILIES['pistol_dash']['color'], big=True, life=0.18, strength=0.6)
        assets.play_sound('shot_critical')

    def _cooldown(self, slow):
        """이번 발 뒤 다음 발까지 (v7 연사·대시 사격 갈래가 줄인다)."""
        import mutations
        p = self.owner
        cd = config.PISTOL_FADE_COOLDOWN if slow else config.PISTOL_COOLDOWN
        if mutations.has(p, 'rapid_speed'):
            cd *= mutations.RAPID_SPEED
        if mutations.has(p, 'rapid_still') and p.on_ground and abs(p.vx) < mutations.RAPID_STILL_VX:
            cd *= mutations.RAPID_STILL
        if mutations.has(p, 'dshot_after') and self.after_dash > 0:
            cd *= mutations.DSHOT_AFTER[1]
        if mutations.has(p, 'rapid_evo') and p.attack_held:
            cd *= mutations.RAPID_EVO[0]
        return cd

    def current_kind(self):
        """대시 중·직후 = 대시 사격, 공중 = 공중 사격, 그 밖 = 기본 사격."""
        return {'dash': 'pistol_dash', 'jump': 'pistol_air'}.get(self.ult_kind(), 'pistol')

    def volley(self, enhanced=None, kind=None):
        """지금 구간·공격 종류에서 쏘는 (총알 수, 퍼지는 각도, 관통)."""
        p = self.owner
        enhanced = p.gauge.enhanced if enhanced is None else enhanced
        kind = kind or self.current_kind()
        if enhanced:
            return 1, 0, True
        if kind == 'pistol_dash':
            return config.PISTOL_DASH_COUNT, config.PISTOL_DASH_SPREAD, True
        count, spread = config.PISTOL_ZONE[p.gauge.zone]
        import mutations
        if mutations.has(p, 'rapid_extra'):              # v7 '덧탄': 한 발 더 (부채꼴)
            count, spread = count + 1, spread + mutations.RAPID_EXTRA_SPREAD
        return count, spread, False

    def try_attack(self):
        if not self.ready:
            return False
        if self._try_ultimate():
            return True
        p = self.owner
        kind = self.current_kind()
        special = p.gauge.enhanced or self.loaded          # W-C: 강화 한 발(E·장전 회피)은 게이지로 쏘아 탄을 쓰지 않는다
        if not special and not self._take_round():
            return False
        import forms
        if kind == 'pistol' and forms.active(self) and not special:    # v8 형태 '산탄'
            return forms.pistol_attack(self)
        enhanced = self._take_level()
        loaded = self.loaded and not enhanced            # v7 '장전 회피': 강화 비용 없이 큰 한 발
        if loaded:
            self.loaded = False
            self.level = 1
        self.last_kind, self.last_enhanced = kind, enhanced or loaded
        count, spread, pierce = self.volley(enhanced or loaded, kind)
        import mutations
        barrage = mutations.has(p, 'rapid_evo') and p.attack_held and not (enhanced or loaded)
        self.side = -self.side
        mx, my = p.pistol_muzzle()                       # 겨눔 그림의 총구 (2026-11-24)
        my += self.side * 3                              # 두 총이 살짝 위아래로 엇갈린다
        ax, ay = self.aim_from(mx, my)                   # W-C: 총구에서 조준점으로
        base = math.degrees(math.atan2(ay, ax))
        if barrage:                                      # v7 진화 '난사': 끊김 없는 탄막은 조금씩 흩어진다
            import random
            base += random.uniform(-mutations.RAPID_EVO[1], mutations.RAPID_EVO[1])
        fx = self._fx(enhanced or loaded)
        rail = enhanced and self.level >= 2              # W-C 강화 2단계 '관통 일섬': 화면 끝까지 매우 빠르게
        if enhanced or loaded:                           # 두 총을 모아 큰 한 발
            damage = self._damage(config.PISTOL_BIG_MULT * self._stack())
            bullet = Bullet(self, mx, my, ax, ay, damage, True, fx, self.side, big=True, burst=self.level >= 2, rail=rail)
            game_world.add_object(bullet, game_world.LAYER_EFFECT)
            back = -(1 if ax >= 0 else -1)
            p.lunge_vx = back * config.PISTOL_RECOIL     # 반동: 쏜 반대쪽으로 밀린다
            effects.add_trauma(config.SHAKE_FINISHER * 0.8)
            effects.spawn_bloom(mx, my, BULLET_COLORS[True][2], big=True, life=0.2, strength=0.9)
            if rail:
                self._rail_fx(bullet, mx, my, ax, ay)
            p.start_punch('shoot_big')
        else:
            damage = self._damage(1.0)
            for i in range(count):
                off = 0.0 if count == 1 else -spread + 2 * spread * i / (count - 1)
                a = math.radians(base + off)
                game_world.add_object(Bullet(self, mx, my, math.cos(a), math.sin(a), damage, pierce, fx, self.side),
                                      game_world.LAYER_EFFECT)
            p.start_punch('shoot')
            self._recoil(ax, ay)
        game_world.add_object(MuzzleFlash(mx, my, ax, ay, enhanced or loaded), game_world.LAYER_EFFECT)
        if not (enhanced or loaded):                     # 탄피가 총 뒤로 튄다 (W-C: 난사뿐 아니라 매 발)
            game_world.add_object(ShellCasing(mx - ax * 22, my - 4, -(1 if ax >= 0 else -1)), game_world.LAYER_EFFECT)
        import drama
        if rail:                                                     # W-F: 관통 일섬 전용 소리 (예전 묶음은 큰 한 발 그대로)
            assets.play_new('shot_rail', drama.pistol_sound(p.gauge.zone, True))
        else:
            assets.play_sound(drama.pistol_sound(p.gauge.zone, enhanced or loaded))
        slow = p.gauge.zone in ('FADE', 'DEAD')
        self.cooldown = self.cooldown_max = (config.ENHANCE_STRIKE_COOLDOWN if enhanced or loaded else self._cooldown(slow))
        self._hover()
        self._finish(enhanced)
        return True

    def _hover(self):
        """W3 '반동 체공': 공중에서 쏘면 반동으로 잠깐 떨어지지 않는다 (한 번 뜬 동안 합해 HOVER[1]초까지)."""
        import mutations
        p = self.owner
        if not mutations.has(p, 'dshot_hover') or p.on_ground or self.hover_air >= mutations.HOVER[1]:
            return
        add = min(mutations.HOVER[0], mutations.HOVER[1] - self.hover_air)
        self.hover_air += add
        p.vy = max(p.vy, 0.0)
        p.hang_left = max(p.hang_left, add)
        if self.hover_air <= add + 1e-6:                 # 처음 뜨는 순간에만 발밑 고리 (매 발마다는 시끄럽다)
            effects.spawn_ring(p.x, p.y + 4, mutations.FAMILIES['pistol_dash']['color'], radius_max=60, life=0.18)
            assets.play_new('mut_hover', 'dash')

    # ----- W-A 공통 차징 공격 (2026-11-29). 쌍권총의 다른 코드와 따로 둔다 -----
    def hold_repeats(self):
        """진화 '난사'를 얻으면 누르고 있기 = 끊김 없는 탄막 (그때는 차징하지 않는다)."""
        import mutations
        return mutations.has(self.owner, 'rapid_evo')

    # F1 1-3 (W-C '정할 것' 3, 정해지기 전 기본값): 차징 한 발·점프 차징은 탄 한 발을 쓴다. 장전 중·0발이면 차징이 차지 않는다
    def charge_wait(self):
        """지금은 차징을 세지 않는다 (charge.tick): 장전 중이거나 탄이 없다. 누르고 있으면 장전이 끝난 뒤부터 다시 센다."""
        return self.reloading or self.ammo <= 0

    def charge_ready(self):
        """가득 찼을 때 지금 내보낼 수 있는가: 쿨다운이 끝났고 장전 중이 아니며 탄이 있다."""
        return self.ready and not self.charge_wait()

    def charge_attack(self):
        """쌍권총 지상 차징: 두 총을 모은 관통 한 발 (강화 큰 한 발의 그림·탄을 쓰고 강화는 쓰지 않는다).
        X3: 총구 -> 조준점 방향 (예전에는 몸 -> 조준점 방향을 총구에서 평행하게 쏘아 조준점보다 위로 지나갔다. W-C 조준 버그와 같은 것)."""
        p = self.owner
        self._take_round()                               # F1 1-3: 탄 한 발 (charge_ready가 탄이 있을 때만 부른다)
        mx, my = p.pistol_muzzle()
        ax, ay = self.aim_from(mx, my)
        fx = self._fx(False)
        damage = self._damage(config.CHARGE_PISTOL['mult'])
        game_world.add_object(Bullet(self, mx, my, ax, ay, damage, True, fx, self.side, big=True), game_world.LAYER_EFFECT)
        game_world.add_object(MuzzleFlash(mx, my, ax, ay, True), game_world.LAYER_EFFECT)
        p.lunge_vx = -(1 if ax >= 0 else -1) * config.CHARGE_PISTOL['recoil']
        p.start_punch('shoot_big')
        effects.add_trauma(config.SHAKE_FINISHER * 0.8)
        effects.spawn_bloom(mx, my, BULLET_COLORS[True][2], big=True, life=0.2, strength=0.9)
        import drama
        assets.play_new('charge_pistol', drama.pistol_sound(p.gauge.zone, True))   # W-F: 차징 한 발 (예전 묶음은 큰 한 발)
        self.cooldown = self.cooldown_max = config.CHARGE_COOLDOWN

    def _plunge_fx(self, x, y, cy, radius, color):
        """Y3 쌍권총 찍기 착지 그림: 위쪽 반원에 둘러 터지는 총구 섬광 고리(민트) + 튀는 탄피 + 바닥에 눕는 민트 띠 (plunge-pistol).
        바닥 충격·고리(공통 그림)는 쓰지 않는다. 사방 탄은 charge_land가 쏜다."""
        effects.spawn('plunge-pistol', x, y)
        effects.spawn_bloom(x, cy, config.Y3_EXEC_COLORS['pistol'], big=True, life=0.18, strength=0.8)

    def charge_plunge(self):
        """점프 차징 내려찍기 (공통 동작) + Y3: 떨어지기 시작하는 순간 두 총으로 아래를 한 묶음 난사 (연출만, 판정 없음).
        F1 1-3: 탄 한 발 (착지의 반원 탄은 그 한 발에 딸린다)."""
        self._take_round()
        super().charge_plunge()
        for i in range(config.Y3_PISTOL_DIVE_VOLLEY):
            self._dive_shot(i, -0.32 + 0.64 * i / max(1, config.Y3_PISTOL_DIVE_VOLLEY - 1))
        assets.play_new('pistol_dive_volley')                        # K2: 아래로 한 묶음 난사 (예전 묶음은 조용히)

    def _dive_shot(self, k, spread):
        p = self.owner
        side = 1 if k % 2 else -1
        mx, my = p.x + side * 14, p.y + 18
        dx = spread + random.uniform(-0.04, 0.04)
        d, room = 0.0, p.room                                         # 바닥(벽 칸)까지만 날아간다
        while d < 700 and (room is None or room.tile_at_world(mx + dx * d, my - d) != '#'):
            d += 12.0
        life = max(0.02, d / config.PISTOL_SPEED)
        game_world.add_object(Tracer(mx, my, dx * config.PISTOL_SPEED, -config.PISTOL_SPEED, life), game_world.LAYER_EFFECT)
        game_world.add_object(MuzzleFlash(mx, my, dx, -1.0), game_world.LAYER_EFFECT)

    def dive_tick(self, t, dt):
        """Y3 쌍권총 찍기: 떨어지는 동안 두 총으로 아래를 번갈아 난사한다 (판정 없는 탄 줄기 + 총구 섬광, 연출만)."""
        gap = config.Y3_PISTOL_DIVE_SHOT
        if int(t / gap) != int((t - dt) / gap):
            k = int(t / gap)
            self._dive_shot(k, (1 if k % 2 else -1) * 0.12)
            assets.play_new('pistol_dive_shot')                      # K2: 떨어지는 동안 한 발씩 (예전 묶음은 조용히)

    def dash_execution(self, enemy):
        return PistolExecution(self, enemy)

    def charge_land(self, x, y):
        """쌍권총 점프 차징 착지: 둘레 충격 + 사방으로 탄 (CHARGE_PLUNGE['pistol']['shots'])."""
        hit = super().charge_land(x, y)
        n = config.CHARGE_PLUNGE['pistol']['shots']
        cy = y + config.PLAYER_HB_H / 2
        dmg = self._damage(1.0)
        for i in range(n):
            a = math.pi * i / (n - 1)                     # 바닥 위 반원 (땅속으로 쏘지 않는다)
            game_world.add_object(Bullet(self, x, cy, math.cos(a), math.sin(a), dmg, False, self._fx(False), 1 if i % 2 else -1),
                                  game_world.LAYER_EFFECT)
        assets.play_new('charge_land_pistol', 'shot_critical')      # W-F: 반원 연사 (예전 묶음은 위험 구간 사격 소리)
        return hit


class Bullet:
    """날아가는 총알 한 발 (코드로 그린 빛줄기). 벽(#)에 닿거나 사거리를 넘으면 사라지고, 관통이 아니면 첫 적에서 멈춘다.
    big(강화 큰 한 발)은 굵고 보라. burst(강화 2단계)면 처음 맞힌 자리에서 사방으로 파편(shrapnel)이 튄다."""

    STEP = 24.0                    # W-C: 한 프레임 이동을 이 길이 이하로 쪼개 벽·적을 잰다 (빠른 탄이 사이의 적을 건너뛰지 않게)

    def __init__(self, weapon, x, y, dx, dy, damage, pierce, fx, side, big=False, burst=False, shrapnel=False,
                 reach=None, skip=(), rail=False):
        self.weapon, self.x, self.y = weapon, x, y
        n = math.hypot(dx, dy) or 1.0
        self.dx, self.dy = dx / n, dy / n
        self.damage, self.pierce, self.fx, self.side = damage, pierce, fx, side
        self.big, self.burst, self.shrapnel, self.rail = big, burst, shrapnel, rail
        self.speed = (config.PISTOL_RAIL_SPEED if rail else config.PISTOL_SPEED * (0.7 if shrapnel else 1.0))
        self.reach = reach or (config.PISTOL_RAIL_RANGE if rail else config.PISTOL_SHRAPNEL_RANGE if shrapnel else config.PISTOL_RANGE)
        self.gone = False
        self.travel = 0.0
        self.hit = set(id(e) for e in skip)
        import mutations
        p = weapon.owner
        self.bounces = 0 if shrapnel else int(mutations.has(p, 'ric_bounce')) + int(mutations.has(p, 'ric_more'))   # v7 도탄
        self.seek = not shrapnel and mutations.has(p, 'ric_seek')                                             # W3 유도 도탄
        if self.seek and self.bounces == 0:
            self.bounces = 1                             # 유도 도탄만 있어도 벽에서 한 번은 튕긴다
        self.bounced = 0
        self.ric_power = mutations.has(p, 'ric_power')
        self.chains = 0 if shrapnel else (mutations.RIC_CHAIN[0] if mutations.has(p, 'ric_evo') else 0)          # v7 도탄 사슬
        self.homing = not shrapnel and mutations.has(p, 'duo_focus_barrage')                                    # v8 합성 집중 탄막

    def rect(self):
        h = config.PISTOL_HB * (2.0 if self.big else 0.5 if self.shrapnel else 1.0) / 2
        return (self.x - h, self.y - h, self.x + h, self.y + h)

    def update(self, dt):
        if self.homing:
            self._home(dt)
        total = self.speed * dt
        n = max(1, int(math.ceil(total / self.STEP)))
        for _ in range(n):                               # W-C: 쪼개 걸음 (빠른 탄도 사이의 벽·적을 건너뛰지 않는다)
            if self._advance(total / n):
                return

    def _remove(self):
        self.gone = True
        game_world.remove_object(self)

    def _advance(self, step):
        """한 걸음 나아가 벽·사거리·적을 잰다. 이번 프레임을 멈춰야 하면(사라짐·사슬로 튕김) True."""
        self.x += self.dx * step
        self.y += self.dy * step
        self.travel += step
        room = self.weapon.owner.room
        wall = room is not None and room.tile_at_world(self.x, self.y) == '#'
        if wall and self.bounces > 0 and self.travel <= self.reach:     # v7 도탄: 벽에서 튕긴다
            self._bounce(room, step)
        elif self.travel > self.reach or wall:
            effects.spawn_bloom(self.x, self.y, BULLET_COLORS[self.big][2], life=0.08, strength=0.4)
            if wall and not self.shrapnel:                      # X3: 벽에 맞은 자리에 작은 불꽃 + 탄흔 (잠깐 남는다)
                bx, by = self.x - self.dx * step, self.y - self.dy * step
                effects.spawn('hit-fade', int(bx) // 2 * 2, int(by) // 2 * 2, duration=0.18)
                BulletHole.add(bx, by)
            self._remove()
            return True
        left, bottom, right, top = self.rect()
        for enemy in list(game_world.world[game_world.LAYER_ENEMY]):
            if not enemy.alive or id(enemy) in self.hit:
                continue
            el, eb, er, et = enemy.rect()
            if left < er and el < right and bottom < et and eb < top:
                self.hit.add(id(enemy))
                self.weapon._hit(enemy, self.damage, config.PISTOL_GAIN, self.fx, big=self.big,
                                 shake=0.9 if self.big else 0.3, stop=1.2 if self.big else 0.25, blast=self.big, extra=False)
                if self.burst:
                    self._shrapnel(enemy)
                if self.chains > 0 and self._chain_to_next(enemy):    # v7 도탄 사슬: 가까운 적으로 튕긴다
                    return True
                if not self.pierce:
                    self._remove()
                    return True
        return False

    def _bounce(self, room, step):
        """벽에 닿았다: 한 걸음 물러나 가로·세로 중 막힌 쪽 방향을 뒤집는다."""
        px, py = self.x - self.dx * step, self.y - self.dy * step
        if room.tile_at_world(self.x, py) == '#':       # 가로로만 움직여도 막힌다 = 옆벽
            self.dx = -self.dx
        if room.tile_at_world(px, self.y) == '#':       # 세로로만 움직여도 막힌다 = 바닥·천장
            self.dy = -self.dy
        if room.tile_at_world(self.x, py) != '#' and room.tile_at_world(px, self.y) != '#':
            self.dx, self.dy = -self.dx, -self.dy       # 모서리
        self.x, self.y = px, py
        self.bounces -= 1
        self.bounced += 1
        if self.ric_power and self.bounced == 1:
            import mutations
            self.damage *= mutations.RIC_POWER
        effects.spawn_bloom(self.x, self.y, (255, 230, 140), life=0.1, strength=0.5)
        assets.play_sound('impact_pistol')
        if self.seek:
            self._seek()

    def _seek(self):
        """W3 유도 도탄: 튕긴 자리에서 가장 가까운 (아직 안 맞힌, 벽에 가리지 않은) 적 쪽으로 꺾는다."""
        import mutations
        best, best_d = None, mutations.SEEK_RANGE
        for e in game_world.world[game_world.LAYER_ENEMY]:
            if not e.alive or id(e) in self.hit:
                continue
            ex, ey = e.center
            d = math.hypot(ex - self.x, ey - self.y)
            if d < best_d and self.weapon._visible(e, self.x, self.y):
                best, best_d = e, d
        if best is None or best_d < 1.0:
            return
        ex, ey = best.center
        self.dx, self.dy = (ex - self.x) / best_d, (ey - self.y) / best_d
        self.travel = 0.0
        self.reach = best_d + 120
        game_world.add_object(ChainTrail(self.x, self.y, ex, ey), game_world.LAYER_EFFECT)
        effects.spawn_flare(self.x, self.y, mutations.FAMILIES['pistol_ricochet']['color'], small=True)
        assets.play_new('mut_seek', 'impact_pistol')

    def _home(self, dt):
        """v8 합성 '집중 탄막': 소용돌이에 묶인 적 가운데 가장 가까운 쪽으로 방향을 조금씩 꺾는다."""
        import mutations
        turn, reach = mutations.DUO_FOCUS
        best, best_d = None, reach
        for o in game_world.world[game_world.LAYER_EFFECT]:
            if type(o) is not Vortex or o.weapon.owner is not self.weapon.owner:
                continue
            for e in o.bound():
                if id(e) in self.hit:
                    continue
                ex, ey = e.center
                d = math.hypot(ex - self.x, ey - self.y)
                if d < best_d:
                    best, best_d = e, d
        if best is None or best_d < 1.0:
            return
        ex, ey = best.center
        want = math.atan2(ey - self.y, ex - self.x)
        now = math.atan2(self.dy, self.dx)
        diff = (want - now + math.pi) % math.tau - math.pi
        turn = max(turn, min(60.0, 2.0 * config.PISTOL_SPEED / best_d))   # 가까운 적: 돌아 드는 반지름이 거리의 절반이 되게 (소용돌이는 적을 바로 옆에 모은다)
        now += max(-turn * dt, min(turn * dt, diff))
        self.dx, self.dy = math.cos(now), math.sin(now)

    def _chain_to_next(self, enemy):
        """맞힌 적 둘레에서 아직 안 맞힌 가장 가까운 적으로 날아간다. 찾으면 True."""
        import mutations
        ex, ey = enemy.center
        best, best_d = None, mutations.RIC_CHAIN[1]
        for other in game_world.world[game_world.LAYER_ENEMY]:
            if other is enemy or not other.alive or id(other) in self.hit:
                continue
            ox, oy = other.center
            d = math.hypot(ox - ex, oy - ey)
            if d < best_d:
                best, best_d = other, d
        if best is None:
            return False
        ox, oy = best.center
        if best_d > 1e-6:                                # F2 1-12: 같은 자리에 겹친 적이면 날던 방향 그대로 (0으로 나누지 않는다)
            self.dx, self.dy = (ox - ex) / best_d, (oy - ey) / best_d
        self.x, self.y = ex, ey
        self.travel = 0.0
        self.reach = best_d + 120
        self.chains -= 1
        game_world.add_object(ChainTrail(ex, ey, ox, oy), game_world.LAYER_EFFECT)
        return True

    def _shrapnel(self, enemy):
        """강화 2단계: 처음 맞힌 자리에서 사방으로 파편 (맞힌 적은 다시 맞지 않는다)."""
        self.burst = False
        ex, ey = enemy.center
        for i in range(config.PISTOL_SHRAPNEL):
            a = math.tau * i / config.PISTOL_SHRAPNEL + 0.2
            game_world.add_object(Bullet(self.weapon, ex, ey, math.cos(a), math.sin(a), self.damage * config.PISTOL_SHRAPNEL_MULT,
                                         False, self.fx, self.side, shrapnel=True, skip=(enemy,)), game_world.LAYER_EFFECT)
        effects.spawn('hit-enhanced2', ex, ey, duration=0.3)

    def draw(self):
        # 구운 32방향 시트: 흰 머리에서 색 꼬리로 가늘어지는 줄기 + 머리의 빛 (큰 한 발은 보라, 파편은 짧게)
        name = 'bullet-big' if self.big else 'bullet-s' if self.shrapnel else 'bullet'
        effects.draw_loop(name, int(round(self.x)) // 2 * 2, int(round(self.y)) // 2 * 2, (abs(self.x) + abs(self.y)) / 480.0,
                          variant=effects.dir_variant(self.dx, self.dy))


class ChainTrail:
    """도탄 사슬: 튕긴 두 적 사이에 잠깐 남는 빛줄기 잔상."""
    LIFE = 0.18

    def __init__(self, x0, y0, x1, y1, color=(255, 240, 170), width=12, life=None):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.color, self.width = color, width            # W-B: 사슬 휘두르기 끝의 잔상도 같은 그림 (색·굵기만 다르게)
        if life is not None:
            self.LIFE = life
        self.time = 0.0
        self.streak = None

    def update(self, dt):
        self.time += dt
        if self.time >= self.LIFE:
            game_world.remove_object(self)

    def draw(self):
        if self.streak is None:                          # 대시 궤적과 같은 그림(흰 속도 줄기 + 색 띠 + 번지는 빛)을 가늘게
            self.streak = DashStreak((self.x0, self.y0, self.x1, self.y1), life=self.LIFE, width=self.width, color=self.color)
        self.streak.t = self.time
        self.streak.draw()


class RailTrail(DashStreak):
    """W-C 강화 2단계 '관통 일섬'의 빛줄기: 총구에서 탄 머리까지 대시 궤적 그림(DashStreak)이 따라 늘어나고, 탄이 사라지면 가늘어지며 스러진다."""

    def __init__(self, bullet, x0, y0, color, life=0.28, width=18):
        super().__init__((x0, y0, x0, y0), life=life, width=width, color=color)     # X3: 궁극기 기 탄·기탄포도 같은 빛줄기 (굵기만 다르게)
        self.bullet = bullet

    def update(self, dt):
        b = self.bullet
        if b is not None:
            x0, y0, _, _ = self.path
            self.path = (x0, y0, b.x, b.y)
            if b.gone:
                self.bullet = None
            return
        super().update(dt)


class KiBolt:
    """쌍권총 궁극기 '기탄 포격'의 난사 기 탄 (W-C에서 만들고 X3에서 굵게): 굵고 빛나는 민트 기운(시트 bullet-ki-xl, 32방향).
    적을 꿰뚫고, 닿은 적마다 궁극기에 알린다(ult.bolt_hit: 씨앗을 박고 피해는 궁극기가 나눈다). 벽에 닿으면 사라진다."""
    SHEET = 'bullet-ki-xl'
    SPEED, RANGE, HB = 'PISTOL_ULT_SPEED', 'PISTOL_ULT_RANGE', 'PISTOL_ULT_HB'

    def __init__(self, ult, x, y, dx, dy):
        self.ult, self.x, self.y = ult, x, y
        n = math.hypot(dx, dy) or 1.0
        self.dx, self.dy = dx / n, dy / n
        self.travel = 0.0
        self.hit = set()
        self.age = 0.0
        self.gone = False                                # RailTrail이 본다

    def _touch(self, e):
        self.ult.bolt_hit(e)

    def _vanish(self):
        effects.spawn_bloom(self.x, self.y, self.ult.color, life=0.12, strength=0.6)
        self.gone = True
        game_world.remove_object(self)

    def update(self, dt):
        self.age += dt
        total = getattr(config, self.SPEED) * dt
        n = max(1, int(math.ceil(total / Bullet.STEP)))
        room = self.ult.weapon.owner.room
        h = getattr(config, self.HB) / 2
        for _ in range(n):
            self.x += self.dx * total / n
            self.y += self.dy * total / n
            self.travel += total / n
            if self.travel > getattr(config, self.RANGE) or (room is not None and room.tile_at_world(self.x, self.y) == '#'):
                self._vanish()
                return
            for e in list(game_world.world[game_world.LAYER_ENEMY]):
                if not e.alive or id(e) in self.hit:
                    continue
                el, eb, er, et = e.rect()
                if self.x - h < er and el < self.x + h and self.y - h < et and eb < self.y + h:
                    self.hit.add(id(e))
                    self._touch(e)

    def draw(self):
        effects.draw_loop(self.SHEET, int(round(self.x)) // 2 * 2, int(round(self.y)) // 2 * 2, self.age,
                          variant=effects.dir_variant(self.dx, self.dy))


class KiLance(KiBolt):
    """X3 쌍권총 궁극기 마지막의 기탄포: 두 총을 모은 큰 기 탄(시트 ki-lance: 앞머리 충격파 + 꼬리를 따라 흐르는 기운 고리).
    화면을 가로질러 날아가며(PISTOL_ULT_LANCE_RANGE) 닿은 적을 모두 꿰뚫어 씨앗을 박는다. 벽에 닿으면 크게 번진다."""
    SHEET = 'ki-lance'
    SPEED, RANGE, HB = 'PISTOL_ULT_LANCE_SPEED', 'PISTOL_ULT_LANCE_RANGE', 'PISTOL_ULT_LANCE_HB'

    def _touch(self, e):
        self.ult.lance_hit(e)

    def update(self, dt):
        """H5: 빛줄기(KiBeam)가 한 번에 끝까지 뻗으니 판정도 첫 프레임에 끝까지 간다 (닿은 적을 모두 꿰뚫는 규칙은 같다)."""
        super().update(getattr(config, self.RANGE) / getattr(config, self.SPEED) + 1e-3)

    def draw(self):
        pass                                             # H5: 그림은 일자 빛줄기(KiBeam)가 맡는다 (예전 ki-lance 머리는 그리지 않는다)

    def _vanish(self):
        effects.spawn_bloom(self.x, self.y, self.ult.color, big=True, life=0.25, strength=1.0)
        effects.spawn_impact(self.x, self.y, -self.dx, -self.dy, config.IMPACT_RAYS['enhanced'], self.ult.color, big=True)
        self.gone = True
        game_world.remove_object(self)


def lance_dir(dx, dy):
    """H5 기탄포의 방향: (시트 방향 번호, 단위 x, 단위 y). 수평에서 PISTOL_ULT_LANCE_SNAP도 안이면 정확히 수평으로 맞추고,
    아니면 ki-beam 시트에서 가장 가까운 방향(마디가 틈 없이 이어지는 정확한 방향, 조준과 3도 안)으로 맞춘다."""
    info = effects.sheet_info(KiBeam.SHEET)
    n = info['directions']
    a = math.degrees(math.atan2(dy, dx))
    snap = config.PISTOL_ULT_LANCE_SNAP
    if abs(a) <= snap:
        a = 0.0
    elif abs(a) >= 180.0 - snap:
        a = 180.0
    v = int(round(a / (360.0 / n))) % n
    sx, sy = info['steps'][v]                            # 그림 좌표 (아래가 +y)
    length = math.hypot(sx, sy)
    return v, sx / length, -sy / length


class KiBeam:
    """H5 (2026-11-29 사용자: "권총 궁극기 마지막에 강력한 한방을 발사할 때 빛줄기 1자로 나가게"): 기탄포의 곧은 빛줄기.
    총구에서 벽(또는 기탄포 사거리)까지 굵기가 같은 일자 빔이 한 번에 뻗는다. 구운 마디(ki-beam, 64방향, tools/make_fx2.py)를
    한 직선 위에 같은 간격으로 이어 붙인다 (실행 중 사각형 없음). 터지는 첫 장 -> 흐르는 몸(4장 반복) -> 가늘어지며 꺼진다."""
    SHEET = 'ki-beam'
    LIFE = 0.5
    # (끝나는 시각, 프레임 이름들: 같은 구간 안에서 30fps로 돌린다)
    TIMELINE = ((0.034, ('burst',)), (0.30, ('full0', 'full1', 'full2', 'full3')), (0.367, ('w66a', 'w66b')),
                (0.434, ('w40a', 'w40b')), (0.5, ('w20a', 'w20b')))

    def __init__(self, x, y, variant, room):
        info = effects.sheet_info(self.SHEET)
        self.variant = variant
        self.scale = info.get('scale', config.EFFECT_SCALE)
        a, b = info['steps'][variant]
        self.step = (a * self.scale, -b * self.scale)            # 마디 간격 (게임 좌표 px, 위가 +y)
        self.half = (int(round(a / 2)) * self.scale, -int(round(b / 2)) * self.scale)
        seg = math.hypot(*self.step)
        self.dx, self.dy = self.step[0] / seg, self.step[1] / seg
        self.x, self.y = int(x) // 2 * 2, int(y) // 2 * 2
        d = 0.0
        while d < config.PISTOL_ULT_LANCE_RANGE:                  # 벽까지 (기탄포 판정과 같은 끝)
            d += 12.0
            if room is not None and room.tile_at_world(self.x + self.dx * d, self.y + self.dy * d) == '#':
                break
        self.length = d
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= self.LIFE:
            game_world.remove_object(self)

    def frame(self):
        """지금 그릴 프레임 이름. 다 꺼졌으면 None."""
        for end, names in self.TIMELINE:
            if self.t < end:
                return names[int(self.t * 30) % len(names)]
        return None

    def draw(self):
        name = self.frame()
        if name is None:
            return
        import options
        info = effects.sheet_info(self.SHEET)
        fw, fh = info['frameSize']
        px, py = info['pivot']
        s = self.scale
        img = assets.image(f'effects/{self.SHEET}.png')
        glow = assets.image(f'light/glow_{self.SHEET}.png')
        left, bottom = info['beam_frames'].index(name) * fw, img.h - (self.variant + 1) * fh
        n = int(math.ceil(self.length / math.hypot(*self.step)))
        spots = [(self.x + self.half[0] + i * self.step[0] - px * s, self.y + self.half[1] + i * self.step[1] - (fh - py) * s)
                 for i in range(n)]
        ga = effects.GLOW_ALPHA * (0.5 if options.reduce_flash else 1.0)
        for x, y in spots:                                       # 빛 층을 먼저 다 깔고 (마디끼리 겹치지 않는다)
            assets.draw_clip_added(glow, left, bottom, fw, fh, x, y, '', s, ga)
        for x, y in spots:
            assets.draw_clip(img, left, bottom, fw, fh, x, y, '', s)


class BulletHole:
    """X3 (참고: Vlambeer 'The Art of Screenshake'의 영속성, Project Good Robot의 탄흔): 총알이 벽에 맞은 자리에 남는 작은 검은 점과
    잠깐 식는 불씨. LIFE초 뒤 사라지고, 한 번에 MAX개까지 (오래된 것부터 지운다). 구운 둥근 점('dots')으로 그린다."""
    LIFE = 3.0
    MAX = 40
    alive = []

    @classmethod
    def add(cls, x, y):
        cls.alive = [h for h in cls.alive if h in game_world.world[game_world.LAYER_EFFECT]]
        while len(cls.alive) >= cls.MAX:
            game_world.remove_object(cls.alive.pop(0))
        h = cls(x, y)
        cls.alive.append(h)
        game_world.add_object(h, game_world.LAYER_EFFECT)
        return h

    def __init__(self, x, y):
        self.x, self.y, self.t = x, y, 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= self.LIFE:
            game_world.remove_object(self)

    def draw(self):
        k = 1.0 - max(0.0, (self.t - self.LIFE * 0.6) / (self.LIFE * 0.4))     # 마지막 4할 동안 옅어진다
        effects.draw_dot(self.x, self.y, (16, 18, 24), 0, alpha=0.9 * k, glow=False)
        if self.t < 0.35:                                       # 갓 맞은 자리는 잠깐 빨갛게 식는다
            effects.draw_dot(self.x, self.y, (255, 170, 90), 0, alpha=1.0 - self.t / 0.35, glow=True)


class ShellCasing:
    """난사의 탄피: 작은 놋쇠 조각이 뒤로 튀었다가 떨어진다."""
    GRAVITY = -1900.0

    def __init__(self, x, y, back):
        import random
        self.x, self.y = x, y
        self.vx, self.vy = back * random.uniform(160, 300), random.uniform(260, 420)
        self.time = 0.0

    def update(self, dt):
        self.time += dt
        self.vy += self.GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.time >= 0.45:
            game_world.remove_object(self)
            assets.play_new('pistol_shell')                          # W-F: 탄피가 떨어지는 팅 (예전 묶음은 조용히)

    def draw(self):
        x, y = int(self.x) // 2 * 2, int(self.y) // 2 * 2
        flip = int(self.time * 30) % 2
        assets.draw_rect_color(x, y, 4 if flip else 2, 2 if flip else 4, (235, 200, 110))


class MuzzleFlash:
    """총구 섬광: 흰 사각 심 + 앞쪽으로 뻗는 짧은 빛살 세 줄, 0.06초. 작은 빛 번짐."""
    LIFE = 0.06

    def __init__(self, x, y, dx, dy, big=False):
        n = math.hypot(dx, dy) or 1.0
        self.x, self.y, self.dx, self.dy, self.big = x, y, dx / n, dy / n, big
        self.time = 0.0
        effects.spawn_bloom(x, y, BULLET_COLORS[big][1], big=big, life=0.08, strength=0.5)
        effects.spawn('muzzle-big' if big else 'muzzle', int(x) // 2 * 2, int(y) // 2 * 2,
                      variant=effects.dir_variant(self.dx, self.dy))      # 구운 32방향 섬광 (세 장)

    def update(self, dt):
        self.time += dt
        if self.time >= self.LIFE:
            game_world.remove_object(self)

    def draw(self):
        pass                                             # 그림은 만들 때 띄운 시트(muzzle)가 그린다


class Tracer:
    """궁극기 연출용 날아가는 총알 줄기 (판정 없음)."""

    def __init__(self, x, y, vx, vy, life, big=False):
        self.x, self.y, self.vx, self.vy, self.life, self.big = x, y, vx, vy, life, big
        n = math.hypot(vx, vy) or 1.0
        self.dx, self.dy = vx / n, vy / n
        self.shrapnel = False

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        if self.life <= 0:
            game_world.remove_object(self)

    def draw(self):
        Bullet.draw(self)


# =====================================================================================================
# 헤이즈 건틀릿 (특수, 소모형): 좌클릭을 누르는 동안 게이지를 초당 10%씩 태워(5% 아래로는 안 내려감) 충전하고,
# 떼면 조준 방향으로 몸째 돌진해 처음 닿은 적에 주먹을 박는다 (2026-11-24 충격파 발사 -> 돌진 강타). 충전이 많을수록
# 멀리·세게. 게이지가 너무 오를 때 일부러 쓰는 "배출" 무기다.
# 노멀: 충전 0.9초 / 각성: 0.65초, 크기 x1.3 / 위험: 충전 없이 즉시 끝까지 돌진, 게이지 -15% 고정, 크기 x1.6.
# E 강화: 충전 시간 절반, 크기·피해 x1.5, 둘레 충격 x2. 2단계는 부딪힌 자리에서 양옆 충격파.
# =====================================================================================================
class Gauntlet(Pipe):
    """헤이즈 건틀릿 (2026-11-29 W-A 개편): 평타는 게이지 없이 그냥 주먹 3연타. 누르고 있으면(공통 차징, src/charge.py)
    가득 찬 순간 조준 쪽으로 몸째 돌진해 처음 닿은 적에게 주먹을 박는다(돌진 강타, 2026-11-24의 완충 강타 그대로).
    건틀릿은 어떤 공격도 게이지를 쓰지 않는다. 대시·공중 = 짧은 돌진, 공중에서 아래로 = 내리꽂기(땅에 닿으면 둘레를 친다).
    E 강화 = 바로 돌진 강타(강화 피해), 2단계는 부딪힌 자리에서 양옆 충격파 + 블러."""
    IMPACT = 'impact_gauntlet'
    name = '건틀릿'
    weapon_id = 'gauntlet'
    base_damage = config.GAUNTLET_DAMAGE

    def __init__(self, owner):
        super().__init__(owner)
        self.rush = None               # 돌진 중이면 그 정보 (dict), 아니면 None
        self.ult_gather = False        # 궁극기 모으는 중 (주먹을 당긴 자세)

    @property
    def rushing(self):
        return self.rush is not None

    @property
    def ready(self):
        return self.cooldown <= 0 and self.rush is None

    def charge_ready(self):
        """공통 차징이 가득 찼을 때 나갈 수 있는가 (X4): 돌진 쿨다운(0.85초)을 기다리지 않고 돌진·형태 동작만 끝났으면.
        공중에서 누르면 짧은 돌진이 먼저 나가 쿨다운이 남아, 내려찍기가 착지 뒤로 밀려 지상 돌진이 나갔다."""
        return self.rush is None and getattr(self, 'form_state', None) is None

    @property
    def charging(self):
        """주먹을 당긴 자세인가: 공통 차징이 차오르는 중이거나 궁극기를 모으는 중 (Player._weapon_pose)."""
        import charge
        return charge.active(self.owner) or self.ult_gather

    @property
    def charge_ratio(self):
        import charge
        return charge.ratio(self.owner)

    def current_kind(self):
        kind = self.ult_kind()
        if kind in ('dash', 'jump'):                 # 대시·점프: 짧은 돌진
            return 'gauntlet_dash' if kind == 'dash' else 'gauntlet_air'
        return 'gauntlet'

    def charge_need(self):
        """공통 차징이 가득 차는 시간. v7 '고속 충전' 증강이 줄인다."""
        import mutations
        need = config.CHARGE_TIME
        if mutations.has(self.owner, 'charge_fast'):
            need *= mutations.CHARGE_FAST
        return need

    def knock_mult(self):
        import mutations
        return mutations.CRASH_KNOCK if mutations.has(self.owner, 'crash_knock') else 1.0

    def _size(self, enhanced):
        return config.GAUNTLET_SIZE.get(self.owner.gauge.zone, 1.0) * (config.GAUNTLET_ENHANCED_MULT if enhanced else 1.0)

    def try_attack(self):
        if not self.ready or getattr(self, 'form_state', None) is not None:
            return False
        if self._try_ultimate():
            return True
        p = self.owner
        kind = self.current_kind()
        if kind in ('gauntlet_dash', 'gauntlet_air'):               # 대시·점프: 바로 짧게 돌진 (게이지 소모 없음)
            enhanced = self._take_level()
            ax, ay = p.aim_vector()
            dive = kind == 'gauntlet_air' and ay < -0.5              # 공중에서 아래로: 내리꽂기
            self._start_rush(config.GAUNTLET_QUICK_RATIO, enhanced, self._size(enhanced), config.GAUNTLET_RUSH_QUICK, dive)
            self.last_kind = kind
            return True
        import forms
        if forms.active(self) and not p.gauge.enhanced:             # v8 형태 '연속 권격'
            return forms.gauntlet_attack(self)
        if p.gauge.enhanced:                                        # E 강화: 바로 돌진 강타 (강화 피해)
            enhanced = self._take_level()
            self._start_rush(1.0, enhanced, self._size(enhanced), config.GAUNTLET_RUSH_MAX)
            return True
        self._punch()
        return True

    def _punch(self):
        """평타: 그냥 주먹 (1·2타 잽, 3타 스트레이트). 게이지를 쓰지 않는다."""
        p = self.owner
        ax, ay = p.aim_vector()
        cx, cy = p.center
        fx = self._fx(False)
        self.combo = self.combo % 3 + 1 if self.combo_left > 0 else 1
        third = self.combo == 3
        self.last_kind, self.last_enhanced = 'gauntlet', False
        self.level = 0
        self.hit_kind = 'finisher' if third else 'normal'
        p.start_punch('blast')
        if p.on_ground:
            p.lunge_vx = (1 if ax >= 0 else -1) * config.GAUNTLET_PUNCH_STEP * (1.5 if third else 1.0)
        if not assets.play_new(f'punch_{self.combo}', borrow=False):    # W-F: 주먹 전용 소리 (예전 묶음은 휘두르기 그대로)
            self._swing_sound('swing_3' if third else f'swing_{self.combo}', False)
        size = min(1.25, self._size(False))
        fist_x, fist_y = cx + ax * 60 * size, cy + ay * 60 * size
        effects.spawn_bloom(fist_x, fist_y, fx['damage_color'], life=0.1, strength=0.5 if third else 0.3)
        if config.GAUNTLET_PUNCH_BURST:                                 # K4 (12/10 사용자 "건틀릿 평타 이펙트 추가"): 주먹 앞에서 터지는 압력
            d = config.GAUNTLET_PUNCH_BURST_AT * size                   # 단계 = 연타 단계(3타가 가장 크다), 색 = 구간 색 (철파이프 평타처럼)
            color = config.ZONE_GLOW.get(p.gauge.zone, config.ZONE_GLOW['NORMAL'])
            game_world.add_object(effects.TintFx('k4-punch', cx + ax * d, cy + ay * d, color,
                                                 variant=(self.combo - 1) * PUNCH_DIRS + effects.dir_variant(ax, ay, PUNCH_DIRS)),
                                  game_world.LAYER_EFFECT)
        damage = self._damage(config.GAUNTLET_PUNCH_MULT[self.combo - 1])
        scale = config.GAUNTLET_PUNCH_REACH * size * self._reach()
        for e in self._targets(lambda e: self._in_arc(e, cx, cy, ax, ay, scale=scale)):
            self._hit(e, damage, config.PIPE_FINISHER_GAIN if third else config.GAIN_HIT, fx, big=third,
                      shake=1.3 if third else 1.0, extra=not third)
        if third:
            effects.add_trauma(config.SHAKE_FINISHER * 0.6)
        self.cooldown = self.cooldown_max = config.GAUNTLET_PUNCH_COOLDOWN[self.combo - 1]
        self.combo_left = self.cooldown + config.GAUNTLET_PUNCH_WINDOW
        if third:
            self.combo_left = 0.0

    def update(self, dt):
        super().update(dt)
        if self.ult_gather and not _owner_ult_alive(self.owner):    # F1 1-1 방어: 모으던 궁극기가 지워졌다(방 전환)
            self.ult_gather = False
        if self.rush is not None:
            self._update_rush(dt)
            return
        if self.charging:
            import mutations
            if mutations.has(self.owner, 'charge_parry'):           # v8 충전 '쳐 내기': 차징하는 동안 가까이 온 적 투사체를 지운다
                _parry_shots(self.owner, mutations.CHARGE_PARRY)

    # ----- W-A 공통 차징 공격 (2026-11-29) -----
    def charge_attack(self):
        """건틀릿 지상 차징 (사용자 지정): 앞으로 돌진하며 치는 주먹 = 완충 돌진 강타. 게이지를 쓰지 않는다."""
        self._start_rush(1.0, False, self._size(False), config.GAUNTLET_RUSH_MAX, sound='charge_gauntlet')

    def dash_execution(self, enemy):
        return GauntletExecution(self, enemy)

    def charge_plunge(self):
        """건틀릿 점프 차징: 곧장 아래로 내리꽂기 (완충 피해, 착지 충격 반지름 크게). 이동은 돌진 코드를 그대로 쓴다."""
        p = self.owner
        size = max(self._size(False), config.CHARGE_PLUNGE['gauntlet']['size'])
        self._start_rush(config.CHARGE_PLUNGE['gauntlet']['mult'], False, size, config.GAUNTLET_RUSH_MAX, dive=True, aim=(0.0, -1.0),
                         sound='charge_dive')
        self.rush['left'] = config.CHARGE_PLUNGE_TIME
        self.rush['plunge'] = True

    # ----- 돌진 -----
    def _start_rush(self, ratio, enhanced, size, dist, dive=False, aim=None, sound='gauntlet_rush'):
        import mutations
        p = self.owner
        ax, ay = aim or p.aim_vector()
        if dive:
            ay = min(ay, -0.5)
            p.vy = 0.0
        elif p.on_ground and ay < 0.2:                               # 땅 위: 바닥으로는 못 파고드니 수평으로
            ax, ay = (math.copysign(1.0, ax) if abs(ax) > 0.05 else float(p.face_dir)), 0.0
        n = math.hypot(ax, ay) or 1.0
        dx, dy = ax / n, ay / n
        fx = self._fx(enhanced)
        damage = self._damage(0.4 + 0.6 * ratio) * (config.GAUNTLET_ENHANCED_MULT * self._stack() if enhanced else 1.0)
        full = ratio >= 1.0
        if full and mutations.has(p, 'charge_power'):    # v7 '꽉 쥔 주먹'
            damage *= mutations.CHARGE_POWER
        if full and mutations.has(p, 'charge_vent') and p.gauge.zone == 'CRITICAL':   # W3 '방열 주먹'
            _vent_burst(self, damage, fx)
        speed = config.GAUNTLET_RUSH_SPEED * (1.15 if dive else 1.0)
        self.rush = dict(dx=dx, dy=dy, speed=speed, left=(config.GAUNTLET_DIVE_TIME if dive else dist / speed),
                         damage=damage, size=size, enhanced=enhanced, full=full, fx=fx, dive=dive,
                         collapse=full and mutations.has(p, 'charge_evo'),            # v7 진화 '헤이즈 붕괴'
                         level=self.level if enhanced else 0,
                         px=None, py=None, last_dt=0.0, trail=0.0)
        self.last_kind, self.last_enhanced = 'gauntlet', enhanced
        p.start_punch('blast_down' if dive else 'blast')
        if dy != 0.0:
            p.vy = 0.0
        # W-F: 돌진 전용 소리 sound (v5). 예전 묶음은 대시 + 구간(큰 충전은 방전) 소리 둘 그대로
        assets.play_new(sound, 'dash', 'overload_zap' if size >= 1.5 else fx['sound'])
        effects.add_trauma(0.15 + 0.12 * size)
        cx, cy = p.center
        effects.spawn_bloom(cx + dx * 30, cy + dy * 30, fx['damage_color'], life=0.12, strength=0.7)
        if p.on_ground:
            effects.spawn('dust-land', p.x, p.y, duration=0.3)                  # 박차고 나간 발밑 먼지
        game_world.add_object(RushTrail(self, fx['damage_color'], size), game_world.LAYER_EFFECT)
        self.cooldown = self.cooldown_max = config.GAUNTLET_COOLDOWN
        self._finish(enhanced)

    def rush_velocity(self):
        """돌진하는 동안 주인공 속도 (Player._apply_swing_motion이 쓴다). 돌진 중이 아니면 None.
        땅 위 수평 돌진은 vy가 None: 중력을 그대로 받아 바닥을 따라간다 (발판 끝에서는 떨어진다)."""
        r = self.rush
        if r is None:
            return None
        return r['dx'] * r['speed'], (None if r['dy'] == 0.0 else r['dy'] * r['speed'])

    def on_put_away(self):
        """다른 무기로 바꿨다: 돌진을 끊는다 (돌진 정보가 남으면 다시 들 때 멈추지 않는다). 차징은 charge.tick이 끊는다."""
        super().on_put_away()
        self.rush = None
        self.ult_gather = False

    def _update_rush(self, dt):
        r, p = self.rush, self.owner
        if r.get('ult') is not None:                                 # 궁극기 '유성 돌진'(K3부터 되돌림 값 'meteor'): 이동만 여기 것, 판정은 GauntletUlt
            if r['ult'] not in game_world.world[game_world.LAYER_EFFECT]:   # F1 1-1 방어: 궁극기가 지워졌다(방 전환)
                self.rush = None
            return
        if p.state in ('HIT', 'DEAD') or p.stunned:
            self.rush = None
            return
        if r['px'] is not None:                                      # 지난 프레임에 얼마나 갔나 (벽·바닥에 막혔나)
            if r['dive'] and p.on_ground:
                self._dive_land()
                return
            went = math.hypot(p.x - r['px'], p.y - r['py'])
            if went < r['speed'] * r['last_dt'] * 0.3:
                self._end_rush(wall=True)
                return
        r['px'], r['py'], r['last_dt'] = p.x, p.y, dt
        cx, cy = p.center
        hx, hy = cx + r['dx'] * config.GAUNTLET_RUSH_REACH, cy + r['dy'] * config.GAUNTLET_RUSH_REACH
        reach = config.GAUNTLET_RUSH_HIT * min(1.4, r['size'])
        for enemy in ([] if r.get('plunge') else list(game_world.world[game_world.LAYER_ENEMY])):   # 점프 차징은 땅까지 꿰뚫는다
            if enemy.alive and Pipe._within(enemy, hx, hy, reach):
                self._impact(enemy)
                return
        r['left'] -= dt
        if r['left'] <= 0:
            self._end_rush()
            return
        p.punch_left = max(p.punch_left, p.punch_total * 0.7)          # 주먹을 뻗은 자세로 날아간다
        p.invuln_left = max(p.invuln_left, dt * 2)                     # 돌진 중에는 맞지 않는다 (짧다)
        p.steady_left = max(p.steady_left, dt * 2)
        r['trail'] -= dt
        if r['trail'] <= 0:                                            # 잔상
            r['trail'] = 0.022
            p.afterimages.append([p.x, p.y, p.face_dir, config.AFTERIMAGE_LIFE, p._body_frame()])

    def _end_rush(self, wall=False):
        """아무도 못 맞히고 끝났다 (끝까지 갔거나 벽에 막혔다)."""
        r, p = self.rush, self.owner
        self.rush = None
        p.lunge_vx = r['dx'] * 260 if p.on_ground else 0.0              # 조금 미끄러지며 선다
        p.punch_left = min(p.punch_left, p.punch_total * 0.5)            # 회수 자세로
        cx, cy = p.center
        if wall:
            effects.spawn_impact(cx + r['dx'] * 30, cy + r['dy'] * 30, -r['dx'], -r['dy'], 6, (220, 220, 230))
            effects.add_trauma(config.SHAKE_HIT)
            assets.play_new('gauntlet_wall', 'land')                  # W-F: 벽에 막힘 (예전 묶음은 착지 소리)
        else:
            effects.spawn('puff', cx + r['dx'] * 30, cy, duration=0.25)

    def _impact(self, enemy):
        """처음 닿은 적에 주먹이 박혔다: 큰 일격 + 날려 보내기 + 둘레 충격."""
        import mutations
        r, p = self.rush, self.owner
        self.rush = None
        damage = r['damage']
        counter = _in_windup(enemy) and any(mutations.has(p, m) for m in
                                            ('counter_power', 'counter_guard', 'counter_gain', 'counter_evo'))
        if counter:                                      # v7 반격: 예고 중인 적을 쳤다
            damage *= mutations.COUNTER_POWER if mutations.has(p, 'counter_power') else 1.0
            _counter_success(p, enemy, self)
        size = r['size']
        blur = r['enhanced'] and r.get('level', 0) >= 2                # W-A: 강화 2단계가 적과 부딪히면 블러 (그 밖에는 화면이 지저분해진다)
        snap = _enemy_snap(enemy) if blur else None
        killed = self._hit(enemy, damage, config.GAIN_HIT, r['fx'], big=True, shake=1.4 + 0.5 * size,
                           stop=1.6 + 0.4 * size, blast=r['enhanced'], extra=False)
        ex, ey = enemy.center
        if blur:
            effects.spawn_blur(ex, ey, r['fx']['damage_color'], p, victims=[snap] if snap else None, centers=[(ex, ey)])
        side = (1 if r['dx'] > 0 else -1) if abs(r['dx']) > 0.2 else (1 if ex >= p.x else -1)
        if not killed and enemy.alive and not getattr(enemy, 'BOSS', False):   # 크게 날아간다 (충돌 갈래는 Fling이 벽·기절·연쇄)
            weight = config.ENEMY_WEIGHT.get(getattr(enemy, 'kind', ''), 1.0)
            speed = config.GAUNTLET_KNOCK * min(1.3, size) * self.knock_mult() / weight
            game_world.add_object(Fling(self, enemy, damage, side * speed), game_world.LAYER_EFFECT)
        self._impact_burst(ex, ey, damage, r, exclude={id(enemy)})
        if r['collapse']:
            _collapse_burst(self, (ex, ey), damage, r['fx'])
        p.vx = 0.0
        p.lunge_vx = -side * 220 if p.on_ground else 0.0                 # 반동으로 살짝 튕겨 선다
        if not p.on_ground:
            p.vy = max(p.vy, 320.0)
        p.punch_left = p.punch_total * 0.5

    def _dive_land(self):
        """내리꽂기가 땅에 닿았다: 발밑 둘레를 친다."""
        r, p = self.rush, self.owner
        self.rush = None
        if r.get('plunge'):                                            # W-F: 점프 차징 착지 (예전 묶음은 조용히)
            assets.play_new('charge_land_gauntlet', borrow=False)     # K2: 충격파 기둥 (W-F v5는 공통 착지 charge_land)
            # Y3: 주먹을 내리꽂은 자리에서 주황 충격파 기둥이 솟고 바닥이 들린다 (plunge-gauntlet). 바닥 충격·폭발·고리(공통 그림)는 뺀다
            effects.spawn('plunge-gauntlet', p.x, p.y)
            effects.spawn_bloom(p.x, p.y + 60, config.Y3_EXEC_COLORS['gauntlet'], big=True, life=0.22, strength=1.0)
            effects.add_kick(0, -1, 10)
            self._impact_burst(p.x, p.y + config.PLAYER_HB_H / 2, r['damage'], r, exclude=set(), mult=1.0, fx_shown=False)
            p.punch_left = p.punch_total * 0.5
            return
        effects.ground_slam(p.x, p.y, power=0.9 + 0.3 * r['size'], color=r['fx']['damage_color'])
        self._impact_burst(p.x, p.y + config.PLAYER_HB_H / 2, r['damage'], r, exclude=set(), mult=1.0)
        p.punch_left = p.punch_total * 0.5

    def _impact_burst(self, x, y, damage, r, exclude, mult=None, fx_shown=True):
        """부딪힌 자리의 충격: 둘레 적에게 약한 피해, 빛·고리·방사선·흔들림. 강화 2단계면 양옆으로 충격파가 퍼진다.
        fx_shown=False(Y3 점프 차징 착지)면 폭발·고리·바닥 충격 그림은 부르는 쪽이 따로 그린다 (피해·흔들림·충격파는 그대로)."""
        p = self.owner
        size, enhanced, fx = r['size'], r['enhanced'], r['fx']
        color = fx['damage_color']
        radius = config.GAUNTLET_IMPACT_RADIUS * size * (1.4 if enhanced else 1.0)
        if mult is None:
            mult = config.GAUNTLET_SPLASH * (2.0 if enhanced else 1.0)
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            if e.alive and id(e) not in exclude and Pipe._within(e, x, y, radius):
                self._hit(e, damage * mult, config.GAIN_HIT, fx, big=mult >= 1.0, shake=0.5, stop=0.4, extra=False)
        assets.play_new('gauntlet_burst')                              # W-F: 부딪힌 자리의 헤이즈 폭발 (예전 묶음은 조용히)
        if fx_shown:
            effects.spawn('haze-blast', x, y - 40, duration=0.35)
            effects.spawn_ring(x, y, color, radius_max=int(radius * 1.3), life=0.22)
            effects.spawn_ring(x, y, (255, 255, 255), radius_max=int(radius * 0.7), life=0.14)
            effects.spawn_bloom(x, y, color, big=True, life=0.22, strength=1.0)
            effects.spawn_impact(x, y, r['dx'], r['dy'], 14, color, big=True)
        effects.add_trauma(0.3 + 0.2 * size)
        if r['full'] or size >= 1.5:
            effects.request_flash(0.035)
        if p.on_ground and fx_shown:
            effects.ground_slam(x, p.y, power=0.5 + 0.3 * size, color=color)
        if enhanced and self.level >= 2:                 # 2단계: 부딪힌 자리에서 양옆으로 땅을 타는 충격파
            for side in (-1, 1):
                game_world.add_object(Blast(self, x + side * 30, y, side, 0.0, damage * 0.6, 0.9, fx, enhanced),
                                      game_world.LAYER_EFFECT)


def _vent_burst(weapon, damage, fx):
    """W3 '방열 주먹': 게이지 VENT[0]%를 태워 몸 둘레로 터뜨린다 (위험 구간 완충 강타)."""
    import mutations
    p = weapon.owner
    burn, radius, mult = mutations.VENT
    p.gauge.add(-burn, 'vent')
    cx, cy = p.center
    color = mutations.FAMILIES['gauntlet_charge']['color']
    effects.spawn('haze-blast', cx, cy - 40, duration=0.5)
    effects.spawn_ring(cx, cy, color, radius_max=radius)
    effects.spawn_bloom(cx, cy, color, big=True, life=0.3, strength=0.9)
    effects.add_trauma(config.SHAKE_FINISHER)
    effects.float_text(cx, cy + 120, f'게이지 -{burn}%', color, life=0.7)
    assets.play_new('mut_vent', 'overload_zap')
    for e in list(game_world.world[game_world.LAYER_ENEMY]):
        if not e.alive:
            continue
        ex, ey = e.center
        if math.hypot(ex - cx, ey - cy) <= radius:
            weapon._hit(e, damage * mult, 0, fx, big=True, shake=1.2, stop=1.0, extra=False)


class RushTrail:
    """돌진 강타 궤적: 지나온 자리에 대시 궤적과 같은 빛줄기(DashStreak) + 주먹 앞 빛. 돌진이 끝나면 짧게 옅어진다."""
    FADE = 0.18

    def __init__(self, weapon, color, size):
        self.weapon, self.color, self.size = weapon, color, size
        self.points = []
        self.fade = 0.0
        self.age = 0.0
        self.dir = (1.0, 0.0)
        self.streak = None

    def update(self, dt):
        self.age += dt
        w = self.weapon
        if w.rush is not None and self.fade == 0.0:
            self.points.append(w.owner.center)
            del self.points[:-9]
            self.dir = (w.rush['dx'], w.rush['dy'])
        else:
            self.fade += dt
            if self.fade >= self.FADE:
                game_world.remove_object(self)

    def draw(self):
        if len(self.points) < 2:
            return
        # 대시 궤적과 같은 그림(굵은 흰 속도 줄기 + 일렁이는 색 띠 + 번지는 빛)을 주먹 뒤에 끌고 간다. 돌진이 끝나면 가늘어지며 사라진다
        if self.streak is None:
            self.streak = DashStreak((0, 0, 0, 0), life=0.5, width=int(20 * min(1.6, self.size)) + 10, color=self.color)
        (x0, y0), (x1, y1) = self.points[0], self.points[-1]
        self.streak.path = (x0, y0, x1, y1)
        self.streak.t = min(self.age, 0.1) if self.fade == 0.0 else 0.1 + 0.4 * self.fade / self.FADE
        self.streak.draw()
        if self.fade == 0.0:                              # 주먹 앞 빛 (빛 층)
            dx, dy = self.dir
            img = assets.image('light/dot_48.png')
            img.opacify(0.8)
            assets.draw_image_added(img, int(x1 + dx * 34), int(y1 + dy * 34) - img.h // 2, color=self.color, times=1)
            img.opacify(1.0)


class Blast:
    """건틀릿 충격파 (11/24부터 기본 공격은 돌진 강타): 강화 2단계 양옆 충격파·'역류'가 되돌린 투사체.
    날아가며 닿는 적을 모두 친다(관통). 벽에 닿으면 터진다."""

    def __init__(self, weapon, x, y, dx, dy, damage, size, fx, enhanced):
        self.weapon, self.x, self.y, self.dx, self.dy = weapon, x, y, dx, dy
        self.damage, self.size, self.fx, self.enhanced = damage, size, fx, enhanced
        self.radius = config.GAUNTLET_RADIUS * size
        self.life = config.GAUNTLET_LIFE
        self.time = 0.0
        self.hit = set()
        self.sprite = 's' if size < 1.2 else 'm' if size < 1.5 else 'l'
        self.collapse = False                            # v7 '헤이즈 붕괴': 처음 맞힌 자리에서 폭발
        self.reflected = False                           # v7 '역류': 적 투사체를 되돌린 충격파

    def update(self, dt):
        self.time += dt
        self.life -= dt
        step = config.GAUNTLET_SPEED * dt
        self.x += self.dx * step
        self.y += self.dy * step
        room = self.weapon.owner.room
        if self.life <= 0 or (room is not None and room.tile_at_world(self.x, self.y) == '#'):
            effects.spawn('haze-blast', self.x, self.y - 40, duration=0.35)
            if self.collapse:                            # 아무도 못 맞혀도 끝난 자리에서 터진다
                self.collapse = False
                _collapse_burst(self.weapon, (self.x, self.y), self.damage, self.fx)
            game_world.remove_object(self)
            return
        for enemy in list(game_world.world[game_world.LAYER_ENEMY]):
            if not enemy.alive or id(enemy) in self.hit:
                continue
            if Pipe._within(enemy, self.x, self.y, self.radius):
                self.hit.add(id(enemy))
                import mutations
                p = self.weapon.owner
                damage = self.damage
                counter = _in_windup(enemy) and any(mutations.has(p, m) for m in
                                                    ('counter_power', 'counter_guard', 'counter_gain', 'counter_evo'))
                if counter:                              # v7 반격: 예고 중인 적을 쳤다
                    damage *= mutations.COUNTER_POWER if mutations.has(p, 'counter_power') else 1.0
                    _counter_success(p, enemy, self.weapon)
                killed = self.weapon._hit(enemy, damage, config.GAIN_HIT, self.fx, big=self.size >= 1.5 or counter,
                                          shake=1.0 + 0.5 * self.size, stop=1.2, blast=self.enhanced, extra=False)
                if (not killed and not getattr(enemy, 'BOSS', False) and
                        any(mutations.has(p, m) for m in ('crash_wall', 'crash_stun', 'crash_evo', 'crash_rebound'))):   # v7 충돌 갈래: 날아간다
                    side = 1 if self.dx >= 0 else -1
                    speed = config.GAUNTLET_KNOCK * 0.7 * min(1.0, self.size) * self.weapon.knock_mult()
                    game_world.add_object(Fling(self.weapon, enemy, damage, side * speed), game_world.LAYER_EFFECT)
                if self.collapse:
                    self.collapse = False
                    _collapse_burst(self.weapon, enemy.center, damage, self.fx)

    def draw(self):
        img = assets.image(f'sprites/unified/proj_blast_{self.sprite}_{int(self.time * 16) % 2 + 1}.png')
        assets.draw_image(img, self.x, self.y - img.h // 2, 'h' if self.dx < 0 else '')


def _in_windup(enemy):
    """적이 공격 예고 중인가 (반격 갈래). 기술을 시작했고 아직 판정이 나오기 전."""
    stats = getattr(enemy, 'stats', {}) or {}
    return (getattr(enemy, 'state', None) == 'ATTACK' and
            getattr(enemy, 'attack_time', 99.0) < stats.get('windup', 0.0))


def _counter_success(p, enemy, weapon):
    """반격 성공: 무적·게이지·역류(진화), 흰 번쩍임과 글자."""
    import mutations
    cx, cy = p.center
    effects.float_text(cx, cy + 130, '반격!', mutations.FAMILIES['gauntlet_counter']['color'], big=True, life=0.7)
    effects.spawn_bloom(*enemy.center, (255, 255, 255), big=True, life=0.2, strength=0.9)
    if mutations.has(p, 'counter_guard'):
        p.invuln_left = max(p.invuln_left, mutations.COUNTER_GUARD)
        p.steady_left = max(getattr(p, 'steady_left', 0.0), mutations.COUNTER_GUARD)   # 무적이어도 깜빡이지 않는다
    if mutations.has(p, 'counter_gain'):
        p.gauge.add(mutations.COUNTER_GAIN, 'hit')
    if mutations.has(p, 'counter_evo'):
        _backflow(p, weapon)
    if mutations.has(p, 'duo_counter_ring'):           # v8 합성 '반격 탄막': 다른 칸의 쌍권총이 사방으로 쏜다
        for w in getattr(p, 'weapons', None) or ():
            if w is not None and w.weapon_id == 'pistol':
                w.ring_burst()
                break


def _backflow(p, weapon):
    """v7 진화 '역류': 흰 고리 충격파가 둘레의 적 투사체를 되돌린다 (투사체 -> 주인공 반대쪽으로 나는 충격파)."""
    import mutations
    radius, mult = mutations.BACKFLOW
    cx, cy = p.center
    effects.spawn_ring(cx, cy, (255, 255, 255), radius_max=radius, life=0.25)
    effects.request_flash(0.04)
    for o in list(game_world.world[game_world.LAYER_EFFECT]):
        if getattr(o, 'player', None) is not p or not hasattr(o, 'damage') or not hasattr(o, 'x'):
            continue                                     # 적 투사체만 (주인공을 노리는 것)
        dx, dy = o.x - cx, o.y - cy
        d = math.hypot(dx, dy)
        if d > radius:
            continue
        game_world.remove_object(o)
        ux, uy = (dx / d, dy / d) if d > 1 else (p.face_dir, 0.0)
        back = Blast(weapon, o.x, o.y, ux, uy, max(8.0, o.damage * mult), 0.9, weapon._fx(False), False)
        back.reflected = True
        game_world.add_object(back, game_world.LAYER_EFFECT)


PARRY_KINDS = ('Scrap', 'Lob', 'Debris', 'HazeBullet', 'Bolt')   # Bolt: N-05·N-08의 결정 조각 (O3)   # 쳐 낼 수 있는 날아오는 것 (충격파·장판·증기는 못 쳐 낸다)


def _parry_shots(p, radius):
    """주인공을 노리는 적 투사체 가운데 radius 안에 온 것을 쳐 낸다 (불꽃 + 소리). 쳐 낸 수를 돌려준다."""
    cx, cy = p.center
    n = 0
    for o in list(game_world.world[game_world.LAYER_EFFECT]):
        if type(o).__name__ not in PARRY_KINDS or getattr(o, 'player', None) is not p or getattr(o, 'y', None) is None:
            continue
        if math.hypot(o.x - cx, o.y - cy) > radius:
            continue
        game_world.remove_object(o)
        effects.spawn_impact(o.x, o.y, o.x - cx, o.y - cy, 8, (255, 220, 160), big=True)
        effects.spawn_bloom(o.x, o.y, (255, 220, 160), life=0.14, strength=0.8)
        effects.spawn_flare(o.x, o.y, (255, 210, 140))
        effects.spawn_ring(o.x, o.y, (255, 200, 120), radius_max=70, life=0.16)
        n += 1
    if n:
        assets.play_sound('impact_gauntlet')
        effects.add_trauma(config.SHAKE_HIT)
    return n


def _collapse_burst(weapon, center, damage, fx):
    """v7 진화 '헤이즈 붕괴': 폭발 원 + 화면 번쩍 + 큰 빛. 둘레 적 모두에게 피해."""
    import mutations
    radius, mult = mutations.COLLAPSE
    x, y = center
    effects.spawn('haze-blast', x, y - 40, duration=0.5)
    effects.spawn_ring(x, y, (255, 200, 120), radius_max=radius, life=0.3)
    effects.spawn_bloom(x, y, (255, 230, 180), big=True, life=0.3, strength=1.0)
    effects.request_flash(0.06)
    effects.add_trauma(config.SHAKE_FINISHER * 1.2)
    assets.play_sound('impact_enh2')
    for enemy in list(game_world.world[game_world.LAYER_ENEMY]):
        if enemy.alive and Pipe._within(enemy, x, y, radius):
            weapon._hit(enemy, damage * mult, config.GAIN_HIT, fx, big=True, shake=1.0, extra=False)


class Fling:
    """v7 충돌 갈래: 강타로 날아가는 적을 잠깐 지켜본다. 벽에 막히면 '벽꽝' 피해, 멈추면 '뇌진탕' 기절,
    날아가다 다른 적에 닿으면 '연쇄 충돌'(그 적도 같은 쪽으로 날아간다)."""

    def __init__(self, weapon, enemy, damage, speed, chained=()):
        self.weapon, self.enemy, self.damage = weapon, enemy, damage
        self.time = 0.0
        self.speed = speed                               # 날아가는 속도 (부호 = 방향). 적의 원래 감속보다 천천히 줄인다
        self.prev_vx = enemy.vx = speed
        self.done = set(id(e) for e in chained) | {id(enemy)}
        self.rebounded = False                           # W3 '되튐': 벽에서 한 번 튕겼다

    def update(self, dt):
        import mutations
        e, p = self.enemy, self.weapon.owner
        self.time += dt
        if not e.alive:
            game_world.remove_object(self)
            return
        fast = abs(self.prev_vx) > 150
        if e.state == 'HIT':
            e.hit_left = max(e.hit_left, 0.05)
        if fast and abs(e.vx) < 1.0:                      # 벽에 막혔다 (stop_on_wall)
            if mutations.has(p, 'crash_wall'):
                effects.spawn_impact(*e.center, -self.prev_vx, 0, 10, (255, 200, 140), big=True)
                effects.add_trauma(config.SHAKE_HIT * 2)
                assets.play_sound('impact_gauntlet')
                self.weapon._hit(e, self.damage * mutations.CRASH_WALL, config.GAIN_HIT, self.weapon._fx(False), big=True, extra=False)
            if mutations.has(p, 'crash_rebound') and not self.rebounded and e.alive:    # W3 '되튐': 벽에서 튕겨 되돌아온다
                self.rebounded = True
                self.speed = -self.prev_vx * mutations.REBOUND
                self.time = 0.0
                self.done = {id(e)}
                e.vx = self.prev_vx = self.speed
                ex, ey = e.center
                effects.spawn_impact(ex, ey, self.speed, 0, 8, mutations.FAMILIES['gauntlet_crash']['color'], big=True)
                effects.spawn('dust-land', e.x, e.y, duration=0.3)
                assets.play_new('mut_rebound', 'impact_gauntlet')
                return
            self._end()
            return
        if mutations.has(p, 'crash_evo') and fast:      # 날아가다 다른 적에 닿았다: 볼링
            for other in list(game_world.world[game_world.LAYER_ENEMY]):
                if not other.alive or id(other) in self.done or not _overlap(e.rect(), other.rect()):
                    continue
                self.done.add(id(other))
                self.weapon._hit(other, self.damage * mutations.CRASH_CHAIN, config.GAIN_HIT, self.weapon._fx(False),
                                 big=True, extra=False)
                if other.alive and not getattr(other, 'BOSS', False):
                    game_world.add_object(Fling(self.weapon, other, self.damage, self.speed * 0.9, self.done),
                                          game_world.LAYER_EFFECT)
        self.speed *= max(0.0, 1.0 - mutations.CRASH_FLING[1] * dt)
        if self.time > mutations.CRASH_FLY or abs(self.speed) < 80:
            self._end()
            return
        e.vx = self.speed                                # 다음 프레임에도 날아간다
        if e.state == 'HIT':
            e.hit_left = max(e.hit_left, 0.05)           # 날아가는 동안은 경직이 풀리지 않는다 (날면서 공격하지 않게)
        self.prev_vx = e.vx

    def _end(self):
        import mutations
        e, p = self.enemy, self.weapon.owner
        if mutations.has(p, 'crash_stun') and e.alive:
            e.hold(mutations.CRASH_STUN)
        game_world.remove_object(self)

    def draw(self):
        pass


def _owner_ult_alive(p):
    """주인공의 궁극기가 아직 세계에서 돌고 있나 (Player.ult_alive. 시험용 가짜 주인공은 없다고 본다)."""
    f = getattr(p, 'ult_alive', None)
    return bool(f()) if f is not None else False


def _overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


# =====================================================================================================
# 헤이즈 사슬 (중장거리, 제어형). W-B 개편 (2026-11-29 사용자: "일자로 쭉 공격하는 형태에서 휘둘러서 공격하는 형태로"):
# 평타 = 휘두르기 3연타 (1타 위에서 앞 아래로 후려침 -> 2타 반대로 올려침 -> 3타 몸 둘레를 한 바퀴 크게 돌려 내리친 뒤
#   조준 쪽으로 갈고리를 내리꽂는다). 지금까지의 사슬 규칙(모으기 증강·E 강화의 끌어오기, 구간별 끌 수·사거리·기절과 충돌,
#   관통·반사·벽 걸기·묶기 증강, 보스는 박혀 x1.5)은 모두 3타의 갈고리(ChainHook)가 이어받는다.
# 점프 평타 = 공중에서 크게 한 번 휘두르기. 대시 평타 = 지나온 길의 적을 쓸어 모아 대시가 끝난 자리 앞으로 끌고 온다(보스는 피해만).
# E 강화 일격은 예전 그대로 갈고리 하나(관통해 모두 끌어와 기절, 2단계는 돌아올 때 충격).
# 피해는 예전 사슬 수준을 넘지 않게 두고 사거리·범위·끌어오기로 특색을 낸다. 사슬 그림은 코드로 그린 고리 칸이다(회전 없음).
# =====================================================================================================
class Chain(Pipe):
    IMPACT = None
    name = '사슬'
    weapon_id = 'chain'
    base_damage = config.CHAIN_DAMAGE

    def __init__(self, owner):
        super().__init__(owner)
        self.hook = None               # 날아가거나 끌어오는 중인 갈고리 (없으면 던질 수 있다). 대시 쓸어 당기기(ChainReel)도 여기
        self.swing = None              # 휘두르는 중인 사슬 (ChainSwing)
        self.sweep = []                # 대시 쓸어 당기기: 이번 대시에 걸린 적 (걸린 차례)
        self.last_snap = None          # X2: 마지막 3타 조임 (ChainWrap, 테스트·촬영이 본다)
        self.last_charge = None        # H2: 마지막 지상 차징 (ChainSerpent 등, 테스트·촬영이 본다)

    @property
    def ready(self):
        return self.cooldown <= 0 and self.hook is None and self.swing is None

    def current_kind(self):
        """대시 중·직후 = 쓸어 당기기, 공중 = 공중 휘두르기, 그 밖 = 휘두르기 3연타."""
        kind = self.ult_kind()
        return {'dash': 'chain_dash', 'jump': 'chain_air'}.get(kind, 'chain')

    def grip(self, enhanced=None, kind=None):
        """지금 구간·공격 종류에서 (끌 수 있는 적 수, 사거리, 끌려온 적 기절·충돌)."""
        p = self.owner
        enhanced = p.gauge.enhanced if enhanced is None else enhanced
        kind = kind or self.current_kind()
        count, reach_mult, stun = config.CHAIN_ZONE[p.gauge.zone]
        if kind == 'chain_dash':                                    # 대시: 더 멀리, 한 마리 더 (E 강화 갈고리를 대시 중에 던질 때)
            count, reach_mult = count + config.CHAIN_DASH_EXTRA, reach_mult * config.CHAIN_DASH_REACH
        if enhanced:
            count, stun = 99, True                                  # 관통: 닿는 적 모두
        import mutations
        if mutations.has(p, 'gather_more'):                         # v7 '한 마리 더'
            count += 1
        if mutations.has(p, 'pierce_reach'):                        # v7 '긴 사슬'
            reach_mult *= mutations.PIERCE_REACH
        return count, config.CHAIN_RANGE * reach_mult, stun

    def reach_mult(self):
        """휘두르기 사거리 배율: 구간(각성부터 x1.3)·'긴 사슬'·페이드."""
        return self.grip(False, 'chain')[1] / config.CHAIN_RANGE * self._reach()

    def rush_velocity(self):
        """v8 형태 '갈고리 이동': 걸린 적에게 날아가는 동안의 속도 (Player._apply_swing_motion이 쓴다). 아니면 None."""
        import forms
        return forms.zip_velocity(self)

    def on_put_away(self):
        import forms
        super().on_put_away()
        forms.cancel(self)
        if self.swing is not None:
            self.swing.cancel()
            self.swing = None
        if self.hook is not None:                                   # F1 1-1: 갈고리(쓸어 당기기·조임 포함)도 거둔다
            game_world.remove_object(self.hook)
            self.hook = None

    def update(self, dt):
        super().update(dt)
        if self.swing is not None and self.swing.over:
            self.swing = None
        # F1 1-1 방어: 휘두르기·갈고리가 끝나지 못하고 세계에서 지워졌으면(방 전환이 이펙트 층을 비움) 참조를 비운다.
        #   남으면 ready가 영영 False라 사슬을 다시 칠 수 없었다
        layer = game_world.world[game_world.LAYER_EFFECT]
        if self.swing is not None and self.swing not in layer:
            self.swing = None
        if self.hook is not None and self.hook not in layer:
            self.hook = None

    def try_attack(self):
        if not self.ready:
            return False
        if self._try_ultimate():
            return True
        p = self.owner
        kind = self.current_kind()
        import forms
        if forms.busy(self):
            return False
        if kind == 'chain' and forms.active(self) and not p.gauge.enhanced:    # v8 형태 '갈고리 이동'
            return forms.chain_attack(self)
        enhanced = self._take_level()
        self.last_kind, self.last_enhanced = kind, enhanced
        if enhanced:                                                # E 강화 일격: 갈고리 (예전 그대로)
            self.combo = 0
            self._throw_hook(kind, True)
            effects.add_trauma(config.SHAKE_FINISHER * 0.5)
            self._finish(True)
            return True
        if kind == 'chain_dash':
            self._attack_sweep()
        elif kind == 'chain_air':
            self._attack_air_swing()
        else:
            self._attack_swing()
        return True

    # ----- 갈고리 (3타 마무리, E 강화) -----
    def _throw_hook(self, kind, enhanced, ax=None, ay=None, mult=1.0):
        p = self.owner
        if ax is None:
            ax, ay = p.aim_vector()
        count, reach, stun = self.grip(enhanced, kind)
        damage = self._damage(config.ENHANCE_DAMAGE_MULT * 0.6 * self._stack() if enhanced else mult)
        self.hook = ChainHook(self, ax, ay, damage, count, reach, stun, self._fx(enhanced), enhanced)
        game_world.add_object(self.hook, game_world.LAYER_EFFECT)
        import drama
        assets.play_sound(drama.chain_sound(p.gauge.zone, enhanced))   # 구간·강화마다 다른 사슬 소리 (11/21)
        p.start_punch('throw')
        self.cooldown = self.cooldown_max = config.CHAIN_COOLDOWN
        return self.hook

    # ----- 평타 3연타 (X2 2026-11-29: 카데나의 동작 문법 / Y2 같은 날: 1·2타는 앞으로 뻗는 채찍, 3타만 원 = 회오리와 조임) -----
    def _attack_swing(self):
        p = self.owner
        import mutations
        self.combo = self.combo % 3 + 1
        i = self.combo - 1
        ax, ay = p.aim_vector()
        start, end = config.CHAIN_SWING_PATH[i]
        damage = self._damage(config.CHAIN_SWING_MULT[i])
        mult = self.reach_mult()
        reach = (config.CHAIN_SPIN_REACH[0] * mult, config.CHAIN_SPIN_REACH[1] * mult) if self.combo == 3 else             config.CHAIN_SWING_REACH[i] * mult
        speed = mutations.attack_speed_mult(p)
        then = self._finisher_snap if self.combo == 3 else None
        if self.combo == 3:                                         # 3타만 원 (회오리 한 바퀴 반)
            time = config.CHAIN_SWING_TIME[i]
            self.swing = ChainSwing(self, ax, ay, start, end, time * speed, reach, damage, step=3, then=then)
        else:                                                       # Y2: 1·2타는 앞으로 뻗는 채찍 (큰 호가 없다)
            time = config.CHAIN_LASH_TIME[i]
            self.swing = ChainSwing(self, ax, ay, config.CHAIN_LASH_TILT[i], 0.0, time * speed, reach, damage,
                                    step=self.combo, kind='lash')
        game_world.add_object(self.swing, game_world.LAYER_EFFECT)
        self.cooldown = self.cooldown_max = max(config.CHAIN_SWING_COOLDOWN[i], time) * speed
        self.combo_left = self.cooldown + config.CHAIN_COMBO_WINDOW
        import drama
        assets.play_new(f'chain_swing_{self.combo}', drama.chain_sound(p.gauge.zone, False))   # W-F (예전 묶음은 사슬 던지기 소리)
        p.start_punch('throw')
        if self.combo == 3:                                         # 회오리를 돌리는 동안 '돌림' 자세를 길게
            p.punch_total = p.punch_left = config.CHAIN_SWING_TIME[2] * speed + config.PUNCH_TIME['throw']

    def spread_whirl(self, spread):
        """H4 사슬 지상 차징의 마무리: 걸린 적이 있으면 평타 3타 회오리를 곧바로 (콤보 상태와 무관, 같은 경로·시간·반지름·그림).
        피해만 차징 몫(CHARGE_SPREAD whirl·snap, 끝 조임에 보스 가산 없음). 콤보는 끝 조임이 비운다(3타와 같다)."""
        p = self.owner
        import mutations
        spec = config.CHARGE_SPREAD
        ax, ay = p.aim_vector()
        start, end = config.CHAIN_SWING_PATH[2]
        mult = self.reach_mult()
        reach = (config.CHAIN_SPIN_REACH[0] * mult, config.CHAIN_SPIN_REACH[1] * mult)
        speed = mutations.attack_speed_mult(p)
        time = config.CHAIN_SWING_TIME[2] * speed
        snap = self._damage(spec['snap'])
        self.swing = ChainSwing(self, ax, ay, start, end, time, reach, self._damage(spec['whirl']), step=3,
                                then=lambda sw: self._finisher_snap(sw, base=snap, anchor=1.0))
        game_world.add_object(self.swing, game_world.LAYER_EFFECT)
        self.cooldown = self.cooldown_max = time
        self.combo_left = 0.0
        import drama
        assets.play_new('chain_swing_3', drama.chain_sound(p.gauge.zone, False))   # 3타와 같은 소리
        p.start_punch('throw')
        p.punch_total = p.punch_left = time + config.PUNCH_TIME['throw']
        return self.swing

    def _finisher_snap(self, swing, base=None, anchor=None):
        """3타 조임 (X2): 회오리에 감긴 적을 한 번에 조여 친다. 던지지 않는다. 예전 사슬 한 방의 규칙이 여기로 온다:
        모으기 증강이면 구간별 끌 수(노멀 1·각성 2, '한 마리 더', '꿰뚫기'면 모두)만큼 조준 쪽 앞으로 끌어오고(ChainWrap),
        아니면 x CHAIN_LASH_MULT로 세게 치고 위험 구간이면 그 자리에서 기절. 끌려온 적끼리 충돌·'목줄'·'소용돌이'·묶기는
        갈고리와 같은 규칙(ChainHook._arrive·_end_out). '가속 고리'는 감은 적이 많을수록 세지고, '반사 사슬'은 회오리 밖의
        적으로 사슬이 튕겨 간다. 보스는 끌려오지 않고 x1.5. 감은 적이 없고 '벽 걸기'가 있으면 조준 쪽 벽으로 사슬을 건다."""
        p = self.owner
        if p.weapon is not self or p.state in ('HIT', 'DEAD'):
            return
        import mutations
        self.combo_left = 0.0
        self.combo = 0
        self.cooldown = self.cooldown_max = config.CHAIN_SNAP_COOLDOWN
        hx, hy = swing.hand()
        wrapped = sorted([e for e in swing.wrapped if e.alive], key=lambda e: abs(e.x - p.x))
        if not wrapped:
            self.last_snap = None
            if mutations.has(p, 'gather_wall'):                      # v8 '벽 걸기'는 빈 회오리 끝에서 조준 쪽 벽으로
                self._throw_hook('chain', False)
            return
        pulls = mutations.chain_pulls(p)
        count, reach, stun = self.grip(False, 'chain')
        if mutations.has(p, 'pierce_through'):                       # v7 '꿰뚫기': 조이는 순간 사슬 끝이 조준 쪽으로 꿰뚫고 나가
            wrapped += self._snap_pierce(hx, hy, reach, wrapped)      #   회오리 밖의 적까지 맞힌다 (끌어오는 수는 그대로)
        fx = self._fx(False)
        if base is None:                                             # H4: 차징 회오리는 차징 몫의 피해(base)를 넘겨준다
            base = self._damage(config.CHAIN_SNAP_MULT * (1.0 if pulls else config.CHAIN_LASH_MULT))
        anchor = config.CHAIN_ANCHOR_MULT if anchor is None else anchor
        ramp = mutations.PIERCE_RAMP if mutations.has(p, 'pierce_ramp') else 0.0
        reel = ChainWrap(self, swing.side, fx, base)
        reel.stun = stun
        self.hook = self.last_snap = reel
        game_world.add_object(reel, game_world.LAYER_EFFECT)
        import drama
        assets.play_new('chain_cinch', drama.latch_sound(p.gauge.zone, False))   # K2: 조임 (예전 묶음은 갈고리 물림 소리)
        struck = []
        for i, e in enumerate(wrapped):
            damage = base * (1.0 + ramp * i) * (1.0 if e.pullable else anchor)
            ex, ey = e.center
            effects.spawn_bloom(ex, ey, swing.glow, big=True, life=0.16, strength=0.8)
            effects.spawn_ring(ex, ey, swing.glow, radius_max=70, life=0.18)
            effects.spawn_impact(ex, ey, hx - ex, hy - ey, 8, CHAIN_HI)
            killed = self._hit(e, damage, config.CHAIN_GAIN, fx, big=True, shake=1.2, stop=0.9, extra=False)
            struck.append(e)
            if killed:
                continue
            reel.hooked.append(e)
            if pulls and e.pullable and len(reel.pulled) < count:
                reel.pulled.append(e)
                e.hold(0.2)
            elif not pulls and stun:
                e.hold(config.CHAIN_STUN)
        if mutations.has(p, 'pierce_evo') and struck:                # v7 진화 '반사 사슬': 회오리 밖으로 튕겨 간다
            self._snap_hops(struck, base, fx)
        effects.add_trauma(config.SHAKE_HIT * 1.6)
        reel.start_pull()

    def _snap_pierce(self, hx, hy, reach, wrapped):
        """'꿰뚫기': 손에서 조준 쪽 reach(예전 갈고리 사거리)까지 곧게 뻗은 사슬에 닿은 적 (감긴 적 제외, 벽 너머 제외)."""
        ax, ay = self.owner.aim_vector()
        n = math.hypot(ax, ay) or 1.0
        ax, ay = ax / n, ay / n
        done = {id(e) for e in wrapped}
        found = []
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            if not e.alive or id(e) in done:
                continue
            if Pipe._segment_hit(e, hx, hy, ax, ay, reach, config.CHAIN_HOOK_HB / 2) and self._visible(e, hx, hy):
                found.append(e)
        if found:
            game_world.add_object(ChainTrail(hx, hy, hx + ax * reach, hy + ay * reach, color=NET_COLOR, width=10),
                                  game_world.LAYER_EFFECT)
        return sorted(found, key=lambda e: abs(e.x - self.owner.x))

    def _snap_hops(self, struck, damage, fx):
        import mutations
        done = {id(e) for e in struck}
        x, y = struck[-1].center
        for _ in range(mutations.PIERCE_BOUNCES):
            best = None
            for e in list(game_world.world[game_world.LAYER_ENEMY]):
                if not e.alive or id(e) in done:
                    continue
                ex, ey = e.center
                d = math.hypot(ex - x, ey - y)
                if d <= config.CHAIN_SNAP_HOP and self._visible(e, x, y) and (best is None or d < best[0]):
                    best = (d, e)
            if best is None:
                return
            e = best[1]
            ex, ey = e.center
            game_world.add_object(ChainTrail(x, y, ex, ey, color=NET_COLOR, width=10), game_world.LAYER_EFFECT)
            assets.play_sound('chain_clash')
            self._hit(e, damage, config.CHAIN_GAIN, fx, big=True, shake=0.8, stop=0.5, extra=False)
            done.add(id(e))
            x, y = ex, ey

    # ----- 점프 평타: 공중 휘두르기 -----
    def _attack_air_swing(self):
        p = self.owner
        import mutations
        self.combo = 0
        ax, ay = p.aim_vector()
        start, end = config.CHAIN_AIR_PATH
        damage = self._damage(config.CHAIN_SWING_MULT[0]) * self._special(config.CHAIN_AIR_MULT)
        reach = config.CHAIN_AIR_REACH * self.reach_mult()
        p.vy = max(p.vy, config.CHAIN_AIR_HOP)                      # 살짝 떠오르며 휘두른다
        if config.CHAIN_AIR_LASH:                                   # Y2: 점프 평타도 조준 쪽으로 뻗는 채찍 ('3타만 원')
            self.swing = ChainSwing(self, ax, ay, config.CHAIN_AIR_TILT, 0.0, config.CHAIN_LASH_TIME[0], reach, damage,
                                    step=0, kind='lash', air=True)           # H3: 마우스 방향 그대로 (아래·대각 아래도)
        else:
            self.swing = ChainSwing(self, ax, ay, start, end, config.CHAIN_AIR_TIME, reach, damage, step=0, kind='air')
        game_world.add_object(self.swing, game_world.LAYER_EFFECT)
        self.cooldown = self.cooldown_max = config.CHAIN_AIR_COOLDOWN * mutations.attack_speed_mult(p)
        import drama
        assets.play_new('chain_swing_air', drama.chain_sound(p.gauge.zone, False))
        p.start_punch('throw')

    # ----- 대시 평타: 쓸어 당기기 -----
    def _attack_sweep(self):
        p = self.owner
        self.combo = 0
        self.cooldown = self.cooldown_max = config.CHAIN_SWEEP_COOLDOWN
        self.sweep = []
        self.pass_hit = set()
        import drama
        assets.play_new('chain_sweep', drama.chain_sound(p.gauge.zone, False))
        p.start_punch('throw')
        self.hook = ChainReel(self, self._sweep_side(), self._fx(False))
        game_world.add_object(self.hook, game_world.LAYER_EFFECT)
        if p.state == 'DASH':                                       # 대시 중: 지나가는 적을 그 순간 사슬로 건다
            p.dash_strike_queued = True
            p.dash_strike_enhanced = False
            self._dash_pass()
            return
        self.resolve_dash_strike(False)                             # 막 끝난 직후: 지나온 길을 한 번에 쓸어 온다

    def _sweep_side(self):
        p = self.owner
        dx = p.dash_vec[0] if getattr(p, 'dash_vec', None) else 0.0
        return (1 if dx > 0 else -1) if abs(dx) > 0.2 else p.face_dir

    def _latch_on_path(self, x0, y0, x1, y1):
        """(x0, y0) -> (x1, y1) 길 양옆 CHAIN_SWEEP_HALF 안의 적을 건다 (한 대시에 한 번, 벽 너머 제외)."""
        length = math.hypot(x1 - x0, y1 - y0)
        reel = self.hook if isinstance(self.hook, ChainReel) else None
        if length < 8 or reel is None:
            return
        dx, dy = (x1 - x0) / length, (y1 - y0) / length
        damage, fx = self._damage(self._special(config.CHAIN_SWEEP_MULT)), self._fx(False)
        for enemy in list(game_world.world[game_world.LAYER_ENEMY]):
            if not enemy.alive or id(enemy) in self.pass_hit:
                continue
            if not self._segment_hit(enemy, x0, y0, dx, dy, length, config.CHAIN_SWEEP_HALF):
                continue
            ex, ey = enemy.center
            t = max(0.0, min(length, (ex - x0) * dx + (ey - y0) * dy))
            if not self._visible(enemy, x0 + dx * t, y0 + dy * t):
                continue
            self.pass_hit.add(id(enemy))
            effects.spawn_ring(ex, ey, CHAIN_CORE, radius_max=56, life=0.16)
            killed = self._hit(enemy, damage, config.CHAIN_GAIN, fx, shake=0.8, stop=0.5, extra=False)
            if not killed:
                enemy.hold(0.3)                                     # 걸린 채 끌려가기를 기다린다
                reel.latch(enemy)

    def _dash_pass(self):
        """대시하는 동안: 출발점에서 지금까지 지나온 길의 적을 사슬로 건다 (끌어오기는 대시가 끝난 뒤)."""
        p = self.owner
        x0, y0 = p.dash_origin
        x1, y1 = p.center
        self._latch_on_path(x0, y0, x1, y1)

    def resolve_dash_strike(self, enhanced, path=None):
        """대시가 끝났다: 지나온 길에서 아직 못 건 적까지 걸고, 걸린 적을 모두 대시가 끝난 자리 앞으로 끌고 온다."""
        p = self.owner
        path = path or p.last_dash_path
        if path is not None:
            self._latch_on_path(*path)
        if isinstance(self.hook, ChainReel):
            self.hook.side = self._sweep_side()
            self.hook.start_pull()
        self.pass_hit = set()

    # ----- W-A 공통 차징 공격 (2026-11-29). 사슬의 다른 코드와 따로 둔다 -----
    def charge_attack(self):
        """사슬 지상 차징 (H2, 2026-11-29 사용자 "사슬 차징 공격시 파이프 원형 공격이 나가는데 다른 공격이 나가도록 제작해라"):
        config.CHARGE_CHAIN_STYLE로 고른다. 기본 'serpent' = 땅을 기는 사슬(ChainSerpent). 'harpoon' 작살, 'cross' X자 교차 난타는
        후보로 찍어 본 것(비교용), 'circle'은 H2 전의 몸 둘레 원형 휘두르기. 한 적이 받는 피해 합은 CHARGE_CHAIN['mult']를 넘지 않는다."""
        style = getattr(config, 'CHARGE_CHAIN_STYLE', 'circle')
        if style == 'circle':
            return self._charge_circle()
        p = self.owner
        ax, ay = p.aim_vector()
        p.start_punch('throw')
        import drama
        if style == 'spread':                                        # H4: 양옆 펼침 -> 끌어옴 -> 속박 -> (걸렸으면) 3타 회오리
            spec = config.CHARGE_SPREAD
            assets.play_new('chain_spread', drama.chain_sound(p.gauge.zone, True))
            self.hook = self.last_charge = ChainSpread(self, spec['reach'] * self.reach_mult(),
                                                       self._damage(spec['bite']), self._damage(spec['bind']))
            p.punch_total = p.punch_left = 0.3
            game_world.add_object(self.hook, game_world.LAYER_EFFECT)
            effects.add_trauma(config.SHAKE_FINISHER * 0.4)
            self.cooldown = self.cooldown_max = config.CHARGE_COOLDOWN
            return
        assets.play_new('chain_serpent' if style == 'serpent' else 'charge_chain',     # K2: 땅을 기는 사슬 (W-F의 charge_chain은 원형 휘두르기 소리)
                        drama.chain_sound(p.gauge.zone, True))
        if style == 'harpoon':                                       # 작살: 아주 길게 던져 선 위의 적을 모두 꿰고 끌어온다
            spec = config.CHARGE_HARPOON
            count, reach, stun = self.grip(False, 'chain')
            damage = self._damage(spec['mult'])
            hook = ChainHook(self, ax, ay, damage, 99, reach * spec['reach'], stun, self._fx(False), False)
            hook.pulls, hook.damage = True, damage                   # 끌어오기 증강이 없어도 끌어온다 (피해는 x1.35 없이 그대로)
            self.hook = self.last_charge = hook
        elif style == 'cross':                                       # X자 교차: 두 줄이 엇갈려 앞을 두 번 후려친다
            spec = config.CHARGE_CROSS
            self.hook = self.last_charge = ChainCross(self, ax, ay, spec['reach'] * self.reach_mult(),
                                                      self._damage(spec['mult']))
        else:                                                        # serpent: 땅을 기어가 묶고 조인다
            spec = config.CHARGE_SERPENT
            side = 1 if ax >= 0 else -1
            self.hook = self.last_charge = ChainSerpent(self, side, spec['reach'] * self.reach_mult(),
                                                        self._damage(spec['bite']), self._damage(spec['squeeze']))
            p.punch_total = p.punch_left = 0.4
        game_world.add_object(self.hook, game_world.LAYER_EFFECT)
        effects.add_trauma(config.SHAKE_FINISHER * 0.4)
        self.cooldown = self.cooldown_max = config.CHARGE_COOLDOWN

    def _charge_circle(self):
        """H2 전 사슬 지상 차징 (CHARGE_CHAIN_STYLE 'circle', 비교용): 몸 둘레를 한 바퀴 휘두른다 (CHARGE_CHAIN['radius'] 안의 적 모두, 뒤도 맞는다)."""
        p = self.owner
        cx, cy = p.center
        fx = self._fx(False)
        radius = config.CHARGE_CHAIN['radius'] * self._reach()
        damage = self._damage(config.CHARGE_CHAIN['mult'])
        p.start_punch('throw')
        effects.spawn(effects.special_sheet('spin')[0], cx, cy, duration=0.3)    # 공중 회전 베기의 원 궤적을 빌린다
        effects.spawn_ring(cx, cy, CHAIN_CORE, radius_max=int(radius * 1.1), life=0.26)
        import drama
        assets.play_new('charge_chain', drama.chain_sound(p.gauge.zone, True))       # W-F (예전 묶음은 강화 갈고리 소리)
        for e in self._targets(lambda e: self._within(e, cx, cy, radius)):
            self._hit(e, damage, config.GAIN_HIT, fx, big=True, shake=1.3, stop=1.3, extra=False)
        effects.add_trauma(config.SHAKE_FINISHER * 0.6)
        self.cooldown = self.cooldown_max = config.CHARGE_COOLDOWN

    def charge_land(self, x, y):
        """사슬 점프 차징 착지 = 균열 사슬 (Y2, 2026-11-29 사용자 "각 무기 별로 찍기( 공중 차징 공격) ... 효과를 변경하자"):
        내려꽂힌 사슬이 땅에 박혀 사방(바닥 좌우 + 비스듬히 위)으로 갈라져 뻗고(ChainQuake), 둘레(CHARGE_PLUNGE['chain'])의 적을
        치고, 맞은 적은 땅에서 솟은 사슬에 잠깐 묶인다(stun). 공통 착지의 바닥 충격 시트·고리 대신 이것을 쓴다. 피해·반지름은 그대로."""
        p = self.owner
        spec = config.CHARGE_PLUNGE['chain']
        fx = self._fx(False)
        color = effects.zone_glow(p)
        self.hit_kind = 'plunge'
        radius = spec['radius'] * self._reach()
        damage = self._damage(spec['mult'])
        cy = y + config.PLAYER_HB_H / 2
        quake = ChainQuake(x, y, radius, color, spec['stun'])
        game_world.add_object(quake, game_world.LAYER_EFFECT)
        hit = []
        for e in self._targets(lambda e: self._within(e, x, cy, radius), origin=(x, cy)):
            killed = self._hit(e, damage, config.GAIN_HIT, fx, big=True, shake=1.4, stop=1.4, extra=False)
            hit.append(e)
            if not killed and e.alive and getattr(e, 'pullable', True):
                e.hold(spec['stun'])
                quake.bind(e)
        for side in (-1, 1):                                          # 흙먼지만 (바닥 충격 시트는 공통 착지의 것이라 뺀다)
            effects.spawn('dust-land', x + side * 70, y, flip=side < 0, duration=0.35)
        effects.spawn_bloom(x, y + 8, color, big=True, life=0.22, strength=0.9)
        effects.spawn_flare(x, y + 10, color)
        effects.add_trauma(config.SHAKE_FINISHER)
        assets.play_new('charge_land_chain')                          # W-F: 사슬이 바닥에 흩어져 묶는 짤랑
        assets.play_new('chain_quake', 'chain_clash')                 # K2: 땅을 가르며 뻗는 사슬 (예전 묶음은 사슬 부딪힘)
        p.swing_left = min(p.swing_left, p.swing_total * 0.35)
        return hit

    def make_execution(self, enemy):
        """대시 3타(표식 셋 = 처형)를 사슬 것으로 (Y2): dash_mark가 부른다."""
        return ChainExecution(self, enemy)


class ChainHook:
    """사슬 갈고리 하나. out(날아감) -> pull(걸린 적을 끌어옴) 또는 back(빈 갈고리가 돌아옴) -> 끝."""
    LINK = 10                          # 고리 사이 간격(px)
    ARRIVE_STUN = 0.18                 # 끌려와 멈춘 뒤 짧은 경직(초). 위험 구간·강화는 CHAIN_STUN

    def __init__(self, weapon, dx, dy, damage, count, reach, stun, fx, enhanced):
        self.weapon, self.dx, self.dy = weapon, dx, dy
        self.damage, self.count, self.reach, self.stun = damage, count, reach, stun
        self.fx, self.enhanced = fx, enhanced
        self.level = weapon.level if enhanced else 0     # 2단계면 돌아올 때 주인공 둘레에 충격
        self.dist = 0.0                # 손에서 갈고리 끝까지 거리 (out·back)
        self.phase = 'out'
        self.hit = set()
        self.hooked = []               # 갈고리에 맞은 적 (보스 포함)
        self.pulled = []               # 그중 끌려오는 적
        self.pull_time = 0.0
        self.tip = self.origin()
        import mutations
        p = weapon.owner
        self.pulls = enhanced or mutations.chain_pulls(p)           # v8: 기본은 타격. 끌어오기는 모으기 갈래 증강이나 E 강화일 때만
        if not self.pulls:
            self.damage *= config.CHAIN_LASH_MULT                  # 끌어오지 않는 타격은 그만큼 세다
        self.wall_zip = mutations.has(p, 'gather_wall')             # v8 증강 '벽 걸기'
        self.pierce = mutations.has(p, 'pierce_through')            # v7 '꿰뚫기': 끌어오는 수를 넘어도 계속 날아가며 맞힌다
        self.ramp = mutations.PIERCE_RAMP if mutations.has(p, 'pierce_ramp') else 0.0
        self.bounces = mutations.PIERCE_BOUNCES if mutations.has(p, 'pierce_evo') else 0   # v7 진화 '반사 사슬'
        self.bends = []                # 벽에 꺾인 점들 (반사 사슬)
        self.seg_dist = 0.0            # 마지막 꺾인 점(없으면 손)에서 갈고리 끝까지
        self.age = 0.0                 # v7 이펙트: 흐르는 빛 마디·떨림 시계
        self.trail = []                # v7 이펙트: 날아가는 갈고리 뒤 잔상 (최근 위치)

    def origin(self):
        p = self.weapon.owner
        cx, cy = p.center
        return cx + self.dx * 20, cy + 8 + self.dy * 20

    # ----- 갱신 -----
    def update(self, dt):
        self.age += dt
        if self.phase == 'out':
            self.trail.append(self.tip)
            del self.trail[:-6]
        else:
            self.trail = []
        getattr(self, '_update_' + self.phase)(dt)

    def _seg_origin(self):
        return self.bends[-1] if self.bends else self.origin()

    def _update_out(self, dt):
        p = self.weapon.owner
        step = min(self.reach, self.dist + config.CHAIN_SPEED * dt) - self.dist
        self.dist += step
        self.seg_dist += step
        ox, oy = self._seg_origin()
        prev = self.tip
        self.tip = (ox + self.dx * self.seg_dist, oy + self.dy * self.seg_dist)
        room = p.room
        if room is not None and room.tile_at_world(*self.tip) == '#':
            effects.spawn('puff', self.tip[0], self.tip[1] - 20, duration=0.2)
            if self.bounces > 0 and self.dist < self.reach:
                self._bounce(room, prev)
                return
            if self.wall_zip and not self.hooked:                   # v8 '벽 걸기': 빈 사슬이 벽에 닿았다 -> 그 벽으로 날아간다
                import forms
                self.tip = prev
                forms.start_wall_zip(self.weapon, prev)
                self.phase = 'anchor'
                assets.play_sound('chain_clash')
                return
            self._end_out()
            return
        h = config.CHAIN_HOOK_HB / 2
        tx, ty = self.tip
        for enemy in list(game_world.world[game_world.LAYER_ENEMY]):
            if not enemy.alive or id(enemy) in self.hit:
                continue
            el, eb, er, et = enemy.rect()
            if tx - h < er and el < tx + h and ty - h < et and eb < ty + h:
                self.hit.add(id(enemy))
                ramp = 1.0 + self.ramp * len(self.hooked)                       # v7 '가속 고리': 관통할수록 세진다
                self.hooked.append(enemy)
                import drama
                assets.play_sound(drama.latch_sound(self.weapon.owner.gauge.zone, self.enhanced))   # 위험·강화는 묵직하게
                damage = self.damage * ramp * (1.0 if enemy.pullable else config.CHAIN_ANCHOR_MULT)   # 보스에게는 박혀서 더 아프다
                ex, ey = enemy.center                                              # v7 이펙트: 박히는 순간 빛·고리·방사선
                glow = self.fx['damage_color'] if self.enhanced or self.stun else CHAIN_CORE
                effects.spawn_bloom(ex, ey, glow, big=True, life=0.16, strength=0.8)
                effects.spawn_ring(ex, ey, glow, radius_max=70, life=0.18)
                effects.spawn_impact(ex, ey, self.dx, self.dy, 8, CHAIN_HI)
                killed = self.weapon._hit(enemy, damage, config.CHAIN_GAIN, self.fx, big=self.enhanced,
                                          shake=0.7, stop=0.5, blast=self.enhanced, extra=False)
                if self.pulls and not killed and enemy.pullable and len(self.pulled) < self.count:
                    self.pulled.append(enemy)
                    enemy.hold(0.2)
                elif not self.pulls and not killed and self.stun:           # 끌어오지 않는 타격: 위험 구간의 기절은 맞은 자리에서
                    enemy.hold(config.CHAIN_STUN)
                if len(self.hooked) >= self.count and not self.pierce:
                    self._end_out()
                    return
        if self.dist >= self.reach:
            self._end_out()

    def _update_anchor(self, dt):
        """벽에 박힌 채 주인공이 날아오기를 기다린다 (v8 '벽 걸기'). 이동이 끝나면 사라진다."""
        st = getattr(self.weapon, 'form_state', None)
        if st is None or st.get('kind') != 'zip':
            self._done()

    def _bounce(self, room, prev):
        """반사 사슬: 벽에 닿기 직전 점에서 방향을 꺾는다. 가로로 막혔으면 dx, 세로로 막혔으면 dy를 뒤집는다."""
        px, py = prev
        tx, ty = self.tip
        flip_x = room.tile_at_world(tx, py) == '#'
        flip_y = room.tile_at_world(px, ty) == '#'
        if not flip_x and not flip_y:                               # 모서리: 둘 다 뒤집는다
            flip_x = flip_y = True
        if flip_x:
            self.dx = -self.dx
        if flip_y:
            self.dy = -self.dy
        self.bounces -= 1
        self.bends.append(prev)
        self.seg_dist = 0.0
        self.tip = prev
        assets.play_sound('chain_clash')
        effects.spawn_ring(px, py, NET_COLOR, radius_max=60, life=0.18)

    def _end_out(self):
        import mutations
        p = self.weapon.owner
        if mutations.family_count(p, 'chain_link') >= 1:            # v7 연결 갈래: 함께 걸린 적을 묶는다
            alive = [e for e in self.hooked if e.alive]
            if len(alive) >= 2:
                mutations.bind(p, alive, mutations.NET_SIZE if mutations.has(p, 'link_evo') else 2)
        if self.pulled:
            self.bends = []                                         # 끌어올 때는 손에서 적까지 곧게
        self.phase = 'pull' if self.pulled else 'back'

    def _stop_x(self, index, enemy):
        """끌려온 index번째 적이 멈추는 x: 플레이어 앞에서부터 차례로 줄 선다."""
        p = self.weapon.owner
        side = 1 if enemy.x >= p.x else -1
        gap = p.hb_w / 2 + config.CHAIN_PULL_GAP
        for e in self.pulled[:index]:
            gap += e.hb_w
        return p.x + side * (gap + enemy.hb_w / 2)

    def _update_pull(self, dt):
        self.pull_time += dt
        alive = [e for e in self.pulled if e.alive]
        done = True
        for i, e in enumerate(alive):
            want = self._stop_x(i, e) - e.x
            if abs(want) <= 1.0:
                continue
            move = max(-config.CHAIN_PULL_SPEED * dt, min(config.CHAIN_PULL_SPEED * dt, want))
            moved = e.pull_step(move)
            e.hold(0.15)
            if abs(moved) >= abs(move) * 0.5 and abs(want - moved) > 1.0:
                done = False                                        # 아직 끌려오는 중 (벽에 막히면 거기서 멈춘다)
        if alive:
            self.tip = alive[0].center
        if done or not alive or self.pull_time >= config.CHAIN_PULL_MAX_TIME:
            self._arrive(alive)

    def _arrive(self, alive):
        """다 끌어왔다: 위험 구간·강화면 기절과 충돌, 아니면 짧은 경직."""
        p = self.weapon.owner
        for e in alive:                                             # v7 이펙트: 끌려와 멈추는 순간 쾅
            ex, ey = e.center
            effects.spawn_bloom(ex, ey, CHAIN_PULSE, life=0.14, strength=0.6)
            effects.spawn_impact(ex, ey, p.x - ex, 0.0, 6, CHAIN_CORE)
        if alive:
            effects.add_trauma(config.SHAKE_HIT)
        import mutations
        stun_time = config.CHAIN_STUN if self.stun else self.ARRIVE_STUN
        if mutations.has(p, 'gather_stun'):                         # v7 '목줄'
            stun_time = max(stun_time, mutations.GATHER_STUN)
        for e in alive:
            e.hold(stun_time)
        if mutations.has(p, 'gather_evo'):                          # v7 진화 '소용돌이'
            game_world.add_object(Vortex(self.weapon, self.damage), game_world.LAYER_EFFECT)
        clash = self.stun or mutations.has(p, 'gather_clash')       # v7 '박치기': 어느 구간이든 부딪친다
        if clash and len(alive) >= 2:                               # 함께 끌려온 적끼리 부딪친다
            for e in alive:
                killed = e.take_damage(config.CHAIN_CLASH_DAMAGE, from_x=p.x)
                ex, ey = e.center
                effects.spawn(self.fx['spark'], ex, ey, duration=self.fx['spark_time'])
                effects.spawn_slash_marks(ex, ey, ex - p.x, ey - p.center[1], (255, 200, 120), big=True)
                if killed:
                    p.gauge.add(p.kill_gain(), 'kill')
                else:
                    e.hold(max(stun_time, config.CHAIN_STUN if self.stun else 0.0))   # 충돌 경직이 기절을 줄이지 않게 다시 건다
            effects.add_trauma(config.SHAKE_FINISHER * 0.6)
            assets.play_sound('chain_clash')
        self._done()

    def _update_back(self, dt):
        """빈 갈고리가 돌아온다: 꺾인 점을 거꾸로 따라 손까지."""
        move = config.CHAIN_RETURN_SPEED * dt
        while move > 0:
            gx, gy = self.bends[-1] if self.bends else self.origin()
            tx, ty = self.tip
            gap = math.hypot(gx - tx, gy - ty)
            if gap > move:
                self.tip = (tx + (gx - tx) * move / gap, ty + (gy - ty) * move / gap)
                return
            self.tip = (gx, gy)
            move -= gap
            if not self.bends:
                self._done()
                return
            self.bends.pop()

    def _done(self):
        w = self.weapon
        hx, hy = self.origin()                                      # v7 이펙트: 손에 감기는 작은 빛
        effects.spawn_bloom(hx, hy, CHAIN_CORE, life=0.12, strength=0.45)
        if self.level >= 2:
            self._shock()
        if w.hook is self:
            w.hook = None
        w.cooldown = w.cooldown_max = config.CHAIN_COOLDOWN
        game_world.remove_object(self)

    def _shock(self):
        """강화 2단계: 사슬이 돌아오는 순간 주인공 둘레(CHAIN_SHOCK_RADIUS)에 충격. 갈고리에 안 걸린 적도 맞는다."""
        w, p = self.weapon, self.weapon.owner
        cx, cy = p.center
        effects.spawn('quake-blast', p.x, p.y, duration=0.4)
        effects.ground_slam(p.x, p.y, power=0.9)                                          # v7 땅 강타
        effects.spawn('hit-enhanced2', cx, cy, duration=0.35)
        effects.add_trauma(config.SHAKE_FINISHER)
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            ex, ey = e.center
            if e.alive and math.hypot(ex - cx, ey - cy) <= config.CHAIN_SHOCK_RADIUS:
                w._hit(e, self.damage * config.CHAIN_SHOCK_MULT, config.CHAIN_GAIN, self.fx, big=True, shake=0.5,
                       stop=0.4, extra=False)

    # ----- 그리기 (v7 이펙트 개편): 빛나는 심줄 위 고리 + 작살 갈고리 + 던질 때 잔상, 당길 때 팽팽한 떨림 -----
    def draw(self):
        tx, ty = self.tip
        glow = self.fx['damage_color'] if self.enhanced or self.stun else CHAIN_CORE
        points = [self.origin()] + list(self.bends) + [self.tip]        # 반사 사슬이면 꺾인 점마다 한 토막
        pulling = self.phase == 'pull'
        for i, (px, py) in enumerate(self.trail[:-1]):                  # 날아가는 갈고리 뒤 잔상
            s = 2 + 2 * (i * 3 // max(1, len(self.trail)))
            assets.draw_rect_color(_snap(px) - s // 2, _snap(py) - s // 2, s, s, glow, alpha=0.3 + 0.1 * i)
        draw_chain(points, glow, age=self.age, flow=-1 if pulling else 1, shake=2.5 if pulling else 0.0, link=self.LINK)
        ox, oy = points[-2]
        draw_hook(tx, ty, tx - ox, ty - oy, glow)


SOLID_TILE = '#'                                   # 방 타일 문자: 벽·바닥 (room.SOLID와 같다)


class ChainSwing:
    """사슬 휘두르기 하나 (W-B, X2 2026-11-29): 손에서 뻗은 사슬이 조준 방향 기준 start -> end 도를 time초 동안 돈다.
    각도는 +가 위로 돈 쪽(왼쪽을 보면 거울). 지나간 자리(그 사이를 4도마다 나눈 직선, 반폭 CHAIN_SWING_HALF)에 닿은 적을
    한 번씩 친다(벽 너머 제외). reach가 (처음, 끝)이면 반지름이 돌수록 커진다(3타 회오리).
    1타 앞 채찍 / 2타 내려찍기(맞은 적은 CHAIN_PUSH 밀려난다) / 3타 회오리(맞은 적을 wrapped에 감고 안쪽으로 CHAIN_SPIN_TUG까지
    끌며 돈다, 끝나면 then(self) = 조임). 사슬은 끝으로 갈수록 늦게 따라와 휘어 보이고(CHAIN_WHIP_LAG), 사슬 끝과 가운데가
    지나간 자리에 ChainTrail(대시 궤적 그림)이 남아 휘두른 면이 보인다.
    kind 'lash' (Y2, 2026-11-29 사용자 "크게 원으로 휘두르는 것이 아니라 앞으로 채찍처럼 ... 3타만 원으로"): 1·2타와 점프 평타.
    조준선에서 start도 비낀 쪽에서 조준선으로 모이며 손에서 쭉 뻗고(판정 = 뻗는 선), 끝이 CHAIN_LASH_CRACK 시점마다 '딱' 튕긴 뒤
    (번쩍임) 되감긴다. 사슬은 처음에 비낀 쪽으로 불룩한 고리가 끝으로 밀려 나가며 펴지고, 튕길 때 끝이 꺾였다가, 되감길 때 처진다."""

    def __init__(self, weapon, ax, ay, start, end, time, reach, damage, step=1, kind='ground', then=None, air=False):
        self.weapon, self.step, self.kind, self.then = weapon, step, kind, then
        self.air = air and kind == 'lash'              # H3: 점프 평타 채찍 - 조준 그대로(아래·대각 아래도), 땅 윗면에서 튕긴다
        self.ground_hit = None                         # H3: 끝이 땅에 닿은 자리 (땅 윗면, 없으면 None)
        self.reach_used = None                         # H3: '딱'에서 판정한 선의 길이 (땅에 닿으면 땅까지)
        self.side = 1 if ax >= 0 else -1
        self.aim = math.degrees(math.atan2(ay, ax))
        self.start, self.end = start, end
        self.sweep = end - start                       # 부호 = 도는 쪽 (조준 기준, +는 위로)
        self.total = max(0.05, time)
        self.reach0, self.reach1 = reach if isinstance(reach, tuple) else (reach, reach)
        self.reach = max(self.reach0, self.reach1)
        self.damage = damage
        self.fx = weapon._fx(False)
        self.glow = effects.zone_glow(weapon.owner) if step in (2, 3) or kind == 'air' else CHAIN_CORE
        self.t = 0.0
        self.age = 0.0
        self.hit = set()
        self.wrapped = []                              # 3타: 감긴 적 (조임이 친다)
        self.tugged = {}                               # 3타: id(적) -> 지금까지 안쪽으로 끈 거리
        self.over = False
        self.lash = kind == 'lash'
        self.crack_at = config.CHAIN_LASH_CRACK[1 if step == 2 else 0] if self.lash else ()
        self.cracks = 0                                # 끝이 튕긴 횟수 (테스트·촬영)
        self.wind = config.CHAIN_LASH_WIND[1 if step == 2 else 0] if self.lash else 0.0   # H2: 감긴 각도 (1타·점프 위, 2타 아래)
        self.ghosts = []                               # H2: 끝이 지나온 자리 (잔상)
        if self.lash and step == 0:
            self.glow = effects.zone_glow(weapon.owner)
        self.prev = self.angle(0.0)
        self.prev_tip = self.tip(self.prev, self.radius(0.0))
        self.prev_mid = self.tip(self.prev, self.radius(0.0) * 0.6)

    def _ease(self, k):
        if self.lash:                                  # 채찍: 첫 튕김 때 조준선에 닿는다
            e = min(1.0, k / self.crack_at[0])
            return 1.0 - (1.0 - e) ** 2
        if self.step == 3:                             # 회오리: 천천히 돌기 시작해 점점 빨라진다
            return k ** 1.5
        if self.step == 2:                             # 내려찍기: 머리 위에서 잠깐 머물다 내리꽂는다
            return k ** 2.2
        return 1.0 - (1.0 - k) ** 2                    # 채찍·공중: 빠르게 나가 끝에서 멎는다

    def angle(self, k):
        """k(0~1) 시점 사슬의 화면 각도(도)."""
        return self.aim + self.side * (self.start + self.sweep * self._ease(k))

    def radius(self, k):
        """k(0~1) 시점 손에서 사슬 끝까지 (3타는 풀려 나가며 커진다. 채찍은 뻗었다가 마지막 튕김 뒤 되감긴다)."""
        if self.lash:                                  # H2: 감긴 채 풀려 길어지고 -> '딱'에 다 펴져 살짝 더 뻗었다(overshoot) -> 되감긴다
            first = self.crack_at[0]
            over = config.CHAIN_LASH_OVER[0]
            if k < first:
                return self.reach * (0.32 + 0.68 * (k / first) ** 1.4)
            if k < first + 0.16:
                return self.reach * (1.0 + (over - 1.0) * math.sin(math.pi * (k - first) / 0.16))
            back = self._recoil_from()
            if k <= back:
                return self.reach
            u = min(1.0, (k - back) / max(0.01, 1.0 - back))
            return self.reach * (1.0 - (1.0 - config.CHAIN_LASH_BACK) * u ** 1.3)
        return self.reach0 + (self.reach1 - self.reach0) * min(1.0, k * 1.5)

    def hand(self):
        p = self.weapon.owner
        cx, cy = p.center
        return cx + self.side * 12, cy + 8

    def tip(self, deg, length=None):
        hx, hy = self.hand()
        r = math.radians(deg)
        length = self.reach if length is None else length
        return hx + math.cos(r) * length, hy + math.sin(r) * length

    def cancel(self):
        self.over = True
        game_world.remove_object(self)

    def update(self, dt):
        if self.over:
            return
        k0 = min(1.0, self.t / self.total)
        self.t += dt
        self.age += dt
        k = min(1.0, self.t / self.total)
        a0, a1 = self.prev, self.angle(k)
        reach = self.radius(k)
        n = 0 if self.lash else max(1, int(abs(a1 - a0) // 4) + 1)   # H2: 채찍은 뻗는 동안 치지 않는다 (판정은 '딱'의 순간, _crack)
        hx, hy = self.hand()
        w = self.weapon
        for j in range(1, n + 1):
            r = math.radians(a0 + (a1 - a0) * j / n)
            dx, dy = math.cos(r), math.sin(r)
            for enemy in list(game_world.world[game_world.LAYER_ENEMY]):
                if not enemy.alive or id(enemy) in self.hit:
                    continue
                if not Pipe._segment_hit(enemy, hx, hy, dx, dy, reach, config.CHAIN_SWING_HALF):
                    continue
                if not w._visible(enemy, hx, hy):
                    continue
                self.hit.add(id(enemy))
                self._strike(enemy, dx, dy)
        if self.step == 3:
            self._tug(dt)
        tip = self.tip(a1, reach)
        mid = self.tip(a1, reach * 0.6)
        px, py = self.prev_tip
        for c in self.crack_at:                        # 채찍 끝이 '딱' 튕기는 순간
            if k0 < c <= k:
                self._crack(a1, reach)
        if self.lash:                                  # 채찍 (H2): 휘어 날아오는 끝이 지나간 자리에 가는 궤적 + 끝 잔상
            tip = self.lash_points(k)[-1]
            if k <= self.crack_at[-1] + 0.04 and math.hypot(tip[0] - px, tip[1] - py) > 6:
                game_world.add_object(ChainTrail(px, py, tip[0], tip[1], color=self.glow, width=6, life=0.1),
                                      game_world.LAYER_EFFECT)
            self.ghosts.append(tip)
            del self.ghosts[:-config.CHAIN_LASH_GHOSTS]
        elif math.hypot(tip[0] - px, tip[1] - py) > 6:   # 사슬 끝·가운데가 지나간 자리: 대시 궤적 그림 두 줄 (휘두른 면)
            wide = 14 if self.step == 3 else 12
            game_world.add_object(ChainTrail(px, py, tip[0], tip[1], color=self.glow, width=wide, life=0.2),
                                  game_world.LAYER_EFFECT)
            mx, my = self.prev_mid
            game_world.add_object(ChainTrail(mx, my, mid[0], mid[1], color=self.glow, width=6, life=0.12),
                                  game_world.LAYER_EFFECT)
        self.prev, self.prev_tip, self.prev_mid = a1, tip, mid
        if k >= 1.0:
            self.over = True
            game_world.remove_object(self)
            if self.step == 3:
                effects.spawn_ring(*tip, self.glow, radius_max=90, life=0.2)
            if self.step == 2:
                effects.add_trauma(config.SHAKE_HIT)
            if self.then is not None:
                self.then(self)

    def _crack(self, deg, reach):
        """채찍 끝이 튕기는 순간 (Y2): 끝에서 작은 별 섬광 + 빛 + 앞으로 튀는 짧은 방사선, 살짝 흔들림.
        H2: 이 순간 사슬은 조준선을 따라 곧게 펴져 있다 -> 판정은 지금, 손에서 끝까지 선을 따라 (각 적 한 번).
        끝에는 작은 충격파 고리(구운 shock-ring-s)."""
        self.cracks += 1
        k = min(1.0, self.t / self.total)
        x, y = self.lash_points(k)[-1] if self.lash else self.tip(deg, reach)
        r = math.radians(deg)
        up = False
        if self.lash:
            length = max(reach, self.reach)
            if self.air:                                   # H3: 땅을 뚫고 치지 않는다 - 땅에 닿으면 끝이 땅 윗면에서 '딱' 튕긴다
                d, spot = self.ground_ray()
                if spot is not None and d <= length:
                    length, self.ground_hit, up = d, spot, True
                    x, y = spot
                    effects.spawn('dust-land', int(x), int(y), flip=self.side < 0, duration=0.3)
            self.reach_used = length
            self._line_hits(deg, length)
            effects.spawn_ring(x, y, CHAIN_HI, radius_max=config.CHAIN_LASH_SHOCK, life=0.16)
        effects.spawn_flare(x, y, self.glow, small=True)
        effects.spawn_bloom(x, y, CHAIN_PULSE, life=0.1, strength=0.8)
        if up:                                             # 땅에서 튀는 불꽃은 위로
            effects.spawn_impact(x, y, self.side * 0.35, 1.0, 5, CHAIN_HI)
        else:
            effects.spawn_impact(x, y, math.cos(r), math.sin(r), 4, CHAIN_HI)
        effects.add_trauma(config.SHAKE_HIT * 0.35)
        if self.lash:                                      # K2: 채찍 '딱' (예전 묶음은 조용히 - 휘두를 때 소리만)
            assets.play_new('chain_crack_ground' if up else 'chain_crack')

    def ground_ray(self):
        """H3: 손에서 조준 방향으로 땅(벽·바닥, 위에서 내려칠 때는 얇은 바닥 '='도)에 닿기까지의 거리와 그 자리(땅 윗면).
        사거리(더 뻗기 포함) 안에 땅이 없으면 (거리, None)."""
        room = self.weapon.owner.room
        far = self.reach * config.CHAIN_LASH_OVER[0] + 4
        if room is None:
            return far, None
        hx, hy = self.hand()
        r = math.radians(self.aim)
        dx, dy = math.cos(r), math.sin(r)
        d = 0.0
        while d <= far:
            x, y = hx + dx * d, hy + dy * d
            if self._ground_at(room, x, y, dy, hy):
                row = room.row_of(y)
                top = room.tile_top(row)
                if room.tile_at(room.col_of(x), row - 1) not in (SOLID_TILE, ) and abs(top - y) <= 14:
                    return d, (x, top)                     # 윗면에 닿았다
                return d, (x, y)                           # 벽 옆면 (그 자리에서 튕긴다)
            d += 4.0
        return far, None

    @staticmethod
    def _ground_at(room, x, y, dy, hy):
        ch = room.tile_at_world(x, y)
        if ch == SOLID_TILE:
            return True
        if ch == '=' and dy < 0:                           # 얇은 바닥은 위에서 내려칠 때만, 윗면 근처에서만
            top = room.tile_top(room.row_of(y))
            return hy > top and top - y <= 14
        return False

    def _keep_out_of_ground(self, pts):
        """H3 (공중 채찍): 점이 땅 속에 들어가면 앞 점에서 그 점까지 땅 경계 바로 앞(땅 윗면 위)으로 당긴다.
        그 뒤의 점은 당긴 자리에서 이어진다 - 사슬이 땅에 닿은 자리에서 쌓이며, 마디가 땅을 뚫지 않는다."""
        room = self.weapon.owner.room
        if room is None:
            return pts
        out = [pts[0]]
        shift = (0.0, 0.0)
        hy = pts[0][1]
        for (x, y) in pts[1:]:
            x, y = x - shift[0], y - shift[1]
            ox, oy = out[-1]
            if self._ground_at(room, x, y, -1.0, hy) or room.line_blocked(ox, oy, x, y, step=4):
                length = math.hypot(x - ox, y - oy) or 1.0
                s = 0.0
                while s + 2.0 <= length:                   # 경계 바로 앞까지
                    nx, ny = ox + (x - ox) * (s + 2.0) / length, oy + (y - oy) * (s + 2.0) / length
                    if self._ground_at(room, nx, ny, -1.0, hy) or room.tile_at_world(nx, ny) == SOLID_TILE:
                        break
                    s += 2.0
                nx, ny = ox + (x - ox) * s / length, oy + (y - oy) * s / length
                shift = (shift[0] + x - nx, shift[1] + y - ny)
                x, y = nx, ny
            out.append((x, y))
        return out

    def _line_hits(self, deg, length):
        """손에서 deg 방향으로 length만큼 곧은 선(반폭 CHAIN_SWING_HALF)에 닿은 적을 친다 (벽 너머 제외, 한 번씩)."""
        hx, hy = self.hand()
        r = math.radians(deg)
        dx, dy = math.cos(r), math.sin(r)
        w = self.weapon
        for enemy in list(game_world.world[game_world.LAYER_ENEMY]):
            if not enemy.alive or id(enemy) in self.hit:
                continue
            if not Pipe._segment_hit(enemy, hx, hy, dx, dy, length, config.CHAIN_SWING_HALF):
                continue
            if not w._visible(enemy, hx, hy):
                continue
            self.hit.add(id(enemy))
            self._strike(enemy, dx, dy)

    def _tug(self, dt):
        """회오리에 감긴 적을 안쪽(주인공 쪽)으로 조금씩 끈다. 끌 수 없는 적(보스)은 그대로."""
        p = self.weapon.owner
        step = config.CHAIN_SPIN_TUG / max(0.1, self.total * 0.6) * dt
        for e in self.wrapped:
            if not e.alive or not getattr(e, 'pullable', True):
                continue
            done = self.tugged.get(id(e), 0.0)
            gap = abs(e.x - p.x) - (p.hb_w / 2 + e.hb_w / 2 + 30)
            move = min(step, config.CHAIN_SPIN_TUG - done, max(0.0, gap))
            if move <= 0:
                continue
            moved = e.pull_step(-move if e.x > p.x else move)
            self.tugged[id(e)] = done + abs(moved)
            e.hold(0.2)

    def _strike(self, enemy, dx, dy):
        w = self.weapon
        p = w.owner
        heavy = self.step in (2, 3)
        ex, ey = enemy.center
        effects.spawn_impact(ex, ey, dx, dy, 6, CHAIN_HI)
        if len(self.hit) == 1:                                                   # 한 번 휘두르기에 쇠 울림 하나 (갈고리와 같은 소리)
            import drama
            assets.play_sound(drama.latch_sound(w.owner.gauge.zone, False))
        killed = w._hit(enemy, self.damage, config.GAIN_HIT, self.fx, big=False, shake=1.3 if heavy else 0.9,
                        stop=0.8 if heavy else 0.6)
        if not killed and self.step == 3:
            self.wrapped.append(enemy)
            enemy.hold(0.3)
        elif not killed and self.step == 2 and getattr(enemy, 'pullable', True):    # 내려찍기: 밀려난다 (카데나 2타)
            enemy.pull_step(config.CHAIN_PUSH * (1 if enemy.x >= p.x else -1))
        if not p.on_ground:
            import mutations
            mutations.on_air_hit(p)                                              # v7 '체공'

    def _recoil_from(self):
        """되감기가 시작되는 때 (0~1): 더 뻗기가 끝나고 마지막 '딱'이 지난 뒤."""
        return max(self.crack_at[0] + 0.16, self.crack_at[-1] + 0.06)

    def seg_fire(self, f):
        """손에서 f(0~1) 자리 마디가 조준선에 눕기를 마치는 때 (H2). 손 쪽이 먼저, 끝이 마지막('딱' 시점).
        끝으로 갈수록 간격이 좁아진다 = 파동이 끝으로 갈수록 빨라져 끝이 가장 빠르게 펴진다."""
        f0, c = config.CHAIN_LASH_FIRE0, self.crack_at[0]
        return f0 + (c - f0) * (1.0 - (1.0 - f) ** 1.7)

    def curl(self, f, k):
        """f 자리 마디가 조준선(손잡이 방향)에서 휜 각도(도, +가 감긴 쪽) (H2)."""
        wind = self.wind
        sgn = 1.0 if wind >= 0 else -1.0
        fire = self.seg_fire(f)
        turn = config.CHAIN_LASH_TURN
        if k < fire - turn:                                                   # 아직 감긴 채: 끝으로 갈수록 더 감겨 휘어 있다
            a = wind * (0.55 + 0.45 * f)
        elif k < fire:                                                        # 눕는 중 (부드럽게)
            u = (k - (fire - turn)) / turn
            a = wind * (0.55 + 0.45 * f) * (1.0 - u * u * (3.0 - 2.0 * u))
        else:                                                                 # 누운 뒤: 반대쪽으로 살짝 넘었다 돌아온다 (되튐)
            q = (k - fire) / 0.12
            a = -sgn * config.CHAIN_LASH_OVER[1] * f * math.sin(math.pi * min(q, 2.0)) * math.exp(-1.2 * q)
        for c in self.crack_at[1:]:                                           # 2타: 손에서 끝으로 한 번 더 지나가는 작은 파동
            d = (k - (c - 0.16 * (1.0 - f) ** 1.5)) / 0.05
            if -3.0 < d < 3.0:
                a += sgn * config.CHAIN_LASH_RIPPLE * math.exp(-d * d) * (0.4 + 0.6 * f)
        back = self._recoil_from()
        if k > back:                                                          # 되감기: 끝이 감긴 쪽으로 말려 든다
            u = min(1.0, (k - back) / max(0.01, 1.0 - back))
            a += sgn * config.CHAIN_LASH_RECOIL * u * f * f
        return a

    def lash_points(self, k):
        """채찍의 점들 (H2): 손에서 끝까지 CHAIN_LASH_SEGS 마디. 마디마다 '감긴 각도 -> 조준선'으로 눕는 때가 손에서 끝으로 늦어져
        감긴 고리가 끝으로 굴러 나가며 펴지고(1타 위, 2타 아래), 끝 마디가 '딱' 시점에 가장 빠르게 펴진다. 펴진 뒤 반대쪽으로 살짝
        넘었다 돌아오고, 되감길 때는 끝이 말려 들며 아래로 처진다. 바닥 밑으로는 내려가지 않는다."""
        hx, hy = self.hand()
        base = self.angle(k)
        n = config.CHAIN_LASH_SEGS
        seg = self.radius(k) / n
        back = self._recoil_from()
        sag = max(0.0, (k - back) / max(0.01, 1.0 - back)) * 0.14 * self.reach   # 되감길 때 처짐 (화면 아래로)
        if self.air:                                                             # H3: 공중 채찍은 조준 그대로 (발바닥 높이에 눌리지 않는다)
            ground, spot = self.ground_ray()
            if spot is not None:                                                 # 땅까지만 뻗고, 닿은 뒤 끝이 땅에서 튕겨 오른다
                seg = min(seg, ground / n)
            bounce = 0.0
            if spot is not None and k > self.crack_at[0]:
                u = min(1.0, (k - self.crack_at[0]) / config.CHAIN_AIR_BOUNCE[1])
                bounce = config.CHAIN_AIR_BOUNCE[0] * math.sin(math.pi * u) * (1.0 - 0.35 * u)
            pts = [(hx, hy)]
            x, y = hx, hy
            for i in range(1, n + 1):
                f = i / n
                r = math.radians(base + self.side * self.curl(f - 0.5 / n, k))
                x += math.cos(r) * seg
                y += math.sin(r) * seg
                pts.append((x, y - sag * math.sin(math.pi * f) + bounce * f ** 2.2))
            return self._keep_out_of_ground(pts)
        floor = self.weapon.owner.y + 6
        pts = [(hx, hy)]
        x, y = hx, hy
        for i in range(1, n + 1):
            f = i / n
            r = math.radians(base + self.side * self.curl(f - 0.5 / n, k))
            x += math.cos(r) * seg
            y += math.sin(r) * seg
            pts.append((x, max(floor, y - sag * math.sin(math.pi * f))))
        return pts

    def chain_points(self, k=None):
        """지금 그릴 사슬의 점들: 손에서 끝까지 8토막. 끝으로 갈수록 조금 전 각도를 따라와 채찍처럼 휜다."""
        k = min(1.0, self.t / self.total) if k is None else k
        if self.lash:
            return self.lash_points(k)
        hx, hy = self.hand()
        unfurl = min(1.0, 0.45 + 2.5 * k)                                        # 손에서 풀려 나가며 길어진다
        lag = config.CHAIN_WHIP_LAG * (1.0 - k * 0.5)
        pts = [(hx, hy)]
        for i in range(1, 9):
            f = i / 8
            kk = max(0.0, k - lag * f ** 1.5)
            a = math.radians(self.angle(kk))
            r = self.radius(k) * unfurl * f
            pts.append((hx + math.cos(a) * r, hy + math.sin(a) * r))
        return pts

    def draw(self):
        if self.over:
            return
        pts = self.chain_points()
        glow = 0.55 if self.step == 3 else 0.35                                  # Y2: 사슬에 옅은 빛 (회오리는 조금 더)
        if self.lash and self.ghosts:                                            # H2: 끝 잔상 (지나온 자리에 옅어지는 빛 점)
            img = assets.image('light/dot_48.png')
            m = len(self.ghosts)
            for j, (gx, gy) in enumerate(self.ghosts[:-1]):
                img.opacify(0.12 + 0.38 * (j + 1) / m)
                assets.draw_image_added(img, int(gx), int(gy) - img.h // 2, color=self.glow, times=1)
            img.opacify(1.0)
        draw_chain_light(pts, self.glow, glow, core=False, tip=False)
        draw_chain(pts, self.glow, age=self.age, flow=1, link=15 if self.lash else 10, light=self.step != 1 and not self.lash,
                   big=self.lash)                                                # H2: 채찍은 큰 고리 (마디가 보이는 굵기)
        (ox, oy), (tx, ty) = pts[-2], pts[-1]
        draw_hook(tx, ty, tx - ox, ty - oy, self.glow)
        draw_chain_light(pts, self.glow, glow, halo=False)


class ChainSerpent:
    """사슬 지상 차징 (H2, 2026-11-29 사용자 "사슬 차징 공격시 파이프 원형 공격이 나가는데 다른 공격이 나가도록"): 땅을 기는 사슬.
    손에서 발 앞 땅으로 내리꽂힌 사슬 머리가 바닥을 따라 뱀처럼 꿈틀대며 앞으로 기어간다(CHARGE_SERPENT speed, 사거리 reach).
    지나는 땅 위의 적(발이 바닥에서 high px 안)을 물어(bite 피해) 그 자리에 묶고, 머리가 멈추면(사거리·벽·낭떠러지) hold초 뒤
    묶인 적을 한꺼번에 조인다(squeeze 피해, 큰 타격) - 사슬이 팽팽해지며 묶인 적을 주인공 쪽으로 drag px 끌고 온다(보스는 피해만).
    그 뒤 사슬이 손으로 감겨 돌아온다. 그림은 사슬 그림(draw_chain, chain_link 시트)과 빛(draw_chain_light)만 쓴다 - 실행 중 사각형 없음.
    단계: crawl -> hold -> squeeze -> back."""

    def __init__(self, weapon, side, reach, bite, squeeze, spec=None):
        self.weapon, self.side = weapon, side
        self.reach, self.bite, self.squeeze_damage = reach, bite, squeeze
        spec = spec or config.CHARGE_SERPENT              # H4: 양옆 펼침의 한 줄(ChainSpreadArm)은 CHARGE_SPREAD
        self.spec = spec
        p = weapon.owner
        self.floor = p.y                                   # 기어가는 바닥 (차징은 땅에서만 나간다)
        self.x0 = self._touchdown(p.x, side)               # 사슬이 땅에 닿는 자리 (H3: 발 앞 땅 윗면 위, 낭떠러지·턱 너머가 아니게)
        self.head = 0.0                                    # 땅에 닿은 자리에서 머리까지 (px)
        self.stage = 'crawl'
        self.t = 0.0                                       # 단계 안 시간
        self.age = 0.0
        self.bound = []                                    # 물려 묶인 적 (차례대로)
        self.bound_at = {}                                 # id(적) -> 묶인 때(age)
        self.dragged = {}                                  # id(적) -> 끌려온 거리
        self.squeezed = False
        self.fx = weapon._fx(False)
        self.glow = effects.zone_glow(p)
        self.over = False
        effects.spawn('dust-land', self.x0, self.floor, flip=side < 0, duration=0.3)

    # ----- 땅 (H3, 2026-11-29 사용자 "사슬 차징 공격 사슬 땅 아래로 기어가지 않도록 하자") -----
    def _walkable(self, x):
        """x 자리가 기어갈 수 있는 땅 윗면인가: 바로 아래가 땅(벽·바닥 '#' 또는 얇은 바닥 '=')이고, 바닥선 위 칸이 벽·턱이 아니다."""
        room = self.weapon.owner.room
        if room is None:
            return True
        return (room.tile_at_world(x, self.floor - 8) in (SOLID_TILE, '=') and
                room.tile_at_world(x, self.floor + 8) != SOLID_TILE and
                room.tile_at_world(x, self.floor + 40) != SOLID_TILE)

    def _touchdown(self, px, side):
        """사슬이 처음 땅에 닿는 자리: 발 앞 26px. 그 사이에 낭떠러지·턱이 있으면 그 앞 마지막 땅 (H2는 따지지 않아 낭떠러지 너머
        허공이나 턱 속에 닿았다)."""
        x = px
        for _ in range(6):                                  # 몸이 땅 끝에 반쯤 걸쳐 있으면 땅 쪽으로 (몸 반폭 안)
            if self._walkable(x):
                break
            x -= side * 4
        else:
            return px
        best = x
        while abs(x - px) < 26:
            x += side * 2
            if not self._walkable(x):
                break
            best = x
        return best

    def _hand_blocked(self):
        """손에서 땅에 닿은 자리까지의 줄이 땅·벽을 뚫는가 (주인공이 낭떠러지로 떨어지거나 벽 너머로 갔다)."""
        room = self.weapon.owner.room
        if room is None:
            return False
        hx, hy = self.hand()
        return room.line_blocked(hx, hy, self.x0, self.floor + self.spec['lift'], step=6)

    # ----- 갱신 -----
    def update(self, dt):
        if self.over:
            return
        self.age += dt
        self.t += dt
        p = self.weapon.owner
        if self.stage != 'back' and (p.y < self.floor - 30 or self._hand_blocked()):
            self._enter('back')                             # H3: 땅을 뚫고 손까지 잇지 않는다 - 떨어지면 사슬을 거둔다
        getattr(self, '_' + self.stage)(dt)

    def _crawl(self, dt):
        step = self.spec['speed'] * dt
        stop = False
        while step > 0 and not stop:                        # 한 번에 16px씩 (벽·낭떠러지를 건너뛰지 않게)
            d = min(16.0, step, self.reach - self.head)
            if d <= 0:
                stop = True
                break
            x = self.x0 + self.side * (self.head + d)
            if not self._walkable(x):
                stop = True                                 # 벽·턱에 닿거나 바닥이 끝났다 (H3: 얇은 바닥 위도 긴다)
                break
            self.head += d
            step -= d
            self._bite_at(x)
        if stop or self.head >= self.reach - 0.5:
            self._enter('hold')
            hx = self.x0 + self.side * self.head
            effects.spawn('dust-land', hx, self.floor, flip=self.side < 0, duration=0.3)

    def _bite_at(self, x):
        w = self.weapon
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            if not e.alive or id(e) in self.bound_at or not self._touches(e, x):
                continue
            self.bound_at[id(e)] = self.age
            ex, ey = e.center
            effects.spawn_impact(ex, self.floor + 20, 0, 1, 5, CHAIN_HI)
            effects.spawn_bloom(ex, self.floor + 16, self.glow, life=0.12, strength=0.7)
            killed = w._hit(e, self.bite, config.GAIN_HIT, self.fx, big=False, shake=0.8, stop=0.5, extra=False)
            if len(self.bound_at) == 1:
                assets.play_new('chain_bite', 'chain_clash')                 # K2: 물기 (예전 묶음은 사슬 부딪힘)
            if not killed and e.alive:
                self.bound.append(e)
                e.hold(1.0)                                 # 조일 때까지 묶여 있다

    def _touches(self, e, x):
        """땅을 기는 머리(x)가 적 e에 닿는가: 몸 가로 안(양옆 14px)이고 발이 땅에서 high px 안 (땅에서 높이 뜬 적은 닿지 않는다)."""
        left, bottom, right, top = e.rect()
        if not (left - 14 <= x <= right + 14):
            return False
        return not (bottom > self.floor + self.spec['high'] or top < self.floor - 10)

    def _hold(self, dt):
        for e in self.bound:
            if e.alive:
                e.hold(0.4)
        if self.t >= self.spec['hold']:
            self._enter('squeeze')
            self._squeeze_hit()

    def _squeeze_hit(self):
        w = self.weapon
        self.squeezed = True
        live = [e for e in self.bound if e.alive]
        import drama
        assets.play_new('chain_squeeze', drama.latch_sound(w.owner.gauge.zone, False))   # K2: 조이며 끌어옴 (예전 묶음은 갈고리 물림)
        for e in live:
            ex, ey = e.center
            effects.spawn_bloom(ex, ey, self.glow, big=True, life=0.18, strength=0.9)
            effects.spawn_ring(ex, ey, self.glow, radius_max=70, life=0.18)
            killed = w._hit(e, self.squeeze_damage, config.GAIN_HIT, self.fx, big=True, shake=1.3, stop=1.2, extra=False)
            if not killed and e.alive:
                e.hold(0.6)
        effects.add_trauma(config.SHAKE_FINISHER * 0.7)

    def _squeeze(self, dt):
        p = self.weapon.owner
        total = self.spec['squeeze_time']
        step = self.spec['drag'] / max(0.05, total) * dt
        for e in self.bound:                                # 팽팽해진 사슬이 묶인 적을 주인공 쪽으로 끌고 온다
            if not e.alive or not getattr(e, 'pullable', True):
                continue
            done = self.dragged.get(id(e), 0.0)
            gap = abs(e.x - p.x) - (p.hb_w / 2 + e.hb_w / 2 + 30)
            move = min(step, self.spec['drag'] - done, max(0.0, gap))
            if move <= 0:
                continue
            moved = e.pull_step(-move if e.x > p.x else move)
            self.dragged[id(e)] = done + abs(moved)
        self.head = max(0.0, self.head - step)              # 사슬도 그만큼 줄어든다
        if self.t >= total:
            self._enter('back')

    def _back(self, dt):
        self.head = max(0.0, self.head - self.spec['back_speed'] * dt)
        if self.head <= 0.0:
            self.over = True
            game_world.remove_object(self)
            w = self.weapon
            if w.hook is self:
                w.hook = None

    def _enter(self, stage):
        self.stage, self.t = stage, 0.0

    @property
    def phase(self):
        """주인공 자세가 본다 (Player._weapon_pose): 조이며 끌어오는 동안은 '당기기' 자세."""
        return 'pull' if self.stage == 'squeeze' else 'out'

    def cancel(self):
        self.over = True
        game_world.remove_object(self)

    # ----- 그리기 -----
    def hand(self):
        p = self.weapon.owner
        cx, cy = p.center
        return cx + self.side * 12, cy + 8

    def points(self):
        """손 -> 땅에 닿은 자리 -> 바닥을 따라 머리까지 (꿈틀거림: 머리 쪽일수록 크게, 조이면 팽팽하게 펴진다).
        H3: 땅을 따라가는 점은 모두 바닥선에서 lift px 위이고 꿈틀거림은 위로만 (고리·갈고리가 바닥에 묻히지 않게).
        손에서 땅까지의 줄이 땅·벽을 뚫으면(거두는 중 주인공이 떨어졌다) 손 쪽 줄은 그리지 않는다."""
        y0 = self.floor + self.spec['lift']
        amp, wave = self.spec['wiggle']
        if self.stage in ('squeeze', 'back'):
            amp *= max(0.0, 1.0 - self.t / 0.06) if self.stage == 'squeeze' else 0.0
        pts = [] if self._hand_blocked() else [self.hand()]
        pts.append((self.x0, y0))
        n = max(1, int(self.head // 16))
        for i in range(1, n + 1):
            d = self.head * i / n
            f = d / max(1.0, self.head)
            wob = amp * f * math.sin((self.head - d) / wave * 2 * math.pi - self.age * 18)
            pts.append((self.x0 + self.side * d, y0 + max(0.0, wob)))
        if len(pts) < 2:
            pts.append((self.x0, y0))
        return pts

    def coil_points(self, e, j, coils):
        """묶인 적 둘레의 고리 j (아래부터). 물린 뒤 감겨 오르고, 조이면 몸에 붙어 떨린다."""
        left, bottom, right, top = e.rect()
        w, h = right - left, top - bottom
        since = self.age - self.bound_at.get(id(e), self.age)
        k = 1.5 - 0.3 * min(1.0, since / 0.12)
        if self.squeezed:
            k = 0.68 + 0.04 * math.sin(self.age * 80)
        y = bottom + 10 + j * (h * 0.6 / max(1, coils - 1))
        rx, ry = (w / 2 + 12) * k, 9 * k
        tilt = 0.16 if j % 2 else -0.16
        span = 360.0 * min(1.0, since / 0.1)
        start = j * 80 + self.age * 600
        pts = []
        for i in range(11):
            a = math.radians(start + span * i / 10)
            x = math.cos(a) * rx
            pts.append((e.x + x, y + math.sin(a) * ry + x * tilt))
        return pts

    def draw(self):
        if self.over:
            return
        pts = self.points()
        taut = self.stage == 'squeeze'
        strength = 0.8 if taut else 0.45
        draw_chain_light(pts, self.glow, strength, core=False, tip=False)
        draw_chain(pts, self.glow, age=self.age, flow=-1 if self.stage in ('squeeze', 'back') else 1,
                   shake=1.6 if taut else 0.0, link=10, light=False)
        (ox, oy), (tx, ty) = pts[-2], pts[-1]
        if self.head > 4:
            draw_hook(tx, ty, tx - ox, ty - oy, self.glow)
        draw_chain_light(pts, self.glow, strength, halo=False)
        if self.stage == 'back':
            return
        for e in self.bound:                               # 묶는 고리 (물린 적마다 아래에서 감겨 오른다)
            if not e.alive:
                continue
            since = self.age - self.bound_at.get(id(e), self.age)
            coils = 1 + min(2, int(since / 0.06))
            for j in range(coils):
                cp = self.coil_points(e, j, 3)
                draw_chain_light(cp, self.glow, 1.0 if self.squeezed else 0.5, core=False, tip=False, halo_gap=40)
                draw_chain(cp, self.glow, age=self.age, flow=-1, shake=2.0 if self.squeezed else 0.0, link=10, light=False)


class ChainSpreadArm(ChainSerpent):
    """H4 양옆 펼침(ChainSpread)의 사슬 한 줄. 땅 규칙(_walkable·_touchdown, H3)과 그림(points·draw·묶는 고리)은 serpent 그대로,
    기는 빠르기·높이는 CHARGE_SPREAD. 물기는 ChainSpread가 한다(두 줄이 한 적을 두 번 물지 않게). 단계 crawl -> hold -> squeeze(끌기·속박,
    팽팽) -> back. 세계에 따로 넣지 않는다 - ChainSpread가 갱신하고 그린다."""

    def __init__(self, spread, side, reach):
        self.spread = spread
        super().__init__(spread.weapon, side, reach, 0.0, 0.0, spec=config.CHARGE_SPREAD)
        self.head_max = 0.0                                # 가장 멀리 펼쳐졌던 길이 (테스트·촬영)

    def _bite_at(self, x):
        self.head_max = max(self.head_max, self.head)
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            if e.alive and not self.spread.has(e) and self._touches(e, x):
                self.spread.catch(e, self)

    def follow(self, dt):
        """끌어오는 동안: 머리는 이 줄에 묶인 적 중 가장 먼 적까지 (적이 끌려오면 사슬도 줄어든다). 없으면 감아 들인다."""
        far = [abs(e.x - self.x0) for e in self.bound if e.alive]
        if far:
            self.head = min(self.head, max(far))
        else:
            self.head = max(0.0, self.head - self.spec['back_speed'] * dt)


class ChainSpreadAirArm:
    """H7 (2026-11-29 사용자 "사슬 차징 시 땅으로 사슬날리지 말고 공중으로 날려") 양옆 펼침(ChainSpread)의 사슬 한 줄, 공중 길
    (CHARGE_SPREAD path 'air'). 손(가슴 높이)에서 옆으로 공중을 가르며 날아간다: 길은 끝으로 갈수록 rise px까지 살짝 위로 휘고
    (path), 끝 갈고리가 앞장서고 마디(채찍과 같은 큰 고리)가 뒤따르며 위아래로 출렁인다(sway, 그림만). 판정은 출렁임 없는 길 둘레
    width px(위아래, 가로는 끝에서 14px) 안에 몸이 닿는 적(공중에 뜬 적·나는 적, 땅의 작은 적도 몸 높이에) - 물기는 ChainSpread.catch가 한다(두 줄이 한 적을 두 번
    물지 않게). 벽·천장·공중의 단단한 칸에서 멈춘다. 끌어오는 동안(squeeze)은 손에서 걸린 적 몸까지 팽팽한 줄로 같이 감겨 돌아온다.
    단계와 이름(stage·head·bound·follow·draw)은 땅 길 ChainSpreadArm과 같다. 세계에 따로 넣지 않는다 - ChainSpread가 갱신하고 그린다.
    그림은 사슬 그림(draw_chain, chain_link 시트)·갈고리(draw_hook)·빛 층만 - 실행 중 사각형 없음."""

    coil_points = ChainSerpent.coil_points                 # 묶는 고리는 serpent와 같은 그림 (e.rect 둘레, 땅과 무관)
    STEP = 16.0                                            # 한 번에 나아가는 거리 (벽을 건너뛰지 않게)

    def __init__(self, spread, side, reach):
        self.spread, self.weapon = spread, spread.weapon
        self.side, self.reach = side, reach
        self.spec = config.CHARGE_SPREAD
        p = self.weapon.owner
        self.floor = p.y
        self.x0, self.y0 = self.hand()                     # 날아가기 시작한 자리 (길은 여기서 잰다)
        self.head = 0.0                                    # 길을 따라 끝(갈고리)까지 가로 거리 (px)
        self.head_max = 0.0                                # 가장 멀리 날아갔던 거리 (테스트·촬영)
        self.stage = 'crawl'                               # 이름은 땅 길과 같다 (crawl = 날아가는 중)
        self.t = 0.0
        self.age = 0.0
        self.bound = []
        self.bound_at = {}
        self.squeezed = False
        self.hit_wall = False                              # 벽·천장에 막혀 멈췄는가
        self.trail = []                                    # 끝이 지나온 자리 (꼬리 빛)
        self.glow = effects.zone_glow(p)

    def hand(self):
        p = self.weapon.owner
        cx, cy = p.center
        return cx + self.side * 12, cy + 8

    def path(self, d):
        """손에서 가로 d px 떨어진 길 위의 점 (출렁임 없음): 끝으로 갈수록 rise px까지 살짝 위로 휜다."""
        f = min(1.0, d / max(1.0, self.reach))
        return self.x0 + self.side * d, self.y0 + self.spec['rise'] * (2 * f - f * f)

    def _solid(self, x, y):
        room = self.weapon.owner.room
        return room is not None and room.tile_at_world(x, y) == SOLID_TILE

    def _blocked_at(self, x, y):
        """이 자리에서 더 못 가는가: 길 점과 앞 8px, 출렁임 폭(위아래)까지 단단한 칸이 있으면 막힌다 (고리가 벽·천장에 묻히지 않게)."""
        amp = self.spec['sway'][0] + 2
        ahead = x + self.side * 8
        return any(self._solid(px, py) for px in (x, ahead) for py in (y, y + amp, y - amp))

    def _crawl(self, dt):
        step = self.spec['speed'] * dt
        stop = False
        while step > 0:
            d = min(self.STEP, step, self.reach - self.head)
            if d <= 0:
                stop = True
                break
            x, y = self.path(self.head + d)
            if self._blocked_at(x, y):
                stop = self.hit_wall = True
                break
            self.head += d
            step -= d
            self.trail = (self.trail + [(x, y)])[-8:]
            self._bite_at(x, y)
        if stop or self.head >= self.reach - 0.5:
            self._enter('hold')
            tx, ty = self.path(self.head)
            if self.hit_wall:                              # 벽에 부딪힌 끝: 작은 불꽃
                effects.spawn_impact(tx, ty, -self.side, 0, 4, CHAIN_HI)
            effects.spawn_bloom(tx, ty, self.glow, life=0.1, strength=0.5)

    def _bite_at(self, x, y):
        self.head_max = max(self.head_max, self.head)
        room = self.weapon.owner.room
        reach = self.spec['width']
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            if not e.alive or self.spread.has(e):
                continue
            left, bottom, right, top = e.rect()
            cx, cy = min(max(x, left), right), min(max(y, bottom), top)   # 몸에서 사슬 끝에 가장 가까운 자리
            if abs(x - cx) > 14 or abs(y - cy) > reach:
                continue                                   # 두께는 위아래로만 (끝 갈고리 너머로는 늘지 않는다)
            if room is not None and room.line_blocked(x, y, cx, cy, step=8):
                continue                                   # 벽 너머는 닿지 않는다
            self.spread.catch(e, self, (cx, cy))

    def follow(self, dt):
        """끌어오는 동안: 끝은 이 줄에 묶인 적 중 가장 먼 적까지 (적이 끌려오면 사슬도 줄어든다). 없으면 감아 들인다."""
        far = [abs(e.x - self.x0) for e in self.bound if e.alive]
        if far:
            self.head = min(self.head, max(far))
        else:
            self.head = max(0.0, self.head - self.spec['back_speed'] * dt)

    def anchor(self):
        """팽팽하게 당기는 동안 사슬 끝이 붙는 자리: 이 줄에 묶인 적 중 가장 먼 적의 몸 가운데. 없으면 None."""
        live = [e for e in self.bound if e.alive]
        if self.stage != 'squeeze' or not live:
            return None
        e = max(live, key=lambda o: abs(o.x - self.x0))
        return e.center

    def _enter(self, stage):
        self.stage, self.t = stage, 0.0

    # ----- 그리기 -----
    def points(self):
        """손 -> 공중 길을 따라 끝까지. 날아가는 동안은 끝 쪽일수록 크게 위아래로 출렁이고(손 쪽은 거의 곧게), 끌어오는 동안은
        손에서 걸린 적 몸까지 팽팽하게 펴진다(출렁임이 0.06초에 잦아든다). 단단한 칸에 들어가는 출렁임은 길 점으로 되돌린다."""
        hx, hy = self.hand()
        room = self.weapon.owner.room
        amp, wave = self.spec['sway']
        to = self.anchor()
        if to is not None:                                 # 팽팽한 줄: 손 -> 걸린 적
            tx, ty = to
            length = math.hypot(tx - hx, ty - hy)
            n = max(1, int(length // self.STEP))
            k = max(0.0, 1.0 - self.t / 0.06)
            pts = [(hx, hy)]
            for i in range(1, n + 1):
                f = i / n
                wob = amp * k * math.sin(f * math.pi) * math.sin(self.age * 40)
                pts.append((hx + (tx - hx) * f, hy + (ty - hy) * f + wob))
            return pts
        if self.stage == 'back':
            amp *= 0.4
        start = self.path(0.0)
        pts = [] if room is not None and room.line_blocked(hx, hy, start[0], start[1], step=6) else [(hx, hy)]
        n = max(1, int(self.head // self.STEP))
        for i in range(1, n + 1):
            d = self.head * i / n
            x, y = self.path(d)
            f = d / max(1.0, self.head)
            wob = amp * f * math.sin((self.head - d) / wave * 2 * math.pi - self.age * 16)
            if not self._solid(x, y + wob):
                y += wob
            pts.append((x, y))
        if len(pts) < 2:
            pts.append(start)
        return pts

    def draw(self):
        pts = self.points()
        taut = self.anchor() is not None
        strength = 0.8 if taut else 0.5
        if self.stage == 'crawl' and len(self.trail) > 2:  # 날아가는 끝의 꼬리 빛
            draw_light_tail(self.trail, self.glow, 0.7)
        draw_chain_light(pts, self.glow, strength, core=False, tip=False)
        draw_chain(pts, self.glow, age=self.age, flow=-1 if self.stage in ('squeeze', 'back') else 1,
                   shake=1.6 if taut else 0.0, link=15, light=False, big=True)   # 채찍과 같은 큰 고리
        (ox, oy), (tx, ty) = pts[-2], pts[-1]
        if not taut and self.head > 4:
            draw_hook(tx, ty, tx - ox, ty - oy, self.glow)    # 끝 갈고리가 앞장선다 (걸려 당길 때는 고리가 몸을 감는다)
        draw_chain_light(pts, self.glow, strength, halo=False, tip=not taut)
        if self.stage == 'back':
            return
        for e in self.bound:                               # 묶는 고리 (serpent와 같은 그림)
            if not e.alive:
                continue
            since = self.age - self.bound_at.get(id(e), self.age)
            coils = 1 + min(2, int(since / 0.06))
            for j in range(coils):
                cp = self.coil_points(e, j, 3)
                draw_chain_light(cp, self.glow, 1.0 if self.squeezed else 0.5, core=False, tip=False, halo_gap=40)
                draw_chain(cp, self.glow, age=self.age, flow=-1, shake=2.0 if self.squeezed else 0.0, link=10, light=False)


class ChainSpread:
    """사슬 지상 차징 'spread' (H4, 2026-11-29 사용자 "사슬 차징 공격을 양옆으로 사슬을 펼쳐서 주변으로 끌어오고 속박 후 맞은 적이
    있다면 평타3타 회전베기를 바로 공격하는 걸로하자"). 단계:
    spread  손에서 발밑 땅으로 내리꽂힌 사슬 두 줄(ChainSpreadArm)이 왼쪽·오른쪽으로 동시에 땅을 따라 펼쳐진다. 지나는 땅 위의 적을
            물어(bite) 묶는다(그 자리에 경직). 벽·턱·낭떠러지·사거리에서 줄마다 멈춘다.
    hold    두 줄이 다 멈추면 잠깐 (hold초).
    pull    묶인 적을 주인공 앞(pull_gap)까지 끌어온다(pull_speed, 최대 pull_time초). 사슬은 팽팽해지고 적을 따라 줄어든다.
            보스·끌 수 없는 적(pullable False)은 그 자리에서 사슬만 팽팽하다.
    bind    끌려온 적을 속박: 고리가 몸에 조여 붙어 떨리고(bind 피해, stun초 경직), bind_time초 뒤 사슬이 손으로 돌아가며
            Chain.spread_whirl = 평타 3타 회오리(+ 끝 조임)가 곧바로 이어진다.
    back    아무도 걸리지 않았으면 두 줄을 감아 들이고 끝 (회오리 없음, 헛방).
    주인공이 땅에서 떨어지면(30px 아래) 거둔다. 그림은 serpent와 같은 사슬 그림·빛·구운 시트만 - 실행 중 사각형 없음."""

    def __init__(self, weapon, reach, bite, bind):
        self.weapon = weapon
        self.spec = config.CHARGE_SPREAD
        self.bite, self.bind_damage = bite, bind
        self.air = self.spec.get('path', 'ground') == 'air'   # H7: 공중 길 (ChainSpreadAirArm), 'ground'면 H4의 땅 길
        arm = ChainSpreadAirArm if self.air else ChainSpreadArm
        self.arms = [arm(self, -1, reach), arm(self, 1, reach)]
        self.floor = self.arms[0].floor
        self.caught = []                                   # 걸린 적 (걸린 차례)
        self.stage = 'spread'
        self.t = 0.0
        self.age = 0.0
        self.whirled = False                               # 회오리로 이어졌는가 (테스트·촬영)
        self.fx = weapon._fx(False)
        self.glow = effects.zone_glow(weapon.owner)
        self.over = False
        if self.air:                                       # 양손에서 공중으로 풀려 나간다
            for a in self.arms:
                effects.spawn_bloom(a.x0, a.y0, self.glow, life=0.14, strength=0.7)
        else:
            effects.spawn_bloom(weapon.owner.x, self.floor + 10, self.glow, life=0.14, strength=0.7)

    # ----- 걸기 -----
    def has(self, e):
        return any(o is e for o in self.caught)

    def catch(self, e, arm, at=None):
        """arm이 적 e를 물었다. at = 물린 자리 (공중 길은 사슬이 몸에 닿은 자리, 땅 길은 발밑)."""
        w = self.weapon
        arm.bound_at[id(e)] = arm.age
        self.caught.append(e)
        ix, iy = at if at is not None else (e.x, self.floor + 18)
        effects.spawn_impact(ix, iy + 2, 0, 1, 5, CHAIN_HI)
        effects.spawn_bloom(ix, iy - 2, self.glow, life=0.12, strength=0.7)
        killed = w._hit(e, self.bite, config.GAIN_HIT, self.fx, big=False, shake=0.8, stop=0.4, extra=False)
        if len(self.caught) == 1:
            assets.play_new('chain_bite', 'chain_clash')                 # K2 물기 (예전 묶음은 사슬 부딪힘)
        if not killed and e.alive:
            arm.bound.append(e)
            e.hold(1.0)                                    # 끌려올 때까지 묶여 있다

    def live(self):
        return [e for arm in self.arms for e in arm.bound if e.alive]

    # ----- 갱신 -----
    def update(self, dt):
        if self.over:
            return
        self.age += dt
        self.t += dt
        for arm in self.arms:
            arm.age += dt
            arm.t += dt
        p = self.weapon.owner
        if self.stage != 'back' and p.y < self.floor - 30:
            self._enter('back')                            # 땅에서 떨어졌다: 거둔다 (회오리 없음)
        getattr(self, '_' + self.stage)(dt)

    def _spread(self, dt):
        for arm in self.arms:
            if arm.stage == 'crawl':
                arm._crawl(dt)                             # 멈추면 그 줄이 스스로 'hold' (끝에 흙먼지)
        if all(arm.stage != 'crawl' for arm in self.arms):
            self._enter('hold')

    def _hold(self, dt):
        for e in self.live():
            e.hold(0.4)
        if self.t < self.spec['hold']:
            return
        if not self.caught:
            self._enter('back')                            # 아무도 안 걸렸다: 회오리 없이 끝 (헛방)
        elif not self.live():
            self._whirl()                                  # 걸린 적이 모두 물려 죽었다: 끌 것 없이 곧바로 회오리
        else:
            self._enter('pull')
            for arm in self.arms:
                arm._enter('squeeze')                      # 팽팽해진다 (꿈틀거림이 펴진다)
            import drama
            assets.play_new('chain_reel_in', drama.latch_sound(self.weapon.owner.gauge.zone, False))   # H4 끌어옴

    def _pull(self, dt):
        p = self.weapon.owner
        step = self.spec['pull_speed'] * dt
        moving = False
        for e in self.live():
            e.hold(0.4)
            if not getattr(e, 'pullable', True):
                continue
            gap = abs(e.x - p.x) - (p.hb_w / 2 + e.hb_w / 2 + self.spec['pull_gap'])
            move = min(step, max(0.0, gap))
            if move <= 0:
                continue
            moved = e.pull_step(move if e.x < p.x else -move)
            if abs(moved) > 0.5:
                moving = True
        for arm in self.arms:
            arm.follow(dt)
        if (not moving and self.t > 0.03) or self.t >= self.spec['pull_time']:
            self._enter('bind')
            self._bind_hit()

    def _bind_hit(self):
        w = self.weapon
        import drama
        assets.play_new('chain_cinch', drama.latch_sound(w.owner.gauge.zone, False))   # 속박: 고리가 한꺼번에 조인다
        for arm in self.arms:
            arm.squeezed = True                            # 고리가 몸에 붙어 떨린다 (serpent의 조임 그림)
        for e in self.live():
            ex, ey = e.center
            effects.spawn_bloom(ex, ey, self.glow, big=True, life=0.16, strength=0.8)
            effects.spawn_ring(ex, ey, self.glow, radius_max=64, life=0.16)
            killed = w._hit(e, self.bind_damage, config.GAIN_HIT, self.fx, big=False, shake=1.0, stop=0.6, extra=False)
            if not killed and e.alive:
                e.hold(self.spec['stun'])
        effects.add_trauma(config.SHAKE_FINISHER * 0.5)

    def _bind(self, dt):
        for arm in self.arms:
            arm.follow(dt)
        if self.t >= self.spec['bind_time']:
            self._whirl()

    def _whirl(self):
        """사슬을 손으로 거두고 평타 3타 회오리를 곧바로 (Chain.spread_whirl)."""
        self.whirled = True
        self._finish()
        self.weapon.spread_whirl(self)

    def _back(self, dt):
        for arm in self.arms:
            arm.stage = 'back'
            arm.head = max(0.0, arm.head - self.spec['back_speed'] * dt)
        if all(arm.head <= 0.0 for arm in self.arms):
            self._finish()

    def _finish(self):
        self.over = True
        game_world.remove_object(self)
        w = self.weapon
        if w.hook is self:
            w.hook = None

    def _enter(self, stage):
        self.stage, self.t = stage, 0.0

    @property
    def phase(self):
        """주인공 자세가 본다 (Player._weapon_pose): 끌어오고 속박하는 동안은 두 손 '당기기' 자세."""
        return 'pull' if self.stage in ('pull', 'bind') else 'out'

    def cancel(self):
        self.over = True
        game_world.remove_object(self)

    def draw(self):
        if self.over:
            return
        for arm in self.arms:
            if arm.head > 0.5 or arm.bound:
                arm.draw()


class ChainCross:
    """사슬 지상 차징 후보 'cross' (H2, 비교용): 사슬 두 줄이 X자로 엇갈리며 앞을 두 번 후려친다 (한 번에 위->아래, 아래->위 두 줄).
    줄마다 ChainSwing('ground')이라 한 적이 최대 4번 맞는다 (CHARGE_CROSS mult x4 = 예전 차징 x2.0)."""

    def __init__(self, weapon, ax, ay, reach, damage):
        self.weapon, self.ax, self.ay = weapon, ax, ay
        self.reach, self.damage = reach, damage
        spec = config.CHARGE_CROSS
        a, gap = spec['angle'], spec['gap']
        self.plan = [(0.0, a, -a), (0.0, -a, a), (gap, a * 1.15, -a * 0.8), (gap, -a * 1.15, a * 0.8)]
        self.time = spec['time']
        self.t = 0.0
        self.swings = []
        self.over = False
        self.phase = 'out'                              # 주인공 자세가 본다 (Player._weapon_pose)

    def update(self, dt):
        if self.over:
            return
        self.t += dt
        w = self.weapon
        while self.plan and self.plan[0][0] <= self.t:
            _, a0, a1 = self.plan.pop(0)
            sw = ChainSwing(w, self.ax, self.ay, a0, a1, self.time, self.reach, self.damage, step=1)
            game_world.add_object(sw, game_world.LAYER_EFFECT)
            self.swings.append(sw)
            assets.play_sound('chain_clash')
        if not self.plan and all(sw.over for sw in self.swings):
            self.over = True
            game_world.remove_object(self)
            if w.hook is self:
                w.hook = None

    def cancel(self):
        self.over = True
        for sw in self.swings:
            if not sw.over:
                sw.cancel()
        game_world.remove_object(self)

    def draw(self):
        pass


class ChainReel(ChainHook):
    """대시 평타 '쓸어 당기기' (W-B, 2026-11-29 사용자: "대시하며 지나온 적들을 쓸어 당겨서 앞으로 모두 데리고 오는 공격"):
    대시하는 동안 지나온 길(반폭 CHAIN_SWEEP_HALF)의 적에 사슬을 걸고(latch), 대시가 끝나면 걸린 적을 모두 대시가 끝난 자리
    앞(대시 방향 쪽)으로 한 줄로 끌어온다(pull). 끌 수 없는 적(보스)은 맞기만 한다. 끌려온 뒤의 경직·기절·충돌·소용돌이와
    묶기(연결 갈래)는 갈고리와 같은 규칙. 모으기 증강이 없어도 끌어온다(대시 평타 자체가 끌어오기)."""
    ARRIVE_STUN = config.CHAIN_SWEEP_STUN
    LATCH_LIMIT = config.DASH_TIME + 0.4            # 대시가 끊겨 끝 신호가 오지 않아도 이 시간이 지나면 끌어온다

    def __init__(self, weapon, side, fx):
        count, _reach, stun = weapon.grip(False, 'chain')
        super().__init__(weapon, float(side), 0.0, weapon._damage(1.0), 99, 0.0, stun, fx, False)
        self.damage = weapon._damage(1.0)
        self.side = side
        self.phase = 'latch'
        self.latch_time = 0.0

    def latch(self, enemy):
        if enemy in self.hooked:
            return
        self.hooked.append(enemy)
        if enemy.pullable:
            self.pulled.append(enemy)

    def start_pull(self):
        if self.phase != 'latch':
            return
        p = self.weapon.owner
        self.dx = float(self.side)
        self.pulled = sorted([e for e in self.pulled if e.alive], key=lambda e: abs(e.x - p.x))   # 가까운 적이 앞줄
        self.tip = self.origin()
        self._end_out()                                  # 묶기(연결 갈래) 뒤 pull, 걸린 적이 없으면 back(바로 끝)
        if self.pulled:
            assets.play_new('chain_reel', 'chain_clash')               # W-F: 감아 당기기 (예전 묶음은 사슬 부딪힘)
            effects.add_trauma(config.SHAKE_HIT * 1.5)
            gx, gy = p.x + self.side * 90, p.center[1]                  # X2: 끌려와 모일 자리에 고리 (어디로 끌려오는지 보이게)
            effects.spawn_ring(gx, gy, CHAIN_CORE, radius_max=80, life=0.24)

    def _update_pull(self, dt):
        """끌어오는 동안 (X2): 끌려오는 적 뒤에 대시 궤적 그림을 남겨 '쓸려 온다'가 보이게."""
        before = [(e, e.center) for e in self.pulled if e.alive]
        super()._update_pull(dt)
        for e, (x0, y0) in before:
            if not e.alive:
                continue
            x1, y1 = e.center
            if abs(x1 - x0) > 4:
                game_world.add_object(ChainTrail(x0, y0, x1, y1, color=CHAIN_CORE, width=10, life=0.16),
                                      game_world.LAYER_EFFECT)

    def _update_latch(self, dt):
        self.latch_time += dt
        self.tip = self.origin()
        p = self.weapon.owner
        if self.latch_time >= self.LATCH_LIMIT or (p.state != 'DASH' and self.latch_time > 0.05 and not p.dash_strike_queued):
            self.start_pull()

    def _stop_x(self, index, enemy):
        """끌려온 index번째 적이 멈추는 x: 주인공 앞(side 쪽)에서부터 차례로 줄 선다."""
        p = self.weapon.owner
        gap = p.hb_w / 2 + config.CHAIN_PULL_GAP
        for e in self.pulled[:index]:
            gap += e.hb_w
        return p.x + self.side * (gap + enemy.hb_w / 2)

    def draw(self):
        if self.phase not in ('latch', 'pull'):
            return
        hx, hy = self.origin()
        pulling = self.phase == 'pull'
        for e in self.hooked[:8]:
            if not e.alive:
                continue
            ex, ey = e.center
            draw_chain([(hx, hy), (ex, ey)], CHAIN_CORE, age=self.age, flow=-1 if pulling else 1,
                       shake=2.5 if pulling else 0.0, link=self.LINK, light=pulling)   # X2: 끌어올 때 빛 마디로 잘 보이게
            draw_hook(ex, ey, ex - hx, ey - hy, CHAIN_CORE)



class ChainWrap(ChainReel):
    """3타 조임 (X2, 2026-11-29): 회오리에 감긴 적을 조여 친 뒤(Chain._finisher_snap), 끌어올 적(모으기 증강)이 있으면 조준 쪽
    주인공 앞으로 한 줄로 끌어온다. 끌려온 뒤 경직·위험 기절·충돌·'목줄'·'소용돌이'·묶기는 갈고리와 같은 규칙.
    끌 적이 없으면 바로 끝난다(묶기는 _end_out에서 그대로)."""
    ARRIVE_STUN = ChainHook.ARRIVE_STUN

    def __init__(self, weapon, side, fx, damage):
        super().__init__(weapon, side, fx)
        self.damage = damage

# =====================================================================================================
# 궁극기 (E 3단계로 공격, 11/19): 무기 x 공격 종류(기본·대시·점프)마다 이름이 있다. 시전하는 순간 화면이 멈추고
# 어두워지며 기술 이름 띠가 지나간 뒤, 범위 안의 적을 여러 번(ULT_HITS) 크게 친다. 플레이어는 그동안 무적.
# 범위: 기본 = 앞쪽 화면 절반 / 대시 = 조준 방향 긴 직선 / 점프 = 좌우 넓게 내려찍기. 궁극기는 **벽·기둥 너머도 맞는다**
# (게이지 75%를 쓰는 화면 기술이라 일반 공격의 시야선 규칙에서 뺐다. 보스는 피해 상한이 있다).
# 보스에게는 한 번에 최대 체력의 ULT_BOSS_CAP까지만. 궁극기 타격은 게이지를 올리지 않는다(처치 보너스만).
# 무기마다 범위 모양이 다르다 (ULT_AREAS): 식칼 = 조준한 곳 일대 칼비, 건틀릿 = 멀리 뻗는 광선,
# 사슬 = 주위 적을 끌어모아 터뜨림. 철파이프는 앞쪽 화면 절반·긴 직선·좌우 내려찍기.
# 컷인 그림은 Codex T23이 오면 이름 띠 자리에 넣는다.
# =====================================================================================================
# 궁극기 v2 (2026-11-24): 무기마다 기술 하나, 구성이 서로 다르다 (아래 Ultimate와 무기별 클래스)
ULT_NAMES = {'pipe': '안개 난무', 'pistol': '기탄 포격', 'gauntlet': '천 개의 주먹', 'chain': '사슬 감옥'}   # K3: 건틀릿 '유성 돌진' -> '천 개의 주먹'
ULT_NAME_METEOR = '유성 돌진'      # K3: config.ULT_GAUNTLET_STYLE = 'meteor'로 되돌리면 예전 이름


def _drop_head_gauge_numbers(p):
    """W2 (12/10): 궁극기를 쓴 E의 게이지 숫자(-25%)가 머리 위에서 솟아 기술 이름 글자와 겹쳤다 (모든 무기).
    이름이 그 자리를 차지하므로, 방금 머리 위에 뜬 게이지 숫자(작은 '%' 글자)는 지운다. 피해 숫자·다른 자리 글자는 그대로."""
    import drama
    for o in list(game_world.world[game_world.LAYER_EFFECT]):
        if (isinstance(o, drama.DamageNumber) and o.size == 'tiny' and o.text.endswith('%') and o.time < 0.3
                and abs(o.x - p.x) < 24 and abs(o.y0 - (p.y + config.PLAYER_HB_H + 40)) < 4):
            game_world.remove_object(o)


def ult_name(wid):
    """지금 설정에서 그 무기의 궁극기 이름 (건틀릿은 ULT_GAUNTLET_STYLE을 따른다)."""
    if wid == 'gauntlet' and config.ULT_GAUNTLET_STYLE == 'meteor':
        return ULT_NAME_METEOR
    return ULT_NAMES[wid]
PUNCH_DIRS = 16                  # K4 k4-punch 시트의 방향 수 (줄 = 단계 x 16 + 방향, tools/make_fx_k4.py)
ULT_COLORS = {'pipe': (150, 235, 255), 'pistol': (180, 250, 240), 'gauntlet': (255, 176, 110), 'chain': (200, 160, 255)}   # 11/25 색 정리: 건틀릿은 주황 (각인 빛·폭발 시트와 같은 계열. 전에는 청록이었다)
ULT_DEEP = {'pipe': (40, 190, 255), 'pistol': (40, 235, 180), 'gauntlet': (255, 130, 40), 'chain': (160, 90, 255)}   # 마무리 연출의 진한 면 색


class ChainQuake:
    """사슬 찍기 착지 (Y2, 2026-11-29): 내려꽂힌 자리에서 사슬 CHAIN_QUAKE_CRACKS줄이 땅을 가르듯 사방으로 뻗는다(바닥을 따라 좌우로
    둘씩, 비스듬히 위로 넷). 줄은 들쭉날쭉 꺾이고(균열), 0.12초에 쏘아지듯 뻗어 머물다 땅으로 감겨 들어간다. 빛을 입힌다(draw_chain_light).
    맞은 적(bind)은 발밑 땅에서 솟은 사슬이 몸을 가로질러 묶는다(stun초). 고정 시드라 같은 자리에서는 같은 모양."""

    class Crack:
        def __init__(self, dx, dy, length, jag, delay, floor):
            self.dx, self.dy, self.length, self.jag, self.delay, self.floor = dx, dy, length, jag, delay, floor

    def __init__(self, x, y, radius, color, stun):
        self.x, self.y = x, y + 4                                     # 땅 겉 (발밑 조금 위)
        self.color, self.stun = color, stun
        self.time = 0.0
        self.life = max(config.CHAIN_QUAKE_TIME, stun + 0.1)
        self.bound = []
        rng = random.Random(int(x) * 31 + int(y))
        floor = [(0.0, 1.0), (6.0, 0.62), (180.0, 1.0), (174.0, 0.62)]
        up = [(30.0, 0.8), (62.0, 0.66), (118.0, 0.66), (150.0, 0.8)]
        self.cracks = []
        for deg, k in (floor + up)[:max(6, config.CHAIN_QUAKE_CRACKS)]:
            on_floor = deg in (0.0, 180.0, 6.0, 174.0)
            a = math.radians(deg + (0 if on_floor else rng.uniform(-8, 8)))
            length = radius * k * rng.uniform(0.9, 1.08)
            jag = [0.0] + [rng.uniform(0, 7) if on_floor else rng.uniform(-14, 14) for _ in range(4)] + [0.0]
            self.cracks.append(self.Crack(math.cos(a), math.sin(a), length, jag, rng.uniform(0.0, 0.04), on_floor))

    def bind(self, e):
        if e not in self.bound:
            self.bound.append(e)

    def extent(self, crack):
        """0~1: 뻗은 정도. 0.12초에 쏘아지듯 뻗고, 0.34초부터 땅으로 감겨 들어간다."""
        t = self.time - crack.delay
        if t <= 0:
            return 0.0
        grow = 1.0 - (1.0 - min(1.0, t / 0.12)) ** 3
        sink = max(0.0, (t - 0.34) / max(0.05, config.CHAIN_QUAKE_TIME - 0.34))
        return max(0.0, grow * (1.0 - sink ** 1.5))

    def crack_points(self, crack):
        ext = self.extent(crack)
        if ext <= 0.04:
            return None
        nx, ny = -crack.dy, crack.dx
        pts = []
        n = len(crack.jag) - 1
        for i, j in enumerate(crack.jag):
            f = i / n
            d = crack.length * ext * f
            pts.append((self.x + crack.dx * d + nx * j * ext, self.y + crack.dy * d + ny * j * ext))
        return pts

    def update(self, dt):
        self.time += dt
        if self.time >= self.life:
            game_world.remove_object(self)

    def draw(self):
        for c in self.cracks:
            pts = self.crack_points(c)
            if pts is None:
                continue
            fresh = self.time - c.delay < 0.2
            draw_chain_light(pts, self.color, 0.9, core=False, tip=False)
            draw_chain(pts, self.color, age=self.time, flow=1, shake=1.5 if fresh else 0.0, link=10, light=False)
            (ox, oy), (tx, ty) = pts[-2], pts[-1]
            draw_hook(tx, ty, tx - ox, ty - oy, self.color)
            draw_chain_light(pts, self.color, 0.9, halo=False)
        if self.time < self.stun:                                     # 묶인 적: 발밑 땅에서 솟은 사슬이 몸을 가로지른다
            rise = min(1.0, self.time / 0.08)
            for e in self.bound:
                if not e.alive:
                    continue
                left, bottom, right, top = e.rect()
                mid = (bottom + top) / 2
                for x0, x1, y0, y1 in ((left - 8, right + 8, bottom + 4, mid + 20), (right + 8, left - 8, bottom + 4, mid - 4)):
                    end = (x0 + (x1 - x0) * rise, y0 + (y1 - y0) * rise)
                    pts = [(x0, y0), end]
                    draw_chain_light(pts, self.color, 0.6, core=False, tip=False)
                    draw_chain(pts, self.color, age=self.time, flow=-1, shake=1.0, link=10, light=False)
                    draw_chain_light(pts, self.color, 0.6, halo=False, tip=False)


class ChainExecution(DashExecution):
    """사슬의 대시 3타 = 표식 셋 처형 (Y2, 2026-11-29 사용자 "각 무기 별로 ... 대시 평타 3타효과를 변경하자"): 처형의 예고 초승달과
    화면을 가르는 가로 빛줄기 대신, 손에서 뻗은 사슬이 적을 휘감아(고리 CHAIN_EXEC_COILS개가 돌며 감겨 듦) 둘째 일격에 조인다
    (squeezed: 고리가 몸에 붙어 떨리며 빛나고 쇠 부딪힘). 끝의 원반 폭발·느려짐·두 동강·피해 규칙은 처형(DashExecution) 그대로."""

    START_SOUND = 'exec_chain_wrap'

    def __init__(self, weapon, enemy):
        super().__init__(weapon, enemy)
        # Y2는 가로 빛줄기·속도선 대신 사슬만 그렸다(lines=False). H1: 긴 가로 빛줄기는 되돌리고 흰 속도선은 뺀다 (config.EXEC_BAND·EXEC_CLEAN)
        self.lines = weapon.weapon_id in config.EXEC_BAND
        self.coils = config.CHAIN_EXEC_COILS
        self.squeezed = False
        weapon.last_execution = self

    def on_hit(self):
        super().on_hit()
        self.squeezed = True
        assets.play_new('exec_chain_cinch', 'chain_clash')            # K2: 감은 고리가 조인다 (예전 묶음은 사슬 부딪힘)

    def _size(self):
        e = self.enemy
        return (getattr(e, 'hb_w', 40), getattr(e, 'hb_h', 70)) if e is not None else (40, 70)

    def tight(self):
        """고리 크기 배율: 감겨 드는 동안 1.9 -> 1.2, 조일 때 0.7, 조인 뒤 0.62에서 떨린다."""
        rt = self.rt
        if rt < self.T1:
            return 1.9 - 0.7 * (rt / self.T1)
        if rt < self.T2:
            return 1.2 - 0.5 * ((rt - self.T1) / (self.T2 - self.T1)) ** 2
        return 0.62 + 0.03 * math.sin(rt * 90)

    def coil_points(self, j):
        w, h = self._size()
        rt = self.rt
        k = self.tight()
        span = 360.0 * min(1.0, rt / (self.T1 * 0.8))                 # 감기기 시작해 한 바퀴가 된다
        y = self.ey - h * 0.32 + j * (h * 0.64 / max(1, self.coils - 1))
        rx, ry = (w / 2 + 16) * k, 11 * k
        tilt = 0.14 if j % 2 else -0.14
        start = j * 75 + rt * 700
        pts = []
        for i in range(13):
            a = math.radians(start + span * i / 12)
            x = math.cos(a) * rx
            pts.append((self.ex + x, y + math.sin(a) * ry + x * tilt))
        return pts

    def draw(self):
        rt = self.rt
        if rt < self.T1:                                              # 예고: 손에서 적까지 사슬이 뻗어 감기 시작한다 (초승달 대신)
            hx, hy = self.player.center
            reach = min(1.0, rt / 0.06)
            end = (hx + (self.ex - hx) * reach, hy + (self.ey - hy) * reach)
            draw_chain_light([(hx, hy), end], self.color, 0.7, core=False, tip=False)
            draw_chain([(hx, hy), end], self.color, age=rt, flow=1, shake=1.5, link=10, light=False)
            draw_chain_light([(hx, hy), end], self.color, 0.7, halo=False)
        else:
            super().draw()
        if rt >= 0.5:
            return
        strength = 0.8 if rt < self.T2 else 1.3 if rt < 0.34 else 1.3 * (1.0 - (rt - 0.34) / 0.16)
        for j in range(self.coils):                                   # 감는 고리: 감겨 들고 -> 조이고 -> 떨리며 빛나다 끊어진다
            pts = self.coil_points(j)
            draw_chain_light(pts, self.color, strength, core=False, tip=False, halo_gap=40)
            draw_chain(pts, self.color, age=rt, flow=-1, shake=2.0 if self.squeezed else 0.0, link=10, light=False)
            draw_chain_light(pts, self.color, strength, halo=False, tip=False)


class Decor:
    """궁극기 연출용 날아가는 그림 (판정 없음): 떨어지는 칼 같은 것."""

    def __init__(self, path, x, y, vx, vy, life):
        self.path, self.x, self.y, self.vx, self.vy, self.life = path, x, y, vx, vy, life

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        if self.life <= 0:
            game_world.remove_object(self)

    def draw(self):
        img = assets.image(self.path)
        assets.draw_image(img, self.x, self.y - img.h // 2)


# ----- v7 사슬 그리기 (2026-11-24 이펙트 개편): 빛나는 헤이즈 심줄 위에 쇠고리, 끝에 작살 갈고리 -----
CHAIN_INK = (10, 12, 20)
CHAIN_METAL = (128, 142, 164)
CHAIN_HI = (236, 244, 252)
CHAIN_CORE = (46, 230, 214)          # 고리 사이를 잇는 헤이즈 심줄
CHAIN_PULSE = (210, 255, 248)        # 심줄을 따라 흐르는 밝은 마디


def _snap(v):
    return int(round(v)) // 2 * 2


class _Rects:
    """단색 칸을 같은 순서로 빠르게 찍는다 (F1 2-1): assets.draw_rect_color와 같은 그림이지만 흰 칸 그림을 한 번만 찾고,
    색이 바뀔 때만 색을 입힌다 (칸마다 색 입히기·되돌리기·투명도 두 번씩 하던 SDL 호출을 줄인다). 끝나면 close()로 되돌린다."""

    def __init__(self):
        self.img = assets.image('placeholder/px_white.png')
        self.img.opacify(1.0)
        self.color = None

    def rect(self, left, bottom, w, h, color):
        if color != self.color:
            from sdl2 import SDL_SetTextureColorMod
            SDL_SetTextureColorMod(self.img.texture, *color)
            self.color = color
        assets.draw_rect_image(self.img, left, bottom, w, h)

    def close(self):
        if self.color is not None:
            from sdl2 import SDL_SetTextureColorMod
            SDL_SetTextureColorMod(self.img.texture, 255, 255, 255)
            self.color = None


# 사슬 고리 한 장 (tools/make_chain_link.py가 굽는다. 예전에 고리마다 그리던 사각형 4~5개와 같은 칸):
# (시트 안 왼쪽, 너비, 높이, 고리 가운데에서 왼쪽 아래까지)
LINK_FLAT = (0, 14, 10, 7, 5)
LINK_UPRIGHT = (14, 8, 12, 4, 6)
# H2: 채찍 평타의 큰 고리 (마디가 실제로 보이는 굵기, 같은 시트 오른쪽)
LINK_FLAT_BIG = (22, 20, 14, 10, 7)
LINK_UPRIGHT_BIG = (42, 12, 18, 6, 9)


def draw_chain(points, glow=CHAIN_CORE, age=0.0, flow=1, shake=0.0, link=10, light=True, core_step=2, big=False):
    """점들(손 -> 꺾인 점 -> 끝)을 잇는 사슬. 아래에 빛나는 심줄(흐르는 밝은 마디), 위에 눕힌 고리·세운 고리를 번갈아.
    flow: 밝은 마디가 흐르는 쪽 (+1 끝으로 = 던질 때, -1 손으로 = 당길 때). shake: 팽팽할 때 옆으로 떨리는 정도(px).
    big (H2): 큰 고리(LINK_FLAT_BIG·LINK_UPRIGHT_BIG)로 그린다 (채찍 평타).
    모두 정수 좌표, 회전 없음. F1 2-1 (그림은 예전과 같은 칸): 고리는 구운 한 장(chain_link)으로 한 번에, 심줄 점은
    같은 자리에 겹치는 것과 바로 뒤에 그릴 고리에 완전히 덮이는 것을 건너뛴다 (사슬 궁극기 한 프레임 그리기 호출이 수천 번이었다)."""
    segs = list(zip(points, points[1:]))
    total = 0.0
    rects = _Rects()
    sheet = assets.image('effects/chain_link.png')
    flat_cell, up_cell = (LINK_FLAT_BIG, LINK_UPRIGHT_BIG) if big else (LINK_FLAT, LINK_UPRIGHT)
    try:
        for (ox, oy), (ex, ey) in segs:
            length = math.hypot(ex - ox, ey - oy) or 1.0
            nx, ny = -(ey - oy) / length, (ex - ox) / length          # 옆 방향 (떨림)
            steep = abs(ey - oy) > abs(ex - ox)
            links = []                                                # 고리 (가운데 x, y, 눕힘?) - 심줄보다 먼저 자리를 센다
            i = 0
            s = link * 0.5
            while s < length:
                k = s / length
                wob = shake * math.sin(age * 55 + (total + s) * 0.12)
                x, y = _snap(ox + (ex - ox) * k + nx * wob), _snap(oy + (ey - oy) * k + ny * wob)
                links.append((x, y, (i % 2 == 0) != steep))
                i += 1
                s += link
            boxes = [(x - flat_cell[3], y - flat_cell[4], x + flat_cell[3], y + flat_cell[4]) if flat else
                     (x - up_cell[3], y - up_cell[4], x + up_cell[3], y + up_cell[4])
                     for x, y, flat in links]
            core = {}                                                 # 심줄 점: 자리 -> 색 (같은 자리는 나중 것이 남는다)
            s = 0.0
            while s <= length:                                        # 심줄
                k = s / length
                wob = shake * math.sin(age * 55 + (total + s) * 0.12)
                x, y = _snap(ox + (ex - ox) * k + nx * wob), _snap(oy + (ey - oy) * k + ny * wob)
                hot = ((total + s) - flow * age * 700) % 70 < 14
                j = int(round((s - link * 0.5) / link))
                if not any(0 <= q < len(boxes) and boxes[q][0] <= x - 1 and x + 1 <= boxes[q][2]
                           and boxes[q][1] <= y - 1 and y + 1 <= boxes[q][3] for q in (j - 1, j, j + 1)):
                    core.pop((x, y), None)
                    core[(x, y)] = CHAIN_PULSE if hot else glow
                s += core_step                                        # 궁극기 갈래처럼 많을 때는 성기게 (W-B)
            for (x, y), color in core.items():
                rects.rect(x - 1, y - 1, 2, 2, color)
            for i, (x, y, flat) in enumerate(links):                  # 고리
                sl, w, h, dx, dy = flat_cell if flat else up_cell
                assets.draw_clip(sheet, sl, 0, w, h, x - dx, y - dy)
                if light and i % 4 == 0:                              # 고리 몇 개마다 부드러운 빛 (빛 층)
                    img = assets.image('light/dot_48.png')
                    img.opacify(0.35)
                    assets.draw_image_added(img, x, y - img.h // 2, color=glow, times=1)
                    img.opacify(1.0)
            total += length
    finally:
        rects.close()


# 작살 갈고리 모양 (2px 칸 단위, 앞 = +x). 가운데 날 + 뒤로 휜 미늘 둘
HOOK_SHAPE = ([(x, 0) for x in range(-3, 8)] + [(x, y) for x in range(-3, 5) for y in (-1, 1)] +
              [(3, 2), (2, 3), (1, 4), (0, 4), (3, -2), (2, -3), (1, -4), (0, -4)])
HOOK_EDGE = {(7, 0), (6, 0), (5, 0)}                             # 날 끝 (흰색)


def draw_hook(x, y, dx, dy, glow=CHAIN_CORE):
    """작살 갈고리 머리: 진행 방향 (dx, dy)으로 돌린 칸 모양을 정수 좌표로 찍는다. 검은 테두리 -> 쇠 -> 날 끝 흰색 -> 헤이즈 심.
    F1 2-1: 같은 자리에 겹치는 칸은 한 번만 (테두리는 한 색이라 아무거나, 색 칸은 나중 것이 남으니 마지막 것만)."""
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx / n, dy / n
    pts = []
    for (a, b) in HOOK_SHAPE:                                     # 칸 하나 = 3px (빈틈 없게 4px 사각으로 찍는다)
        px = x + (a * ux - b * uy) * 3
        py = y + (a * uy + b * ux) * 3
        pts.append((_snap(px), _snap(py), (a, b)))
    img = assets.image('light/dot_48.png')
    img.opacify(0.7)
    assets.draw_image_added(img, int(x), int(y) - img.h // 2, color=glow, times=1)
    img.opacify(1.0)
    rects = _Rects()
    try:
        for px, py in dict.fromkeys((px, py) for px, py, _ in pts):
            rects.rect(px - 4, py - 4, 8, 8, CHAIN_INK)
        top = {}
        for px, py, key in pts:
            color = CHAIN_HI if key in HOOK_EDGE else glow if key[1] == 0 and key[0] < 3 else CHAIN_METAL
            top.pop((px, py), None)
            top[(px, py)] = color
        for (px, py), color in top.items():
            rects.rect(px - 2, py - 2, 4, 4, color)
    finally:
        rects.close()


def draw_chain_line(x0, y0, x1, y1, glow, link=12):
    """(x0, y0)에서 (x1, y1)까지 사슬 (헤이즈 그물·궁극기 사슬 줄). 갈고리 사슬과 같은 그림."""
    draw_chain([(x0, y0), (x1, y1)], glow, link=link, light=False)


def chain_light_spots(points, core_gap=None, halo_gap=None, skip=0.0):
    """사슬 줄(점들)을 따라 빛을 놓을 자리 (Y2): (심지 자리들, 번짐 자리들, 끝 점). 간격 px는 config.ULT_CHAIN_LIGHT_CORE·HALO.
    skip: 손에서 이만큼(px)은 비운다 (갈래가 많을 때 손 둘레가 하얗게 뭉치지 않게)."""
    core_gap = core_gap or config.ULT_CHAIN_LIGHT_CORE[0]
    halo_gap = halo_gap or config.ULT_CHAIN_LIGHT_HALO[0]
    core, halo = [], []
    walked, next_core, next_halo = 0.0, skip, skip + halo_gap * 0.5
    for (ox, oy), (ex, ey) in zip(points, points[1:]):
        length = math.hypot(ex - ox, ey - oy)
        if length <= 0:
            continue
        while next_core <= walked + length:
            k = (next_core - walked) / length
            core.append((ox + (ex - ox) * k, oy + (ey - oy) * k))
            next_core += core_gap
        while next_halo <= walked + length:
            k = (next_halo - walked) / length
            halo.append((ox + (ex - ox) * k, oy + (ey - oy) * k))
            next_halo += halo_gap
        walked += length
    return core, halo, points[-1]


def _on_screen(pts, margin):
    """점들을 감싸는 상자가 화면(+margin px)에 걸치는가 (F1 2-1: 화면 밖 사슬은 그리지 않는다)."""
    ox, oy = assets.draw_offset
    xs = [x for x, _ in pts]
    ys = [y for _, y in pts]
    return (max(xs) + ox >= -margin and min(xs) + ox <= config.SCREEN_W + margin and
            max(ys) + oy >= -margin and min(ys) + oy <= config.SCREEN_H + margin)


def _lighten(color, k):
    return tuple(int(c + (255 - c) * k) for c in color)


def draw_chain_light(points, color, strength=1.0, core=True, halo=True, tip=True, core_gap=None, halo_gap=None, skip=0.0):
    """사슬에 입히는 빛 (Y2, 2026-11-29 사용자 "사슬 궁극기 사용시 사슬들에게도 쌍권총 궁극기처럼 광원효과를 주자"): 빛 층
    (assets/light, 더하기 섞기)만 쓴다. halo = 줄 바깥으로 번지는 큰 빛(사슬 아래에 먼저), core = 줄을 따라 빛나는 심지(사슬 위에),
    tip = 끝(갈고리)의 밝은 점. 번쩍임 줄이기면 절반."""
    import options
    if strength <= 0 or len(points) < 2:
        return
    k = strength * (0.5 if options.reduce_flash else 1.0)
    cores, halos, end = chain_light_spots(points, core_gap, halo_gap, skip)
    if halo:
        img = assets.image('light/bloom_128.png')
        img.opacify(min(1.0, config.ULT_CHAIN_LIGHT_HALO[1] * k))
        for x, y in halos:
            assets.draw_image_added(img, int(x), int(y) - img.h // 2, color=color, times=1)
        img.opacify(1.0)
    if core:
        img = assets.image('light/dot_48.png')
        img.opacify(min(1.0, config.ULT_CHAIN_LIGHT_CORE[1] * k))
        hot = _lighten(color, 0.45)
        for x, y in cores:
            assets.draw_image_added(img, int(x), int(y) - img.h // 2, color=hot, times=1)
        img.opacify(1.0)
    if tip:
        x, y = end
        img = assets.image('light/bloom_128.png')
        img.opacify(min(1.0, config.ULT_CHAIN_LIGHT_TIP * k * 0.6))
        assets.draw_image_added(img, int(x), int(y) - img.h // 2, color=_lighten(color, 0.3), times=1)
        img.opacify(1.0)
        img = assets.image('light/dot_48.png')
        img.opacify(min(1.0, config.ULT_CHAIN_LIGHT_TIP * k))
        assets.draw_image_added(img, int(x), int(y) - img.h // 2, color=_lighten(color, 0.8), times=1)
        img.opacify(1.0)


def draw_light_tail(tail, color, strength=1.0, gap=16):
    """날아가는 사슬 끝이 지나온 자리(오래된 것부터)를 따라 꼬리 빛: 앞쪽(최근)일수록 밝다."""
    import options
    if len(tail) < 2:
        return
    k = strength * (0.5 if options.reduce_flash else 1.0)
    img = assets.image('light/dot_48.png')
    hot = _lighten(color, 0.35)
    n = len(tail) - 1
    for i, ((ox, oy), (ex, ey)) in enumerate(zip(tail, tail[1:])):
        length = math.hypot(ex - ox, ey - oy)
        steps = max(1, int(length // gap))
        for j in range(steps):
            f = (i + j / steps) / n                                   # 0 = 가장 오래된 자리, 1 = 지금 끝
            img.opacify(min(1.0, 0.6 * k * f ** 1.5))
            x, y = ox + (ex - ox) * j / steps, oy + (ey - oy) * j / steps
            assets.draw_image_added(img, int(x), int(y) - img.h // 2, color=hot, times=1)
    img.opacify(1.0)


class Ultimate:
    """궁극기 공통 (v2, 2026-11-24 사용자: 무기별로 다르게 구성, 화면 멈춤·컷인 띠는 없앤다 - 흐름을 끊지 않는다).
    무기마다 아래 클래스 하나. 적 하나가 받는 피해 합은 무기와 상관없이 같다(ULT_BASE_DAMAGE x ULT_HIT_MULT x ULT_HITS),
    보스는 한 번에 최대 체력의 ULT_BOSS_CAP까지. 타격은 게이지를 올리지 않는다. 시전하는 동안 무적."""
    is_ultimate = True
    NAME_LIFT = 70                   # 기술 이름 글자: 주인공 머리 위 이만큼 (X2: 사슬은 config.ULT_CHAIN_NAME_LIFT)

    def __init__(self, weapon, kind, ax, ay):
        p = weapon.owner
        wid = weapon.weapon_id
        self.weapon, self.kind = weapon, kind
        self.name = ult_name(wid)
        self.color = ULT_COLORS[wid]
        self.x0, self.y0 = p.center
        self.floor_y = p.y
        self.side = 1 if ax >= 0 else -1
        length = math.hypot(ax, ay) or 1.0
        self.dx, self.dy = ax / length, ay / length
        self.nova_count = 0                                           # 광역 폭발 이펙트를 터뜨린 횟수 (테스트)
        self.nova_name = 'ult-nova-' + wid                            # 무기마다 색·모양이 다른 폭발
        self.time = 0.0
        self.hits_done = 0
        self.dealt = {}
        self.struck = {}
        self.targets = []
        self.started = False
        p.active_ult = self                                           # F1 1-6: 살아 있는 동안 교체·평타·차징을 막는다 (Player.ult_alive)
        p.invuln_left = max(p.invuln_left, config.ULT_INVULN)
        p.steady_left = max(p.steady_left, config.ULT_INVULN)   # 무적이지만 깜빡이지 않는다
        # E3 (11/30 사용자 "궁극기도 너무 웅장하지도 않고", 쌍권총은 합격): 철파이프·건틀릿·사슬은 제 시전 소리 ult_cast_<무기>,
        # 쌍권총(과 그 파일이 없는 예전 묶음)은 공통 ult_cast 그대로
        assets.play_new(f'ult_cast_{self.weapon.weapon_id}', 'ult_cast')
        _drop_head_gauge_numbers(p)
        effects.float_text(p.x, p.y + config.PLAYER_HB_H + self.NAME_LIFT, self.name, self.color, big=True, life=0.9)
        self._cast_fx(p)

    def _cast_fx(self, p):
        """시전 순간의 연출 (X3: 쌍권총은 자기 것을 쓴다). 공통: 흔들림 + 블러 + 푸른 어둠 + 광역 폭발.
        X1: 블러의 가는 속도선은 무기마다(_lines, 철파이프는 없음)."""
        effects.add_trauma(0.6)
        effects.spawn_blur(*p.center, self.color, p if self._ghosts() else None, lines=self._lines())   # 시전 순간에도 블러
        game_world.add_object(ExecDim(color=(6, 8, 26), strength=config.ULT_DIM * 2, life=0.7), game_world.LAYER_TILES)
        self._nova(*p.center, duration=0.4)

    def _cast_stop(self, p):
        """K3 시전 순간 (철파이프 'slam'·건틀릿 'fists'): 짧은 정지(ULT_CAST_STOP, 0.3초 안쪽) + 멈춘 첫 장면부터 어두워짐
        (타일 층: 주인공·적·이펙트는 밝게) + 주인공 둘레 빛과 광역 폭발. 화면을 가리는 컷인 그림은 없다 (12/9 사용자 '짧게만 허용')."""
        effects.request_hit_stop(config.ULT_CAST_STOP)
        self._warm_sheets()                                            # 멈춘 동안 새 시트를 읽어 둔다 (찍는 순간 처음 읽으며 끊기지 않게)
        effects.add_trauma(0.45)
        game_world.add_object(ExecDim(color=(4, 6, 20), strength=config.ULT_CAST_DIM, life=config.ULT_CAST_DIM_LIFE, instant=True),
                              game_world.LAYER_TILES)
        cx, cy = p.center
        effects.spawn_bloom(cx, cy, self.color, big=True, life=0.3, strength=0.9)
        effects.spawn_ring(cx, cy, self.color, radius_max=220, life=0.3)
        effects.spawn_blur(cx, cy, self.color, p if self._ghosts() else None, lines=self._lines())   # 예전 시전 블러도 남긴다
        self._nova(cx, cy, duration=0.45)

    K3_SHEETS = {'pipe': ('k4-slash', 'k4-cut-mark', 'k3-cut-burst', 'k4-pipe-arc', 'k4-pipe-erupt', 'k3-crack'),   # K4: 구운 시트
                 'gauntlet': ('k4-fist', 'k4-punch', 'k4-giant-fist', 'k3-giant-impact', 'k3-ground-wave', 'k3-crack')}

    def _warm_sheets(self):
        """K3 궁극기가 쓸 색 시트·빛 시트를 미리 읽는다 (assets.preload는 effects만 읽고 light는 처음 쓸 때 읽는다).
        창(렌더러)이 없으면(창 없는 시험·봇 시뮬레이션) 읽지 않는다."""
        import pico2d.pico2d as p2
        if getattr(p2, 'renderer', None) is None:
            return
        for name in self.K3_SHEETS.get(self.weapon.weapon_id, ()):
            effects.sheet_info(name)
            assets.image(f'effects/{name}.png')
            g = effects.glow_of(name)
            if g is not None:
                assets.image(g)

    def _victim_blur(self, x, y, enemies):
        """마무리 일격 순간: 맞은 적들이 가로로 번졌다 모인다 (11/24 사용자 '맞은 적들도 같이 번져야'). 주인공은 번지지 않는다."""
        near = sorted([e for e in enemies if e.alive], key=lambda e: abs(e.x - x))[:FinisherCut.MAX_VICTIMS]
        snaps = [s for s in (_enemy_snap(e) for e in near) if s]
        if snaps:
            effects.spawn_blur(x, y, self.color, None, victims=snaps, centers=[e.center for e in near], lines=False)

    # ----- 공통 도구 -----
    def _ghosts(self):
        """블러가 주인공을 번지게 하고 순간이동 자리에 잔상을 남기는가 (W-D: 철파이프는 config.PIPE_ULT_GHOSTS)."""
        return True

    def _lines(self):
        """블러의 흰 가로 속도선을 그리는가 (X1: 철파이프는 config.PIPE_ULT_LINES)."""
        return True

    def _band(self):
        """마무리의 화면을 가르는 긴 가로 빛줄기(FinisherCut band)를 그리는가. 따로 정하지 않으면 _lines를 따른다
        (K1: 철파이프는 config.PIPE_ULT_BAND로 대시 3타 H1처럼 긴 줄만 되돌린다)."""
        return self._lines()

    def _nova(self, x, y, duration=0.55):
        effects.spawn(self.nova_name, x, y, duration=duration)
        self.nova_count += 1

    def _deal(self, e, share, last=False, knock=1.0, merge=None, quiet=False, soft=False):
        """적 하나에게 궁극기 피해 합의 share만큼. 보스는 상한까지만. 죽였으면 True.
        K3: knock = 밀림 배율(난타는 0: 제자리에 묶인다), merge = 피해 숫자를 하나로 합쳐 올린다, quiet = 타격 이펙트를 부르는 쪽이 그린다.
        K4-fix: soft = 마지막 타격이어도 이펙트는 작게 (작은 방사선·작은 별 섬광, haze-blast 없음. 피해·타격 연출 소리·숫자는 그대로).
        철파이프 마무리의 자국 터짐이 바닥 분출을 덮지 않게. 다른 궁극기는 그대로."""
        p = self.weapon.owner
        damage = (config.ULT_BASE_DAMAGE * p.gauge.zone_multipliers()['attack'] * p.attack_bonus *
                  config.ULT_HIT_MULT * config.ULT_HITS * share)
        import mutations
        awaken = mutations.has(p, 'ult_awaken')          # O1 궁극기 각성: 피해 x1.4, 보스 상한 20%
        if awaken:
            damage *= config.ULT_AWAKEN_MULT
        if not getattr(e, 'pullable', True):              # 보스: 한 번의 궁극기로 최대 체력의 ULT_BOSS_CAP까지만
            cap = config.ULT_AWAKEN_BOSS_CAP if awaken else config.ULT_BOSS_CAP
            damage = min(damage, e.max_hp * cap - self.dealt.get(id(e), 0.0))
        if damage <= 0 or not e.alive:
            return False
        fx = config.ENHANCED_FX_BY_LEVEL[3]             # 궁극기(3단계): 진홍
        import drama
        with drama.hit_style(big=last, color=self.color, merge=merge):
            killed = e.take_damage(damage, from_x=p.x, knock=knock)
        self.dealt[id(e)] = self.dealt.get(id(e), 0.0) + damage
        self.struck[id(e)] = e                         # 마무리의 블러가 맞은 적들도 번지게 한다
        ex, ey = e.center
        if quiet:
            if killed:
                p.gauge.add(p.kill_gain(), 'kill')
            return killed
        effects.spawn(fx['spark'], ex, ey, duration=fx['spark_time'])
        effects.spawn_impact(ex, ey, ex - p.x, ey - p.center[1], config.IMPACT_RAYS['enhanced'], self.color, big=last and not soft)
        effects.spawn_slash_marks(ex, ey, ex - p.x, ey - p.center[1], self.color, big=True, count=2 if last else 1)
        effects.spawn_bloom(ex, ey, self.color, big=last and not soft, strength=0.9)
        if killed:
            p.gauge.add(p.kill_gain(), 'kill')
        if last and soft:
            effects.spawn_flare(ex, ey, self.color, small=True)
        elif last:
            effects.spawn('haze-blast', ex, ey - 40, duration=0.45)
            effects.spawn_flare(ex, ey, self.color)
        return killed

    def _finale(self, cx, cy):
        """마지막 일격: 광역 폭발 + 큰 마무리 연출(FinisherCut) + 무기별 마무리 소리 (화면은 멈추지 않고 잠깐 느려진다)."""
        effects.add_trauma(0.8)
        self._nova(cx, cy)
        # 11/24 사용자: 처형과 같은 마무리 연출 (예고 초승달 없이 첫 일격부터). 빛기둥·큰 고리·별 섬광은 이것으로 대신한다
        game_world.add_object(FinisherCut(cx, cy, ULT_DEEP[self.weapon.weapon_id], self.weapon.owner, start=FinisherCut.T1, slow=(0.36, 0.2),
                                          victims=list(self.struck.values()), ghosts=self._ghosts(), lines=self._band(),
                                          speed_lines=self._lines()),
                              game_world.LAYER_EFFECT)
        assets.play_sound(f'ult_final_{self.weapon.weapon_id}')

    def _in_reach(self, radius, sight=True):
        """시전 자리에서 radius 안의 살아 있는 적 (sight면 벽에 가린 적은 뺀다), 가까운 순."""
        found = []
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            if not e.alive:
                continue
            ex, ey = e.center
            d = math.hypot(ex - self.x0, ey - self.y0)
            if d <= radius and (not sight or self.weapon._visible(e, self.x0, self.y0)):
                found.append((d, id(e), e))
        return [e for _, _, e in sorted(found)]

    def _end(self):
        p = self.weapon.owner
        if getattr(p, 'active_ult', None) is self:
            p.active_ult = None
        game_world.remove_object(self)

    def update(self, dt):
        if not self.started:
            self.started = True
            self._start()
        self.time += dt
        self._step(dt)

    def _start(self):
        pass

    def _step(self, dt):
        self._end()

    def draw(self):
        pass


def _finale_blur(x, y, color, along):
    """K4 마무리 일격의 방향 블러: 쌍권총 기탄포 총구 블러(BlurSmear along)와 같은 방법. along은 y 위쪽 단위 벡터
    (일격이 온 쪽으로 빛 띠가 뻗었다 옅어진다). 번쩍임 줄이기면 없다."""
    import options
    if options.reduce_flash:
        return
    life, reach = config.ULT_FINALE_BLUR
    game_world.add_object(effects.BlurSmear(x, y, color, None, life=life, reach=reach, lines=False, along=along),
                          game_world.LAYER_EFFECT)


class PipeUlt(Ultimate):
    """철파이프 '안개 난무': 둘레 적들 사이를 순간이동하며 벤다. 한 번 벨 때마다 걸린 적 모두에게 베기가 들어간다.
    X1 (11/29 사용자 "원래 있던 위치로부터 적들 위치로 이동할 때 경로를 파랑색 빛으로 다 연결해서 더 화려하게",
    참고 docs/reference/X1_pipe_ult.md): 시전 자리에 빛 표식을 남기고(잔영) -> 순간이동할 때마다 그 구간이 빛줄기로
    쏘아지듯 번쩍 그어지고 빛으로 남는다(땅·공중을 번갈아 꺾인다). 잔상·가로 속도선은 없다.
    K3 (12/9 사용자 "파이프 ... 대쉬 처형이랑 비슷한 느낌이거나 너무 단조로움", 지휘 안 '지금 것을 다듬기',
    참고 docs/reference/K3_ults.md). config.PIPE_ULT_FINALE = 'slam':
      0. 시전: 짧은 정지(ULT_CAST_STOP) + 어둠 -> 파이프에 헤이즈가 모인다 (PIPE_ULT_GATHER)
      1. 난무: 순간이동 베기 ULT_HITS번 (피해 PIPE_ULT_SHARES['slash']를 나눠). 벨 때마다 맞은 적 몸에 베인 자국(CutMarks)이 한 겹씩 쌓인다
      2. 제자리로 돌아와 솟구친다(PIPE_ULT_RISE, 천장이 낮으면 0): 머리 위에 거대한 헤이즈 파이프(GiantPipe)가 맺힌다
      3. 머리 위에서 앞 아래로 내려찍는다: 순간 정지 + 흑백 섬광 + 빛 경로가 한꺼번에 끊어진다
      4. 내려찍은 자리에서 바닥이 갈라지며 헤이즈 기둥이 좌우로 가까운 것부터 차례로 솟는다(방 폭, 벽에서 멈춘다).
         기둥이 지나가는 적의 베인 자국이 연달아 터진다(기둥 + 자국 폭발 몫). 가로 빛줄기가 아니라 세로 기둥의 물결로 끝난다.
    'cut'은 예전 마무리(마지막 베기에서 FinisherCut, 시전 정지 없음) 그대로."""
    BLINK = 0.085
    path = None                  # 지나간 길을 잇는 빛줄기 (PipeUltPath). config.PIPE_ULT_PATH가 꺼지면 None
    HAND = 66                    # 내려찍는 자세에서 손 높이 (발에서, px)
    SWING_END = 31.0             # 거대한 파이프가 바닥을 찍는 각도 (수평 아래로, 도). k3-pipe-giant 시트의 마지막 각도와 같다

    def __init__(self, weapon, kind, ax, ay):
        self.slam = config.PIPE_ULT_FINALE == 'slam'
        super().__init__(weapon, kind, ax, ay)

    def _cast_fx(self, p):
        if self.slam:
            self._cast_stop(p)
        else:
            super()._cast_fx(p)

    def _ghosts(self):
        return config.PIPE_ULT_GHOSTS            # W-D (11/29 사용자 "잔상효과 ... 삭제한다")

    def _lines(self):
        return config.PIPE_ULT_LINES             # X1: 블러의 흰 가로 속도선 없음

    def _band(self):
        return config.PIPE_ULT_BAND              # K1 (11/29 사용자 "철파이프 궁극기 마무리 대시 3타처럼"): 긴 가로 빛줄기는 그린다

    def _start(self):
        p = self.weapon.owner
        p.ult_pose_left = 0.0
        self.targets = self._in_reach(config.ULT_FLURRY_RADIUS)[:config.ULT_FLURRY_TARGETS]
        self.home = (p.x, p.y)
        self.prev = p.center
        if config.PIPE_ULT_PATH and (not self.slam or config.PIPE_ULT_SLAM_PATH):   # 시전 자리에서 시작 (W-D 선 -> X1 빛줄기). K4: 'slam'에는 없다
            self.path = PipeUltPath(p.center)
            # 이펙트 층 맨 아래: 마무리의 어둠(타일 층)에 덮이지 않고, 불꽃·폭발은 그 위에 그린다
            game_world.world[game_world.LAYER_EFFECT].insert(0, self.path)
        self.slash_prev, self.slash_n = -1, 0    # K4: 바로 앞에 띄운 베기 시트 변형 (같은 그림이 잇달아 나오지 않게)
        self.marks = {}                           # K3: {적 id: CutMarks}
        self.bursts = {}                          # K3: {적 id: 터진 자국 수}
        self.pillars = []                         # K3: [(x, 쪽, 솟은 시각)]
        self.rise = 0
        self.slam_at = None
        self.giant = None
        self.phase = 'gather' if self.slam else 'flurry'
        self.phase_t = 0.0
        self.flurry_start = 0.0
        if self.slam:
            p.ult_pose_left = config.ULT_POSE_TIME                     # 모으는 자세
            game_world.add_object(PipeGather(self), game_world.LAYER_EFFECT)

    def _free(self, x, y):
        """그 자리에 주인공 몸이 벽에 끼지 않고 설 수 있나."""
        room = self.weapon.owner.room
        if room is None:
            return True
        hw = config.PLAYER_HB_W / 2 - 2
        for px in (x - hw, x, x + hw):
            for py in (y + 4, y + config.PLAYER_HB_H / 2, y + config.PLAYER_HB_H - 4):
                if room.tile_at_world(px, py) == '#':
                    return False
        return True

    def _step(self, dt):
        p = self.weapon.owner
        p.motion_lock = max(p.motion_lock, dt * 2)                    # 난무하는 동안은 입력·중력으로 움직이지 않는다
        if not self.slam:
            self._step_cut()
            return
        p.invuln_left = max(p.invuln_left, 0.2)                        # K3: 끝까지 무적 (예전 ULT_INVULN 1.3초보다 길다)
        p.steady_left = max(p.steady_left, 0.2)
        self.phase_t += dt
        getattr(self, '_step_' + self.phase)(dt)

    # ----- 예전 마무리 ('cut') -----
    def _step_cut(self):
        p = self.weapon.owner
        while self.hits_done < config.ULT_HITS and self.time >= 0.06 + self.hits_done * self.BLINK:
            self._blink()
        if self.hits_done >= config.ULT_HITS and self.time >= 0.06 + config.ULT_HITS * self.BLINK + 0.08:
            self._return_home()
            if self.path is not None:
                self.path.finish()                                     # 돌아오는 구간이 그어지면 경로 전체가 한꺼번에 빛난다
            self._end()

    def _return_home(self):
        p = self.weapon.owner
        sx, sy = p.center
        old = (p._body_frame(), p.x, p.y, p.face_dir)
        p.x, p.y = self.home                                           # 제자리로
        self._blink_trail(old, (sx, sy))
        if config.PIPE_ULT_STREAKS:
            game_world.add_object(DashStreak((sx, sy, *p.center), life=0.35, width=14, color=self.color),
                                  game_world.LAYER_EFFECT)
        if self.path is not None:
            self.path.add(*p.center)
        p.vx = p.vy = 0.0

    # ----- K3 단계 -----
    def _go(self, phase):
        self.phase, self.phase_t = phase, 0.0

    def _step_gather(self, dt):
        if self.phase_t >= config.PIPE_ULT_GATHER:
            self.weapon.owner.ult_pose_left = 0.0
            self.flurry_start = self.time
            self._go('flurry')

    def _step_flurry(self, dt):
        ft = self.time - self.flurry_start
        while self.hits_done < config.ULT_HITS and ft >= 0.06 + self.hits_done * self.BLINK:
            self._blink()
        if self.hits_done >= config.ULT_HITS and ft >= 0.06 + config.ULT_HITS * self.BLINK + 0.08:
            self._return_home()
            self._begin_rise()

    def _room_tile(self, x, y):
        room = self.weapon.owner.room
        return '.' if room is None else room.tile_at_world(x, y)

    def _floor_below(self, x, y):
        """(x, y)에서 아래로 처음 만나는 바닥(벽·얇은 바닥)의 윗면 y. PIPE_ULT_DROP_MAX 안에 없으면 y."""
        room = self.weapon.owner.room
        if room is None:
            return y
        import room as room_mod
        col = room.col_of(x)
        row = room.row_of(y - 1)
        last = room.row_of(y - config.PIPE_ULT_DROP_MAX)
        for r in range(row, last + 1):
            if room.tile_at(col, r) in (room_mod.SOLID, room_mod.ONEWAY):
                return room.tile_top(r)
        return y

    def _headroom(self, x, y):
        """머리 위로 천장까지 남은 높이(px, PIPE_ULT_RISE + 몇 칸까지만 잰다)."""
        top = y + config.PLAYER_HB_H
        limit = config.PIPE_ULT_RISE + 3 * config.TILE
        hw = config.PLAYER_HB_W / 2 - 2
        h = 0
        while h < limit:
            if any(self._room_tile(px, top + h + 2) == '#' for px in (x - hw, x, x + hw)):
                break
            h += 6
        return h

    def _begin_rise(self):
        p = self.weapon.owner
        p.face_dir = self.side
        head = self._headroom(p.x, p.y)
        rise = min(config.PIPE_ULT_RISE, head - 12)
        self.rise = int(rise) if rise >= config.PIPE_ULT_RISE_MIN else 0
        self.top_y = p.y + self.rise
        floor = self._floor_below(p.x, p.y + 1)
        self.floor_y = floor
        if self.rise:
            L = config.PIPE_ULT_GIANT
            ang = math.radians(self.SWING_END)
            hand_end = floor + L * math.sin(ang)                      # 파이프 끝이 바닥에 닿게: 찍는 순간 손 높이
            self.swing_y = min(self.top_y, hand_end - self.HAND)       # 공중에서 썼으면 찍으며 내려온다 (그보다 높으면)
            self.swing_y = max(self.swing_y, floor)
            reach = L * math.cos(ang)
            self.giant = GiantPipe(self)
            game_world.add_object(self.giant, game_world.LAYER_EFFECT)
            assets.play_sound('swing_plunge')                      # K3: 있는 소리만 (새 소리 목록은 docs/reference/K3_ults.md)
            effects.spawn('dust-land', p.x, p.y, duration=0.3)
        else:                                                          # 천장이 낮다: 솟구치지 않고 제자리에서 찍는다
            self.swing_y = p.y
            reach = config.PIPE_ULT_SLAM_REACH
        self.slam_x = self._clear_ahead(p.x, floor, reach)
        p.ult_pose_left = config.ULT_POSE_TIME - config.ULT_POSE_GATHER - 1e-3   # 해방 자세: 쳐든다
        self._go('rise' if self.rise else 'swing')
        if not self.rise:
            self._swing_pose()

    def _clear_ahead(self, x, floor, reach):
        """앞쪽 reach까지 바닥 높이에서 벽에 막히면 벽 앞에서 찍는다."""
        step = 20
        d = 0
        while d + step <= reach and self._room_tile(x + self.side * (d + step), floor + 30) != '#':
            d += step
        return x + self.side * d

    def _swing_pose(self):
        p = self.weapon.owner
        p.ult_pose_left = 0.0
        p.swing_dir = 's2slam'                                         # T24 내려찍기 그림: 들고 뜸 -> 45도 -> 바닥 타격
        p.swing_anim = None
        p.swing_connected = False
        p.swing_total = p.swing_left = config.PIPE_ULT_SWING + config.PIPE_ULT_CONTACT + config.PIPE_ULT_SLAM_STOP + 0.2

    @staticmethod
    def _ease(k):
        k = max(0.0, min(1.0, k))
        return 1.0 - (1.0 - k) ** 3

    def _step_rise(self, dt):
        p = self.weapon.owner
        k = self.phase_t / config.PIPE_ULT_RISE_TIME
        p.y = self.home[1] + self.rise * self._ease(k)
        if k >= 1.0:
            p.y = self.top_y
            self._go('hang')

    def _step_hang(self, dt):
        if self.phase_t >= config.PIPE_ULT_HANG:
            self._swing_pose()
            assets.play_new('charge_pipe_smash', 'swing_critical')
            self._go('swing')

    def _step_swing(self, dt):
        p = self.weapon.owner
        k = min(1.0, self.phase_t / config.PIPE_ULT_SWING)
        p.y = self.top_y + (self.swing_y - self.top_y) * k * k
        if k >= 1.0:
            p.y = self.swing_y
            self._contact()

    def _contact(self):
        """K4-fix: 호가 바닥에 닿은 장면(k4-pipe-arc 6장)을 PIPE_ULT_CONTACT 동안 먼저 보여 준다 -> 그다음 섬광·분출(_slam).
        지휘(12/10): 찍는 순간 공통 폭발과 별 섬광이 한꺼번에 터져 새 호·분출을 덮었다. 닿음 + 정지 = 예전 정지 시간 (전체 시간 그대로)."""
        self._go('contact')
        effects.add_kick(0, -1, config.KICK_BIG * 0.6)
        effects.add_trauma(0.35)

    def _step_contact(self, dt):
        if self.phase_t >= config.PIPE_ULT_CONTACT:
            self._slam()

    def _slam(self):
        """내려찍는 순간: 정지 + 흑백 섬광 + 빛 경로가 끊어진다 -> 바닥이 갈라지고 기둥 물결이 시작된다."""
        import camera
        import impact_frame
        import postfx
        p = self.weapon.owner
        x, y = self.slam_x, self.floor_y
        self.slam_at = (x, y)
        self.phase = 'slam'                                      # 찍는 한 순간 (끝에서 'wave'로 넘어간다)
        effects.request_hit_stop(config.PIPE_ULT_SLAM_STOP)
        for e in list(self.marked_alive())[:impact_frame.MAX_VICTIMS]:
            impact_frame.trigger(p, e, from_x=p.x, slash=False)          # K4: 흰 가로 베기 선 없이 (내려찍는 일격)
        self._victim_blur(x, y + 80, list(self.marked_alive()))
        effects.add_trauma(1.0)
        effects.add_kick(0, -1, config.KICK_BIG * 1.5)
        postfx.pulse(*camera.to_screen(x, y + 40), strength=0.9, life=0.5)
        if self.path is not None:
            self.path.finish(surge=0.05, fade=0.3)                     # 빛 경로가 내려찍는 순간 한꺼번에 끊어진다
        else:
            assets.play_new('pipe_ult_surge')                          # K4: 경로가 없어도 소리는 그대로 (효과음은 바꾸지 않는다)
        # K4-fix: 공통 폭발은 분출보다 먼저 띄워 분출 뒤에 그리고, 짧게 (분출의 들쭉날쭉한 윤곽이 보이게. 이 궁극기만)
        effects.spawn_quick(self.nova_name, x, y + 40, config.PIPE_ULT_NOVA_TIME)
        self.nova_count += 1
        effects.spawn('k4-pipe-erupt', x, y)                         # K4: 한 장의 바닥 분출 (가운데가 가장 크고 바깥으로 작아진다)
        _finale_blur(x, y + 40, self.color, (-self.side * math.cos(math.radians(self.SWING_END)), math.sin(math.radians(self.SWING_END))))
        game_world.add_object(FloorCrack(x, y, ULT_DEEP['pipe'], wide=True), game_world.LAYER_EFFECT)
        assets.play_sound('ult_final_pipe')
        assets.play_sound('impact_pipe_plunge')
        if self.giant is not None:
            self.giant.hit()
        self._plan_pillars(x, y)
        self._go('wave')

    def marked_alive(self):
        return [m.enemy for m in self.marks.values() if m.enemy.alive]

    def _plan_pillars(self, x, y):
        """가운데 하나 + 좌우로 PIPE_ULT_PILLARS개씩, 가까운 것부터 PIPE_ULT_PILLAR_STEP 간격. 벽에 닿은 쪽은 거기서 멈춘다.
        바닥이 비어 있는 칸(구멍)은 건너뛴다 (물결은 이어진다)."""
        gap, step = config.PIPE_ULT_PILLAR_GAP, config.PIPE_ULT_PILLAR_STEP
        self.schedule = [(x, 0, 0.0, 0)]
        self.reach_k = {-1: 0, 1: 0}
        for side in (-1, 1):
            for k in range(1, config.PIPE_ULT_PILLARS + 1):
                px = x + side * (k * gap + (((k * 7 + (side > 0) * 3) % 5) - 2) * 11)   # 고른 울타리로 보이지 않게 조금씩 어긋난다
                if any(self._room_tile(x + side * d, y + 30) == '#' for d in range((k - 1) * gap, k * gap + 1, 20)):
                    break                                              # 벽: 이 쪽 물결은 여기까지
                self.reach_k[side] = k
                if self._room_tile(px, y - 10) not in ('#', '='):
                    continue                                           # 발밑이 구멍이면 솟지 않는다
                size = 0 if k <= 2 else 1 if k <= 4 else 2              # 가까울수록 높다
                self.schedule.append((px, side, k * step, size))
        self.schedule.sort(key=lambda s: s[2])
        self.wave_i = 0
        self.burst_due = {}
        for key, m in self.marks.items():
            e = m.enemy
            d = abs(e.x - x)
            side = 1 if e.x >= x else -1
            k = min(d / gap, self.reach_k[side])
            self.burst_due[key] = max(k * step, config.PIPE_ULT_BURST_AFTER)   # K4-fix: 분출의 윤곽이 먼저 선 뒤에 자국이 터진다
        self.pillar_hit = set(self.marks)

    def _step_wave(self, dt):
        p = self.weapon.owner
        t = self.phase_t
        if p.y > self.floor_y:                                         # 공중에서 찍었으면 바닥으로 내려선다
            k = min(1.0, t / config.PIPE_ULT_LAND)
            p.y = max(self.floor_y, self.swing_y + (self.floor_y - self.swing_y) * k * k)
        while self.wave_i < len(self.schedule) and t >= self.schedule[self.wave_i][2]:
            px, side, when, size = self.schedule[self.wave_i]
            self.wave_i += 1
            self.pillars.append((px, side, when))
            if side and abs(px - self.slam_at[0]) > config.PIPE_ULT_ERUPT_SPAN:   # K4: 분출 시트 밖에서만 작은 균열 (기둥 시트를 줄지어 띄우지 않는다)
                game_world.add_object(FloorCrack(px, self.floor_y, ULT_DEEP['pipe']), game_world.LAYER_EFFECT)
            if self.wave_i % 3 == 1:
                assets.play_new('chain_crack_ground')
            effects.add_trauma(0.12)
            self._pillar_hits(px)
        for key in list(self.burst_due):
            if t >= self.burst_due[key]:
                self._burst(key)
                del self.burst_due[key]
        if self.wave_i >= len(self.schedule) and not self.burst_due and t >= config.PIPE_ULT_LAND:
            p.y = self.floor_y if p.y > self.floor_y else p.y
            self._go('done')
            self._end()

    def _pillar_hits(self, px):
        """자국 없는 적(난무에 걸리지 않은 적)이 기둥에 닿으면 기둥 몫만. 기본은 끔 (config.PIPE_ULT_PILLAR_SPLASH):
        궁극기의 범위는 예전처럼 난무가 고른 적이고, 기둥은 그 적들의 자국을 터뜨리는 연출이다."""
        if not config.PIPE_ULT_PILLAR_SPLASH:
            return
        w, h = config.PIPE_ULT_PILLAR_HIT
        box = (px - w / 2, self.floor_y, px + w / 2, self.floor_y + h)
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            if e.alive and id(e) not in self.pillar_hit and _overlap(box, e.rect()):
                self.pillar_hit.add(id(e))
                self._deal(e, config.PIPE_ULT_SHARES['pillar'], last=True, soft=True)

    def _burst(self, key):
        """기둥이 지나가며 베인 자국이 한꺼번에 터진다: 기둥 몫 + 자국 몫."""
        m = self.marks.pop(key, None)
        if m is None or not m.enemy.alive:
            if m is not None:
                m.fade()
            return
        shares = config.PIPE_ULT_SHARES
        self.bursts[key] = m.count
        m.burst()
        self._deal(m.enemy, shares['pillar'] + shares['burst'], last=True, soft=True)
        assets.play_sound('impact_enh3')

    def _step_done(self, dt):
        self._end()

    def _end(self):
        for m in list((self.marks or {}).values()):                    # 방을 옮기거나 끊기면 자국도 걷는다
            m.fade()
        if self.giant is not None:
            self.giant.release()
        super()._end()

    def _spot(self, e, side, air):
        """적 e 옆 순간이동 자리 (벽에 끼지 않는 쪽). air면 적 머리 위 공중 (X1: 경로가 한 줄로 겹치지 않고 꺾인다)."""
        lift = config.PIPE_ULT_AIR_LIFT[(self.hits_done // 2) % len(config.PIPE_ULT_AIR_LIFT)] if air else 0
        for up in ((lift, 0) if lift else (0,)):
            for off in (80, 120, 40):                                  # 바로 옆이 벽·턱이면 조금 더 멀리·가까이
                for s in (side, -side):
                    tx, ty = e.x + s * off, e.y + up
                    if self._free(tx, ty):
                        return tx, ty
        return None

    SLASH_VARIANTS = 6

    def _next_slash(self):
        """K4 베기 시트 변형: 바로 앞과 다르게, 고르게 돌며 섞는다."""
        n = self.SLASH_VARIANTS
        step = 1 + (self.slash_n * 3 + self.slash_n // 2) % (n - 1)
        v = self.slash_n % n if self.slash_prev < 0 else (self.slash_prev + step) % n
        self.slash_prev, self.slash_n = v, self.slash_n + 1
        return v

    def _blink_trail(self, old, prev):
        """K4 'slam': 순간이동한 자리에 남는 것. 떠난 자리에 주인공 잔상(궁극기 색 실루엣이 옅어진다) + 도착한 자리 쪽에만 짧은 궤적.
        출발점까지 잇는 선은 긋지 않는다 (12/10 사용자 "파이썬 코드로 쭈욱 이은듯한 이펙트 너무 별로")."""
        if not self.slam:
            return
        p = self.weapon.owner
        frame, ox, oy, face = old
        alpha, life = config.PIPE_ULT_SLAM_GHOST
        game_world.add_object(effects.BodyGhost(frame, ox, oy, face, self.color, alpha, life=life), game_world.LAYER_EFFECT)
        cx, cy = p.center
        px, py = prev
        d = math.hypot(cx - px, cy - py)
        if d > 24:
            k = min(1.0, config.PIPE_ULT_STREAK_MAX / d)
            life, width = config.PIPE_ULT_STREAK
            game_world.add_object(DashStreak((cx - (cx - px) * k, cy - (cy - py) * k, cx, cy), life=life, width=width,
                                             color=self.color), game_world.LAYER_EFFECT)

    def _blink(self):
        p = self.weapon.owner
        i = self.hits_done
        last = i == config.ULT_HITS - 1
        alive = [e for e in self.targets if e.alive]
        if alive:
            e = alive[i % len(alive)]
            side = 1 if self.prev[0] <= e.x else -1                    # 적을 꿰뚫고 반대편에 선다
            spot = self._spot(e, side, air=i % 2 == 1 and not last)    # 땅 -> 공중 -> 땅 ... (마지막 일격은 땅에서)
            if spot is not None:
                if self._ghosts():
                    p.afterimages.append([p.x, p.y, p.face_dir, config.AFTERIMAGE_LIFE, p._body_frame()])
                old = (p._body_frame(), p.x, p.y, p.face_dir)
                p.x, p.y = spot
                self._blink_trail(old, self.prev)
            cx, cy = p.center
            if config.PIPE_ULT_STREAKS:                                # 파란 짧은 궤적: W-D에서 뺐다 (DashStreak 모양은 그대로)
                game_world.add_object(DashStreak((*self.prev, cx, cy), life=0.4, width=18, color=self.color),
                                      game_world.LAYER_EFFECT)
            if self.path is not None:
                self.path.add(cx, cy)
            self.prev = (cx, cy)
            if p.y - e.y > 40:
                p.start_plunge_pose()                                  # 공중에서는 내려찍는 자세
            else:
                p.start_dash_cut()
        share = config.PIPE_ULT_SHARES['slash'] / config.ULT_HITS if self.slam else 1.0 / config.ULT_HITS
        for e in alive:
            ex, ey = e.center
            self._deal(e, share, last and not self.slam)
            effects.spawn_slash_marks(ex, ey, random.uniform(-1, 1), random.uniform(-0.6, 0.6), (255, 255, 255), big=True)
            if self.slam:                                              # K4: 벨 때마다 구운 큰 초승달 베기 (변형 여섯, 잇달아 같은 것 없음)
                effects.spawn('k4-slash', ex, ey, variant=self._next_slash())
            if self.slam and e.alive:                                  # K3: 베인 자국이 한 겹 쌓인다
                m = self.marks.get(id(e))
                if m is None:
                    m = self.marks[id(e)] = CutMarks(e)
                    game_world.add_object(m, game_world.LAYER_EFFECT)
                m.add(i)
        effects.add_trauma(0.3)
        if last and not self.slam:
            if alive:
                cx = sum(e.x for e in alive) / len(alive)
                cy = sum(e.center[1] for e in alive) / len(alive)
            else:
                cx, cy = self.x0, self.y0
            self._finale(cx, cy)
        else:
            assets.play_new('pipe_ult_blink', 'ult_hit')    # K2: 빛줄기로 그어지는 순간이동 베기 (예전 묶음은 궁극기 타격)
        self.hits_done += 1


class PipeUltPath:
    """철파이프 궁극기 '안개 난무'가 지나간 길을 잇는 파란 빛줄기 (W-D 가는 선 -> X1, 2026-11-29 사용자 두 번째 지적
    "경로를 파랑색 빛으로 다 연결해서 더 화려하게". 참고: docs/reference/X1_pipe_ult.md).
    시전 자리 -> 순간이동한 자리들 -> 제자리를 잇는 꺾은선. 단계:
      1. 시전 자리에 빛 표식(잔영)이 남아 마무리까지 깜빡인다.
      2. 순간이동마다 새 구간이 GROW초에 쏘아지듯 뻗고(머리에 흰 빛), FRESH초 동안 가장 굵고 흰 심 -> MID까지 중간 ->
         그 뒤 빛줄기로 남는다(살짝 일렁인다). 도착한 자리마다 작은 별빛.
      3. 마무리(finish): 돌아오는 구간이 그어진 순간 경로 전체가 SURGE초 동안 가장 굵게 한꺼번에 빛나고 자리마다 큰 별빛 ->
         FADE초 동안 가늘어지며 군데군데 끊어져 사라진다(점무늬 디더 없음).
    그림은 구운 둥근 점('dots' 시트, effects.draw_dot), 번지는 빛('light/bloom_256.png'), 별빛 시트('flare-s'·'flare')만
    쓴다(실행 중 사각형 없음, 2px 격자). 시간은 실제 시간으로 흐른다(마무리의 느린 시간에도 늘어지지 않게)."""
    FRESH, MID = 0.10, 0.30          # 구간 나이(초): FRESH까지 가장 굵은 빛, MID까지 흰 심, 그 뒤 남는 빛줄기 (촬영 1차: 0.07초는 불꽃에 묻혔다)
    DOT_W = (6, 10, 14, 20)          # dots 시트 크기 0~3의 지름(px)

    def __init__(self, start):
        self.color = tuple(config.PIPE_ULT_PATH_COLOR)                 # 몸통: 진한 파랑
        self.glow = tuple(config.PIPE_ULT_PATH_GLOW)                   # 번지는 빛: 밝은 하늘색
        self.points = [(tuple(start), 0.0)]          # [((x, y), 생긴 시각)]
        self.t = 0.0
        self.done_at = None
        self.surge_at = None
        self.surge, self.fade_t = config.PIPE_ULT_PATH_SURGE, config.PIPE_ULT_PATH_FADE

    def add(self, x, y):
        self.points.append(((x, y), self.t))

    def finish(self, surge=None, fade=None):
        """마무리: 경로 전체가 한꺼번에 빛났다가 끊어지며 사라진다. K3 내려찍기는 surge·fade를 짧게 준다(찍는 순간 끊어진다)."""
        if self.done_at is None:
            self.done_at = self.t
            self.surge_at = self.t + config.PIPE_ULT_PATH_GROW         # 돌아오는 구간이 다 그어진 순간 한꺼번에
            self.surge = config.PIPE_ULT_PATH_SURGE if surge is None else surge
            self.fade_t = config.PIPE_ULT_PATH_FADE if fade is None else fade
            assets.play_new('pipe_ult_surge')                          # K2: 경로 전체가 빛났다 끊어짐 (예전 묶음은 조용히)

    def update(self, dt):
        self.t += dt / max(0.05, effects.time_scale())                # 실제 시간
        if self.surge_at is not None and self.t - self.surge_at >= self.surge + self.fade_t:
            game_world.remove_object(self)

    def width_at(self, age, surging):
        """빛줄기 굵기(px): 갓 그은 구간이면 생긴 지 age초, surging이면 마무리 번쩍임이 시작된 지 age초."""
        if surging:
            return 28 if age < self.surge else 14
        return 20 if age < self.FRESH else 14

    # ----- 그리기 -----
    def _phase(self):
        """(마무리 번쩍임 중인가, 사라짐 0~1)."""
        if self.surge_at is None or self.t < self.surge_at:
            return False, 0.0
        a = self.t - self.surge_at
        if a < self.surge:
            return True, 0.0
        return False, min(1.0, (a - self.surge) / self.fade_t)

    @staticmethod
    def _bloom(x, y, color, alpha):
        import options
        if alpha <= 0.01:
            return
        img = assets.image('light/bloom_256.png')
        img.opacify(min(1.0, alpha) * (0.5 if options.reduce_flash else 1.0))
        # F1 1-4: draw_image는 x를 가로 가운데로 받는다 (예전에는 img.w // 2를 한 번 더 빼 128px 왼쪽에 그렸다). y만 아래 가장자리로
        assets.draw_image_added(img, int(x) // 2 * 2, int(y) // 2 * 2 - img.h // 2, color=color, times=1)
        img.opacify(1.0)

    def _segment(self, i, x0, y0, x1, y1, width, grow, fade, glow_a, hot):
        full = math.hypot(x1 - x0, y1 - y0)
        if full < 2:
            return
        dx, dy = (x1 - x0) / full, (y1 - y0) / full
        length = full * grow
        for s_ in range(0, int(length) + 1, 44):                       # 번지는 빛 (빛 층): 줄기를 따라 촘촘히 (촬영 2차: 84px는 구슬처럼 뭉쳤다)
            self._bloom(x0 + dx * s_, y0 + dy * s_, self.glow, glow_a * 0.6)
        size = max(0, sum(1 for w in self.DOT_W if w <= width) - 1)
        step = 2 if size <= 1 and fade == 0 else 4                     # K3: 사라지는 동안은 4px 간격 (점 6px 이상이라 끊기지 않는다, 그리기 시간 절반)
        rows = (0,) if width <= 20 else (-4, 0, 4)                     # 가장 굵을 때는 세 줄을 겹친다
        nx, ny = -dy, dx
        n = int(length // step)
        for j in range(n + 1):
            if fade > 0 and ((j * 37 + i * 101) % 97) / 97.0 < fade:      # 끊어지며 사라진다 (고정된 순서로 빠진다)
                continue
            x, y = x0 + dx * j * step, y0 + dy * j * step
            for r in rows:
                effects.draw_dot(x + nx * r, y + ny * r, self.color, size, glow=False)
            if hot and j % 2 == 0:                                      # 흰 심 (굵을 때만)
                effects.draw_dot(x, y, (255, 255, 255), 1 if width >= 20 else 0, glow=False)
        if grow < 1.0:                                                  # 뻗어 나가는 머리: 흰 빛
            hx, hy = x0 + dx * length, y0 + dy * length
            self._bloom(hx, hy, (255, 255, 255), 0.8)
            effects.draw_dot(hx, hy, (255, 255, 255), 3, glow=True)

    def draw(self):
        surging, fade = self._phase()
        grow_t = config.PIPE_ULT_PATH_GROW
        if not surging and fade == 0.0:                                 # 시전 자리의 빛 표식 (잔영): 마무리까지 깜빡인다
            (sx, sy), _ = self.points[0]
            pulse = 0.5 + 0.5 * math.sin(self.t * 40)
            self._bloom(sx, sy, self.glow, 0.45 + 0.35 * pulse)
            effects.draw_dot(sx, sy, self.color, 3, glow=True)
            effects.draw_dot(sx, sy, (255, 255, 255), 1 + int(pulse > 0.5), glow=False)
        for i in range(1, len(self.points)):
            (x0, y0), _ = self.points[i - 1]
            (x1, y1), born = self.points[i]
            age = self.t - born
            grow = min(1.0, age / grow_t) if grow_t > 0 else 1.0
            if surging:
                width = self.width_at(self.t - self.surge_at, True)
                glow_a, hot = 0.85, True
            elif fade > 0:
                width = 14 if fade < 0.3 else 10 if fade < 0.6 else 6
                glow_a, hot = 0.4 * (1.0 - fade), False
            else:
                width = self.width_at(age, False)
                shimmer = 0.06 * math.sin(self.t * 34 + i * 1.7)
                glow_a = (0.8 if age < self.FRESH else 0.5 if age < self.MID else 0.34) + shimmer
                hot = age < self.MID
            self._segment(i, x0, y0, x1, y1, width, grow, fade, glow_a, hot)
        for i, ((x, y), born) in enumerate(self.points):                # 자리마다 별빛: 도착할 때 작게, 마무리에 크게
            if surging:
                k = (self.t - self.surge_at) / self.surge
                effects.draw_tint_sheet('flare', x, y, min(0.999, k), self.color, 0, 2)
            elif i and fade == 0.0 and 0 <= self.t - born < 0.2:
                effects.draw_tint_sheet('flare-s', x, y, min(0.999, (self.t - born) / 0.2), self.color)


class PipeGather:
    """K3 철파이프 궁극기 모으기: 둘레의 헤이즈(구운 점 시트)가 파이프를 쥔 손으로 빨려든다 (PIPE_ULT_GATHER 동안)."""
    COUNT = 16

    def __init__(self, ult):
        self.ult = ult
        self.t = 0.0
        self.seed = random.uniform(0, math.tau)

    def update(self, dt):
        self.t += dt
        if getattr(self.ult, 'phase', 'gather') != 'gather':
            game_world.remove_object(self)

    def draw(self):
        p = self.ult.weapon.owner
        fx, fy = p.x + self.ult.side * 26, p.y + 78
        k = min(1.0, self.t / max(0.01, config.PIPE_ULT_GATHER))
        for i in range(self.COUNT):
            ang = self.seed + i * math.tau / self.COUNT
            prog = (k * 1.6 + i / self.COUNT * 0.8) % 1.0
            r = 210 * (1.0 - prog) ** 1.4
            effects.draw_dot(fx + math.cos(ang) * r, fy + math.sin(ang) * r * 0.85,
                             self.ult.color if i % 3 else (255, 255, 255), size=2 if i % 4 == 0 else 1, alpha=0.35 + 0.65 * prog)
        effects.draw_dot(fx, fy, ULT_DEEP['pipe'], size=3, alpha=0.5 + 0.5 * k)


class CutMarks:
    """K3 철파이프 궁극기: 맞은 적 몸에 겹겹이 쌓이는 베인 자국 (k3-cut-mark 시트, 각도 변형 VARIANTS줄).
    벨 때마다 한 겹(흰 섬광으로 그어짐 -> 파란 빛 자국으로 남아 일렁임). 마무리의 기둥이 지나가면 한꺼번에 터진다(burst).
    시간은 실제 시간 (마무리 정지·느려짐에도 자국은 그대로 보인다)."""
    VARIANTS = 6
    APPEAR = 0.12

    def __init__(self, enemy):
        self.enemy = enemy
        self.items = []               # [(각도 줄, dx, dy, 생긴 시각)]
        self.t = 0.0
        self.gone = None
        self.at = enemy.center

    @property
    def count(self):
        return len(self.items)

    def add(self, i):
        v = (i * 2 + len(self.items)) % self.VARIANTS
        dx = ((i * 37) % 5 - 2) * 6
        dy = ((i * 53) % 5 - 2) * 8
        self.items.append((v, dx, dy, self.t))

    def fade(self):
        if self.gone is None:
            self.gone = self.t

    def burst(self):
        """자국이 한꺼번에 터진다: 겹 수만큼 큰 폭발 (k3-cut-burst) + 별빛, 그리고 사라진다."""
        ex, ey = self.at
        effects.spawn('k3-cut-burst', ex, ey, duration=0.45)       # K4: 별 섬광(flare)의 긴 가로 빛살은 뺐다 (줄 그은 듯 보였다)
        game_world.remove_object(self)

    def update(self, dt):
        self.t += dt / max(0.05, effects.time_scale())
        if self.enemy.alive:
            self.at = self.enemy.center
        elif self.gone is None:
            self.fade()
        if self.gone is not None and self.t - self.gone > 0.15:
            game_world.remove_object(self)

    def draw(self):
        ex, ey = self.at
        for k, (v, dx, dy, born) in enumerate(self.items):
            age = self.t - born
            if age < self.APPEAR:
                tt = 0.5 * age / self.APPEAR                           # 그어짐 (앞쪽 절반 프레임)
            else:
                tt = 0.5 + 0.49 * (0.5 + 0.5 * math.sin(self.t * 10 + k * 1.9))   # 남아 일렁임 (뒤쪽 절반)
            glow = 1.0 if self.gone is None else max(0.0, 1.0 - (self.t - self.gone) / 0.15)
            if glow <= 0:
                continue
            effects.draw_sheet_frame('k4-cut-mark', ex + dx, ey + dy, tt, variant=v, glow=glow)   # K4: 앞 절반 그어짐, 뒤 절반 남아 일렁임


class GiantPipe:
    """K3 철파이프 궁극기의 거대한 헤이즈 파이프 (k3-pipe-giant): 솟구치는 동안 손 위에 세로로 맺히고(form) -> 쳐든 채 빛나고(hold)
    -> 앞 아래로 내려찍어(swing, 마지막 각도 PipeUlt.SWING_END) -> 찍힌 뒤 헤이즈로 흩어진다(hit 뒤 0.32초).
    손(주인공 발 + PipeUlt.HAND)에 붙어 그린다. 왼쪽이면 좌우로 뒤집는다. 시간은 실제 시간."""
    AFTER = 0.32
    SHEET = 'k4-pipe-arc'        # K4: 16장. 0~2 쳐든 끝의 반짝임(K4-fix부터 쓰지 않는다) / 3~5 휘두름 / 6 찍힘 / 7~15 꼬리가 따라와 식는다. 기준점 = 찍는 자리
    FRAMES = 16
    # K4-fix (지휘 12/10: 쳐든 호의 끝이 화면 위에서 잘린다, "이제 친다"가 약하다): 솟구침·머무름 동안은 손이 기준점인 k4-pipe-raise
    # (빛 막대 전체 + 끝 반짝임, 4장)를 그린다. 뒤로 젖힌 각도 변형 셋 중 끝이 화면 안(위 여백 RAISE_MARGIN)에 들어오는 가장 높은 것을 고른다.
    RAISE_SHEET = 'k4-pipe-raise'
    RAISE_ANGLES = (112.0, 138.0, 160.0, 178.0)   # tools/make_fx_k4.py RAISE_ANGLES와 같다 (y 위 기준 도, 앞 = 0)
    RAISE_FRAMES = 4
    RAISE_MARGIN = 90                        # 화면 위 체력·게이지 띠 아래까지

    def __init__(self, ult):
        self.ult = ult
        self.rt = 0.0
        self.t_hit = None
        self.done = False
        self.raise_v = 0                         # 한 번 낮춘 각도는 되돌리지 않는다 (카메라가 움직여도 깜빡이지 않게)

    def hit(self):
        self.t_hit = self.rt
        p = self.ult.weapon.owner
        self.anchor = (p.x, p.y)

    def release(self):
        if self.t_hit is None:
            self.done = True

    def update(self, dt):
        self.rt += dt / max(0.05, effects.time_scale())
        if self.done or (self.t_hit is not None and self.rt - self.t_hit > self.AFTER):
            game_world.remove_object(self)

    def frame(self):
        """K4: 지금 그릴 장 번호 (실수, 0~FRAMES)."""
        u = self.ult
        if self.t_hit is not None:
            return 6.0 + 9.99 * min(1.0, (self.rt - self.t_hit) / self.AFTER)
        if u.phase == 'rise':
            return 1.99 * min(1.0, u.phase_t / config.PIPE_ULT_RISE_TIME)
        if u.phase == 'hang':
            return 2.0
        if u.phase == 'swing':
            return 3.0 + 2.99 * min(1.0, u.phase_t / config.PIPE_ULT_SWING)
        return 6.0

    def frame_t(self):
        return min(0.999, self.frame() / self.FRAMES)

    def raise_variant(self, hx, hy):
        """손 (hx, hy)에서 쳐든 파이프 끝이 화면 위 여백 안에 들어오는 각도 변형 번호."""
        import camera
        sy = camera.to_screen(hx, hy)[1]
        top = config.SCREEN_H - self.RAISE_MARGIN
        v = self.raise_v
        while v < len(self.RAISE_ANGLES) - 1 and sy + config.PIPE_ULT_GIANT * math.sin(math.radians(self.RAISE_ANGLES[v])) > top:
            v += 1
        self.raise_v = v
        return v

    def raise_frame(self):
        u = self.ult
        if u.phase == 'rise':
            return 1.99 * min(1.0, u.phase_t / config.PIPE_ULT_RISE_TIME)
        return 2.0 + 1.99 * min(1.0, u.phase_t / config.PIPE_ULT_HANG)

    def draw(self):
        """손(주인공 발 + HAND)에서 시트의 손 자리만큼 떨어진 곳이 기준점(찍는 자리)이다. 시트의 손 = 기준점에서 뒤로 L cos, 위로 L sin."""
        p = self.ult.weapon.owner
        x, y = (self.anchor if self.t_hit is not None else (p.x, p.y))
        side = self.ult.side
        if self.t_hit is None and self.ult.phase in ('rise', 'hang'):
            hx, hy = x + side * 6, y + PipeUlt.HAND
            v = self.raise_variant(hx, hy)
            effects.draw_sheet_frame(self.RAISE_SHEET, hx, hy, min(0.999, self.raise_frame() / self.RAISE_FRAMES), flip=side < 0, variant=v)
            return
        ang = math.radians(PipeUlt.SWING_END)
        L = config.PIPE_ULT_GIANT
        hx, hy = x + side * 6, y + PipeUlt.HAND
        effects.draw_sheet_frame(self.SHEET, hx + side * L * math.cos(ang), hy - L * math.sin(ang), self.frame_t(), flip=side < 0)


class FloorCrack:
    """K3 바닥 균열 (k3-crack 두 겹 시트에 색을 입힌다): 쩍 갈라짐 -> 빛나는 틈 -> 식어 끊어지며 사라진다.
    wide면 큰 균열(내려찍은 자리·거대한 주먹), 아니면 기둥 발밑의 작은 균열. life는 config.ULT_FISTS_CRACK."""

    def __init__(self, x, y, color, wide=False, life=None):
        self.x, self.y, self.color = x, y, color
        self.variant = 1 if wide else 0
        self.life = life or config.ULT_FISTS_CRACK
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= self.life:
            game_world.remove_object(self)

    def draw(self):
        effects.draw_tint_sheet('k3-crack', self.x, self.y, self.t / self.life, self.color, self.variant)


class PistolUlt(Ultimate):
    """쌍권총 '기탄 포격' (X3, 2026-11-29 사용자: "권총 궁극기도 제대로 반영안됨. 아직도 파이프 궁극기를 가져다 쓴 수준" +
    "메이플스토리 모든 캐릭터의 하이퍼스킬, 5차스킬을 참고". 처음 요청 "제자리에서 마우스 방향으로 쌍권총 난사하는데 쏠 때마다 총구에서
    블러효과, 강력한 총알을 날리기 때문에 에너지 기 형태로"는 지킨다). 참고와 단계 대응은 docs/reference/X3_pistols.md.
      1. 조준 고정 (PISTOL_ULT_LOCK): 제자리에서 두 총을 들고 마우스 쪽으로 조준선(KiSight)이 뻗는다. 배경이 어두운 청록으로
      2. 난사: 두 총을 번갈아 PISTOL_ULT_SHOTS발, 간격이 점점 줄어든다(PISTOL_ULT_INTERVALS). 굵은 기 탄(KiBolt, bullet-ki-xl) +
         지나간 자리의 빛줄기, 쏠 때마다 총구 블러. 맞은 적에는 기운 씨앗(KiSeed)이 박힌다 (피해는 ULT_HITS - 1번까지)
      3. 모으기 (PISTOL_ULT_HOLD): 두 총구에 기운이 모이고(ki-gather) 조준선이 굵고 하얘진다
      4. 기탄포: 화면을 가로지르는 큰 기 탄 한 발(KiLance, ki-lance) + 굵은 빛줄기 + 큰 총구 블러·굴절·킥, 잠깐 느려진다.
         지나가며 닿은 적에도 씨앗을 박는다
      5. 연쇄 폭발: 씨앗이 박힌 적이 가까운 순서로 하나씩 터지며 남은 피해 몫을 받는다
    철파이프·처형의 마무리(FinisherCut: 화면 가로 빛줄기·실루엣·두 동강)는 쓰지 않는다. 적 하나가 받는 피해 합은 다른 궁극기와 같다."""

    def _cast_fx(self, p):
        """시전 순간: 공통의 블러·푸른 어둠·광역 폭발 대신, 짧은 흔들림과 궁극기 내내 깔리는 어두운 청록 (조준선이 돋보이게)."""
        effects.add_trauma(0.25)
        game_world.add_object(ExecDim(color=(2, 16, 16), strength=config.PISTOL_ULT_DIM, life=self._span() + 0.6),
                              game_world.LAYER_TILES)

    @staticmethod
    def _shot_time(i):
        """i번째 난사(0부터)를 쏘는 시각: 간격이 첫 발 -> 마지막 발로 고르게 줄어든다."""
        a, b = config.PISTOL_ULT_INTERVALS
        n = config.PISTOL_ULT_SHOTS
        t = config.PISTOL_ULT_LOCK
        for k in range(i):
            t += a + (b - a) * (k / max(1, n - 2))
        return t

    def _span(self):
        return self._shot_time(config.PISTOL_ULT_SHOTS - 1) + config.PISTOL_ULT_HOLD

    def _start(self):
        p = self.weapon.owner
        p.ult_pose_left = 0.0
        self.shots = 0
        self.counts = {}                                              # 적마다 난사에 맞은 수 (ULT_HITS - 1까지 피해)
        self.next_ok = {}                                             # 적마다 다음 난사 피해가 들어갈 수 있는 시각
        self.seeds = {}                                               # 씨앗이 박힌 적 {id: KiSeed}
        self.home = (p.x, p.y)
        self.lance = None
        self.beam = self.beam_blur = None                             # H5: 기탄포의 일자 빛줄기와 그 위아래 블러
        self.lance_at = None
        self.gathered = False
        self.boom_at = None                                           # 연쇄 폭발을 시작하는 시각
        self.queue = []
        self.detonated = 0
        self.end_at = None
        self.sight = KiSight(self)
        game_world.add_object(self.sight, game_world.LAYER_EFFECT)
        p.start_punch('shoot')
        assets.play_new('ult_ki_sight')                               # K2: 조준 고정 (예전 묶음은 조용히)

    def _hold_pose(self, p, dt):
        """제자리: 입력·중력으로 움직이지 않고, 끝날 때까지 무적·평타 없음 (공통 ULT_INVULN 1.3초보다 길다)."""
        p.motion_lock = max(p.motion_lock, dt * 2)
        p.x, p.y = self.home
        p.vx = p.vy = 0.0
        p.invuln_left = max(p.invuln_left, 0.25)
        p.steady_left = max(p.steady_left, 0.25)
        self.weapon.cooldown = self.weapon.cooldown_max = max(self.weapon.cooldown, 0.25)

    def _step(self, dt):
        p = self.weapon.owner
        self._hold_pose(p, dt)
        if self.shots == 0 and self.time < config.PISTOL_ULT_LOCK and p.punch_left < 0.05:
            p.start_punch('shoot')                                    # 조준 고정 동안 겨눈 자세를 유지
        while self.shots < config.PISTOL_ULT_SHOTS and self.time >= self._shot_time(self.shots):
            self.sight.mode = 'off'
            self._shoot()
        last = self._shot_time(config.PISTOL_ULT_SHOTS - 1)
        if self.shots >= config.PISTOL_ULT_SHOTS and self.lance_at is None:
            if not self.gathered and self.time >= last + 0.04:       # 모으기: 조준선이 굵어지고 총구로 기운이 모인다
                self.gathered = True
                self.sight.mode = 'charge'
                mx, my = p.pistol_muzzle()
                effects.spawn('ki-gather', int(mx) // 2 * 2, int(my) // 2 * 2, duration=config.PISTOL_ULT_HOLD)
                p.start_punch('shoot_big')
                assets.play_new('ult_ki_gather', 'ult_cast')           # K2: 두 총구에 모으기 (예전 묶음은 궁극기 시전 소리)
            if self.time >= last + config.PISTOL_ULT_HOLD:
                self._fire_lance()
        if self.lance is not None and self.lance.gone and self.boom_at is None:
            self.boom_at = self.time + config.PISTOL_ULT_DETONATE_DELAY
            ox, oy = self.home[0], self.home[1] + config.PLAYER_HB_H / 2
            self.queue = sorted(self.seeds.values(), key=lambda sd: math.hypot(sd.x - ox, sd.y - oy))
            self._nova(self.lance.x, self.lance.y)                    # 기탄포가 벽(또는 사거리 끝)에서 터진다
            if not self.queue:                                        # 아무도 맞지 않았다: 마무리 소리만
                assets.play_sound(f'ult_final_{self.weapon.weapon_id}')
        if self.boom_at is not None:
            while self.queue and self.time >= self.boom_at:
                self._detonate(self.queue.pop(0))
                self.boom_at += config.PISTOL_ULT_DETONATE_GAP
            if not self.queue and self.end_at is None:
                self.end_at = self.time + 0.12
        if self.end_at is not None and self.time >= self.end_at:
            self._end()

    def _end(self):
        for sd in list(self.seeds.values()):
            if not sd.popped:
                sd.pop()
        if self.sight in game_world.world[game_world.LAYER_EFFECT]:
            game_world.remove_object(self.sight)
        super()._end()

    def _muzzle_aim(self, side):
        w = self.weapon
        mx, my = w.owner.pistol_muzzle()
        my += side * 3
        return mx, my, w.aim_from(mx, my)

    def _shoot(self):
        import options
        p = self.weapon.owner
        w = self.weapon
        w.side = -w.side
        mx, my, (ax, ay) = self._muzzle_aim(w.side)
        a = math.atan2(ay, ax) + math.radians(random.uniform(-config.PISTOL_ULT_SPREAD, config.PISTOL_ULT_SPREAD))
        dx, dy = math.cos(a), math.sin(a)
        bolt = KiBolt(self, mx, my, dx, dy)
        game_world.add_object(bolt, game_world.LAYER_EFFECT)
        life, width = config.PISTOL_ULT_TRAIL
        game_world.add_object(RailTrail(bolt, mx, my, self.color, life=life, width=width), game_world.LAYER_EFFECT)
        game_world.add_object(MuzzleFlash(mx, my, dx, dy), game_world.LAYER_EFFECT)   # 보통 섬광 (큰 보라 섬광은 16발이 겹쳐 주인공을 덮었다)
        if not options.reduce_flash:                                  # 쏠 때마다 총구 블러 (가볍게). 번쩍임 줄이기면 없다
            life, reach = config.PISTOL_ULT_BLUR
            game_world.add_object(effects.BlurSmear(mx, my, self.color, None, life=life, reach=reach), game_world.LAYER_EFFECT)
            if self.shots % config.PISTOL_ULT_PULSE_EVERY == 0:
                import camera
                import postfx
                postfx.pulse(*camera.to_screen(mx, my), strength=config.PISTOL_ULT_PULSE, life=0.2)
        k = self.shots / max(1, config.PISTOL_ULT_SHOTS - 1)          # 빨라질수록 킥·흔들림도 조금씩 세게
        effects.add_kick(-dx, -dy, config.PISTOL_KICK * (1.0 + 0.6 * k))
        effects.add_trauma(0.06 + 0.06 * k)
        w.kick_left, w.kick_dir = config.PISTOL_BODY_KICK_TIME, (1 if dx >= 0 else -1)
        p.start_punch('shoot')
        assets.play_new('ult_ki_shot', 'shot_big' if self.shots % 2 == 0 else 'shot_critical')   # W-F: 기 탄 (예전 묶음은 총소리 둘을 번갈아)
        self.shots += 1

    def _fire_lance(self):
        """두 총을 모은 기탄포: 화면을 가로지르는 큰 기 탄 + 굵은 빛줄기 + 큰 총구 블러·굴절·킥, 잠깐 느려진다."""
        import options
        p = self.weapon.owner
        mx, my, (dx, dy) = self._muzzle_aim(0)
        variant, dx, dy = lance_dir(dx, dy)                           # H5: 수평 가까이면 정확히 수평, 아니면 시트 방향에 맞춘다
        self.lance_at = self.time
        self.sight.mode = 'off'
        if self.sight in game_world.world[game_world.LAYER_EFFECT]:
            game_world.remove_object(self.sight)
        self.beam = KiBeam(mx, my, variant, p.room)                   # H5: 굵기가 같은 일자 빛줄기가 한 번에 끝까지
        game_world.add_object(self.beam, game_world.LAYER_EFFECT)
        self.lance = KiLance(self, self.beam.x, self.beam.y, dx, dy)
        game_world.add_object(self.lance, game_world.LAYER_EFFECT)
        for side in (1, -1):                                          # 두 총구 섬광
            game_world.add_object(MuzzleFlash(mx, my + side * 4, dx, dy, True), game_world.LAYER_EFFECT)
        effects.spawn_bloom(mx, my, self.color, big=True, life=0.3, strength=1.0)
        self.beam_blur = None
        if not options.reduce_flash:                                  # H5 사용자: "해당 빛줄기 위 아래로 블러" (빔 축에 수직으로 번진다)
            self.beam_blur = effects.BlurSmear(self.beam.x, self.beam.y, self.color, None, life=config.PISTOL_ULT_LANCE_BLUR,
                                               lines=False, axis=(dx, dy), length=self.beam.length)
            game_world.add_object(self.beam_blur, game_world.LAYER_EFFECT)
            life, reach = config.PISTOL_ULT_LANCE_MUZZLE_BLUR           # H6 사용자: "마지막 발사시 총구에서 블러효과" (쏜 방향으로, 크게)
            game_world.add_object(effects.BlurSmear(self.beam.x, self.beam.y, self.color, None, life=life, reach=reach,
                                                    lines=False, along=(dx, dy)), game_world.LAYER_EFFECT)
            import camera
            import postfx
            postfx.pulse(*camera.to_screen(mx, my), strength=0.9, life=0.45)
            postfx.tear(self.beam.x, self.beam.y, dx, dy, self.beam.length)   # H6 사용자: "빛줄기 위 아래로 공간이 찢어지는"
        effects.add_kick(-dx, -dy, config.PISTOL_ULT_LANCE_KICK)
        effects.add_trauma(0.6)
        effects.request_slow_motion(*config.PISTOL_ULT_LANCE_SLOW)
        p.start_punch('shoot_big')
        self.weapon.kick_left, self.weapon.kick_dir = config.PISTOL_BODY_KICK_TIME * 3, (1 if dx >= 0 else -1)
        assets.play_new('ult_ki_lance', 'shot_critical')              # K2: 기탄포 (W-F v5는 관통 일섬 소리를 빌렸다)

    def _seed(self, e):
        sd = self.seeds.get(id(e))
        if sd is None:
            sd = self.seeds[id(e)] = KiSeed(self, e)
            game_world.add_object(sd, game_world.LAYER_EFFECT)
        return sd

    def bolt_hit(self, e):
        """난사 기 탄 하나가 적 e에 닿았다 (KiBolt가 부른다). 씨앗을 박고, 피해는 적마다 PISTOL_ULT_GAP초에 한 번, ULT_HITS - 1번까지
        (마지막 몫은 연쇄 폭발이 준다). 그 사이에 닿은 탄은 작은 빛만."""
        if not e.alive:
            return
        ex, ey = e.center
        sd = self._seed(e)
        n = self.counts.get(id(e), 0)
        if n >= config.ULT_HITS - 1 or self.time < self.next_ok.get(id(e), 0.0):
            effects.spawn_bloom(ex, ey, self.color, life=0.08, strength=0.45)
            return
        self.counts[id(e)] = n + 1
        sd.count = n + 1
        self.next_ok[id(e)] = self.time + config.PISTOL_ULT_GAP
        self._deal(e, 1.0 / config.ULT_HITS)
        effects.add_trauma(0.1)
        assets.play_new('ult_ki_seed', 'ult_hit')                     # K2: 기운 씨앗이 박힘 (예전 묶음은 궁극기 타격)

    def lance_hit(self, e):
        """기탄포가 적 e를 꿰뚫었다: 씨앗을 박는다 (피해는 연쇄 폭발에서). 꿰뚫는 순간의 빛·방사선."""
        if not e.alive:
            return
        ex, ey = e.center
        sd = self._seed(e)
        sd.count = max(sd.count, 1)
        sd.lanced = True
        snap = _enemy_snap(e)
        if self.beam_blur is not None and snap:                       # H5: 빔 위의 적도 위아래로 번진다
            self.beam_blur.victims.append(snap)
        effects.spawn_impact(ex, ey, self.lance.dx, self.lance.dy, config.IMPACT_RAYS['enhanced'], self.color, big=True)
        effects.spawn_bloom(ex, ey, self.color, big=True, life=0.2, strength=0.9)
        effects.add_trauma(0.2)

    def _detonate(self, sd):
        """씨앗 하나가 터진다: 그 적에게 남은 피해 몫 (ULT_HITS - 난사에 맞은 수) + 폭발·굴절. 첫 폭발에 마무리 소리."""
        import options
        e = sd.enemy
        share = (config.ULT_HITS - self.counts.get(id(e), 0)) / config.ULT_HITS
        if e.alive:
            self._deal(e, share, last=True)
        sd.pop()
        effects.add_trauma(0.35)
        if not options.reduce_flash:
            import camera
            import postfx
            postfx.pulse(*camera.to_screen(sd.x, sd.y), strength=0.5, life=0.3)
        if self.detonated == 0:
            assets.play_sound(f'ult_final_{self.weapon.weapon_id}')
        else:
            assets.play_new('ult_ki_burst', 'ult_hit')                # K2: 연쇄 폭발 (예전 묶음은 궁극기 타격)
        if self.detonated == len(self.seeds) - 1:                     # 마지막 폭발에 광역 폭발
            self._nova(sd.x, sd.y)
        self.detonated += 1


class KiSight:
    """X3 쌍권총 궁극기의 조준선: 총구에서 마우스 쪽으로 벽(또는 1600px)까지 구운 둥근 점('dots')을 늘어놓는다.
    mode 'lock' = 민트 점이 앞으로 흐르며 깜빡인다 (조준 고정), 'charge' = 굵고 흰 점 (기탄포 직전), 'off' = 그리지 않는다."""
    REACH = 1600.0

    def __init__(self, ult):
        self.ult, self.mode, self.t = ult, 'lock', 0.0
        self.length = 0.0
        self._aim()

    def _aim(self):
        w = self.ult.weapon
        mx, my = w.owner.pistol_muzzle()
        self.dx, self.dy = w.aim_from(mx, my)
        if self.mode == 'charge':                                     # H5: 기탄포 직전에는 빛줄기가 실제로 나갈 방향(수평 스냅 포함)
            _, self.dx, self.dy = lance_dir(self.dx, self.dy)
        self.x0, self.y0 = mx, my
        room = w.owner.room
        d = 0.0
        while d < self.REACH:                                         # 벽까지
            d += 12.0
            if room is not None and room.tile_at_world(mx + self.dx * d, my + self.dy * d) == '#':
                break
        self.length = d

    def update(self, dt):
        self.t += dt
        self._aim()

    def draw(self):
        if self.mode == 'off':
            return
        charge = self.mode == 'charge'
        step = 10 if charge else 18
        flow = (self.t * 900) % step                                  # 점이 앞으로 흐른다
        for i in range(int(self.length // step)):
            d = i * step + flow
            if d > self.length:
                break
            if charge:
                size, color = (2 if i % 3 else 1), (235, 255, 248)
            else:
                if (i + int(self.t * 30)) % 4 == 0:                   # 군데군데 깜빡인다
                    continue
                size, color = (1 if i % 5 == 0 else 0), self.ult.color
            effects.draw_dot(self.x0 + self.dx * d, self.y0 + self.dy * d, color, size, glow=(i % 4 == 0))


class KiSeed:
    """X3 쌍권총 궁극기: 기 탄에 맞은 적에 박힌 기운 씨앗. 맞은 수만큼(최대 4) 민트 기운 덩이(ki-seed)가 적 둘레를 돈다.
    pop()이면 사라진다 (연쇄 폭발)."""

    def __init__(self, ult, enemy):
        self.ult, self.enemy = ult, enemy
        self.count, self.t, self.popped, self.lanced = 0, 0.0, False, False
        self.x, self.y = enemy.center

    def update(self, dt):
        self.t += dt
        if self.enemy.alive:
            self.x, self.y = self.enemy.center

    def pop(self):
        self.popped = True
        if self in game_world.world[game_world.LAYER_EFFECT]:
            game_world.remove_object(self)

    def draw(self):
        n = max(1, min(4, self.count))
        for i in range(n):
            a = self.t * 5.0 + math.tau * i / n
            r = 30 + 4 * math.sin(self.t * 9 + i)
            effects.draw_loop('ki-seed', int(self.x + math.cos(a) * r) // 2 * 2, int(self.y + math.sin(a) * r * 0.7) // 2 * 2,
                              self.t + i * 0.1)


class GauntletUlt(Ultimate):
    """[K3 2026-12-09부터 되돌림 값: config.ULT_GAUNTLET_STYLE = 'meteor'. 지금 건틀릿 궁극기는 FistsUlt '천 개의 주먹']
    건틀릿 '유성 돌진' v3 (X4 2026-11-29, 사용자 "메이플스토리 하이퍼·5차 스킬을 참고하여"): 흐름은 v2 그대로, 연출 단계를
    메이플 주먹 계열 기술의 문법으로 (docs/reference/X4_gauntlet.md): 모으기 3단 박동(하이퍼 매그넘 펀치) + 기운이 주먹으로
    빨려듦(버닝 브레이커) + 셋째 박동에 발밑 균열(파이널 디스트로이어) -> 강펀치 순간 흑백 섬광·긴 정지·블러(질도섬멸·근원의 기억)
    -> 추돌마다 '연쇄 N'과 짧은 정지, 날아가는 적 뒤 궤적(끝없는 고통·하울링 피스트) -> 벽 붕괴(벽을 타고 아래에서 위로 터지는
    폭발 셋 + 세로 균열 빛 + 흑백 섬광). 철파이프와 같은 공통 마무리(FinisherCut)는 쓰지 않는다.
    v2 (2026-11-29 W-A (2026-11-29 W-A, 사용자: "차징 후 마우스 방향으로 빠르게 돌진 후 처음 만난 적에게 강력한 펀치를
    날린 후(이때 블러 효과) 그 뒤에 있는 적들과 충돌하면 연쇄 추돌과 함께 같이 뒤로 끝까지 날라간다(벽과 만날 때까지)").
    모으기(ULT_GAUNTLET_GATHER, 제자리에 떠서 주먹을 당긴다) -> 마우스 쪽 돌진(땅 위에서 아래·옆을 겨누면 수평) ->
    처음 닿은 적에게 강펀치 + 큰 마무리 연출(FinisherCut: 느려짐·블러) -> 맞은 적이 옆으로 날아가며 닿는 적마다 연쇄 추돌,
    모두 벽에 닿을 때까지 줄지 않는 속도로 날아간다(벽 충돌 피해·흔들림). 보스(끌 수 없는 적)는 날아가지 않고 큰 피해만,
    날아가던 적이 보스에 부딪히면 거기를 벽으로 친다. 적 하나가 받는 피해 합은 다른 궁극기와 같다(펀치·추돌 + 벽 = 1.0)."""

    def _start(self):
        p, w = self.weapon.owner, self.weapon
        p.ult_pose_left = 0.0
        dx, dy = self.dx, self.dy
        if p.on_ground and dy < 0.2:                                   # 땅 위: 바닥으로는 못 파고드니 수평으로
            dx, dy = float(self.side), 0.0
        self.dx, self.dy = dx, dy
        self.fly_side = (1 if dx > 0 else -1) if abs(dx) > 0.2 else self.side
        self.phase = 'gather'
        self.left = config.ULT_GAUNTLET_GATHER
        self.flying = []                                               # [적, 벽에 닿으면 받을 몫]
        self.done = set()
        self.prev = None
        self.ghost = 0.0
        self.fly_time = 0.0
        self.gather_ticks = 0                                          # X4: 지난 박동 수 (3단 충전)
        self.grounded = p.on_ground                                    # 모으는 동안은 떠 있어(motion_lock) on_ground가 꺼진다
        self.ground_cracked = False
        self.chain = 0                                                 # X4: 연쇄 수 (첫 펀치 1, 추돌마다 +1)
        self.wall_finales = 0
        self.last_wall = None                                          # 마지막으로 벽에 닿은 자리
        self.last_spot = self.fist()
        self.wall_snaps = []
        w.ult_gather = True
        p.motion_lock = max(p.motion_lock, config.ULT_GAUNTLET_GATHER)  # 모으는 동안 제자리에 뜬다
        cx, cy = p.center
        effects.spawn_bloom(cx + dx * 30, cy + dy * 30, self.color, big=True, life=config.ULT_GAUNTLET_GATHER, strength=0.8)
        assets.play_new('ult_gauntlet_gather', 'enhance_3')         # W-F (예전 묶음은 강화 3단계 소리)
        game_world.add_object(GauntletGather(self), game_world.LAYER_EFFECT)   # X4: 기운이 주먹으로 빨려든다

    def _step(self, dt):
        getattr(self, '_step_' + self.phase)(dt)

    # ----- 모으기 -----
    def _step_gather(self, dt):
        p, w = self.weapon.owner, self.weapon
        self.left -= dt
        if p.state == 'DEAD':
            self._end()
            return
        ticks = config.ULT_GAUNTLET_TICKS
        while self.gather_ticks < len(ticks) and config.ULT_GAUNTLET_GATHER - self.left >= ticks[self.gather_ticks] - 1e-9:
            self._pulse(self.gather_ticks)
            self.gather_ticks += 1
        if self.left > 0:
            return
        w.ult_gather = False
        speed = config.ULT_METEOR_SPEED
        w.rush = dict(dx=self.dx, dy=self.dy, speed=speed, ult=self)   # 이동은 Gauntlet.rush_velocity, 판정은 여기서
        self.phase = 'rush'
        self.left = config.ULT_GAUNTLET_LENGTH / speed
        p.motion_lock = 0.0
        p.start_punch('blast')
        if self.dy != 0.0:
            p.vy = 0.0
        game_world.add_object(RushTrail(w, self.color, 1.6), game_world.LAYER_EFFECT)
        assets.play_new('ult_gauntlet_rush', 'dash')
        effects.add_trauma(0.35)
        if p.on_ground:
            effects.spawn('dust-land', p.x, p.y, duration=0.3)

    def fist(self):
        cx, cy = self.weapon.owner.center
        return cx + self.dx * 34, cy + self.dy * 34

    def _pulse(self, k):
        """모으기 박동 k(0~2): 주먹 둘레 고리가 단계마다 커지고 화면이 조금씩 더 흔들린다. 셋째에 발밑이 갈라진다."""
        p = self.weapon.owner
        fx, fy = self.fist()
        effects.spawn_ring(fx, fy, self.color, radius_max=80 + 50 * k, life=0.18 + 0.04 * k)
        effects.spawn_ring(fx, fy, (255, 255, 255), radius_max=40 + 24 * k, life=0.12)
        effects.spawn_bloom(fx, fy, self.color, big=k == 2, life=0.16, strength=0.55 + 0.2 * k)
        effects.add_trauma(0.1 + 0.08 * k)
        assets.play_new(f'ult_gauntlet_pulse_{k + 1}')              # K2: 박동 셋 (W-F v5는 셋째에 차징 가득 참을 빌렸다, 예전 묶음은 조용히)
        if k == 2:
            if self.grounded:                                          # 바닥이 갈라질 때까지 모은다 (파이널 디스트로이어)
                effects.ground_slam(p.x, p.y, power=0.9, color=self.color)
                effects.spawn('dust-land', p.x, p.y, duration=0.3)
                self.ground_cracked = True

    # ----- 돌진: 처음 닿은 적에서 멈춰 친다 -----
    def _step_rush(self, dt):
        p, w = self.weapon.owner, self.weapon
        if w.rush is None or w.rush.get('ult') is not self:
            self._miss()
            return
        if self.prev is not None and math.hypot(p.x - self.prev[0], p.y - self.prev[1]) < config.ULT_METEOR_SPEED * dt * 0.3:
            self._miss()                                                # 벽에 막혔다
            return
        self.prev = (p.x, p.y)
        p.punch_left = max(p.punch_left, p.punch_total * 0.7)
        self.ghost -= dt
        if self.ghost <= 0:
            self.ghost = 0.02
            p.afterimages.append([p.x, p.y, p.face_dir, config.AFTERIMAGE_LIFE, p._body_frame()])
        cx, cy = p.center
        hx, hy = cx + self.dx * config.GAUNTLET_RUSH_REACH, cy + self.dy * config.GAUNTLET_RUSH_REACH
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            if e.alive and Pipe._within(e, hx, hy, config.GAUNTLET_RUSH_HIT * 1.6):
                self._punch(e)
                return
        self.left -= dt
        if self.left <= 0:
            self._miss()

    def _stop_player(self):
        p, w = self.weapon.owner, self.weapon
        if w.rush is not None and w.rush.get('ult') is self:
            w.rush = None
        p.vx = 0.0
        p.lunge_vx = -self.fly_side * 220 if p.on_ground else 0.0
        if not p.on_ground:
            p.vy = max(p.vy, 320.0)
        p.punch_left = p.punch_total * 0.5

    def _punch(self, e):
        """처음 만난 적: 강펀치 + 큰 마무리 연출(느려짐·블러). 끌 수 있는 적이면 날아가기 시작한다."""
        import camera
        import impact_frame
        import postfx
        p = self.weapon.owner
        self._stop_player()
        shares = config.ULT_GAUNTLET_SHARES
        self.done.add(id(e))
        snap = _enemy_snap(e)
        effects.request_hit_stop(config.ULT_GAUNTLET_PUNCH_STOP)       # X4: 강펀치 순간 길게 멈춘다
        effects.request_slow_motion(*config.ULT_GAUNTLET_PUNCH_SLOW)
        assets.play_new('ult_gauntlet_punch', 'impact_gauntlet')
        killed = self._deal(e, shares['punch'], last=True)
        ex, ey = e.center
        self.chain = 1
        self.last_spot = (ex, ey)
        impact_frame.trigger(p, e, from_x=p.x, snap=snap)              # 흑백 섬광 프레임 (질도섬멸·근원의 기억의 끊는 섬광)
        effects.spawn_blur(ex, ey, self.color, p, victims=[snap] if snap else None, centers=[(ex, ey)])   # 사용자: "이때 블러 효과"
        effects.spawn_impact(ex, ey, self.fly_side, 0, 16, self.color, big=True)   # 날아갈 쪽으로 뻗는 방사선
        effects.spawn_ring(ex, ey, (255, 255, 255), radius_max=180, life=0.2)
        effects.add_trauma(0.8)
        effects.add_kick(self.fly_side, 0, config.KICK_BIG)
        postfx.pulse(*camera.to_screen(ex, ey), strength=0.7, life=0.45)
        if not killed and e.alive:
            if getattr(e, 'pullable', True):
                self.flying.append([e, shares['wall']])
                game_world.add_object(FlyTrail(self, e), game_world.LAYER_EFFECT)
            else:
                self._deal(e, shares['wall'])                           # 보스: 날아가지 않고 큰 피해만 (상한 그대로)
        self.phase = 'fly'

    def _miss(self):
        """아무도 못 만나고 끝났다: 그 자리에서 터진다 (둘레 ULT_METEOR_RADIUS)."""
        p = self.weapon.owner
        self._stop_player()
        cx, cy = p.center
        bx, by = cx + self.dx * 60, cy + self.dy * 60
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            if e.alive and Pipe._within(e, bx, by, config.ULT_METEOR_RADIUS):
                self._deal(e, 1.0, last=True)
        effects.ground_slam(bx, p.y, power=1.4, color=self.color)
        self._wall_finale(bx, by, [])                                   # X4: 허공에서도 건틀릿의 마무리 (공통 마무리가 아니다)
        self._end()

    # ----- 날아가기: 연쇄 추돌, 벽까지 -----
    def _step_fly(self, dt):
        self.fly_time += dt
        step = config.ULT_GAUNTLET_FLY * dt * self.fly_side
        for item in list(self.flying):
            e = item[0]
            if not e.alive:
                self.flying.remove(item)
                continue
            e.hold(0.25)                                                # 날아가는 동안은 아무것도 못 한다
            moved = e.pull_step(step)
            if abs(moved) < abs(step) * 0.3 and not self._hop_ledge(e, step - moved):
                self._wall(item)
        for item in list(self.flying):                                  # 날아가던 적이 다른 적에 닿았다: 연쇄 추돌
            e = item[0]
            if item not in self.flying or not e.alive:
                continue
            box = e.rect()
            box = (box[0] - 12, box[1], box[2] + 12, box[3])
            for o in list(game_world.world[game_world.LAYER_ENEMY]):
                if not o.alive or id(o) in self.done or not _overlap(box, o.rect()):
                    continue
                self.done.add(id(o))
                self._crash(o)
                if not getattr(o, 'pullable', True) and item in self.flying:
                    self._wall(item)                                    # 보스에 부딪혔다: 거기가 벽이다
                    break
        if not self.flying:
            if self.wall_finales == 0:                                  # 벽에 닿기 전에 모두 쓰러졌다: 마지막 자리에서 마무리
                x, y = self.last_wall or self.last_spot
                self._wall_finale(x, y, self.wall_snaps)
            self._end()
            return
        self.last_spot = max((it[0].center for it in self.flying), key=lambda c: c[0] * self.fly_side)
        import camera
        lead = max(self.flying, key=lambda it: it[0].x * self.fly_side)[0]
        camera.focus = lead.center                                      # 화면이 날아가는 적 쪽으로 끌려간다 (벽에 부딪히는 것이 보이게)
        if self.fly_time >= config.ULT_GAUNTLET_FLY_TIME:               # 아주 넓은 방: 그 자리에서 멈춘다 (피해 합은 그대로)
            for item in list(self.flying):
                if item[0].alive:
                    self._deal(item[0], item[1])
            self.flying = []
            if self.wall_finales == 0:
                self._wall_finale(*self.last_spot, self.wall_snaps)
            self._end()

    @staticmethod
    def _hop_ledge(e, rest):
        """낮은 턱(한 칸 이하)에 걸렸으면 넘어 계속 날아간다. 넘었으면 True (그보다 높으면 벽이다)."""
        y0, x0 = e.y, e.x
        e.y = y0 + config.TILE + 2
        moved = e.pull_step(rest)
        if abs(moved) >= abs(rest) * 0.3:
            return True
        e.x, e.y = x0, y0
        return False

    def _crash(self, o):
        """추돌: 부딪힌 적도 피해를 받고(끌 수 있으면) 같이 날아간다."""
        shares = config.ULT_GAUNTLET_SHARES
        cx, cy = o.center
        effects.spawn_impact(cx, cy, self.fly_side, 0, 10, self.color, big=True)
        effects.spawn_ring(cx, cy, self.color, radius_max=140, life=0.2)
        effects.add_trauma(config.SHAKE_HIT * 1.6)
        effects.request_hit_stop(config.ULT_GAUNTLET_CRASH_STOP)       # X4: 추돌마다 짧게 멈춘다
        assets.play_new('ult_gauntlet_crash', 'impact_gauntlet')
        self.chain += 1
        assets.play_new(f'ult_gauntlet_combo_{min(5, self.chain)}')   # K2: 'N 연쇄' 글자와 같이 음이 오른다 (예전 묶음은 조용히)
        self._chain_text(o)
        killed = self._deal(o, shares['crash'])
        if killed or not o.alive:
            return
        if getattr(o, 'pullable', True):
            self.flying.append([o, shares['wall']])
            game_world.add_object(FlyTrail(self, o), game_world.LAYER_EFFECT)
        else:
            self._deal(o, shares['wall'])

    def _wall(self, item):
        """벽에 닿았다: 벽 충돌 피해·흔들림, 거기서 멈춘다."""
        e, share = item
        self.flying.remove(item)
        if not e.alive:
            return
        cx, cy = e.center
        wx = cx + self.fly_side * e.hb_w / 2
        effects.spawn_impact(wx, cy, -self.fly_side, 0, 12, (255, 230, 200), big=True)
        effects.spawn('haze-blast', wx, cy - 40, duration=0.4)
        effects.spawn_bloom(wx, cy, self.color, big=True, life=0.2, strength=0.9)
        effects.add_trauma(config.SHAKE_FINISHER * 1.2)
        effects.add_kick(self.fly_side, 0, config.KICK_BIG)
        assets.play_new('ult_gauntlet_wall', 'impact_pipe_heavy')
        self.last_wall = (wx, cy)
        snap = _enemy_snap(e)
        if snap:
            self.wall_snaps.append((e, snap))
        self._deal(e, share, last=True)
        if e.alive:
            e.hold(0.5)
        if not self.flying:                                             # 마지막 적이 벽에 닿았다: 벽 붕괴 마무리 (한 번)
            self._wall_finale(wx, cy, self.wall_snaps)

    def _chain_text(self, o):
        """'N 연쇄' 한 줄만: 앞선 글자는 지우고 부딪힌 적의 날아가는 쪽 앞, 머리 위에 띄운다 (피해 숫자와 겹치지 않게)."""
        for t in list(game_world.world[game_world.LAYER_EFFECT]):
            if type(t).__name__ == 'FloatText' and t.text.endswith(' 연쇄'):
                game_world.remove_object(t)
        effects.float_text(o.x + self.fly_side * 90, o.y + o.hb_h + 70, f'{self.chain} 연쇄', self.color, big=True, life=0.7)

    def _wall_finale(self, x, y, snaps):
        """건틀릿만의 마무리 '벽 붕괴': 벽을 타고 아래에서 위로 폭발 셋 + 세로 균열 빛 + 흑백 섬광 + 긴 정지.
        (파이널 디스트로이어의 크레이터, 근원의 기억의 여러 번 터지는 마무리)"""
        if self.wall_finales:
            return
        import camera
        import impact_frame
        import postfx
        self.wall_finales += 1
        p = self.weapon.owner
        effects.request_hit_stop(config.ULT_GAUNTLET_WALL_STOP)
        for e, snap in snaps:
            impact_frame.trigger(p, e, from_x=p.x, snap=snap)
        effects.add_trauma(1.0)
        postfx.pulse(*camera.to_screen(x, y), strength=1.0, life=0.5)
        assets.play_sound('ult_final_gauntlet')
        assets.play_new('ult_gauntlet_collapse')                      # K2: 벽을 타고 아래에서 위로 터짐 (예전 묶음은 마무리 소리만)
        game_world.add_object(WallBreak(self, x, y, self.fly_side), game_world.LAYER_EFFECT)

    def _end(self):
        import camera
        self.weapon.ult_gather = False
        camera.focus = None
        super()._end()


class GauntletGather:
    """건틀릿 궁극기 모으기 (X4): 둘레의 기운(구운 점 시트)이 주먹으로 빨려든다. 박동마다 더 빨라진다. 모으기가 끝나면 사라진다."""
    COUNT = 14

    def __init__(self, ult):
        self.ult = ult
        self.t = 0.0
        self.seed = random.uniform(0, math.tau)

    def update(self, dt):
        self.t += dt
        if getattr(self.ult, 'phase', 'gather') != 'gather' or self.t > config.ULT_GAUNTLET_GATHER + 0.1:
            game_world.remove_object(self)

    def draw(self):
        fx, fy = self.ult.fist()
        speed = 1.6 + 0.9 * self.ult.gather_ticks
        for i in range(self.COUNT):
            ang = self.seed + i * math.tau / self.COUNT
            prog = (self.t * speed + i / self.COUNT * 0.9) % 1.0
            r = 190 * (1.0 - prog) ** 1.3
            effects.draw_dot(fx + math.cos(ang) * r, fy + math.sin(ang) * r * 0.8,
                             self.ult.color if i % 3 else (255, 240, 220), size=2 if i % 4 == 0 else 1, alpha=0.4 + 0.6 * prog)


class FlyTrail:
    """건틀릿 궁극기에서 날아가는 적 뒤에 남는 궤적 (X4): 날기 시작한 자리에서 지금 자리까지 대시 궤적과 같은 빛줄기.
    멈추면(벽·쓰러짐) 가늘어지며 사라진다."""
    FADE = 0.3

    def __init__(self, ult, enemy):
        self.ult, self.enemy = ult, enemy
        self.start = enemy.center
        self.end = enemy.center
        self.fade = 0.0
        self.streak = DashStreak((0, 0, 0, 0), life=0.5, width=26, color=ult.color)

    def update(self, dt):
        if any(it[0] is self.enemy for it in self.ult.flying):
            self.end = self.enemy.center
        else:
            self.fade += dt
            if self.fade >= self.FADE:
                game_world.remove_object(self)

    def draw(self):
        (x0, y0), (x1, _) = self.start, self.end
        self.streak.path = (x0, y0, x1, y0)
        self.streak.t = 0.08 + 0.42 * self.fade / self.FADE
        self.streak.draw()


class WallBreak:
    """건틀릿 궁극기 마무리 '벽 붕괴' (X4): 벽을 따라 세로 균열 빛이 번쩍이고, 아래에서 위로 폭발 셋이 차례로 터진다.
    그림은 구운 시트(haze-blast, ult-nova-gauntlet, 방사선)와 있는 세로 빛줄기(ScreenLine)만 쓴다 (실행 중 사각형 그림 없음)."""

    def __init__(self, ult, x, y, side):
        self.ult, self.x, self.y, self.side = ult, x, y, side
        floor = ult.floor_y
        self.bursts = [(x, max(floor + 30, y - 70)), (x, y + 40), (x, y + 150)]   # 아래에서 위로
        self.t = 0.0
        self.done = 0
        game_world.add_object(effects.ScreenLine(x, y, ult.color, life=0.4, vertical=True, width=20), game_world.LAYER_EFFECT)
        effects.ground_slam(x - side * 40, floor, power=1.5, color=ult.color)
        ult._nova(x, y, duration=0.6)

    def update(self, dt):
        self.t += dt
        gap = config.ULT_GAUNTLET_WALL_GAP
        while self.done < len(self.bursts) and self.t >= self.done * gap:
            bx, by = self.bursts[self.done]
            effects.spawn('haze-blast', bx, by - 40, duration=0.4)
            effects.spawn_impact(bx, by, -self.side, 0.3 * (self.done - 1), 12, self.ult.color, big=True)
            effects.spawn_bloom(bx, by, self.ult.color, big=True, life=0.2, strength=0.9)
            effects.add_trauma(0.25)
            self.done += 1
        if self.t >= gap * len(self.bursts) + 0.3:
            game_world.remove_object(self)

    def draw(self):
        pass


class FistsUlt(Ultimate):
    """건틀릿 '천 개의 주먹' (K3, 2026-12-09 사용자 "파이프, 건틀릿 지금 대쉬 처형이랑 비슷한 느낌이거나 너무 단조로움. 메이플 스토리
    하이퍼나 5차 스킬보고 반영해서 제작하자", 지휘 안 '천 개의 주먹'. 참고 docs/reference/K3_ults.md). 예전 '유성 돌진'(GauntletUlt)은
    config.ULT_GAUNTLET_STYLE = 'meteor'.
    이동하지 않는다: 시전한 자리(공중이면 그 높이)에 끝까지 떠 있다. 시전 중 무적.
      1. 모으기: 짧은 정지(ULT_CAST_STOP) + 어둠 -> 한 번의 큰 박동, 기운이 주먹으로 빨려든다 (ULT_FISTS_GATHER)
      2. 난타: ULT_FISTS_VOLLEYS번, 간격이 ULT_FISTS_GAPS 처음 -> 끝으로 점점 촘촘해진다. 한 번마다 화면 안(ULT_FISTS_REACH)의
         적마다 헤이즈 주먹 ULT_FISTS_PER_VOLLEY개가 서로 다른 방향에서 날아와(ULT_FISTS_FLIGHT) 꽂힌다(밀리지 않고 제자리에서 들썩인다). 주인공은 제자리에서
         주먹을 내지르는 자세 + 팔 잔상. 'N 연타'(HitCounter)가 실제 꽂힌 수만큼 치솟는다. 피해는 ULT_FISTS_SHARES['barrage']를 나눠.
      3. 정적(ULT_FISTS_HUSH: 거대한 주먹이 화면 위에서 내려와 머문다, ULT_FISTS_HOVER) -> 내리꽂힌다(ULT_FISTS_FALL). 거대한 주먹(화면 폭 1/4 넘게)이 적이 몰린 곳(보스 우선, 없으면 조준한 쪽 바닥)에 떨어진다
         -> 정지 + 흑백 섬광 + 큰 흔들림 -> 바닥을 따라 충격파가 좌우로 방 끝(벽)까지, 맞은 적은 튕겨 오른다. 바닥 균열이 잠깐 남는다.
         난타를 맞은 적은 충격파가 그 자리를 지날 때 마무리 몫(ULT_FISTS_SHARES['finale'])을 받는다(벽 너머·발판 위여도. 11/19 궁극기 규칙).
    벽: 주먹은 하늘·사방에서 오므로 벽 너머의 적도 두들긴다(11/19 '궁극기는 벽 너머도 맞는다', 사슬 감옥과 같다). 충격파 그림은 벽(보스방
    임시 벽 포함)에서 멈춘다."""

    def _cast_fx(self, p):
        self.anchor = (p.x, p.y)                                        # 누른 순간의 자리에 못박는다 (공중이면 그 높이)
        self._cast_stop(p)

    def fist(self):
        """모으기 기운이 빨려드는 자리 (GauntletGather가 쓴다): 앞으로 내민 주먹."""
        cx, cy = self.weapon.owner.center
        return cx + self.side * 34, cy + 6

    def _start(self):
        p = self.weapon.owner
        self.anchor = getattr(self, 'anchor', None) or (p.x, p.y)
        self.phase = 'gather'
        self.phase_t = 0.0
        self.gather_ticks = 2                                          # GauntletGather의 빨려드는 속도 (한 번의 큰 박동)
        self.volleys = config.ULT_FISTS_VOLLEYS
        self.plan = self._plan()                                        # 난타 시각 (난타 시작에서, 초)
        self.volley_i = 0
        self.volley_times = []
        self.fists = []                                                 # 날아가는 주먹 [출발 시각, 출발 x, y, 적, 변형, 맞는 자리 dx, dy]
        self.pops = []                                                  # 꽂힌 자리 [시각, x, y, 변형]
        self.fist_n = {}                                                # K4-fix: 적마다 몇 번째 주먹인가 (맞는 자리·크기를 돌린다)
        self.hits = 0
        self.hits_on = {}
        self.barraged = {}                                              # {적 id: 적} 한 번이라도 맞은 적 (마무리 몫을 받는다)
        self.counter = None
        self.slam_at = None
        self.waves = []                                                 # 충격파 [쪽, 끝 거리]
        self.wave_done = set()
        self.arms_t = 0.0
        p.ult_pose_left = config.ULT_POSE_TIME                         # 모으는 자세
        p.face_dir = self.side
        fx, fy = self.fist()
        effects.spawn_ring(fx, fy, self.color, radius_max=200, life=0.26)
        effects.spawn_ring(fx, fy, (255, 255, 255), radius_max=90, life=0.14)
        effects.spawn_bloom(fx, fy, self.color, big=True, life=config.ULT_FISTS_GATHER, strength=0.8)
        assets.play_new('ult_gauntlet_gather', 'enhance_3')
        game_world.add_object(GauntletGather(self), game_world.LAYER_EFFECT)

    @staticmethod
    def _plan():
        """난타 시각: 간격이 처음 값에서 끝 값으로 매끄럽게 줄어든다 (뒤로 갈수록 박자가 촘촘해지는 것이 핵심)."""
        n = config.ULT_FISTS_VOLLEYS
        g0, g1 = config.ULT_FISTS_GAPS
        times, t = [], 0.0
        for i in range(n):
            times.append(t)
            k = i / max(1, n - 2)
            t += g0 + (g1 - g0) * (1.0 - (1.0 - min(1.0, k)) ** 2)
        return times

    def _go(self, phase):
        self.phase, self.phase_t = phase, 0.0

    def _step(self, dt):
        p = self.weapon.owner
        if p.state == 'DEAD':
            self._end()
            return
        p.x, p.y = self.anchor                                          # 시전한 자리에 묶여 있다 (공중이면 떠 있다)
        p.vx = p.vy = 0.0
        p.motion_lock = max(p.motion_lock, dt * 2)
        p.invuln_left = max(p.invuln_left, 0.2)
        p.steady_left = max(p.steady_left, 0.2)
        self.phase_t += dt
        getattr(self, '_step_' + self.phase)(dt)

    # ----- 1 모으기 -----
    def _step_gather(self, dt):
        if self.phase_t >= config.ULT_FISTS_GATHER:
            p = self.weapon.owner
            p.ult_pose_left = 0.0
            self.counter = HitCounter(self)
            game_world.add_object(self.counter, game_world.LAYER_EFFECT)
            self._go('barrage')

    # ----- 2 난타 -----
    def _targets_now(self):
        p = self.weapon.owner
        cx, cy = p.center
        rx, ry = config.ULT_FISTS_REACH
        found = []
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            if not e.alive:
                continue
            ex, ey = e.center
            if abs(ex - cx) <= rx and abs(ey - cy) <= ry:
                found.append((math.hypot(ex - cx, ey - cy), id(e), e))
        return [e for _, _, e in sorted(found)][:config.ULT_FISTS_TARGETS]

    def _step_barrage(self, dt):
        while self.volley_i < self.volleys and self.phase_t >= self.plan[self.volley_i]:
            self._volley(self.volley_i)
            self.volley_i += 1
        self._land_fists()
        self._hold_all()
        if self.volley_i >= self.volleys and not self.fists:
            self.counter.finish()
            self._go('hush')

    def _volley(self, i):
        p = self.weapon.owner
        self.volley_times.append(self.time)
        gap = (self.plan[i + 1] - self.plan[i]) if i + 1 < len(self.plan) else config.ULT_FISTS_GAPS[1]
        p.punch_kind = 'blast'                                          # 제자리에서 빠르게 내지르는 자세 (주먹 그림 2 -> 3 -> 4)
        p.punch_total = p.punch_left = max(0.06, gap * 1.6)
        p.swing_left = 0.0
        p.face_dir = self.side
        golden = 137.508
        per = config.ULT_FISTS_PER_VOLLEY
        for k, e in enumerate(self._targets_now()):
            for j in range(per):                                        # 한 번에 적마다 여러 방향에서 (조금씩 엇갈려 꽂힌다)
                ang = (i * golden + k * 71.0 + j * 240.0 / per) % 240.0 - 30.0   # 오른쪽 아래 30도 ~ 위 ~ 왼쪽 아래 30도 (발밑에서는 오지 않는다)
                a = math.radians(ang)
                ex, ey = e.center
                sx, sy = ex + math.cos(a) * config.ULT_FISTS_FROM, ey + math.sin(a) * config.ULT_FISTS_FROM
                travel = (ang + 180.0) % 360.0                          # 나아가는 방향
                n = self.fist_n.get(id(e), 0)
                self.fist_n[id(e)] = n + 1
                ox, oy = self.FIST_SLOTS[(n * 3) % len(self.FIST_SLOTS)]   # K4-fix: 잇단 주먹은 몸의 서로 먼 자리에 꽂힌다
                v = (8 if n % 3 == 1 else 0) + int(round(travel / 45.0)) % 8   # 세 번에 한 번 작은 주먹 (크기가 섞인다)
                self.fists.append([self.time + j * config.ULT_FISTS_STAGGER, sx, sy, e, v, ox, oy])
        fx, fy = self.fist()                                            # K4: 주인공 주먹 앞에서 터지는 압력 (팔 줄기 대신)
        lv = 2 if i % 4 == 3 else 1
        game_world.add_object(effects.TintFx('k4-punch', fx, fy, self.color,
                                             variant=lv * PUNCH_DIRS + effects.dir_variant(self.side, 0.0, PUNCH_DIRS)),
                              game_world.LAYER_EFFECT)
        assets.play_new(('punch_1', 'punch_2', 'punch_3')[i % 3])    # 변주가 있는 짧은 주먹 소리 (v2·v3 중 무작위)
        if i % 4 == 3:
            assets.play_new('ult_gauntlet_crash', 'impact_gauntlet')    # 네 번에 한 번 묵직한 겹

    def _land_fists(self):
        share = config.ULT_FISTS_SHARES['barrage'] / (self.volleys * config.ULT_FISTS_PER_VOLLEY)
        for f in list(self.fists):
            born, sx, sy, e, v, ox, oy = f
            if self.time - born < config.ULT_FISTS_FLIGHT:
                continue
            self.fists.remove(f)
            if not e.alive:
                continue
            ex, ey = e.center
            self._deal(e, share, knock=0.0, merge=True, quiet=True)
            self.hits += 1
            self.hits_on[id(e)] = self.hits_on.get(id(e), 0) + 1
            self.barraged[id(e)] = e
            if self.counter is not None:
                self.counter.set(self.hits)
            self.pops.append([self.time, ex + ox, ey + oy, v])
            if e.alive:
                e.stagger_guard = 0.0                                   # 궁극기에는 묶인다 (연타 경직 저항 무시)
                e.hold(0.35)
                if getattr(e, 'pullable', True) and getattr(e, 'on_ground', False):
                    e.vy = max(getattr(e, 'vy', 0.0), config.ULT_FISTS_HOP)   # 맞을 때마다 들썩인다
                # K4-fix: 세 번에 한 번만 희게 (take_damage가 맞을 때마다 켜는 흰 번쩍임을 난타에서는 거른다: 늘 흰 덩어리면 주먹 모양이 묻힌다)
                e.flash = config.ENEMY_HIT_FLASH if self.hits_on[id(e)] % 3 == 1 else 0.0
            effects.add_trauma(0.035)
        self.pops = [q for q in self.pops if self.time - q[0] < self.POP_LIFE]

    def _hold_all(self):
        for e in self.barraged.values():
            if e.alive:
                e.hold(0.3)

    # ----- 3 정적 -> 거대한 주먹 -> 충격파 -----
    def _step_hush(self, dt):
        self._hold_all()
        if self.slam_at is None:                                       # 정적이 시작되면 자리를 정하고, 거대한 주먹이 화면 위에서 내려온다
            self.slam_at = self._slam_spot()
            p = self.weapon.owner
            p.ult_pose_left = config.ULT_POSE_TIME - config.ULT_POSE_GATHER - 1e-3   # 해방 자세: 하늘을 가리킨다
            assets.play_new('ult_gauntlet_rush', 'dash')
        self.pops = [q for q in self.pops if self.time - q[0] < self.POP_LIFE]
        if self.phase_t >= config.ULT_FISTS_HUSH:
            self._go('fall')

    def _slam_spot(self):
        """거대한 주먹이 떨어질 자리 (x, 바닥 y): 보스 > 적이 가장 몰린 곳 > 조준한 쪽 바닥."""
        p = self.weapon.owner
        alive = [e for e in self.barraged.values() if e.alive] or self._targets_now()
        boss = [e for e in alive if not getattr(e, 'pullable', True)]
        if boss:
            e = min(boss, key=lambda b: abs(b.x - p.x))
            return e.x, self._floor_at(e.x, e.y)
        if alive:
            r = config.ULT_FISTS_CLUSTER

            def crowd(e):
                return sum(1 for o in alive if abs(o.x - e.x) <= r and abs(o.y - e.y) <= r)
            best = max(alive, key=lambda e: (crowd(e), -abs(e.x - p.x)))
            near = [o for o in alive if abs(o.x - best.x) <= r and abs(o.y - best.y) <= r]
            x = sum(o.x for o in near) / len(near)
            return x, self._floor_at(x, best.y)
        x = p.x + self.side * config.ULT_FISTS_EMPTY
        return x, self._floor_at(x, p.y)

    def _floor_at(self, x, y):
        room = self.weapon.owner.room
        if room is None:
            return y
        import room as room_mod
        col, row = room.col_of(x), room.row_of(y + 1)
        for r in range(row, row + 30):
            if room.tile_at(col, r) in (room_mod.SOLID, room_mod.ONEWAY):
                return room.tile_top(r)
        return y

    def giant_y(self):
        """떨어지는 거대한 주먹 끝(주먹 마디)의 높이."""
        hi, lo = config.ULT_FISTS_HOVER
        if self.phase == 'hush':                                         # 천천히 내려와 머문다 (예고: 어디에 떨어질지 보인다)
            k = min(1.0, self.phase_t / config.ULT_FISTS_HUSH)
            return self.slam_at[1] + hi + (lo - hi) * (1.0 - (1.0 - k) ** 3)
        k = min(1.0, self.phase_t / config.ULT_FISTS_FALL)
        return self.slam_at[1] + lo * (1.0 - k * k)                      # 내리꽂힌다 (점점 빠르게)

    def _step_fall(self, dt):
        self._hold_all()
        if self.phase_t >= config.ULT_FISTS_FALL:
            self._impact()

    def _impact(self):
        import camera
        import impact_frame
        import postfx
        p = self.weapon.owner
        x, y = self.slam_at
        effects.request_hit_stop(config.ULT_FISTS_SLAM_STOP)
        for e in [o for o in self.barraged.values() if o.alive][:impact_frame.MAX_VICTIMS]:
            impact_frame.trigger(p, e, from_x=x, slash=False)            # K4: 흰 가로 베기 선 없이 (위에서 떨어지는 일격)
        self._victim_blur(x, y + 80, list(self.barraged.values()))
        effects.add_trauma(1.0)
        effects.add_kick(0, -1, config.KICK_BIG * 2)
        postfx.pulse(*camera.to_screen(x, y + 60), strength=1.0, life=0.55)
        self._nova(x, y + 60, duration=0.55)
        effects.spawn('k3-giant-impact', x, y, duration=0.6)
        _finale_blur(x, y + 60, self.color, (0.0, 1.0))                  # K4: 떨어져 온 위쪽으로 번지는 블러 (기탄포 총구 블러와 같은 방법)
        game_world.add_object(FloorCrack(x, y, ULT_DEEP['gauntlet'], wide=True), game_world.LAYER_EFFECT)
        assets.play_sound('ult_final_gauntlet')
        assets.play_new('ult_gauntlet_collapse', 'impact_pipe_heavy')
        self.waves = [[side, self._wave_end(x, y, side)] for side in (-1, 1)]
        self._go('wave')

    def _wave_end(self, x, y, side):
        """충격파가 그 쪽으로 갈 수 있는 거리 (바닥 높이에서 벽·보스방 임시 벽에 닿으면 멈춘다)."""
        room = self.weapon.owner.room
        d, step = 0.0, 20.0
        while d < config.ULT_FISTS_WAVE_MAX:
            nx = x + side * (d + step)
            if room is not None and room.tile_at_world(nx, y + 30) == '#':
                break
            d += step
        return d

    def _step_wave(self, dt):
        x, y = self.slam_at
        front = 120.0 + config.ULT_FISTS_WAVE_SPEED * self.phase_t
        share = config.ULT_FISTS_SHARES['finale']
        for e in list(game_world.world[game_world.LAYER_ENEMY]):
            if not e.alive or id(e) in self.wave_done:
                continue
            side = 1 if e.x >= x else -1
            end = self.waves[0 if side < 0 else 1][1]
            d = abs(e.x - x)
            hit_target = id(e) in self.barraged and (d <= front or front >= end + 120)
            on_floor = abs(e.y - y) < 50 and d <= min(front, end + 40)
            if hit_target or on_floor:
                self.wave_done.add(id(e))
                self._deal(e, share, last=True)
                import combo
                combo.launch(e, config.ULT_FISTS_LAUNCH)                 # 위로 튕겨 오른다 (보스는 뜨지 않는다)
        if front >= max(w[1] for w in self.waves) + 120 and all(
                id(e) in self.wave_done or not e.alive for e in self.barraged.values()):
            self._go('done')
            self._end()

    def _step_done(self, dt):
        self._end()

    def _end(self):
        if self.counter is not None:
            self.counter.finish()
        super()._end()

    # ----- 그리기: 날아드는 주먹, 꽂힘, 거대한 주먹, 충격파 (모두 구운 시트) -----
    # K4 (12/10 사용자 "파이썬 코드로 쭈욱 이은듯한 이펙트 너무 별로"): 주인공에서 적으로 뻗던 팔 줄기(k3-fist-arms)와 화면을 가로질러
    # 옮겨 그리던 주먹(k3-fist)을 뺐다. 주먹은 맞는 자리에 놓인 시트(k4-fist) 안에서만 날아든다: 0~3장 날아듦, 4~5장 꽂힌 뒤 풀림.
    FIST_IN = 4 / 6
    # K4-fix (지휘 12/10: 주먹이 셋씩 한자리에 겹쳐 주황 덩어리가 된다): 맞는 자리를 몸 둘레의 손으로 놓은 자리로 돌리고(잇단 주먹은
    # 3칸씩 건너뛴다), 꽂힌 뒤 풀리는 장면을 짧게(POP_LIFE), 그릴 때 새 주먹부터 놓아 FIST_NEAR 안에 이미 둘이 있으면 그리지 않는다.
    # 피해·연타 수는 그대로 (그리기만 거른다).
    FIST_SLOTS = ((-24, 20), (20, 32), (30, -8), (-12, -26), (6, 6), (-34, -2), (22, -30))
    FIST_NEAR = 26
    POP_LIFE = 0.1

    def draw(self):
        if not self.started:
            return
        shown = []                                                      # [x, y, 이웃 수]

        def room_for(x, y):
            """새 주먹을 놓아도 어느 자리에도 셋이 모이지 않는가 (이웃이 없거나, 이웃 하나뿐인데 그 이웃도 혼자일 때)."""
            near = [q for q in shown if (q[0] - x) ** 2 + (q[1] - y) ** 2 < self.FIST_NEAR ** 2]
            if len(near) > 1 or any(q[2] >= 1 for q in near):
                return False
            for q in near:
                q[2] += 1
            shown.append([x, y, len(near)])
            return True

        for born, sx, sy, e, v, ox, oy in reversed(self.fists):          # 새 주먹이 먼저 자리를 잡는다
            if self.time < born:
                continue
            ex, ey = e.center
            x, y = ex + ox, ey + oy
            if not room_for(x, y):
                continue
            k = min(1.0, (self.time - born) / config.ULT_FISTS_FLIGHT)
            effects.draw_sheet_frame('k4-fist', x, y, min(self.FIST_IN - 1e-3, k * self.FIST_IN), variant=v)
        for born, x, y, v in reversed(self.pops):
            if not room_for(x, y):
                continue
            age = min(1.0, (self.time - born) / self.POP_LIFE)
            effects.draw_sheet_frame('k4-fist', x, y, min(0.999, self.FIST_IN + age * (1 - self.FIST_IN)), variant=v)   # 흰 폭발(k3-fist-hit)은 주먹 모양을 덮어 뺐다
        if self.phase in ('fall', 'hush') and self.slam_at is not None:
            gy = self.giant_y()
            span = config.ULT_FISTS_HUSH + config.ULT_FISTS_FALL      # K4: 정적 + 내리꽂힘 동안 한 번 재생 (마지막 두 장에 마디가 달아오른다)
            done = self.phase_t if self.phase == 'hush' else config.ULT_FISTS_HUSH + self.phase_t
            effects.draw_sheet_frame('k4-giant-fist', self.slam_at[0], gy, min(0.999, done / span))
        if self.phase == 'wave':
            x, y = self.slam_at
            front = 120.0 + config.ULT_FISTS_WAVE_SPEED * self.phase_t
            for side, end in self.waves:
                if front <= end + 40:
                    effects.draw_sheet_frame('k3-ground-wave', x + side * front, y, (self.time * 10.0) % 1.0, flip=side < 0)


class HitCounter:
    """K3 '천 개의 주먹'의 연타 수 'N 연타' (X4 'N 연쇄'를 잇는다: 숫자가 앞, 한 줄만). 피해 숫자 글꼴(큰 판, drama.DIGITS)에 색을 곱해
    주인공 머리 위에 그린다. 늘 때마다 톡 튀고 흰색으로 번쩍인다. 난타가 끝나면(finish) 0.9초 남았다가 깜빡이며 사라진다."""
    LIFT = 210
    AFTER = 0.9

    def __init__(self, ult):
        self.ult = ult
        self.value = 0
        self.pop = 0.0
        self.t = 0.0
        self.end = None
        p = ult.weapon.owner
        self.x, self.y = p.x, p.y + config.PLAYER_HB_H + self.LIFT

    def set(self, n):
        if n != self.value:
            self.value = n
            self.pop = 0.06

    def finish(self):
        if self.end is None:
            self.end = self.t
            self.pop = 0.12

    def update(self, dt):
        self.t += dt
        self.pop = max(0.0, self.pop - dt)
        if self.end is not None and self.t - self.end > self.AFTER:
            game_world.remove_object(self)

    def draw(self):
        if self.value <= 0:
            return
        if self.end is not None and self.t - self.end > self.AFTER * 0.7 and int(self.t * 30) % 2:
            return
        import drama
        from sdl2 import SDL_SetTextureColorMod
        img = assets.image('ui/dmg_big.png')
        cw, ch = img.w // len(drama.DIGITS), img.h
        text = str(self.value)
        label = '연타'
        lw = assets.text_width(label, big=True)
        total = (cw - 2) * len(text) + 12 + lw
        x = int(self.x) - total // 2
        y = int(self.y) + (8 if self.pop > 0 else 0)
        color = (255, 255, 255) if self.pop > 0 else self.ult.color
        SDL_SetTextureColorMod(img.texture, *color)
        try:
            for k, c in enumerate(text):
                assets.draw_clip(img, drama.DIGITS.index(c) * cw, 0, cw, ch, x + k * (cw - 2), y)
        finally:
            SDL_SetTextureColorMod(img.texture, 255, 255, 255)
        assets.draw_text(x + (cw - 2) * len(text) + 12, y + ch // 2, label, color, big=True)


class LitChain:
    """빛을 입은 사슬 하나 (Y2, 2026-11-29 사용자 "사슬 궁극기 사용시 사슬들에게도 쌍권총 궁극기처럼 광원효과를 주자. 사슬들의
    위치가 잘 안보이고 화려하지 않음"). 궁극기의 난사 갈래('spoke': born, deg, hand)와 공간을 가로지르는 큰 사슬('cross': born,
    x0, y0, x1, y1). 그릴 때 draw_chain_light로 번짐(아래) -> 쇠고리 -> 심지·끝 점(위), 날아가는 동안 끝이 지나온 자리(tail)에 꼬리 빛."""
    light = True

    def __init__(self, kind, born, deg=0.0, hand=1, ends=None):
        self.kind, self.born, self.deg, self.hand = kind, born, deg, hand
        self.ends = ends
        self.tail = []                    # 끝이 지나온 자리 (오래된 것부터, ULT_CHAIN_TAIL개까지)
        self.tail2 = []                   # 큰 사슬의 다른 끝

    def remember(self, *tips):
        for tail, tip in zip((self.tail, self.tail2), tips):
            tail.append(tip)
            del tail[:-config.ULT_CHAIN_TAIL]


class ChainUlt(Ultimate):
    """사슬 '사슬 감옥' v4 (X2, 2026-11-29). 사용자 처음 요청: "광범위하게 원형으로 난사 공격(사슬을 양손으로 해방, 첫 사슬
    방출때 블러 효과 적용) 후 마지막에 주인공 주변으로 끌어당기는 공격". 두 번째 요청: 카데나와 다른 직업의 하이퍼·5차 스킬 참고
    (docs/reference/X2_chain.md의 단계표). 네 단계:
    1 release (ULT_CHAIN_RELEASE초): 두 손에서 사슬이 풀려 몸 곁에서 반대로 돈다(모으기). 끝에 첫 방출 = 블러 + 공간 굴절.
    2 volley (ULT_HITS - 2번, ULT_CHAIN_VOLLEY_GAP 간격): 양손 번갈아 ULT_CHAIN_SPOKES갈래 원형 난사(갈래가 휘감기듯 휜다) +
      둘레를 가로지르는 큰 사슬 ULT_CHAIN_CROSS줄(적을 지나는 아무 방향). 난사마다 둘레 ULT_CHAIN_RADIUS 안의 적 모두에게 한 몫.
    3 vortex (ULT_CHAIN_VORTEX_TIME초): 사슬 고리가 바깥에서 주인공 둘레로 조여 들며 맞은 적을 양옆(ULT_CHAIN_RING)으로 끌어당긴다.
      시작에 한 몫. 양쪽 땅을 따라 사슬(ULT_CHAIN_REELS줄 + 끌려오는 적마다 한 줄)이 몸 쪽으로 감겨 들어온다 (G1).
    3.5 gather (ULT_CHAIN_GATHER초, G1 11/29 사용자 "몸쪽에 사슬 다 올 때 블러 또 한번"): 사슬이 다 감겨 몸에 닿은 순간 둘째 블러
      (끌려온 적들도 번진다) + 공간 굴절.
    4 bind: 조임 = 마지막 한 몫 + 큰 마무리(FinisherCut) + ULT_PRISON_HOLD초 묶음(LinkNet·PrisonBind).
    보스는 끌려오지 않고 맞기만 한다. 피해 합·보스 상한은 다른 궁극기와 같다(Ultimate._deal). 피해 숫자는 적마다 하나로 합쳐
    오른다(drama merge). 기술 이름은 머리 위 높이(NAME_LIFT) 띄워 이펙트와 겹치지 않게."""
    NAME_LIFT = config.ULT_CHAIN_NAME_LIFT

    def _cast_fx(self, p):
        """시전: 공통 연출 + 궁극기 내내 깔리는 어두운 보랏빛 바탕 (Y2: 쌍권총처럼 빛나는 사슬이 돋보이게)."""
        super()._cast_fx(p)
        span = (config.ULT_CHAIN_RELEASE + (config.ULT_HITS - 2) * config.ULT_CHAIN_VOLLEY_GAP + config.ULT_CHAIN_VORTEX_TIME +
                config.ULT_CHAIN_GATHER + 0.4)
        self.dim = ExecDim(color=(10, 4, 22), strength=config.ULT_CHAIN_DIM, life=span)
        game_world.add_object(self.dim, game_world.LAYER_TILES)

    def _start(self):
        self.targets = self._in_reach(config.ULT_CHAIN_RADIUS, sight=False)
        self.spokes = []                 # [뻗은 시각, 화면 각도(도), 손 (-1 왼손, +1 오른손)]
        self.crosses = []                # [그은 시각, x0, y0, x1, y1]: 둘레를 가로지르는 큰 사슬
        self.cross_chains = 0            # 그은 큰 사슬 수 (테스트)
        self.release_blur = False        # 첫 방출에 블러를 냈는가 (테스트)
        self.gather_blur = False         # 사슬이 다 감겨 몸에 닿은 순간 블러를 냈는가 (G1, 테스트)
        self.reach = {1: 0.0, -1: 0.0}   # 양쪽 땅 사슬이 처음 깔리는 거리 (벽 앞까지)
        self.gather_at = None
        self.stops = None                # 끌어당길 자리 {id: (적, 주인공 x에서 떨어진 거리)}
        self.stage = 'release'
        self.vortex_at = None
        self.end_at = None
        assets.play_new('ult_chain_unbind')                           # K2: 양손에서 빛나는 사슬이 풀려 돈다 (예전 묶음은 조용히)

    def _volleys(self):
        return config.ULT_HITS - 2

    def vortex_radius(self):
        """회오리 고리의 반지름: 둘레 끝에서 주인공 둘레까지 조여 든다."""
        if self.vortex_at is None:
            return float(config.ULT_CHAIN_RADIUS)
        k = min(1.0, (self.time - self.vortex_at) / config.ULT_CHAIN_VORTEX_TIME)
        k = 1.0 - (1.0 - k) ** 2
        return config.ULT_CHAIN_RADIUS + (config.ULT_CHAIN_REEL_BODY * 2 - config.ULT_CHAIN_RADIUS) * k   # G1: 몸에 닿을 때까지

    def reel_progress(self):
        """땅 사슬이 감긴 정도 0~1 (회오리 시작 0, 다 감겨 몸에 닿으면 1)."""
        if self.vortex_at is None:
            return 0.0
        return min(1.0, (self.time - self.vortex_at) / config.ULT_CHAIN_VORTEX_TIME)

    def reel_points(self):
        """땅을 따라 몸 쪽으로 감겨 오는 사슬들의 지금 점들 [손, 발 옆 땅, ..., 끝]. 양쪽 ULT_CHAIN_REELS줄씩 (벽 앞까지 깔렸다가
        끝이 몸으로 빨려 든다, 처음엔 빠르고 끝에서 몸에 붙는다) + 끌려오는 적마다 손에서 그 적의 발까지 한 줄 (같은 바닥일 때).
        회오리 전이면 []."""
        if self.vortex_at is None or self.stage not in ('vortex', 'gather'):
            return []
        p = self.weapon.owner
        gy = p.y + config.ULT_CHAIN_REEL_LIFT
        body = config.ULT_CHAIN_REEL_BODY
        k = self.reel_progress()
        k = 1.0 - (1.0 - k) ** 2
        hands = dict(zip((-1, 1), self._hands()))
        out = []
        for side in (1, -1):
            hx, hy = hands[side]
            for j in range(config.ULT_CHAIN_REELS):
                d0 = self.reach[side] * (1.0 - 0.22 * j)
                d = body + (d0 - body) * (1.0 - k)
                if d < body + 1:
                    d = body
                tip = p.x + side * d
                foot = p.x + side * min(d, config.ULT_CHAIN_REEL_TOUCH)    # 손에서 비스듬히 내려와 땅에 닿는다 (곧게 내려오면 다리처럼 보였다)
                pts = [(hx, hy), (foot, gy)]
                n = max(1, int((d - body) / 40))                         # 땅을 따라 고리가 놓일 자리
                for i in range(1, n + 1):
                    pts.append((foot + (tip - foot) * i / n, gy))
                if len(pts) == 2:
                    pts.append((tip + side * 2, gy))
                out.append(pts)
        for e, _off in (self.stops or {}).values():                      # 끌려오는 적: 손 -> 땅 -> 그 적의 발
            if e.alive and abs(e.y - p.y) < 24:
                side = 1 if e.x >= p.x else -1
                hx, hy = hands[side]
                foot = p.x + side * min(abs(e.x - p.x), config.ULT_CHAIN_REEL_TOUCH)
                out.append([(hx, hy), (foot, gy), ((foot + e.x) / 2, gy), (e.x, gy)])
        return out

    def _ground_reach(self, side):
        """땅 사슬이 처음 깔리는 거리: 둘레 끝, 벽이 있으면 그 앞까지."""
        p = self.weapon.owner
        room = getattr(p, 'room', None)
        y = p.y + 24
        far = config.ULT_CHAIN_RADIUS * 0.75
        if room is None or not hasattr(room, 'line_blocked'):
            return far
        d = 60.0
        while d < far and not room.line_blocked(p.x, y, p.x + side * (d + 30), y):
            d += 30
        return max(config.ULT_CHAIN_REEL_BODY * 4, d)

    def _step(self, dt):
        self.spokes = [s for s in self.spokes if self.time - s.born < config.ULT_CHAIN_SPOKE_LIFE]
        self.crosses = [c for c in self.crosses if self.time - c.born < 0.3]
        for sp in self.spokes:                                        # 꼬리 빛: 끝이 지나온 자리
            pts = self.spoke_points(sp)
            if pts:
                sp.remember(pts[-1])
        for c in self.crosses:
            a, b = self.cross_points(c)
            c.remember(a, b)
        first = config.ULT_CHAIN_RELEASE
        while self.hits_done < self._volleys() and self.time >= first + self.hits_done * config.ULT_CHAIN_VOLLEY_GAP:
            self.stage = 'volley'
            self._volley()
        after = first + self._volleys() * config.ULT_CHAIN_VOLLEY_GAP
        if self.hits_done == self._volleys() and self.time >= after:
            self.stage = 'vortex'
            self.vortex_at = after
            self._catch()
        if self.stage == 'vortex':
            end = self.vortex_at + config.ULT_CHAIN_VORTEX_TIME
            self._pull(min(1.0, dt / max(1e-6, end - (self.time - dt))))
            if self.time >= end:
                self.stage = 'gather'
                self._gather()
        if self.stage == 'gather' and self.time >= self.gather_at + config.ULT_CHAIN_GATHER:
            self.stage = 'bind'
            self._final()
        if self.end_at is not None and self.time >= self.end_at:
            self._end()

    def _deal(self, e, share, last=False):
        import drama
        with drama.hit_style(merge=True):                             # 숫자는 적마다 하나로 합쳐 오른다 (세로로 쌓이지 않게)
            return super()._deal(e, share, last)

    def _volley(self):
        """원형 난사 한 번: 양손 번갈아 갈래를 뻗고, 둘레를 가로지르는 큰 사슬을 긋고, 둘레의 적 모두에게 피해 한 몫."""
        p = self.weapon.owner
        cx, cy = p.center
        n = config.ULT_CHAIN_SPOKES
        turn = self.hits_done * (360.0 / n) / 2 + random.uniform(-5, 5)
        for k in range(n):
            self.spokes.append(LitChain('spoke', self.time, turn + k * 360.0 / n, -1 if k % 2 else 1))
        alive = [e for e in self.targets if e.alive]
        for i in range(config.ULT_CHAIN_CROSS):                       # 큰 사슬: 적(없으면 둘레 아무 곳)을 지나 둘레 끝에서 끝까지
            if alive:
                tx, ty = alive[(self.hits_done * config.ULT_CHAIN_CROSS + i) % len(alive)].center
            else:
                r = math.radians(random.uniform(0, 360))
                tx, ty = cx + math.cos(r) * 200, cy + math.sin(r) * 120
            r = math.radians(random.uniform(-35, 35) + (90 if i % 2 else 0))
            ux, uy = math.cos(r), math.sin(r)
            half = config.ULT_CHAIN_RADIUS * 0.9
            self.crosses.append(LitChain('cross', self.time, ends=(tx - ux * half, ty - uy * half, tx + ux * half, ty + uy * half)))
            self.cross_chains += 1
        if self.hits_done == 0:                                       # 첫 방출: 블러 + 공간 굴절 (주인공과 맞은 적 자리마다 번진다)
            self.release_blur = True
            effects.spawn_blur(cx, cy, self.color, p, centers=[e.center for e in alive[:6]])
            import options
            if not options.reduce_flash:
                import camera
                import postfx
                postfx.pulse(*camera.to_screen(cx, cy), strength=0.8, life=0.45)
            self._nova(cx, cy, duration=0.35)
            effects.add_trauma(0.5)
        for e in alive:
            e.hold(0.35)
            self._deal(e, 1.0 / config.ULT_HITS)
        assets.play_new('ult_chain_release' if self.hits_done == 0 else 'ult_chain_volley', 'ult_hit')   # W-F: 첫 방출·난사
        effects.add_trauma(0.25)
        self.hits_done += 1

    def _catch(self):
        """회오리 시작: 고리가 둘레의 적을 낚아챈다 (한 몫). 끌어당길 자리를 정한다."""
        p = self.weapon.owner
        alive = [e for e in self.targets if e.alive]
        for e in alive:
            e.hold(0.4)
            self._deal(e, 1.0 / config.ULT_HITS)
        self.hits_done += 1
        self.stops = {}
        self.reach = {side: self._ground_reach(side) for side in (1, -1)}
        first, more = config.ULT_CHAIN_RING
        pull = [e for e in alive if e.alive and getattr(e, 'pullable', True)]
        for side in (1, -1):
            group = sorted([e for e in pull if (e.x >= p.x) == (side > 0)], key=lambda e: abs(e.x - p.x))
            for i, e in enumerate(group):
                self.stops[id(e)] = (e, side * (first + more * i))
        assets.play_new('ult_chain_pull', 'chain_clash')
        effects.spawn_ring(*p.center, self.color, radius_max=config.ULT_CHAIN_RADIUS, life=0.3)
        effects.add_trauma(0.4)

    def _pull(self, f):
        """맞은 적을 주인공 양옆으로 끌어당긴다 (f = 남은 거리 중 이번 프레임에 움직일 몫). 끌려오는 적 뒤에 궤적."""
        p = self.weapon.owner
        for e, off in self.stops.values():
            if e.alive:
                x0, y0 = e.center
                e.pull_step((p.x + off - e.x) * f)
                e.hold(0.3)
                x1, y1 = e.center
                if abs(x1 - x0) > 6:
                    game_world.add_object(ChainTrail(x0, y0, x1, y1, color=self.color, width=12, life=0.14),
                                          game_world.LAYER_EFFECT)

    def _gather(self):
        """G1: 땅 사슬이 다 감겨 몸에 닿은 순간. 둘째 블러 (주인공과 끌려온 적들이 번진다) + 공간 굴절 + 사슬이 부딪는 소리."""
        p = self.weapon.owner
        cx, cy = p.center
        self.gather_at = self.time
        self.gather_blur = True
        pulled = [e for e, _off in self.stops.values() if e.alive]
        snaps = [s for s in (_enemy_snap(e) for e in pulled[:6]) if s]
        effects.spawn_blur(cx, cy, self.color, p, victims=snaps, centers=[e.center for e in pulled[:6]],
                           life=config.ULT_CHAIN_GATHER_BLUR)
        import options
        if not options.reduce_flash:
            import camera
            import postfx
            postfx.pulse(*camera.to_screen(cx, cy), strength=0.7, life=0.35)
        effects.spawn_ring(cx, cy, (255, 255, 255), radius_max=150, life=0.18)
        assets.play_new('ult_chain_gather', 'chain_clash')            # K2: 다 감긴 사슬이 몸에 닿는 둘째 블러 (예전 묶음은 사슬 부딪힘)
        effects.add_trauma(0.45)

    def _final(self):
        p = self.weapon.owner
        alive = [e for e in self.targets if e.alive]
        for e in alive:
            self._deal(e, 1.0 / config.ULT_HITS, last=True)
        held = [e for e in alive if e.alive and getattr(e, 'pullable', True)]
        for e in held:
            e.hold(config.ULT_PRISON_HOLD)
        if len(held) >= 2:
            net = LinkNet(held)
            net.life = config.ULT_PRISON_HOLD
            game_world.add_object(net, game_world.LAYER_EFFECT)
        if held:
            game_world.add_object(PrisonBind(held, self.color, config.ULT_PRISON_HOLD), game_world.LAYER_EFFECT)
        effects.add_trauma(0.6)
        self._finale(*p.center)
        self.hits_done += 1
        self.end_at = self.time + 0.2

    def _hands(self):
        p = self.weapon.owner
        cx, cy = p.center
        return (cx - 12, cy + 10), (cx + 12, cy + 10)

    def spoke_points(self, sp):
        """난사 갈래 하나의 지금 점들 (휘감기듯 휜 갈래가 뻗었다 돌아온다). 거의 들어갔으면 None."""
        cx, cy = self.weapon.owner.center
        u = (self.time - sp.born) / config.ULT_CHAIN_SPOKE_LIFE
        ext = (u / 0.4) if u < 0.4 else max(0.0, 1.0 - (u - 0.4) / 0.6)
        ext = 1.0 - (1.0 - min(1.0, ext)) ** 2
        if ext <= 0.05:
            return None
        hx, hy = cx + sp.hand * 12, cy + 10
        pts = [(hx, hy)]
        for i in range(1, 7):
            f = i / 6
            r = math.radians(sp.deg + sp.hand * 22 * f * (1.0 - ext * 0.6))
            d = config.ULT_CHAIN_RADIUS * ext * f
            pts.append((hx + math.cos(r) * d, hy + math.sin(r) * d))
        return pts

    def cross_points(self, c):
        """큰 사슬의 지금 두 끝 (가운데에서 양끝으로 0.08초에 뻗는다)."""
        x0, y0, x1, y1 = c.ends
        u = min(1.0, (self.time - c.born) / 0.08)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        return (mx + (x0 - mx) * u, my + (y0 - my) * u), (mx + (x1 - mx) * u, my + (y1 - my) * u)

    def _lit(self, pts, color, strength=1.0, hook=False, tip=True, **chain):
        """빛을 입힌 사슬 한 줄: 번짐(아래) -> 쇠고리 -> 갈고리 -> 심지·끝 점(위). F1 2-1: 화면 밖이면 그리지 않는다."""
        if not _on_screen(pts, 80):
            return
        gaps = dict(core_gap=chain.pop('core_gap', None), halo_gap=chain.pop('halo_gap', None), skip=chain.pop('skip', 0.0))
        draw_chain_light(pts, color, strength, core=False, tip=False, **gaps)
        draw_chain(pts, color, age=self.time, **chain)
        if hook:
            (ox, oy), (tx, ty) = pts[-2], pts[-1]
            draw_hook(tx, ty, tx - ox, ty - oy, color)
        draw_chain_light(pts, color, strength, halo=False, tip=tip, **gaps)

    def draw(self):
        if not self.started:                                          # 궁극기 각성 컷인 뒤에는 첫 update보다 그리기가 먼저 온다 (단계가 아직 없다)
            return
        p = self.weapon.owner
        cx, cy = p.center
        if self.stage == 'release':                                   # 양손 해방: 두 손에서 풀린 사슬이 몸 곁에서 반대로 돈다
            k = min(1.0, self.time / config.ULT_CHAIN_RELEASE)
            for hand, (hx, hy) in zip((-1, 1), self._hands()):
                pts = [(hx, hy)]
                for i in range(1, 9):
                    f = i / 8
                    a = math.radians(90 + hand * (k * 540 + f * 70))
                    r = (40 + 150 * k) * f
                    pts.append((hx + hand * math.cos(a) * r, hy + math.sin(a) * r))
                self._lit(pts, self.color, 0.6 + 0.6 * k, flow=1, link=10, light=False)
        for sp in self.spokes:                                        # 원형 난사: 빛나는 갈래 + 끝이 지나온 꼬리 빛
            pts = self.spoke_points(sp)
            if pts is None:
                continue
            draw_light_tail(sp.tail + [pts[-1]], self.color)
            self._lit(pts, self.color, config.ULT_CHAIN_SPOKE_GLOW, hook=True, flow=1, link=16, light=False, core_step=6,
                      core_gap=20, halo_gap=70, skip=config.ULT_CHAIN_LIGHT_SKIP)
        deep = ULT_DEEP['chain']
        for c in self.crosses:                                        # 공간을 가로지르는 큰 사슬: 가운데에서 양끝으로, 굵은 빛
            a, b = self.cross_points(c)
            draw_light_tail(c.tail + [a], deep)
            draw_light_tail(c.tail2 + [b], deep)
            fade = max(0.0, 1.0 - max(0.0, self.time - c.born - 0.12) / 0.18)
            self._lit([a, b], deep, 0.9 * fade + 0.2, flow=1, shake=2.0, link=12, light=False, core_step=4)
        for pts in self.reel_points():                                # G1: 땅을 따라 몸 쪽으로 감겨 오는 사슬 (끝에 갈고리)
            self._lit(pts, self.color, 0.8, hook=True, flow=-1, shake=1.0, link=12, light=False, core_step=4)
        if self.stage == 'vortex':                                    # 회오리: 빛나는 사슬 고리 세 토막이 돌며 조여 든다
            rad = self.vortex_radius()
            spin = (self.time - self.vortex_at) * 900
            for j in range(3):
                pts = []
                for i in range(9):
                    a = math.radians(spin + j * 120 + i * 11)
                    pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad * 0.55))
                self._lit(pts, self.color, 1.0, flow=-1, link=14, light=False, core_step=4)
        if self.stops is not None and self.stage in ('vortex', 'gather', 'bind'):   # 끌어당기는 중: 주인공과 적 사이 팽팽한 빛나는 사슬
            for e, _off in self.stops.values():
                if e.alive and (self.stage == 'bind' or abs(e.y - p.y) >= 24):   # 같은 바닥의 적은 땅 사슬이 대신한다
                    self._lit([(cx, cy), e.center], self.color, 0.7, tip=False, flow=-1, shake=2.5, light=False)


class PrisonBind:
    """사슬 감옥에 묶인 적: 몸을 가로지르는 사슬 두 줄이 묶인 시간 동안 남는다."""

    def __init__(self, enemies, color, life):
        self.enemies, self.color, self.life = list(enemies), color, life
        self.time = 0.0

    def update(self, dt):
        self.time += dt
        if self.time >= self.life or not any(e.alive for e in self.enemies):
            game_world.remove_object(self)

    def draw(self):
        for e in self.enemies:
            if not e.alive:
                continue
            left, bottom, right, top = e.rect()
            mid = (bottom + top) / 2
            draw_chain([(left - 10, mid + 14), (right + 10, mid - 6)], self.color, age=self.time, link=10, light=False)
            draw_chain([(left - 10, mid - 12), (right + 10, mid + 10)], self.color, age=self.time, link=10, light=False)


def _gauntlet_ult(weapon, kind, ax, ay):
    """K3: 건틀릿 궁극기는 config.ULT_GAUNTLET_STYLE을 따른다 ('fists' = 천 개의 주먹, 'meteor' = 예전 유성 돌진)."""
    cls = GauntletUlt if config.ULT_GAUNTLET_STYLE == 'meteor' else FistsUlt
    return cls(weapon, kind, ax, ay)


ULTIMATES = {'pipe': PipeUlt, 'pistol': PistolUlt, 'gauntlet': _gauntlet_ult, 'chain': ChainUlt}


WEAPONS = {'pipe': Pipe, 'pistol': Pistols, 'gauntlet': Gauntlet, 'chain': Chain}

# W1 (2026-12-10) 원형의 검: 최종 보스 N-00의 검 여섯 자루 (src/blades.py). 등록은 그 파일이 한다 (여기는 이 한 줄만)
import blades as _blades  # noqa: E402,F401
