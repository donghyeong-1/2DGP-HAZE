"""N-00 원형의 동료 실험체 (O3, 2026-12-09). 2페이즈가 시작되면 둘씩 두 무리(config.ORIGIN ally_waves)로 나타나 함께 싸운다.

사용자(2026-12-09): "추가로 특정 페이즈에서 보스와 비슷하게 생긴 애들 성별 다르게 해서 총 3 ~ 4명도 등장시켜서 같이 싸우게 하는 것도 재미있을 듯".
아래 역할·이름(번호)은 지휘 쪽 설계(임시)다.
- N-03 (ally_a, 남, 칼날 팔): 붙어서 베고, 떨어져 있으면 달려들며 벤다.
- N-05 (ally_b, 여, 떠 있는 파편): 거리를 두고 결정 조각을 곧게 던진다(한 개 / 세 개 연달아).
- N-07 (ally_c, 남, 결정 방패): 앞에서 오는 공격은 방패가 받아 크게 줄어든다(등 뒤·위에서 친다). 방패로 밀고 들어온다.
- N-08 (ally_d, 여, 결정 등불): 거리를 두고 느린 등불 조각을 던진다. 쓰러진 동료 하나를 되살린다(등불을 높이 드는 3초,
  맞으면 끊긴다, 싸움 전체에서 한 번 성공하면 끝).
쓰러지면 결정 더미로 굳는다(death 마지막 장, AllyPile). N-08이 살아 있고 아직 되살리지 않았으면 더미는 그대로 남고(되살릴 수 있다),
N-08이 쓰러지거나 되살리기를 쓰면 더미가 차례로 N-00에게 빨려 들어간다(흡수 줄기, 자기 게이지 +absorb_gain).
몸·바닥 충돌은 일반 적과 같은 Enemy(TileBody, E1 fit_body·_unstick)를 쓴다. enemy_kinds.py에는 넣지 않는다(E1 작업과 겹치지 않게).
"""
import math

import assets
import config
import effects
import game_world
import projectile
import sprites
from body import body_rect
from boss_brain import stand_spot
from enemy import MOVES, Enemy

O = config.ORIGIN
T = config.TILE
LETTERS = ('a', 'b', 'c', 'd')
NAMES = {'a': 'N-03', 'b': 'N-05', 'c': 'N-07', 'd': 'N-08'}
SPAWN_SHOW = 0.7                       # 나타나는 시간 (이동·피해 없음)
BLINK_SHOW = 0.45                      # 결정 빛으로 옮겨 와 다시 나타나는 시간 (이동·피해 없음)
MELEE = ('a', 'c')                     # 붙어서 싸우는 동료: 닿지 못하면 자리를 옮긴다
STILL_TIME = 1.0                       # 쫓는 중 사거리 밖에서 이만큼 제자리면 '닿지 못함'으로 센다 (그 뒤 ally_blink_after초면 옮긴다)
RANGED_IDLE = 2.0                      # O3-fix: 원거리 동료(N-05·N-08)가 이만큼 움직이지도 던지지도 못하면 '닿지 못함' (턱에 막힌 사선)
RANGED_DIST = (300, 380, 460)          # 원거리 동료가 옮겨 갈 주인공과의 거리 (px)
REVIVE_COLOR = (255, 170, 120)


def summon(owner, letters=LETTERS):
    """동료(letters: 'a'~'d')를 세운다 (주인공에게서 떨어진 바닥, 서로·살아 있는 동료와 겹치지 않게). 세운 목록을 돌려준다."""
    room, p = owner.room, owner.player
    out = []
    avoid = [body_rect(p)] + [body_rect(a) for a in owner.allies if a.alive]
    for i, letter in enumerate(letters):
        kind = 'origin_' + letter
        w, h = config.ENEMY_STATS[kind]['hb']
        spot = _spot(room, p, w, h, i, avoid)
        if spot is None:
            continue
        a = Ally(letter, spot[0], spot[1], room, p, owner)
        avoid.append((spot[0] - w / 2 - 40, spot[1], spot[0] + w / 2 + 40, spot[1] + h))
        game_world.add_object(a, game_world.LAYER_ENEMY)
        effects.spawn('origin-summon', spot[0], spot[1], duration=0.5)
        out.append(a)
    assets.play_new('origin_summon', 'ark_teleport')          # S5: N-00 전용 소리 (v6에 없으면 예전에 빌리던 소리)
    effects.add_trauma(0.4)
    return out


def _spot(room, p, w, h, i, avoid):
    """i번째 동료의 자리: 주인공에게서 300px 넘게 떨어진, 주인공과 같은 높이의 바닥(없으면 그 아래 바닥). 양쪽을 번갈아, 가까운 것부터.
    (처음에는 방 가운데 위에서 내려 찾아 가운데 높은 발판에 섰다: 근접 무기로 닿지 않았다. 2026-12-09 봇 측정)"""
    own = projectile.floor_below(room, p.x, p.y + 4) or T
    side = (-1, 1, -1, 1)[i % 4]
    for level in ('own', 'below'):
        for dist in (420, 560, 700, 340, 840, 980):
            for s in (side, -side):
                x = p.x + s * dist
                if not (2 * T <= x <= room.width - 2 * T):
                    continue
                ground = projectile.floor_below(room, x, p.y + 4) or T
                if level == 'own' and abs(ground - own) > 4:
                    continue
                spot = stand_spot(room, x, ground, w, h, reach=90, avoid=avoid, floor_y=ground)
                if spot is not None and abs(spot[0] - p.x) >= 300:
                    return spot
    ground = projectile.floor_below(room, room.width / 2, 2 * T + 4) or T
    return stand_spot(room, room.width / 2, ground, w, h, reach=room.width / 2, avoid=avoid)


def piles(owner):
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, AllyPile) and o.owner is owner]


def all_absorbed(owner):
    """동료가 모두 쓰러져 흡수까지 끝났는가 (되살아날 더미·날아가는 줄기가 없다)."""
    if any(a.alive for a in owner.allies):
        return False
    return not any(not pl.done for pl in piles(owner))


def lantern_alive(owner):
    return any(a.alive and a.letter == 'd' for a in owner.allies)


class Ally(Enemy):
    SPREAD = True

    def __init__(self, letter, x, y, room, player, owner, hp_ratio=1.0):
        super().__init__('origin_' + letter, x, y, room, player)
        self.letter, self.owner = letter, owner
        self.prefix = f'v6_origin_ally_{letter}'
        self.title = NAMES[letter]
        self.hp = self.max_hp * hp_ratio
        self.show_left = SPAWN_SHOW
        self.anim = 0.0
        self.channel = 0.0               # N-08 되살리기: 남은 시간 (0이면 안 함)
        self.channel_target = None
        self.revive_cool = 2.0
        self.face_dir = 1 if player.x > x else -1
        self.on_ground = True
        self.show_total = SPAWN_SHOW
        self.blocked_for = 0.0           # 근접 동료: 주인공에게 닿지 못한 채 쫓은 시간 (층이 다르거나 동료 뒤에 줄을 섰거나 멈춰 섰다)
        self.blink_cool = 0.0
        self.still_x, self.still_for = x, 0.0   # 쫓는 중에 제자리에 머문 시간 (턱 앞에서 멈춤, 같은 자리 도약 되풀이)

    # ----- 갱신 -----
    def update(self, dt):
        self.anim += dt
        if self.show_left > 0:                         # 나타나는 중: 움직이지 않고 맞지 않는다
            self.show_left -= dt
            self.flash = max(0.0, self.flash - dt)
            if self.show_left <= 0:
                self.see()
            return
        if self.letter == 'd' and self._tick_revive(dt):
            return
        if self._tick_blink(dt):                      # O3-fix: 원거리 동료도 (사선이 막혀 서 있기만 하면) 옮긴다
            return
        super().update(dt)

    # ----- 근접 동료의 자리 옮기기 (O3 2026-12-09, ai_probe: 높은 발판의 주인공에게 닿지 못해 멈추고 떨었다) -----
    def _cut_off(self, dt=0.0):
        """지금 주인공에게 붙지 못하는가: 층이 다르다(도약으로 닿지 않는 높이·한쪽 통로 발판 위), 앞 동료 뒤에 줄을 섰다,
        또는 사거리 밖에서 STILL_TIME초 넘게 제자리다(턱 앞에서 멈춤·같은 자리 도약 되풀이. 일반 적 이동은 앞이 벽이면 선다)."""
        p = self.player
        if self.state != 'CHASE' or getattr(p, 'state', '') == 'DEAD':
            self.still_x, self.still_for = self.x, 0.0
            return False
        if abs(self.x - self.still_x) > 24 or self.attacks != getattr(self, 'still_attacks', 0):
            self.still_x, self.still_for, self.still_attacks = self.x, 0.0, self.attacks
        self.still_for += dt
        if self.letter not in MELEE:                               # 원거리: 층이 너무 다르거나, 움직이지도 던지지도 못한 채 RANGED_IDLE초
            base = self.y if self.on_ground else (projectile.floor_below(self.room, self.x, self.y + 4) or T)
            return self.still_for >= RANGED_IDLE or abs(p.y - base) > self.stats['reach_dy']
        if self.still_for >= STILL_TIME and self.distance_x() > self.stats['attack_range'] + 10:
            return True
        base = self.y if self.on_ground else (projectile.floor_below(self.room, self.x, self.y + 4) or T)
        pf = p.y if getattr(p, 'on_ground', True) else (projectile.floor_below(self.room, p.x, p.y + 4) or T)
        if abs(pf - base) > self.stats['reach_dy']:
            return True                                            # 둘 다 발밑 바닥으로 센다 (뛰는 동안에도: 닿지 않는 도약을 되풀이한다)
        return self.on_ground and self._ally_ahead() is not None

    def _tick_blink(self, dt):
        """닿지 못한 채 ally_blink_after초가 지나면 주인공 층의 빈 자리(앞 동료의 반대편 먼저)로 결정 빛을 타고 옮긴다.
        True면 이번 프레임은 옮기기만 했다."""
        self.blink_cool = max(0.0, self.blink_cool - dt)
        self.blocked_for = self.blocked_for + dt if self._cut_off(dt) else 0.0
        if self.blocked_for < O['ally_blink_after'] or self.blink_cool > 0 or not self.on_ground:
            return False
        spot = self._blink_spot()
        self.blocked_for = 0.0
        if spot is None:
            self.blink_cool = 1.0
            return False
        effects.spawn('origin-vanish', self.x, self.y, flip=self.face_dir < 0, duration=0.36)
        self.x, self.y = spot
        self.vx = self.vy = 0.0
        self.on_ground = True
        self.face_dir = 1 if self.player.x >= self.x else -1
        self.show_left = self.show_total = BLINK_SHOW
        self.blink_cool = O['ally_blink_cool']
        self.still_x, self.still_for = self.x, 0.0
        self.cooldown = max(self.cooldown, 0.3)                    # 나타나자마자 베지 않는다 (읽을 틈)
        effects.spawn('origin-appear', self.x, self.y, flip=self.face_dir < 0, duration=0.4)
        assets.play_new('origin_blink', 'ark_teleport')
        return True

    def _blink_spot(self):
        import origin
        p, room = self.player, self.room
        floor = origin.floor_at(room, p.x, p.y + 4)
        if floor is None:
            return None
        avoid = [body_rect(p)] + [body_rect(o) for o in self.owner.allies if o is not self and o.alive]
        mine = 1 if self.x >= p.x else -1
        if self.letter not in MELEE:                               # 원거리: 주인공 층에서 거리를 두고, 사이에 벽이 없는 자리
            for side in (mine, -mine):
                for d in RANGED_DIST:
                    x = p.x + side * d
                    if not (T <= x <= room.width - T):
                        continue
                    spot = stand_spot(room, x, floor, self.hb_w, self.hb_h, reach=30, avoid=avoid, floor_y=floor)
                    if spot is not None and abs(spot[0] - p.x) > 200 and self._clear_shot(spot[0], spot[1]):
                        return spot
            return None
        if abs(p.y - self.y) <= self.stats['reach_dy'] and self._ally_ahead() is not None:
            sides = (-mine,)                                        # 같은 층에서 줄을 섰다: 반대편으로만 돌아 들어간다
        else:
            taken = {1 if o.x >= p.x else -1 for o in self.owner.allies if o is not self and o.alive and o.letter in MELEE
                     and abs(o.y - p.y) < 40}
            sides = (-mine, mine) if mine in taken else (mine, -mine)
        for side in sides:
            for d in (150, 210, 280):
                x = p.x + side * d
                if not (T <= x <= room.width - T):
                    continue
                spot = stand_spot(room, x, floor, self.hb_w, self.hb_h, reach=30, avoid=avoid, floor_y=floor)
                if spot is not None and (spot[0] - p.x) * side > 100:
                    return spot
        return None

    def _clear_shot(self, x, y):
        """(x, y)에 서면 주인공이 보이는가: 일반 적 시야(Enemy._has_los)와 같은 눈 높이·같은 줄 검사. 보여야 던진다."""
        ex, ey = self._eye()
        px, py = self.player.center
        return not self.room.line_blocked(x + ex - self.x, y + ey - self.y, px, py)

    def _tick_revive(self, dt):
        """N-08: 되살릴 더미가 있고 아직 되살리지 않았으면 등불을 높이 들어 revive_time초 동안 버틴다. True면 이번 프레임은 그것만."""
        o = self.owner
        self.revive_cool = max(0.0, self.revive_cool - dt)
        if self.channel > 0:
            target = self.channel_target
            if target is None or target.done or o.revive_used:
                self.channel = 0.0
                return False
            self.channel -= dt
            self.vx = 0.0
            self.face_dir = 1 if target.x >= self.x else -1
            self.vy = max(self.vy - config.GRAVITY * dt, -config.MAX_FALL_SPEED)
            self.move_with_tiles(dt)
            if self.channel <= 0:
                self.channel = 0.0
                target.revive()
                o.revive_used = True
                effects.float_text(self.x, self.y + self.hb_h + 70, '되살림', REVIVE_COLOR, big=True, life=1.0)
            return True
        if (o.revive_used or self.revive_cool > 0 or self.state not in ('CHASE', 'IDLE') or not self.on_ground):
            return False
        lying = [pl for pl in piles(o) if pl.revivable()]
        if not lying:
            return False
        self.channel = O['revive_time']
        self.channel_target = min(lying, key=lambda pl: abs(pl.x - self.x))
        self.vx = 0.0
        assets.play_new('origin_revive', 'enhance')
        effects.float_text(self.x, self.y + self.hb_h + 70, '되살리는 중', REVIVE_COLOR, life=1.0)
        return True

    def interrupt(self):
        if self.channel > 0:
            self.channel = 0.0
            self.revive_cool = O['revive_retry']
            effects.spawn('origin-block', self.x, self.y + self.hb_h * 0.8, duration=0.3)
            effects.float_text(self.x, self.y + self.hb_h + 70, '끊김', (255, 230, 140), big=True, life=0.8)

    # ----- 공격 (던지기는 결정 조각) -----
    def on_attack_start(self):
        assets.play_new('origin_ally_windup')                          # S5: 공격 예고 소리 (예전 묶음은 조용히, 일반 적의 예고 소리 자리)
        super().on_attack_start()

    def _throw_scrap(self):
        s = self.stats
        assets.play_new('origin_ally_throw', 'throw')
        px, py = self.player.center
        sx, sy = self.x + self.face_dir * 30, self.y + self.hb_h * 0.7
        a = max(-0.6, min(0.6, math.atan2(py - sy, max(1.0, (px - sx) * self.face_dir))))   # 앞쪽 ±35도 안으로 겨눈다
        game_world.add_object(Bolt(sx, sy, math.cos(a) * self.face_dir, math.sin(a), s['projectile_speed'], s['damage'],
                                   self.room, self.player,
                                   self, 2 if self.letter == 'b' else 3), game_world.LAYER_EFFECT)

    # ----- 피해 -----
    def take_damage(self, damage, from_x=None, knock=1.0):
        if not self.alive or self.show_left > 0:
            return False
        front = self.stats.get('front_mult')
        if front is not None:                                  # N-07: 앞에서 오는 공격은 방패가 받는다 (위에서는 맞는다)
            sx = from_x if from_x is not None else self.player.x
            if (sx - self.x) * self.face_dir > 0 and self.player.y - self.y < 110:
                damage *= front
                effects.spawn('origin-block', self.x + self.face_dir * 30, self.y + self.hb_h * 0.6,
                              flip=self.face_dir < 0, duration=0.3)
        if self.letter == 'd' and damage > 0:
            self.interrupt()
        if self.hp - damage > 0:
            return super().take_damage(damage, from_x, knock)
        return self._fall(damage)

    def _fall(self, damage):
        """쓰러진다: 결정 더미(AllyPile)로 굳는다. 처치 보상은 일반 적과 같다."""
        import drama
        import gauge_orbs
        gauge_orbs.note_source(self)
        self.hp = 0
        self.flash = config.ENEMY_HIT_FLASH
        drama.damage_number(self, damage, self.player)
        self.alive = False
        self.die()
        p = self.player
        p.run_kills = getattr(p, 'run_kills', 0) + 1
        got = config.SHARDS_PER_KILL.get(self.kind, 1)
        p.shards += got
        effects.spawn_absorb(*self.center, p, got, gauge_orbs=0 if getattr(p.gauge, 'orb_spawner', None) else 3)
        drama.kill_streak()
        assets.play_new('origin_ally_fall', 'hit_crystal')
        game_world.remove_object(self)
        game_world.add_object(AllyPile(self), game_world.LAYER_EFFECT)
        return True

    def hold(self, seconds):
        if self.letter == 'd':
            self.interrupt()
        super().hold(seconds)

    # ----- 그리기 -----
    def _set(self, motion):
        return f'{self.prefix}_{motion}'

    def _body_frame(self):
        if self.channel > 0:
            name = self._set('attack')
            return name, sprites.count(name)
        if self.state == 'HIT':
            name = self._set('hurt')
            return name, 1 if self.hit_left > 0.09 or sprites.count(name) < 2 else 2
        if self.state in ('ATTACK', 'OPEN'):
            name = self._set('attack')
            n = sprites.count(name)
            if self.state == 'OPEN':
                return name, n
            windup = self._windup_time()
            t = self.attack_time
            if t < windup:
                return name, max(1, min(n - 1, 1 + int(t / max(0.05, windup) * (n - 1))))
            return name, n
        if self.on_ground and self.vx != 0:
            name = self._set('move')
            return name, int(self.walk_phase) % sprites.count(name) + 1
        name = self._set('idle')
        return name, int(self.anim / 0.15) % sprites.count(name) + 1

    def draw(self):
        if self.show_left > 0:
            name, n = self._set('idle'), 1
            k = 1.0 - self.show_left / self.show_total
            sprites.draw_silhouette(name, n, int(self.x), int(self.y), self.face_dir, (255, 90, 110), 0.25 + 0.6 * k)
            if k > 0.5:
                sprites.draw(name, n, int(self.x), int(self.y), self.face_dir, alpha=(k - 0.5) * 2)
            return
        super().draw()
        if self.channel > 0 and self.channel_target is not None:
            self._draw_link()

    def _draw_link(self):
        """되살리기: 등불에서 더미까지 점 줄 + 등불 위 진행 고리 (끊어야 할 대상을 알린다)."""
        t = self.channel_target
        x0, y0 = self.x + self.face_dir * 10, self.y + self.hb_h + 40
        x1, y1 = t.x, t.y + 30
        d = math.hypot(x1 - x0, y1 - y0)
        n = max(2, int(d / 36))
        for i in range(n + 1):
            k = i / n
            lift = math.sin(k * math.pi) * 60
            effects.draw_dot(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k + lift, REVIVE_COLOR, 1, 0.75, glow=i % 3 == 0)
        done = 1.0 - self.channel / O['revive_time']
        m = 16
        for i in range(int(m * done) + 1):
            a = math.pi / 2 - i / m * math.tau
            effects.draw_dot(x0 + math.cos(a) * 26, y0 + 30 + math.sin(a) * 26, REVIVE_COLOR, 0, 0.9, glow=False)

    def _draw_hp_bar(self):
        super()._draw_hp_bar()


FADE_TIME = 0.5          # O4: N-00이 쓰러진 뒤 누워 있던 결정 더미가 흩어지는 시간


class AllyPile:
    """쓰러진 동료의 결정 더미: 쓰러지는 그림(death 7장) -> 마지막 장에 머문다 -> 흡수(줄기가 N-00에게) 또는 되살아남."""

    def __init__(self, ally):
        self.owner, self.letter = ally.owner, ally.letter
        self.x, self.y, self.face = ally.x, ally.y, ally.face_dir
        self.room, self.player = ally.room, ally.player
        self.name = f'v6_origin_ally_{ally.letter}_death'
        self.time = 0.0
        self.stage = 'fall'             # fall -> lie -> absorb -> done (또는 revived)
        self.wait = 0.0
        self.motes = []

    @property
    def done(self):
        return self.stage in ('done', 'revived')

    def revivable(self):
        return self.stage == 'lie' and self.letter != 'd'

    def holds_reward(self):
        return not self.done

    def revive(self):
        self.stage = 'revived'
        a = Ally(self.letter, self.x, self.y, self.room, self.player, self.owner, O['revive_hp'])
        a.show_left = 0.4
        self.owner.allies.append(a)
        game_world.add_object(a, game_world.LAYER_ENEMY)
        effects.spawn('origin-summon', self.x, self.y, duration=0.5)
        assets.play_new('origin_summon', 'ark_teleport')
        game_world.remove_object(self)

    def update(self, dt):
        self.time += dt
        o = self.owner
        if self.stage == 'fall':
            if self.time >= 0.7:
                self.stage, self.time = 'lie', 0.0
            return
        if self.stage == 'fade':                        # O4: N-00이 쓰러졌다 -> 흩어지며 사라진다
            if self.time >= FADE_TIME:
                self.stage = 'done'
                game_world.remove_object(self)
            return
        if self.stage == 'lie':
            if not o.alive:
                self.stage, self.time = 'fade', 0.0
                effects.spawn('death-burst', self.x, self.y + 20, duration=0.45)
                return
            free = o.revive_used or not lantern_alive(o)
            if free:
                self.wait += dt
                if self.wait >= O['absorb_delay']:
                    self.stage, self.time = 'absorb', 0.0
                    effects.spawn('origin-phase', self.x, self.y + 40, duration=0.6)
                    assets.play_new('origin_absorb_stream', 'absorb_done')
            return
        if self.stage == 'absorb':
            if self.time >= O['absorb_time']:
                self.stage = 'done'
                if o.alive:
                    o.absorb(O['absorb_gain'])
                game_world.remove_object(self)

    def _stream(self):
        """흡수 줄기: 더미에서 N-00 가슴까지 휘는 길 위로 진홍 알갱이가 흘러간다."""
        cx, cy = self.owner.body_center()
        x0, y0 = self.x, self.y + 30
        k = self.time / O['absorb_time']
        for i in range(9):
            u = k * 1.6 - i * 0.09
            if not 0.0 <= u <= 1.0:
                continue
            e = u * u * (3 - 2 * u)
            lift = math.sin(u * math.pi) * (120 + 14 * i)
            x = x0 + (cx - x0) * e + math.sin(u * 7 + i) * 10
            y = y0 + (cy - y0) * e + lift
            effects.draw_loop('origin-absorb', int(x) // 2 * 2, int(y) // 2 * 2, self.time + i * 0.05)

    def draw(self):
        n = min(sprites.count(self.name), 1 + int(self.time / 0.1)) if self.stage == 'fall' else sprites.count(self.name)
        alpha = 1.0
        if self.stage == 'absorb':
            alpha = max(0.0, 1.0 - self.time / (O['absorb_time'] * 0.6))
        elif self.stage == 'fade':
            alpha = max(0.0, 1.0 - self.time / FADE_TIME)
        if alpha > 0:
            sprites.draw(self.name, n, int(self.x), int(self.y), self.face, alpha=alpha)
        if self.stage == 'absorb':
            self._stream()


class Bolt(projectile.Scrap):
    """N-05·N-08이 던지는 결정 조각: 곧게 날아가 벽에 닿으면 깨진다. 맞으면 피해만(게이지는 피격 -5)."""
    R = 14

    def __init__(self, x, y, dx, dy, speed, damage, room, player, owner, shape):
        self.x, self.y = x, y
        self.dx, self.dy = dx, dy
        self.speed, self.damage = speed, damage
        self.room, self.player, self.owner = room, player, owner
        self.shape = shape
        self.time = 0.0

    def update(self, dt):
        self.time += dt
        self.x += self.dx * self.speed * dt
        self.y += self.dy * self.speed * dt
        box = (self.x - self.R, self.y - self.R, self.x + self.R, self.y + self.R)
        p = self.player
        if p.hit_test(box, self.owner):
            p.take_hit(self.damage, source=self.owner)
            self._pop()
            return
        if self.room.tile_at_world(self.x, self.y) == '#' or self.time > 2.5 or not (0 <= self.x <= self.room.width):
            self._pop()

    def _pop(self):
        effects.spawn('origin-chunk-impact', self.x, self.y - 10, duration=0.3)
        assets.play_new('origin_bolt_pop')                             # S5: 조각이 깨짐 (예전 묶음은 조용히)
        game_world.remove_object(self)

    def draw(self):
        sprites.draw('origin_chunk', self.shape, int(self.x) // 2 * 2, int(self.y) // 2 * 2, 1 if self.dx >= 0 else -1,
                     outline=False)


assert all(m in MOVES for k in LETTERS for m, _w in config.ENEMY_STATS['origin_' + k]['moves'])
