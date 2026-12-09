"""E1 3부 (2026-12-09): 닿을 수 없을 때 종류마다 하는 일, 무리(드론 자리·근접 적 양쪽·동시 공격 수). 창 없이: python tests/test_e1_crowd.py

주인공이 닿을 수 없는 위층에 있어도 아래 적이 정해진 시간 안에 무언가를 한다(슬럼 고철 던지기, 간수 울림 찍기,
기사 순간이동). 드론은 자리를 나눠 쓰고, 근접 적은 줄 서지 않고 양쪽으로 가며, 동시에 공격하는 적은 ATTACK_TOKENS까지.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import options  # noqa: E402
from room import Room  # noqa: E402

T = config.TILE
DT = 1 / 60
# 20칸 x 12줄: 왼쪽 위 높은 단(1~4열, 5줄, 바닥에서 6줄 위 = 아무도 못 오른다), 오른쪽 낮은 단(13~16열, 8줄, 3줄 위)
ROWS = [
    '####################',
    '#..................#',
    '#..................#',
    '#..................#',
    '#..................#',
    '#####..............#',
    '#..................#',
    '#..................#',
    '#............####..#',
    '#..................#',
    '#..................#',
    '####################',
]
FLAT = ['#' * 32] + ['#' + '.' * 30 + '#'] * 10 + ['#' * 32]


def _world(rows, hx, hy_row):
    """주인공을 hy_row 줄 바닥 윗면(그 줄 = 단단한 칸의 줄)에 세운다."""
    from player import Player
    game_world.clear()
    effects.reset()
    room = Room(rows)
    room.locked = True
    p = Player(hx, room.tile_top(hy_row), room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    return room, p


def _add(kind, x, room, p, row=11):
    import enemy_kinds
    e = enemy_kinds.make(kind, x, room.tile_top(row), room, p)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return e


def _run(seconds, p=None, hold=None, each=None):
    for _ in range(int(seconds * 60)):
        game_world.update(DT)
        if hold:
            p.x, p.vx = hold, 0.0
        if each and each():
            return True
    return False


def _spawned(kind_name):
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == kind_name]


class _Spy:
    """game_world.add_object를 엿봐 만든 물체(고철·충격파)를 모은다."""

    def __init__(self):
        self.made = []
        self.orig = game_world.add_object

    def __enter__(self):
        def spy(o, layer):
            self.made.append(o)
            return self.orig(o, layer)
        game_world.add_object = spy
        return self

    def __exit__(self, *a):
        game_world.add_object = self.orig


# ----- 1. 닿을 수 없을 때 -----
def test_slum_tosses_scrap_at_unreachable_hero_above():
    import projectile
    options.test_mode = True
    try:
        room, p = _world(ROWS, 2 * T + 30, 5)
        e = _add('slum', 9 * T + 30, room, p)
        with _Spy() as spy:
            _run(6, p, hold=2 * T + 30)
        lobs = [o for o in spy.made if isinstance(o, projectile.Lob)]
        assert lobs, '슬럼이 위층 주인공에게 아무것도 안 했다'
        assert lobs[0].damage == config.SLUM_TOSS_DAMAGE
        assert e.nav is not None and e.nav.unreachable
    finally:
        options.test_mode = False
        game_world.clear()


def test_guard_quake_sends_shockwave_along_the_upper_floor():
    import projectile
    options.test_mode = True
    try:
        room, p = _world(ROWS, 14 * T + 30, 8)
        _add('guard', 9 * T + 30, room, p)
        with _Spy() as spy:
            _run(7, p, hold=14 * T + 30)
        waves = [o for o in spy.made if isinstance(o, projectile.Shockwave)]
        assert waves, '간수가 위층 주인공에게 아무것도 안 했다'
        assert all(w.y == room.tile_top(8) for w in waves)        # 위층 바닥을 달린다
    finally:
        options.test_mode = False
        game_world.clear()


def test_fresh_thrower_lobs_at_unreachable_hero_above():
    """곧게 던질 자리가 없는 위층 주인공: 첫 공격 전이라도 포물선을 던진다 (닿을 수 없을 때의 행동, 첫 기본기 규칙과 별개)."""
    import projectile
    options.test_mode = True
    try:
        room, p = _world(ROWS, 2 * T + 30, 5)
        e = _add('thrower', 9 * T + 30, room, p)
        assert e.attacks == 0
        with _Spy() as spy:
            _run(8, p, hold=2 * T + 30)
        assert [o for o in spy.made if isinstance(o, projectile.Lob)], '투척병이 위층 주인공에게 아무것도 안 했다'
    finally:
        options.test_mode = False
        game_world.clear()


def test_knight_blinks_up_to_unreachable_hero():
    options.test_mode = True
    try:
        room, p = _world(ROWS, 2 * T + 30, 5)
        e = _add('knight', 9 * T + 30, room, p)
        up = _run(6, p, hold=2 * T + 30, each=lambda: e.on_ground and e.y == room.tile_top(5))
        assert up, (e.x, e.y)
    finally:
        options.test_mode = False
        game_world.clear()


def test_unreachable_waiters_pick_different_spots_and_keep_moving():
    """닿을 수 없는 주인공 아래의 간수 넷은 서로 다른 자리에서 기다리고, 4초 동안 제자리에 굳어 있지 않다."""
    options.test_mode = True
    try:
        room, p = _world(ROWS, 2 * T + 30, 5)
        es = [_add('hound', x * T + 30, room, p) for x in (6, 9, 12, 15)]
        _run(5, p, hold=2 * T + 30)
        spots = sorted(e.nav.spot_xy[0] for e in es if e.nav and e.nav.spot is not None)
        assert len(spots) == 4, spots
        assert all(b - a >= es[0].hb_w for a, b in zip(spots, spots[1:])), spots
        xs = {id(e): [] for e in es}
        _run(4, p, hold=2 * T + 30, each=lambda: [xs[id(e)].append(e.x) for e in es] and False)
        assert all(max(v) - min(v) > config.STALL_MOVE for v in xs.values()), [max(v) - min(v) for v in xs.values()]
    finally:
        options.test_mode = False
        game_world.clear()


# ----- 2. 무리 -----
def test_drones_share_slots_without_overlap_or_jitter():
    options.test_mode = True
    try:
        room, p = _world(FLAT, 15 * T, 11)
        ds = [_add('drone', (8 + 6 * i) * T, room, p, row=7) for i in range(3)]
        for d in ds:
            d.see()
            d.cooldown = 99.0                                         # 자리에서 기다리는 모습만 본다
        _run(3, p, hold=15 * T)
        flips = {id(d): 0 for d in ds}
        last = {id(d): 0 for d in ds}
        worst = 1e9

        def look():
            nonlocal worst
            for i, a in enumerate(ds):
                sg = 1 if a.vx > 60 else -1 if a.vx < -60 else 0
                if sg and last[id(a)] and sg != last[id(a)]:
                    flips[id(a)] += 1
                if sg:
                    last[id(a)] = sg
                for b in ds[i + 1:]:
                    worst = min(worst, math.hypot(a.x - b.x, a.y - b.y))
            return False
        _run(3, p, hold=15 * T, each=look)
        assert worst >= 100, worst
        assert max(flips.values()) <= 3, flips
        assert len({d.slot for d in ds}) == 3
    finally:
        options.test_mode = False
        game_world.clear()


def test_at_most_attack_tokens_enemies_attack_at_once():
    options.test_mode = True
    try:
        room, p = _world(FLAT, 15 * T, 11)
        es = [_add(k, x * T, room, p) for k, x in (('rat', 6), ('rat', 8), ('rat', 22), ('rat', 24),
                                                     ('slum', 4), ('slum', 26), ('hound', 10), ('hound', 20))]
        most = 0
        attacks = 0

        def look():
            nonlocal most, attacks
            n = sum(1 for e in es if e.alive and e.state == 'ATTACK')
            most = max(most, n)
            return False
        before = sum(e.attacks for e in es)
        _run(10, p, hold=15 * T, each=look)
        attacks = sum(e.attacks for e in es) - before
        assert most <= config.ATTACK_TOKENS, most
        assert attacks >= 12, attacks                                 # 그래도 계속 몰아친다
    finally:
        options.test_mode = False
        game_world.clear()


def test_two_slums_from_one_side_split_to_both_sides():
    options.test_mode = True
    try:
        room, p = _world(FLAT, 15 * T, 11)
        a = _add('slum', 22 * T, room, p)
        b = _add('slum', 24 * T, room, p)
        both = _run(6, p, hold=15 * T,
                    each=lambda: a.on_ground and b.on_ground and (a.x - p.x) * (b.x - p.x) < 0
                    and abs(a.x - p.x) < 140 and abs(b.x - p.x) < 140)
        assert both, (a.x, b.x, p.x)
    finally:
        options.test_mode = False
        game_world.clear()


def test_standing_hero_gets_hit_at_least_as_often_by_a_slum_crowd():
    """제자리에 선 주인공에게 슬럼 넷이 12초 동안 닿힌 공격 수가 E1 전 코드(같은 조건에서 8번, 20초 13번)보다 적지 않다.
    (E1 뒤 21번, 20초 31번: 줄 서지 않고 양쪽에서 친다)"""
    hits = _crowd_hits()
    assert hits >= PRESSURE_BASE, hits


PRESSURE_BASE = 8


def _crowd_hits(seconds=12):
    """테스트 모드(무적·게이지 유지)로 서 있는 주인공에게 닿은 공격 수 (take_hit 호출 수)."""
    game_world.clear()
    options.test_mode = True
    room, p = _world(FLAT, 15 * T, 11)
    for x in (21, 23, 25, 27):
        _add('slum', x * T, room, p)
    n = [0]
    orig = p.take_hit

    def counted(*a, **k):
        r = orig(*a, **k)
        n[0] += 1
        return r
    p.take_hit = counted
    try:
        _run(seconds, p, hold=15 * T)
    finally:
        options.test_mode = False
        game_world.clear()
    return n[0]


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
