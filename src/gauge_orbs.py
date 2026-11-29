"""W-E 게이지 구슬 (2026-11-29 사용자: "공격시 상대로부터 동그란 빛나는 작은 구가 나와서 그걸 주인공에게 흡수되는 걸 추가하자. 1퍼당 1개로해서").

타격·처치로 오르는 게이지는 haze_gauge.HazeGauge.add가 양을 정해 '날아오는 중' 장부(pending)에 넣고, 여기서 구슬을 띄운다.
H8 (2026-11-30 사용자: "상대 주변으로 한번 빠졋다가 슈웅 들어오자. 위아래로 빠져서 주인공으로 날라오도록"):
구슬은 맞은 적 주변에서 위·아래로 갈라져 튀어 나가고(빠르게 감속) -> 잠깐 멈칫 -> 가속하며 휘어져 주인공에게 빨려 든다.
비행은 ORB_FLIGHT_MIN~MAX초, 닿는 순간 gauge.absorb로 그 양이 오른다. 아래로 빠진 구슬은 바닥 위에서 꺾인다.
그림은 구운 시트(tools/make_fx2.py의 'gauge-orb' 반복 시트와 'orb-pop' 흡수 반짝임, 꼬리는 'dots', haze-fx 절차)만 쓴다.
무기 코드는 고치지 않는다: 어느 적에게서 나올지는 Enemy.take_damage가 note_source로 알려 준다.
"""
import math
import random
import time

import assets
import config
import effects
import game_world

_source = None          # 가장 최근에 맞은 적 (구슬이 나오는 자리)
_rng = random.Random(29)
_last_swoop = -1e9      # 마지막 '슈웅' 소리를 낸 실제 시각 (몰려도 한 번만)
TRAIL = 6               # 꼬리를 그릴 지난 자리 수 (프레임)
TRAIL_STEP = 5.0        # 꼬리 점 사이 간격(px)
TRAIL_LEN = 44.0        # 꼬리 길이 상한(px): 빨려 들 때 뒤로 짧은 빛 꼬리
TRAIL_COLOR = (90, 235, 220)


def reset():
    """방·모드를 옮겼다: 앞 방의 적을 잊는다 (F2 1-12, 지워진 적을 붙잡고 있지 않게)."""
    global _source, _last_swoop
    _source = None
    _last_swoop = -1e9


def note_source(enemy):
    """적이 피해를 받았다: 곧 이어질 타격·처치 게이지의 구슬은 이 적에게서 나온다."""
    global _source
    _source = enemy


def attach(player):
    """플레이어의 게이지에 구슬을 켠다 (플레이 모드·밸런스 봇). config.GAUGE_ORBS가 False면 아무것도 하지 않는다."""
    if not config.GAUGE_ORBS:
        return
    player.gauge.orb_spawner = lambda gauge, ids, reason: spawn(player, gauge, ids, reason)


def _origin(player):
    e = _source
    px, py = player.center
    if e is not None:
        ex, ey = e.center
        if math.hypot(ex - px, ey - py) <= config.ORB_SOURCE_RANGE:
            return ex, ey
    face = getattr(player, 'face_dir', 1) or 1
    return px + face * 60, py


def spawn(player, gauge, ids, reason):
    sx, sy = _origin(player)
    n = len(ids)
    group = {'left': n, 'got': 0.0}               # 한 번에 나온 묶음: 마지막 구슬이 닿을 때 합계 글자(+3%)와 몸 빛을 한 번
    for i, orb_id in enumerate(ids):
        game_world.add_object(GaugeOrb(player, gauge, orb_id, sx, sy, i, n, _rng, group), game_world.LAYER_EFFECT)


def flight_time(index):
    return min(config.ORB_FLIGHT_MAX, config.ORB_FLIGHT_MIN + index * config.ORB_STAGGER)


def _floor_under(room, x, y):
    """(x, y) 아래로 가장 가까운 바닥(막힌 칸·한쪽 발판)의 윗면 y. 방이 없거나 12칸 안에 없으면 None."""
    if room is None:
        return None
    import room as room_module
    col, row = room.col_of(x), room.row_of(y)
    for r in range(max(0, row), row + 12):
        if room.tile_at(col, r) in (room_module.SOLID, room_module.ONEWAY):
            return room.tile_top(r)
    return None


def _swoop(group):
    """묶음의 첫 구슬이 빨려 들기 시작할 때 '슈웅' 한 번 (궁극기처럼 묶음이 몰려도 ORB_SWOOP_GAP 안에는 한 번)."""
    global _last_swoop
    if group.get('swoop'):
        return
    group['swoop'] = True
    now = time.perf_counter()
    if now - _last_swoop >= config.ORB_SWOOP_GAP:
        _last_swoop = now
        assets.play_new('orb_swoop')


class GaugeOrb:
    """게이지 구슬 하나 (H8): ① 튀어 나감 ORB_POP_TIME - 맞은 자리에서 위(짝수 번째)·아래(홀수 번째)로 갈라지고, 같은 쪽 구슬끼리
    주인공 반대쪽으로 부채꼴, 빠르게 감속 ② 멈칫 ORB_HOVER_TIME(같은 번의 뒤 구슬은 조금 더) ③ 빨려 듦 - 튀어 나가던 쪽으로
    조금 더 휘었다가(베지어 조절점) 주인공 몸 가운데로, 진행 = u^ORB_SUCK_POW라 가까워질수록 빨라진다.
    닿는 시간이 정해져 있어(flight) 게이지가 늦게 오르는 체감이 짧고 일정하다."""

    def __init__(self, player, gauge, orb_id, sx, sy, index, count, rng, group=None):
        self.player, self.gauge, self.orb_id = player, gauge, orb_id
        self.group = group if group is not None else {'left': 1, 'got': 0.0}
        self.sx = sx + rng.uniform(-14, 14)
        self.sy = sy + rng.uniform(-18, 18)
        self.flight = flight_time(index)
        px, _py = player.center
        away = 1 if self.sx >= px else -1
        self.dir = 1 if index % 2 == 0 else -1                           # 위(1)·아래(-1)로 번갈아: 한 번에 나온 구슬이 위아래로 갈라진다
        same = list(range(index % 2, count, 2))
        m = len(same)
        k = same.index(index) / (m - 1) if m > 1 else 0.5                  # 같은 쪽 안에서의 차례 0~1 (부채꼴)
        dx = away * (6 + k * config.ORB_POP_SIDE + rng.uniform(-6, 10))   # 주인공 반대쪽으로 부채꼴: 튀어 나가는 동안 다가오지 않는다
        dy = self.dir * rng.uniform(*config.ORB_POP_REACH) * (1 - 0.18 * k)
        floors = [f for f in (_floor_under(getattr(player, 'room', None), x, self.sy) for x in (self.sx, self.sx + dx))
                  if f is not None]
        self.floor = max(floors) + config.ORB_FLOOR_GAP if floors else None
        if self.floor is not None:
            self.sy = max(self.sy, self.floor)
            if self.sy + dy < self.floor:                                 # 아래로 빠지다 바닥 위에서 꺾인다: 모자란 높이만큼 옆으로
                lost = self.floor - (self.sy + dy)
                dy = self.floor - self.sy
                dx += away * lost * 0.7
        self.dx, self.dy = dx, dy
        n = math.hypot(dx, dy) or 1.0
        self.ux, self.uy = dx / n, dy / n
        self.hover = config.ORB_HOVER_TIME + index * config.ORB_STAGGER * 0.5
        self.suck = max(0.1, self.flight - config.ORB_POP_TIME - self.hover)
        self.x, self.y = self.sx, self.sy
        self.t = 0.0
        self.phase = rng.uniform(0, 1)
        self.trail = []

    def _pos(self):
        t = self.t
        pop = config.ORB_POP_TIME
        if t < pop:                                                       # ① 튀어 나감 (out-cubic: 처음이 가장 빠르다)
            e = 1 - (1 - t / pop) ** 3
            return self.sx + self.dx * e, self.sy + self.dy * e
        hx, hy = self.sx + self.dx, self.sy + self.dy
        t -= pop
        drift = 5.0
        if t < self.hover:                                                # ② 멈칫 (튀던 쪽으로 몇 px만 더 밀린다)
            e = 1 - (1 - t / self.hover) ** 2
            return hx + self.ux * drift * e, hy + self.uy * drift * e
        hx, hy = hx + self.ux * drift, hy + self.uy * drift
        _swoop(self.group)
        u = min(1.0, (t - self.hover) / self.suck)                       # ③ 빨려 듦: 가속하며 휘어 들어온다
        s = u ** config.ORB_SUCK_POW
        cx, cy = hx + self.ux * 46, hy + self.uy * 46
        tx, ty = self.player.center
        a, b, c = (1 - s) ** 2, 2 * (1 - s) * s, s * s
        return a * hx + b * cx + c * tx, a * hy + b * cy + c * ty

    def update(self, dt):
        self.t += dt
        self.trail.append((self.x, self.y))
        del self.trail[:-TRAIL]
        x, y = self._pos()
        if self.floor is not None and self.player.center[1] >= self.floor:
            y = max(y, self.floor)                                        # 바닥을 뚫고 들어가 보이지 않는 일이 없게
        self.x, self.y = x, y
        if self.t >= self.flight:
            self._arrive()

    def _arrive(self):
        game_world.remove_object(self)
        got = self.gauge.absorb(self.orb_id)
        g = self.group
        g['left'] -= 1
        p = self.player
        if got is not None:
            g['got'] += got
            cx, cy = p.center
            effects.spawn('orb-pop', cx + _rng.uniform(-10, 10), cy + _rng.uniform(-12, 12), duration=0.22)
        if g['left'] <= 0 and g['got'] > 0:                              # 묶음의 마지막: 합계 글자와 몸 빛 (구슬마다 띄우면 겹친다)
            p.absorb_glow = effects.ABSORB_GLOW * 0.4
            assets.play_new('orb_absorb')                                # W-F: 묶음이 다 들어온 순간 작은 반짝 (예전 묶음은 조용히)
            import drama
            drama.gauge_number(p.x, p.y + config.PLAYER_HB_H + 40, g['got'], (130, 235, 225))

    def draw(self):
        pts = self._tail()
        n = len(pts)
        sucking = self.t >= config.ORB_POP_TIME + self.hover
        for i, (tx, ty) in enumerate(pts):                                 # 꼬리: 머리에서 멀수록 옅은 둥근 점 (구운 dots 시트)
            f = 1 - i / max(1, n)
            effects.draw_dot(tx, ty, TRAIL_COLOR, 0, alpha=0.12 + 0.55 * f, glow=sucking and i < 2)
        effects.draw_loop('gauge-orb', int(self.x) // 2 * 2, int(self.y) // 2 * 2, self.t + self.phase * 0.4)

    def _tail(self):
        """지난 자리를 따라 머리 뒤로 TRAIL_STEP 간격의 점 (TRAIL_LEN까지). 빠를수록 길고, 멈칫할 때는 거의 없다."""
        out = []
        hx, hy = self.x, self.y
        dist, want = 0.0, TRAIL_STEP
        for qx, qy in reversed(self.trail):
            seg = math.hypot(qx - hx, qy - hy)
            while seg > 1e-6 and dist + seg >= want and want <= TRAIL_LEN:
                f = (want - dist) / seg
                out.append((hx + (qx - hx) * f, hy + (qy - hy) * f))
                want += TRAIL_STEP
            dist += seg
            hx, hy = qx, qy
            if want > TRAIL_LEN:
                break
        return out
