"""N-00 원형이 방에 남기는 것들 (O3, 2026-12-09): 떨어질 자리 표시, 꽂힌 검, 결정 기둥, 던진 조각, 대검, 결정 낙하.

모두 LAYER_EFFECT에 들어가는 객체다(update/draw). 그림은 O2의 소품(origin_blade_stuck, origin_pillar_*, origin_chunk,
origin_greatblade, origin_meteor)과 O3에서 구운 이펙트(origin-*)만 쓴다. 실행 중 사각형으로 그리지 않는다.
예고 표시는 적 공격 예고색 노랑(N1: n1-mark 시트, src/warn_fx.py), 착탄·깨짐은 진홍.
"""
import math

import assets
import config
import effects
import game_world
import projectile
import room as room_module
import sprites

O = config.ORIGIN
T = config.TILE


def _owner_alive(owner):
    return owner is not None and owner.alive


class Mark:
    """떨어질·솟을 자리 표시 (바닥에 깔리는 노란 띠, 구운 반복 시트). life초 뒤 사라진다."""

    ROWS = {'blade': 0, 'pillar': 1, 'big': 2}      # N1: n1-mark 줄 = 판정 폭 (검 32px / 기둥 60px / 낙하 90px)

    def __init__(self, x, floor_y, life, big=False, kind=None):
        self.x, self.y, self.life, self.big = x, floor_y, life, big
        self.kind = kind or ('big' if big else 'pillar')
        self.time = 0.0

    def update(self, dt):
        self.time += dt
        if self.time >= self.life:
            game_world.remove_object(self)

    def draw(self):
        import warn_fx                       # N1: 판정 폭의 바닥 꺾쇠가 조여 들고 위로 옅은 빛 기둥, 마지막 0.1초 잠김
        warn_fx.draw('n1-mark', self.x, self.y, self.time, self.life, row=self.ROWS[self.kind])


class StuckBlade:
    """검 비로 땅에 꽂힌 검: 잠시 남아 발 디딜 자리를 좁힌다 (닿으면 작은 피해). 끝나면 검이 빠져 주인에게 돌아간다."""

    def __init__(self, owner, blade, x, floor_y, life):
        self.owner, self.blade = owner, blade
        self.x, self.y, self.life = x, floor_y, life
        self.time = 0.0
        self.cool = 0.0

    def rect(self):
        w, h = O['stuck_w'], O['stuck_h']
        return (self.x - w / 2, self.y, self.x + w / 2, self.y + h)

    def update(self, dt):
        self.time += dt
        self.cool = max(0.0, self.cool - dt)
        o = self.owner
        if _owner_alive(o) and self.cool <= 0 and o._player_alive() and o.player.hit_test(self.rect(), o):
            self.cool = 0.8
            o.hit_player(O['stuck_damage'], config.LOSS_DAMAGED, 'stuck')
        if self.time >= self.life or not _owner_alive(o):
            self.release()

    def release(self):
        game_world.remove_object(self)
        b = self.blade
        effects.spawn('origin-blade-hit', self.x, self.y + 40, duration=0.3)
        import n2_fx
        n2_fx.pull(self.x, self.y)                                     # N2: 뽑힐 때 파편·불티가 딸려 올라온다
        assets.play_new('z2_blade_pull')                               # Z2: 돌에서 뽑히는 소리
        if b.mode == 'stuck':
            b.x, b.y = self.x, self.y + 60
            b.angle = 90.0
            if _owner_alive(self.owner):
                b.back(0.0)
            else:
                b.mode = 'gone'

    def draw(self):
        sink = 0 if self.time > 0.06 else 10
        import n2_fx
        n2_fx.stuck_under(self)                                         # N2: 꽂힌 자리의 금·새는 빛, 검 몸의 불길 (꽂혀 있는 내내)
        sprites.draw('origin_blade_stuck', 1, int(self.x) // 2 * 2, int(self.y - sink) // 2 * 2, 1)
        n2_fx.stuck_over(self)                                          # N2: 심의 박동, 뽑히기 직전 밝아짐


class Pillar:
    """결정 기둥: 솟음(3장) -> 섬(stand초, 0이면 바로 깨짐) -> 깨짐(4장). 솟는 순간 닿으면 맞는다.
    stand가 있고 그 칸에 몸(주인공·N-00·동료)이 없으면 잠깐 벽(room.extra_solids)이 되어 길을 막는다. 검이 닿으면 깨진다."""
    RISE, BREAK = 0.12, 0.32

    def __init__(self, owner, x, floor_y, kind='low', stand=0.0, damage=None):
        self.owner, self.room = owner, owner.room
        self.col = int(x // T)
        self.x = (self.col + 0.5) * T
        self.y, self.kind, self.stand = floor_y, kind, stand
        self.damage = O['pillar_damage'] if damage is None else damage
        self.rows = 2 if kind == 'low' else 3
        self.stage, self.time = 'rise', 0.0
        self.hit = False
        self.cells = []
        effects.spawn('origin-pillar-rise', self.x, self.y, duration=0.4)
        import origin_fx
        origin_fx.impact(self.x, self.y, 'small', crack=False)          # N1: 솟는 자리 먼지·파편
        import n2_fx
        n2_fx.rise_dust(self.x, self.y)                                 # N2: 돌 파편과 위로 솟는 먼지 기둥

    @property
    def solid(self):
        return bool(self.cells)

    def rect(self):
        return (self.x - T / 2, self.y, self.x + T / 2, self.y + self.rows * T)

    def _bodies(self):
        o = self.owner
        out = [o.player.rect(), o.rect()]
        for e in game_world.world[game_world.LAYER_ENEMY]:
            if getattr(e, 'alive', False) and hasattr(e, 'rect'):
                out.append(e.rect())
        return out

    def _claim(self):
        r = self.rect()
        if any(projectile.overlap(r, b) for b in self._bodies()):
            return                                              # 몸이 있는 칸은 벽으로 만들지 않는다 (가두지 않는다)
        room = self.room
        top_row = room.row_of(self.y + 1)
        for k in range(self.rows):
            cell = (self.col, top_row - k)
            if room.tile_at(*cell) != '#':
                room.extra_solids[cell] = 'origin'
                self.cells.append(cell)
        if self in self.owner.pillars:
            return
        self.owner.pillars.append(self)

    def _free(self):
        for cell in self.cells:
            if self.room.extra_solids.get(cell) == 'origin':
                del self.room.extra_solids[cell]
        self.cells = []
        if self in self.owner.pillars:
            self.owner.pillars.remove(self)

    def shatter(self):
        if self.stage == 'break':
            return
        self._free()
        self.stage, self.time = 'break', 0.0
        effects.spawn('origin-pillar-break', self.x, self.y + self.rows * T * 0.5, duration=0.42)
        assets.play_new('origin_pillar_break', 'hit_crystal')       # S5: N-00 전용 소리 (v6에 없으면 예전에 빌리던 소리)

    def update(self, dt):
        self.time += dt
        o = self.owner
        if self.stage == 'rise':
            if not self.hit and _owner_alive(o) and o._player_alive() and o.player.hit_test(self.rect(), o):
                self.hit = True
                o.hit_player(self.damage, config.LOSS_DAMAGED, 'pillar')
            if self.time >= self.RISE:
                self.stage, self.time = 'stand', 0.0
                if self.stand > 0:
                    self._claim()
        elif self.stage == 'stand':
            if self.time >= max(0.12, self.stand) or not _owner_alive(o):
                self.shatter()
        elif self.time >= self.BREAK:
            self._free()
            game_world.remove_object(self)

    def draw(self):
        base = f'origin_pillar_{self.kind}'
        if self.stage == 'rise':
            name, n = base + '_rise', min(3, 1 + int(self.time / (self.RISE / 3)))
        elif self.stage == 'stand':
            name, n = base, 1
        else:
            name, n = base + '_break', min(4, 1 + int(self.time / (self.BREAK / 4)))
        sprites.draw(name, n, int(self.x) // 2 * 2, int(self.y) // 2 * 2, 1)


class Chunk:
    """던진 결정 조각: 포물선으로 날아 떨어질 자리(노랑 표시)에 닿으면 작은 기둥이 솟는다. 날아가는 동안 닿아도 맞는다.
    실행 중 회전 금지라 모양 세 장을 돌려 가며 그린다(구르는 것처럼)."""

    def __init__(self, owner, x, y, tx, ty, shape):
        self.owner = owner
        self.x, self.y, self.tx, self.ty = x, y, tx, ty
        self.shape = shape
        g, t = O['chunk_gravity'], O['chunk_flight']
        self.vx = (tx - x) / t
        self.vy = (ty + 24 - y + 0.5 * g * t * t) / t
        self.time = 0.0
        self.hit = False

    def update(self, dt):
        self.time += dt
        o = self.owner
        self.vy -= O['chunk_gravity'] * dt
        import n2_fx
        n2_fx.chunk_trail(self, dt)                                     # N2: 지나온 자리에 불티
        self.x += self.vx * dt
        self.y += self.vy * dt
        box = (self.x - 18, self.y - 18, self.x + 18, self.y + 18)
        if not self.hit and _owner_alive(o) and o._player_alive() and o.player.hit_test(box, o):
            self.hit = True
            o.hit_player(O['chunk_damage'], config.LOSS_DAMAGED, 'chunk')
        room = o.room
        landed = self.vy < 0 and self.y <= self.ty + 24
        blocked = room.tile_at_world(self.x, self.y) == '#'
        if landed or blocked or self.time > 3.0:
            game_world.remove_object(self)
            if not _owner_alive(o):
                return
            fy = projectile.floor_below(room, self.x, self.y + 30)
            fy = self.ty if fy is None else fy
            effects.spawn('origin-chunk-impact', self.x, fy, duration=0.4)
            import origin_fx
            origin_fx.impact(self.x, fy, 'small')                        # N1: 바닥 금·먼지·불티
            assets.play_new('origin_chunk_land', 'hit_crystal')
            game_world.add_object(Pillar(o, self.x, fy, 'low', 0.0, 0 if self.hit else O['chunk_damage']),
                                  game_world.LAYER_EFFECT)

    def draw(self):
        import warn_fx                       # N1: 떨어질 자리 (작은 기둥이 솟는 폭)
        warn_fx.draw('n1-mark', self.tx, self.ty, self.time, O['chunk_flight'], row=1)
        n = (self.shape - 1 + int(self.time / 0.09)) % 3 + 1
        import n2_fx
        n2_fx.chunk_glow(self)                                          # N2: 날아가는 조각 둘레의 진홍 빛
        sprites.draw('origin_chunk', n, int(self.x) // 2 * 2, int(self.y) // 2 * 2, 1 if self.vx >= 0 else -1)


GREAT_GHOST_LIFE = 0.22     # O4: 대검 잔상이 사라지는 데까지


class GreatBlade:
    """대검: 화면 위에서 표시된 세로 줄에 내리꽂힌다. 떨어지는 동안 칼날에 닿으면 맞는다 (가장 큰 한 방).
    꽂힌 뒤 잠시 서 있다가 깨진다."""
    LENGTH = 534

    def __init__(self, owner, x, floor=None):
        self.owner, self.room = owner, owner.room
        self.x = x
        self.floor = floor if floor is not None else (projectile.floor_below(self.room, x, self.room.height - T) or T)
        self.tip = self.floor + 1250
        self.stage, self.time = 'fall', 0.0
        self.hit = False
        self.ghosts = []                   # O4: 떨어지며 남는 진홍 잔상 [칼끝 높이, 나이]
        self.ghost_t = 0.0
        assets.play_new('origin_great_fall', 'ult_cast')
        import origin_fx
        origin_fx.great_pillar(x, self.floor, self.room.height)        # N1 궁극기: 하늘에서 바닥까지 진홍 빛 기둥

    def rect(self):
        w = O['great_w']
        return (self.x - w / 2, self.tip, self.x + w / 2, self.tip + self.LENGTH)

    def update(self, dt):
        self.time += dt
        o = self.owner
        for g in self.ghosts:
            g[1] += dt
        self.ghosts = [g for g in self.ghosts if g[1] < GREAT_GHOST_LIFE]
        if self.stage == 'fall':
            import origin
            if origin.BLADE_FX:
                self.ghost_t += dt
                if self.ghost_t >= 0.03:
                    self.ghost_t = 0.0
                    self.ghosts.append([self.tip, 0.0])
            self.tip = max(self.floor - 30, self.tip - O['great_speed'] * dt)
            if not self.hit and _owner_alive(o) and o._player_alive() and o.player.hit_test(self.rect(), o):
                self.hit = True
                o.hit_player(O['great_damage'], O['great_net'], 'greatblade')
            if self.tip <= self.floor - 30:
                self.stage, self.time = 'stuck', 0.0
                effects.spawn('origin-great-impact', self.x, self.floor, duration=0.8)
                import origin_fx
                origin_fx.impact(self.x, self.floor, 'ult')                  # N1: 큰 바닥 금(오래 남는다)·먼지 고리·멈춤
                import n2_fx
                if _owner_alive(o):
                    n2_fx.room_hit(o, 'ult', (0.0, -1.0), self.x, self.floor)   # N2: 천장 먼지·빛 흔들림·닿은 자리에서 번지는 빛·아래로 밀림
                assets.play_new('n1_great_crack')
                effects.ground_slam(self.x, self.floor, 1.2, (255, 120, 140))
                assets.play_new('origin_great_impact', 'ult_final_gauntlet')
                if not self.hit:
                    o.pd['whiff'] = o.pattern == 'greatblade' and abs(o.player.x - self.x) > 260
        elif self.stage == 'stuck':
            if self.time >= O['great_stay'] or not _owner_alive(o):
                self.stage, self.time = 'break', 0.0
                effects.spawn('origin-pillar-break', self.x, self.floor + 160, duration=0.42)
                effects.spawn('origin-blade-hit', self.x, self.floor + 320, duration=0.3)
                assets.play_new('origin_pillar_break', 'hit_crystal')
        elif self.time >= 0.25:
            game_world.remove_object(self)

    def draw(self):
        if self.stage == 'break':
            return
        import origin
        for tip, age in self.ghosts:                       # O4: 위쪽(지나온 자리)에 남는 잔상, 꽂힌 뒤 금방 사라진다
            k = age / GREAT_GHOST_LIFE
            origin.draw_fx_alpha('origin-great-ghost', int(self.x) // 2 * 2, int(tip) // 2 * 2, 0 if k < 0.5 else 1, 0,
                                 0.45 * (1.0 - k) ** 1.3)
        sprites.draw('origin_greatblade', 1, int(self.x) // 2 * 2, int(self.tip) // 2 * 2, 1)


class Meteor:
    """결정 낙하 한 개: delay초 뒤 위에서 떨어진다. 떨어진 자리에 잠깐 조각이 남는다(그림만)."""

    def __init__(self, owner, x, floor_y, delay):
        self.owner = owner
        self.x, self.floor, self.delay = x, floor_y, delay
        self.y = floor_y + 1150
        self.stage, self.time = 'wait', 0.0
        self.hit = False
        self.bits = []

    def rect(self):
        w = O['meteor_w']
        return (self.x - w / 2, self.y, self.x + w / 2, self.y + 170)

    def update(self, dt):
        self.time += dt
        o = self.owner
        if self.stage == 'wait':
            if self.time >= self.delay:
                self.stage, self.time = 'fall', 0.0
            return
        if self.stage == 'fall':
            self.y = max(self.floor, self.y - O['meteor_speed'] * dt)
            if not self.hit and _owner_alive(o) and o._player_alive() and o.player.hit_test(self.rect(), o):
                self.hit = True
                o.hit_player(O['meteor_damage'], config.LOSS_DAMAGED, 'meteor')
            if self.y <= self.floor:
                self.stage, self.time = 'rest', 0.0
                effects.spawn('origin-meteor-impact', self.x, self.floor, duration=0.6)
                import origin_fx
                origin_fx.impact(self.x, self.floor, 'mid')                  # N1: 바닥 금·먼지·불티
                assets.play_new('origin_meteor', 'impact_pipe_heavy')
                k = int(self.x) % 3
                self.bits = [(-34, (k + 0) % 3 + 1, -1), (30, (k + 1) % 3 + 1, 1), (4, (k + 2) % 3 + 1, 1)]
            return
        if self.time >= 1.2 or not _owner_alive(o):
            game_world.remove_object(self)

    def draw(self):
        if self.stage == 'fall':
            import n2_fx
            n2_fx.meteor_tail(self.x, self.y + 110, self.time)             # N2: 떨어지는 결정 위(지나온 쪽)로 진홍 불꼬리, 밑동은 결정에 가린다
            sprites.draw('origin_meteor', 1, int(self.x) // 2 * 2, int(self.y) // 2 * 2, 1)
        elif self.stage == 'rest':
            a = max(0.0, 1.0 - max(0.0, self.time - 0.8) / 0.4)
            for dx, n, f in self.bits:
                sprites.draw('origin_chunk', n, int(self.x + dx) // 2 * 2, int(self.floor - 6) // 2 * 2, f, alpha=a, outline=False)


HAZARDS = (Mark, StuckBlade, Pillar, Chunk, GreatBlade, Meteor)


def clear(owner):
    """N-00이 쓰러지면 남은 것을 모두 거둔다 (기둥 벽도 푼다)."""
    for o in list(game_world.world[game_world.LAYER_EFFECT]):
        if isinstance(o, Pillar):
            o._free()
        if isinstance(o, HAZARDS):
            game_world.remove_object(o)
    for cell in [c for c, v in owner.room.extra_solids.items() if v == 'origin']:
        del owner.room.extra_solids[cell]


class QiWave:
    """N1 (2026-12-11) 검기 날리기: 바닥 윗면을 타고 달리는 진홍 검기 물결. 판정 = 폭 qi_w x 높이 qi_h (바닥에서 위로).
    한 번만 맞힌다. 벽·바닥 끝·qi_range에서 흩어진다. 지나간 바닥에는 금이 남는다."""
    CRACK_EVERY = 170.0
    SCAR_EVERY = 96.0                                                # N1-fix: 지나간 바닥에 이어지는 달아오른 금 (n1-qi-scar 한 칸 폭)

    def __init__(self, owner, x, floor_y, direction):
        self.owner, self.room = owner, owner.room
        self.x, self.floor, self.dir = x, floor_y, direction
        self.dist = 0.0
        self.time = 0.0
        self.hit = False
        self.crack_d = 0.0
        self.scar_d = self.SCAR_EVERY

    def rect(self):
        w, h = O['qi_w'], O['qi_h']
        return (self.x - w / 2, self.floor, self.x + w / 2, self.floor + h)

    def _blocked(self, x):
        r = self.room
        if not (0 < x < r.width):
            return True
        if r.tile_at_world(x, self.floor + 14) == room_module.SOLID:
            return True                                              # 벽
        return r.tile_at_world(x, self.floor - 6) != room_module.SOLID   # 바닥이 끝났다

    def update(self, dt):
        self.time += dt
        o = self.owner
        step = O['qi_speed'] * dt
        self.x += self.dir * step
        self.dist += step
        self.crack_d += step
        self.scar_d += step
        if self.scar_d >= self.SCAR_EVERY:
            self.scar_d -= self.SCAR_EVERY
            effects.spawn('n1-qi-scar', int(self.x - self.dir * 40) // 2 * 2, int(self.floor) // 2 * 2, flip=self.dir < 0,
                          duration=0.9, variant=int(self.dist // self.SCAR_EVERY) % 2)
        if self.crack_d >= self.CRACK_EVERY:
            self.crack_d = 0.0
            effects.spawn('n1-crack', int(self.x - self.dir * 30) // 2 * 2, int(self.floor) // 2 * 2, duration=1.2, variant=0)
        if not self.hit and _owner_alive(o) and o._player_alive() and o.player.hit_test(self.rect(), o):
            self.hit = True
            o.hit_player(O['qi_damage'], O['qi_net'], 'qi')
        if not _owner_alive(o) or self.dist >= O['qi_range'] or self._blocked(self.x + self.dir * O['qi_w'] / 2):
            effects.spawn('n1-dust', int(self.x) // 2 * 2, int(self.floor) // 2 * 2, duration=0.5, variant=0)
            game_world.remove_object(self)

    def draw(self):
        effects.draw_loop('n1-qi-wave', int(self.x) // 2 * 2, int(self.floor) // 2 * 2, self.time, flip=self.dir < 0)
