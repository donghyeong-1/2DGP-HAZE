"""보스 크래셔. 일반 적과 같은 몸(Enemy)에 패턴 여러 개를 얹었다. 맞아도 경직되지 않는다(슈퍼 아머).

패턴(기획 3.2 표가 바탕): 휘두르기, 세 번 내리치기(한 걸음씩 다가오며), 내려찍기 충격파(맞으면 게이지 -20% = 기본 -5 + 추가 -15), 돌진,
도약 내려찍기, 발 구르기(천장에서 고철이 떨어진다: 떨어질 자리에 노란 표시가 먼저 깜빡인다, HP 피해만),
헤이즈 증기 분출(바닥에 청록 표시 뒤 증기 기둥이 솟는다: 닿으면 게이지 +12%, 피해 없음).
게이지를 내리는 충격파와 올리는 증기가 섞여 게이지 유지를 어렵게 한다(기획의 '교란 패턴').
**2페이즈(체력 절반 이하)**: 포효하며 붉어지고, 공격 간격이 짧아지며 돌진은 되돌아 한 번 더, 충격파는 두 겹,
떨어지는 고철은 더 많아진다.

고르는 법: 거리에 맞는 패턴들 중 가중치로 고르되 **같은 패턴을 연달아 쓰지 않는다.** 모든 공격 직전에는 노랗게 깜빡여 예고한다.
패턴 사이에는 다가오거나, 너무 붙으면 뒤로 뛰어 물러나거나, 잠깐 멈춰 노려본다.
**플레이어가 기둥·벽 뒤에 숨어 보스에게 닿지 않으면(시야선이 막히면) 보스는 위로 도약해 벽을 넘어 내려찍는다.**
숨어서 일방적으로 때리는 전략을 막는다 (플레이어의 근접 공격도 벽 너머에는 닿지 않는다, weapon.py 시야선).
"""
import random

import assets
import config
import effects
import enemy_fx
import game_world
import projectile
import room as room_module
import sprites
from boss_brain import ABOVE_DY, LAND_LOOKAHEAD, STALL_LIMIT, BossBrain, stand_spot
from enemy import Enemy

MOLTEN = (255, 150, 70)        # E3: 크래셔 땅 강타의 빛 (녹은 쇳물)

PATTERNS = ('smash', 'combo', 'slam', 'charge', 'leap', 'rubble', 'steam', 'toss')
# 같은 높이일 때 거리별 후보와 가중치 (E2: 위·아래·벽 뒤는 _options가 따로 고른다)
NEAR = {'smash': 3, 'combo': 3, 'slam': 1}
MID = {'slam': 3, 'rubble': 2, 'steam': 2, 'leap': 1, 'combo': 1}
FAR = {'charge': 3, 'rubble': 2, 'steam': 2, 'leap': 2, 'slam': 1}
COMBO_HITS = 3
COMBO_GAP = 0.38          # 세 번 내리치기 간격(초). 매번 한 걸음 다가온다
COMBO_STEP_SPEED = 420.0
QUAKE_DELAY = 0.45        # 2페이즈 충격파 두 번째 겹이 나가는 시각(첫 충격파 뒤 초)
RUBBLE_COUNT = (5, 7)     # 떨어지는 고철 수 (1페이즈, 2페이즈)
RUBBLE_SPACING = 170
RUBBLE_DAMAGE = 14
RUBBLE_GAUGE = 0          # 고철은 HP 피해만 (피격 기본 손실 -5는 그대로). 크래셔의 게이지 패턴은 충격파와 증기뿐
STEAM_COUNT = (2, 3)      # 증기 기둥 수 (1페이즈, 2페이즈)
STEAM_SPACING = 230
BACKSTEP_VX, BACKSTEP_VY = 460.0, 760.0
# ----- E2 보스 개편 (2026-12-09) -----
CHARGE_MIN = 300          # 같은 높이에서 이만큼 넘게 떨어져 있고 길이 트였으면 돌진 후보 (예전에는 520 넘게: 방이 그 거리를 잘 안 만들었다)
CHARGE_OVERRUN = 260      # 돌진은 주인공 자리를 이만큼 지나칠 때까지 달린다 (벽에 닿으면 그 전에 멈춘다)
CHARGE_MAX_TIME = 1.25
CRASH_STUN = 1.1          # 벽에 부딪혀 비틀거리는 빈틈(초)
CRASH_DEBRIS = (4, 5)     # 벽에 부딪히면 천장에서 떨어지는 고철 수 (1, 2페이즈)
SLAM_GAP = 2              # 충격파(최종 게이지 -20)는 앞 두 패턴 안에 충격파가 있었으면 고르지 않는다 (게이지로 죽는 판, 조사 10번)
LOW_GAUGE = 35            # 주인공 게이지가 이 아래면 증기 분출(+12) 가중치를 올린다 (게이지를 되찾을 길)
OPEN_SLAM_GAUGE = 40      # 첫 패턴 충격파는 주인공 게이지가 이 이상일 때만 (시작 게이지 30에서 -20이면 9, E2 봇 2차)
LETHAL_SLAM_GAUGE = 25    # 이 이하이면 충격파(최종 -20)를 고르지 않는다 (게이지로 죽는 판, 조사 10번)
HIGH_GAUGE = 60           # 이 위면 증기 가중치를 절반으로 (오버로드로 몰지 않는다)
STEAM_BOOST = 3.0
LEAP_CLEAR = 150          # 높은 곳으로 뛸 때 착지 자리보다 이만큼 더 솟는다(px)
LEAP_LEVEL_APEX = 288     # 같은 높이 도약의 꼭대기 (예전 체공 0.8초와 같다)
LEAP_SPEED_CAP = 900.0
TOSS_DAMAGE = 14          # 고철 던지기 (위 발판의 주인공에게 포물선)
TOSS_SPREAD = 120


class Boss(BossBrain, Enemy):
    BOSS, SPREAD = True, False      # 보스 표시 (weapon.py가 조각 처치·날려 보내기·처형 배율에서 거른다), 비켜 서지 않는다
    title = '크래셔'
    pullable = False               # 사슬에 맞아도 끌려오지 않는다

    def __init__(self, x, y, room, player):
        super().__init__('crasher', x, y, room, player)
        self.pattern = 'slam'
        self.last_pattern = None
        self.count = 0              # 지금까지 쓴 패턴 수
        self.phase = 1
        self.charging = False
        self.charge_hit = False
        self.charges_left = 0       # 2페이즈 돌진: 되돌아 한 번 더
        self.charge_from = x        # 이번 돌진을 시작한 자리
        self.charge_goal = 0.0      # 이번 돌진이 멈출 거리
        self.crash_count = 0        # 벽에 부딪힌 횟수 (기록·테스트)
        self.stun_left = 0.0        # 벽에 부딪혀 비틀거리는 남은 시간 (빈틈)
        self.leaping = False        # 도약 중인가
        self.air_seen = False       # 도약 뒤 땅에서 떨어진 것을 한 번 봤는가 (착지 판정용)
        self.leap_vx = 0.0          # 도약의 가로 속도: 공중에서 벽에 걸려 0이 돼도 다시 준다 (먼저 뜬 뒤 가로로, 계단 교착)
        self.leap_target = None     # 도약 착지 자리 (x, y)
        self.anim_time = 0.0        # 대기 그림을 번갈아 보여 주는 시계
        self.land_left = 0.0        # 도약 착지 자세가 남은 시간
        self.backstep_cd = 0.0      # 뒤로 뛰기 재사용 대기
        self.stare_left = 0.0       # 패턴 사이 멈춰 노려보는 남은 시간
        self.roar_left = 0.0        # 2페이즈로 넘어가며 포효하는 남은 시간
        self.dust_tick = 0.0        # 돌진 먼지 간격
        self.rng = random.Random(7)
        self.brain_init()

    # ----- 패턴 고르기 (E2: 높이·시야·게이지를 본다, boss_brain) -----
    def _charge_lane(self):
        """주인공까지 같은 바닥이 이어지고 벽이 없는가 (돌진이 닿는 길)."""
        if not self.player_level():
            return False
        step = 30 if self.player.x > self.x else -30
        x = self.x
        for _ in range(int(abs(self.player.x - self.x) // 30)):
            x += step
            if self.room.tile_at_world(x, self.y + 40) == room_module.SOLID:
                return False
            if self.room.tile_at_world(x, self.y - 4) not in (room_module.SOLID, room_module.ONEWAY):
                return False
        return True

    def _options(self):
        d, dy = self.rel()
        if self.stall_time >= STALL_LIMIT and self.leap_landing() is not None:
            return {'leap': 1}                                   # 3초 넘게 아무것도 못 했다: 뛰어서 자리를 다시 잡는다
        if dy >= ABOVE_DY:                                       # 발판·기둥 위의 주인공: 그 발판에 떨어지는 고철, 던지기, 뛰어오르기
            opts = {'rubble': 3, 'toss': 3, 'steam': 1}
            if self.leap_landing() is not None:
                opts['leap'] = 3
        elif dy <= -ABOVE_DY:                                    # 보스가 위(기둥·발판): 뛰어내린다
            opts = {'leap': 3, 'rubble': 2, 'toss': 1, 'steam': 1}
        else:
            table = NEAR if d < self.stats['attack_range'] else MID if d <= 520 else FAR
            opts = dict(table)
            if d >= CHARGE_MIN and self._charge_lane():
                opts['charge'] = 3 if d > 520 else 2
            else:
                opts.pop('charge', None)
            if self.sight_blocked():                             # 벽·계단·기둥 뒤: 넘어가거나 위에서 떨어뜨린다
                for k in ('smash', 'combo', 'slam', 'charge'):
                    opts.pop(k, None)
                opts.update(rubble=2, toss=2)
                if self.leap_landing() is not None:
                    opts['leap'] = 4
        if self.phase == 2 and d > self.stats['attack_range']:   # 2페이즈: 방을 쓴다 (고철 기둥·배기 펌프, 11/22)
            import boss_terrain
            if self.pillar_spots():
                opts['pillars'] = 2
            if not any(isinstance(o, boss_terrain.Valve) for o in game_world.world[game_world.LAYER_EFFECT]):
                opts['pump'] = 1
        if 'slam' in self.history[-SLAM_GAP:]:                   # 충격파를 잇달아 쓰지 않는다 (게이지 -20이 겹쳐 순식간에 0)
            opts.pop('slam', None)
        if self.player.gauge.value <= LETHAL_SLAM_GAUGE:         # 충격파 한 번에 바닥나는 게이지: 충격파는 쉰다
            opts.pop('slam', None)
        if self.player.gauge.value < LOW_GAUGE:                  # 게이지가 낮다: 증기(+12)를 자주 뿜는다 (되찾을 길)
            opts['steam'] = max(3.0, opts.get('steam', 0)) * STEAM_BOOST
        elif self.player.gauge.value > HIGH_GAUGE and 'steam' in opts:   # 게이지가 높다: 증기는 드물게 (교란은 남긴다)
            opts['steam'] *= 0.5
        return self._balanced(opts)

    def _reaches(self, name):
        """지금 주인공 자리에 닿는 패턴인가 (안전 자리 검사·가중치 맞추기)."""
        d, dy = self.rel()
        if name in ('smash', 'combo'):
            return abs(dy) < 120 and d < self.stats['attack_range'] + 80 and not self.sight_blocked()
        if name == 'slam':
            return abs(dy) < 60 and not self.sight_blocked()
        if name == 'charge':
            return d >= CHARGE_MIN and self._charge_lane()
        if name == 'leap':
            return self.leap_landing() is not None
        return name in ('rubble', 'toss', 'pillars')          # 위에서 떨어뜨리고 포물선으로 던진다 (증기·펌프는 게이지만)

    def _choose_pattern(self):
        if self.count == 0:                                  # 첫 패턴: 보스가 무엇을 하는지 먼저 보여 준다
            d, dy = self.rel()
            if dy >= ABOVE_DY:
                return 'rubble'
            if self.sight_blocked():
                return 'leap' if self.leap_landing() is not None else 'rubble'
            if d >= self.stats['attack_range'] and self.player.gauge.value >= OPEN_SLAM_GAUGE:
                return 'slam'
            return 'smash' if d < self.stats['attack_range'] + 80 else 'rubble'   # 게이지가 낮으면 충격파로 열지 않는다
        return self._pick(self._options()) or 'rubble'

    # ----- 자리 정하기 -----
    def leap_landing(self):
        """도약 착지 자리: 주인공이 선 바닥에서 몸이 들어가는 곳 (벽·계단 속이 아니다). 갈 곳이 없거나 이미 그 자리면 None."""
        p = self.player
        floor = projectile.floor_below(self.room, p.x, p.y + 30)
        if floor is None:
            return None
        spot = stand_spot(self.room, p.x + (60 if self.x > p.x else -60), floor, self.hb_w, self.hb_h, reach=300, floor_y=floor)
        if spot is None:
            return None
        if abs(spot[0] - self.x) < 90 and abs(spot[1] - self.y) < 30:
            if self.stall_time < STALL_LIMIT:
                return None                                  # 이미 그 자리: 도약은 헛돈다
            side = 1 if self.x > p.x else -1                 # 막혀 서 있다: 주인공 너머로 뛰어 자리를 바꾼다
            spot = stand_spot(self.room, p.x - side * 220, floor, self.hb_w, self.hb_h, reach=200, floor_y=floor)
        return spot

    def pillar_spots(self):
        """2페이즈 고철 기둥을 떨어뜨릴 자리 (x): 주인공 자리와 양옆. 방 안이고 보스 몸 위가 아닌 곳만."""
        import boss_terrain
        out = []
        for ox in (0, -300, 300):
            x = self.player.x + ox
            if not (2 * config.TILE <= x <= self.room.width - 2 * config.TILE) or abs(x - self.x) <= 160:
                continue
            probe = boss_terrain.ScrapPillar(x, self.room, self.player)
            if projectile.overlap(probe.rect(), self.rect()):
                continue
            out.append(x)
        return out

    def _windup(self):
        s = self.stats
        mult = {'smash': 1.0, 'combo': 1.1, 'slam': 1.8, 'charge': 1.6, 'leap': 1.5, 'rubble': 1.4, 'steam': 1.3,
                'pillars': 1.3, 'pump': 1.2, 'toss': 1.3}[self.pattern]
        return s['windup'] * mult * (0.85 if self.phase == 2 else 1.0)

    def _active(self):
        s = self.stats
        return {'smash': s['attack_time'], 'combo': COMBO_GAP * (COMBO_HITS - 1) + 0.25,
                'slam': 0.35 + (QUAKE_DELAY if self.phase == 2 else 0.0), 'charge': CHARGE_MAX_TIME,
                'leap': 0.0, 'rubble': 0.55, 'steam': 0.55, 'pillars': 0.5, 'pump': 0.5, 'toss': 0.4}[self.pattern]

    # 일반 적의 예고·깜빡임 계산이 보스 패턴 시간을 쓰게 한다
    def _windup_time(self):
        return self._windup()

    def _active_time(self):
        return self._active()

    def telegraph(self):
        """N1: 보스는 모든 패턴 예고에 '!' (돌진은 바닥 띠도: config.RUSH_MOVES['charge'])."""
        if self.state == 'ATTACK' and self.attack_time < self._windup_time():
            return self.pattern
        return None

    def warn_point(self):
        """N1: 예고 기운이 맺히는 자리 = 쇠망치 머리(내려칠 것은 머리 위, 휘두를 것은 앞)."""
        if self.windup() is None:
            return None
        up = self.pattern in ('slam', 'leap', 'rubble', 'pillars', 'pump', 'steam')
        return (self.x + self.face_dir * (20 if up else 70), self.y + (self.hb_h + 30 if up else self.hb_h * 0.55))

    # ----- 상태 -----
    def update(self, dt):
        self.backstep_cd = max(0.0, self.backstep_cd - dt)
        self.roar_left = max(0.0, self.roar_left - dt)
        super().update(dt)
        self.brain_tick(dt)
        if self.alive and self.state == 'CHASE' and (self.blocked_time > 0.12 or (
                abs(self.vx) < 1 and self.on_ground and self.distance_x() > self.stats['attack_range'])):
            self._break_pillar_ahead()                    # 고철 기둥이 길을 막으면 부수며 지나간다 (E2)
        self.anim_time += dt
        self.land_left = max(0.0, self.land_left - dt)
        if self.phase == 1 and self.alive and self.hp <= self.max_hp / 2:
            self._enter_phase2()

    def _enter_phase2(self):
        """체력 절반: 포효하며 2페이즈로. 잠깐 멈춰 서서 화면이 흔들린다."""
        self.phase = 2
        self.roar_left = 0.9
        self.cooldown = max(self.cooldown, 1.0)
        assets.play_sound('overload')
        effects.add_trauma(0.8)
        enemy_fx.boss_slam('crasher-stomp', self.x, self.y, power=1.6, color=MOLTEN)   # E3: 일반 가시 별 대신 쇳물 강타 (블러·번쩍임)
        effects.float_text(self.x, self.y + self.hb_h + 80, '분노', (255, 110, 90), big=True, life=1.0)
        import boss_intro
        boss_intro.bark(self, 'phase2')                                   # v8 6일 차: 페이즈 전환 한 줄
        import cut_in
        cut_in.boss_phase(self, 2, '분노')                                # O1: 실루엣 컷인 (위의 것들은 컷인 뒤에 보인다)

    def _do_chase(self, dt):
        s = self.stats
        if self.stun_left > 0:                            # 벽에 부딪혀 비틀거린다 (빈틈: 지금 치면 된다)
            self.stun_left = max(0.0, self.stun_left - dt)
            self.vx = 0.0
            return
        if not self._player_alive() or self.roar_left > 0:
            self.vx = 0.0
            return
        if not self.on_ground:                            # 뒤로 뛰는 중: 날아가는 속도 그대로
            return
        if self.cooldown <= 0:
            self.pattern = self._choose_pattern()
            self.count += 1
            self.vx = 0.0
            self.engage()
            return
        d = self.distance_x()
        speed = s['speed'] * (1.3 if self.phase == 2 else 1.0)
        if self.stare_left > 0:                           # 잠깐 멈춰 노려본다
            self.stare_left -= dt
            self.vx = 0.0
            return
        if d < 170 and self.backstep_cd <= 0 and self.cooldown > 0.3 and self._floor_behind(far=True):
            self.vy, self.vx = BACKSTEP_VY, -self.face_dir * BACKSTEP_VX    # 너무 붙으면 뒤로 뛰어 거리를 벌린다
            self.backstep_cd = 3.5
            effects.spawn('puff', self.x, self.y + 10, duration=0.35)
            return
        if self.rng.random() < dt * 0.25:                 # 가끔 걸음을 멈추고 노려본다 (평균 4초에 한 번)
            self.stare_left = self.rng.uniform(0.3, 0.6)
        self.vx = self.face_dir * speed if d > 150 else 0.0

    def _do_attack(self, dt):
        s = self.stats
        self.attack_time += dt
        windup, active = self._windup(), self._active()
        if self.attack_time < windup:
            self.vx = 0.0                      # 예고 중에는 선 채로 노란 깜빡임
            return
        if self.pattern == 'leap':
            self._leap_step(dt)
            return
        after = self.attack_time - windup
        if not self.struck:
            self.struck = True
            self._begin_active()
        if self.pattern == 'charge':
            self._charge_step(dt)
            if self.state != 'ATTACK':
                return
            if self.attack_time >= windup + active and self.charges_left > 1:
                self._turn_and_charge_again()
                return
        elif self.pattern == 'combo':
            self._combo_step(after)
        elif self.pattern == 'slam' and self.phase == 2 and self.hits_done == 1 and after >= QUAKE_DELAY:
            self.hits_done = 2
            self._shockwaves(speed_mult=1.35)            # 두 번째 겹: 더 빠르다
        else:
            self.vx = 0.0
        if self.attack_time >= windup + active:
            self._finish(s['cooldown'] * (1.4 if self.pattern == 'charge' else 1.0))

    def _finish(self, cd, whiff=None):
        """패턴을 마친다: 헛돌았는지 적어 두고(boss_brain) 쫓기로."""
        self.charging = False
        self.vx = 0.0
        self.last_pattern = self.pattern
        self.note_end(self.pattern, self._whiffed() if whiff is None else whiff)
        self.cooldown = cd * (0.7 if self.phase == 2 else 1.0)
        self.recover()

    def _whiffed(self):
        """근접 패턴이 주인공 근처에도 못 갔다 (높은 발판 아래 헛치기, 조사 4번)."""
        if self.pattern in ('smash', 'combo'):
            d, dy = self.rel()
            return not (abs(dy) < 150 and d < self.stats['attack_range'] + 120)
        return False

    def _begin_active(self):
        s = self.stats
        if self.pattern == 'smash':
            effects.spawn('crasher-swing', int(self.x) // 2 * 2, self.y, flip=self.face_dir < 0, duration=0.32)   # E3: 쇠망치 호 스미어
            self._melee()                      # 앞쪽 휘두르기 (일반 적과 같은 판정)
            enemy_fx.heavy_blur(self.x + self.face_dir * 130, self.y + 60, MOLTEN, strength=0.3, life=0.16, reach=200)
        elif self.pattern == 'combo':
            self.hits_done = 0
        elif self.pattern == 'slam':
            self.hits_done = 1
            assets.play_sound('overload')
            effects.add_trauma(0.7)
            enemy_fx.boss_slam('crasher-stomp', self.x, self.y, power=1.6, color=MOLTEN)   # E3
            self._shockwaves()
        elif self.pattern == 'rubble':
            self._stomp_rubble()
        elif self.pattern == 'steam':
            self._vent_steam()
        elif self.pattern == 'pillars':
            self._drop_pillars()
        elif self.pattern == 'pump':
            self._start_pump()
        elif self.pattern == 'toss':
            self._toss_scrap()
        else:
            self._start_charge()

    def _drop_pillars(self):
        """2페이즈 고철 기둥: 플레이어 자리와 양옆에 기둥이 떨어진다. 박힌 기둥은 올라설 발판이 되고 잠시 뒤 무너진다."""
        import boss_terrain
        assets.play_sound('overload')
        effects.add_trauma(0.4)
        for x in self.pillar_spots():
            game_world.add_object(boss_terrain.ScrapPillar(x, self.room, self.player), game_world.LAYER_EFFECT)

    def _start_pump(self):
        """2페이즈 배기 펌프: 방이 짙어져 게이지가 오른다. 플레이어에게서 먼 쪽 벽의 밸브를 F로 잠그면 멈춘다
        (방을 가로질러 가야 한다)."""
        import boss_terrain
        far_left = self.player.x > self.room.width / 2
        x = 2.5 * config.TILE if far_left else self.room.width - 2.5 * config.TILE
        game_world.add_object(boss_terrain.Valve(self.room, self.player, x), game_world.LAYER_EFFECT)
        effects.float_text(self.x, self.y + self.hb_h + 80, '배기 가동', (150, 230, 255), big=True, life=1.0)
        assets.play_sound('enhance')

    def _shockwaves(self, speed_mult=1.0):
        s = self.stats
        # E2: 게이지 깎기는 게이지가 넉넉할 때만 (낮으면 피해만). 도약 착지 충격파 한 번에 0% 문턱까지 떨어지던 것을 막는다
        drain = s['wave_gauge'] if self.player.gauge.value >= OPEN_SLAM_GAUGE else 0
        for d in (-1, 1):                  # 좌우로 바닥 충격파. 게이지를 깎는 충격파라 보라 그림 (E2, 간수·문지기의 불길과 다르다)
            game_world.add_object(
                projectile.Shockwave(self.x + d * 70, self.y, d, s['wave_speed'] * speed_mult, s['wave_damage'],
                                     drain, self.room, self.player, owner=self, sheet='shockwave-drain' if drain else 'shockwave',
                                     ledge_stop=True), game_world.LAYER_EFFECT)

    def _combo_step(self, after):
        """세 번 내리치기: 매번 한 걸음 다가가 내리친다. 마지막 한 방이 가장 크다."""
        k = min(COMBO_HITS - 1, int(after / COMBO_GAP))
        local = after - k * COMBO_GAP
        if self.hits_done <= k:
            self.vx = self.face_dir * COMBO_STEP_SPEED if local < 0.1 and self._floor_ahead() else 0.0
            if local >= 0.1:
                self.hits_done = k + 1
                extra = 20 if k == COMBO_HITS - 1 else 0
                self._melee(extra=extra, fx=None)
                # E3: 판정 상자 가운데에 (예전엔 몸에서 attack_range x 0.7 자리라 바닥 불길이 상자 밖으로 35px쯤 나갔다)
                hx = self.x + self.face_dir * (self.hb_w / 2 + (self.stats['attack_range'] - self.hb_w / 2 + 25 + extra) / 2)
                effects.spawn('crasher-swing-s', int(self.x) // 2 * 2, self.y, flip=self.face_dir < 0, duration=0.28)   # E3: 망치 호
                effects.spawn(f'crasher-slam-{k + 1}', int(hx) // 2 * 2, self.y, flip=self.face_dir < 0)   # 한 방마다 커진다, 마지막은 바닥 균열
                if k == COMBO_HITS - 1:
                    enemy_fx.heavy_blur(hx, self.y + 60, MOLTEN, strength=0.45, life=0.2, reach=240)
                effects.add_trauma(0.25 + 0.15 * k)
                assets.play_sound('hit' if k < COMBO_HITS - 1 else 'hit_boss_metal')
                if k == COMBO_HITS - 1:
                    assets.play_sound('overload')
        else:
            self.vx = 0.0

    def _stomp_rubble(self):
        """발 구르기: 플레이어가 선 자리와 그 양옆에 고철이 차례로 떨어진다. 바닥에 표시가 먼저 깜빡인다."""
        assets.play_sound('overload')
        effects.add_trauma(0.5)
        enemy_fx.boss_slam('crasher-stomp', self.x, self.y, power=1.6, color=MOLTEN, blur=0.35)   # E3: 발 구르기
        count = RUBBLE_COUNT[self.phase - 1]
        px = self.player.x
        offsets = [0]
        for i in range(1, count):
            offsets.append(((i + 1) // 2) * RUBBLE_SPACING * (1 if i % 2 else -1))
        for i, ox in enumerate(offsets):
            x = px + ox + self.rng.uniform(-25, 25)
            if not (60 <= x <= self.room.width - 60):
                continue
            floor = projectile.floor_below(self.room, x, self.player.y + 30)
            if floor is None:
                continue
            game_world.add_object(projectile.Debris(x, floor, 0.12 * i, RUBBLE_DAMAGE, RUBBLE_GAUGE,
                                                    self.room, self.player), game_world.LAYER_EFFECT)

    def _vent_steam(self):
        """헤이즈 증기 분출: 플레이어 자리와 옆에 증기 기둥이 솟는다 (2페이즈는 양옆까지 세 줄기)."""
        effects.add_trauma(0.3)
        effects.spawn('haze-blast', self.x, self.y + 60, duration=0.5)
        count = STEAM_COUNT[self.phase - 1]
        px = self.player.x
        side = 1 if self.rng.random() < 0.5 else -1
        offsets = [0, side * STEAM_SPACING, -side * STEAM_SPACING][:count]
        for i, ox in enumerate(offsets):
            x = min(max(px + ox, 60), self.room.width - 60)
            floor = projectile.floor_below(self.room, x, self.player.y + 30)
            if floor is None:
                continue
            game_world.add_object(projectile.SteamVent(x, floor, 0.1 * i, config.STEAM_GAUGE, self.room, self.player),
                                  game_world.LAYER_EFFECT)

    def _turn_and_charge_again(self):
        """2페이즈 돌진: 끝에서 돌아서서 짧게 예고하고 한 번 더 달린다."""
        self.charges_left -= 1
        self.charging = False
        self.vx = 0.0
        if self.player.x != self.x:
            self.face_dir = 1 if self.player.x > self.x else -1
        self.attack_time = self._windup() * 0.45         # 두 번째 돌진은 예고가 짧다
        self.struck = False

    # ----- 도약 (E2: 착지 자리를 검사하고, 공중에서 막혀도 가로 속도를 다시 준다) -----
    def _leap_step(self, dt=0.0):
        """도약 내려찍기: 예고 뒤 주인공이 선 바닥(발판 위면 그 발판)으로 뛰어올라 벽·계단·기둥을 넘고, 착지하면 충격이 퍼진다.
        이륙 때 앞이 막혀 있으면 먼저 위로 뜨고, 막힘이 풀리면 가로로 간다(가로 속도를 공중 내내 다시 준다)."""
        g = config.GRAVITY
        if not self.struck:
            self.struck = True
            self.leaping, self.air_seen = True, False
            self.leap_from = self.x
            target = self.leap_landing() or (self.player.x, self.y)
            self.leap_target = target
            dh = target[1] - self.y
            apex = max(LEAP_LEVEL_APEX, dh + LEAP_CLEAR)
            self.vy = (2 * g * apex) ** 0.5
            flight = self.vy / g + (2 * (apex - dh) / g) ** 0.5
            self.leap_vx = max(-LEAP_SPEED_CAP, min(LEAP_SPEED_CAP, (target[0] - self.x) / flight))
            self.vx = self.leap_vx
            assets.play_sound('dash')
            effects.spawn('crasher-takeoff', int(self.x) // 2 * 2, self.y, duration=0.5)    # E3: 박차고 뛰어오르는 흙먼지·쇳물 불티
            return
        if not self.on_ground:
            self.air_seen = True
            self.vx = self.leap_vx                             # 공중: 계단·기둥에 걸려 0이 됐어도 다시 (먼저 위로, 그다음 가로)
            ty = self.leap_target[1] if self.leap_target else self.y
            # 착지 자리보다 높은 발판은 지나친다 (그 발판에 잘못 내려앉지 않게). E3: 다음 프레임 자리로 본다
            # (떨어지는 속도가 빠르면 한 프레임에 착지 높이를 건너뛰어 낮은 발판까지 지나쳤다)
            self.drop_timer = 1.0 if self.y + min(0.0, self.vy) * LAND_LOOKAHEAD > ty + 12 else 0.0
            return
        if self.air_seen or self.attack_time > self._windup() + 2.0:
            self.drop_timer = 0.0
            self._land()

    def _land(self):
        s = self.stats
        self.vx = 0.0
        self.leaping = False
        assets.play_sound('overload')
        effects.add_trauma(0.8)
        enemy_fx.boss_slam('crasher-land', self.x, self.y, power=1.6, color=MOLTEN, blur=0.6)   # E3: 직격 반경까지 흙먼지 벽
        self._shockwaves()
        px, py = self.player.center
        cx, cy = self.center
        if self._player_alive() and abs(px - cx) <= config.BOSS_LAND_RADIUS and abs(py - cy) <= config.BOSS_LAND_RADIUS:
            self.player.take_hit(config.BOSS_LAND_DAMAGE, source=self)    # 바로 밑에 있으면 직격 (E2: 피해만, 게이지는 충격파 몫)
        self.land_left = config.BOSS_LAND_POSE_TIME
        tx = self.leap_target[0] if self.leap_target else self.x
        planned = abs(tx - self.leap_from)
        whiff = planned > 150 and abs(self.x - self.leap_from) < planned * 0.4    # 제자리 착지 (계단 교착, 조사 1번)
        self._finish(s['cooldown'] * 1.3, whiff=whiff)

    # ----- 돌진 (E2: 중간 거리에서도, 벽에 부딪히면 비틀거림 + 천장 고철) -----
    def _start_charge(self):
        self.charging, self.charge_hit = True, False
        self.charge_from = self.x
        self.charge_goal = abs(self.player.x - self.x) + CHARGE_OVERRUN
        if self.charges_left == 0:
            self.charges_left = 2 if self.phase == 2 else 1
        assets.play_sound('dash')
        effects.spawn('crasher-takeoff', int(self.x) // 2 * 2, self.y, duration=0.5)        # E3: 출발

    def _charge_step(self, dt):
        s = self.stats
        if self.struck and not self.charging:                  # 되돌아 한 번 더 (2페이즈): 새 돌진의 시작
            self._start_charge()
        self.vx = self.face_dir * s['charge_speed']
        self.dust_tick -= dt
        if self.dust_tick <= 0:                                # 발밑 먼지·불꽃과 몸 뒤 궤적 (구운 시트)
            self.dust_tick = 0.06
            effects.spawn('crasher-dust', int(self.x - self.face_dir * self.hb_w * 0.4) // 2 * 2, self.y,
                          flip=self.face_dir < 0)
        if not self.charge_hit and projectile.overlap(self.rect(), self.player.rect()) and self._player_alive():
            self.charge_hit = True
            self.player.take_hit(s['charge_damage'], source=self)
        if self._break_pillar_ahead():                         # 기둥은 부수고 그대로 달린다
            return
        end = self._windup() + self._active()
        if self.blocked_time_charge():
            if self.charges_left > 1:
                self.attack_time = max(self.attack_time, end)  # 되돌아 한 번 더 달린다 (비틀거림은 마지막 돌진에만)
                effects.add_trauma(0.4)
            else:
                self._wall_crash()
        elif abs(self.x - self.charge_from) >= self.charge_goal:
            self.attack_time = max(self.attack_time, end)      # 주인공 자리를 지나쳤다: 멈춘다

    def _wall_crash(self):
        """벽에 부딪혔다: 큰 충격, 천장에서 고철이 쏟아지고, 보스는 비틀거린다 (빈틈)."""
        self.crash_count += 1
        wx = self.x + self.face_dir * (self.hb_w / 2 + 6)
        effects.spawn('crasher-crash', int(wx) // 2 * 2, int(self.y + self.hb_h * 0.45), flip=self.face_dir < 0)
        effects.add_trauma(0.8)
        enemy_fx.heavy_blur(wx, self.y + self.hb_h * 0.45, MOLTEN, strength=0.55)             # E3
        assets.play_sound('hit_boss_metal')
        assets.play_sound('overload')
        n = CRASH_DEBRIS[self.phase - 1]
        px = self.player.x
        for i in range(n):
            x = px + (i - (n - 1) / 2) * RUBBLE_SPACING + self.rng.uniform(-30, 30)
            if not (60 <= x <= self.room.width - 60):
                continue
            floor = projectile.floor_below(self.room, x, self.player.y + 30)
            if floor is not None:
                game_world.add_object(projectile.Debris(x, floor, 0.1 + 0.1 * i, RUBBLE_DAMAGE, RUBBLE_GAUGE,
                                                        self.room, self.player), game_world.LAYER_EFFECT)
        self.charges_left = 0
        self._finish(self.stats['cooldown'] * 1.4, whiff=False)
        self.stun_left = CRASH_STUN

    def blocked_time_charge(self):
        ahead = self.x + self.face_dir * (self.hb_w / 2 + 8)
        return self.room.tile_at_world(ahead, self.y + 40) == '#'

    def _break_pillar_ahead(self):
        """바로 앞이 고철 기둥(임시 벽)이면 부순다 (2페이즈 기둥이 보스 자신을 막지 않게, E2). 부쉈으면 True."""
        import boss_terrain
        ahead = self.x + self.face_dir * (self.hb_w / 2 + 10)
        col = self.room.col_of(ahead)
        for y in (self.y + 20, self.y + self.hb_h * 0.5, self.y + self.hb_h - 20):
            o = self.room.extra_solids.get((col, self.room.row_of(y)))
            if isinstance(o, boss_terrain.ScrapPillar):
                o.shatter()
                effects.add_trauma(0.35)
                return True
        return False

    # ----- 고철 던지기 (E2: 위 발판의 주인공에게) -----
    def _toss_scrap(self):
        """고철을 집어 주인공에게 높이 던진다 (포물선, 발판 위까지 닿는다). 2페이즈는 세 개."""
        assets.play_sound('throw')
        effects.spawn('crasher-heave', int(self.x) // 2 * 2, self.y, flip=self.face_dir < 0, duration=0.3)   # E3: 퍼 올려 던지는 호
        sx, sy = self.x + self.face_dir * 30, self.y + self.hb_h + 10
        px, py = self.player.center
        t, g = projectile.LOB_TIME, projectile.LOB_GRAVITY
        offs = (0,) if self.phase == 1 else (-TOSS_SPREAD, 0, TOSS_SPREAD)
        for ox in offs:
            tx = px + ox
            game_world.add_object(projectile.Lob(sx, sy, (tx - sx) / t, (py - sy + 0.5 * g * t * t) / t, TOSS_DAMAGE,
                                                 self.room, self.player, sheet='scrap-toss'), game_world.LAYER_EFFECT)
        effects.add_trauma(0.25)

    def _melee(self, extra=0, fx='boss-hit'):
        """앞쪽 상자 타격 (일반 적과 같은 판정). 그림은 보스 전용 큰 타격 (E2: 예전에는 일반 적의 작은 불꽃)."""
        s = self.stats
        reach_x0 = self.x + self.face_dir * self.hb_w / 2
        reach_x1 = reach_x0 + self.face_dir * (s['attack_range'] - self.hb_w / 2 + 25 + extra)
        box = (min(reach_x0, reach_x1), self.y, max(reach_x0, reach_x1), self.y + self.hb_h)
        if fx:
            effects.spawn(fx, int((reach_x0 + reach_x1) / 2) // 2 * 2, int(self.y + self.hb_h * 0.5), flip=self.face_dir < 0)
        if self._player_alive() and projectile.overlap(box, self.player.rect()):
            self.player.take_hit(s['damage'], gauge_delta=s['gain_on_hit'], source=self)

    def on_attack_end(self):
        super().on_attack_end()
        self.charges_left = 0

    # ----- 그리기: 패턴마다 동작 그림이 다르다 -----
    def _body_frame(self):
        if self.state == 'ATTACK':
            t = self.attack_time
            windup, active = self._windup(), self._active()
            if self.pattern == 'combo':                          # 주먹을 들었다 내리치기를 세 번
                if t < windup:
                    return 'boss_crasher_smash', 1
                local = (t - windup) % COMBO_GAP
                return 'boss_crasher_smash', 1 if local < 0.1 else 2 if local < 0.22 else 3
            if self.pattern in ('smash', 'slam', 'rubble', 'steam', 'toss', 'pillars', 'pump'):   # 예고: 주먹을 머리 위로 -> 내려찍음 -> 마무리
                if t < windup:
                    return 'boss_crasher_smash', 1
                return 'boss_crasher_smash', 2 if t < windup + active * 0.6 else 3
            if self.pattern == 'charge':                        # 예고: 몸을 숙임, 돌진: 두 발이 번갈아
                return 'boss_crasher_charge', 1 if t < windup else int(t * 10) % 2 + 1
            if t < windup:                                      # 도약: 웅크림 -> 공중 -> (착지는 land_left)
                return 'boss_crasher_leap', 1
            return 'boss_crasher_leap', 2
        if self.stun_left > 0:                                  # 벽에 부딪혀 비틀 (빈틈)
            return 'boss_crasher_hurt', 1
        if self.land_left > 0:
            return 'boss_crasher_leap', 3
        if self.roar_left > 0:                                  # 포효: 주먹을 쳐든다
            return 'boss_crasher_smash', 1
        if not self.on_ground and self.backstep_cd > 2.5:      # 방금 뒤로 뛰어 공중에 있다
            return 'boss_crasher_leap', 2
        if self.flash > 0:                                      # 공격 중이 아닐 때 맞으면 움찔 (경직은 없다)
            return 'boss_crasher_hurt', 1
        if self.vx != 0:                                        # 걸어온다: 무거운 걸음 4장 (Codex T27, 왼발·오른발 교대)
            return 'boss_crasher_walk', int(self.walk_phase * 2) % 4 + 1
        return 'boss_crasher_idle', int(self.anim_time / config.BOSS_IDLE_FRAME_TIME) % 2 + 1

    def _pose_offset(self, name):
        return 0, 0                                             # 보스는 패턴마다 그림이 따로 있다

    def _tint(self):
        if self.stun_left > 0 and self.flash <= 0:
            return config.ENEMY_OPENING_TINT                    # 비틀거리는 빈틈: 숨 고르는 푸른 회색 (일반 적의 빈틈과 같은 색)
        tint = super()._tint()
        if tint is None and self.phase == 2 and int(self.anim_time * 3) % 2 == 0:
            return (255, 175, 160)                              # 2페이즈: 붉게 달아오른다
        return tint

    # ----- 피해: 경직 없음 -----
    def take_damage(self, damage, from_x=None, knock=1.0):
        if not self.alive:
            return False
        self.hp -= damage
        self.flash = config.ENEMY_HIT_FLASH
        import drama
        drama.damage_number(self, damage, self.player)    # 피해 숫자 (11/21 타격감)
        if self.hp <= 0:
            self.alive = False
            self.die()
            assets.play_sound('enemy_die')
            import boss_intro
            boss_intro.bark(self, 'death')                    # v8 6일 차: 쓰러지며 한 줄
            import postfx
            postfx.boss_kill(self)                            # O6: 보스 막타 줌
            self.player.run_kills = getattr(self.player, 'run_kills', 0) + 1     # 판 기록 (계획 4-2)
            self.player.shards += config.SHARDS_PER_KILL.get(self.kind, 1)
            effects.add_trauma(1.0)
            for dx, dy in ((0, 40), (-50, 100), (50, 150)):
                effects.spawn('haze-blast', self.x + dx, self.y + dy, duration=0.6)
            if 'boss_crasher_death' in sprites.FRAMES:          # 무릎 꿇었다 엎어진다 (Codex T27), 오래 누워 있다가 흩어진다
                from enemy import Corpse
                game_world.add_object(Corpse('boss_crasher_death', self.x, self.y, self.face_dir, 0.0, stay=2.5),
                                      game_world.LAYER_EFFECT)
            game_world.remove_object(self)
            return True
        assets.play_sound('hit_boss_metal')
        return False

    def _draw_hp_bar(self):
        pass                                   # 보스 체력은 화면 위 큰 바(UI)로 보여 준다
