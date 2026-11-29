"""사슬 X2 다시 (2026-11-29 사용자 두 번째 요청). 창 없이: python tests/test_chain_x2.py

사용자의 말: "사슬 무기 휘둘러서 공격하며 3타 공격도 만들고 다 하라고 했는데 그대로임. 메이플스토리 카데나 참고를 안한 것이
분명함." / "궁극기 4무기 모두 메이플스토리 모든 캐릭터의 하이퍼스킬, 5차스킬을 참고하여 제작" (조사: docs/reference/X2_chain.md)

평타 3연타 (카데나 기본기 '앞으로 채찍질 -> 내려찍기'와 4차 '사슬 소용돌이로 끌어들여 부수기'의 동작 문법):
- 1타 앞 채찍: 조준선 위에서 앞 아래로 짧고 빠르게.
- 2타 내려찍기: 머리 뒤에서 넘겨 앞 아래로 크게(200도 넘게) 내려찍는다. 맞은 적은 밀려난다.
- 3타 회오리: 던지지 않는다. 몸 둘레를 한 바퀴 반 돌리며(반지름이 점점 커진다) 닿은 적을 감고(안쪽으로 조금 끌림),
  다 돌면 감은 적을 한 번에 조여 친다. 예전 사슬 규칙(모으기 증강의 끌어오기·구간별 끌 수·위험 기절과 충돌·꿰뚫기·
  가속 고리·반사 사슬·묶기)은 이 조임이 이어받는다.
궁극기: 양손 해방(블러) -> 원형 난사 + 공간을 가로지르는 큰 사슬 -> 회오리로 끌어당김 -> 조임. 피해 숫자는 적마다 하나로 합친다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import game_world  # noqa: E402
import test_combat as tc  # noqa: E402
from test_chain_swing import setup, swing_once, lost  # noqa: E402


def third(p, limit=150):
    """1·2타를 건너뛰고 바로 3타 회오리를 내고 끝까지 돌린다. 나간 회오리를 돌려준다."""
    p.weapon.combo = 2
    assert p.request_attack()
    sw = p.weapon.swing
    assert sw is not None and sw.step == 3
    for _ in range(limit):
        tc.step(1)
        if p.weapon.ready:
            break
    return sw


# ----- 1타·2타 -----
def test_second_swing_is_a_different_forward_lash():
    # Y2 (2026-11-29 사용자 "크게 원으로 휘두르는 것이 아니라 앞으로 채찍처럼"): X2의 '머리 뒤에서 넘겨 내려찍기'를 대체.
    # 자세한 시험은 tests/test_chain_y2.py
    room, p, _ = setup([])
    s1, s2 = swing_once(p), swing_once(p)
    assert s1.kind == s2.kind == 'lash'
    assert s1.start > 0 > s2.start                                       # 1타 위 -> 앞, 2타 아래 -> 앞


def test_second_swing_pushes_enemies_back():
    room, p, (e,) = setup([200])
    swing_once(p)
    x1 = e.x
    swing_once(p)
    assert lost(e) > 0 and e.x > x1 + 10                                 # 2타에 맞으면 밀려난다


# ----- 3타 회오리 -----
def test_finisher_is_a_spin_not_a_throw():
    import weapon
    room, p, (front, behind) = setup([220, -200])
    swing_once(p)
    swing_once(p)
    assert p.request_attack()
    s3 = p.weapon.swing
    assert s3.step == 3 and abs(s3.sweep) >= 500                         # 한 바퀴 반
    thrown = False
    for _ in range(150):
        tc.step(1)
        h = p.weapon.hook
        if h is not None and type(h) is weapon.ChainHook:
            thrown = True
        if p.weapon.ready:
            break
    assert not thrown                                                    # 갈고리를 던지지 않는다
    assert lost(front) > 0 and lost(behind) > 0                          # 앞뒤 모두 감겨 맞는다
    assert front in s3.wrapped and behind in s3.wrapped


def test_spin_radius_grows_and_reaches_mid_range():
    room, p, _ = setup([])
    p.weapon.combo = 2
    p.request_attack()
    s3 = p.weapon.swing
    r0 = s3.radius(0.0)
    r1 = s3.radius(1.0)
    assert r1 > r0 + 60 and r1 >= 2 * config.PIPE_REACH                  # 중장거리: 철파이프의 두 배 넘게


def test_spin_snaps_every_wrapped_enemy_at_the_end():
    room, p, foes = setup([180, 260, -220])
    sw = third(p)
    snap = config.CHAIN_DAMAGE * config.CHAIN_SNAP_MULT * config.CHAIN_LASH_MULT   # 끌어오지 않으면 조임이 세다
    for e in foes:
        assert abs(lost(e) - (sw.damage + snap)) < 0.01, (lost(e), sw.damage, snap)


def test_spin_tugs_wrapped_enemies_inward_but_does_not_pull_them_in_without_a_gather_card():
    room, p, (e,) = setup([280])
    x0 = e.x
    third(p)
    assert e.x < x0 - 10                                                 # 감겨서 안쪽으로 조금 끌렸다
    assert e.x - p.x > 160                                               # 주인공 앞까지는 아니다 (v8: 끌어오기는 모으기 갈래부터)


def test_gather_card_makes_the_snap_drag_them_to_my_front():
    room, p, (a, b) = setup([200, -240], cards=('gather_stun',), player_x=800.0)
    tc.set_gauge(p, 65)                                                  # 각성: 2마리
    third(p)
    for _ in range(40):
        tc.step(1)
    assert a.x > p.x and b.x > p.x                                       # 조준 쪽(앞)으로 모두 끌려온다
    assert abs(a.x - p.x) < 180 and abs(b.x - p.x) < 220


def test_per_hit_damage_never_beats_the_old_chain_shot():
    old = config.CHAIN_DAMAGE * config.CHAIN_LASH_MULT
    assert config.CHAIN_DAMAGE * config.CHAIN_SPIN_MULT <= old + 1e-9
    assert config.CHAIN_DAMAGE * config.CHAIN_SNAP_MULT * config.CHAIN_LASH_MULT <= old + 1e-9


def test_reflect_chain_hops_from_the_snap_to_one_more_enemy():
    room, p, (near, out) = setup([200, 560], cards=('pierce_evo',))
    third(p)
    assert lost(near) > 0 and lost(out) > 0                              # 회오리 밖의 적에게 사슬이 튕겨 간다


# ----- 대시 쓸어 당기기: 끌려오는 동안 보인다 -----
def test_dash_sweep_leaves_drag_trails_while_pulling():
    import weapon
    room, p, (a, b) = setup([90, 220])
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    p.request_dash()
    tc.step(2)
    p.request_attack()
    seen = 0
    for _ in range(90):
        tc.step(1)
        seen = max(seen, len([o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, weapon.ChainTrail)]))
        if p.weapon.hook is None and p.weapon.ready:
            break
    assert seen >= 2                                                     # 끌려오는 적 뒤에 궤적이 남는다


# ----- 궁극기 -----
def test_ultimate_stages_release_volley_vortex_bind():
    import test_ultimate as tu
    room, p, (a, b, far), u = tu.cast('chain', [430, -430, 1300])
    stages = []
    radii = []

    def each():
        if not stages or stages[-1] != u.stage:
            stages.append(u.stage)
        if u.stage == 'vortex':
            radii.append(u.vortex_radius())
    tu.run_out_ultimate(each=each)
    assert stages[:5] == ['release', 'volley', 'vortex', 'gather', 'bind'], stages
    assert radii and radii[0] > radii[-1] + 150                          # 회오리 고리가 조여 든다
    assert u.release_blur and u.cross_chains >= 2                        # 첫 방출 블러, 공간을 가로지르는 큰 사슬
    assert abs(a.x - p.x) < 200 and abs(b.x - p.x) < 200
    assert abs(lost(a) - tu.budget(p)) < 1e-3 and far.hp == far.max_hp


def test_ultimate_shows_one_merged_damage_number_per_enemy():
    import drama
    import test_ultimate as tu
    room, p, (a,), u = tu.cast('chain', [300])
    tu.run_out_ultimate()
    nums = [o for o in game_world.world[game_world.LAYER_EFFECT]
            if isinstance(o, drama.DamageNumber) and o.size != 'tiny']
    assert len(nums) == 1, [n.text for n in nums]                        # 세로로 쌓이지 않고 하나
    assert abs(int(nums[0].text) - round(tu.budget(p))) <= 1


def test_ultimate_name_floats_clear_of_the_volley():
    import effects
    import test_ultimate as tu
    room, p, (a,), u = tu.cast('chain', [300])
    names = [o for o in game_world.world[game_world.LAYER_EFFECT]
             if type(o).__name__ == 'FloatText' and getattr(o, 'text', '') == u.name]
    assert names and names[0].y0 > p.y + config.PLAYER_HB_H + 200        # 이펙트(주인공 둘레)와 겹치지 않게 높이
    assert effects is not None


# ----- G1 (2026-11-29 사용자 "사슬들을 펼칠 때 블러 효과 한번, 당길 때 땅 주인공 쪽으로 사슬 다 당겨서 몸쪽에 사슬 다 올 때
# 블러 또 한번") -----
def test_ultimate_blurs_once_on_release_and_once_when_every_chain_is_reeled_in():
    import effects
    import test_ultimate as tu
    room, p, (a, b), u = tu.cast('chain', [430, -430])
    calls = []
    original = effects.spawn_blur

    def record(*args, **kw):
        if tu.ultimates():
            calls.append(dict(stage=u.stage, reel=u.reel_progress(), victims=len(kw.get('victims') or []),
                              near=max(abs(a.x - p.x), abs(b.x - p.x))))
        return original(*args, **kw)
    effects.spawn_blur = record
    try:
        tu.run_out_ultimate()
    finally:
        effects.spawn_blur = original
    release = [c for c in calls if c['stage'] == 'volley']
    gather = [c for c in calls if c['stage'] == 'gather']
    assert len(release) == 1, calls                                      # 사슬을 펼치는 첫 방출에 한 번
    assert len(gather) == 1, calls                                       # 사슬이 다 감겨 몸에 닿은 순간 한 번 더
    assert gather[0]['reel'] >= 1.0                                      # 다 감긴 뒤
    assert gather[0]['victims'] == 2 and gather[0]['near'] < 200         # 끌려온 적들도 번진다 (주인공 곁까지 끌려온 뒤)
    assert u.release_blur and u.gather_blur


def test_ultimate_reels_chains_along_the_ground_into_the_body():
    import test_ultimate as tu
    room, p, (a,), u = tu.cast('chain', [430])
    tips = []

    def each():
        if u.stage == 'vortex':
            reels = u.reel_points()
            assert reels                                                 # 양쪽 땅을 따라 감겨 오는 사슬
            for pts in reels:
                assert all(abs(y - (p.y + config.ULT_CHAIN_REEL_LIFT)) < 1 for _x, y in pts[1:])   # 손에서 내려와 땅을 따라 깔린다
            free = reels[:2 * config.ULT_CHAIN_REELS]                    # 앞은 적 없이도 깔리는 땅 사슬 (뒤는 끌려오는 적마다 한 줄)
            tips.append(max(abs(pts[-1][0] - p.x) for pts in free))
    tu.run_out_ultimate(each=each)
    assert tips[0] > 200 and tips[-1] <= config.ULT_CHAIN_REEL_BODY + 1   # 멀리서 몸까지 감겨 들어온다


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
