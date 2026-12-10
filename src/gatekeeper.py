"""구역 1 중간 보스 '문지기' (v8 6일 차, docs/plan_v8.md 6절).

제9구역(슬럼) 끝 관문을 지키는 간수장. 관문 방(gate)에 들어서면 stage가 보스로 세운다(config.GATEKEEPER).
일반 적과 같은 몸(Enemy)에 패턴 셋을 얹었다. 그림은 간수 그림을 1.5배로 구운 것(tools/make_gatekeeper.py).

패턴 (모두 노랗게 깜빡이고 머리 위 '!'로 예고한다):
- 방패 돌진(charge): 멀면. 바닥 표시 뒤 방패를 앞세워 방을 가로지른다(몸통 박치기 한 번). 벽에 부딪히면 잠깐 비틀거린다(빈틈).
- 내려찍기(slam): 가까우면. 큰 한 방(맞으면 게이지 +15, 간수 규칙) + 양옆으로 바닥 충격파(점프로 넘는다).
- 증원 호출(call): 슬럼 폐인·사냥개를 방 끝 스폰 칸에 부른다. 살아 있는 증원은 최대 GATEKEEPER_CALL['max_adds'].
- 뛰어올라 내려찍기(vault, E2): 발판 위 주인공에게. 몸을 웅크린 뒤 주인공이 선 발판으로 뛰어올라 내려찍고, 그 발판 위로만 충격파.
- 밀쳐내기(shove, E2): 붙어 있으면. 짧은 예고 뒤 방패로 밀어 멀리 떼어 낸다 (내려찍기만 되풀이하지 않게).
- 증원은 E2부터 나올 자리에 붉은 표시가 먼저 뜨고(SUMMON_WARN초) 그 뒤 나온다. 주인공이 발판 위면 사냥개 한 마리는 그 발판에 나온다.
패턴 고르기는 boss_brain.BossBrain(연속 2번까지, 헛돈 패턴 다음엔 다른 것, 3초 막히면 자리 잡기, 주인공 높이에 닿는 패턴 우선).
첫 공격은 거리에 따라 내려찍기나 돌진(무엇을 하는 보스인지 먼저 보여 준다).
**2페이즈(체력 절반)**: 한 줄 대사와 함께 바로 증원을 부르고, 예고가 짧아지며(x0.8) 돌진은 되돌아 한 번 더, 내려찍기는 충격파 두 겹.
보스라서 경직되지 않고 사슬에 묶이거나 끌리지 않는다. 쓰러지면 증원도 흩어지고 관문이 열린다.
"""
import assets
import config
import effects
import enemy
import enemy_fx
import game_world
import projectile
import room as room_module
import sprites
from body import body_rect
from boss_brain import ABOVE_DY, LAND_LOOKAHEAD, LEVEL_DY, STALL_LIMIT, BossBrain, stand_spot
from enemy import Corpse, Enemy

IRON = (255, 190, 120)         # E3: 문지기 땅 강타의 빛 (방패 쇠 불꽃·흙먼지)
CHARGE_DUST_GAP = 0.07         # E3: 돌진 중 흙먼지 시트 간격(초)

# 기술 표 등록 (enemy.MOVES의 형식: range/gap은 고르는 거리, windup은 예고 배율, active는 예고 뒤 시간)
enemy.MOVES.setdefault('slam', dict(range=None, gap=0, windup=1.35, active=0.45))
enemy.MOVES.setdefault('charge', dict(range=1100, gap=220, windup=1.15, active=1.1))
enemy.MOVES.setdefault('call', dict(range=3000, gap=0, windup=1.0, active=0.55))
enemy.MOVES.setdefault('vault', dict(range=3000, gap=0, windup=1.3, active=2.2))     # E2: active는 착지까지의 상한
enemy.MOVES.setdefault('shove', dict(range=None, gap=0, windup=0.9, active=0.3))
SLAM_SECOND = 0.35        # 2페이즈 내려찍기 두 번째 충격파(첫 충격파 뒤 초)
PHASE2_MULT = 0.8         # 2페이즈 예고 배율
VAULT_CLEAR = 110         # 뛰어올라 내려찍기: 착지 자리보다 이만큼 더 높이 뜬다 (발판 끝을 넘는다)
VAULT_MIN_APEX = 220
VAULT_SPEED_CAP = 1400      # 방 반대편 발판까지 (실제 창: 1100이면 1400px 떨어진 발판에 못 미쳤다)
VAULT_RADIUS = 150        # 착지 직격 반경 (몸 가운데에서)
SHOVE_DAMAGE, SHOVE_KNOCK = 10, 2.4      # 밀쳐내기: 피해는 작고 멀리 민다 (넉백 배율)
SUMMON_WARN = 0.8         # 증원 표시 -> 등장 (초)
CALL_EVERY_P2 = 0.75      # 2페이즈는 증원을 더 자주 (GATEKEEPER_CALL['every'] x 이 값)
VAULT_MAX_APEX = 640      # 먼 발판으로 뛸 때 가로 속도가 상한을 넘으면 더 높이 떠서 체공 시간을 늘린다 (천장 아래까지)


class Gatekeeper(BossBrain, Enemy):
    BOSS, SPREAD = True, False      # 보스 표시 (weapon.py가 조각 처치·날려 보내기·처형 배율에서 거른다), 비켜 서지 않는다
    title = '문지기'
    pullable = False               # 사슬에 맞아도 끌려오지 않는다
    MUSIC = 'boss'

    def __init__(self, x, y, room, player):
        super().__init__('gatekeeper', x, y, room, player)
        self.phase = 1
        self.last_move = None
        self.adds = []              # 부른 증원
        self.since_call = 0.0       # 마지막 증원 뒤 지난 시간
        self.called_p2 = False      # 2페이즈에 들어서며 증원을 불렀는가
        self.charges_left = 0
        self.stunned_left = 0.0     # 벽에 부딪혀 비틀거리는 남은 시간 (빈틈)
        self.roar_left = 0.0
        self.anim_time = 0.0
        self.wave2 = False          # 2페이즈 내려찍기 두 번째 충격파를 냈는가
        self.vault_target = None
        self.vault_vx = 0.0
        self.vault_from = x
        self.air_seen = False
        self.brain_init()

    # ----- 조회 -----
    def alive_adds(self):
        self.adds = [a for a in self.adds if a.alive]
        return self.adds

    def _windup_time(self):
        return super()._windup_time() * (PHASE2_MULT if self.phase == 2 else 1.0)

    def telegraph(self):
        """N1: 보스는 모든 기술 예고에 '!' (약한 기본기 포함)."""
        if self.state == 'ATTACK' and self.move and self.attack_time < self._windup_time():
            return self.move
        return None

    def warn_point(self):
        """N1: 예고 기운은 방패 앞 (내려찍기는 머리 위)."""
        if self.windup() is None:
            return None
        if self.move in ('slam', 'quake', 'vault'):
            return self.x + self.face_dir * 30, self.y + self.hb_h + 26
        return self.x + self.face_dir * (self.hb_w * 0.5 + 18), self.y + self.hb_h * 0.55

    def _active_time(self):
        if self.move == 'slam' and self.phase == 2:
            return enemy.MOVES['slam']['active'] + SLAM_SECOND
        return super()._active_time()

    # ----- 패턴 고르기 (E2: boss_brain) -----
    def _pick_move(self, d, dy):
        if self.phase == 2 and not self.called_p2 and self._can_call(ignore_timer=True):
            return 'call'                                    # 2페이즈에 들어서면 바로 증원
        near = d <= self.stats['attack_range'] + 20 and abs(dy) < LEVEL_DY
        if self.attacks == 0 and not self.history:
            if dy > ABOVE_DY and self.vault_landing() is not None:
                return 'vault'
            return 'slam' if near else 'charge' if self._charge_lane() else 'vault' if self.vault_landing() else 'call'
        return self._pick(self._options())

    def note_end(self, name, whiff=False):
        if name == 'call' and self.phase == 2:
            self.called_p2 = True
        super().note_end(name, whiff)

    def _can_call(self, ignore_timer=False):
        call = config.GATEKEEPER_CALL
        every = call['every'] * (CALL_EVERY_P2 if self.phase == 2 else 1.0)
        return (len(self.alive_adds()) + self.pending() < call['max_adds']
                and (ignore_timer or self.since_call >= every))

    def pending(self):
        """표시만 뜨고 아직 나오지 않은 증원 수 (월드에 남은 SummonMark)."""
        return sum(1 for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, SummonMark) and o.boss is self)

    def _charge_lane(self):
        """방패 돌진이 닿는가: 같은 높이, 220px 넘게 떨어져 있고 그 사이에 벽이 없다."""
        d, dy = self.rel()
        return 220 < d and abs(dy) < LEVEL_DY and not self.sight_blocked()

    def _options(self):
        d, dy = self.rel()
        s = self.stats
        vault = self.vault_landing() is not None
        if self.stall_time >= STALL_LIMIT:
            if vault:
                return {'vault': 1}
            if self._charge_lane():
                return {'charge': 1}
        opts = {}
        near = d <= s['attack_range'] + 20
        if dy > ABOVE_DY:                                    # 주인공이 발판 위
            if vault:
                opts['vault'] = 4
            opts['slam'] = 1                                 # 발판 아래 충격파는 닿지 않는다 (몰아내기)
        elif dy < -LEVEL_DY:                                 # 주인공이 아래
            if vault:
                opts['vault'] = 3
            if near:
                opts['shove'] = 1
        else:
            if near:
                opts['slam'] = 3
                opts['shove'] = 3
            elif d <= 420:
                opts['slam'] = 2                             # 충격파가 바닥을 따라 닿는다
            if self._charge_lane():
                opts['charge'] = 3
            if vault and d > 300:
                opts['vault'] = 1
        if self._can_call():
            opts['call'] = 3 if dy > ABOVE_DY else 2 if not near else 1     # 발판 위면 그 발판으로 사냥개를 보낸다
        for filler in ('slam', 'shove'):                     # 후보가 하나뿐이면 연속 상한·헛돈 규칙이 설 자리가 없다
            if len(opts) >= 2:
                break
            opts.setdefault(filler, 1)
        return self._balanced(opts)

    def _reaches(self, name):
        d, dy = self.rel()
        if name == 'slam':
            return abs(dy) < LEVEL_DY and d < 620
        if name == 'shove':
            return abs(dy) < LEVEL_DY and d <= self.stats['attack_range'] + 40
        if name == 'charge':
            return self._charge_lane()
        if name == 'vault':
            return self.vault_landing() is not None
        return True                                          # 증원: 주인공이 선 바닥으로 온다

    # ----- 자리 정하기 -----
    def vault_landing(self):
        """뛰어올라 내려찍기 착지 자리: 주인공이 선 바닥 위, 몸이 들어가는 곳. 이미 그 바닥이고 가까우면 None."""
        p = self.player
        floor = projectile.floor_below(self.room, p.x, p.y + 30)
        if floor is None:
            return None
        side = 1 if self.x > p.x else -1
        spot = stand_spot(self.room, p.x + side * 70, floor, self.hb_w, self.hb_h, reach=260, floor_y=floor)
        if spot is None:
            return None
        if abs(spot[1] - self.y) < 30 and abs(spot[0] - self.x) < 240:
            if self.stall_time < STALL_LIMIT:
                return None                                  # 이미 그 바닥 가까이: 뛰면 헛돈다
            spot = stand_spot(self.room, p.x - side * 240, floor, self.hb_w, self.hb_h, reach=200, floor_y=floor)
        if spot is not None and not self._vault_arc(spot)[3]:
            # E3: 위쪽 벽(매달린 벽)을 피하는 궤적으로는 닿지 못한다 (머리를 박고 바닥으로 떨어지던 것).
            # 같은 바닥에서 주인공에게 가까운 순서로 닿는 자리를 찾는다. 없으면 None (다른 기술·다가가기)
            spot = None
            for off in (70, -70, 140, -140, 210, -210, 280, -280):
                cand = stand_spot(self.room, p.x + side * off, floor, self.hb_w, self.hb_h, reach=30, floor_y=floor)
                if cand is not None and abs(cand[1] - floor) < 1 and self._vault_arc(cand)[3]:
                    spot = cand
                    break
        return spot

    def summon_spots(self, n):
        """증원이 나올 자리 [(x, y, kind)] (E2): 사냥개 한 마리는 주인공이 선 바닥(발판이면 그 발판)에서 주인공과 220~300px 떨어진 곳,
        나머지는 바닥의 스폰 칸·방 양끝 중 주인공에게서 300~800px인 곳(가까운 것부터). 표시가 0.8초 먼저 뜨므로 피할 틈은 있다.
        모두 몸이 들어가는 자리(fit_body + 발 가운데가 바닥 위)이고, 주인공·보스·서로의 몸과 겹치지 않는다."""
        call = config.GATEKEEPER_CALL
        p = self.player
        room_ = self.room
        out, avoid = [], [body_rect(self), body_rect(p)]
        kinds = [call['kinds'][(len(self.adds) + i) % len(call['kinds'])] for i in range(n)]
        p_floor = projectile.floor_below(room_, p.x, p.y + 30)
        if n > 0 and p_floor is not None and 'hound' in kinds:
            w, h = config.ENEMY_STATS['hound']['hb']
            away = 1 if self.x < p.x else -1                     # 보스 반대쪽부터 (주인공을 사이에 둔다)
            for off in (away * 260, -away * 260, away * 220, -away * 220, away * 320, -away * 320):
                spot = stand_spot(room_, p.x + off, p_floor, w, h, reach=40, avoid=avoid, floor_y=p_floor)
                if spot is not None:
                    out.append((spot[0], spot[1], 'hound'))
                    avoid.append((spot[0] - w / 2, spot[1], spot[0] + w / 2, spot[1] + h))
                    kinds.remove('hound')
                    break
        cands = [(x, y) for x, y, _k in getattr(room_, 'enemy_spawns', [])]
        cands += [(3 * config.TILE, self.y), (room_.width - 3 * config.TILE, self.y)]
        cands += [(p.x + o, self.y) for o in (-420, 420, -620, 620)]
        cands = [c for c in cands if abs(c[0] - p.x) >= 300] or cands
        cands.sort(key=lambda c: (abs(c[0] - p.x) > 800, abs(c[0] - p.x)))
        for kind in kinds:
            w, h = config.ENEMY_STATS[kind]['hb']
            for cx, cy in cands:
                spot = stand_spot(room_, cx, cy, w, h, reach=180, avoid=avoid)
                if spot is not None and abs(spot[0] - p.x) >= 200:
                    out.append((spot[0], spot[1], kind))
                    avoid.append((spot[0] - w / 2, spot[1], spot[0] + w / 2, spot[1] + h))
                    break
        return out[:n]

    # ----- 갱신 -----
    def update(self, dt):
        self.anim_time += dt
        self.since_call += dt
        self.roar_left = max(0.0, self.roar_left - dt)
        self.brain_tick(dt)
        super().update(dt)
        if self.phase == 1 and self.alive and self.hp <= self.max_hp / 2:
            self._enter_phase2()

    def _enter_phase2(self):
        self.phase = 2
        self.roar_left = 0.8
        self.cooldown = min(self.cooldown, 0.6)
        assets.play_sound('overload')
        effects.add_trauma(0.6)
        enemy_fx.boss_slam('gk-slam', self.x, self.y, power=1.2, color=IRON)             # E3: 일반 가시 별 대신 방패·흙먼지 강타
        effects.float_text(self.x, self.y + self.hb_h + 80, '비상', (255, 110, 90), big=True, life=1.0)
        import boss_intro
        boss_intro.bark(self, 'phase2')
        import cut_in
        cut_in.boss_phase(self, 2, '비상')                                # O1: 실루엣 컷인

    def _do_chase(self, dt):
        if self.stunned_left > 0:                           # 벽에 부딪혀 비틀거린다 (빈틈)
            self.stunned_left = max(0.0, self.stunned_left - dt)
            self.vx = 0.0
            return
        if self.roar_left > 0:
            self.vx = 0.0
            return
        super()._do_chase(dt)

    def on_attack_start(self):
        super().on_attack_start()
        self.wave2 = False
        if self.move == 'charge':
            self.charges_left = 2 if self.phase == 2 else 1

    def _do_attack(self, dt):
        self.attack_time += dt
        windup, active = self._windup_time(), self._active_time()
        if self.attack_time < windup:
            if self.on_ground:
                self.vx = 0.0
            return
        getattr(self, '_move_' + self.move)(self.attack_time - windup)
        if self.state != 'ATTACK':
            return
        if self.attack_time >= windup + active:
            if self.move == 'vault' and not self.on_ground:
                return                                       # 아직 공중: 착지로 끝난다
            if self.move == 'charge' and self.charges_left > 1 and self.stunned_left <= 0:
                self._turn_and_charge_again()
                return
            self._end_attack()

    def _end_attack(self, whiff=None):
        self.vx = 0.0
        self.last_move = self.move
        self.note_end(self.move, (not self._reaches(self.move)) if whiff is None else whiff)
        cd = self.stats['cooldown'] * (1.3 if self.move in ('charge', 'vault') else 1.0)
        self.cooldown = cd * (0.75 if self.phase == 2 else 1.0)
        self.recover()

    def on_attack_end(self):
        self.attacks += 1
        self.charges_left = 0

    # ----- 패턴 -----
    def _move_slam(self, after):
        """내려찍기: 큰 한 방 + 양옆 충격파. 2페이즈는 조금 뒤 한 겹 더 (더 빠르게)."""
        self.vx = 0.0
        if not self.struck:
            self.struck = True
            self._melee(extra=self.stats['slam_reach'])
            assets.play_sound('overload')
            effects.add_trauma(0.55)
            enemy_fx.boss_slam('gk-slam', self.x + self.face_dir * 70, self.y, power=1.2, color=IRON,
                               flip=self.face_dir < 0)                            # E3: 방패 모서리가 바닥을 찍는다 (앞으로 쇠 불티·흙먼지 벽)
            self._shockwaves()
        elif self.phase == 2 and not self.wave2 and after >= SLAM_SECOND:
            self.wave2 = True
            self._shockwaves(speed_mult=1.3)

    def _shockwaves(self, speed_mult=1.0, ledge_stop=False):
        s = self.stats
        for d in (-1, 1):
            game_world.add_object(
                projectile.Shockwave(self.x + d * 60, self.y, d, s['wave_speed'] * speed_mult, s['wave_damage'], 0,
                                     self.room, self.player, life=1.1, owner=self, ledge_stop=ledge_stop), game_world.LAYER_EFFECT)

    def _move_shove(self, after):
        """밀쳐내기: 방패로 짧게 밀어 멀리 떼어 낸다 (붙어서 버티는 주인공을 떼어 낸다)."""
        self.vx = 0.0
        if self.struck:
            return
        self.struck = True
        s = self.stats
        x0 = self.x + self.face_dir * self.hb_w / 2
        x1 = x0 + self.face_dir * (s['attack_range'] - self.hb_w / 2 + 40)
        box = (min(x0, x1), self.y, max(x0, x1), self.y + self.hb_h)
        effects.spawn('gk-shove', int(x0) // 2 * 2, int(self.y + self.hb_h * 0.5) // 2 * 2, flip=self.face_dir < 0, duration=0.34)   # E2-fx: 방패 면에서 앞으로 밀리는 불길 벽
        assets.play_sound('chain_clash')
        effects.add_trauma(0.35)
        p = self.player
        if self._player_alive() and projectile.overlap(box, p.rect()):
            p.take_hit(SHOVE_DAMAGE, source=self)
            if p.state == 'HIT':
                p.knock_vx *= SHOVE_KNOCK

    def _move_vault(self, after):
        """뛰어올라 내려찍기: 주인공이 선 발판으로 뛰어오르고, 내려앉으며 그 바닥 위로만 충격파."""
        g = config.GRAVITY
        if not self.struck:
            self.struck = True
            self.air_seen = False
            self.vault_from = self.x
            target = self.vault_landing() or (self.player.x, self.y)
            self.vault_target = target
            apex, self.vault_vx, self.vy, _ok = self._vault_arc(target)
            if self.vault_vx:
                self.face_dir = 1 if self.vault_vx > 0 else -1
            self.vx = self.vault_vx
            self.on_ground = False
            assets.play_sound('dash')
            effects.spawn('gk-takeoff', int(self.x) // 2 * 2, self.y, duration=0.5)    # E3: 박차는 흙먼지·돌 부스러기
            return
        if not self.on_ground:
            self.air_seen = True
            self.vx = self.vault_vx
            ty = self.vault_target[1] if self.vault_target else self.y
            self.drop_timer = 1.0 if self.y + min(0.0, self.vy) * LAND_LOOKAHEAD > ty + 12 else 0.0   # E3: 다음 프레임 자리로 본다
            return
        if self.air_seen or after > 1.2:
            self.drop_timer = 0.0
            self._vault_land()

    def _vault_arc(self, target):
        """뛰어 찍기 궤적 (꼭대기, 가로 속도, 세로 속도, 닿나). 멀면 더 높이 떠서 체공을 늘리고(가로 속도 상한 안에서),
        E3: 위쪽 벽에 머리가 닿지 않는 높이로 낮춘다. 닿나 = 실제 물리와 같은 프레임 계산으로 그 궤적이 착지 높이에 왔을 때
        발밑이 그 바닥이다(머리를 박지 않고, 발판 끝에 못 미치지 않는다)."""
        g = config.GRAVITY
        dh = target[1] - self.y
        apex = max(VAULT_MIN_APEX, dh + VAULT_CLEAR)
        dx = abs(target[0] - self.x)
        while apex < VAULT_MAX_APEX and dx > VAULT_SPEED_CAP * ((2 * apex / g) ** 0.5 + (2 * (apex - dh) / g) ** 0.5):
            apex += 30                                   # 멀다: 더 높이 떠서 닿는다 (가로 속도 상한 안에서)
        first = None
        a = apex
        while a >= max(dh + 40, 60):
            vx, vy, _f = self._flight(target, a, dh)
            res = self._simulate(vx, vy, target)
            first = first or (a, vx, vy)
            if res == 'ok':
                return a, vx, vy, True
            if res == 'short' and a < apex:
                break                                    # 더 낮추면 더 못 미친다
            a -= 20
        a, vx, vy = first
        return a, vx, vy, False

    def _flight(self, target, apex, dh):
        g = config.GRAVITY
        vy = (2 * g * apex) ** 0.5
        flight = vy / g + (2 * (apex - dh) / g) ** 0.5
        vx = max(-VAULT_SPEED_CAP, min(VAULT_SPEED_CAP, (target[0] - self.x) / flight))
        return vx, vy, flight

    def _simulate(self, vx, vy, target):
        """E3: 몸이 이 속도로 뛰면 'ok'(착지 높이에서 발밑이 바닥이고 착지 자리 60px 안) / 'bump'(벽에 닿는다) /
        'short'(못 미치거나 발밑에 바닥이 없다)."""
        tx, ty = target
        from body import _hits_solid, _on_floor
        g, dt = config.GRAVITY, 1 / 60
        x, y = self.x, self.y
        for _ in range(240):
            vy = max(vy - g * dt, -config.MAX_FALL_SPEED)
            x += vx * dt
            y += vy * dt
            if vy < 0 and y <= ty + 1:
                return 'ok' if _on_floor(self.room, x, ty, self.hb_w) and abs(x - tx) <= 60 else 'short'
            if _hits_solid(self.room, x, y, self.hb_w, self.hb_h):
                return 'bump'
        return 'short'

    def _vault_land(self):
        self.vx = 0.0
        assets.play_sound('overload')
        effects.add_trauma(0.6 + config.SHAKE_SLAM * 1.3)
        effects.spawn('gk-vault-land', int(self.x) // 2 * 2, self.y, duration=0.6)    # E2-fx: 전용 착지 (흙먼지 벽·돌조각·균열). 번쩍임은 light.SHEET_FLASH
        effects.spawn_bloom(self.x, self.y + 20, (255, 200, 140), big=True, life=0.22, strength=0.7)   # ground_slam의 빛 번짐 (그 안의 quake-blast는 겹쳐 보여 뺀다)
        enemy_fx.heavy_blur(self.x, self.y + 60, IRON, strength=0.55)                 # E3
        self._shockwaves(ledge_stop=True)
        px, py = self.player.center
        cx, cy = self.center
        if self._player_alive() and abs(px - cx) <= VAULT_RADIUS and abs(py - cy) <= VAULT_RADIUS:
            self.player.take_hit(self.stats['damage'], gauge_delta=self.stats['gain_on_hit'], source=self)
        tx = self.vault_target[0] if self.vault_target else self.x
        planned = abs(tx - self.vault_from)
        whiff = planned > 150 and abs(self.x - self.vault_from) < planned * 0.4
        self._end_attack(whiff=whiff)

    def _move_charge(self, after):
        """방패 돌진: 앞으로 달린다. 벽에 막히면 멈추고 비틀거린다, 낭떠러지·가시 앞에서는 그냥 멈춘다."""
        s = self.stats
        if not self.struck:
            self.struck = True
            self.contact_hit = False
            self.charge_dust = 0.0
            assets.play_sound('dash')
            effects.spawn('gk-takeoff', int(self.x) // 2 * 2, self.y, duration=0.5)    # E3: 출발
        wall = self._wall_ahead()
        if wall or not self._floor_ahead():
            self.vx = 0.0
            if wall and self.stunned_left <= 0:
                self.stunned_left = s['wall_stun']
                effects.add_trauma(0.45)
                effects.spawn('gk-wall', int(self.x + self.face_dir * self.hb_w / 2) // 2 * 2, int(self.y + 60) // 2 * 2,
                              flip=self.face_dir < 0, duration=0.45)                    # E3: 방패가 벽을 들이받는다 (쇠 불꽃·벽 금·돌 부스러기)
                assets.play_sound('chain_clash')
            self.attack_time = max(self.attack_time, self._windup_time() + self._active_time())
            return
        self.vx = self.face_dir * s['charge_speed']
        if self.on_ground and after >= getattr(self, 'charge_dust', 0.0):   # E3: 달리는 발밑 흙먼지 (예전엔 아무것도 없었다)
            self.charge_dust = after + CHARGE_DUST_GAP
            effects.spawn('gk-charge-dust', int(self.x - self.face_dir * self.hb_w * 0.4) // 2 * 2, self.y, flip=self.face_dir < 0,
                          duration=0.34)
        if not self.contact_hit and self._player_alive() and projectile.overlap(self.rect(), self.player.rect()):
            self.contact_hit = True
            self.player.take_hit(s['charge_damage'], source=self)

    def _wall_ahead(self):
        ahead = self.x + self.face_dir * (self.hb_w / 2 + 8)
        return self.room.tile_at_world(ahead, self.y + 40) == room_module.SOLID

    def _turn_and_charge_again(self):
        """2페이즈: 끝에서 돌아서서 짧게 예고하고 한 번 더."""
        self.charges_left -= 1
        self.vx = 0.0
        if self.player.x != self.x:
            self.face_dir = 1 if self.player.x > self.x else -1
        self.attack_time = self._windup_time() * 0.45
        self.struck = False
        self.contact_hit = False

    def _move_call(self, after):
        self.vx = 0.0
        if not self.struck:
            self.struck = True
            self.call_adds()

    def call_adds(self):
        """증원을 부른다 (E2): 나올 자리에 붉은 표시(SummonMark)를 먼저 띄우고 SUMMON_WARN초 뒤에 나온다. 띄운 표시 수를 돌려준다.
        살아 있는 증원 + 나올 증원은 max_adds까지."""
        call = config.GATEKEEPER_CALL
        self.since_call = 0.0
        if self.phase == 2:
            self.called_p2 = True
        room_left = call['max_adds'] - len(self.alive_adds()) - self.pending()
        n = min(call['count'], max(0, room_left))
        if n <= 0:
            return 0
        spots = self.summon_spots(n)
        for x, y, kind in spots:
            game_world.add_object(SummonMark(self, x, y, kind), game_world.LAYER_EFFECT)
        if spots:
            effects.float_text(self.x, self.y + self.hb_h + 80, '증원', (255, 200, 120), big=True, life=0.9)
            assets.play_sound('warn_high')
        return len(spots)

    def _summon_arrive(self, mark):
        """표시가 끝났다: 그 자리에 증원이 나온다 (보스가 이미 쓰러졌으면 나오지 않는다)."""
        if not self.alive:
            return None
        import enemy_kinds
        avoid = [body_rect(o) for o in self.alive_adds()] + [body_rect(self.player)]
        e = enemy_kinds.make(mark.kind, mark.x, mark.y, self.room, self.player, avoid=avoid)
        e.see()                                           # 나오자마자 쫓아온다
        game_world.add_object(e, game_world.LAYER_ENEMY)
        self.adds.append(e)
        effects.spawn('summon-burst', mark.x, mark.y, duration=0.42)
        return e

    # ----- 피해: 경직 없음, 사슬에 묶이지 않는다 -----
    def hold(self, seconds):
        pass

    def pull_step(self, dx):
        return 0.0

    def take_damage(self, damage, from_x=None, knock=1.0):
        if not self.alive:
            return False
        self.hp -= damage
        self.flash = config.ENEMY_HIT_FLASH
        import drama
        drama.damage_number(self, damage, self.player)
        if self.hp <= 0:
            self._die()
            return True
        assets.play_sound(drama.hit_sound(self.kind))
        return False

    def _die(self):
        self.alive = False
        self.die()
        self.vx = 0.0
        assets.play_sound('enemy_die')
        import boss_intro
        boss_intro.bark(self, 'death')
        import postfx
        postfx.boss_kill(self)                            # O6: 보스 막타 줌
        p = self.player
        p.run_kills = getattr(p, 'run_kills', 0) + 1
        p.shards += config.SHARDS_PER_KILL.get(self.kind, 1)
        effects.add_trauma(0.9)
        for a in self.alive_adds():                          # 증원은 흩어진다 (관문이 열린다)
            a.alive = False
            a.die()
            effects.spawn('death-burst', *a.center, duration=0.45)
            game_world.remove_object(a)
        self.adds = []
        for dx, dy in ((0, 40), (-40, 110), (40, 160)):
            effects.spawn('haze-blast', self.x + dx, self.y + dy, duration=0.6)
        if 'boss_gatekeeper_death' in sprites.FRAMES:
            game_world.add_object(Corpse('boss_gatekeeper_death', self.x, self.y, self.face_dir, 0.0, stay=2.2),
                                  game_world.LAYER_EFFECT)
        game_world.remove_object(self)

    # ----- 그리기 -----
    def _body_frame(self):
        name, n = super()._body_frame()
        if self.stunned_left > 0:
            return 'boss_gatekeeper_hurt', 2                  # 벽에 부딪혀 비틀 (한 무릎을 꿇는다)
        if self.roar_left > 0:
            return 'boss_gatekeeper_call', 2                  # 호루라기를 불며 몸을 젖힌다 (비상 호출)
        if self.state == 'ATTACK' and self.move == 'vault':
            n = 1 if self.attack_time < self._windup_time() else 2  # 웅크림 -> 공중·내려찍기 (새 몸짓 없이 heavy 두 장)
            return 'boss_gatekeeper_heavy', n
        if self.state == 'HIT' or (name is None and self.flash > 0):
            return 'boss_gatekeeper_hurt', 1
        if name is None:
            return 'boss_gatekeeper_idle', 1 + int(self.anim_time / 0.6) % 2    # 대기: 방패를 세운 채 숨쉬기 2장
        return name, n

    def _tint(self):
        tint = super()._tint()
        if tint is None and self.phase == 2 and int(self.anim_time * 3) % 2 == 0:
            return (255, 190, 170)                            # 2페이즈: 달아오른다
        return tint

    def _draw_hp_bar(self):
        pass                                                  # 체력은 화면 위 보스 막대(UI)


class SummonMark:
    """증원 예고 (E2): 나올 자리 바닥에 붉은 주황 표시가 SUMMON_WARN초 뜬 뒤 그 자리에 증원이 나온다."""

    def __init__(self, boss, x, y, kind):
        self.boss, self.x, self.y, self.kind = boss, x, y, kind
        self.time = 0.0

    def update(self, dt):
        self.time += dt
        if self.time >= SUMMON_WARN:
            game_world.remove_object(self)
            self.boss._summon_arrive(self)

    def draw(self):
        effects.draw_loop('summon-mark', int(self.x) // 2 * 2, int(self.y) // 2 * 2, self.time)
