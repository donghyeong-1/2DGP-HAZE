"""F2 (2026-11-29) 코드 검토 반영: docs/project/code_review_1129.md의 1-2, 1-5, 1-7, 1-9, 1-10, 1-12, 2-2.
창 없이: python tests/test_review_1129_f2.py

- 1-2 E 강화는 날아오는 구슬 양을 합친 뒤 비용을 빼고 한 번에 판정한다 (게이지를 태워 오버로드를 피한다).
  그래도 한계를 넘어 오버로드가 나거나 0이 되면 강화하지 않는다.
- 1-5 사라진 피해 숫자를 다시 쓰지 않는다 (합쳐 오르는 숫자가 세계에 없으면 새로 띄운다). drama.reset이 합치기 장부를 비운다.
- 1-7 방 보상 대기·길 잃은 적 구출·도전방 시간은 받은 dt로 흐른다 (화면 주사율과 상관없이 같은 초).
  play_mode는 슬로 모션이 걸린 게임 시간(world dt)을 넘긴다: 보상은 느려진 죽는 연출이 끝난 뒤가 기준이다.
- 1-9 보상 대기는 모든 무기의 공격 동작(punch_left·사슬 휘두르기·내려찍기)과 드론 잔해·건틀릿 벽 붕괴도 기다린다.
- 1-10 건틀릿식 감소(drain)는 날아오는 구슬 몫까지 태우되 값은 floor 아래로 가지 않는다 (모자란 만큼 구슬에서 당겨 온다).
- 1-12 연습장에서도 사라진 구슬의 양이 들어온다 / 방을 옮기면 구슬이 나오는 적(gauge_orbs._source)을 잊는다 /
  망령 구출 높이는 WRAITH_RISE / 도탄 사슬이 겹친 적에게 0으로 나누지 않는다.
- 2-2 효과음 듣기: listen_order는 소리마다 한 번만 파일을 읽는다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import haze_gauge  # noqa: E402
import test_clear_reward_timing as crt  # noqa: E402
import test_stage as ts  # noqa: E402

DT = 1 / 60


class Sink:
    def __init__(self, gauge):
        self.ids = []
        gauge.orb_spawner = lambda g, ids, reason: self.ids.extend(ids)


def gauge_at(value):
    g = haze_gauge.HazeGauge()
    g.value = float(value)
    g.zone = g._zone_of(g.value)
    return g


# ----- 1-2 E 강화 -----
def test_enhance_burns_incoming_orbs_instead_of_overloading():
    g = gauge_at(96)
    Sink(g)
    events = []
    g.listeners.append(lambda name, _g: events.append(name))
    g.add(6, 'hit')                                                    # 구슬 6%가 날아오는 중 (합치면 102%)
    assert g.use_enhance()
    assert 'overload' not in events, events                            # 오버로드를 피하려고 누른 E가 오버로드를 터뜨리지 않는다
    assert abs(g.value - (96 + 6 - g.cost)) < 1e-9 and g.pending_total == 0
    assert g.stun_timer == 0 and g.enhance_level == 1


def test_enhance_that_still_overloads_gives_no_level():
    g = gauge_at(99)
    Sink(g)
    events = []
    g.listeners.append(lambda name, _g: events.append(name))
    g.add(40, 'hit')                                                   # 비용을 내도 한계를 넘는다
    assert not g.use_enhance()
    assert 'overload' in events and g.enhance_level == 0 and not g.enhanced
    assert g.value == float(config.OVERLOAD_RESET)                     # 비용을 또 빼지 않는다 (30%에서 -25%로 페이드가 되지 않게)


# ----- 1-10 drain -----
def test_drain_never_goes_below_floor_while_orbs_fly():
    g = gauge_at(10)
    Sink(g)
    g.add(15, 'hit')
    total = g.value + g.pending_total
    g.drain(8, floor=5)
    assert g.value >= 5 - 1e-9, g.value                                # 값 자체가 floor 아래로 가지 않는다
    assert abs((g.value + g.pending_total) - (total - 8)) < 1e-9      # 태운 양은 그대로 8


# ----- 1-5 피해 숫자 -----
class Target:
    def __init__(self):
        self.x, self.y, self.hb_h = 500.0, 300.0, 80


def numbers():
    import drama
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, drama.DamageNumber)]


def test_merged_number_is_not_reused_after_it_left_the_world():
    import drama
    game_world.clear()
    drama.reset()
    t = Target()
    drama.style.clear()
    drama.style['merge'] = True
    try:
        drama.damage_number(t, 50, None)
        assert len(numbers()) == 1
        game_world.clear()                                             # 방 전환·연습장 되돌리기
        drama.damage_number(t, 50, None)
        assert len(numbers()) == 1, '합쳐 오르는 숫자가 세계 밖의 것에 더해져 사라졌다'
    finally:
        drama.style.clear()
    drama.reset()
    assert not drama._merged
    game_world.clear()


# ----- 1-7 dt -----
def _seconds_to_reward(dt):
    stage, p, got = crt.reward_room()
    crt.kill_all()
    stage.update(dt)
    t = 0.0
    while not got and t < 10:
        game_world.update(dt)
        stage.update(dt)
        t += dt
    assert got
    return t


def test_reward_wait_is_in_seconds_not_frames():
    at60 = _seconds_to_reward(1 / 60)
    at120 = _seconds_to_reward(1 / 120)
    at30 = _seconds_to_reward(1 / 30)
    assert abs(at120 - at60) < 0.05 and abs(at30 - at60) < 0.07, (at30, at60, at120)


def test_lost_enemy_rescue_is_in_seconds():
    st, p = ts.make_stage(3, 'stage2')
    for c in sorted(st.layout):
        if st.type_of(c) == 'combat':
            st.enter_room(c, 'L')
            break
    foes = [e for e in game_world.world[game_world.LAYER_ENEMY] if e.alive and e.kind != 'eye']
    e = foes[0]
    e.x, e.y, e.vx, e.vy = -900.0, -900.0, 0.0, 0.0
    dt = 1 / 30
    for _ in range(int((config.LOST_RESCUE_TIME + 0.3) / dt)):
        st.update(dt)
    assert e.x >= 0, '30fps에서 구출이 두 배 늦다'


def test_play_mode_passes_slowed_game_time_to_the_stage():
    import game_framework
    import play_mode
    stage, p, got = crt.reward_room()
    seen = []
    real_update = stage.update

    def spy(dt=1 / 60):
        seen.append(dt)
        return real_update(dt)
    stage.update = spy
    play_mode.stage, play_mode.player, play_mode.room = stage, p, stage.room
    game_framework.frame_time = 1 / 120
    effects.request_slow_motion(1.0, 0.3)
    try:
        play_mode.update()
    finally:
        effects.slow_left, effects.slow_scale = 0.0, 1.0
    assert seen and abs(seen[0] - 0.3 / 120) < 1e-9, seen             # 느려진 연출과 같은 시계로 기다린다


# ----- 1-9 보상 대기 -----
def _cleared_waiting():
    stage, p, got = crt.reward_room()
    crt.kill_all()
    stage.update()
    for o in list(game_world.world[game_world.LAYER_EFFECT]):           # 죽는 연출은 치우고 시험할 것만 남긴다
        game_world.remove_object(o)
    effects.slow_left, effects.slow_scale = 0.0, 1.0
    p.swing_left = p.punch_left = p.ult_pose_left = 0.0
    p.charge_dive = None
    assert not stage._reward_held()
    return stage, p, got


def test_reward_waits_for_punch_motion_of_other_weapons():
    stage, p, got = _cleared_waiting()
    for _ in range(int((config.REWARD_MAX_WAIT - 0.4) * 60)):
        p.punch_left = 0.3                                             # 쌍권총·건틀릿·사슬의 공격 자세
        stage.update()
    assert got == []


def test_reward_waits_for_plunge_chain_swing_wreck_and_wall_break():
    import enemy_kinds
    import weapon
    stage, p, got = _cleared_waiting()
    p.charge_dive = dict(t=0.0, weapon=p.weapon)
    assert stage._reward_held()
    p.charge_dive = None

    class Swing(weapon.ChainSwing):
        def __init__(self):
            pass

        def update(self, dt):
            pass

    class Wall(weapon.WallBreak):
        def __init__(self):
            pass

        def update(self, dt):
            pass
    for obj in (Swing(), Wall(), enemy_kinds.FallingWreck(600.0, 900.0, 1, 0.0, stage.room)):
        game_world.add_object(obj, game_world.LAYER_EFFECT)
        assert stage._reward_held(), type(obj).__name__
        game_world.remove_object(obj)
        assert not stage._reward_held()


# ----- 1-12 -----
def test_practice_still_ages_lost_orbs():
    import game_framework
    import play_mode
    import stage as stage_mod
    st, p = ts.make_stage()
    st = stage_mod.jump_to(st, 'practice')
    assert st.name == 'practice'
    Sink(p.gauge)
    p.gauge.value = 40.0
    p.gauge.zone = p.gauge._zone_of(40.0)
    p.gauge.add(3, 'hit')                                              # 구슬이 세계에 없다 (사라진 구슬)
    play_mode.stage, play_mode.player, play_mode.room = st, p, st.room
    game_framework.frame_time = DT
    for _ in range(int((config.ORB_MAX_AGE + 0.2) * 60)):
        play_mode.update()
    assert p.gauge.pending_total == 0 and abs(p.gauge.value - 43) < 1e-6, (p.gauge.value, p.gauge.pending_total)


def test_room_change_forgets_orb_source():
    import gauge_orbs
    st, p = ts.make_stage()
    gauge_orbs.note_source(object())
    other = next(c for c in st.layout if c != st.coord)
    st.enter_room(other)
    assert gauge_orbs._source is None


def test_wraith_rescue_uses_wraith_rise():
    import enemy_kinds
    st, p = ts.make_stage(3, 'stage2')
    for c in sorted(st.layout):
        if st.type_of(c) == 'combat':
            st.enter_room(c, 'L')
            break
    w = enemy_kinds.make('wraith', 600, 200, st.room, p)
    game_world.add_object(w, game_world.LAYER_ENEMY)
    w.x, w.y = -900.0, -900.0
    rises = []
    real = enemy_kinds.headroom
    enemy_kinds.headroom = lambda kind, x, y, room, rise: rises.append((kind, rise)) or real(kind, x, y, room, rise)
    try:
        for _ in range(int((config.LOST_RESCUE_TIME + 0.3) * 60)):
            st.update()
    finally:
        enemy_kinds.headroom = real
    assert ('wraith', enemy_kinds.WRAITH_RISE) in rises, rises


def test_ricochet_chain_to_overlapping_enemy_does_not_divide_by_zero():
    import mutations
    import test_combat as tc
    import weapon
    room, p = tc.make_world()

    class Foe:
        alive = True

        def __init__(self, x, y):
            self.center = (x, y)
    a, b = Foe(500.0, 300.0), Foe(500.0, 300.0)                         # 같은 자리에 겹친 두 적
    game_world.add_object(a, game_world.LAYER_ENEMY)
    game_world.add_object(b, game_world.LAYER_ENEMY)

    class W:
        owner = p
    bullet = weapon.Bullet(W(), 400.0, 300.0, 1.0, 0.0, 10, 0, None, 1)
    bullet.chains = mutations.RIC_CHAIN[0]
    assert bullet._chain_to_next(a)
    assert abs(bullet.dx ** 2 + bullet.dy ** 2 - 1) < 1e-9
    game_world.clear()


# ----- 2-2 효과음 듣기 -----
def test_listen_order_reads_files_once_per_sound():
    import builtins
    import sfx_mode
    reads = []
    real_open = builtins.open

    def counting_open(path, *a, **k):
        reads.append(path)
        return real_open(path, *a, **k)
    old_set = config.SFX_SET
    sfx_mode.open = counting_open
    try:
        config.SFX_SET = 'v4'
        first = sfx_mode.listen_order('impact_pipe')
        n = len(reads)
        assert n > 0
        for _ in range(5):
            assert sfx_mode.listen_order('impact_pipe') == first
        assert len(reads) == n, '같은 소리의 파일을 매번 다시 읽는다'
    finally:
        del sfx_mode.open
        config.SFX_SET = old_set


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
    print(f'{len(tests)}개 통과')
