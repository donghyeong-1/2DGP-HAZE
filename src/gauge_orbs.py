"""W-E 게이지 구슬 (2026-11-29 사용자: "공격시 상대로부터 동그란 빛나는 작은 구가 나와서 그걸 주인공에게 흡수되는 걸 추가하자. 1퍼당 1개로해서").

타격·처치로 오르는 게이지는 haze_gauge.HazeGauge.add가 양을 정해 '날아오는 중' 장부(pending)에 넣고, 여기서 구슬을 띄운다.
구슬은 맞은 적 자리에서 튀어나와 휘어 들어오며 ORB_FLIGHT_MIN~MAX초 뒤 주인공 몸에 닿는다. 닿는 순간 gauge.absorb로 그 양이 오른다.
그림은 구운 시트(tools/make_fx2.py의 'gauge-orb' 반복 시트와 'orb-pop' 흡수 반짝임, haze-fx 절차)만 쓴다.
무기 코드는 고치지 않는다: 어느 적에게서 나올지는 Enemy.take_damage가 note_source로 알려 준다.
"""
import math
import random

import assets
import config
import effects
import game_world

_source = None          # 가장 최근에 맞은 적 (구슬이 나오는 자리)
_rng = random.Random(29)
TRAIL = 4               # 꼬리 점 수
TRAIL_COLOR = (90, 235, 220)


def reset():
    """방·모드를 옮겼다: 앞 방의 적을 잊는다 (F2 1-12, 지워진 적을 붙잡고 있지 않게)."""
    global _source
    _source = None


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


class GaugeOrb:
    """게이지 구슬 하나: 맞은 자리에서 주인공 반대쪽·위로 튀어나왔다가(베지어 곡선의 조절점) 주인공 몸 가운데로 빨려 든다.
    닿는 시간이 정해져 있어(flight) 게이지가 늦게 오르는 체감이 짧고 일정하다."""

    def __init__(self, player, gauge, orb_id, sx, sy, index, count, rng, group=None):
        self.player, self.gauge, self.orb_id = player, gauge, orb_id
        self.group = group if group is not None else {'left': 1, 'got': 0.0}
        self.sx = sx + rng.uniform(-14, 14)
        self.sy = sy + rng.uniform(-18, 18)
        self.x, self.y = self.sx, self.sy
        self.flight = flight_time(index)
        px, py = player.center
        away = 1 if self.sx >= px else -1                                # 맞은 자리의 섬광에 묻히지 않게 위로 솟았다가 (주인공 반대쪽으로 조금)
        spread = (index - (count - 1) / 2) * 0.32 + rng.uniform(-0.2, 0.2)
        ang = math.pi / 2 - away * 0.45 + spread
        reach = rng.uniform(110, 170)
        self.cx = self.sx + math.cos(ang) * reach
        self.cy = self.sy + math.sin(ang) * reach
        self.t = 0.0
        self.phase = rng.uniform(0, 1)
        self.trail = []

    def update(self, dt):
        self.t += dt
        u = min(1.0, self.t / self.flight)
        s = u ** 1.35                                                    # 처음엔 튀어나오고, 끝에선 빨려 든다
        tx, ty = self.player.center
        a, b, c = (1 - s) ** 2, 2 * (1 - s) * s, s * s
        self.trail.append((self.x, self.y))
        del self.trail[:-TRAIL]
        self.x = a * self.sx + b * self.cx + c * tx
        self.y = a * self.sy + b * self.cy + c * ty
        if u >= 1.0:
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
        n = len(self.trail)
        for i, (tx, ty) in enumerate(self.trail):                         # 꼬리: 뒤로 갈수록 옅은 둥근 점 (구운 dots 시트)
            effects.draw_dot(tx, ty, TRAIL_COLOR, 0, alpha=0.2 + 0.45 * (i + 1) / max(1, n), glow=False)
        effects.draw_loop('gauge-orb', int(self.x) // 2 * 2, int(self.y) // 2 * 2, self.t + self.phase * 0.4)
