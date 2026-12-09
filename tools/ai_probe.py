"""적·보스 AI 조사 도구 (B0, 2026-12-09): 창 없이 실제 게임 코드(Enemy·Boss·Player·Room)를 돌려 적이 끼거나 멈추는 순간을 잡는다.

게임 코드는 고치지 않는다. 이 도구 안에서만 Player.take_hit와 game_world.add_object를 감싸 '누가 무엇으로 맞혔나'를 센다.
주인공은 테스트 모드(options.test_mode, 무적·밀리지 않음)로 정해진 자리에 서 있거나(spot) 방을 뛰어다닌다(kite).

1) 끼임·멈춤 (기본): 전투에 쓰는 방 템플릿마다 x 적 종류마다 x 주인공 자리마다 x 시드마다, 그 종류를 방의 스폰 칸 전부에 세우고
   --time초 돌린다. 잡는 것(사건 이름):
     in_wall        몸 가운데가 벽 칸 안 (감시 눈·망령 제외)           edge_in_wall  몸 옆 끝이 벽 깊이(8px 넘게) 들어감
     out_of_room    방 밖(왼·오른쪽 밖, 바닥 아래, 천장 위)            endless_fall  떨어지는 속도 그대로 1초 넘게
     stuck          쫓는 중(CHASE)인데 4초 동안 24px도 못 움직이고 공격도 안 함 (이유 칸: ledge/ally/wall/height/...)
     waiting        stuck과 같은데 4초의 90% 넘게 적이 기다리는 까닭(wait_reason: token/queue/unreachable/support)을 냈다 (E1-fix에서 나눔.
                    HAZE_PROBE_NO_WAIT=1이면 예전처럼 모두 stuck. 기준과 견줄 때는 stuck+waiting 합도 함께 본다)
     never_engaged  판 내내 주인공을 못 봄 (IDLE 그대로)               sees_through_wall  벽 너머의 주인공을 보고 쫓기 시작
     jitter         2초 안에 좌우가 5번 넘게 뒤집히며 80px 안에서 떤다  jump_loop  6초 안에 같은 자리(60px)에서 3번 넘게 뜀
     wall_push      벽·기둥에 막힌 채 1.5초 넘게 걷는다                under_player  주인공이 100px 넘게 위에 있고 가로 300px 안인데 6초 동안 공격 없음
     trap_death     주인공이 때리지 않았는데 죽음(가시·장치·다른 적의 폭발)
     wasted_shot    던진 고철·탄이 쏠 때 이미 벽에 막혀 있었고 맞지 않음
   보스는 보스방(boss_arena·gate_arena)에서 페이즈마다(체력을 그 페이즈로 맞춰 시작) 서 있을 수 있는 칸을 훑는다.
     safe_spot      그 자리에서 --time초 동안 보스에게 한 번도 안 맞는데, 보스가 근접 거리(시야 트임)에 15% 넘게 / 사격 거리에 50% 넘게 있음
2) 밀기·끌기 (--displace): 띄워서 날려 보내기(벽 튕김), 땅에서 큰 넉백, 사슬 끌기를 방의 여러 칸에서 걸고 2.5초 지켜본다.
3) 보스 봇 (--bossbot): balance_sim의 봇으로 보스방에서 실제로 싸운다(무기 넷). 승률, 걸린 시간, 패턴마다 쓴 수·맞힌 수.

실행 예:
  python tools/ai_probe.py --seeds 2 --save tools/ai_probe_base.json --md out.md     # 전체 (몇 분)
  python tools/ai_probe.py --compare tools/ai_probe_base.json                         # 고친 뒤 다시 돌려 사건 수 비교
  python tools/ai_probe.py --room pit_02 --kind hound --spot high --seed 1 --trace   # 사건 하나를 다시 일으키고 시간순으로 본다
  python tools/ai_probe.py --displace --room shaft_09
  python tools/ai_probe.py --bossbot --seeds 10
"""
import argparse
import json
import math
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import options  # noqa: E402
import room as room_module  # noqa: E402
import room_check  # noqa: E402
from player import Player  # noqa: E402
from room import Room  # noqa: E402

DT = 1 / 60
T = config.TILE
# 전투에 쓰이는 방 (mapgen.COMBAT + stage.COMBAT_VARIANTS + stage.BIG_ROOMS). 보스방은 따로
COMBAT_ROOMS = ('hall_01', 'pit_02', 'tower_03', 'cover_04', 'arena_05', 'bridge_06', 'stairs_07', 'pillars_08',
                'crossing', 'hub_cavern', 'shaft_09', 'terrace_10', 'twin_11', 'well_room',
                'causeway_12', 'plaza_13', 'foundry_14', 'ascent_15', 'descent_16', 'atrium_17')
KINDS = ('slum', 'thrower', 'hound', 'guard', 'rat', 'shaman', 'drone', 'cart', 'eye', 'knight', 'wraith')
GROUND_KINDS = ('slum', 'thrower', 'hound', 'guard', 'rat', 'shaman', 'cart', 'knight')
BOSSES = {'gatekeeper': 'gate_arena', 'crasher': 'boss_arena', 'ark': 'boss_arena', 'origin': 'boss_arena'}   # origin: O3 최종 보스
BOSS_PHASE_HP = {'gatekeeper': {1: 1.0, 2: 0.45}, 'crasher': {1: 1.0, 2: 0.45}, 'ark': {1: 1.0, 2: 0.6, 3: 0.3},
                 'origin': {1: 1.0, 2: 0.7, 3: 0.4}}   # 2: 체력이 70%면 바로 페이즈 전환(동료 지휘)으로 들어간다
SPLIT_OFF = os.environ.get('HAZE_PROBE_NO_WAIT') == '1'        # 1이면 기다림을 나누지 않고 모두 stuck으로 센다 (예전 잣대)
OLD_JUMP_LOOP = os.environ.get('HAZE_PROBE_OLD_JUMP') == '1'   # 1이면 예전 jump_loop 정의(높이를 보지 않음)로 센다 (기준과 같은 잣대로 비교할 때)
SPOTS = ('entry', 'high', 'low', 'far', 'hide', 'kite')
SHOT_TYPES = ('Scrap', 'Lob', 'HazeBullet')
SEVERITY = {'in_wall': 3, 'out_of_room': 3, 'spawn_overlap': 2, 'endless_fall': 3, 'safe_spot': 3, 'stuck': 2, 'waiting': 1, 'under_player': 2,
            'jitter': 2, 'jump_loop': 2, 'wall_push': 2, 'sees_through_wall': 2, 'never_engaged': 1, 'edge_in_wall': 1,
            'trap_death': 1, 'wasted_shot': 1, 'boss_repeat': 3}


# ----------------------------------------------------------------------------------------------------------------
# 이 도구 안에서만 쓰는 기록 장치 (게임 코드를 바꾸지 않고 함수를 감싼다)
class Recorder:
    def __init__(self):
        self.hits = []            # (t, 출처 종류, 패턴)
        self.tags = {}            # id(obj) -> 패턴 (보스가 패턴 중에 만든 것)
        self.shots = {}           # id(obj) -> dict(kind, blocked, hit)
        self.player = None
        self.t = 0.0
        self.attacking = False    # 주인공이 공격하는가 (조사 모드에서는 늘 False)

    def boss(self):
        for e in game_world.world[game_world.LAYER_ENEMY]:
            if getattr(e, 'BOSS', False) and getattr(e, 'alive', False):
                return e
        return None


REC = Recorder()
_orig_take_hit = Player.take_hit
_orig_add = game_world.add_object


def _pattern_of(b):
    return getattr(b, 'pattern', None) if hasattr(b, 'pattern') else getattr(b, 'move', None)


def _wrapped_take_hit(self, damage=0, gauge_delta=0, source=None):
    if self.state != 'DEAD' and self.invuln_left <= 0:
        kind, pattern = _source_info(source)
        REC.hits.append((round(REC.t, 2), kind, pattern))
        sh = REC.shots.get(id(source))
        if sh is not None:
            sh['hit'] = True
    return _orig_take_hit(self, damage, gauge_delta, source)


def _source_info(src):
    if src is None:
        return 'none', None
    if isinstance(src, str):                   # 함정 등은 이름(글자)으로 온다
        return 'trap', src
    if getattr(src, 'BOSS', False):
        return src.kind, _pattern_of(src)
    tag = REC.tags.get(id(src))
    owner = getattr(src, 'owner', None)
    if hasattr(src, 'kind'):
        return src.kind, (tag or getattr(src, 'move', None))
    if owner is not None and hasattr(owner, 'kind'):
        return owner.kind, tag or type(src).__name__
    return type(src).__name__, tag


def _wrapped_add(obj, layer):
    b = REC.boss()
    if b is not None and obj is not b and getattr(b, 'state', '') == 'ATTACK':
        REC.tags[id(obj)] = _pattern_of(b)
    name = type(obj).__name__
    if name in SHOT_TYPES and REC.player is not None:
        p = REC.player
        px, py = p.center
        room = p.room
        thrower = _nearest_shooter(obj)
        REC.shots[id(obj)] = dict(kind=thrower, type=name, t=round(REC.t, 2), x=int(obj.x), y=int(obj.y),
                                  blocked=room.line_blocked(obj.x, obj.y, px, py) if name != 'Lob' else False, hit=False)
    return _orig_add(obj, layer)


def _nearest_shooter(obj):
    best, bd = '?', 1e9
    for e in game_world.world[game_world.LAYER_ENEMY]:
        d = abs(e.x - obj.x) + abs(e.y - obj.y)
        if d < bd:
            best, bd = e.kind, d
    return best


def install():
    Player.take_hit = _wrapped_take_hit
    game_world.add_object = _wrapped_add


# ----------------------------------------------------------------------------------------------------------------
# 방과 자리
_room_cache = {}


def room_rows(name):
    if name not in _room_cache:
        _room_cache[name] = Room.load(name).rows
    return _room_cache[name]


class RoomInfo:
    """방 하나의 도달 그래프(room_check)와 주인공을 세울 자리."""

    def __init__(self, name):
        self.name = name
        self.rows = room_rows(name)
        self.g = room_check.RoomGraph(self.rows)
        self.nrows, self.ncols = len(self.rows), len(self.rows[0])
        self.height = self.nrows * T
        doors = self.g.doors()
        side = 'L' if 'L' in doors else sorted(doors)[0]
        self.entry = self.g.entry_cell(side, doors[side])
        self.locked = Room(self.rows)                  # 싸우는 동안의 방: 문이 모두 벽이다 (room_check는 문을 열린 칸으로 본다)
        self.locked.locked = True
        self.reach = {c for c in (self.g.reachable(self.entry) if self.entry else set()) if self.valid(c)}
        self._reach_cache = {}
        self.spawns = [(c, r) for c, r, ch in room_check.spawn_cells(self.rows) if ch != 'B']
        self.boss_cell = next(((c, r) for c, r, ch in room_check.spawn_cells(self.rows) if ch == 'B'), None)

    def valid(self, cell):
        """잠긴 방에서도 설 수 있는 칸인가 (문 칸은 벽이 된다)."""
        c, r = cell
        t = self.locked.tile_at
        return (t(c, r) not in (room_module.SOLID, room_module.SPIKE) and t(c, r - 1) != room_module.SOLID
                and t(c, r + 1) in (room_module.SOLID, room_module.ONEWAY))

    def world(self, cell):
        c, r = cell
        return c * T + T / 2, self.height - (r + 1) * T

    def cell_of(self, x, y):
        """발 위치(x, y)의 서 있는 칸 (몸이 있는 칸)."""
        return int(x // T), int((self.height - y - 1) // T)

    def reachable_from(self, cell):
        if cell not in self._reach_cache:
            self._reach_cache[cell] = self.g.reachable(cell) if self.g.standable(*cell) else set()
        return self._reach_cache[cell]

    def path(self, a, b):
        """서 있는 칸 a에서 b로 걸어서·뛰어서 갈 수 있는가 (주인공 수치 기준, 적은 더 못 뛸 수 있다)."""
        return b in self.reachable_from(a)

    def spots(self):
        """주인공 자리: entry(들어온 문 앞), high(가장 높은 곳), low(가장 낮은 곳), far(스폰에서 가장 먼 곳), hide(스폰과 벽으로 가장 많이 막힌 곳)."""
        cells = sorted(self.reach)
        if not cells:
            return {}
        mid = self.ncols / 2
        out = {'entry': self.entry,
               'high': min(cells, key=lambda c: (c[1], abs(c[0] - mid))),
               'low': max(cells, key=lambda c: (c[1], -abs(c[0] - mid)))}
        sp = self.spawns or [self.entry]
        out['far'] = max(cells, key=lambda c: (sum(math.hypot(c[0] - s[0], c[1] - s[1]) for s in sp), -c[1]))
        probe = self.locked

        def blocked(c):
            x, y = self.world(c)
            n = 0
            for s in sp:
                sx, sy = self.world(s)
                if probe.line_blocked(sx, sy + 60, x, y + 60):
                    n += 1
            return n
        out['hide'] = max(cells, key=lambda c: (blocked(c), -abs(c[0] - mid)))
        return out


# ----------------------------------------------------------------------------------------------------------------
# 적 하나를 지켜보는 눈
class Watch:
    def __init__(self, e, probe):
        self.e = e
        self.p = probe
        self.hist = []                 # (t, x, y, vx, state, engages)
        self.engages = 0
        self.prev_state = e.state
        self.prev_ground = e.on_ground
        self.takeoffs = []
        self.flips = []
        self.last_sign = 0
        self.open = {}                 # 지금 이어지는 사건: 이름 -> 시작 시각
        self.ever_seen = e.state != 'IDLE'
        self.last_attack_t = 0.0
        self.under_since = None
        self.dead_reported = False
        self.last_pos = (e.x, e.y)
        room = probe.room
        if (not getattr(e, 'WALL_MOUNTED', False) and not getattr(e, 'IGNORES_WALLS', False)
                and any(room.tile_at_world(e.x + s * (e.hb_w / 2 - 1), e.y + k * e.hb_h / 4) == room_module.SOLID
                        for s in (-1, 1) for k in (1, 2, 3))):
            probe.event('spawn_overlap', e, REC.t, x=int(e.x), y=int(e.y), w=e.hb_w)   # 나타난 순간 몸이 벽에 걸쳐 있다

    # 사건 열고 닫기: 조건이 min_dur 넘게 이어지면 한 번 적는다
    def cond(self, name, on, t, min_dur, **detail):
        if on:
            if name not in self.open:
                self.open[name] = [t, False]
            start, done = self.open[name]
            if not done and t - start >= min_dur:
                self.open[name][1] = True
                self.p.event(name, self.e, start, **detail)
        elif name in self.open:
            start, done = self.open.pop(name)
            if done:
                self.p.close(name, self.e, start, t)

    def step(self, t):
        e, p, room = self.e, self.p.player, self.p.room
        if not e.alive:
            if not self.dead_reported:
                self.dead_reported = True
                if e.kind != 'cart' and not getattr(e, 'BOSS', False):
                    lx, ly = self.last_pos
                    under = room.tile_at_world(lx, ly - 4)
                    self.p.event('trap_death', e, t, x=int(lx), y=int(ly), tile=under)
            return
        self.last_pos = (e.x, e.y)
        if e.state == 'ATTACK' and self.prev_state != 'ATTACK':
            self.engages += 1
            self.last_attack_t = t
            self.p.engage(e)
        if self.prev_state == 'IDLE' and e.state == 'CHASE':
            self.ever_seen = True
            cx, cy = e.center
            px, py = p.center
            if room.line_blocked(cx, cy, px, py) and not getattr(e, 'alarmed', False):   # E1: 전투 시작(방 잠김)에 깬 것은 본 것이 아니다
                self.p.event('sees_through_wall', e, t, dx=int(px - cx), dy=int(py - cy))
        self.hist.append((t, e.x, e.y, e.state, self.engages, getattr(e, 'wait_reason', None)))
        while self.hist and self.hist[0][0] < t - 6.0:
            self.hist.pop(0)
        floats = getattr(e, 'FLOATS', False)
        wall_ok = getattr(e, 'WALL_MOUNTED', False) or getattr(e, 'IGNORES_WALLS', False)
        # 1. 벽 속·방 밖·끝없는 낙하
        if not wall_ok:
            cx, cy = e.x, e.y + e.hb_h / 2
            self.cond('in_wall', room.tile_at_world(cx, cy) == room_module.SOLID, t, 0.2,
                      x=int(e.x), y=int(e.y), cell=(room.col_of(cx), room.row_of(cy)))
            edge = any(room.tile_at_world(e.x + s * (e.hb_w / 2 - 8), cy) == room_module.SOLID for s in (-1, 1))
            self.cond('edge_in_wall', edge, t, 0.3, x=int(e.x), y=int(e.y))
        out = not (0 <= e.x <= room.width) or e.y < -T or e.y > room.height
        self.cond('out_of_room', out, t, 0.2, x=int(e.x), y=int(e.y))
        if not floats:
            self.cond('endless_fall', (not e.on_ground and e.vy <= -config.MAX_FALL_SPEED + 1), t, 1.0, x=int(e.x), y=int(e.y))
        # 2. 멈춤: 쫓는 중인데 움직이지도 공격하지도 않는다
        if e.kind != 'eye' and e.state != 'IDLE':
            win = [h for h in self.hist if h[0] >= t - 4.0]
            span_ok = win and win[0][0] <= t - 3.95
            xs = [h[1] for h in win]
            ys = [h[2] for h in win]
            still = span_ok and max(xs) - min(xs) < 24 and max(ys) - min(ys) < 24
            no_att = span_ok and win[0][4] == self.engages and all(h[3] in ('CHASE',) for h in win)
            on = bool(still and no_att and p.state != 'DEAD')
            # E1-fix: 4초 내내 기다리는 까닭(공격 차례·동료 뒤 줄·닿을 수 없음)이 있었으면 막힘이 아니라 기다림으로 센다
            waits = [h[5] for h in win] if on else []
            waiting = bool(waits) and sum(1 for w in waits if w) >= 0.9 * len(waits) and not SPLIT_OFF   # 90% 넘게
            waits = [w for w in waits if w]
            if on and not waiting and 'stuck' not in self.open:
                self.reason = self.p.stuck_reason(e)
            if waiting and 'waiting' not in self.open:
                self.wait_why = max(set(waits), key=waits.count)
            self.cond('stuck', on and not waiting, t, 0.0, x=int(e.x), y=int(e.y), why=getattr(self, 'reason', {}))
            self.cond('waiting', waiting, t, 0.0, x=int(e.x), y=int(e.y), why=getattr(self, 'wait_why', None))
        # 3. 판 내내 못 봄 (끝에서 판정)
        # 4. 떨기: 좌우가 짧은 시간에 여러 번 뒤집힌다
        th = 60.0 if floats else 30.0          # 떠다니는 적의 둥실거림·순찰 끝의 돌아서기는 떨기로 치지 않는다
        sign = 1 if e.vx > th else -1 if e.vx < -th else 0
        if sign and self.last_sign and sign != self.last_sign and e.state != 'HIT':
            self.flips.append((t, e.x))
        if sign:
            self.last_sign = sign
        self.flips = [f for f in self.flips if f[0] >= t - 2.0]
        jit = len(self.flips) >= 5 and max(f[1] for f in self.flips) - min(f[1] for f in self.flips) < 80
        self.cond('jitter', jit, t, 0.0, x=int(e.x), y=int(e.y), state=e.state)
        # 5. 같은 자리 점프 되풀이
        if self.prev_ground and not e.on_ground and e.vy > 400 and e.state == 'CHASE':
            self.takeoffs.append((t, e.x, e.y))
        self.takeoffs = [k for k in self.takeoffs if k[0] >= t - 6.0]
        # E1: 같은 높이에서 뛴 것만 센다 (발판을 층층이 오르는 것은 같은 x라도 되풀이가 아니다)
        loop = (len(self.takeoffs) >= 3 and max(k[1] for k in self.takeoffs) - min(k[1] for k in self.takeoffs) < 60
                and (OLD_JUMP_LOOP or max(k[2] for k in self.takeoffs) - min(k[2] for k in self.takeoffs) < 60))
        self.cond('jump_loop', loop, t, 0.0, x=int(e.x), y=int(e.y), dy_player=int(p.y - e.y))
        # 6. 벽에 대고 걷기
        self.cond('wall_push', getattr(e, 'blocked_time', 0.0) >= 1.5, t, 0.0, x=int(e.x), y=int(e.y))
        # 7. 주인공이 위층에 있는데 아래에서 아무것도 못 한다 (땅에서 근접하는 적)
        melee = (not floats and not e.stats.get('approach') and e.kind not in ('cart',) and not getattr(e, 'BOSS', False))
        under = melee and p.y - e.y > 100 and abs(p.x - e.x) < 300 and e.on_ground
        if under and self.under_since is None:
            self.under_since = t
        if not under:
            self.under_since = None
        busy = self.under_since is not None and self.last_attack_t <= self.under_since
        if under and busy and t - self.under_since >= 6.0 and 'under_player' not in self.open:
            a = self.p.info.cell_of(e.x, e.y)
            b = self.p.info.cell_of(p.x, p.y)
            self.open['under_player'] = [self.under_since, True]
            self.p.event('under_player', e, self.under_since, x=int(e.x), y=int(e.y), path=self.p.info.path(a, b),
                         dy=int(p.y - e.y))
        elif not (under and busy) and 'under_player' in self.open:
            start, _ = self.open.pop('under_player')
            self.p.close('under_player', e, start, t)
        self.prev_state = e.state
        self.prev_ground = e.on_ground

    def finish(self, t):
        e = self.e
        for name, (start, done) in list(self.open.items()):
            if done:
                self.p.close(name, e, start, t)
        if not self.ever_seen and e.alive and e.state == 'IDLE':
            p = self.p.player
            s = e.stats
            why = 'dx' if abs(p.x - e.x) > s['sight'] else 'dy' if abs(p.y - e.y) >= s['sight_dy'] else 'los'
            self.p.event('never_engaged', e, 0.0, x=int(e.x), y=int(e.y), why=why, dx=int(p.x - e.x), dy=int(p.y - e.y))


# ----------------------------------------------------------------------------------------------------------------
class Probe:
    """판 하나: 방, 주인공, 적들, 지켜보는 눈, 사건 목록."""

    def __init__(self, room_name, kind, spot, seed, duration, phase=None, trace=False, cell=None):
        self.room_name, self.kind, self.spot, self.seed, self.duration = room_name, kind, spot, seed, duration
        self.phase, self.trace, self.cell = phase, trace, cell
        self.events = []
        self.engage_log = []

    def label(self):
        return dict(room=self.room_name, kind=self.kind, spot=self.spot, seed=self.seed,
                    **({'phase': self.phase} if self.phase else {}), **({'pcell': list(self.cell)} if self.cell else {}))   # 주인공 칸 (사건의 cell은 적 칸)

    def repro(self):
        s = f'python tools/ai_probe.py --room {self.room_name} --kind {self.kind} --spot {self.spot} --seed {self.seed}'
        if self.phase:
            s += f' --phase {self.phase}'
        if self.cell:
            s += f' --cell {self.cell[0]},{self.cell[1]}'
        return s + f' --time {int(self.duration)} --trace'

    def event(self, name, e, t, **detail):
        ev = dict(event=name, enemy=e.kind, t=round(t, 2), **self.label(), **detail)
        ev['repro'] = self.repro()
        self.events.append(ev)
        if self.trace:
            print(f'  [{t:6.2f}s] 사건 {name} {e.kind} {detail}')

    def close(self, name, e, start, t):
        for ev in reversed(self.events):
            if ev['event'] == name and ev['enemy'] == e.kind and ev['t'] == round(start, 2) and 'dur' not in ev:
                ev['dur'] = round(t - start, 2)
                break

    def engage(self, e):
        self.engage_log.append((round(REC.t, 2), e.kind, _pattern_of(e) if getattr(e, 'BOSS', False) else e.move))
        if self.trace:
            print(f'  [{REC.t:6.2f}s] 공격 {e.kind} {self.engage_log[-1][2]}')

    def stuck_reason(self, e):
        """멈춘 까닭을 쫓기 코드(enemy._do_chase)의 갈림길 순서대로 짚는다."""
        p = self.player
        s = e.stats
        dy = p.y - e.y
        d = abs(p.x - e.x)
        a = self.info.cell_of(e.x, e.y)
        b = self.info.cell_of(p.x, p.y)
        out = {'dx': int(p.x - e.x), 'dy': int(dy), 'path': self.info.path(a, b)}
        if abs(dy) >= s['reach_dy'] and d <= s.get('approach', s['attack_range']):
            out['why'] = 'height'          # 사거리 안이지만 높이 차이가 reach_dy 이상이라 공격을 고르지 못하고 서 있다
        elif s.get('keep_away') and d < s['keep_away']:
            out['why'] = 'keep_away'
        elif e.on_ground and hasattr(e, '_ally_ahead') and e._ally_ahead() is not None:
            out['why'] = 'ally'
        elif getattr(e, 'blocked_time', 0) > 0.2:
            out['why'] = 'wall'
        elif hasattr(e, '_hazard_ahead') and e._hazard_ahead():
            out['why'] = 'hazard'
        elif hasattr(e, '_floor_ahead') and not e._floor_ahead() and dy >= -100:
            out['why'] = 'ledge'
        elif e._speed() <= 0:
            out['why'] = 'static'
        else:
            out['why'] = 'other'
        return out

    # ----- 판 세우기 -----
    def setup(self):
        random.seed(self.seed)
        game_world.clear()
        effects.reset()
        REC.hits, REC.tags, REC.shots, REC.t = [], {}, {}, 0.0
        self.info = RoomInfo(self.room_name)
        self.room = Room.load(self.room_name)
        self.room.locked = True
        spots = self.info.spots()
        cell = self.cell or spots.get('entry' if self.spot == 'kite' else self.spot)
        px, py = self.info.world(cell)
        p = Player(px, py, self.room)
        p.mouse_x, p.mouse_y = px + 200, py + 60
        game_world.add_object(p, game_world.LAYER_PLAYER)
        self.player = REC.player = p
        for _ in range(5):
            game_world.update(DT)
        p.x, p.y, p.vx = px, py, 0.0
        rng = random.Random(f'probe:{self.room_name}:{self.kind}:{self.seed}')
        self.rng = rng
        import enemy_kinds
        if self.kind in BOSSES:
            bc = self.info.boss_cell
            bx, by = self.info.world(bc)
            bx += rng.uniform(-40, 40) if self.seed else 0
            if self.kind == 'gatekeeper':
                from gatekeeper import Gatekeeper
                b = Gatekeeper(bx, by, self.room, p)
            elif self.kind == 'ark':
                from ark import Ark
                b = Ark(bx, by, self.room, p)
            elif self.kind == 'origin':
                b = _make_origin(self.room, p, self.phase or 1)
            else:
                from boss import Boss
                b = Boss(bx, by, self.room, p)
            b.rng = random.Random(self.seed)
            frac = BOSS_PHASE_HP[self.kind].get(self.phase or 1, 1.0)
            b.hp = b.max_hp * frac
            if b not in game_world.world[game_world.LAYER_ENEMY]:
                game_world.add_object(b, game_world.LAYER_ENEMY)
            if self.phase and self.phase > 1:      # 페이즈 전환(포효·컷인)을 먼저 지나가게 한다
                for _ in range(int(2.0 / DT)):
                    game_world.update(DT)
                p.x, p.y, p.vx, p.vy = px, py, 0.0, 0.0
                for o in list(game_world.world[game_world.LAYER_EFFECT]):
                    game_world.remove_object(o)
        else:
            room_spawns = self.room.enemy_spawns
            for i, (x, y, _k) in enumerate(room_spawns):
                kind = self.kind
                if self.kind == 'shaman' and i > 0:
                    kind = 'slum'                  # 무당은 다른 적에게 보호막을 건다: 나머지 칸은 슬럼 폐인
                jx = rng.uniform(-24, 24) if self.seed else 0.0
                for e in enemy_kinds.make_pack(kind, x + jx, y, self.room, p):
                    e.rng = random.Random(f'{self.seed}:{i}:{e.x}')
                    game_world.add_object(e, game_world.LAYER_ENEMY)
        self.watches = {}

    def kite_step(self, t):
        """끌고 다니기: 가까운 적 반대쪽으로 뛰고, 막히거나 벽에 닿으면 뛰어오르고 방향을 바꾼다."""
        p = self.player
        st = self.__dict__.setdefault('_kite', {'dir': 1, 'last_x': p.x, 'stall': 0.0, 'next_jump': 1.0})
        foes = [e for e in game_world.world[game_world.LAYER_ENEMY] if e.alive]
        if foes:
            near = min(foes, key=lambda e: abs(e.x - p.x) + abs(e.y - p.y))
            if abs(near.x - p.x) < 260 and abs(near.y - p.y) < 200:
                st['dir'] = 1 if p.x >= near.x else -1
        if p.x < 2 * T:
            st['dir'] = 1
        elif p.x > self.room.width - 2 * T:
            st['dir'] = -1
        moved = abs(p.x - st['last_x'])
        st['stall'] = st['stall'] + DT if moved < 1.0 else 0.0
        st['last_x'] = p.x
        if st['stall'] > 0.25:
            p.request_jump()
            if st['stall'] > 1.2:
                st['dir'] = -st['dir']
                st['stall'] = 0.0
        if t >= st['next_jump']:
            p.request_jump()
            st['next_jump'] = t + self.rng.uniform(1.2, 3.0)
        p.right, p.left = st['dir'] > 0, st['dir'] < 0

    def run(self):
        self.setup()
        p = self.player
        t = 0.0
        stats = dict(boss_near=0.0, boss_shoot=0.0, overlap=0.0, queue=0.0, multi_windup=0.0, enemy_time=0.0)
        self.watches = {}
        for e in game_world.world[game_world.LAYER_ENEMY]:
            if hasattr(e, 'hb_h'):
                self.watches[id(e)] = Watch(e, self)
        while t < self.duration:
            if self.spot == 'kite':
                self.kite_step(t)
            else:
                p.left = p.right = False
            game_world.update(DT)
            t += DT
            REC.t = t
            if self.spot != 'kite' and self.kind in BOSSES:
                pass
            foes = [e for e in game_world.world[game_world.LAYER_ENEMY] if hasattr(e, 'hb_h')]
            for e in foes:
                if id(e) not in self.watches:
                    self.watches[id(e)] = Watch(e, self)
            for w in self.watches.values():
                w.step(t)
            self._crowd(foes, stats)
            b = REC.boss()
            if b is not None:
                cx, cy = b.center
                px, py = p.center
                clear = not self.room.line_blocked(px, py, cx, cy)
                if clear and abs(px - cx) < b.hb_w / 2 + 130 and abs(p.y - b.y) < 160:
                    stats['boss_near'] += DT
                if clear and math.hypot(px - cx, py - cy) < 700:
                    stats['boss_shoot'] += DT
            if self.trace and int(t / DT) % 60 == 0:
                for e in foes:
                    if e.alive:
                        print(f'  [{t:6.2f}s] {e.kind:<10} {e.state:<6} x={int(e.x):5} y={int(e.y):5} vx={int(e.vx):5}'
                              f' move={_pattern_of(e) if getattr(e, "BOSS", False) else e.move}')
        for w in self.watches.values():
            w.finish(t)
        self._shots()
        if self.kind in BOSSES:
            boss_hits = [h for h in REC.hits if h[1] != 'trap']     # 보스 몸·투사체·지형·증원 무엇이든 한 번이라도 맞았으면 안전하지 않다
            near = stats['boss_near'] / t
            shoot = stats['boss_shoot'] / t
            if not boss_hits and self.spot != 'kite' and (near > 0.15 or shoot > 0.5):
                ev = dict(event='safe_spot', enemy=self.kind, t=0.0, **self.label(), near=round(near, 2), shoot=round(shoot, 2),
                          x=int(p.x), y=int(p.y), repro=self.repro())
                self.events.append(ev)
            seq = [m for _t, k, m in self.engage_log if k == self.kind]
            run_, best, what = 1, 1, seq[0] if seq else None
            for x0, x1 in zip(seq, seq[1:]):
                run_ = run_ + 1 if x0 == x1 else 1
                if run_ > best:
                    best, what = run_, x1
            if best >= 4:                                   # 같은 패턴을 네 번 넘게 잇달아 쓴다 (크래셔 도약 막힘 등)
                self.events.append(dict(event='boss_repeat', enemy=self.kind, t=0.0, **self.label(), pattern=what,
                                        times=best, x=int(p.x), y=int(p.y), repro=self.repro()))
        return self.summary(stats, t)

    def _crowd(self, foes, stats):
        """여럿일 때: 같은 바닥에서 겹쳐 선 쌍, 줄 서서 기다림, 셋 넘게 동시에 예고."""
        ground = [e for e in foes if e.alive and e.on_ground and getattr(e, 'SPREAD', False)]
        stats['enemy_time'] += DT * len([e for e in foes if e.alive])
        for i, a in enumerate(ground):
            for b in ground[i + 1:]:
                if abs(a.y - b.y) < 40 and abs(a.x - b.x) < (a.hb_w + b.hb_w) / 4:
                    stats['overlap'] += DT
            if a.state == 'CHASE' and abs(a.vx) < 1 and a._ally_ahead() is not None:
                stats['queue'] += DT
        winding = sum(1 for e in foes if e.alive and e.state == 'ATTACK' and e.attack_time < e._windup_time())
        if winding >= 3:
            stats['multi_windup'] += DT

    def _shots(self):
        for sh in REC.shots.values():
            if sh['blocked'] and not sh['hit']:
                self.events.append(dict(event='wasted_shot', enemy=sh['kind'], t=sh['t'], **self.label(), type=sh['type'],
                                        x=sh['x'], y=sh['y'], repro=self.repro()))

    def summary(self, stats, t):
        by = {}
        for h in REC.hits:
            key = f'{h[1]}:{h[2]}'
            by[key] = by.get(key, 0) + 1
        uses = {}
        for _t, k, m in self.engage_log:
            key = f'{k}:{m}'
            uses[key] = uses.get(key, 0) + 1
        et = max(stats['enemy_time'], 1e-6)
        return dict(**self.label(), time=round(t, 1), hits=by, uses=uses, events=len(self.events),
                    overlap=round(stats['overlap'] / t, 3), queue=round(stats['queue'] / et, 3),
                    multi_windup=round(stats['multi_windup'] / t, 3),
                    boss_near=round(stats['boss_near'] / t, 3), boss_shoot=round(stats['boss_shoot'] / t, 3))


# ----------------------------------------------------------------------------------------------------------------
# 2) 밀기·끌기
def displace_room(room_name, kind, seed, verbose=False):
    """방의 여러 칸에서 적을 띄워 날려 보내고(벽 튕김), 크게 밀고, 사슬로 끈다. 2.5초 동안 벽 속·방 밖을 본다."""
    import combo
    import enemy_kinds
    info = RoomInfo(room_name)
    cells = sorted(c for c in info.g.stand_cells()
                   if info.valid(c) and (c in info.reach or c in set(info.spawns)))[seed % 3::3]
    events = []
    for cell in cells:
        for action in ('blow_L', 'blow_R', 'knock_L', 'knock_R', 'pull', 'launch'):
            game_world.clear()
            effects.reset()
            REC.hits, REC.tags, REC.shots, REC.t = [], {}, {}, 0.0
            room = Room.load(room_name)
            room.locked = True
            ex, ey = info.world(cell)
            px, py = info.world(info.entry)
            p = Player(px, py, room)
            p.mouse_x, p.mouse_y = px, py
            game_world.add_object(p, game_world.LAYER_PLAYER)
            e = enemy_kinds.make(kind, ex, ey, room, p)
            if any(room.tile_at_world(e.x + s * (e.hb_w / 2 - 1), e.y + k * e.hb_h / 4) == room_module.SOLID
                   for s in (-1, 1) for k in (1, 2, 3)):
                continue                                  # 몸이 처음부터 벽에 걸치는 칸 (넓은 적): 밀기 시험에서는 뺀다
            e.hp = e.max_hp = 99999
            game_world.add_object(e, game_world.LAYER_ENEMY)
            pr = Probe(room_name, kind, 'displace', seed, 2.5)
            pr.player, pr.room, pr.info = p, room, info
            w = Watch(e, pr)
            for _ in range(10):
                game_world.update(DT)
            if action.startswith('blow'):
                side = 1 if action.endswith('R') else -1
                combo.launch(e, config.JUGGLE_RISE)
                game_world.update(DT)
                e.take_damage(1, from_x=e.x - side * 40, knock=config.KNOCK_BIG)
            elif action.startswith('knock'):
                side = 1 if action.endswith('R') else -1
                e.take_damage(1, from_x=e.x - side * 40, knock=config.KNOCK_BIG * 2)
            elif action == 'launch':
                combo.launch(e, config.Y3_GAUNTLET_EXEC_LAUNCH if hasattr(config, 'Y3_GAUNTLET_EXEC_LAUNCH') else 900.0)
            t = 0.0
            while t < 2.5:
                if action == 'pull' and t < 0.8:          # 사슬 끌기: 초당 700px로 주인공 쪽 (weapon.py 199줄과 같은 걸음)
                    e.hold(0.3)
                    want = p.x - e.x
                    e.pull_step(max(-700.0 * DT, min(700.0 * DT, want)))
                game_world.update(DT)
                p.x, p.y, p.vx = px, py, 0.0
                t += DT
                REC.t = t
                w.step(t)
            w.finish(t)
            for ev in pr.events:
                if ev['event'] in ('in_wall', 'edge_in_wall', 'out_of_room', 'endless_fall'):
                    ev.update(action=action, start_cell=list(cell), spot='displace',
                              repro=f'python tools/ai_probe.py --displace --room {room_name} --kind {kind} --seed {seed}')
                    events.append(ev)
                    if verbose:
                        print(' ', ev)
    return events


# ----------------------------------------------------------------------------------------------------------------
# 3) 보스 봇 싸움 (balance_sim의 봇, 실제 보스방)
ORIGIN_LIMIT = 240.0          # N-00은 목표 싸움 길이가 90~150초라 넉넉히 본다


def _make_origin(room, p, phase):
    """N-00 원형: 아크가 쓰러진 뒤처럼 방 위에서 내려온 상태로 만든다 (내려오기는 건너뛴다).
    phase 3이면 동료 단계를 지난 것으로 둔다."""
    import origin
    b = origin.spawn(room, p)
    b.finish_intro()
    if phase >= 3:
        b.phase, b.command_done = 3, True
    return b


def boss_fight(kind, weapon_id, bot, seed, limit=150.0):
    import balance_sim
    import gauge_orbs
    options.test_mode = False
    random.seed(seed)
    game_world.clear()
    effects.reset()
    REC.hits, REC.tags, REC.shots, REC.t = [], {}, {}, 0.0
    info = RoomInfo(BOSSES[kind])
    room = Room.load(BOSSES[kind])
    room.locked = True
    px, py = info.world(info.entry)
    p = Player(px, py, room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    REC.player = p
    gauge_orbs.attach(p)
    for _ in range(20):
        game_world.update(DT)
    if weapon_id != 'pipe':
        p.give_weapon(weapon_id)
    p.attack_held = False
    bx, by = info.world(info.boss_cell)
    if kind == 'gatekeeper':
        from gatekeeper import Gatekeeper
        b = Gatekeeper(bx, by, room, p)
    elif kind == 'ark':
        from ark import Ark
        b = Ark(bx, by, room, p)
    elif kind == 'origin':
        b = _make_origin(room, p, 1)
        limit = max(limit, ORIGIN_LIMIT)
    else:
        from boss import Boss
        b = Boss(bx, by, room, p)
    b.rng = random.Random(seed)
    if b not in game_world.world[game_world.LAYER_ENEMY]:
        game_world.add_object(b, game_world.LAYER_ENEMY)
    pr = Probe(BOSSES[kind], kind, 'bot', seed, limit)
    pr.player, pr.room, pr.info = p, room, info
    w = Watch(b, pr)
    allies = {}
    state, t, result = {}, 0.0, 'timeout'
    phase_t = {}
    while t < limit:
        balance_sim.bot_step(p, bot, weapon_id, state)
        game_world.update(DT)
        p.gauge.tick(DT, False)
        t += DT
        REC.t = t
        w.step(t)
        for e in game_world.world[game_world.LAYER_ENEMY]:          # O3: N-00의 동료도 끼임·멈춤을 본다
            if e is not b and hasattr(e, 'hb_h') and id(e) not in allies:
                allies[id(e)] = Watch(e, pr)
        for aw in allies.values():
            aw.step(t)
        ph = getattr(b, 'phase', 1)
        phase_t.setdefault(ph, round(t, 1))
        if p.state == 'DEAD':
            result = 'dead'
            break
        if not b.alive:
            result = 'win'
            break
    options.test_mode = True
    uses, hits = {}, {}
    for _t, _k, m in pr.engage_log:
        if _k == kind:
            uses[m] = uses.get(m, 0) + 1
    for _t, k, m in REC.hits:
        key = m if k == kind else f'{m}' if m == 'call' else f'{k}:{m}'
        hits[key] = hits.get(key, 0) + 1
    seq = [m for _t, k, m in pr.engage_log if k == kind]
    longest, run_ = 1, 1
    for a, c in zip(seq, seq[1:]):
        run_ = run_ + 1 if a == c else 1
        longest = max(longest, run_)
    return dict(kind=kind, weapon=weapon_id, bot=bot, seed=seed, result=result, time=round(t, 1), hp_end=p.hp,
                uses=uses, hits=hits, phase_t=phase_t, longest_repeat=longest if seq else 0, seq=seq[:40],
                events=[ev['event'] for ev in pr.events])


def bossbot(seeds, weapons=('pipe', 'pistol', 'gauntlet', 'chain'), bots=('dodge', 'stand')):
    rows = []
    for kind in BOSSES:
        for wpn in weapons:
            for bot in bots:
                runs = [boss_fight(kind, wpn, bot, s) for s in range(seeds)]
                rows.extend(runs)
                wins = [r for r in runs if r['result'] == 'win']
                print(f'{kind:<11}{wpn:<9}{bot:<6} 승률 {len(wins) / len(runs):>4.0%}  처치 '
                      f'{(sum(r["time"] for r in wins) / len(wins)) if wins else 0:5.1f}초', flush=True)
    return rows


def bossbot_table(rows):
    """보스마다: 승률(무기별), 패턴별 쓴 수와 맞힌 수(봇 dodge·stand 합)."""
    out = {}
    for kind in BOSSES:
        rs = [r for r in rows if r['kind'] == kind]
        if not rs:
            continue
        wins = {}
        for w in sorted({r['weapon'] for r in rs}):
            for b in sorted({r['bot'] for r in rs}):
                sub = [r for r in rs if r['weapon'] == w and r['bot'] == b]
                ok = [r for r in sub if r['result'] == 'win']
                wins[f'{w}/{b}'] = dict(win=round(len(ok) / len(sub), 2),
                                        ttk=round(sum(r['time'] for r in ok) / len(ok), 1) if ok else None)
        uses, hits = {}, {}
        for r in rs:
            for k, v in r['uses'].items():
                uses[k] = uses.get(k, 0) + v
            for k, v in r['hits'].items():
                hits[k] = hits.get(k, 0) + v
        out[kind] = dict(wins=wins, uses=uses, hits=hits,
                         longest_repeat=max(r['longest_repeat'] for r in rs))
    return out


# ----------------------------------------------------------------------------------------------------------------
def boss_cells(room_name):
    info = RoomInfo(room_name)
    cells = sorted(info.reach)
    return cells                                   # 설 수 있는 칸 전부 (계단 바로 옆처럼 한 칸 차이로 갈리는 곳이 있다)


def sweep(rooms, kinds, spots, seeds, duration, boss_time, phases=True, progress=True):
    runs, events = [], []
    started = time.time()
    for room_name in rooms:
        for kind in kinds:
            if kind in BOSSES:
                continue
            for spot in spots:
                for seed in range(seeds):
                    pr = Probe(room_name, kind, spot, seed, duration)
                    runs.append(pr.run())
                    events.extend(pr.events)
        if progress:
            print(f'  {room_name}: 사건 {len(events)}  ({time.time() - started:.0f}초)', flush=True)
    for kind in kinds:
        if kind not in BOSSES:
            continue
        arena = BOSSES[kind]
        for phase in (sorted(BOSS_PHASE_HP[kind]) if phases else [1]):
            for cell in boss_cells(arena):
                for seed in range(seeds):
                    pr = Probe(arena, kind, 'cell', seed, boss_time, phase=phase, cell=cell)
                    runs.append(pr.run())
                    events.extend(pr.events)
            for seed in range(seeds):
                pr = Probe(arena, kind, 'kite', seed, boss_time, phase=phase)
                runs.append(pr.run())
                events.extend(pr.events)
        if progress:
            print(f'  {kind}: 사건 {len(events)}  ({time.time() - started:.0f}초)', flush=True)
    return runs, events


def count_table(events):
    """(사건, 적) -> 횟수"""
    out = {}
    for ev in events:
        key = f"{ev['event']}|{ev['enemy']}"
        out[key] = out.get(key, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: (-SEVERITY.get(kv[0].split('|')[0], 0), -kv[1])))


def markdown(runs, events, disp=None):
    lines = ['| 사건 | 적 | 횟수 | 판 수(그 적이 나온 판) | 대표 재현 명령 |', '|---|---|---|---|---|']
    runs_by_kind = {}
    for r in runs:
        runs_by_kind[r['kind']] = runs_by_kind.get(r['kind'], 0) + 1
    seen = {}
    for ev in events:
        seen.setdefault((ev['event'], ev['enemy']), []).append(ev)
    for key, n in count_table(events).items():
        name, kind = key.split('|')
        evs = seen[(name, kind)]
        nruns = len({(e['room'], e['kind'], e['spot'], e['seed'], e.get('phase'), str(e.get('pcell'))) for e in evs})
        lines.append(f"| {name} | {kind} | {n} | {nruns}/{runs_by_kind.get(evs[0]['kind'], '?')} | `{evs[0]['repro']}` |")
    if disp is not None:
        lines += ['', '밀기·끌기:', '', '| 사건 | 적 | 기술 | 횟수 |', '|---|---|---|---|']
        agg = {}
        for ev in disp:
            k = (ev['event'], ev['enemy'], ev['action'])
            agg[k] = agg.get(k, 0) + 1
        for (a, b, c), n in sorted(agg.items(), key=lambda kv: -kv[1]):
            lines.append(f'| {a} | {b} | {c} | {n} |')
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--room', nargs='*', help='방 템플릿 (기본: 전투방 전부 + 보스방)')
    ap.add_argument('--kind', nargs='*', help='적 종류 (기본: 일반 적 전부 + 보스 셋)')
    ap.add_argument('--spot', nargs='*', default=list(SPOTS), help='주인공 자리 (entry high low far hide kite, 보스는 cell)')
    ap.add_argument('--seeds', type=int, default=2)
    ap.add_argument('--seed', type=int, help='시드 하나만 (재현용)')
    ap.add_argument('--time', type=float, default=30.0)
    ap.add_argument('--boss-time', type=float, default=30.0)
    ap.add_argument('--phase', type=int, help='보스 페이즈 (재현용)')
    ap.add_argument('--cell', help='보스 조사: 주인공 칸 "열,줄" (재현용)')
    ap.add_argument('--trace', action='store_true', help='판 하나를 시간순으로 찍는다')
    ap.add_argument('--displace', action='store_true', help='밀기·끌기 조사')
    ap.add_argument('--bossbot', action='store_true', help='보스 봇 싸움 (무기 넷)')
    ap.add_argument('--save', help='결과 JSON 저장 (고치기 전 기준)')
    ap.add_argument('--compare', help='저장한 기준과 사건 수 비교')
    ap.add_argument('--md', help='사건 표를 마크다운으로 쓴다')
    ap.add_argument('--events', help='사건 전부를 JSON으로 쓴다 (shots/ 같은 커밋하지 않는 곳)')
    ap.add_argument('--merge', nargs='*', help='따로 돌린 --events 파일들을 합쳐 --save/--md를 만든다 (방·보스를 나눠 돌릴 때)')
    a = ap.parse_args()
    import gauge_orbs  # noqa: F401  (게임과 같은 모듈을 먼저 읽어 둔다)
    install()
    options.test_mode = True
    started = time.time()

    if a.bossbot:
        rows = bossbot(a.seeds)
        table = bossbot_table(rows)
        print(json.dumps(table, ensure_ascii=False, indent=1))
        if a.save:
            with open(a.save, 'w', encoding='utf-8') as f:
                json.dump(dict(bossbot=table, runs=rows), f, ensure_ascii=False, indent=1)
        return

    rooms = a.room or list(COMBAT_ROOMS)
    kinds = a.kind or (list(KINDS) + list(BOSSES))
    if a.displace:
        disp = []
        for room_name in rooms:
            for kind in (k for k in kinds if k in GROUND_KINDS):
                for seed in ([a.seed] if a.seed is not None else range(a.seeds)):
                    disp.extend(displace_room(room_name, kind, seed, verbose=a.trace))
            print(f'  {room_name}: 사건 {len(disp)}', flush=True)
        agg = {}
        for ev in disp:
            k = f"{ev['event']}|{ev['enemy']}|{ev['action']}"
            agg[k] = agg.get(k, 0) + 1
        print(json.dumps(agg, ensure_ascii=False, indent=1))
        if a.save:
            with open(a.save, 'w', encoding='utf-8') as f:
                json.dump(dict(displace=agg, examples=disp[:60]), f, ensure_ascii=False, indent=1)
        return

    if a.trace or a.seed is not None:            # 판 하나 다시 일으키기
        seed = a.seed or 0
        for room_name in rooms:
            for kind in kinds:
                for spot in a.spot:
                    cell = tuple(int(v) for v in a.cell.split(',')) if a.cell else None
                    sp = 'cell' if cell else spot
                    pr = Probe(room_name, kind, sp, seed, a.time, phase=a.phase, trace=a.trace, cell=cell)
                    r = pr.run()
                    print(f'{room_name} {kind} {sp} 시드 {seed}: 사건 {len(pr.events)}, 맞힘 {r["hits"]}, 공격 {r["uses"]}')
                    for ev in pr.events:
                        print('   ', {k: v for k, v in ev.items() if k != 'repro'})
                    if cell:
                        break
        return

    if a.merge:
        runs, events = [], []
        for path in a.merge:
            d = json.load(open(path, encoding='utf-8'))
            runs += d['runs']
            events += d['events']
        rooms = sorted({r['room'] for r in runs})
        kinds = sorted({r['kind'] for r in runs})
    else:
        runs, events = sweep(rooms, kinds, a.spot, a.seeds, a.time, a.boss_time)
    counts = count_table(events)
    print(f'판 {len(runs)}개, 사건 {len(events)}개, {time.time() - started:.0f}초')
    for k, v in counts.items():
        print(f'  {k:<34}{v:>5}')
    if a.md:
        with open(a.md, 'w', encoding='utf-8') as f:
            f.write(markdown(runs, events) + '\n')
    if a.events:
        with open(a.events, 'w', encoding='utf-8') as f:
            json.dump(dict(runs=runs, events=events), f, ensure_ascii=False, indent=0)
    if a.save:
        with open(a.save, 'w', encoding='utf-8') as f:
            json.dump(dict(settings=dict(rooms=rooms, kinds=kinds, spots=a.spot, seeds=a.seeds, time=a.time,
                                         boss_time=a.boss_time), counts=counts), f, ensure_ascii=False, indent=1)
        print('저장:', a.save)
    if a.compare:
        base = json.load(open(a.compare, encoding='utf-8'))['counts']
        keys = sorted(set(base) | set(counts))
        print('기준과 비교 (기준 -> 지금):')
        for k in keys:
            if base.get(k, 0) != counts.get(k, 0):
                print(f'  {k:<34}{base.get(k, 0):>5} -> {counts.get(k, 0)}')


if __name__ == '__main__':
    main()
