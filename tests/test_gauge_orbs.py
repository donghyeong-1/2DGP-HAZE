"""W-E 3 (2026-11-29 사용자): "적을 공격하면 바로 게이지가 상승하는데 공격시 상대로부터 동그란 빛나는 작은 구가 나와서
그걸 주인공에게 흡수되는 걸 추가하자. 1퍼당 1개로해서"
창 없이: python tests/test_gauge_orbs.py

- 구슬을 켜면(gauge_orbs.attach, 플레이 모드가 켠다) 타격·처치('hit'·'kill')로 오르는 게이지는 바로 오르지 않고,
  맞은 적에게서 1%당 구슬 하나가 나와 주인공에게 닿을 때 오른다. 1% 미만의 끝수는 마지막 구슬에 합친다.
- 한 번에 나오는 구슬은 ORB_BURST_MAX개, 화면 전체는 ORB_SCREEN_MAX개까지. 넘는 양은 마지막(또는 날아가는) 구슬에 합친다.
  어떤 경우에도 오르는 게이지의 합은 구슬이 없을 때와 같다.
- 구슬이 날아가는 시간은 ORB_FLIGHT_MIN~ORB_FLIGHT_MAX초.
- 안전: 0%가 되는 순간 날아오는 구슬이 있으면 먼저 흡수한다 (때렸는데 구슬이 오기 전에 페이드로 죽는 일이 없다).
  방을 옮기거나 구슬이 사라져도 ORB_MAX_AGE초 뒤에는 반드시 들어온다.
- 오버로드(100%)는 구슬이 닿아 한계를 넘는 순간에 난다.
- 피격·시간 경과·장치·저스트 대시처럼 때려서 얻는 것이 아닌 변화는 예전처럼 바로 바뀐다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import game_world  # noqa: E402
import gauge_orbs  # noqa: E402
import haze_gauge  # noqa: E402
import test_combat as tc  # noqa: E402

DT = 1 / 60


class Sink:
    """구슬을 띄우는 대신 받아 둔다 (순수 게이지 시험)."""
    def __init__(self, gauge):
        self.ids = []
        gauge.orb_spawner = lambda g, ids, reason: self.ids.extend(ids)


def gauge_at(value, cap=config.GAUGE_CAP):
    g = haze_gauge.HazeGauge(cap)
    g.value = float(value)
    g.zone = g._zone_of(g.value)
    return g


def absorb_all(g, sink):
    for i in list(sink.ids):
        g.absorb(i)
    sink.ids.clear()


# ----- 게이지 장부 -----
def test_without_orbs_hits_still_count_at_once():
    g = gauge_at(40)
    g.add(3, 'hit')
    assert g.value == 43


def test_hit_gain_waits_for_its_orbs_one_per_percent():
    g = gauge_at(40)
    s = Sink(g)
    g.add(3, 'hit')
    assert g.value == 40 and len(s.ids) == 3 and abs(g.pending_total - 3) < 1e-9
    g.absorb(s.ids[0])
    assert abs(g.value - 41) < 1e-9
    absorb_all(g, s)
    assert abs(g.value - 43) < 1e-9 and g.pending_total == 0


def test_fractions_ride_on_the_last_orb():
    g = gauge_at(40)
    s = Sink(g)
    g.add(2.5, 'kill')
    assert len(s.ids) == 2
    amounts = [g.pending[i][0] for i in s.ids]
    assert amounts == [1.0, 1.5]
    g.add(0.4, 'hit')                                             # 1% 미만도 구슬 하나
    assert len(s.ids) == 3
    absorb_all(g, s)
    assert abs(g.value - 42.9) < 1e-9


def test_burst_and_screen_caps_keep_the_total():
    g = gauge_at(10, cap=1000)
    s = Sink(g)
    g.add(25, 'kill')
    assert len(s.ids) == config.ORB_BURST_MAX
    total = 25
    for _ in range(40):                                           # 광역 연타: 화면 상한을 넘긴다
        g.add(3, 'hit')
        total += 3
        assert len(g.pending) <= config.ORB_SCREEN_MAX
    assert abs(g.pending_total - total) < 1e-6
    absorb_all(g, s)
    assert abs(g.value - (10 + total)) < 1e-6


def test_other_reasons_change_at_once():
    g = gauge_at(40)
    s = Sink(g)
    for amount, reason in ((-5, 'damaged'), (2, 'just'), (4, 'steam'), (-1, 'decay'), (1, 'field')):
        g.add(amount, reason)
    assert g.value == 41 and not s.ids


def test_orbs_in_flight_save_the_player_from_fade_death():
    g = gauge_at(1.0)
    s = Sink(g)
    g.add(3, 'hit')
    g.add(-1.5, 'decay')                                          # 구슬이 오기 전에 0 아래로 내려가려 한다
    assert g.zone != haze_gauge.DEAD and abs(g.value - 2.5) < 1e-9
    assert g.pending_total == 0
    for i in s.ids:
        assert g.absorb(i) is None                                # 이미 들어온 구슬은 두 번 들어오지 않는다
    assert abs(g.value - 2.5) < 1e-9


def test_no_orbs_no_rescue_still_dies():
    g = gauge_at(1.0)
    Sink(g)
    g.add(-2, 'damaged')
    assert g.zone == haze_gauge.DEAD


def test_overload_happens_when_the_orbs_arrive():
    g = gauge_at(config.GAUGE_CAP - 2)
    s = Sink(g)
    events = []
    g.listeners.append(lambda name, _g: events.append(name))
    g.add(3, 'hit')
    assert 'overload' not in events
    absorb_all(g, s)
    assert 'overload' in events


def test_lost_orbs_arrive_by_age():
    g = gauge_at(40)
    Sink(g)
    g.add(3, 'hit')
    g.tick(config.ORB_MAX_AGE + 0.05)                             # 구슬이 사라졌다 (방을 옮김 등): 시간이 지나면 들어온다
    assert abs(g.value - 43) < 1e-9 and g.pending_total == 0


def test_spending_gauge_pulls_in_orbs_first():
    """방금 때려 번 만큼을 바로 쓸 수 있다. 건틀릿 충전(drain)은 날아오는 몫까지 태우고(값만으로 모자란 몫은 구슬에서 당겨 온다:
    값은 floor 아래로 가지 않는다, F2 1-10), E 강화는 쓰는 순간 날아오는 구슬을 먼저 합친다."""
    g = gauge_at(config.GAUNTLET_FLOOR + 1)
    Sink(g)
    g.add(6, 'hit')
    total = g.value + g.pending_total
    g.drain(5)                                                    # 구슬이 없었다면 1만 태울 수 있다
    assert abs((total - (g.value + g.pending_total)) - 5) < 1e-9  # 날아오는 몫까지 쳐서 5를 태웠다
    assert g.value >= config.GAUNTLET_FLOOR - 1e-9                # 값 자체는 floor 아래로 가지 않는다
    g.flush()
    assert abs(g.value - (config.GAUNTLET_FLOOR + 2)) < 1e-9
    g = gauge_at(g.enhance_min - 2)
    Sink(g)
    g.add(3, 'kill')
    assert g.can_enhance()                                        # 날아오는 양까지 쳐서 E를 쓸 수 있다
    assert g.use_enhance() and g.pending_total == 0


def test_flush_applies_everything():
    g = gauge_at(40)
    Sink(g)
    g.add(3, 'hit')
    g.add(8, 'kill')
    g.flush()
    assert abs(g.value - 51) < 1e-9 and g.pending_total == 0


# ----- 실제 구슬 -----
def hit_once(orbs):
    room, p = tc.make_world()
    p.gauge.value = 40.0
    p.gauge.zone = p.gauge._zone_of(40.0)
    if orbs:
        gauge_orbs.attach(p)
    e = tc.freeze(tc.add_enemy('slum', p.x + 80, room, p))
    e.hp = e.max_hp = 10000
    p.request_attack()
    return room, p, e


def orbs_in_world():
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, gauge_orbs.GaugeOrb)]


def test_a_real_hit_sends_orbs_from_the_enemy_and_adds_the_same_amount():
    _room, p0, e0 = hit_once(False)
    assert e0.hp < e0.max_hp
    want = p0.gauge.value - 40.0
    assert want > 0
    _room, p, e = hit_once(True)
    assert p.gauge.value == 40.0                                  # 맞힌 순간에는 아직 그대로
    flying = orbs_in_world()
    assert len(flying) == max(1, int(want + 1e-6))
    ex, ey = e.center
    for o in flying:                                              # 맞은 적 자리에서 나온다
        assert abs(o.sx - ex) < 60 and abs(o.sy - ey) < 80
        assert config.ORB_FLIGHT_MIN - 1e-9 <= o.flight <= config.ORB_FLIGHT_MAX + 1e-9
    for _ in range(int(config.ORB_FLIGHT_MAX * 60) + 3):
        game_world.update(DT)
    assert not orbs_in_world()
    assert abs((p.gauge.value - 40.0) - want) < 1e-6, (p.gauge.value, want)


def test_kill_absorb_burst_drops_its_fake_gauge_sparks_when_orbs_are_on():
    import effects
    room, p = tc.make_world()
    gauge_orbs.attach(p)
    e = tc.add_enemy('rat', p.x + 80, room, p)
    e.take_damage(10 ** 6)
    sparks = [o for o in game_world.world[game_world.LAYER_EFFECT]
              if isinstance(o, effects.AbsorbOrb) and o.kind == 'gauge']
    assert not sparks                                             # 흰 게이지 입자(보이기만 하던 것)는 진짜 구슬이 대신한다


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
    print(f'{len(tests)}개 통과')
