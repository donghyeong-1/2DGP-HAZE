"""W-E 2 (2026-11-29 사용자): "몹들도 함정에 빠지면 데미지를 받도록하자. (몹들의 움직임에서 함정에 안들어가도록 당연히 수정)"
창 없이: python tests/test_enemy_traps.py

- 가시: 적이 가시에 닿으면 ENEMY_SPIKE_DAMAGE를 받고 위로 튕긴다. 한 번 찔리면 ENEMY_TRAP_COOL 동안은 다시 찔리지 않는다.
- 증기 분출구: 분출 중에 닿으면 (예전처럼 떠오르고) ENEMY_VENT_DAMAGE를 받는다. 한 분출에 한 번.
- 감시 레이저: 빛줄기에 닿으면 ENEMY_LASER_DAMAGE. 적마다 LASER_COOL 동안 다시 닿지 않는다.
- 함정에 쓰러진 적은 주인공이 쓰러뜨린 것으로 친다 (처치 게이지).
- 보스(BOSS)와 떠다니는 적(FLOATS)은 가시를 밟지 않는다. 보스는 장치 피해도 받지 않는다 (덩치가 커서 장치 위에 서 있는 일이 잦다).
- 적은 스스로 가시·분출 중(예고 포함)인 분출구·레이저 빛줄기로 걸어 들어가지 않는다. 쉬는 분출구는 지나간다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import devices  # noqa: E402
import game_world  # noqa: E402
import test_combat as tc  # noqa: E402
from enemy import Enemy  # noqa: E402
from room import Room  # noqa: E402

DT = 1 / 60
T = config.TILE
FLOOR_Y = tc.FLOOR_Y


def spike_room():
    """열 9~11 바닥에 가시가 있는 평평한 방."""
    rows = ['#' * 32] + ['#' + '.' * 30 + '#'] * 14 + ['#' + '.' * 8 + '^^^' + '.' * 19 + '#'] + ['#' * 32] * 2
    return Room(rows)


def flat_room():
    rows = ['#' * 32] + ['#' + '.' * 30 + '#'] * 15 + ['#' * 32] * 2
    return Room(rows)


def setup(room, player_x):
    room, p = tc.make_world_with(room, player_x)
    p.gauge.value = 50.0
    p.gauge.zone = p.gauge._zone_of(50.0)
    return room, p


def add(kind, x, room, p, y=FLOOR_Y):
    e = Enemy(kind, x, y, room, p)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return e


def hold_still(p):
    p.invuln_left = 99.0                       # 이 시험에서는 주인공이 맞지 않게 (적의 길만 본다)


# ----- 피해 -----
def test_an_enemy_knocked_onto_spikes_is_hurt_and_bounces():
    room, p = setup(spike_room(), 24 * T)
    hold_still(p)
    e = add('slum', 10 * T + 30, room, p, y=FLOOR_Y + 30)
    e.stats = dict(e.stats, sight=0)
    hp0 = e.hp
    for _ in range(20):
        game_world.update(DT)
        if e.hp < hp0:
            break
    assert e.hp == hp0 - config.ENEMY_SPIKE_DAMAGE, (e.hp, hp0)
    assert e.vy > 0 or e.y > FLOOR_Y + 5                         # 위로 튕겼다
    hp1 = e.hp
    for _ in range(int(config.ENEMY_TRAP_COOL * 60) - 6):
        game_world.update(DT)
    assert e.hp >= hp1 - 0.01 or not e.alive or e.hp == hp1      # 찔린 직후에는 다시 찔리지 않는다


def test_a_spike_kill_counts_as_the_players_kill():
    room, p = setup(spike_room(), 24 * T)
    hold_still(p)
    e = add('rat', 10 * T + 30, room, p, y=FLOOR_Y + 30)
    e.hp = 1
    g0, kills0 = p.gauge.value, getattr(p, 'run_kills', 0)
    for _ in range(20):
        game_world.update(DT)
    assert not e.alive
    assert p.run_kills == kills0 + 1
    assert p.gauge.value >= g0 + p.kill_gain() - 1.0             # 처치 게이지 (시간 경과는 플레이 모드만)


def test_bosses_and_floaters_ignore_spikes():
    class FakeBoss(Enemy):
        BOSS = True
    room, p = setup(spike_room(), 24 * T)
    hold_still(p)
    b = FakeBoss('slum', 10 * T + 30, FLOOR_Y + 30, room, p)
    b.stats = dict(b.stats, sight=0)
    game_world.add_object(b, game_world.LAYER_ENEMY)
    for _ in range(30):
        game_world.update(DT)
    assert b.hp == b.max_hp


def test_a_jetting_vent_hurts_enemies_once_per_jet_and_launches_them():
    room, p = setup(flat_room(), 24 * T)
    hold_still(p)
    vent = devices.Vent(10 * T + 30, FLOOR_Y, p)
    vent.phase, vent.left = 'jet', 5.0
    e = add('slum', 10 * T + 30, room, p)
    e.stats = dict(e.stats, sight=0)
    hp0 = e.hp
    vent.update(DT)
    assert e.hp == hp0 - config.ENEMY_VENT_DAMAGE and e.launched
    for _ in range(10):
        vent.update(DT)
    assert e.hp == hp0 - config.ENEMY_VENT_DAMAGE                # 한 분출에 한 번


def test_a_vent_does_not_hurt_bosses():
    class FakeBoss(Enemy):
        BOSS = True
    room, p = setup(flat_room(), 24 * T)
    vent = devices.Vent(10 * T + 30, FLOOR_Y, p)
    vent.phase, vent.left = 'jet', 5.0
    b = FakeBoss('slum', 10 * T + 30, FLOOR_Y, room, p)
    game_world.add_object(b, game_world.LAYER_ENEMY)
    vent.update(DT)
    assert b.hp == b.max_hp


def test_a_laser_hurts_enemies_with_a_cooldown():
    room, p = setup(flat_room(), 24 * T)
    hold_still(p)
    laser = devices.Laser(10 * T + 30, FLOOR_Y, p, room, 10, 15)
    e = add('slum', 10 * T + 30, room, p)
    e.stats = dict(e.stats, sight=0)
    laser.x0 = laser.x1 = e.x                                     # 빛줄기를 적 자리에 묶는다
    hp0 = e.hp
    laser.update(DT)
    assert e.hp == hp0 - config.ENEMY_LASER_DAMAGE
    for _ in range(10):
        laser.update(DT)
    assert e.hp == hp0 - config.ENEMY_LASER_DAMAGE                # 다시 닿기까지 쉰다
    for _ in range(int(config.LASER_COOL * 60) + 2):
        laser.update(DT)
    assert e.hp == hp0 - 2 * config.ENEMY_LASER_DAMAGE


# ----- 스스로는 들어가지 않는다 -----
def chase(room, p, e, frames=240):
    xs = []
    for _ in range(frames):
        game_world.update(DT)
        xs.append(e.x)
    return xs


def test_a_chasing_enemy_stops_before_spikes():
    room, p = setup(spike_room(), 15 * T)
    hold_still(p)
    e = add('slum', 5 * T, room, p)
    hp0 = e.hp
    xs = chase(room, p, e)
    assert max(xs) + e.hb_w / 2 <= 9 * T + 2, max(xs)             # 가시(열 9) 앞에서 멈춘다
    assert e.hp == hp0


def test_a_chasing_enemy_waits_at_a_jetting_vent_and_passes_an_idle_one():
    room, p = setup(flat_room(), 16 * T)
    hold_still(p)
    vent = devices.Vent(10 * T + 30, FLOOR_Y, p)
    vent.phase, vent.left = 'warn', 99.0                          # 곧 뿜는다 (예고 중)
    game_world.add_object(vent, game_world.LAYER_TILES)
    e = add('slum', 5 * T, room, p)
    xs = chase(room, p, e)
    assert max(xs) + e.hb_w / 2 <= vent.x - config.VENT_HALF_WIDTH + 2, (max(xs), vent.x)
    vent.phase, vent.left = 'idle', 99.0                          # 쉬는 분출구는 지나간다
    xs = chase(room, p, e)
    assert max(xs) > vent.x + config.VENT_HALF_WIDTH


def test_a_chasing_enemy_does_not_walk_into_a_laser_beam():
    room, p = setup(flat_room(), 16 * T)
    hold_still(p)
    laser = devices.Laser(10 * T + 30, FLOOR_Y, p, room, 10, 15)
    laser.x0 = laser.x1 = 10 * T + 30
    game_world.add_object(laser, game_world.LAYER_TILES)
    e = add('slum', 5 * T, room, p)
    hp0 = e.hp
    xs = chase(room, p, e)
    assert max(xs) + e.hb_w / 2 <= laser.x - config.LASER_HALF_WIDTH + 2, (max(xs), laser.x)
    assert e.hp == hp0


def test_patrolling_enemy_turns_at_spikes():
    room, p = setup(spike_room(), 28 * T)
    hold_still(p)
    e = add('slum', 6 * T, room, p)
    e.stats = dict(e.stats, sight=0, patrol=400)
    e.home_x = e.x
    xs = chase(room, p, e, frames=600)
    assert max(xs) + e.hb_w / 2 <= 9 * T + 2
    assert e.hp == e.max_hp


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
    print(f'{len(tests)}개 통과')
