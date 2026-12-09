"""E1-fix (2026-12-09): 조사 숫자가 나빠진 넷을 고친다. 창 없이: python tests/test_e1_fix.py

1. 함정(trap_death): 스스로 가시에 들어가지 않는다 — 몸이 바닥에 조금만 걸친 칸은 설 칸이 아니고,
   발판 아래로 빠질 때 다음 발판까지 지나치지 않고, 동료를 넘는 뜀은 가시 위에 내리지 않는다.
   (주인공이 밀어 넣는 것은 tests/test_enemy_traps.py가 그대로 본다)
2. 주인공 아래(under_player): 뛰는 적(쥐·사냥개·슬럼)은 한 번에 못 오르는 4줄 높이도 웅크렸다 높이 뛰어 오른다.
   간수는 울림 찍기가 닿을 수 없는 위층까지 원거리 행동 거리(FAR_REACH) 안이면 쓴다.
3. 투척병 반복 점프(jump_loop): 물러나는 뜀이 제자리 뜀이 되지 않고, 거리 두기 경계에서 되풀이하지 않는다.
4. 멈춤(stuck): 적이 기다리는 까닭(wait_reason: 'token' 공격 차례, 'queue' 동료 뒤 줄, 'unreachable' 닿을 수 없음,
   'support' 무당이 알맞은 거리에서 보호막 걸 동료를 기다림)을 드러내 조사 도구가 기다림과 막힘을 나눠 센다.
5. 헛던짐(wasted_shot): 투척병은 손 높이로 가로로 나는 고철이 주인공 몸에 닿을 때만 곧게 던지고, 아니면 던질 자리로 옮긴다.
6. 드론 겹침: 기다리는 드론 다섯이 자리에서 흔들려도 서로 겹치지 않는다.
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
JUMPERS = ('rat', 'slum', 'hound')
COMBAT = ('hall_01', 'pit_02', 'tower_03', 'cover_04', 'arena_05', 'bridge_06', 'stairs_07', 'pillars_08', 'crossing',
          'hub_cavern', 'shaft_09', 'terrace_10', 'twin_11', 'well_room', 'causeway_12', 'plaza_13', 'foundry_14',
          'ascent_15', 'descent_16', 'atrium_17')


def _graph(room, kind):
    import enemy_nav
    s = config.ENEMY_STATS[kind]
    return enemy_nav.graph_for(room, s['hb'][0], s['hb'][1], s['leap'], enemy_nav.air_speed(s))


def _locked(name):
    r = Room.load(name, links=('L', 'R'))
    r.locked = True
    return r


def _world(rows, hx, hy_row):
    from player import Player
    game_world.clear()
    effects.reset()
    room = Room(rows)
    room.locked = True
    p = Player(hx, room.tile_top(hy_row), room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    return room, p


def _add(kind, x, room, p, row):
    import enemy_kinds
    e = enemy_kinds.make(kind, x, room.tile_top(row), room, p)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return e


class _TrapSpy:
    """Enemy.trap_damage를 엿봐 가시·장치에 다친 적을 모은다."""

    def __enter__(self):
        import enemy
        self.hurt = []
        self.orig = enemy.Enemy.trap_damage
        spy = self

        def td(e, damage):
            spy.hurt.append((e.kind, int(e.x), int(e.y)))
            return spy.orig(e, damage)
        enemy.Enemy.trap_damage = td
        return self

    def __exit__(self, *a):
        import enemy
        enemy.Enemy.trap_damage = self.orig


# ----- 1. 함정 -----
def _footing(g, x, y):
    """발 아래 줄에서 몸과 겹치는 단단한 칸·얇은 발판의 가로 길이(px)."""
    room = g.room
    row = room.row_of(y - 1)
    left, right = x - g.hw, x + g.hw
    got = 0.0
    for col in range(int(left // T), int(right // T) + 1):
        if room.tile_at(col, row) in ('#', '='):
            got += max(0.0, min(right, (col + 1) * T) - max(left, col * T))
    return got


def test_nav_nodes_have_real_footing():
    """설 칸은 몸이 바닥에 enemy_nav.FOOTING px 넘게 걸친 자리다 (가시 구덩이 가장자리에 몸 끝 1~2px만 걸쳐 서면 떨어진다)."""
    import enemy_nav
    need = getattr(enemy_nav, 'FOOTING', 16.0)
    for name in COMBAT:
        room = _locked(name)
        for kind in JUMPERS + ('guard',):
            g = _graph(room, kind)
            for n, (x, y) in g.nodes.items():
                assert _footing(g, x, y) >= need - 0.01, (name, kind, n, x, _footing(g, x, y))


def test_jump_landings_have_real_footing():
    """뛰어 내리는 자리(x1)도 몸이 바닥에 FOOTING 넘게 걸친다."""
    import enemy_nav
    need = getattr(enemy_nav, 'FOOTING', 16.0)
    for name in ('arena_05', 'hub_cavern', 'bridge_06', 'causeway_12', 'stairs_07', 'twin_11', 'atrium_17'):
        room = _locked(name)
        for kind in JUMPERS:
            g = _graph(room, kind)
            for a, edges in g.edges.items():
                for b, k, _c, extra in edges:
                    if k == 'jump':
                        x1 = extra[2]
                        assert _footing(g, x1, g.nodes[b][1]) >= need - 0.01, (name, kind, a, b, x1)


def test_drop_timer_ends_before_the_next_platform():
    """발판 아래로 빠질 때 발판을 무시하는 시간(DROP_TIME)은 다음 발판까지 떨어지는 시간보다 넉넉히 짧다.
    (causeway_12: 9줄 발판에서 빠진 사냥개가 13줄 발판까지 지나쳐 가시 바닥에 떨어졌다: 3줄 낙하 0.32초 > 0.3초 + 몇 프레임)"""
    import math
    import enemy_nav
    for name in ('causeway_12', 'hub_cavern', 'descent_16', 'ascent_15', 'atrium_17'):
        room = _locked(name)
        for kind in JUMPERS + ('guard',):
            g = _graph(room, kind)
            for a, edges in g.edges.items():
                for b, k, _c, _x in edges:
                    if k != 'drop':
                        continue
                    drop = g.nodes[a][1] - g.nodes[b][1] - 1
                    t = math.sqrt(2 * drop / config.GRAVITY)
                    assert enemy_nav.DROP_TIME + 4 * DT < t, (name, kind, a, b, round(t, 3))


def test_fall_edges_leave_the_floor_completely():
    """낭떠러지로 떨어지는 간선의 낙하 x에서는 몸이 떠나는 바닥에 걸치지 않는다 (plaza_13: 쥐가 발판 끝 2px에 걸려
    걸어 나갔다 되돌아오기를 되풀이하며 떨었다)."""
    for name in ('plaza_13', 'hall_01', 'tower_03', 'terrace_10', 'atrium_17'):
        room = _locked(name)
        for kind in JUMPERS + ('guard',):
            g = _graph(room, kind)
            for a, edges in g.edges.items():
                for b, k, _c, extra in edges:
                    if k == 'fall':
                        assert extra is not None and _footing(g, extra, g.nodes[a][1]) == 0, (name, kind, a, b, extra)


# 바닥 가운데 가시 구덩이(13~15열). 주인공은 한쪽, 적 셋은 다른 쪽.
PIT = ['#' * 32] + ['#' + '.' * 30 + '#'] * 9 + ['#' * 13 + '^^^' + '#' * 16, '#' * 32]


def _pit_run(kind, hero_col, enemy_cols, seconds=10):
    options.test_mode = True
    try:
        room, p = _world(PIT, hero_col * T + 30, 10)
        es = [_add(kind, c * T + 30, room, p, 10) for c in enemy_cols]
        with _TrapSpy() as spy:
            for _ in range(int(seconds * 60)):
                game_world.update(DT)
                p.x, p.vx = hero_col * T + 30, 0.0
        return spy.hurt, es
    finally:
        options.test_mode = False
        game_world.clear()


def test_jumpers_do_not_land_in_spike_pit_when_crossing():
    """쥐·슬럼·사냥개 셋이 구덩이 건너편 주인공에게 간다: 아무도 스스로 가시에 찔리지 않는다 (뛰어넘기·동료 넘기 뜀 모두)."""
    for kind in JUMPERS:
        for hero, foes in ((17, (5, 7, 9)), (16, (22, 25, 28)), (11, (20, 23, 26))):
            hurt, _es = _pit_run(kind, hero, foes)
            assert not hurt, (kind, hero, hurt)


def test_cross_hop_needs_safe_landing():
    """동료를 넘는 낮은 뜀(CROSS_HOP)은 내릴 자리가 가시 위·허공이면 뛰지 않는다."""
    options.test_mode = True
    try:
        room, p = _world(PIT, 16 * T + 30, 10)
        e = _add('slum', 20 * T + 30, room, p, 10)
        game_world.update(DT)
        assert hasattr(e, '_hop_landing_ok')
        assert not e._hop_landing_ok(14 * T + 30)           # 가시 구덩이 위
        assert e._hop_landing_ok(17 * T + 30)
    finally:
        options.test_mode = False
        game_world.clear()


# ----- 2. 주인공 아래 -----
# 바닥(11줄)에서 4줄 위(7줄) 단: 2단 점프로만 오르는 높이 (도약 1250 -> 약 200px < 240px)
LEDGE = ['#' * 24] + ['#' + '.' * 22 + '#'] * 6 + ['#' + '.' * 13 + '#' * 9 + '#'] + ['#' + '.' * 22 + '#'] * 3 + ['#' * 24]


def test_jumpers_reach_four_row_ledge_within_six_seconds():
    """쥐·슬럼·사냥개: 한 번 뜀으로 못 오르는 4줄 위 단의 주인공에게 6초 안에 올라간다 (웅크렸다 높이 뛴다)."""
    for kind in JUMPERS:
        options.test_mode = True
        try:
            room, p = _world(LEDGE, 19 * T + 30, 7)
            e = _add(kind, 6 * T + 30, room, p, 11)
            up = False
            for _ in range(6 * 60):
                game_world.update(DT)
                p.x, p.vx = 19 * T + 30, 0.0
                if e.on_ground and abs(e.y - room.tile_top(7)) < 1:
                    up = True
                    break
            assert up, (kind, e.x, e.y)
        finally:
            options.test_mode = False
            game_world.clear()


def test_high_leap_has_a_crouch_before_it():
    """높이 뛰기 전에 웅크린다 (주인공이 읽을 수 있게): 뛰기 직전 NAV_HIGH_WINDUP 동안 멈춰 선다."""
    options.test_mode = True
    try:
        room, p = _world(LEDGE, 19 * T + 30, 7)
        e = _add('rat', 12 * T + 30, room, p, 11)
        still = 0.0
        best = 0.0
        for _ in range(6 * 60):
            y0 = e.y
            game_world.update(DT)
            p.x, p.vx = 19 * T + 30, 0.0
            if e.on_ground and abs(e.vx) < 1 and e.state == 'CHASE':
                still += DT
            elif not e.on_ground and y0 == room.tile_top(11) and e.vy > config.ENEMY_STATS['rat']['leap'] * 1.05:
                best = still
                break
            else:
                still = 0.0
        assert best >= config.NAV_HIGH_WINDUP - 2 * DT, best
    finally:
        options.test_mode = False
        game_world.clear()


# 간수: 바닥(11줄), 주인공은 6줄 위 단(5줄) — 예전 울림 찍기 범위(4.2줄) 밖, FAR_REACH(720px) 안
TALL = ['#' * 20] + ['#' + '.' * 18 + '#'] * 4 + ['#' + '.' * 9 + '#' * 9 + '#'] + ['#' + '.' * 18 + '#'] * 5 + ['#' * 20]


def test_guard_quakes_hero_six_rows_above_within_six_seconds():
    import projectile
    options.test_mode = True
    try:
        room, p = _world(TALL, 14 * T + 30, 5)
        _add('guard', 9 * T + 30, room, p, 11)
        made = []
        orig = game_world.add_object

        def spy(o, layer):
            made.append(o)
            return orig(o, layer)
        game_world.add_object = spy
        try:
            for _ in range(6 * 60):
                game_world.update(DT)
                p.x, p.vx = 14 * T + 30, 0.0
                if any(isinstance(o, projectile.Shockwave) for o in made):
                    break
        finally:
            game_world.add_object = orig
        waves = [o for o in made if isinstance(o, projectile.Shockwave)]
        assert waves and all(w.y == room.tile_top(5) for w in waves), [type(o).__name__ for o in made][:10]
    finally:
        options.test_mode = False
        game_world.clear()


# ----- 3. 투척병 -----
FLAT = ['#' * 32] + ['#' + '.' * 30 + '#'] * 10 + ['#' * 32]


def test_thrower_back_hop_moves_back_and_does_not_repeat_in_place():
    """거리 두기(keep_away) 경계에서 공격 차례를 기다리며 서성이는 투척병 (ascent_15 사례):
    뒤로 뛰면 실제로 물러나고, 8초 동안 같은 자리(60px)에서 세 번 뛰지 않는다."""
    import enemy
    options.test_mode = True
    orig = enemy.Enemy._token_ok
    enemy.Enemy._token_ok = lambda self: False              # 다른 적들이 공격 중: 차례를 기다린다
    try:
        keep = config.ENEMY_STATS['thrower']['keep_away']
        for gap in (keep - 4, keep + 6, keep + 20):
            room, p = _world(FLAT, 6 * T + 30, 11)
            e = _add('thrower', 6 * T + 30 + gap, room, p, 11)
            e.state, e.alarmed = 'CHASE', True
            takeoffs = []
            ground = True
            for _ in range(8 * 60):
                game_world.update(DT)
                p.x, p.vx = 6 * T + 30, 0.0
                if ground and not e.on_ground and e.vy > 300:
                    takeoffs.append(round(e.x))
                ground = e.on_ground
            for i in range(len(takeoffs) - 2):
                trio = takeoffs[i:i + 3]
                assert max(trio) - min(trio) >= 60, (gap, takeoffs)
            game_world.clear()
    finally:
        enemy.Enemy._token_ok = orig
        options.test_mode = False
        game_world.clear()


def test_thrower_does_not_hop_back_into_an_ally():
    """뒤로 뛸 자리에 동료가 서 있으면 뛰지 않는다 (투척병 무리가 서로 밀려 거리 두기 경계를 드나들며 뛰기를 되풀이했다)."""
    options.test_mode = True
    try:
        room, p = _world(FLAT, 6 * T + 30, 11)
        e = _add('thrower', 6 * T + 30 + 250, room, p, 11)
        e.face_dir = -1
        game_world.update(DT)
        assert e._floor_behind(far=True)
        _add('thrower', e.x + e.hb_w / 2 + 100, room, p, 11)
        game_world.update(DT)
        e.face_dir = -1
        assert not e._floor_behind(far=True)
    finally:
        options.test_mode = False
        game_world.clear()


# 왼쪽 위 단(7줄, 1~10열)에 무당, 주인공은 오른쪽 바닥(11줄) 멀리
STEP = ['#' * 32] + ['#' + '.' * 30 + '#'] * 6 + ['#' + '#' * 10 + '.' * 20 + '#'] + ['#' + '.' * 30 + '#'] * 3 + ['#' * 32]


def test_shaman_comes_down_to_the_heros_floor():
    """무당: 다른 층의 주인공 앞에서 멈춰 서지 않고 길을 따라 같은 바닥으로 내려와 알맞은 거리(keep_away~approach)에 선다."""
    options.test_mode = True
    try:
        room, p = _world(STEP, 27 * T + 30, 11)
        e = _add('shaman', 5 * T + 30, room, p, 7)
        e.state, e.alarmed = 'CHASE', True
        down = False
        for _ in range(8 * 60):
            game_world.update(DT)
            p.x, p.vx = 27 * T + 30, 0.0
            if e.on_ground and abs(e.y - room.tile_top(11)) < 1:
                down = True
        s = config.ENEMY_STATS['shaman']
        assert down and s['keep_away'] - 40 <= abs(p.x - e.x) <= s['approach'] + 40, (e.x, e.y)
    finally:
        options.test_mode = False
        game_world.clear()


SHELF = ['#' * 32] + ['#' + '.' * 30 + '#'] * 8 + ['#' + '.' * 21 + '#' * 9 + '#'] * 2 + ['#' * 32]


def test_thrower_does_not_throw_straight_over_the_heros_head():
    """투척병: 곧게 던진 고철은 손 높이로 가로로 난다. 두 줄 위 단에서 던지면 주인공 머리 위로 지나가므로
    (foundry_14 숨은 자리 사례) 손 높이가 주인공 몸에 닿을 때만 곧게 던진다. 같은 바닥에서는 그대로 던진다."""
    import projectile
    options.test_mode = True
    try:
        room, p = _world(SHELF, 14 * T + 30, 11)
        e = _add('thrower', 26 * T + 30, room, p, 9)
        game_world.update(DT)
        assert not e._throw_clear(), (e.y, p.y)
        made = []
        orig = game_world.add_object

        def spy(o, layer):
            made.append(o)
            return orig(o, layer)
        game_world.add_object = spy
        try:
            e.state, e.alarmed = 'CHASE', True
            for _ in range(6 * 60):
                game_world.update(DT)
                p.x, p.vx = 14 * T + 30, 0.0
        finally:
            game_world.add_object = orig
        miss = [(int(o.x), int(o.y), int(p.y)) for o in made if isinstance(o, projectile.Scrap)
                and not (p.y - 9 <= o.y <= p.y + config.PLAYER_HB_H + 9)]
        assert not miss, miss
    finally:
        options.test_mode = False
        game_world.clear()
    options.test_mode = True
    try:
        room, p = _world(FLAT, 14 * T + 30, 11)
        e = _add('thrower', 24 * T + 30, room, p, 11)
        game_world.update(DT)
        assert e._throw_clear()
    finally:
        options.test_mode = False
        game_world.clear()



def test_five_waiting_drones_do_not_overlap_while_swaying():
    """드론 다섯이 자리(DRONE_SLOTS)를 다 채우고 기다릴 때, 자리에서 흔들려도 몸(가로 80·세로 64)이 서로 겹치지 않는다
    (E1_stuck_09 사례: 가운데 위 자리와 양옆 위 자리가 가로 90px밖에 떨어져 있지 않다)."""
    options.test_mode = True
    try:
        room, p = _world(FLAT, 15 * T + 30, 11)
        ds = [_add('drone', (5 + 5 * i) * T, room, p, 6) for i in range(5)]
        for d in ds:
            d.see()
            d.cooldown = 99.0
        hit = 0.0
        for i in range(10 * 60):
            game_world.update(DT)
            p.x, p.vx = 15 * T + 30, 0.0
            if i < 4 * 60:
                continue
            for a in ds:
                for b in ds:
                    if a is not b and abs(a.x - b.x) < (a.hb_w + b.hb_w) / 2 and abs(a.y - b.y) < (a.hb_h + b.hb_h) / 2:
                        hit += DT / 2
        assert hit < 0.05, hit
    finally:
        options.test_mode = False
        game_world.clear()



def test_six_drones_next_to_a_wall_do_not_share_one_slot():
    """주인공이 왼쪽 벽에 붙어 서면 벽 쪽 기다리는 자리는 못 쓴다 (bridge_06 드론 6마리 사례: 셋이 한 자리를 함께 써 겹쳤다).
    기본 자리가 막히거나 차면 바깥 자리를 써서 몸이 서로 겹치지 않는다."""
    options.test_mode = True
    try:
        room, p = _world(FLAT, 2 * T + 30, 11)
        ds = [_add('drone', (6 + 3 * i) * T, room, p, 6) for i in range(6)]
        for d in ds:
            d.see()
            d.cooldown = 99.0
        hit = 0.0
        for i in range(10 * 60):
            game_world.update(DT)
            p.x, p.vx = 2 * T + 30, 0.0
            if i < 5 * 60:
                continue
            for a in ds:
                for b in ds:
                    if a is not b and abs(a.x - b.x) < (a.hb_w + b.hb_w) / 2 and abs(a.y - b.y) < (a.hb_h + b.hb_h) / 2:
                        hit += DT / 2
        assert hit < 0.05, (hit, [d.slot for d in ds])
    finally:
        options.test_mode = False
        game_world.clear()

# ----- 4. 기다리는 까닭 -----
def test_enemy_reports_why_it_waits():
    """공격 수(ATTACK_TOKENS)가 꽉 차 사거리 안에서 기다리는 적은 wait_reason 'token', 쫓아가는 중이면 None."""
    options.test_mode = True
    try:
        room, p = _world(FLAT, 15 * T + 30, 11)
        e = _add('slum', 25 * T + 30, room, p, 11)
        game_world.update(DT)
        e.state = 'CHASE'
        e.alarmed = True
        for _ in range(10):
            game_world.update(DT)
            p.x, p.vx = 15 * T + 30, 0.0
        assert e.wait_reason is None, e.wait_reason
        import enemy
        orig = enemy.Enemy._token_ok
        enemy.Enemy._token_ok = lambda self: False
        try:
            for _ in range(5 * 60):
                game_world.update(DT)
                p.x, p.vx = 15 * T + 30, 0.0
            assert e.wait_reason == 'token', (e.wait_reason, e.x)
        finally:
            enemy.Enemy._token_ok = orig
    finally:
        options.test_mode = False
        game_world.clear()



def test_shaman_at_its_distance_reports_waiting_for_a_cast():
    """무당은 직접 공격이 없다. 보호막을 걸 동료가 없어 알맞은 거리(keep_away~approach)에 서 있을 때는
    막힌 것이 아니라 기다리는 것이다: wait_reason 'support' (조사 도구가 stuck이 아닌 waiting으로 센다)."""
    options.test_mode = True
    try:
        room, p = _world(FLAT, 8 * T + 30, 11)
        e = _add('shaman', 15 * T + 30, room, p, 11)
        e.state, e.alarmed = 'CHASE', True
        for _ in range(3 * 60):
            game_world.update(DT)
            p.x, p.vx = 8 * T + 30, 0.0
        s = config.ENEMY_STATS['shaman']
        assert s['keep_away'] <= abs(e.x - p.x) <= s['approach'], e.x
        assert e.wait_reason == 'support', e.wait_reason
    finally:
        options.test_mode = False
        game_world.clear()

if __name__ == '__main__':
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            n += 1
    print(f'{n}개 통과')
