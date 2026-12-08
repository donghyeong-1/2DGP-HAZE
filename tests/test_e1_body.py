"""E1 1부 (2026-12-09): 몸이 벽을 뚫지 않게, fit_body, 스폰·밀기·끌기·끼임 구조. 창 없이: python tests/test_e1_body.py

B0 조사(docs/project/enemy_audit_1209.md 3-4, 3-5): TileBody._resolve_x가 이미 겹친 벽을 움직이는 반대쪽으로 넘겨
well_room 통로(높이 120)의 간수(키 126)가 방 밖으로 튕겨 나갔고, 쥐 떼가 생기자마자 벽에 걸쳤다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import game_world  # noqa: E402
import room as room_mod  # noqa: E402
from body import TileBody, fit_body, fits  # noqa: E402
from room import Room  # noqa: E402

T = config.TILE
# 16칸 x 12줄 방: 가운데(7열)에 벽 기둥, 바닥 위 3열에 가시, 10~12열 위에 낮은 천장(높이 2칸 통로)
ROWS = [
    '################',
    '#..............#',
    '#..............#',
    '#..............#',
    '#..............#',
    '#..............#',
    '#..............#',
    '#......#.......#',
    '#......#..###..#',
    '#......#.......#',
    '#..^...#.......#',
    '################',
]


def _room():
    r = Room(ROWS)
    r.locked = True
    return r


class Box(TileBody):
    def __init__(self, room, x, y, w=42, h=100):
        self.room, self.x, self.y = room, x, y
        self.hb_w, self.hb_h = w, h
        self.vx = self.vy = 0.0
        self.on_ground = False


def _overlaps_wall(room, x, y, w, h):
    return not fits(room, x, y, w, h)


def _floor(room):
    return room.tile_top(len(ROWS) - 1)                              # 맨 아랫줄 윗면


# ----- 1. 겹친 몸은 가장 가까운 빈자리로만 빠진다 -----
def test_embedded_body_is_pulled_out_the_near_side_not_through_the_wall():
    room = _room()
    wall_left = 7 * T                                                 # 7열 기둥의 왼쪽 면
    y = _floor(room)
    b = Box(room, wall_left - 21 + 10, y)                             # 오른쪽 끝이 기둥에 10px 박혀 있다
    b.vx = -120.0                                                     # 왼쪽으로 걷는다 (예전: 기둥 오른쪽으로 순간이동)
    b.vy = -1.0
    b.move_with_tiles(1 / 60)
    assert b.x <= wall_left - 21 + 1, b.x                             # 왼쪽(가까운 쪽)으로 빠졌다
    assert b.x > wall_left - 21 - 20, b.x                             # 조금만 움직였다
    assert not _overlaps_wall(room, b.x, b.y, b.hb_w, b.hb_h)


def test_embedded_body_moving_into_the_wall_also_stays_on_its_side():
    room = _room()
    wall_right = 8 * T
    y = _floor(room)
    b = Box(room, wall_right + 21 - 12, y)                            # 왼쪽 끝이 기둥에 12px 박혀 있다
    b.vx = -200.0                                                     # 기둥 쪽으로 민다
    b.vy = -1.0
    for _ in range(10):
        b.move_with_tiles(1 / 60)
    assert b.x >= wall_right + 21 - 1, b.x                            # 기둥 오른쪽에 남는다
    assert not _overlaps_wall(room, b.x, b.y, b.hb_w, b.hb_h)


def test_walls_still_stop_walking_bodies():
    room = _room()
    y = _floor(room)
    b = Box(room, 5 * T, y)
    for _ in range(120):
        b.vx, b.vy = 300.0, -1.0
        b.move_with_tiles(1 / 60)
    assert abs(b.x - (7 * T - 21)) < 0.01, b.x                        # 기둥 앞에서 멈춘다 (예전과 같다)


def test_tall_body_does_not_squeeze_into_a_low_tunnel():
    room = _room()

    y = _floor(room)
    b = Box(room, 13.5 * T, y, w=54, h=126)                           # 간수 크기, 통로 오른쪽
    for _ in range(90):
        b.vx, b.vy = -150.0, -1.0
        b.move_with_tiles(1 / 60)
        assert 0 <= b.x <= room.width, b.x
        assert not _overlaps_wall(room, b.x, b.y, b.hb_w, b.hb_h), (b.x, b.y)


# ----- 2. fit_body -----
def test_fit_body_keeps_a_free_spot():
    room = _room()
    y = _floor(room)
    assert fit_body(room, 4.5 * T, y, 42, 100) == (4.5 * T, y)


def test_fit_body_moves_a_body_out_of_a_wall_by_the_shortest_way():
    room = _room()
    y = _floor(room)
    x, y2 = fit_body(room, 7 * T - 10, y, 42, 100)                    # 기둥에 반쯤 박힘
    assert y2 == y and not _overlaps_wall(room, x, y2, 42, 100)
    assert abs(x - (7 * T - 10)) < 40, x                              # 가까운 쪽으로 조금만


def test_fit_body_finds_room_for_a_tall_body_and_keeps_it_on_the_floor():
    room = _room()
    y = _floor(room)
    x, y2 = fit_body(room, 11 * T, y, 54, 126)                        # 낮은 통로 안: 키가 맞지 않는다
    assert not _overlaps_wall(room, x, y2, 54, 126)
    assert y2 == y                                                    # 같은 바닥에서 통로 밖으로
    assert not (10 * T - 27 < x < 13 * T + 27), x


def test_fit_body_does_not_stand_on_spikes():
    room = _room()
    y = _floor(room)
    x, y2 = fit_body(room, 3.5 * T, y, 42, 100)                       # 가시 칸 위
    left, right = x - 21, x + 21
    assert right <= 3 * T or left >= 4 * T, x


def test_fit_body_sees_temporary_walls_and_other_bodies():
    room = _room()
    y = _floor(room)
    room.extra_solids[(4, 10)] = object()
    room.extra_solids[(4, 9)] = object()
    x, _ = fit_body(room, 4.5 * T, y, 42, 100)
    assert x <= 4 * T - 21 or x >= 5 * T + 21, x
    room.extra_solids.clear()
    other = (4.5 * T - 30, y, 4.5 * T + 30, y + 100)
    x, _ = fit_body(room, 4.5 * T, y, 42, 100, avoid=[other])
    assert x <= other[0] - 21 or x >= other[2] + 21, x


def test_fit_body_returns_none_when_nothing_fits_near():
    room = _room()
    assert fit_body(room, 4.5 * T, _floor(room), 42, 900, max_dist=200) is None


def test_fit_body_in_the_air_for_floating_bodies():
    room = _room()
    x, y = fit_body(room, 7.5 * T, room.tile_top(4), 80, 64, grounded=False)   # 기둥 속 공중
    assert not _overlaps_wall(room, x, y, 80, 64)


# ----- 3. 스폰: 통로보다 키 큰 적, 쥐 떼 -----
COMBAT = ('hall_01', 'pit_02', 'tower_03', 'cover_04', 'arena_05', 'bridge_06', 'stairs_07', 'pillars_08', 'crossing',
          'hub_cavern', 'shaft_09', 'terrace_10', 'twin_11', 'well_room', 'causeway_12', 'plaza_13', 'foundry_14',
          'ascent_15', 'descent_16', 'atrium_17')


def test_no_enemy_spawns_overlapping_a_wall_in_any_combat_room():
    import enemy_kinds
    for name in COMBAT:
        room = Room.load(name)
        room.locked = True
        for kind in ('slum', 'guard', 'rat', 'hound', 'cart', 'knight', 'drone', 'wraith'):
            game_world.clear()
            for x, y, _k in room.enemy_spawns:
                for e in enemy_kinds.make_pack(kind, x, y, room, None):
                    if getattr(e, 'IGNORES_WALLS', False):
                        continue
                    assert fits(room, e.x, e.y, e.hb_w, e.hb_h), (name, kind, e.x, e.y)


def test_rat_pack_members_do_not_overlap_each_other():
    import enemy_kinds
    room = Room.load('cover_04')
    room.locked = True
    for x, y, _k in room.enemy_spawns:
        pack = enemy_kinds.make_pack('rat', x, y, room, None)
        for i, a in enumerate(pack):
            for b in pack[i + 1:]:
                assert abs(a.x - b.x) >= (a.hb_w + b.hb_w) / 2 - 1 or abs(a.y - b.y) >= 30, (a.x, b.x)


def _player(room):
    from player import Player
    x, y = room.spawn
    p = Player(x, y, room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    return p


def test_tall_guard_in_well_room_never_leaves_the_room():
    import enemy_kinds
    import options
    options.test_mode = True
    try:
        game_world.clear()
        room = Room.load('well_room')
        room.locked = True
        p = _player(room)
        foes = []
        for x, y, _k in room.enemy_spawns:
            e = enemy_kinds.make('guard', x, y, room, p)
            game_world.add_object(e, game_world.LAYER_ENEMY)
            foes.append(e)
        for _ in range(int(4 / (1 / 60))):
            game_world.update(1 / 60)
            for e in foes:
                assert 0 <= e.x <= room.width and e.y >= -T, (e.x, e.y)
                assert room.tile_at_world(e.x, e.y + e.hb_h / 2) != room_mod.SOLID, (e.x, e.y)
    finally:
        options.test_mode = False
        game_world.clear()


# ----- 4. 밀기·끌기·띄우기 뒤 벽 속이 아니다 -----
def test_pull_and_knockback_into_a_wall_leave_the_body_outside_it():
    import enemy_kinds
    game_world.clear()
    room = _room()
    p = _player(room)
    y = _floor(room)
    e = enemy_kinds.make('hound', 6 * T, y, room, p)                  # 넓은 몸(84), 기둥 왼쪽
    game_world.add_object(e, game_world.LAYER_ENEMY)
    e.pull_step(400.0)                                                # 기둥 쪽으로 크게 끈다
    assert fits(room, e.x, e.y, e.hb_w, e.hb_h) and e.x < 7 * T, e.x
    e.take_damage(1, from_x=e.x - 50, knock=3.0)                      # 큰 넉백
    for _ in range(60):
        game_world.update(1 / 60)
        assert fits(room, e.x, e.y, e.hb_w, e.hb_h), (e.x, e.y)
        assert 0 <= e.x <= room.width
    game_world.clear()


def test_launched_body_stays_inside_the_room_top():
    import enemy_kinds
    game_world.clear()
    room = _room()
    p = _player(room)
    e = enemy_kinds.make('slum', 4 * T, _floor(room), room, p)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    e.vy = 6000.0                                                     # 방 높이보다 크게 띄움
    e.launched = True
    for _ in range(40):
        game_world.update(1 / 60)
        assert e.y + e.hb_h <= room.height + 1, e.y
    game_world.clear()


# ----- 5. 끼임 구조: 쫓는데 3초 동안 못 움직이면 길을 다시 구하고, 그래도 안 되면 옮긴다 -----
def test_stalled_chaser_is_moved_to_a_standable_spot_by_the_stage():
    import stage as stage_mod
    game_world.clear()
    room = _room()
    p = _player(room)
    import enemy_kinds
    e = enemy_kinds.make('slum', 4.5 * T, _floor(room), room, p)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    e.see()
    x0 = e.x
    for _ in range(int((config.STALL_REPATH_TIME * 2 + 0.6) * 60)):
        e.stall_time = getattr(e, 'stall_time', 0.0)                    # 적은 움직이지 않는다 (stage만 돈다)
        e.note_stall(1 / 60, moved=0.0)
        stage_mod.rescue_stalled(room, [e])
    assert e.x != x0 and fits(room, e.x, e.y, e.hb_w, e.hb_h), (x0, e.x)
    game_world.clear()


def test_bosses_are_not_moved_for_stalling():
    import stage as stage_mod
    game_world.clear()
    room = _room()
    p = _player(room)
    import enemy_kinds
    e = enemy_kinds.make('slum', 4.5 * T, _floor(room), room, p)
    e.BOSS = True
    e.see()
    for _ in range(int((config.STALL_REPATH_TIME * 2 + 0.6) * 60)):
        e.note_stall(1 / 60, moved=0.0)
        stage_mod.rescue_stalled(room, [e])
    assert e.x == 4.5 * T
    game_world.clear()


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
