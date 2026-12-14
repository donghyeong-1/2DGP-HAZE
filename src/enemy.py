"""적. 상태 머신(IDLE -> CHASE -> ATTACK -> OPEN -> CHASE, 맞으면 HIT, 쓰러지면 DEAD)을 transitions로 돌린다.

리듬(v8 6일 차 적 다듬기): 예고(ATTACK 앞부분, 노랗게 깜빡임·강한 기술은 '!') -> 공격 -> 빈틈(OPEN, 푸른 회색으로 서 있다).
빈틈은 공격 쿨다운 안에서 흐르므로 공격 사이의 시간은 그대로다. 보스는 자기 패턴의 빈틈이 따로 있어 recover()로 바로 돌아간다.

종류는 config.ENEMY_STATS의 수치와 **기술 목록(moves)**으로 갈린다. 공격에 들어갈 때 거리에 맞는 기술 중 하나를
가중치로 고른다(첫 공격은 늘 기본기라 처음 보는 적도 읽을 수 있다). 기술마다 예고 시간과 움직임이 다르다.

  슬럼 폐인  : 휘두르기 / 두 번 치기 / 달려들며 치기. 비틀거리며 쫓아오고, 친 뒤에는 반걸음 물러난다.
  고철 투척병: 곧게 던지기 / 세 개 연달아 / 포물선으로 던지기(엄폐물 너머). 가까이 오면 뒤로 뛰어 거리를 벌린다.
  사냥개     : 물기 / 덮치기(멀리서 뛰어들어 닿으면 피해). 치고 빠진다(공격 뒤 크게 물러났다 다시 온다).
  간수       : 휘두르기 / 내려찍기(짧은 충격파) / 방패 돌진. 느리지만 한 방이 크다.

공통 이동: 처음에는 제자리 주변을 순찰하다 플레이어를 보면 쫓는다. 같은 바닥의 땅 적은 겹쳐 서지 않는다:
서 있는 적끼리는 서로 밀려나고, 앞(플레이어 쪽)에 싸우는 동료가 붙어 있으면 그 뒤에 줄을 선다.
"""
import math
import random

from transitions import Machine

import assets
import config
import effects
import game_world
import projectile
import room as room_module
import sprites
from body import TileBody

# 기술 표. range: 이 거리 안에서만 고른다 (None = 종류의 attack_range 안). gap: 이 거리보다 멀어야 고른다 (달려드는 기술).
# windup: 예고 시간 배율 (종류의 windup에 곱한다), active: 예고 뒤 기술이 이어지는 시간(초)
MOVES = {
    'swing':  dict(range=None, gap=0, windup=1.0, active=None),
    'combo':  dict(range=None, gap=0, windup=1.0, active=0.5),
    'lunge':  dict(range=300, gap=110, windup=1.15, active=0.4),
    'bite':   dict(range=None, gap=0, windup=1.0, active=None),
    'pounce': dict(range=430, gap=150, windup=1.3, active=0.9),
    'heavy':  dict(range=None, gap=0, windup=1.45, active=0.35),
    'bash':   dict(range=440, gap=150, windup=1.0, active=0.45),
    'throw':  dict(range=None, gap=0, windup=1.0, active=None),
    'volley': dict(range=None, gap=200, windup=1.2, active=0.5),
    'lob':    dict(range=None, gap=160, windup=1.1, active=None),
    # E1 3부: 닿을 수 없는 위층 주인공에게 (슬럼 고철 던지기, 간수 울림 찍기). 기술 목록(moves)에는 없고 _far_move가 고른다
    'toss':   dict(range=None, gap=0, windup=1.6, active=None),
    'quake':  dict(range=None, gap=0, windup=1.45, active=0.35),
}
MOVE_ART = {'quake': 'heavy'}     # 전용 그림이 없는 기술이 빌려 쓰는 기술 그림
COMBO_GAP = 0.3          # 두 번 치기의 두 번째 타격 시각(첫 타격 뒤 초)
VOLLEY_GAP = 0.16        # 세 개 연달아 던지기 간격(초)
POUNCE_VY = 700.0        # 덮치기로 뛰어오르는 속도(px/s). 낮게 날아 플레이어가 서 있던 자리에 떨어진다
POUNCE_MAX_VX = 1000.0


class Enemy(TileBody):
    pullable = True                # 사슬로 끌어올 수 있는가 (보스는 False: 맞기만 한다)
    launched = False               # v8 띄우기: 띄워져 떠 있는 중 (combo.launch). 땅에 닿으면 풀린다
    blown = False                  # 떠 있다가 큰 공격을 맞아 옆으로 날아가는 중 (벽에 부딪히면 튕긴다)
    wall_bounced = False           # 이번에 뜬 동안 이미 벽에 튕겼다 (한 번만)
    air_hits = 0                   # 떠 있는 동안 맞아 다시 뜬 횟수 (JUGGLE_MAX까지)
    FLOATS = False                 # 중력 없이 떠다니는 적 (드론·망령·감시 눈): 띄우기가 경직으로만 먹힌다
    SPREAD = True                  # 같은 바닥의 다른 적과 겹치지 않게 비켜 선다 (떠다니는 적·수레·보스는 False)

    def __init__(self, kind, x, y, room, player):
        self.kind = kind
        self.stats = config.ENEMY_STATS[kind]
        self.hb_w, self.hb_h = self.stats['hb']
        self.x, self.y = x, y
        self.home_x = x            # 순찰 중심
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.room, self.player = room, player
        self.hp = self.max_hp = self.stats['hp']
        self.face_dir = -1
        self.alive = True
        self.flash = 0.0           # 맞은 뒤 붉게 번쩍이는 남은 시간
        self.elite = None          # 정예 수식어 (swift / tough / volatile) 또는 None
        self.weight_mult = 1.0     # 정예 강철: 덜 밀린다
        self.shield = 0.0          # 무당이 건 보호막: 이만큼의 피해를 대신 받는다 (깨지면 0)
        self.attack_time = 0.0     # ATTACK 상태에 들어온 뒤 지난 시간
        self.struck = False        # 이번 공격의 (첫) 타격을 이미 냈는가
        self.hits_done = 0         # 이번 공격에서 낸 타격 수 (두 번 치기·연달아 던지기)
        self.contact_hit = False   # 몸으로 부딪치는 기술(덮치기·돌진)이 이미 맞혔는가
        self.move = 'swing'        # 지금 쓰는 기술
        self.attacks = 0           # 지금까지 쓴 공격 수 (첫 공격은 기본기)
        self.cooldown = 0.0
        self.open_left = 0.0       # 공격 뒤 빈틈(OPEN)의 남은 시간
        self.hit_left = 0.0
        self.stagger_guard = 0.0   # 경직 저항: 경직에서 풀린 뒤 이 시간 동안은 맞아도 끊기지 않는다
        self.leap_cooldown = 0.0   # 도약 재사용 대기
        self.blocked_time = 0.0    # 가려는데 앞이 막혀 있던 시간 (벽·기둥에 막힘 감지)
        self.walk_phase = 0.0      # 걷기 프레임 위상 (이동한 거리에 비례)
        self.retreat_left = 0.0    # 공격 뒤 물러나는 남은 시간
        self.hopping = False       # E1-fix: 뒤로 뛰는 중 (내릴 때까지 뜀의 가로 속도를 지킨다)
        self.backing = False       # E1-fix: 거리 두기로 물러나는 중 (keep_away + KEEP_AWAY_MARGIN까지)
        self.wait_reason = None    # E1-fix: 기다리는 까닭 ('token' 공격 차례, 'queue' 동료 뒤 줄, 'unreachable' 닿을 수 없음, 'support' 무당이 보호막 걸 동료를 기다림)
        self.hop_cooldown = 0.0    # 뒤로 뛰기 재사용 대기 (투척병)
        self.pause_left = 0.0      # 비틀거리며 잠깐 멈춘 남은 시간 (슬럼)
        self.patrol_dir = 1
        self.patrol_wait = 0.0
        self.trap_cool = 0.0       # W-E: 가시에 찔린 뒤 다시 찔리기까지 남은 시간
        self.spiked = False        # W-E: 가시에 찔려 튕겨 나가는 중 (땅에 닿을 때까지 밀리는 힘을 유지한다)
        # E1 2부: 길찾기·시야·돌아서기
        self.nav = None            # enemy_nav.Navigator (처음 쫓을 때 만든다)
        self.nav_face = 0          # 길을 따라가는 방향 (0이면 주인공 쪽을 본다)
        self.face_hold = 0.0       # 돌아선 뒤 다시 돌아서지 않는 남은 시간
        self.wake_left = None      # 방이 잠긴 뒤 깨어나기까지 남은 시간
        self.alarmed = False       # 보고 깬 것이 아니라 전투 시작(방 잠김)에 깼다
        self.los_ok = False        # 주인공이 보이는가 (LOS_CHECK마다 잰다)
        self.los_timer = 0.0
        self.known = None          # 주인공이 있다고 아는 자리 (x, 발 y)
        self.unseen = 0.0          # 주인공을 못 본 시간
        self.look_left = 0.0       # 마지막으로 본 자리에서 두리번거린 시간
        # E1 3부: 무리·기다리기
        self.side = 0              # 다가갈 쪽 (주인공의 왼쪽 -1 / 오른쪽 1)
        self.side_hold = 0.0
        self.prowl_dir = 0         # 서성이는 방향
        self.prowl_wait = 0.0
        self.prowl_x = None        # 서성이는 가운데
        self.holding = False       # 사거리 안에서 공격 차례를 기다리는 중
        self.prowling = False      # 동료 뒤에서 기다리며 서성이는 중 (들어갈 때와 나올 때 거리가 달라 떨지 않는다)
        self.arrive_x = None       # 다가갈 자리에 닿았을 때의 목표 x (조금 밀려도 다시 걷지 않는다)
        self.queue_back = None     # 동료 뒤에서 기다리는 거리(주인공에서)
        self.queue_side = 0
        self.queue_left = 0.0
        self.quake_at = None       # 간수 울림 찍기: 충격파가 시작할 위층 바닥 (x, y)
        self.shot_goal = None      # 투척병: 던질 길이 트인 자리 (x, 발 y)
        self.shot_timer = 0.0
        # 적마다 조금씩 다르게: 같은 자리·종류면 늘 같은 값이라 테스트와 재현이 된다
        self.rng = random.Random(f'{kind}:{int(x)}:{int(y)}')
        self.speed_scale = self.rng.uniform(*self.stats.get('speed_jitter', (1.0, 1.0)))
        self.stagger_timer = self.rng.uniform(2.0, 4.0)
        self.machine = Machine(
            model=self,
            states=['IDLE', 'CHASE', 'ATTACK', 'OPEN', 'HIT', 'DEAD'],
            transitions=[
                {'trigger': 'see', 'source': 'IDLE', 'dest': 'CHASE'},
                {'trigger': 'engage', 'source': ['IDLE', 'CHASE'], 'dest': 'ATTACK', 'after': 'on_attack_start'},
                {'trigger': 'recover', 'source': 'ATTACK', 'dest': 'CHASE', 'after': 'on_attack_end'},
                {'trigger': 'open_up', 'source': 'ATTACK', 'dest': 'OPEN', 'after': 'on_attack_end'},
                {'trigger': 'close_open', 'source': 'OPEN', 'dest': 'CHASE'},
                {'trigger': 'hurt', 'source': ['IDLE', 'CHASE', 'ATTACK', 'OPEN', 'HIT'], 'dest': 'HIT'},
                {'trigger': 'recover_hit', 'source': 'HIT', 'dest': 'CHASE'},
                {'trigger': 'die', 'source': '*', 'dest': 'DEAD'},
            ],
            initial='IDLE',
            ignore_invalid_triggers=True,
        )

    # ----- 조회 -----
    @property
    def center(self):
        return (self.x, self.y + self.hb_h / 2)

    def rect(self):
        hw = self.hb_w / 2
        return (self.x - hw, self.y, self.x + hw, self.y + self.hb_h)

    def distance_x(self):
        return abs(self.player.x - self.x)

    def _windup_time(self):
        return self.stats['windup'] * MOVES[self.move]['windup']

    def _active_time(self):
        a = MOVES[self.move]['active']
        return self.stats['attack_time'] if a is None else a

    # ----- 피해 -----
    # ----- 정예 (11/21 퀄리티 계획 2-4) -----
    def make_elite(self, mod):
        """수식어를 붙인다: 질주(빠르고 예고가 짧다), 강철(단단하고 덜 밀린다), 폭발(쓰러지면 터진다)."""
        info = config.ELITE_MODS[mod]
        self.elite = mod
        stats = dict(self.stats)
        stats['speed'] = stats['speed'] * info.get('speed', 1.0)
        stats['windup'] = stats['windup'] * info.get('windup', 1.0)
        self.stats = stats
        self.hp = self.max_hp = self.max_hp * info.get('hp', 1.0)
        self.weight_mult = info.get('weight', 1.0)

    def elite_label(self):
        return config.ELITE_MODS[self.elite]['name'] if self.elite else ''

    def outline_color(self):
        """테두리 색: 정예는 수식어 색, 그 밖은 옅은 남회색 (어두운 배경에서도 실루엣이 보이게, 11/22)."""
        return self.elite_color() or config.ENEMY_OUTLINE

    def telegraph(self):
        """강한 기술의 예고 중이면 그 기술 이름, 아니면 None (머리 위 '!'와 돌진 바닥 표시를 그린다)."""
        if self.state == 'ATTACK' and self.move in config.STRONG_MOVES and self.attack_time < self._windup_time():
            return self.move
        return None

    def windup(self):
        """N1: 공격 예고 중이면 (지난 시간, 예고 길이), 아니면 None. 몸 테두리 빛·손의 기운을 이 시간에 맞춰 그린다."""
        if self.state == 'ATTACK':
            total = self._windup_time()
            if 0.0 <= self.attack_time < total:
                return self.attack_time, total
        return None

    def warn_point(self):
        """N1: 예고 기운이 맺히는 자리 (손·무기 끝). 강한 기술만 (약한 기본기는 테두리 빛만). 보스는 패턴마다 따로."""
        if self.telegraph() is None:
            return None
        return self.x + self.face_dir * self.hb_w * 0.6, self.y + self.hb_h * 0.62

    def elite_color(self):
        return config.ELITE_MODS[self.elite]['color'] if self.elite else None

    def white_flash(self):
        """맞은 직후 하얗게 번쩍이는 중인가 (그 뒤 붉게)."""
        return self.flash > config.ENEMY_HIT_FLASH - config.ENEMY_WHITE_FLASH

    def take_damage(self, damage, from_x=None, knock=1.0):
        """피해를 받는다. 죽었으면 True. knock은 밀림 배율(큰 공격일수록 크다)."""
        if not self.alive:
            return False
        import gauge_orbs
        gauge_orbs.note_source(self)                      # W-E: 곧 이어질 타격·처치 게이지 구슬은 이 적에게서 나온다
        if self.shield > 0 and damage > 0:                # 보호막이 먼저 받는다 (넘친 피해만 몸에 들어간다)
            absorbed = min(self.shield, damage)
            self.shield -= absorbed
            damage -= absorbed
            if self.shield <= 0:
                self.shield = 0.0
                effects.spawn('puff', self.x, self.y + self.hb_h / 2, duration=0.3)
            if damage <= 0:
                assets.play_sound('hit_ethereal')         # 보호막이 받았다: 막에 튕기는 소리
                return False
        self.hp -= damage
        self.flash = config.ENEMY_HIT_FLASH
        import drama
        drama.damage_number(self, damage, self.player)    # 피해 숫자 (11/21 타격감)
        if getattr(self, 'immortal', False):               # v7 연습장 허수아비: 피해만 재고 쓰러지지 않는다
            import practice
            practice.record(damage)
            if self.hp <= 0:
                self.hp = self.max_hp
            return False
        if self.hp <= 0:
            self.alive = False
            self.die()
            effects.spawn_f3_kill(self, from_x)           # F3-fix: 마지막 타가 닿은 순간의 터짐
            self.player.run_kills = getattr(self.player, 'run_kills', 0) + 1     # 판 기록 (계획 4-2)
            got = config.SHARDS_PER_KILL.get(self.kind, 1) * (config.ELITE_SHARD_MULT if self.elite else 1)
            self.player.shards += got
            effects.spawn_absorb(*self.center, self.player, got,          # v7 흡수 연출 (조각 수치는 이미 올랐다)
                                 gauge_orbs=0 if getattr(self.player.gauge, 'orb_spawner', None) else 3)   # W-E: 게이지는 진짜 구슬이 대신 날아온다
            if self.elite == 'volatile':                  # 폭발 정예: 예고 고리 뒤에 터진다
                game_world.add_object(EliteBurst(self.x, self.y + self.hb_h / 2, self.player, floor_y=self.y if self.on_ground else None),
                                      game_world.LAYER_EFFECT)
            drama.kill_streak()                           # v7: 이어 잡을수록 처치 소리가 단계별로 좋아진다
            death = f'enemy_{self.kind}_death'
            if death in sprites.FRAMES or death in sprites.SKIN:   # 쓰러지는 그림이 있으면 (v6 새 그림만 있는 적도) 시체가 쓰러진 뒤 흩어진다 (Codex T25)
                game_world.add_object(Corpse(death, self.x, self.y, self.face_dir, self.vx * 0.5), game_world.LAYER_EFFECT)
            else:
                effects.spawn('death-burst', *self.center, duration=0.45)   # 헤이즈 조각으로 흩어진다
            game_world.remove_object(self)
            return True
        assets.play_sound(drama.hit_sound(self.kind))     # v7: 적 재질마다 다른 맞는 소리
        if self.stats.get('super_armor') and self.state == 'ATTACK':
            return False                                  # 간수는 공격 중에 맞아도 기술이 끊기지 않는다
        if self.stagger_guard > 0:
            return False                                  # 방금 경직에서 풀렸다: 피해만 받고 하던 일을 이어 간다 (연타로 묶어 두지 못한다)
        if from_x is not None:
            weight = config.ENEMY_WEIGHT.get(self.kind, 1.0) * self.weight_mult
            self.vx = config.ENEMY_KNOCKBACK * knock / weight * (1 if self.x >= from_x else -1)
            if knock >= config.KNOCK_BIG and self.launched and not self.on_ground:     # 떠 있는 적이 큰 공격을 맞았다: 옆으로 날아간다
                self.blown = True
                self.vx = config.BLOW_SPEED / weight * (1 if self.x >= from_x else -1)
        self.hit_left = 0.18
        self.hurt()
        return False

    # ----- 사슬에 걸림 -----
    def hold(self, seconds):
        """사슬에 걸려 끌려가거나 기절했다: 하던 기술을 끊고 그 시간 동안 움직이지 못한다 (간수의 슈퍼 아머와 무관).
        단, 경직에서 막 풀린 경직 저항 시간에는 끊기지 않는다: 사슬을 연달아 던져 묶어 두지 못한다 (몸은 그래도 끌려온다)."""
        if not self.alive:
            return
        self.vx = 0.0
        if self.stagger_guard > 0 and self.state != 'HIT':
            return
        self.hit_left = max(self.hit_left if self.state == 'HIT' else 0.0, seconds)
        self.hurt()

    def pull_step(self, dx):
        """사슬이 몸을 dx만큼 끌어온다. 벽에 막히면 멈춘다. 실제로 움직인 거리를 돌려준다."""
        x0 = self.x
        self.x += dx
        self._resolve_x(dx)
        self._unstick()                                       # E1: 끌려와 벽에 박히지 않는다
        self._keep_in_room()
        return self.x - x0

    # ----- 갱신 -----
    def update(self, dt):
        self.flash = max(0.0, self.flash - dt)
        self.cooldown = max(0.0, self.cooldown - dt)
        self.leap_cooldown = max(0.0, self.leap_cooldown - dt)
        self.hop_cooldown = max(0.0, self.hop_cooldown - dt)
        self.retreat_left = max(0.0, self.retreat_left - dt)
        if self.state != 'HIT':
            self.stagger_guard = max(0.0, self.stagger_guard - dt)
        self.drop_timer = max(0.0, self.drop_timer - dt)
        if getattr(self, 'BOSS', False):
            if self.player.x != self.x and self.state in ('CHASE',):
                self.face_dir = 1 if self.player.x > self.x else -1
        else:
            self._turn(dt)
            self._alarm(dt)

        before_x = self.x
        if self.state in ('CHASE', 'IDLE') and self.on_ground and self.vx != 0:
            self.walk_phase += abs(self.vx) * dt / self.stats.get('walk_px', config.ENEMY_WALK_FRAME_PX)
        elif self.state not in ('CHASE', 'IDLE'):
            self.walk_phase = 0.0
        getattr(self, '_do_' + self.state.lower())(dt)
        self.vy = max(self.vy - config.GRAVITY * dt, -config.MAX_FALL_SPEED)
        flying_vx = self.vx
        self.move_with_tiles(dt)
        if (self.launched and not self.on_ground and not self.wall_bounced
                and abs(flying_vx) >= config.WALL_BOUNCE_SPEED and abs(self.vx) < 1.0):
            self._wall_bounce(flying_vx)                             # 날아가다 벽에 막혔다
        self._keep_in_room()                                         # E1: 띄워지거나 밀려도 방 밖으로 나가지 않는다
        self._check_spikes(dt)                                       # W-E: 적도 가시에 찔린다
        if self.launched and self.on_ground and self.vy <= 0:        # v8 띄우기: 떨어져 땅에 닿았다
            self.launched, self.air_hits = False, 0
            self.blown = self.wall_bounced = False
            effects.spawn('dust-land', self.x, self.y, duration=0.28)
            self.hold(config.JUGGLE_LAND)
        self._spread(dt)
        # 걸어가려는데 거의 못 움직였으면 막힌 것이다 (기둥, 벽)
        if self.state == 'CHASE' and self.vx != 0 and abs(self.x - before_x) < 0.5 and self.on_ground:
            self.blocked_time += dt
        else:
            self.blocked_time = 0.0
        self.note_stall(dt)

    # ----- E1 2부: 돌아서기·깨어나기·시야 -----
    def _turn(self, dt):
        """쫓는 중 돌아서기: 길을 따라가면 가는 쪽, 아니면 주인공 쪽. 주인공이 바로 위·아래(FACE_DEADZONE 안)면 그대로,
        한 번 돌아서면 FACE_HOLD 동안은 다시 돌아서지 않는다 (위층 주인공 아래에서 떨지 않는다)."""
        self.face_hold = max(0.0, self.face_hold - dt)
        if self.state != 'CHASE':
            return
        want = self.nav_face
        if not want:
            dx = self.player.x - self.x
            want = (1 if dx > 0 else -1) if abs(dx) > config.FACE_DEADZONE else 0
        if want and want != self.face_dir and self.face_hold <= 0:
            self.face_dir = want
            self.face_hold = config.FACE_HOLD

    def _alarm(self, dt):
        """방이 잠기면(전투 시작) 자던 적도 WAKE_DELAY 사이에 엇갈려 깨어나 머리 위에 짧은 표시를 띄운다."""
        if self.state != 'IDLE' or not self.alive or self.room is None or not self.room.locked:
            return
        if self.wake_left is None:
            self.wake_left = self.rng.uniform(*config.WAKE_DELAY)
        self.wake_left -= dt
        if self.wake_left <= 0:
            self.alarmed = True
            self.wake()

    def wake(self):
        """깨어나 쫓기 시작한다 (머리 위 표시)."""
        if self.state != 'IDLE':
            return
        self.see()
        import enemy_fx
        enemy_fx.spawn_alert(self)

    def _eye(self):
        return self.x, self.y + self.hb_h * 0.75

    def _has_los(self):
        """주인공이 벽에 가리지 않고 보이는가 (눈 높이에서 주인공 몸 가운데까지)."""
        ex, ey = self._eye()
        px, py = self.player.center
        return not self.room.line_blocked(ex, ey, px, py)

    def _perceive(self, dt):
        """시야를 재고 주인공이 있다고 아는 자리(known)를 고친다. 안 보이면 마지막으로 본 자리를 쫓고,
        HEAR_TIME이 지나면 소리로 지금 자리를 안다."""
        import enemy_nav
        self.los_timer -= dt
        if self.los_timer <= 0:
            self.los_timer = config.LOS_CHECK
            self.los_ok = self._has_los()
        p = self.player
        if self.los_ok or self.known is None:
            self.known = (p.x, enemy_nav.hero_foot(self.room, p))
            self.unseen = self.look_left = 0.0
            return
        self.unseen += dt
        if self.unseen >= config.HEAR_TIME:
            self.known = (p.x, enemy_nav.hero_foot(self.room, p))
            self.unseen = self.look_left = 0.0

    # ----- E1 끼임 감시: 쫓는 중인데 STALL_REPATH_TIME 동안 거의 못 움직이고 공격도 못 했다 -----
    stall_time = 0.0
    stall_anchor = None
    repaths = 0

    def note_stall(self, dt, moved=None):
        """멈춘 시간을 잰다. STALL_REPATH_TIME이 되면 길을 다시 구하고(repath), 그 두 배가 되면 stage가 옮긴다(stage.rescue_stalled).
        moved: 테스트용 (주면 그만큼 움직인 것으로 본다)."""
        if self.state != 'CHASE' or not self.alive:
            self.stall_time, self.stall_anchor = 0.0, None
            return
        if self.stall_anchor is None:
            self.stall_anchor = (self.x, self.y)
        ax, ay = self.stall_anchor
        far = moved > config.STALL_MOVE if moved is not None else abs(self.x - ax) > config.STALL_MOVE or abs(self.y - ay) > config.STALL_MOVE
        if far:
            self.stall_time, self.stall_anchor = 0.0, (self.x, self.y)
            return
        before = self.stall_time
        self.stall_time += dt
        if before < config.STALL_REPATH_TIME <= self.stall_time:
            self.repath()

    def repath(self):
        """길을 다시 구한다: 지금 따라가던 간선을 막힌 것으로 보고 다른 길을 찾는다."""
        self.repaths += 1
        if self.nav is not None:
            self.nav.force()

    def stall_spot(self):
        """오래 멈춘 적을 옮길 자리 (x, y) 또는 None. 기본: 지금 자리에서 가장 가까운 다른 스폰 자리 근처의 설 수 있는 곳."""
        from body import fit_body
        px, py = self.player.x, self.player.y
        spots = [s for s in self.room.enemy_spawns if abs(s[0] - self.x) > config.STALL_MOVE * 2 or abs(s[1] - self.y) > 30]
        if not spots:                                          # 스폰 자리가 없는 방: 주인공 옆 (붙지 않게 조금 떨어져)
            side = 1 if self.x >= px else -1
            spots = [(px + side * 180, py, None), (px - side * 180, py, None)]
        x, y, _k = min(spots, key=lambda s: (s[0] - px) ** 2 + (s[1] - py) ** 2)
        return fit_body(self.room, x, y, self.hb_w, self.hb_h, grounded=not self.FLOATS)

    def _keep_in_room(self):
        """방 위 끝·옆 끝 밖으로 나가지 않는다 (잠긴 방의 문은 벽이고, 방 위쪽 바깥은 빈 칸이라 띄우면 나갈 수 있었다)."""
        room = self.room
        if room is None or getattr(self, 'IGNORES_WALLS', False):
            return
        top = room.height - self.hb_h
        if self.y > top and not room.door_open('U'):
            self.y = top
            self.vy = min(self.vy, 0.0)
        hw = self.hb_w / 2
        if self.x < hw or self.x > room.width - hw:
            self.x = min(max(self.x, hw), room.width - hw)
            self.vx = 0.0

    def _settle_float_launch(self):
        """떠다니는 적(FLOATS)은 땅에 닿는 일이 없어 띄우기가 영영 풀리지 않았다: 경직이 끝나면 풀고 제 높이로 돌아간다."""
        if self.launched and self.state != 'HIT':
            self.launched, self.air_hits = False, 0

    def _player_alive(self):
        return self.player.state != 'DEAD'

    def _speed(self):
        return self.stats['speed'] * self.speed_scale

    # ----- 대기: 제자리 주변 순찰 -----
    def _do_idle(self, dt):
        s = self.stats
        self.vx = 0.0
        if (self._player_alive() and self.distance_x() <= s['sight'] and abs(self.player.y - self.y) < s['sight_dy']
                and (getattr(self, 'BOSS', False) or self._has_los())):       # E1: 벽 너머의 주인공은 못 본다
            self.wake() if not getattr(self, 'BOSS', False) else self.see()
            return
        patrol = s.get('patrol', 0)
        if patrol <= 0 or not self.on_ground:
            return
        if self.patrol_wait > 0:                          # 끝에 닿으면 잠깐 서서 두리번거린다
            self.patrol_wait -= dt
            return
        self.face_dir = self.patrol_dir
        out = (self.x - self.home_x) * self.patrol_dir > patrol
        wall = self.room.tile_at_world(self.x + self.patrol_dir * (self.hb_w / 2 + 6), self.y + 20) == room_module.SOLID
        if out or wall or not self._floor_ahead():
            self.patrol_dir *= -1
            self.patrol_wait = self.rng.uniform(0.5, 1.2)
            return
        self.vx = self.patrol_dir * self._speed() * 0.35

    # ----- 추적: 종류마다 다르게 움직인다 -----
    def _do_chase(self, dt):
        if getattr(self, 'BOSS', False) or self.room is None:
            self._chase_old(dt)
            return
        self._chase_nav(dt)

    def _chase_nav(self, dt):
        """E1 2·3부: 일반 적의 쫓기. 기술·물러나기·거리 두기는 예전과 같고, 움직임은 길찾기(enemy_nav)가 정한다.
        공격과 '사거리 안이라 멈춤'은 주인공이 벽에 가리지 않을 때만. 근접 적은 주인공의 비어 있는 쪽으로 가고(줄 서지 않음),
        동시에 공격하는 적은 ATTACK_TOKENS까지."""
        s = self.stats
        self.nav_face = 0
        self.side_hold = max(0.0, self.side_hold - dt)
        self.queue_left = max(0.0, self.queue_left - dt)
        waited, self.wait_reason = self.wait_reason, None
        if not self._player_alive():
            self.vx = 0.0
            return
        self._perceive(dt)
        if self.hopping:                                   # 뒤로 뛰는 중: 내릴 때까지 그대로 날아간다 (제자리 뜀이 되지 않게)
            if not self.on_ground:
                return
            self.hopping = False
        dy = self.player.y - self.y
        d = self.distance_x()
        clear = self.los_ok
        token = self._token_ok()
        if self.cooldown <= 0 and self.on_ground and self.retreat_left <= 0 and clear and token:
            move = self._pick_move(d, dy)
            if move:
                self.move = move
                self.vx = 0.0
                self.engage()
                return
        if self.retreat_left > 0 and self.on_ground:
            room_behind = self._floor_behind() and self._ally_near(-self.face_dir) is None
            self.vx = -self.face_dir * self._speed() * 0.75 if room_behind else 0.0
            return
        keep = s.get('keep_away', 0) + (config.KEEP_AWAY_MARGIN if self.backing else 0.0)
        self.backing = bool(s.get('keep_away') and d < keep and abs(dy) < 120 and clear
                            and (not s.get('approach') or self._hand_hits(self._hand()[1])))
        # E1-fix: 던져도 주인공 몸에 닿지 않는 높이(한 단 위·아래)면 물러나지 않고 던질 자리(_shot_spot)로 옮긴다
        if self.backing:                                   # E1-fix: 물러나기 시작하면 경계보다 조금 더 물러난다
            self.prowl_x = None                             # 서성이던 자리로 다시 걸어 들어오지 않는다
            if self.on_ground and self.hop_cooldown <= 0 and self._floor_behind(far=True):
                self.vy, self.vx = 560.0, -self.face_dir * 330.0
                self.hop_cooldown = 1.6
                self.hopping = True
                effects.spawn('puff', self.x, self.y + 10, duration=0.3)
            elif self.on_ground:
                back = s.get('back_speed', 0.0) * self._speed()
                self.vx = -self.face_dir * back if back > 0 and self._floor_behind() else 0.0
            return
        if self._speed() <= 0:
            self.vx = 0.0 if self.on_ground else self.vx
            return
        if s.get('approach'):
            near = d <= s['approach'] and abs(dy) < s['reach_dy']
            if near and self._has_shot(d):
                self._hold(dt, token)
                return
            if near and self.on_ground:                     # 가까운데 던질 길이 막혔다: 트인 자리로 옮긴다
                goal = self._shot_spot(dt)
                if goal is not None:
                    self._navigate(dt, goal)
                    return
        elif (d <= s['attack_range'] + (config.ARRIVE_HOLD if self.holding and (self.cooldown > 0 or not token) else 0)
              and abs(dy) < s['reach_dy'] and clear and self.on_ground and self._on_my_side()):
            # E1-fix: 밀려나도 버티는 여유(ARRIVE_HOLD)는 쿨다운·차례를 기다리는 동안만. 칠 수 있으면 사거리 안으로 다시 들어간다
            # (여유 안·사거리 밖에서 서 있으면 기술을 못 골라 4초 넘게 멈췄다)
            self.holding = True                             # 사거리 안에서 기다리는 중: 조금 밀려나도 다시 걷지 않는다
            self._hold(dt, token)
            return
        self.holding = False
        if s.get('stagger') and self.on_ground:
            if self.pause_left > 0:
                self.pause_left -= dt
                self.vx = 0.0
                self.wait_reason = waited                   # 비틀거리며 잠깐 서도 기다리던 까닭은 그대로
                return
            self.stagger_timer -= dt
            if self.stagger_timer <= 0:
                self.stagger_timer = self.rng.uniform(2.2, 4.5)
                self.pause_left = self.rng.uniform(0.25, 0.5)
        self._navigate(dt)

    def _hold(self, dt, token):
        """사거리 안: 공격 차례를 기다린다. 공격 수가 꽉 찼으면 제자리에서 서성인다 (멈춰 서 있지 않는다)."""
        if token:
            self.vx = 0.0
            self.prowl_x = None
        else:
            self.wait_reason = 'token'
            if self.prowl_x is None:
                self.prowl_x = self.x
            self._prowl(dt, self.prowl_x, dist=14, pause=config.HOLD_PROWL_PAUSE)   # 사거리 안: 조금만, 오래 멈추며
                                                            # (차례가 오면 바로 칠 수 있게. E1-fix: 치고 물러나기와 겹쳐 떨지 않게)

    def _token_ok(self):
        """동시에 공격 중인 일반 적이 ATTACK_TOKENS보다 적은가 (보스·멀리 있는 적은 세지 않는다)."""
        p = self.player
        n = 0
        for o in game_world.world[game_world.LAYER_ENEMY]:
            if (o is not self and isinstance(o, Enemy) and o.alive and o.state == 'ATTACK'
                    and not getattr(o, 'BOSS', False) and abs(o.x - p.x) < 700 and abs(o.y - p.y) < 500):
                n += 1
        return n < config.ATTACK_TOKENS

    pounce_land = None             # 덮치는 중이면 내릴 (x, y): 다른 적이 그 자리를 비워 둔다

    def _melee_allies(self):
        """같은 바닥에서 주인공에게 다가가는 다른 근접 적들의 x (거리를 두는 투척병·무당은 빼고).
        덮치며 날아오는 동료는 내릴 자리로 센다."""
        for o in game_world.world[game_world.LAYER_ENEMY]:
            if (o is self or not isinstance(o, Enemy) or not o.alive or not o.SPREAD or getattr(o, 'BOSS', False)
                    or o.stats.get('approach') or o.stats.get('keep_away')):
                continue
            if o.on_ground:
                if abs(o.y - self.y) < 40:
                    yield o.x
            elif o.state == 'ATTACK' and o.pounce_land is not None and abs(o.pounce_land[1] - self.y) < 40:
                yield o.pounce_land[0]

    def _stand_off(self):
        return self.stats['attack_range'] * 0.6

    def _side_cap(self):
        """한쪽에서 동시에 칠 수 있는 수: 사거리 안에 몸을 나란히 세울 수 있는 만큼 (지금 수치로는 모두 하나)."""
        gap = self.hb_w * config.ENEMY_SPACING + 4
        return 1 + max(0, int((self.stats['attack_range'] - 4 - self._stand_off()) // gap))

    def _attack_side(self):
        """다가갈 쪽: 내 쪽에 이미 주인공에게 더 가까운 동료가 꽉 찼고(큰 몸 하나, 작은 몸 둘) 건너편이 비었으면 건너편으로.
        한 번 정하면 SIDE_HOLD 동안 유지한다."""
        p = self.player
        mine = 1 if self.x >= p.x else -1
        if self.side_hold > 0 and self.side:
            return self.side
        allies = list(self._melee_allies())
        cap = self._side_cap()
        mine_d = abs(self.x - p.x)
        ahead = sum(1 for ox in allies if (ox - p.x) * mine > 0 and abs(ox - p.x) < mine_d)
        other = sum(1 for ox in allies if (ox - p.x) * -mine > 0 and abs(ox - p.x) < self.stats['attack_range'] * 2)
        side = mine
        if ahead >= cap and other < cap and self._walkable_to(p.x - mine * self._stand_off()):
            side = -mine
        self.side, self.side_hold = side, config.SIDE_HOLD
        return side

    def _walkable_to(self, x):
        """주인공이 선 바닥을 따라 x까지 걸어갈 수 있는가 (그 사이 칸마다 이 몸이 설 칸이 있다)."""
        if self.nav is None or self.nav.graph is None:
            return False
        g = self.nav.graph
        import enemy_nav
        foot = enemy_nav.hero_foot(self.room, self.player)
        a, b = g.locate(self.x, self.y), g.locate(x, foot)
        if a is None or b is None or a[1] != b[1]:
            return False
        lo, hi = sorted((a[0], b[0]))
        return all((c, a[1]) in g.nodes for c in range(lo, hi + 1))

    def _on_my_side(self):
        """정한 쪽에 와 있는가 (아직 정하지 않았거나 주인공과 거의 겹치면 그렇다고 본다)."""
        if not self.side:
            return True
        dx = self.x - self.player.x
        return dx * self.side > 0 or abs(dx) < 20

    def _side_target(self, px):
        """같은 바닥에서 다가갈 x. 정한 쪽에서 사거리 조금 안.
        건너편으로 가야 하는데 사이에 동료가 서 있으면: 도약하는 적은 낮게 뛰어넘고, 못 뛰는 적은 내 쪽 동료 뒤로 물러서 기다린다.
        돌려주는 값: (x, 기다리는 중인가)."""
        side = self._attack_side()
        mine = 1 if self.x >= px else -1
        stand = self._stand_off()
        tx = px + side * stand
        if side != mine:
            lo, hi = sorted((self.x, tx))
            between = [ox for ox in self._melee_allies() if lo - 10 < ox < hi + 10]
            if not between:
                return tx, False
            g = self.nav.graph if self.nav is not None else None
            if (self.stats.get('leap', 0) >= config.CROSS_HOP_VY and self.on_ground and self.leap_cooldown <= 0
                    and g is not None and g.free(self.x, tx, self.y + 4, self.y + 110) and self._hop_landing_ok(tx)):
                air = 2 * config.CROSS_HOP_VY / config.GRAVITY
                self.vy = config.CROSS_HOP_VY
                self.vx = (tx - self.x) / air
                self.leap_cooldown = config.NAV_LEAP_GAP
                self.on_ground = False
                return tx, False
            self.side = side = mine
        ahead = sum(1 for ox in self._melee_allies() if (ox - px) * mine > 0 and abs(ox - px) < abs(self.x - px))
        cap = self._side_cap()
        if ahead >= cap and side == mine:                   # 내 쪽이 꽉 찼다: 동료 뒤에 물러서 기다린다
            if self.queue_back is None or self.queue_left <= 0 or self.queue_side != mine:
                self.queue_back, self.queue_side = self._queue_slot(px, mine, stand), mine
                self.queue_left = config.QUEUE_HOLD          # 줄 순서는 밀고 밀리며 흔들리므로 잠시 붙든다
            return px + mine * self.queue_back, True
        self.queue_back = None
        return tx, False

    def _hop_landing_ok(self, tx):
        """E1-fix: 동료를 넘는 낮은 뜀이 tx에 내려도 되는가. 몸이 바닥에 FOOTING 넘게 걸치고, 그 자리와 가는 길(발 높이)에
        가시·켜진 장치가 없다 (주인공이 가시 구덩이 바로 옆에 서면 건너편 자리는 구덩이 위다)."""
        import enemy_nav
        g = (self.nav.graph if self.nav is not None else None) or enemy_nav.graph_of(self)
        return (g.footing(tx, self.y) >= enemy_nav.FOOTING and g.free(tx, tx, self.y, self.y, spikes=True)
                and self._path_safe(self.x, tx))

    def _queue_slot(self, px, mine, stand):
        """동료 뒤에서 기다릴 거리: 줄의 칸(사거리 밖으로 한 몸씩) 가운데 다른 적이 잡지 않았고 걸어서 갈 수 있는 칸,
        지금 거리에 가장 가까운 칸. 없으면(낭떠러지·가시 너머뿐) 지금 자리."""
        dist = abs(self.x - px)
        step = self.hb_w * config.ENEMY_SPACING + 24
        taken = [o.queue_back for o in self._neighbors()
                 if o.queue_back is not None and o.queue_side == mine and o.state != 'DEAD']
        best = None
        for k in range(1, 9):
            back = stand + step * k + 40
            if any(abs(back - t) < step * 0.6 for t in taken) or not self._walkable_to(px + mine * back):
                continue
            if best is None or abs(back - dist) < abs(best - dist):
                best = back
        return best if best is not None else dist

    def _landing_x(self):
        """덮치기로 내릴 x: 주인공의 내 쪽, 안 되면 건너편에서 몸이 주인공에 걸치는 곳. 바닥이 있고 동료와 겹치지 않는 곳. 없으면 None."""
        p = self.player
        mine = 1 if self.x >= p.x else -1
        stand = self.hb_w * 0.35                            # 몸이 주인공에 걸치게 (닿아야 피해)
        for side in (mine, -mine):
            x = p.x + side * stand
            if self.room.tile_at_world(x, self.y - 4) not in (room_module.SOLID, room_module.ONEWAY):
                continue
            if any(abs(ox - x) < self.hb_w * config.ENEMY_SPACING for ox in self._melee_allies()):
                continue
            return x
        return None

    def _prowl(self, dt, cx, dist=None, pause=None):
        """기다리는 동안 cx 둘레를 천천히 서성인다 (낭떠러지·함정·벽 앞에서는 돌아선다). 주인공을 본 채로."""
        self.nav_face = 0
        if not self.on_ground:
            return
        if self.prowl_wait > 0:
            self.prowl_wait -= dt
            self.vx = 0.0
            return
        from body import _on_floor
        d = self.prowl_dir or self.face_dir or 1
        nx = self.x + d * 10                                 # 한 걸음 뒤에도 몸이 바닥에 걸쳐 있어야 한다 (가장자리에 걸친 큰 몸도)
        wall = self.room.tile_at_world(self.x + d * (self.hb_w / 2 + 6), self.y + 20) == room_module.SOLID
        if ((self.x - cx) * d >= (dist or config.PROWL_DIST) or wall or not _on_floor(self.room, nx, self.y, self.hb_w)
                or self._hazard_ahead(d) or self._busy_ally(d)):
            self.prowl_dir = -d
            self.prowl_wait = self.rng.uniform(*(pause or config.PROWL_PAUSE))
            self.vx = 0.0
            return
        self.prowl_dir = d
        self.vx = d * self._speed() * config.PROWL_SPEED

    def _navigate(self, dt, goal=None):
        """아는 자리(known)로 (goal을 주면 그곳으로) 길을 따라간다. 안 보이는 채 그 자리에 왔으면 두리번거린다."""
        import enemy_nav
        if self.nav is None:
            self.nav = enemy_nav.Navigator(self)
        gx, gy = goal or self.known
        if goal is None and (not self.los_ok and self.on_ground and abs(self.x - gx) < 50 and abs(self.y - gy) < 30):
            self.vx = 0.0                                   # 마지막으로 본 자리: 두리번거린다
            self.look_left += dt
            self.nav_face = -self.face_dir if int(self.look_left / 0.35) % 2 else 0
            if self.look_left >= config.LOOK_TIME:
                p = self.player
                self.known = (p.x, enemy_nav.hero_foot(self.room, p))
                self.look_left = self.unseen = 0.0
            return
        status = self.nav.drive(dt, gx, gy, self._speed())
        self.nav_face = self.nav.face
        if status == 'direct' and goal is None and self.los_ok and not self.stats.get('approach') and self.on_ground:
            gx, waiting = self._side_target(gx)             # 근접 적: 주인공의 비어 있는 쪽으로
            if not self.on_ground:
                return                                      # 앞 동료를 뛰어넘는 중
            near = abs(self.x - gx) < (config.PROWL_DIST * 2 + 20 if self.prowling else config.PROWL_DIST)
            self.prowling = waiting and near
            if waiting:
                self.wait_reason = 'queue'
            if self.prowling:
                if self.prowl_x is None or abs(self.prowl_x - gx) > config.PROWL_DIST * 2:
                    self.prowl_x = gx
                self._prowl(dt, self.prowl_x)               # 물러서 기다리는 동안 서성인다
                return
        if status == 'move' and goal is None and self.nav.unreachable and self._try_far_move():
            return                                          # 기다릴 자리로 가는 길에도 던질 길이 트이면 던진다
        if status in ('direct', 'lost'):
            self._approach(dt, gx)
        elif status == 'unreachable':
            self._unreachable(dt)

    def _approach(self, dt, gx):
        """같은 바닥: 목표 x로 곧장 다가간다 (넘어가지 않게 남은 거리만큼만). 낭떠러지·함정 앞에서는 선다."""
        if not self.on_ground:
            return
        dx = gx - self.x
        if self.arrive_x is not None and abs(gx - self.arrive_x) < config.ARRIVE_HOLD and abs(dx) < config.ARRIVE_HOLD:
            self.vx = 0.0                                   # 닿은 뒤 무리에 조금 밀린 것은 따라가지 않는다 (떨림 방지)
            return
        if abs(dx) <= 6:
            self.vx = 0.0
            self.arrive_x = gx
            return
        self.arrive_x = None
        d = 1 if dx > 0 else -1
        if self._hazard_ahead(d) or not self._floor_ahead(d):
            self.vx = 0.0
            self.arrive_x = gx                              # 더 못 간다: 여기를 닿은 자리로 친다 (가장자리에서 떨지 않게)
            return
        self.vx = d * min(self._speed(), abs(dx) / max(dt, 1e-3))

    def _unreachable(self, dt):
        """주인공에게 닿을 길이 없다: 기다릴 자리(내려올 곳, 다른 적과 겹치지 않는 곳) 둘레를 서성이며,
        종류마다 원거리 행동(_far_move)을 쓴다. 쓸 것이 없는 종류(사냥개·쥐·수레)는 착지 자리를 지킨다."""
        if self._try_far_move():
            return
        self.wait_reason = 'unreachable'
        xy = self.nav.spot_xy if self.nav is not None else None
        self._prowl(dt, xy[0] if xy else self.x)

    def _try_far_move(self):
        """쿨다운·땅·공격 차례가 되면 원거리 행동을 시작한다. 시작했으면 True."""
        if self.cooldown <= 0 and self.on_ground and self.retreat_left <= 0 and self._token_ok():
            move = self._far_move()
            if move:
                self.move = move
                self.vx = 0.0
                self.engage()
                return True
        return False

    def _far_move(self):
        """닿을 수 없을 때 쓸 기술 (없으면 None). 슬럼: 느린 고철 포물선, 간수: 위층까지 울리는 찍기, 투척병: 포물선."""
        p = self.player
        if math.hypot(p.x - self.x, p.y - self.y) > config.FAR_REACH:
            return None
        if self.kind == 'slum' and self._lob_clear(config.SLUM_TOSS_TIME):
            return 'toss'
        if self.kind == 'guard' and self._quake_spot() is not None:
            return 'quake'
        if self.kind == 'thrower' and abs(p.y - self.y) < config.LOB_REACH_DY and self._lob_clear():   # 첫 공격 전이라도 (곧게 던질 자리가 없으니)
            return 'lob'
        return None

    def _quake_spot(self):
        """간수 울림 찍기의 충격파가 시작할 위층 바닥 (x, y): 주인공이 1줄~QUAKE_RISE_MAX 위, 가로 QUAKE_RANGE 안의 바닥에 서 있을 때.
        (E1-fix: 예전에는 4.2줄까지라 높은 방에서 간수가 아무것도 못 했다)
        간수 바로 위 바닥에서, 없으면 주인공 쪽으로 120px 앞, 그래도 없으면 주인공 발밑."""
        import enemy_nav
        p = self.player
        foot = enemy_nav.hero_foot(self.room, p)
        rise = foot - self.y
        if not (config.TILE * 0.9 <= rise <= config.QUAKE_RISE_MAX) or abs(p.x - self.x) > config.QUAKE_RANGE:
            return None
        side = 1 if p.x > self.x else -1
        for x in (self.x, p.x - side * 120, p.x):
            under = self.room.tile_at_world(x, foot - 4)
            if under in (room_module.SOLID, room_module.ONEWAY) and self.room.tile_at_world(x, foot + 20) != room_module.SOLID:
                return (x, foot)
        return None

    def _shot_spot(self, dt):
        """투척병: 던질 길이 트인 갈 수 있는 자리 (x, 발 y). 1초마다 다시 찾는다. 없으면 None."""
        self.shot_timer -= dt
        if self.shot_timer > 0:
            return self.shot_goal
        self.shot_timer = 1.0
        self.shot_goal = None
        if self.nav is None or self.nav.graph is None:
            return None
        g = self.nav.graph
        here = g.locate(self.x, self.y)
        if here is None:
            return None
        s = self.stats
        p = self.player
        best, bd = None, 1e18
        for n in g.reachable(here):
            x, y = g.nodes[n]
            dx = abs(x - p.x)
            if not (s.get('keep_away', 0) < dx <= s['approach']) or abs(p.y - y) >= s['reach_dy']:
                continue
            hy = y + self.hb_h * 0.62
            if not self._hand_hits(hy):                     # E1-fix: 고철이 주인공 머리 위·발밑으로 지나가는 자리는 빼고
                continue
            if self.room.line_blocked(x + (30 if p.x > x else -30), hy, p.x, hy):
                continue
            cost = math.hypot(x - self.x, y - self.y)
            if cost < bd:
                best, bd = (x, y), cost
        self.shot_goal = best
        return best

    def _move_toss(self, after):
        """슬럼 고철 던지기: 위층 주인공 자리로 느리고 약한 포물선 (예고가 길다)."""
        self._lob_at(config.SLUM_TOSS_TIME, config.SLUM_TOSS_DAMAGE)

    def _move_quake(self, after):
        """간수 울림 찍기: 바닥을 크게 찍어 위층 바닥(quake_at)에서 양옆으로 달리는 충격파를 일으킨다."""
        self.vx = 0.0
        if self.struck:
            return
        self.struck = True
        effects.add_trauma(0.4)
        effects.spawn('quake-blast', self.x + self.face_dir * 40, self.y, duration=0.4)
        at = self.quake_at or self._quake_spot()
        if at is None:
            return
        x, y = at
        effects.spawn('quake-blast', x, y, duration=0.4)
        for d in (-1, 1):
            game_world.add_object(
                projectile.Shockwave(x + d * 30, y, d, 430.0, self.stats.get('wave_damage', 8), self._hit_gauge(), self.room, self.player,
                                     life=config.QUAKE_WAVE_LIFE, owner=self), game_world.LAYER_EFFECT)

    def _has_shot(self, d):
        """던지는 적: 지금 자리에서 곧게 던지거나 포물선으로 던져 맞힐 길이 있는가 (첫 공격은 곧게 던지기뿐)."""
        if self.attacks == 0:
            return self._throw_clear()
        return self._throw_clear() or (d > MOVES['lob']['gap'] and self._lob_clear())

    def _hand(self):
        d = 1 if self.player.x >= self.x else -1
        return self.x + d * 30, self.y + self.hb_h * 0.62

    def _throw_clear(self):
        """곧게 던진 고철이 벽에 막히지 않고 주인공 x까지 가서 몸에 닿는가 (고철은 손 높이로 가로로 난다.
        E1-fix: 위·아래 단에서 던져 주인공 머리 위·발밑으로 지나가는 헛던짐을 막는다)."""
        sx, sy = self._hand()
        if not self._hand_hits(sy):
            return False
        return not self.room.line_blocked(sx, sy, self.player.x, sy)

    def _hand_hits(self, hy):
        """손 높이 hy로 가로로 난 고철이 주인공 몸(발~머리, 고철 두께 반만큼 여유)에 닿는가."""
        half = config.PROJECTILE_HB[1] / 2
        return self.player.y - half <= hy <= self.player.y + config.PLAYER_HB_H + half

    def _lob_clear(self, t=None):
        """포물선으로 던진 고철이 벽에 닿지 않고 주인공 자리에 떨어지는가 (_lob_at과 같은 궤적을 짚어 본다)."""
        sx, sy = self.x + (1 if self.player.x >= self.x else -1) * 30, self.y + self.hb_h * 0.8
        px, py = self.player.center
        t, g = t or projectile.LOB_TIME, projectile.LOB_GRAVITY
        vx, vy = (px - sx) / t, (py - sy + 0.5 * g * t * t) / t
        n = 24
        for i in range(1, n):
            tt = t * i / n
            if self.room.tile_at_world(sx + vx * tt, sy + vy * tt - 0.5 * g * tt * tt) == room_module.SOLID:
                return False
        return True

    def _chase_old(self, dt):
        """E1 전의 쫓기 (보스가 쓴다: 보스는 자기 패턴과 지형이 따로 있다)."""
        s = self.stats
        if not self._player_alive():
            self.vx = 0.0
            return
        dy = self.player.y - self.y
        d = self.distance_x()
        if self.cooldown <= 0 and self.on_ground and self.retreat_left <= 0:
            move = self._pick_move(d, dy)
            if move:
                self.move = move
                self.vx = 0.0
                self.engage()
                return
        if self.retreat_left > 0 and self.on_ground:      # 치고 빠지기: 등 뒤로 물러난다 (낭떠러지·뒤에 선 동료 앞에서는 멈춘다)
            room_behind = self._floor_behind() and self._ally_near(-self.face_dir) is None
            self.vx = -self.face_dir * self._speed() * 0.75 if room_behind else 0.0
            return
        if s.get('keep_away') and d < s['keep_away'] and abs(dy) < 120:   # 투척병: 너무 가까우면 뒤로 뛴다
            if self.on_ground and self.hop_cooldown <= 0 and self._floor_behind(far=True):
                self.vy, self.vx = 560.0, -self.face_dir * 330.0
                self.hop_cooldown = 1.6
                effects.spawn('puff', self.x, self.y + 10, duration=0.3)
            elif self.on_ground:                          # 뛰기를 못 하면 플레이어를 본 채 뒷걸음 (낭떠러지면 멈춘다)
                back = s.get('back_speed', 0.0) * self._speed()
                self.vx = -self.face_dir * back if back > 0 and self._floor_behind() else 0.0
            return
        if self._speed() <= 0:                            # 고정형은 제자리에서 기다린다
            self.vx = 0.0 if self.on_ground else self.vx
            return
        in_range = d <= s['attack_range'] and abs(dy) < s['reach_dy']
        if s.get('approach'):                             # 투척병: 알맞은 거리(keep_away~approach)까지만 다가온다
            in_range = d <= s['approach'] and abs(dy) < s['reach_dy']
        if in_range:                                      # 사거리 안이면 멈춰서 공격 차례를 기다린다
            self.vx = 0.0
            return
        if s.get('stagger') and self.on_ground:           # 슬럼: 가끔 비틀거리며 멈춘다
            if self.pause_left > 0:
                self.pause_left -= dt
                self.vx = 0.0
                return
            self.stagger_timer -= dt
            if self.stagger_timer <= 0:
                self.stagger_timer = self.rng.uniform(2.2, 4.5)
                self.pause_left = self.rng.uniform(0.25, 0.5)
        if self.on_ground and self._ally_ahead() is not None:    # 앞에 싸우는 동료가 붙어 있다: 그 뒤에 줄을 선다
            self.vx = 0.0
            return
        # 위층의 플레이어를 쫓거나 기둥에 막히면 뛰어오른다
        if self.on_ground and self.leap_cooldown <= 0 and s['leap'] > 0 and (
                (dy > 90 and d < 360) or (self.blocked_time > 0.2 and dy > -40)):
            self.vy = s['leap']
            self.leap_cooldown = config.LEAP_COOLDOWN
        speed = self._speed()
        if not self.on_ground:
            self.vx = self.face_dir * speed * 1.4          # 공중에서는 조금 더 멀리 날아가 발판에 닿는다
        elif not self._hazard_ahead() and (self._floor_ahead() or dy < -100):   # W-E: 함정 앞에서는 아래층으로 내려가려 해도 멈춘다
            self.vx = self.face_dir * speed
        else:
            self.vx = 0.0

    def _pick_move(self, d, dy):
        """거리에 맞는 기술 하나를 가중치로 고른다. 첫 공격은 기본기(목록의 첫 기술)."""
        s = self.stats
        if abs(dy) >= s['reach_dy']:
            return None
        moves = s.get('moves', [('swing', 1)])
        ok = []
        for name, weight in moves:
            m = MOVES[name]
            reach = s['attack_range'] if m['range'] is None else m['range']
            if m['gap'] < d <= reach or (m['gap'] == 0 and d <= reach):
                if not getattr(self, 'BOSS', False):        # E1: 벽 너머로 곧게 던지지 않는다 (포물선이 넘어가면 그것만)
                    if name in ('lunge', 'bash') and self._ally_near(1 if self.player.x >= self.x else -1) is not None:
                        continue                            # 붙어 선 동료 쪽으로는 내딛지 않는다
                    if name == 'pounce' and self._landing_x() is None:
                        continue                            # 주인공 양옆 내릴 자리에 동료가 다 있다
                    if name in ('throw', 'volley') and not self._throw_clear():
                        continue
                    if name == 'lob' and not self._lob_clear():
                        continue
                ok.append((name, weight))
        if self.attacks == 0:                             # 첫 공격은 기본기만: 처음 보는 적도 읽을 수 있다
            ok = [(n, w) for n, w in ok if n == moves[0][0]]
        if not ok:
            return None
        total = sum(w for _, w in ok)
        r = self.rng.uniform(0, total)
        for name, weight in ok:
            r -= weight
            if r <= 0:
                return name
        return ok[-1][0]

    # ----- 겹치지 않기 (v8 6일 차 적 다듬기) -----
    def _spacing(self, other):
        """둘이 떨어져 서는 거리: 두 몸 너비 평균의 ENEMY_SPACING배."""
        return (self.hb_w + other.hb_w) / 2 * config.ENEMY_SPACING

    def _neighbors(self):
        """같은 바닥에 서 있는 다른 땅 적들."""
        for o in game_world.world[game_world.LAYER_ENEMY]:
            if (o is self or not isinstance(o, Enemy) or not o.alive or not o.SPREAD or not o.on_ground
                    or abs(o.y - self.y) >= 40):
                continue
            yield o

    def _standing(self):
        return self.on_ground and self.state in ('IDLE', 'CHASE', 'ATTACK', 'OPEN') and abs(self.vx) < 1.0

    def _busy_ally(self, direction):
        """direction 쪽에 바로 붙은 동료가 공격 중이거나 빈틈·경직이라 비키지 않는가 (서성이다 그 몸에 걸어 들어가지 않는다).
        기다리며 서성이는 동료끼리는 서로 밀려나므로(_spread) 돌아서지 않는다 (무리 속에서 갇혀 멈추지 않게)."""
        o = self._ally_near(direction)
        return o is not None and o.state in ('ATTACK', 'OPEN', 'HIT')

    def _ally_near(self, direction):
        """direction 쪽(1 오른쪽, -1 왼쪽)에 바로 붙어 선 동료 (없으면 None)."""
        for o in self._neighbors():
            d = (o.x - self.x) * direction
            if 0 < d < self._spacing(o) + 12 or (d == 0 and id(o) < id(self)):   # 같은 자리면 한쪽만 기다린다
                return o
        return None

    def _ally_ahead(self):
        """플레이어 쪽 바로 앞에 붙은 근접 동료 (없으면 None): 그 뒤에서 기다리면 한 덩어리로 겹쳐 걷지 않는다.
        먼 데 선 투척병·무당(거리를 두는 적)은 지나간다."""
        o = self._ally_near(self.face_dir)
        if o is None or o.stats.get('approach') or o.stats.get('keep_away'):
            return None
        return o

    def _spread(self, dt):
        """서 있는 적끼리 겹쳐 있으면 서로 밀려난다 (자리만 옮긴다: 벽에 막히고 낭떠러지로는 밀리지 않는다)."""
        if not self.SPREAD or not self.alive or not self._standing():
            return
        push = 0.0
        for o in self._neighbors():
            gap = self._spacing(o)
            dx = self.x - o.x
            if abs(dx) >= gap or not o._standing():
                continue
            side = (1 if dx > 0 else -1) if dx != 0 else (1 if id(self) > id(o) else -1)
            push += side * min(config.ENEMY_SPREAD_SPEED * dt, (gap - abs(dx)) / 2)
        if push and self._floor_ahead(1 if push > 0 else -1):
            self.x += push
            self._resolve_x(push)

    def _floor_ahead(self, direction=None):
        direction = direction or self.face_dir
        ahead_x = self.x + direction * (self.hb_w / 2 + 6)
        if self.room.tile_at_world(ahead_x, self.y + 6) == room_module.SPIKE:  # 가시로는 걸어 들어가지 않는다
            return False
        if self._hazard_ahead(direction):                     # W-E: 분출 중(예고 포함)인 증기·레이저 빛줄기로도
            return False
        below = self.room.tile_at_world(ahead_x, self.y - 4)
        return below in (room_module.SOLID, room_module.ONEWAY)

    # ----- W-E 함정 (2026-11-29): 적도 가시·증기·레이저에 다친다. 스스로는 들어가지 않는다 -----
    def _hazard_ahead(self, direction=None):
        """바로 앞(몸 앞 끝에서 HAZARD_LOOKAHEAD)에 가시나 켜진 장치가 있는가."""
        direction = direction or self.face_dir
        x = self.x + direction * (self.hb_w / 2 + config.HAZARD_LOOKAHEAD)
        if room_module.SPIKE in (self.room.tile_at_world(x, self.y + 6), self.room.tile_at_world(x, self.y - 4)):
            return True                                       # 발 높이의 가시, 바닥에 박힌 가시 구덩이
        import devices
        return devices.hazard_at(x, self.y, self.y + self.hb_h)

    def _path_safe(self, x0, x1):
        """x0에서 x1까지 발 높이에 가시·켜진 장치가 없는가 (뛰어 넘어가는 길)."""
        import devices
        step = 20 if x1 >= x0 else -20
        x = x0
        while (x - x1) * step < 0:
            x += step
            if (room_module.SPIKE in (self.room.tile_at_world(x, self.y + 6), self.room.tile_at_world(x, self.y - 4))
                    or devices.hazard_at(x, self.y, self.y + self.hb_h)):
                return False
        return True

    def _on_spikes(self):
        """몸 아래쪽이 가시 타일의 찌르는 부분(아래 SPIKE_HEIGHT)에 들어와 있는가."""
        room = self.room
        left, bottom, right, _top = self.rect()
        row = room.row_of(bottom + 1)
        if bottom >= room.tile_bottom(row) + config.SPIKE_HEIGHT:
            return False
        for col in range(int(left // config.TILE), int((right - 1e-6) // config.TILE) + 1):
            if room.tile_at(col, row) == room_module.SPIKE:
                return True
        return False

    def _safe_side(self):
        """가시에서 벗어나는 가까운 쪽 (1 오른쪽 / -1 왼쪽)."""
        row = self.room.row_of(self.y + 1)
        col = int(self.x // config.TILE)
        for k in range(1, self.room.cols):
            for d in ((1, -1) if self.face_dir < 0 else (-1, 1)):    # 같은 거리면 등 뒤로 (플레이어 쪽으로 튀어 오지 않게)
                if self.room.tile_at(col + d * k, row) not in (room_module.SPIKE, room_module.SOLID):
                    return d
        return -self.face_dir

    def trap_damage(self, damage):
        """함정 피해 (보스는 받지 않는다). 쓰러지면 주인공이 쓰러뜨린 것으로 친다(처치 게이지). 쓰러졌으면 True."""
        if not self.alive or getattr(self, 'BOSS', False):
            return False
        killed = self.take_damage(damage)
        if killed:
            p = self.player
            if p is not None and p.state != 'DEAD':
                p.gauge.add(p.kill_gain(), 'kill')
            effects.add_trauma(config.SHAKE_KILL)
        return killed

    def _check_spikes(self, dt):
        self.trap_cool = max(0.0, self.trap_cool - dt)
        if self.spiked and self.on_ground:
            self.spiked = False
        if (self.trap_cool > 0 or not self.alive or self.FLOATS or getattr(self, 'BOSS', False)
                or self.room is None or not self._on_spikes()):
            return
        self.trap_cool = config.ENEMY_TRAP_COOL
        side = self._safe_side()
        effects.spawn('puff', self.x, self.y + 10, duration=0.3)
        assets.play_new('enemy_trap_spike')                   # W-F: 가시에 찔림 (재질 소리와 겹친다. 예전 묶음은 재질 소리만)
        if self.trap_damage(config.ENEMY_SPIKE_DAMAGE):
            return
        self.vy = config.ENEMY_SPIKE_BOUNCE                   # 찔려 튕겨 오르며 가시 밖(가까운 쪽)으로 밀려난다
        self.on_ground = False
        self.vx = side * config.ENEMY_SPIKE_PUSH
        self.spiked = True

    def _floor_behind(self, far=False):
        if not far:
            return self._floor_ahead(-self.face_dir)
        x = self.x - self.face_dir * (self.hb_w / 2 + 100)
        d = -self.face_dir
        open_way = all(self.room.tile_at_world(self.x + d * k, self.y + h) != room_module.SOLID   # E1: 사이에 벽·기둥이 없다
                       for k in range(int(self.hb_w / 2) + 4, int(self.hb_w / 2) + 104, 20) for h in (30, self.hb_h * 0.6))
        crowd = any(abs(o.x - x) < self._spacing(o) for o in self._neighbors())   # E1-fix: 내릴 자리에 동료가 서 있다
        return (open_way and not crowd and self.room.tile_at_world(x, self.y - 4) in (room_module.SOLID, room_module.ONEWAY)
                and self.room.tile_at_world(x, self.y + 30) != room_module.SOLID
                and self._path_safe(self.x, x))                    # W-E: 뛰어 넘어가는 길·떨어지는 자리에 함정이 없다

    # ----- 공격 -----
    def on_attack_start(self):
        if self.kind in config.ENEMY_WINDUP_SOUND:          # 공격 예고 소리 (11/21 계획 1-7): 소리로도 피할 때를 안다
            assets.play_sound(config.ENEMY_WINDUP_SOUND[self.kind])
        self.attack_time = 0.0
        self.struck = False
        self.hits_done = 0
        self.contact_hit = False
        self.vx = 0.0
        if self.player.x != self.x:
            self.face_dir = 1 if self.player.x > self.x else -1
        if self.move == 'quake':
            self.quake_at = self._quake_spot()

    def on_attack_end(self):
        self.pounce_land = None
        self.attacks += 1
        self.retreat_left = self.stats.get('retreat', 0.0)

    def _do_attack(self, dt):
        s = self.stats
        self.attack_time += dt
        windup, active = self._windup_time(), self._active_time()
        t = self.attack_time
        if t < windup:
            if self.on_ground:
                self.vx = 0.0
            return
        getattr(self, '_move_' + self.move)(t - windup)
        if self.attack_time >= windup + active and (self.on_ground or self.attack_time > windup + active + 1.0):
            self.vx = 0.0
            self.finish_attack()

    def opening(self):
        """공격 뒤 빈틈의 길이(초)."""
        return self.stats.get('opening', config.ENEMY_OPENING)

    def finish_attack(self):
        """공격을 마친다: 쿨다운을 정하고 빈틈(OPEN)에 들어선다. 빈틈은 쿨다운 안에서 흐른다 (공격 사이 시간은 그대로)."""
        self.cooldown = self.stats['cooldown'] * self.rng.uniform(0.85, 1.2)
        self.open_left = min(self.opening(), self.cooldown)
        if self.open_left > 0:
            self.open_up()
        else:
            self.recover()

    def _do_open(self, dt):
        """빈틈: 돌아서지도 공격하지도 않고 서 있는다. 끝나면 쫓기로 (치고 빠지는 적은 그때 물러난다)."""
        self.open_left -= dt
        if self.FLOATS:
            self.vx *= max(0.0, 1.0 - 8.0 * dt)
            self.vy *= max(0.0, 1.0 - 8.0 * dt)
        elif self.on_ground:
            self.vx = 0.0
        if self.open_left <= 0:
            self.open_left = 0.0
            self.retreat_left = self.stats.get('retreat', 0.0)
            self.close_open()

    # 기술마다 예고가 끝난 뒤 시간(after)으로 움직인다
    def _move_swing(self, after):
        self.vx = 0.0
        if not self.struck:
            self.struck = True
            self._melee()

    _move_bite = _move_swing

    def _move_combo(self, after):
        self.vx = 0.0
        if self.hits_done == 0:
            self.struck = True
            self.hits_done = 1
            self._melee()
        elif self.hits_done == 1 and after >= COMBO_GAP:
            self.hits_done = 2
            self._melee()

    def _move_lunge(self, after):
        """달려들며 치기: 한 걸음 크게 내딛고 그 끝에서 친다."""
        if after < 0.18:
            ok = self._floor_ahead() and (getattr(self, 'BOSS', False) or self._ally_near(self.face_dir) is None)
            self.vx = self.face_dir * self.stats.get('lunge_speed', 520.0) if ok else 0.0   # 함정·붙은 동료 앞에서는 내딛지 않는다
        else:
            self.vx *= 0.8
            if not self.struck:
                self.struck = True
                self._melee()

    def _move_pounce(self, after):
        """덮치기: 플레이어 쪽으로 낮게 뛰어들고, 날아가는 동안 몸이 닿으면 피해."""
        if not self.struck:
            self.struck = True
            dx = self.player.x - self.x
            if not getattr(self, 'BOSS', False):
                land = self._landing_x()                    # E1 3부: 주인공 옆의 빈자리에 내린다 (동료 위에 겹쳐 내리지 않는다)
                if land is not None:
                    dx = land - self.x
                    self.pounce_land = (land, self.y)
                else:
                    dx = 0.0                                # 그새 양옆이 찼다: 제자리에서 뛴다
            self.vy = POUNCE_VY
            air = 2 * POUNCE_VY / config.GRAVITY               # 같은 높이에 떨어질 때까지의 체공 시간
            self.vx = max(-POUNCE_MAX_VX, min(POUNCE_MAX_VX, dx / air))
            if not self._path_safe(self.x, self.x + self.vx * air):    # W-E: 함정 위로는 덮치지 않는다
                self.vx = 0.0
            assets.play_sound('dash')
            return
        if not self.on_ground:
            self._contact(self.stats['damage'])
        elif after > 0.1:
            self.vx = 0.0

    def _move_heavy(self, after):
        """내려찍기: 큰 한 방과 양옆으로 짧게 퍼지는 충격파."""
        self.vx = 0.0
        if not self.struck:
            self.struck = True
            self._melee(extra=35)
            effects.add_trauma(0.35)
            effects.spawn('quake-blast', self.x + self.face_dir * 60, self.y, duration=0.4)
            for d in (-1, 1):
                game_world.add_object(
                    projectile.Shockwave(self.x + d * 50, self.y, d, 430.0, self.stats.get('wave_damage', 8), self._hit_gauge(),
                                         self.room, self.player, life=0.55, owner=self), game_world.LAYER_EFFECT)

    def _move_bash(self, after):
        """방패 돌진: 앞으로 짧게 달려 부딪친다. 벽이나 낭떠러지에서 멈춘다."""
        if not self.struck:
            self.struck = True
            assets.play_sound('dash')
        if after < self._active_time() - 0.1 and self._floor_ahead():
            self.vx = self.face_dir * self.stats.get('bash_speed', 640.0)
            self._contact(self.stats['damage'])
        else:
            self.vx = 0.0

    def _move_throw(self, after):
        self.vx = 0.0
        if not self.struck:
            self.struck = True
            self._throw_scrap()

    def _move_volley(self, after):
        self.vx = 0.0
        while self.hits_done < 3 and after >= self.hits_done * VOLLEY_GAP:
            self.struck = True
            self.hits_done += 1
            self._throw_scrap()

    def _move_lob(self, after):
        """포물선으로 던지기: 플레이어가 서 있는 자리에 떨어지도록 높이 던진다 (낮은 엄폐물 너머로 넘어온다)."""
        self._lob_at(projectile.LOB_TIME, self.stats['damage'])

    def _lob_at(self, t, damage):
        """주인공 몸 가운데에 t초 뒤 떨어지는 포물선 고철을 던진다."""
        self.vx = 0.0
        if self.struck:
            return
        self.struck = True
        assets.play_sound('throw')
        sx, sy = self.x + self.face_dir * 30, self.y + self.hb_h * 0.8
        px, py = self.player.center
        g = projectile.LOB_GRAVITY
        game_world.add_object(projectile.Lob(sx, sy, (px - sx) / t, (py - sy + 0.5 * g * t * t) / t,
                                             damage, self.room, self.player), game_world.LAYER_EFFECT)

    def _throw_scrap(self):
        s = self.stats
        assets.play_sound('throw')
        game_world.add_object(
            projectile.Scrap(self.x + self.face_dir * 30, self.y + self.hb_h * 0.62, self.face_dir,
                             s['projectile_speed'], s['damage'], self.room, self.player),
            game_world.LAYER_EFFECT)

    def _melee(self, extra=0):
        """앞쪽 박스가 플레이어와 겹치면 맞는다."""
        s = self.stats
        reach_x0 = self.x + self.face_dir * self.hb_w / 2
        reach_x1 = reach_x0 + self.face_dir * (s['attack_range'] - self.hb_w / 2 + 25 + extra)
        box = (min(reach_x0, reach_x1), self.y, max(reach_x0, reach_x1), self.y + self.hb_h)
        effects.spawn('hit-normal', (reach_x0 + reach_x1) / 2, self.y + self.hb_h * 0.55,
                      flip=self.face_dir < 0, duration=0.2)
        if self._player_alive() and projectile.overlap(box, self.player.rect()):
            self.player.take_hit(s['damage'], gauge_delta=self._hit_gauge(), source=self)

    def _hit_gauge(self):
        """맞힐 때 take_hit에 넘길 게이지 변화. 사냥개·간수는 최종 변화(ENEMY_NET_GAUGE)에서 피격 기본 손실을 뺀 값 (E1 4부)."""
        net = config.ENEMY_NET_GAUGE.get(self.kind) if config.ENEMY_NET_GAUGE_ON and not getattr(self, 'BOSS', False) else None
        if net is None:
            return self.stats['gain_on_hit']
        return projectile._gauge_delta(net)

    def _contact(self, damage):
        """몸통 박치기: 이번 기술에서 한 번만 맞힌다."""
        if self.contact_hit or not self._player_alive():
            return
        if projectile.overlap(self.rect(), self.player.rect()):
            self.contact_hit = True
            self.player.take_hit(damage, gauge_delta=self._hit_gauge(), source=self)

    def _strike(self):
        """기본 타격 (보스의 휘두르기도 이것을 쓴다)."""
        self._melee()

    def _wall_bounce(self, vx):
        """떠서 날아가다 벽에 부딪혔다: 피해를 받고 반대로 튕긴다 (한 번 뜬 동안 한 번)."""
        self.wall_bounced = True                          # 튕겨 나오는 동안에도 날아가는 중이다 (천천히 줄며 떨어진다)
        side = 1 if vx > 0 else -1
        cx, cy = self.center
        effects.spawn_impact(cx + side * self.hb_w / 2, cy, -vx, 0, 8, (235, 245, 255), big=True)
        effects.add_trauma(config.SHAKE_HIT * 1.5)
        effects.add_kick(side, 0, config.KICK_BIG)
        assets.play_sound('impact_pipe_heavy')
        self.vx = -vx * config.WALL_BOUNCE_BACK
        self.vy = max(self.vy, 240.0)
        self.take_damage(config.WALL_BOUNCE_DAMAGE)

    def _do_hit(self, dt):
        self.hit_left -= dt
        if self.spiked and not self.on_ground:            # W-E: 가시에 튕겨 나가는 중 (땅에 닿을 때까지)
            self.hit_left = max(self.hit_left, 0.05)
            return
        if self.blown and not self.on_ground:
            self.vx *= max(0.0, 1.0 - config.BLOW_DRAG * dt)   # 날아가는 중: 천천히 줄고, 닿을 때까지 경직이 풀리지 않는다
            self.hit_left = max(self.hit_left, 0.05)
            return
        self.vx *= max(0.0, 1.0 - 9.0 * dt)  # 밀려나다 멈춘다
        if self.hit_left <= 0:
            self.vx = 0.0
            self.stagger_guard = self.stats.get('stagger_guard', config.ENEMY_STAGGER_GUARD)
            self.recover_hit()

    def _do_dead(self, dt):
        self.vx = 0.0

    # ----- 그리기 -----
    def _body_frame(self):
        """지금 상태에 맞는 동작 프레임 (접두어, 번호). 해당 동작 그림이 없는 적이나 상태는 (None, 0) = 대기 그림 한 장."""
        frames = self.stats.get('frames', {})
        if self.state == 'HIT' and 'hurt' in frames:              # 움찔(1) -> 뒤로 더 젖혀 비틀(2) (Codex T25)
            name = frames['hurt']
            return name, 1 if self.hit_left > 0.09 or sprites.count(name) < 2 else 2
        if self.state == 'ATTACK' and 'attack' in frames:
            name = frames.get(MOVE_ART.get(self.move, self.move), frames['attack'])     # 기술 전용 그림 (간수 내려찍기·방패 돌진, 사냥개 덮치기)
            return name, min(self._attack_frame(), sprites.count(name))
        if self.state == 'OPEN' and 'attack' in frames:          # 빈틈: 회수 자세(3)를 붙든다. 두 장짜리는 웅크림(1)
            name = frames.get(MOVE_ART.get(self.move, self.move), frames['attack'])
            return name, 3 if sprites.count(name) >= 3 else 1
        moving = self.state in ('CHASE', 'IDLE') and self.on_ground and self.vx != 0
        if moving and 'back' in frames and self.vx * self.face_dir < 0:    # 본 쪽과 반대로 움직이면 뒷걸음 그림 (투척병)
            return frames['back'], int(self.walk_phase) % sprites.count(frames['back']) + 1
        if moving and 'walk' in frames:
            count = sprites.count(frames['walk'])
            return frames['walk'], int(self.walk_phase) % count + 1
        return None, 0

    def _draw_telegraph(self):
        """강한 기술 예고: 머리 위에 깜빡이는 '!', 돌진 기술은 바닥에 가는 방향으로 흐르는 띠 (E1: 구운 시트, src/enemy_fx.py)."""
        move = self.telegraph()
        if move is None:
            return
        import enemy_fx
        big = getattr(self, 'BOSS', False) or self.hb_h >= 150
        enemy_fx.draw_bang(self.x, self.y + self.hb_h + (40 if big else 34), self.attack_time, big)
        length = config.RUSH_MOVES.get(move)
        if length:
            k = min(1.0, self.attack_time / max(0.05, self._windup_time()))   # 예고가 끝날수록 길어진다
            enemy_fx.draw_rush(self.x + self.face_dir * self.hb_w / 2, self.y, length * k, self.face_dir, self.attack_time)
        if move == 'quake' and self.quake_at is not None:               # 울림 찍기: 위층 바닥에 충격파가 달릴 길을 양쪽으로
            k = min(1.0, self.attack_time / max(0.05, self._windup_time()))
            qx, qy = self.quake_at
            for d in (-1, 1):
                enemy_fx.draw_rush(qx + d * 30, qy, 430.0 * config.QUAKE_WAVE_LIFE * k, d, self.attack_time)

    def _attack_frame(self):
        """공격 동작의 프레임 번호. 1 예고(당김), 2 타격, 3 회수. 두 장짜리(덮치기·돌진)는 1 웅크림, 2 뛰어듦."""
        t = self.attack_time
        windup = self._windup_time()
        if t < windup:
            return 1                                            # 예고: 팔을 뒤로 뺀다
        after = t - windup
        if self.move == 'pounce':
            return 2 if not self.on_ground else 1               # 나는 동안 앞발을 뻗고, 내려앉으면 다시 웅크린다
        if self.move == 'bash':
            return 2
        if self.move == 'combo':                                # 두 번 치기: 타격 -> 다시 당김 -> 타격
            if after < COMBO_GAP * 0.55:
                return 2
            if after < COMBO_GAP:
                return 1
            return 2 if after < COMBO_GAP + 0.12 else 3
        if self.move == 'volley':
            k = after % VOLLEY_GAP
            return 2 if k < VOLLEY_GAP * 0.6 and after < VOLLEY_GAP * 3 else 3
        if self.move == 'lunge' and after < 0.18:
            return 1                                            # 내딛는 동안은 당긴 채로
        return 2 if after < self._active_time() * 0.6 else 3

    def _pose_offset(self, name):
        """그림 한 장으로 움직이는 적(걷기 그림 없음)에게 주는 몸짓: 걸을 때 출렁임, 예고 때 몸을 뒤로 젖힘, 타격 때 앞으로."""
        dx = dy = 0
        if self.state == 'ATTACK':
            windup = self._windup_time()
            if self.attack_time < windup:
                k = min(1.0, self.attack_time / max(windup, 0.01))
                dx = -int(round(5 * k))                         # 예고: 점점 뒤로 젖힌다
                if name is None:
                    dy = int(round(2 * k))
            elif self.attack_time < windup + 0.1:
                dx = 6                                           # 타격 순간 앞으로
        elif name is None and self.state in ('CHASE', 'IDLE') and self.on_ground and self.vx != 0:
            dy = int(round(abs(math.sin(self.walk_phase * math.pi)) * 4))   # 걸음마다 몸이 출렁인다
        return dx * self.face_dir, dy

    def _tint(self):
        if self.flash > 0:
            return (255, 90, 90)                          # 맞은 순간 붉게
        if self.state == 'OPEN':
            return config.ENEMY_OPENING_TINT               # 빈틈: 숨 고르는 푸른 회색 (지금 치면 된다)
        return None

    def draw(self):
        name, n = self._body_frame()
        dx, dy = self._pose_offset(name)
        if getattr(self, 'flash', 0) > 0:                 # 맞은 순간 좌우로 떤다 (11/21 타격감: 맞은 게 확실히 보이게)
            dx += 4 if int(self.flash * 120) % 2 else -4
        if name is None:                                  # 동작 그림이 없으면 정지 그림 한 장
            name = self.stats['sprite']
        if self.elite:                                    # 정예: 수식어 색 테두리 (그림 뒤에 색을 더해 네 방향으로)
            sprites.draw_glow(name, n, self.x + dx, self.y + dy, self.face_dir, self.elite_color())
        elif self.shield > 0:                             # 무당의 보호막: 하늘색 테두리 (깜빡이다 깨진다)
            sprites.draw_glow(name, n, self.x + dx, self.y + dy, self.face_dir, config.SHIELD_COLOR, width=3, alpha=0.9)
        else:                                             # 모든 적: 얇은 옅은 테두리 (11/22)
            sprites.draw_glow(name, n, self.x + dx, self.y + dy, self.face_dir, config.ENEMY_OUTLINE, width=2, alpha=0.55)
        wu = self.windup()
        if wu is not None:                                # N1: 예고는 몸 전체 깜빡임 대신 노란 테두리 빛 (진행할수록 진하게)
            import warn_fx
            sprites.draw_glow(name, n, self.x + dx, self.y + dy, self.face_dir, config.FALL_WARN_COLOR, width=3,
                              alpha=0.9 * warn_fx.outline_alpha(*wu))
        self._draw_telegraph()
        sprites.draw(name, n, self.x + dx, self.y + dy, self.face_dir, self._tint())
        if wu is not None:                                # 시작·잠김의 짧은 흰 번쩍임 두 번 + 손·무기 끝에 맺히는 기운
            warn_fx.body(self, name, n, self.x + dx, self.y + dy, *wu)
        if self.white_flash():                            # 맞은 순간: 그림 위에 흰색을 더해 하얗게
            sprites.draw_white(name, n, self.x + dx, self.y + dy, self.face_dir)
        if self.hp < self.max_hp:
            self._draw_hp_bar()
        if self.elite:                                    # 정예 이름은 늘 (체력 바 위)
            assets.draw_text(self.x, self.y + self.hb_h + 46, self.elite_label(), self.elite_color(), center=True, small=True)
        if config.DEBUG:
            from pico2d import draw_rectangle
            left, bottom, right, top = self.rect()
            draw_rectangle(left, bottom, right, top, 255, 160, 0)
            assets.draw_text(self.x, top + 27, f'{self.kind} {self.state} {self.move} {int(self.hp)}', (255, 200, 120),
                             small=True, center=True)

    def _draw_hp_bar(self):
        w, h = 96, 12
        left = self.x - w / 2
        bottom = self.y + self.hb_h + 14
        assets.draw_rect_image(assets.image('placeholder/px_black.png'), left - 3, bottom - 3, w + 6, h + 6)
        assets.draw_rect_image(assets.image('placeholder/px_gray.png'), left, bottom, w, h)
        assets.draw_rect_image(assets.image('placeholder/px_red.png'), left, bottom, w * max(0.0, self.hp) / self.max_hp, h)


class Corpse:
    """쓰러진 적 (판정 없음): 쓰러지는 3장 -> 잠깐 누워 있다가 헤이즈 조각으로 흩어지며 사라진다. (Codex T25, 11/21)"""

    def __init__(self, name, x, y, face_dir, vx, stay=None):
        self.name, self.x, self.y, self.face_dir, self.vx = name, x, y, face_dir, vx
        self.stay = config.CORPSE_TIME if stay is None else stay     # 누워 있는 데까지 (보스는 길게)
        self.time = 0.0
        self.burst = False

    def frame(self):
        a, b = config.CORPSE_FRAMES
        n = 1 if self.time < a else 2 if self.time < b else 3
        return self.name, min(n, sprites.count(self.name))         # 두 장짜리(크래셔)는 2에서 머문다

    def holds_reward(self):
        """W-E: 흩어지기 전까지는 방 보상(증강 창)을 기다린다 (src/stage.py). 오래 누워 있는 보스는 쓰러지는 그림이 끝날 때까지만."""
        if self.stay > config.CORPSE_TIME:
            return self.time < config.CORPSE_FRAMES[1] + 0.3
        return not self.burst

    def update(self, dt):
        self.time += dt
        self.x += self.vx * dt
        self.vx *= max(0.0, 1.0 - 9.0 * dt)               # 밀려나던 힘이 줄어든다
        if not self.burst and self.time >= self.stay:
            self.burst = True
            dis = effects.dissolve_sheet(self.name)        # F3-fix: 그 몸의 픽셀이 알갱이로 부서진다 (그림은 이 시트가 이어 그린다)
            if dis:
                effects.spawn(dis, int(self.x), int(self.y), flip=self.face_dir < 0, duration=1.0)
                game_world.remove_object(self)
                return
            effects.spawn('death-burst', self.x, self.y + 20, duration=0.45)
        if self.time >= self.stay + config.CORPSE_FADE:
            game_world.remove_object(self)

    def draw(self):
        name, n = self.frame()
        fade = max(0.0, self.time - self.stay) / config.CORPSE_FADE
        sprites.draw(name, n, int(self.x), int(self.y), self.face_dir, alpha=max(0.0, 1.0 - fade))


class EliteBurst:
    """폭발 정예가 남긴 헤이즈 덩어리: 예고 고리가 ELITE_BURST_DELAY 동안 조여 든 뒤 터진다.
    반지름 안의 플레이어는 피해와 함께 게이지가 오른다(헤이즈가 스며든다). 벽 너머는 닿지 않는다."""

    def __init__(self, x, y, player, floor_y=None):
        self.x, self.y, self.player = x, y, player
        self.floor_y = floor_y                                         # E3: 서 있던 바닥 (그을음 자리). 떠 있던 적이면 None
        self.time = 0.0
        assets.play_sound('warn_high')
        effects.spawn('blast-warn-volatile', int(x) // 2 * 2, int(y) // 2 * 2, duration=config.ELITE_BURST_DELAY)   # E3: 구운 예고

    def update(self, dt):
        self.time += dt
        if self.time < config.ELITE_BURST_DELAY:
            return
        import enemy_fx
        enemy_fx.blast_fx('volatile-blast', self.x, self.y, self.floor_y, color=config.ELITE_MODS['volatile']['color'])   # E3: 주황 + 헤이즈 청록
        assets.play_sound('overload')
        p = self.player
        px, py = p.center
        room = getattr(p, 'room', None)
        if math.hypot(px - self.x, py - self.y) <= config.ELITE_BURST_RADIUS and (
                room is None or not room.line_blocked(self.x, self.y, px, py)):
            p.take_hit(config.ELITE_BURST_DAMAGE, gauge_delta=projectile._gauge_delta(config.ELITE_BURST_NET), source=self)
        game_world.remove_object(self)

    def draw(self):
        pass                                                           # 예고 고리는 blast-warn-volatile 시트가 그린다 (E3, 같은 반경·시간)
