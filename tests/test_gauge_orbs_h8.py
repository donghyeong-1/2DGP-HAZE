"""H8 게이지 구슬의 비행 경로 (2026-11-30 사용자): "게이지 흡수할 때 주인공한테 직선으로 날라오는게 아니라 상대 주변으로
한번 빠졋다가 슈웅 들어오자. 위아래로 빠져서 주인공으로 날라오도록."
창 없이: python tests/test_gauge_orbs_h8.py

- 구슬은 맞은 적 주변에서 먼저 위쪽 또는 아래쪽으로 튀어 나간다(한 번에 나온 구슬은 위·아래로 갈라진다).
  튀어 나가는 동안 주인공과의 거리는 줄지 않는다.
- 아래로 빠진 구슬은 바닥을 뚫고 들어가지 않는다(바닥 위 ORB_FLOOR_GAP에서 꺾인다).
- 잠깐 멈칫한 뒤 가속하며 주인공에게 빨려 든다: 마지막 구간이 가장 빠르다.
- 전체 비행은 ORB_FLIGHT_MIN~ORB_FLIGHT_MAX초(0.35~0.5초 안), 사라진 구슬을 대신 넣는 나이(ORB_MAX_AGE)보다 짧다.
- 게이지 양은 그대로다(한 번 타격·강타 8개·궁극기처럼 많을 때, 주인공이 움직여도).
- '슈웅' 소리(orb_swoop)는 묶음마다 한 번, 빨려 들기 시작할 때. 흡수 소리(orb_absorb)는 묶음의 마지막 구슬이 닿을 때 한 번.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import assets  # noqa: E402
import config  # noqa: E402
import game_world  # noqa: E402
import gauge_orbs  # noqa: E402
import test_combat as tc  # noqa: E402

DT = 1 / 60


def setup(enemy_dx=160, value=40.0):
    gauge_orbs.reset()                                            # 앞 시험의 슈웅 소리 간격을 잊는다 (방을 옮긴 것과 같다)
    room, p = tc.make_world()
    p.gauge.value = value
    p.gauge.zone = p.gauge._zone_of(value)
    gauge_orbs.attach(p)
    e = tc.freeze(tc.add_enemy('slum', p.x + enemy_dx, room, p))
    e.hp = e.max_hp = 10 ** 6
    gauge_orbs.note_source(e)
    return room, p, e


def orbs():
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, gauge_orbs.GaugeOrb)]


def fly(p, frames, move=None):
    """구슬마다 [(t, x, y, 주인공과의 거리)]를 모은다. move(p)가 있으면 매 프레임 주인공을 옮긴다."""
    paths = {}
    t = 0.0
    for o in orbs():
        paths[o] = [(0.0, o.x, o.y, math.hypot(o.x - p.center[0], o.y - p.center[1]))]
    for _ in range(frames):
        if move:
            move(p)
        game_world.update(DT)
        t += DT
        for o in orbs():
            paths.setdefault(o, []).append((t, o.x, o.y, math.hypot(o.x - p.center[0], o.y - p.center[1])))
    return paths


def frames_for(sec):
    return int(math.ceil(sec / DT)) + 3


def test_flight_time_stays_short_and_inside_the_safety_age():
    assert 0.35 - 1e-9 <= config.ORB_FLIGHT_MIN <= config.ORB_FLIGHT_MAX <= 0.5 + 1e-9
    assert config.ORB_FLIGHT_MAX + 3 * DT < config.ORB_MAX_AGE             # 날아오는 중인 구슬을 나이로 먼저 넣지 않는다
    assert config.ORB_POP_TIME + config.ORB_HOVER_TIME < config.ORB_FLIGHT_MIN - 0.1   # 빨려 드는 구간이 0.1초보다 길다


def test_burst_splits_up_and_down_and_moves_away_first():
    _room, p, e = setup()
    p.gauge.add(8, 'kill')
    flying = orbs()
    assert len(flying) == 8
    paths = fly(p, frames_for(config.ORB_FLIGHT_MAX))
    ups = downs = 0
    pop = config.ORB_POP_TIME
    for o in flying:
        path = paths[o]
        early = [r for r in path if r[0] <= pop + 1e-9]
        sy = o.sy
        top = max(r[2] for r in early)
        low = min(r[2] for r in early)
        if top - sy >= 50:
            ups += 1
        if sy - low >= 18:
            downs += 1
        d0 = path[0][3]
        assert early[-1][3] >= d0 - 1e-6, (o.dir, d0, early[-1][3])      # 튀어 나가는 동안 주인공에게 다가오지 않는다
    assert ups >= 3 and downs >= 3, (ups, downs)
    assert not orbs()
    assert abs(p.gauge.value - 48.0) < 1e-6


def test_down_orbs_turn_above_the_floor():
    _room, p, _e = setup()
    p.gauge.add(8, 'kill')
    paths = fly(p, frames_for(config.ORB_FLIGHT_MAX))
    floor = tc.FLOOR_Y + config.ORB_FLOOR_GAP
    for path in paths.values():
        assert min(r[2] for r in path) >= floor - 1e-6, min(r[2] for r in path)


def test_orbs_speed_up_as_they_close_in():
    _room, p, _e = setup(enemy_dx=260)
    p.gauge.add(3, 'hit')
    paths = fly(p, frames_for(config.ORB_FLIGHT_MAX))
    for path in paths.values():
        steps = [(path[i][0], math.hypot(path[i][1] - path[i - 1][1], path[i][2] - path[i - 1][2])) for i in range(1, len(path))]
        hover_end = config.ORB_POP_TIME + config.ORB_HOVER_TIME
        slow = min(s for t, s in steps if config.ORB_POP_TIME * 0.6 <= t <= hover_end + DT)   # 멈칫
        fast = max(s for _t, s in steps)
        late = [s for t, s in steps if t >= path[-1][0] - 3 * DT]
        assert slow < 4.0, slow                                           # 거의 멈춘다 (한 프레임에 4px 미만)
        assert max(late) == fast and fast > 4 * max(1.0, slow), (fast, slow)   # 마지막이 가장 빠르다


def test_every_orb_lands_inside_the_flight_window():
    _room, p, _e = setup()
    p.gauge.add(8, 'kill')
    paths = fly(p, frames_for(config.ORB_FLIGHT_MAX))
    for path in paths.values():
        land = path[-1][0] + DT                                           # 기록된 마지막 프레임 다음 갱신에서 닿아 사라진다
        assert config.ORB_FLIGHT_MIN - DT - 1e-9 <= land <= config.ORB_FLIGHT_MAX + DT + 1e-9, land


def test_moving_player_still_gets_every_orb():
    _room, p, _e = setup()
    p.gauge.add(8, 'kill')

    def run_left(pl):
        pl.x -= 6.0
    fly(p, frames_for(config.ORB_FLIGHT_MAX), move=run_left)
    assert not orbs()
    assert abs(p.gauge.value - 48.0) < 1e-6


def test_ultimate_flood_keeps_the_exact_total():
    room, p, e = setup(value=20.0)
    e2 = tc.freeze(tc.add_enemy('slum', p.x - 200, room, p))
    total = 0.0
    for i in range(12):
        gauge_orbs.note_source(e if i % 2 else e2)
        p.gauge.add(3, 'hit')
        total += 3
        if i % 5 == 0:
            p.gauge.add(8, 'kill')
            total += 8
        game_world.update(DT)
    assert len(orbs()) <= config.ORB_SCREEN_MAX
    fly(p, frames_for(config.ORB_FLIGHT_MAX))
    assert not orbs() and p.gauge.pending_total == 0
    assert abs(p.gauge.value - (20.0 + total)) < 1e-6, (p.gauge.value, total)


def test_swoop_and_absorb_sound_once_per_bundle():
    played = []
    old = assets.play_new
    assets.play_new = lambda name, *a, **k: played.append(name)
    try:
        _room, p, _e = setup()
        p.gauge.add(8, 'kill')
        fly(p, frames_for(config.ORB_POP_TIME + config.ORB_HOVER_TIME) - 2)
        assert played.count('orb_swoop') == 1 and 'orb_absorb' not in played   # 빨려 들기 시작할 때 한 번
        fly(p, frames_for(config.ORB_FLIGHT_MAX))
        assert played.count('orb_swoop') == 1 and played.count('orb_absorb') == 1
    finally:
        assets.play_new = old


def test_swoop_is_in_the_v5_set():
    path = os.path.join(HERE, '..', 'assets', 'sfx_v5', 'orb_swoop.wav')
    assert os.path.exists(path)


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
    print(f'{len(tests)}개 통과')
