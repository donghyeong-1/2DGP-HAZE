"""E1 2부 (2026-12-09): 방을 아는 움직임 — 길찾기, 가시 앞 낙하 금지, 벽 너머 발견 금지, 전투 시작 깨우기, 떨지 않기,
벽 너머로 곧게 던지지 않기. 창 없이: python tests/test_e1_nav.py

다음 칸 기대값은 방 텍스트를 보고 손으로 짚은 것이다 (줄 0이 맨 위, 칸 = 그 칸 아래 줄 윗면에 선 자리).
"""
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


def _graph(room, kind):
    import enemy_nav
    s = config.ENEMY_STATS[kind]
    return enemy_nav.graph_for(room, s['hb'][0], s['hb'][1], s['leap'], enemy_nav.air_speed(s))


def _locked(name):
    r = Room.load(name, links=('L', 'R'))
    r.locked = True
    return r


def _kinds(g, a, goals):
    return [k for _m, k, _x in g.path(a, g.field(goals))]


# ----- 1. 다음 칸 (대표 방, 손으로 짚은 기대값) -----
def test_hall_slum_next_step_from_floor_is_jump_onto_block():
    """hall_01: 바닥(15줄) 13열 슬럼, 주인공은 가운데 낮은 단(13~15줄, 14~19열) 위(12줄) 16열 -> 첫 간선은 단 위로 뛰기."""
    g = _graph(_locked('hall_01'), 'slum')
    s = g.step((13, 15), g.field([(16, 12)]))
    assert s is not None and s[1] == 'jump' and s[0][1] == 12, s


def test_hall_slum_climbs_to_top_platform_via_block():
    """hall_01 윗층(9줄)은 바닥에서 6줄 위라 한 번에 못 뛴다: 가운데 단(12줄) 위로 뛴 뒤 얇은 발판(10줄 12~20열)을
    아래에서 뚫고 뛰어오른다."""
    g = _graph(_locked('hall_01'), 'slum')
    path = g.path((5, 15), g.field([(16, 9)]))
    cells = [m for m, _k, _x in path]
    assert cells and cells[-1] == (16, 9), path
    assert any(r == 12 and 14 <= c <= 19 for c, r in cells), cells    # 단 위를 거친다
    assert path[-1][1] == 'jump' and path[-2][0][1] == 12


def test_hall_slum_uses_side_shaft_when_block_is_walled():
    """가운데 단 위에 임시 벽(보스 기둥 같은 extra_solids)이 서면 그래프를 다시 만들고 왼쪽 1~2열 통로로 오른다."""
    room = _locked('hall_01')
    for c in range(12, 21):
        room.extra_solids[(c, 11)] = 'test'
    g = _graph(room, 'slum')
    path = g.path((5, 15), g.field([(6, 9)]))
    cells = [m for m, _k, _x in path]
    assert cells and cells[-1] == (6, 9), path
    assert any(r == 12 and c <= 2 for c, r in cells), cells


def test_hall_guard_cannot_reach_top_platform():
    """간수(도약 없음)는 hall_01 윗층에 닿을 길이 없다 (3부의 '닿을 수 없을 때 행동'으로 간다)."""
    g = _graph(_locked('hall_01'), 'guard')
    assert (5, 15) not in g.field([(16, 9)])


def test_bridge_slum_jumps_over_spike_pit_not_into_it():
    """bridge_06: 바닥 16줄 5~8열이 가시. 오른쪽 바닥(12열)에서 왼쪽 바닥(3열)으로 가는 길은 구덩이를 뛰어넘고,
    가시 칸 위(15줄 5~8열)에는 칸이 없다."""
    g = _graph(_locked('bridge_06'), 'slum')
    for c in range(5, 9):
        assert (c, 15) not in g.nodes
    path = g.path((12, 15), g.field([(3, 15)]))
    assert path and path[-1][0] == (3, 15)
    assert 'jump' in [k for _m, k, _x in path]
    assert all(not (5 <= m[0] <= 8 and m[1] == 15) for m, _k, _x in path)


def test_locked_doors_are_walls():
    """잠긴 방의 문(L/R)은 벽이다: 문 칸 안쪽(0열)에 설 칸이 없다."""
    g = _graph(_locked('hall_01'), 'slum')
    assert not any(c == 0 for c, _r in g.nodes)


# ----- 2. 가시 구덩이로 떨어지지 않는다 -----
SPIKE_ROWS = [
    '####################',
    '#..................#',
    '#..................#',
    '#..................#',
    '#..................#',
    '#..................#',
    '#..................#',
    '#..................#',
    '######.............#',
    '######.............#',
    '######^^^^.........#',
    '####################',
]


def _spike_world(kind):
    import enemy_kinds
    from player import Player
    game_world.clear()
    effects.reset()
    room = Room(SPIKE_ROWS)
    room.locked = True
    p = Player(14 * T + 30, room.tile_top(11), room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    e = enemy_kinds.make(kind, 3 * T + 30, room.tile_top(8), room, p)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return room, p, e


def test_no_fall_edge_lands_on_spikes():
    room = Room(SPIKE_ROWS)
    room.locked = True
    for kind in ('slum', 'guard', 'hound', 'cart', 'rat', 'knight'):
        g = _graph(room, kind)
        for a, edges in g.edges.items():
            for b, k, _c, _x in edges:
                assert not (6 <= b[0] <= 9 and b[1] == 10), (kind, a, b, k)


def test_guard_waits_on_ledge_instead_of_walking_into_spikes():
    options.test_mode = True
    try:
        room, p, e = _spike_world('guard')
        hp0 = e.hp
        for _ in range(60 * 8):
            game_world.update(DT)
            p.x, p.vx = 14 * T + 30, 0.0
        assert e.hp == hp0 and e.y >= room.tile_top(8) - 1, (e.x, e.y, e.hp)
        assert e.state != 'IDLE'
    finally:
        options.test_mode = False
        game_world.clear()


def test_slum_jumps_across_spikes_to_reach_lower_hero():
    options.test_mode = True
    try:
        room, p, e = _spike_world('slum')
        hp0 = e.hp
        reached = False
        for _ in range(60 * 8):
            game_world.update(DT)
            p.x, p.vx = 14 * T + 30, 0.0
            if e.on_ground and e.y < room.tile_top(8) - 1 and abs(e.x - p.x) < 200:
                reached = True
                break
        assert reached and e.hp == hp0, (e.x, e.y, e.hp)
    finally:
        options.test_mode = False
        game_world.clear()


# ----- 3. 벽 너머로 발견하지 않는다 / 전투가 시작되면 모두 깬다 -----
WALL_ROWS = [
    '################',
    '#..............#',
    '#..............#',
    '#..............#',
    '#..............#',
    '#..............#',
    '#..............#',
    '#......#.......#',
    '#......#.......#',
    '#......#.......#',
    '#......#.......#',
    '################',
]


def _wall_world(kind, locked):
    import enemy_kinds
    from player import Player
    game_world.clear()
    effects.reset()
    room = Room(WALL_ROWS)
    room.locked = locked
    p = Player(11 * T + 30, room.tile_top(11), room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    e = enemy_kinds.make(kind, 4 * T + 30, room.tile_top(11), room, p)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return room, p, e


def test_enemy_does_not_notice_hero_behind_wall():
    for kind in ('slum', 'hound', 'guard', 'thrower'):
        room, p, e = _wall_world(kind, locked=False)
        for _ in range(60 * 3):
            game_world.update(DT)
        assert e.state == 'IDLE', kind
    game_world.clear()


def test_enemy_notices_hero_in_plain_sight():
    room, p, e = _wall_world('slum', locked=False)
    room.extra_solids.clear()
    p.x = 6 * T                                     # 벽 이쪽 (같은 칸 안)
    for _ in range(30):
        game_world.update(DT)
    assert e.state != 'IDLE'
    game_world.clear()


def test_all_enemies_wake_soon_after_room_locks():
    """방이 잠기면(전투 시작) 벽 너머·시야 밖 적도 WAKE_DELAY 안에 엇갈려 깨어난다 (30초 넘게 자는 적 없음)."""
    import enemy_kinds
    from player import Player
    game_world.clear()
    effects.reset()
    room = _locked('hall_01')
    p = Player(16 * T + 30, room.tile_top(10), room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    foes = []
    for kind, col in (('slum', 2), ('guard', 5), ('hound', 26), ('thrower', 29), ('drone', 9), ('rat', 22)):
        e = enemy_kinds.make(kind, col * T + 30, room.tile_top(16), room, p)
        game_world.add_object(e, game_world.LAYER_ENEMY)
        foes.append(e)
    woke = {}
    for i in range(int((config.WAKE_DELAY[1] + 0.2) * 60)):
        game_world.update(DT)
        for e in foes:
            if e.state != 'IDLE' and id(e) not in woke:
                woke[id(e)] = i * DT
    assert len(woke) == len(foes), [e.kind for e in foes if id(e) not in woke]
    times = sorted(woke.values())
    assert times[-1] - times[0] > 0.1                # 한꺼번에가 아니라 엇갈려
    game_world.clear()


# ----- 4. 떨지 않는다 -----
def test_guard_under_hero_on_platform_does_not_flip_back_and_forth():
    """주인공이 바로 위층(닿을 수 없음)에 있을 때 아래 간수가 좌우로 떨지 않는다 (4초에 두 번 넘게 돌아서지 않는다)."""
    import enemy_kinds
    from player import Player
    options.test_mode = True
    try:
        game_world.clear()
        effects.reset()
        room = _locked('hall_01')
        p = Player(8 * T + 30, room.tile_top(10), room)
        game_world.add_object(p, game_world.LAYER_PLAYER)
        e = enemy_kinds.make('guard', 8 * T + 30, room.tile_top(16), room, p)      # 윗층 두꺼운 바닥(3~11열) 바로 아래
        game_world.add_object(e, game_world.LAYER_ENEMY)
        assert abs(e.x - 8 * T - 30) < 2, e.x                             # 스폰이 옮겨지지 않았다
        e.see()
        flips, face, signs, last = 0, e.face_dir, 0, 0
        for i in range(60 * 5):
            game_world.update(DT)
            p.x = 8 * T + 30 + (12 if (i // 20) % 2 else -12)      # 주인공이 머리 위에서 조금씩 좌우로
            if i < 60:
                continue
            if e.face_dir != face:
                flips += 1
                face = e.face_dir
            sg = 1 if e.vx > 30 else -1 if e.vx < -30 else 0
            if sg and last and sg != last:
                signs += 1
            if sg:
                last = sg
        assert flips <= 2 and signs <= 2, (flips, signs)
    finally:
        options.test_mode = False
        game_world.clear()


# ----- 5. 던지는 적은 벽 너머로 곧게 던지지 않는다 -----
def test_thrower_does_not_throw_straight_into_wall():
    import projectile
    options.test_mode = True
    try:
        room, p, e = _wall_world('thrower', locked=True)
        thrown = []
        orig = game_world.add_object

        def spy(o, layer):
            if isinstance(o, projectile.Scrap):
                thrown.append(o)
            return orig(o, layer)
        game_world.add_object = spy
        try:
            for _ in range(60 * 6):
                game_world.update(DT)
                p.x, p.vx = 11 * T + 30, 0.0
        finally:
            game_world.add_object = orig
        assert not thrown, len(thrown)
    finally:
        options.test_mode = False
        game_world.clear()


# ----- 6. 그래프는 빠르다 -----
def test_graph_build_is_fast():
    import time
    import enemy_nav
    room = _locked('bridge_06')
    t0 = time.perf_counter()
    for kind in ('slum', 'hound', 'guard', 'cart', 'rat', 'knight', 'thrower', 'shaman'):
        s = config.ENEMY_STATS[kind]
        enemy_nav.NavGraph(room, s['hb'][0], s['hb'][1], s['leap'], enemy_nav.air_speed(s))
    assert time.perf_counter() - t0 < 0.5


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
