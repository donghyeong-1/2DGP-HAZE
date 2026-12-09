"""E3 떨어지는 공격과 보스 스스로의 내려찍기가 위쪽 지형에 막히지 않는다 (2026-12-10, 창 없이). 실행: python tests/test_e3_falls.py

사용자(2026-12-09): "공격 하늘에서 떨어지는거 위에 지형에 안막히도록"
규칙(지휘 쪽 판단, docs/DECISIONS.md): 떨어지는 공격은 예고가 가리킨 자리까지 간다. 얇은 발판은 모두 지나간다.
두꺼운 벽은 예고가 그 벽 위를 가리킨 것이 아니면 지나간다. 예고 표시는 실제로 닿는 자리(주인공이 선 바닥 높이)에 그린다.
발판 밑에 서면 안전한 자리가 되는 일이 없게 한다.
재현(E3 조사): N-00 결정 낙하는 주인공 자리 밖에서 위 발판에 멈췄다(발판 밑이 안전했다). 문지기는 매달린 벽 아래 발판으로
뛰어오르다 머리를 박고 바닥으로 떨어졌다. 크래셔·문지기는 낮은 발판으로 뛰면 마지막 프레임에 발판을 지나쳐 바닥에 내려앉았다.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import room as room_module  # noqa: E402
from player import Player  # noqa: E402
from room import Room  # noqa: E402

T = config.TILE
O = config.ORIGIN
DT = 1 / 60
UNDER_LEFT = (9, 17)          # boss_arena: 왼쪽 얇은 발판(줄 14) 밑 바닥
UNDER_MID = (19, 17)          # boss_arena: 가운데 높은 발판(줄 10) 밑 바닥
_INFO = {}


def info(name):
    import ai_probe
    if name not in _INFO:
        _INFO[name] = ai_probe.RoomInfo(name)
    return _INFO[name]


def run(frames, p, pin=True):
    """시간을 돌린다. pin이면 주인공을 그 자리에 세워 둔다(맞아도 밀려나지 않게)."""
    x, y = p.x, p.y
    for _ in range(frames):
        effects.hit_stop_left = 0.0
        effects.slow_left = 0.0
        game_world.update(DT)
        p.invuln_left = 0.0
        if pin:
            p.x, p.y, p.vx = x, y, 0.0


def make_player(arena, cell, origin=False):
    game_world.clear()
    effects.reset()
    room = Room.load(arena, ('L',)) if origin else Room.load(arena)
    room.locked = True
    px, py = info(arena).world(cell)
    p = Player(px, py, room)
    p.on_ground = True
    p.hp = p.max_hp = 10 ** 6
    p.gauge.value = 60
    game_world.add_object(p, game_world.LAYER_PLAYER)
    return room, p


def make_origin(cell, phase):
    import origin
    room, p = make_player('boss_arena', cell, origin=True)
    b = origin.spawn(room, p)
    b.finish_intro()
    b.alt = origin.floor_at(room, p.x, p.y + 4)
    b.y = b.alt + O['hover']
    for bl in b.blades:
        bl.x, bl.y = b.orbit_pos(bl.i)
    b.rng = random.Random(1)
    b.phase = phase
    b.cooldown = 99.0
    if phase >= 2:
        b.command_done = True
    return room, p, b


def make_boss(kind, cell, bcell=None):
    arena = 'gate_arena' if kind == 'gatekeeper' else 'boss_arena'
    room, p = make_player(arena, cell)
    bx, by = info(arena).world(bcell or info(arena).boss_cell)
    if kind == 'gatekeeper':
        from gatekeeper import Gatekeeper as K
    else:
        from boss import Boss as K
    b = K(bx, by, room, p)
    b.on_ground = True
    b.rng = random.Random(1)
    game_world.add_object(b, game_world.LAYER_ENEMY)
    return room, p, b


def thin_platform_between(room, x, y_low, y_high):
    """x 열에서 y_low(아래)와 y_high(위) 사이에 얇은 발판 윗면이 있나."""
    col = room.col_of(x)
    for r in range(room.nrows):
        top = room.tile_top(r)
        if y_low < top < y_high and room.tile_at(col, r) == room_module.ONEWAY:
            return True
    return False


def objs(name):
    return [o for layer in game_world.world for o in layer if type(o).__name__ == name]


# ----------------------------------------------------------------------------------------------------------------
def test_meteors_pass_thin_platforms_and_land_at_the_player_floor():
    """결정 낙하는 표시된 자리 모두에서 주인공이 선 높이의 바닥까지 떨어진다 (위 발판에서 멈추지 않는다)."""
    import origin
    for cell in (UNDER_LEFT, UNDER_MID):
        room, p, b = make_origin(cell, 3)
        b.start_pattern('meteor')
        meteors = objs('Meteor')
        marks = {round(m.x): m for m in objs('Mark')}
        assert len(meteors) >= 3, len(meteors)
        for m in meteors:
            want = origin.floor_at(room, m.x, p.y + 40)
            assert abs(m.floor - want) < 1, (cell, m.x, m.floor, want)
            assert not thin_platform_between(room, m.x, p.y + 1, m.floor + 1) or m.floor <= p.y, (m.x, m.floor)
            mk = marks.get(round(m.x))
            assert mk is not None and abs(mk.y - m.floor) < 1, (m.x, getattr(mk, 'y', None), m.floor)


def test_a_player_under_a_platform_is_not_safe_from_meteors():
    """발판 밑으로 숨어도 그 자리에 떨어지는 결정에 맞는다: 결정마다 그 x의 발판 밑에 주인공을 세워 본다."""
    room, p, b = make_origin(UNDER_LEFT, 3)
    b.start_pattern('meteor')
    under = [m for m in objs('Meteor') if abs(m.x - p.x) > 1 and thin_platform_between(room, m.x, p.y + 1, room.height)]
    assert under, '왼쪽 발판 밑에 떨어지는 결정이 있어야 한다'
    m = under[0]
    p.x = m.x
    hp0 = p.hp
    run(int((m.delay + 1.2) * 60), p)
    assert p.hp < hp0, (m.x, m.floor)


def test_falling_attacks_reach_a_player_standing_under_platforms():
    """크래셔 고철 더미·고철 기둥, N-00 검 비·대검·결정 낙하·조각 던지기·기둥: 발판 밑의 주인공이 맞는다."""
    cases = [('crasher', '_stomp_rubble', 1), ('crasher', '_drop_pillars', 2), ('crasher', '_toss_scrap', 1),
             ('origin', 'rain', 2), ('origin', 'greatblade', 3), ('origin', 'meteor', 3), ('origin', 'chunk', 2),
             ('origin', 'pillar', 2)]
    for cell in (UNDER_LEFT, UNDER_MID):
        for kind, attack, phase in cases:
            if kind == 'origin':
                room, p, b = make_origin(cell, phase)
                b.start_pattern(attack)
            else:
                room, p, b = make_boss(kind, cell)
                b.phase = phase
                getattr(b, attack)()
                game_world.remove_object(b)              # 공격 하나만 본다 (다음 패턴을 고르지 않게)
            hp0 = p.hp
            run(300, p)
            assert p.hp < hp0, (cell, kind, attack)


def test_debris_lands_on_the_floor_it_warned():
    """크래셔 고철 더미: 예고(바닥 표시)를 그린 높이와 떨어져 멈추는 높이가 같고, 주인공 발보다 높은 발판에 걸리지 않는다."""
    for cell in (UNDER_LEFT, UNDER_MID):
        for attack in ('_stomp_rubble', '_wall_crash'):
            room, p, b = make_boss('crasher', cell)
            getattr(b, attack)()
            game_world.remove_object(b)
            debris = objs('Debris')
            assert debris
            landed = {}
            orig = game_world.remove_object

            def rm(o, landed=landed, orig=orig):
                if type(o).__name__ == 'Debris':
                    landed[id(o)] = o.y
                orig(o)
            game_world.remove_object = rm
            try:
                run(200, p, pin=False)
            finally:
                game_world.remove_object = orig
            for d in debris:
                assert d.floor_y <= p.y + 1 or not thin_platform_between(room, d.x, p.y + 1, d.floor_y + 1), (d.x, d.floor_y)
                if id(d) in landed and landed[id(d)] <= d.floor_y + 1:
                    assert abs(landed[id(d)] - d.floor_y) < 30, (d.x, landed[id(d)], d.floor_y)


def test_gatekeeper_vault_does_not_bump_the_hanging_wall():
    """문지기방: 천장에 매달린 벽 바로 밑 발판의 주인공에게 뛰면 그 발판에 내려앉아 맞힌다. 위쪽 벽을 피해서는 닿지 못하는
    먼 자리에서는 뛰어 찍기 자리가 없다(머리를 박고 바닥으로 떨어져 헛치던 것): 다른 기술이나 다가가기."""
    seen = 0
    for cell in ((9, 10), (30, 10), (19, 6)):
        for bcell in ((3, 15), (16, 15), (22, 15), (36, 15), None):
            room, p, b = make_boss('gatekeeper', cell, bcell)
            target = b.vault_landing()
            if target is None:
                continue
            seen += 1
            b._pick_move = lambda d, dy: 'vault'
            b.cooldown = 0.0
            b.roar_left = 0.0
            if b.state == 'IDLE':
                b.see()
            hp0 = p.hp
            started = False
            for _ in range(400):
                run(1, p)
                started = started or b.state == 'ATTACK'
                if started and b.state != 'ATTACK':
                    break
            assert abs(b.y - target[1]) < 2 and abs(b.x - target[0]) < 80, (cell, bcell, target, round(b.x), round(b.y))
            run(60, p)                                   # 착지 직격 반경 밖이면 그 발판을 달리는 충격파가 맞힌다
            assert p.hp < hp0, (cell, bcell, target)
    assert seen >= 8, seen


def test_boss_jumps_land_on_low_platforms_instead_of_falling_through():
    """크래셔 도약·문지기 뛰어 찍기: 낮은 발판(크래셔 방 줄 14, 문지기 방 줄 11)의 주인공에게 뛰면 그 발판에 내려앉는다."""
    cases = [('crasher', (9, 13), (20, 17), 'leap'), ('crasher', (36, 13), (28, 17), 'leap'),
             ('gatekeeper', (9, 10), (16, 15), 'vault'), ('gatekeeper', (30, 10), (22, 15), 'vault')]
    for kind, cell, bcell, move in cases:
        room, p, b = make_boss(kind, cell, bcell)
        if kind == 'gatekeeper':
            b._pick_move = lambda d, dy, m=move: m
            target = b.vault_landing()
        else:
            b._choose_pattern = lambda m=move: m
            target = b.leap_landing()
        assert target is not None, (kind, cell)
        b.cooldown = 0.0
        b.roar_left = 0.0
        if b.state == 'IDLE':
            b.see()
        hp0 = p.hp
        started = False
        for _ in range(400):
            run(1, p)
            started = started or b.state == 'ATTACK'
            if started and b.state != 'ATTACK':
                break
        assert abs(b.y - target[1]) < 2, (kind, cell, target, round(b.x), round(b.y))
        assert p.hp < hp0, (kind, cell)


if __name__ == '__main__':
    passed = failed = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn()
                passed += 1
                print('통과', name)
            except AssertionError as e:
                failed += 1
                print('실패', name, e)
    print(f'{passed}개 통과, 실패 {failed}')
    sys.exit(1 if failed else 0)
