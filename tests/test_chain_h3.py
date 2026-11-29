"""사슬 H3 (2026-11-29 사용자 요청). 창 없이: python tests/test_chain_h3.py

사용자의 말 (그대로):
> 사슬 점프 평타 마우스 위치로 공격(대각 아래, 아래)추가
> 사슬 차징 공격 사슬 땅 아래로 기어가지 않도록 하자.

- 점프 평타 = 마우스 방향 채찍: 앞·대각 위뿐 아니라 대각 아래·바로 아래로도 뻗는다(조준 벡터 그대로, 8방향으로 끊지 않는다).
  예전에는 채찍 점이 발바닥 높이 아래로 내려가지 못해 아래로 겨눠도 가로로 눌려 그려졌다.
  아래로 칠 때 땅에 닿으면 끝이 땅 윗면에서 '딱' 튕기고, 사슬은 땅 속으로 들어가지 않는다.
- 지상 차징(땅을 기는 사슬 serpent)은 발 딛는 땅의 윗면을 따라서만 긴다: 땅이 끝나면(낭떠러지) 멈추고, 벽·턱에 막히면 멈춘다.
  사슬이 땅에 닿는 첫 자리도 땅 위여야 하고, 그리는 높이는 바닥선 위(고리가 바닥에 묻히지 않게).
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
import test_combat as tc  # noqa: E402
from player import Player  # noqa: E402
from room import Room  # noqa: E402
from test_chain_swing import setup, lost  # noqa: E402

T = config.TILE


# ----- 공통 -----
def _solid(room, x, y):
    return room.tile_at_world(x, y) == '#'


def _air_lash(aim, lift=420.0, gaps=(), foe_at=None):
    """땅에서 lift px 떠서 aim 쪽(단위 벡터가 아니어도 된다)으로 점프 평타. (방, 주인공, 채찍, 적들)."""
    room, p, foes = setup(list(gaps))
    p.on_ground = False
    p.state = 'JUMP'
    p.y += lift
    p.vy = 0.0
    cx, cy = p.center
    p.mouse_x, p.mouse_y = cx + aim[0] * 300, cy + aim[1] * 300
    if foe_at is not None:
        for e, (dx, dy) in zip(foes, foe_at):
            e.x, e.y = cx + dx, cy + dy - e.hb_h / 2
    assert p.request_attack()
    sw = p.weapon.swing
    assert sw is not None and sw.kind == 'lash'
    return room, p, sw, foes


def _run_swing(sw, check=None):
    """채찍이 끝날 때까지 한 프레임씩. check(k, 점들)을 매 프레임 부른다."""
    for _ in range(int(sw.total * 60) + 3):
        if sw.over:
            break
        k = min(1.0, sw.t / sw.total)
        if check is not None:
            check(k, sw.lash_points(k))
        tc.step(1)


def _tip_at_crack(sw):
    k = sw.crack_at[0]
    hx, hy = sw.lash_points(k)[0]
    tx, ty = sw.lash_points(k)[-1]
    return hx, hy, tx, ty


# ----- 점프 평타: 마우스 방향 -----
def test_air_lash_goes_straight_down_when_aiming_down():
    room, p, sw, _ = _air_lash((0.0, -1.0))
    hx, hy, tx, ty = _tip_at_crack(sw)
    angle = math.degrees(math.atan2(ty - hy, tx - hx))
    assert abs(angle + 90) < 15, angle                                  # 바로 아래
    assert hy - ty > sw.reach * 0.8, (hy - ty, sw.reach)                # 발밑 높이에 눌리지 않고 아래로 쭉
    assert ty < p.y - 100                                               # 발바닥보다 훨씬 아래까지


def test_air_lash_goes_diagonally_down_when_aiming_diagonally_down():
    room, p, sw, _ = _air_lash((1.0, -1.0))
    hx, hy, tx, ty = _tip_at_crack(sw)
    angle = math.degrees(math.atan2(ty - hy, tx - hx))
    assert abs(angle + 45) < 15, angle
    assert ty < p.y - 80


def test_air_lash_keeps_the_aim_angle_and_is_not_snapped_to_eight_ways():
    room, p, sw, _ = _air_lash((1.0, -0.36))                            # 약 -20도 (8방향이면 0도나 -45도로 끊긴다)
    hx, hy, tx, ty = _tip_at_crack(sw)
    angle = math.degrees(math.atan2(ty - hy, tx - hx))
    assert abs(angle + 20) < 8, angle


def test_air_lash_front_and_up_still_work():
    for aim, want in (((1.0, 0.0), 0.0), ((1.0, 1.0), 45.0), ((-1.0, 1.0), 135.0)):
        room, p, sw, _ = _air_lash(aim)
        hx, hy, tx, ty = _tip_at_crack(sw)
        angle = math.degrees(math.atan2(ty - hy, tx - hx))
        assert abs(angle - want) < 15, (aim, angle)


def test_air_lash_hits_enemies_below_and_diagonally_below():
    for aim, at in (((0.0, -1.0), (0, -200)), ((1.0, -1.0), (150, -150))):
        room, p, sw, (e,) = _air_lash(aim, gaps=(400,), foe_at=[at])
        _run_swing(sw)
        assert lost(e) > 0, aim


def test_air_lash_aimed_down_near_the_ground_snaps_on_the_ground_and_never_enters_it():
    room, p, sw, _ = _air_lash((0.4, -1.0), lift=90.0)
    floor = tc.FLOOR_Y
    seen = []

    def check(k, pts):
        for x, y in pts:
            assert not _solid(room, x, y), (k, x, y)                    # 사슬 어느 점도 땅 속에 없다
            assert y >= floor - 0.5, (k, y, floor)
        seen.append(pts[-1])

    _run_swing(sw, check)
    assert sw.ground_hit is not None                                    # 땅에 닿았다
    gx, gy = sw.ground_hit
    assert abs(gy - floor) < 8                                          # 땅 윗면에서
    assert sw.cracks >= 1
    assert any(y > floor + 20 for _, y in seen[len(seen) // 3:]), '끝이 땅에서 튕겨 오르지 않았다'


def test_air_lash_does_not_hit_through_the_floor():
    room, p, sw, (e,) = _air_lash((0.0, -1.0), lift=90.0, gaps=(400,))
    e.x, e.y = p.x + 400, tc.FLOOR_Y                                   # 옆 멀리 (선 위가 아님) - 땅을 뚫고 길이가 늘지 않았는지만 본다
    hand = []

    def check(k, pts):
        if sw.cracks == 0:
            hand[:] = [pts[0][1]]

    _run_swing(sw, check)
    assert sw.reach_used is not None and sw.reach_used < sw.reach * 0.8
    assert abs(sw.reach_used - (hand[0] - tc.FLOOR_Y)) <= 12, (sw.reach_used, hand[0] - tc.FLOOR_Y)   # 땅까지만 뻗었다


def test_air_lash_aim_down_is_a_whip_not_a_plunge():
    room, p, sw, _ = _air_lash((0.0, -1.0))
    assert p.weapon.last_kind == 'chain_air'
    assert getattr(p, 'charge_dive', None) is None                     # 점프 차징 내려찍기는 누른 채 가득 찰 때만


def test_air_lash_pose_matches_the_aim():
    import sprites
    if 'n09_chain_air' not in sprites.SKIN:
        return
    for aim, frame in (((1.0, 0.0), 1), ((1.0, 1.0), 2), ((1.0, -1.0), 3), ((0.0, -1.0), 3)):
        room, p, sw, _ = _air_lash(aim)
        poses = []
        for _ in range(int(sw.total * 60)):
            poses.append(p._weapon_pose())
            tc.step(1)
        poses = [q for q in poses if q is not None]
        assert all(name.startswith('n09_chain_air') for name, _ in poses), poses   # 공중에서 땅 자세가 끼지 않는다
        assert ('n09_chain_air', frame) in poses, (aim, poses)


# ----- 지상 차징 serpent: 땅 윗면만 -----
def _room_rows(extra):
    rows = [['.'] * 40 for _ in range(18)]
    for c in range(40):
        rows[0][c] = rows[16][c] = rows[17][c] = '#'
    for r in range(18):
        rows[r][0] = rows[r][39] = '#'
    for (c, r), ch in extra.items():
        rows[r][c] = ch
    return Room([''.join(r) for r in rows])


def _block(c0, c1, r0, r1, ch='#'):
    return {(c, r): ch for c in range(c0, c1 + 1) for r in range(r0, r1 + 1)}


def _serpent(room, x, y, side):
    import weapon
    game_world.clear()
    effects.reset()
    p = Player(x, y, room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    tc.step(20)
    assert p.on_ground
    p.give_weapon('chain')
    s = weapon.ChainSerpent(p.weapon, side, 560.0, 1, 1)
    game_world.add_object(s, game_world.LAYER_EFFECT)
    return p, s


def _crawl_check(room, p, s, floor, frames=80):
    """끝까지 기는 동안 사슬 모든 점(손 제외)이 SOLID 안이 아니고, 땅 윗면 위에 있고, 아래에 바로 땅이 있다."""
    heads = []
    for _ in range(frames):
        if s.over:
            break
        pts = s.points()
        for x, y in pts[1:]:
            assert not _solid(room, x, y), (x, y)
            assert y >= floor + 8, (y, floor)                            # 바닥선 위 (세운 고리 반높이 6 + 틈, 묻히지 않게)
            assert room.tile_at_world(x, floor - 8) in ('#', '='), (x, floor)   # 바로 아래가 땅 (낭떠러지 위에 떠 있지 않다)
        for (ax, ay), (bx, by) in zip(pts[1:], pts[2:]):
            assert not room.line_blocked(ax, ay, bx, by, step=6), (ax, bx)   # 마디 사이도 땅·벽을 뚫지 않는다
        heads.append(s.head)
        tc.step(1)
    return heads


def test_serpent_stops_at_a_cliff_edge_and_its_touchdown_is_on_the_ground():
    room = _room_rows(_block(8, 14, 13, 15))                             # 높은 단 (윗면 줄 13)
    top = room.tile_top(13)
    for x in (14 * T + 20, 14 * T + 50):                                 # 단 오른쪽 끝 가까이 (손이 끝 너머에 닿던 자리)
        p, s = _serpent(room, x, top, 1)
        heads = _crawl_check(room, p, s, top)
        assert s.x0 <= 15 * T, s.x0
        assert max(heads) <= 15 * T - s.x0 + 1


def test_serpent_stops_at_a_step_up_and_never_goes_into_it():
    room = _room_rows(_block(12, 20, 15, 15))                            # 한 칸 높이 턱
    floor = room.tile_top(16)
    for x in (12 * T - 30, 12 * T - 12, 12 * T - 100):
        p, s = _serpent(room, x, floor, 1)
        _crawl_check(room, p, s, floor)
        assert s.x0 + s.head <= 12 * T + 0.5


def test_serpent_stops_at_a_step_down():
    room = _room_rows(_block(1, 10, 15, 15))                             # 왼쪽이 한 칸 높고 오른쪽으로 계단 내려감
    top = room.tile_top(15)
    p, s = _serpent(room, 8 * T, top, 1)
    heads = _crawl_check(room, p, s, top)
    assert s.x0 + max(heads) <= 11 * T + 0.5                             # 계단 아래로 내려가지 않는다


def test_serpent_crawls_along_a_thin_platform_and_stops_at_its_end():
    room = _room_rows(_block(6, 15, 12, 12, '='))
    top = room.tile_top(12)
    p, s = _serpent(room, 7 * T, top, 1)
    heads = _crawl_check(room, p, s, top)
    assert max(heads) > 200                                              # 얇은 바닥 위도 긴다
    assert s.x0 + max(heads) <= 16 * T + 0.5                             # 끝에서 멈춘다


def test_serpent_on_flat_ground_draws_above_the_floor_line_all_the_way():
    room = _room_rows({})
    floor = room.tile_top(16)
    p, s = _serpent(room, 6 * T, floor, 1)
    heads = _crawl_check(room, p, s, floor, frames=120)
    assert max(heads) >= 550                                             # 평지에서는 사거리 끝까지


def test_serpent_pulls_back_if_the_hero_drops_off_the_ledge():
    room = _room_rows(_block(8, 14, 13, 15))
    top = room.tile_top(13)
    p, s = _serpent(room, 14 * T + 10, top, -1)                          # 왼쪽으로 기게 하고 오른쪽 낭떠러지로 떨어진다
    tc.step(3)
    p.x = 15 * T + 40
    p.on_ground = False
    left_floor = False
    for _ in range(90):
        if s.over:
            break
        pts = s.points()
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            assert not room.line_blocked(ax, ay, bx, by, step=6), (s.stage, ax, ay, bx, by)   # 손에서 땅까지도 땅을 뚫지 않는다
        if p.y < top - 40:
            left_floor = True
        tc.step(1)
    assert left_floor and (s.stage == 'back' or s.over), s.stage          # 떨어지면 사슬을 거둔다


if __name__ == '__main__':
    failed = passed = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn()
                passed += 1
                print('ok  ', name)
            except Exception as ex:  # noqa: BLE001
                failed += 1
                print('FAIL', name, ex)
    print(f'{failed}개 실패' if failed else f'{passed}개 통과')
    sys.exit(1 if failed else 0)
