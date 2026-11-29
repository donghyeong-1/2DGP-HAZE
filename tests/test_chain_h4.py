"""사슬 H4 (2026-11-29 사용자 요청). 창 없이: python tests/test_chain_h4.py

사용자의 말 (그대로):
> 사슬 차징 공격을 양옆으로 사슬을 펼쳐서 주변으로 끌어오고 속박 후 맞은 적이 있다면 평타3타 회전베기를 바로 공격하는 걸로하자.

- 지상 차징 기본값 = 'spread'(ChainSpread): 왼쪽·오른쪽 동시에 사슬 두 줄이 펼쳐진다(H7부터 공중 길 = test_chain_h7. 벽·턱에서 멈춘다,
  땅 속·바닥선 아래로 가지 않는다).
- 걸린 적(땅 위)을 주인공 쪽으로 끌어오고(보스·끌 수 없는 적은 피해만), 끌려온 적을 잠깐 속박한다(묶는 고리 + 경직).
- 걸린 적이 하나라도 있으면 곧바로 평타 3타 회오리(ChainSwing step 3 + 조임)가 이어진다. 아무도 안 걸리면 회오리 없이 끝.
- 한 적이 받는 피해 합은 예전 차징(CHARGE_CHAIN mult x2.0)을 크게 넘지 않는다. serpent·harpoon·cross는 STYLE로 남는다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import test_combat as tc  # noqa: E402
import test_charge_attack as ca  # noqa: E402
from test_chain_swing import lost  # noqa: E402

PX = 700.0                     # test_01: 왼쪽 벽 60, 오른쪽 턱 1380 -> 양쪽으로 560을 펼칠 땅이 있다


def _world(px=PX, gauge=35):
    room, p = tc.make_world(player_x=px)
    p.give_weapon('chain')
    tc.set_gauge(p, gauge)
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    return room, p


def _fire(p):
    """누른 채 가득 차 차징이 나간 첫 프레임까지."""
    p.attack_held = True
    ca._run(ca.frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 2)
    p.attack_held = False
    assert p.weapon.last_kind == 'charge'
    return p.weapon.last_charge


def _watch(p, frames, gauge=35.0):
    """frames 동안 돌리며 본 것: 회오리(3타 ChainSwing)가 생겼는가, 그 첫 프레임."""
    import weapon
    seen = None
    for i in range(frames):
        ca._run(1)
        p.gauge.value = gauge                                             # 맞혀서 구간이 오르지 않게 (배율만 본다)
        sw = p.weapon.swing
        if seen is None and isinstance(sw, weapon.ChainSwing) and sw.step == 3:
            seen = i
    return seen


def test_spread_is_the_default_ground_charge():
    import weapon
    assert config.CHARGE_CHAIN_STYLE == 'spread'
    room, p = _world()
    s = _fire(p)
    assert isinstance(s, weapon.ChainSpread), type(s)
    assert s in game_world.world[game_world.LAYER_EFFECT]


def test_spread_opens_both_ways_at_once():
    room, p = _world()
    s = _fire(p)
    ca._run(6)
    left, right = s.arms
    assert left.side == -1 and right.side == 1
    assert left.head > 60 and right.head > 60                             # 두 줄이 같이 나간다
    assert abs(left.head - right.head) < 20
    ca._run(30)
    assert max(a.head_max for a in s.arms) >= 520 * 0.95                 # 사슬 중장거리 (serpent 560 근처)


def test_caught_enemies_on_both_sides_are_pulled_in_and_bound():
    room, p = _world()
    a, b = ca._enemy(room, p, -380), ca._enemy(room, p, 420)
    d0 = (abs(a.x - p.x), abs(b.x - p.x))
    s = _fire(p)
    bound_seen = False
    for _ in range(80):
        ca._run(1)
        if s.stage == 'bind':
            bound_seen = True
            assert a in s.caught and b in s.caught
            assert a.state == 'HIT' and b.state == 'HIT'                   # 속박 = 짧은 경직
            break
    assert bound_seen, s.stage
    assert abs(a.x - p.x) < d0[0] - 200 and abs(b.x - p.x) < d0[1] - 200  # 주인공 쪽으로 끌려왔다
    assert abs(a.x - p.x) < 140 and abs(b.x - p.x) < 140                  # 회오리(반지름 180~) 안까지
    assert a.x < p.x < b.x                                                 # 원래 쪽에 그대로 (건너편으로 넘어가지 않는다)


def test_whirl_follows_when_something_was_caught():
    room, p = _world()
    e = ca._enemy(room, p, 300)
    _fire(p)
    at = _watch(p, 120)
    assert at is not None, '걸린 적이 있는데 3타 회오리가 이어지지 않았다'
    assert p.weapon.last_snap is not None                                 # 회오리 끝의 조임까지 (평타 3타와 같은 마무리)
    assert e in p.weapon.last_snap.hooked or not e.alive


def test_only_one_side_caught_still_whirls():
    room, p = _world()
    ca._enemy(room, p, -260)
    _fire(p)
    assert _watch(p, 120) is not None


def test_nothing_caught_means_no_whirl():
    room, p = _world()
    s = _fire(p)
    assert _watch(p, 120) is None
    assert s.over and p.weapon.hook is None and p.weapon.swing is None    # 그냥 거두고 끝 (헛방)
    assert p.weapon.ready


def test_far_enemy_out_of_reach_is_not_caught_and_flyers_are_missed():
    room, p = _world()
    far = ca._enemy(room, p, -640)                                        # 사거리(560) 밖
    high = ca._enemy(room, p, 300)
    sky = p.y + 260                                                       # 땅에서 높이 뜬 적 (떨어지지 않게 매 프레임 붙잡아 둔다)
    high.y = sky
    p.attack_held = True
    seen = False
    for _ in range(ca.frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 122):
        high.y, high.vy = sky, 0.0
        ca._run(1)
        if p.weapon.last_kind == 'charge':
            p.attack_held = False
        sw = p.weapon.swing
        seen = seen or (sw is not None and sw.step == 3)
    assert p.weapon.last_kind == 'charge' and not seen
    assert lost(far) == 0 and lost(high) == 0


def test_bosses_take_damage_but_are_not_pulled():
    room, p = _world()
    boss = ca._enemy(room, p, 380)
    boss.pullable = False
    x0 = boss.x
    _fire(p)
    _watch(p, 120)
    assert lost(boss) > 0
    assert abs(boss.x - x0) < 1.0


def test_damage_total_stays_near_the_old_charge():
    room, p = _world()
    foes = [ca._enemy(room, p, d) for d in (-420, -160, 200, 460)]
    cap = p.weapon._damage(config.CHARGE_CHAIN['mult'])
    _fire(p)
    _watch(p, 150)
    for e in foes:
        assert 0 < lost(e) <= cap * 1.05 + 0.5, (lost(e), cap)
    boss_room, q = _world()
    boss = ca._enemy(boss_room, q, 300)
    boss.pullable = False
    _fire(q)
    _watch(q, 150)
    assert 0 < lost(boss) <= cap * 1.05 + 0.5, (lost(boss), cap)


def test_spread_never_goes_into_the_ground_and_stops_at_walls():
    """test_01: 오른쪽 1380에 턱(높이 두 칸), 왼쪽 60에 벽. 턱 가까이에서 펼치면 오른쪽 줄은 턱 앞에서 멈춘다."""
    room, p = _world(px=1200.0)
    s = _fire(p)
    floor = s.arms[0].floor
    for _ in range(60):
        ca._run(1)
        for arm in s.arms:
            for (x, y) in arm.points()[1:]:
                assert y >= floor + 6, (arm.side, x, y, floor)                # 바닥선 아래로 그리지 않는다
                assert room.tile_at_world(x, y) != '#', (arm.side, x, y)      # 땅·턱 속에 점이 없다
        if s.stage != 'spread':
            break
    right = s.arms[1]
    assert right.x0 + right.head <= 1380 + 1, right.head                  # 턱 앞에서 멈춤
    assert s.arms[0].head > 400                                           # 왼쪽은 평지라 끝까지


def test_old_styles_still_selectable():
    import weapon
    for style, cls in (('serpent', weapon.ChainSerpent), ('cross', weapon.ChainCross), ('harpoon', weapon.ChainHook)):
        old = config.CHARGE_CHAIN_STYLE
        config.CHARGE_CHAIN_STYLE = style
        try:
            room, p = _world()
            s = _fire(p)
            assert isinstance(s, cls), (style, type(s))
        finally:
            config.CHARGE_CHAIN_STYLE = old


def test_whirl_is_the_same_third_hit_motion():
    """회오리는 평타 3타와 같은 경로·시간·반지름 (콤보 상태와 무관)."""
    room, p = _world()
    ca._enemy(room, p, 250)
    p.weapon.combo = 1                                                    # 콤보 중간이어도
    _fire(p)
    import weapon
    sw = None
    for _ in range(120):
        ca._run(1)
        if isinstance(p.weapon.swing, weapon.ChainSwing):
            sw = p.weapon.swing
            break
    assert sw is not None and sw.step == 3
    start, end = config.CHAIN_SWING_PATH[2]
    assert (sw.start, sw.end) == (start, end)
    m = p.weapon.reach_mult()
    assert abs(sw.reach0 - config.CHAIN_SPIN_REACH[0] * m) < 1e-6 and abs(sw.reach1 - config.CHAIN_SPIN_REACH[1] * m) < 1e-6
    assert sw.then is not None                                            # 끝에 조임


def test_spread_sounds_in_order():
    import assets
    names = []
    old = config.SFX_SET, assets.play_sound
    config.SFX_SET = 'v5'
    assets.play_sound = names.append
    try:
        room, p = _world()
        ca._enemy(room, p, 300)
        _fire(p)
        _watch(p, 150)
    finally:
        config.SFX_SET, assets.play_sound = old
    order = ['chain_spread', 'chain_bite', 'chain_reel_in', 'chain_cinch', 'chain_swing_3']
    idx = [names.index(n) for n in order]
    assert idx == sorted(idx), names                                      # 펼침 -> 걸림 -> 끌어옴 -> 속박 -> 회오리
    assert names.count('chain_cinch') >= 2, names                         # 속박 + 회오리 끝 조임


if __name__ == '__main__':
    import inspect
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and inspect.isfunction(fn):
            try:
                fn()
                print('ok  ', name)
            except Exception as ex:                                       # noqa: BLE001
                fails += 1
                print('FAIL', name, type(ex).__name__, ex)
    print('fail', fails)
    sys.exit(1 if fails else 0)
