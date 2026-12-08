"""F1 코드 검토 반영 (2026-11-29, docs/project/code_review_1129.md 1-1·1-3·1-4·1-6·1-8·1-11): 무기·플레이어 상태가
방 전환·무기 교체·궁극기·대시를 지나도 남아 잠기거나 겹치지 않는다. 창 없이: python tests/test_f1_weapon_state.py

- 1-1 방을 옮기면(Stage.enter_room) 사슬 휘두르기·갈고리, 건틀릿 궁극기 모으기·돌진, 점프 차징 내려찍기가 정리된다.
  무기도 참조하는 이펙트가 세계에서 사라졌으면 스스로 비운다 (사슬이 영영 못 치거나 건틀릿이 벽으로 계속 달리지 않는다).
- 1-3 쌍권총은 장전 중·0발이면 차징이 차지 않는다(누르고 있으면 장전이 끝난 뒤부터 다시 센다). 차징 한 발·점프 차징은 탄 한 발을 쓴다.
- 1-4 철파이프 궁극기 빛줄기의 번지는 빛은 경로 위(가로 가운데)에 그린다.
- 1-6 궁극기가 살아 있는 동안은 무기 교체·평타·차징이 막힌다 (ULT_COOLDOWN보다 긴 사슬·건틀릿 궁극기도 끝날 때까지).
- 1-8 점프 차징 내려찍기·건틀릿 돌진 중 대시는 그 동작을 끊고 대시한다. 궁극기에 묶인 동안 대시는 칸을 쓰지 않는다. 기절하면 내려찍기 취소.
- 1-11 철파이프 이어지는 둘째 타(followup)와 대시 중 예약한 평타는 무기를 바꾸면 버린다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import assets  # noqa: E402
import charge  # noqa: E402
import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import test_charge_attack as ca  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402
import weapon  # noqa: E402

FPS = 60


def frames(seconds):
    return int(round(seconds * FPS))


def _run(n):
    for _ in range(n):
        effects.hit_stop_left = 0.0
        tc.step(1)


def _meteor():
    """K3 (12/09): 건틀릿 궁극기를 되돌림 값 'meteor'(유성 돌진)로. 이 파일의 테스트가 끝날 때마다 원래 값으로 돌린다 (아래 __main__)."""
    config.ULT_GAUNTLET_STYLE = 'meteor'


def _clear_effects():
    """방을 옮길 때 Stage.enter_room이 하는 것과 같이 이펙트 층을 통째로 비운다 (훅 없이)."""
    for o in list(game_world.world[game_world.LAYER_EFFECT]):
        game_world.remove_object(o)


def _chain_world():
    room, p = ca._world('pipe')
    p.give_weapon('chain')                      # 칸 0 철파이프, 칸 1 사슬 (사슬을 든다)
    assert p.weapon.weapon_id == 'chain'
    return room, p


# ----- 1-1 방 전환 -----
def test_chain_swing_wiped_with_the_effects_layer_does_not_lock_the_chain():
    room, p = _chain_world()
    w = p.weapon
    assert p.request_attack() and w.swing is not None
    _clear_effects()                            # 휘두르는 도중 방을 옮겼다 (ChainSwing이 끝나지 못하고 지워진다)
    _run(frames(1.0))
    assert w.swing is None and w.ready, (w.swing, w.cooldown)


def test_chain_hook_wiped_with_the_effects_layer_does_not_lock_the_chain():
    room, p = _chain_world()
    w = p.weapon
    tc.set_gauge(p, 65)
    assert p.request_enhance()
    assert p.request_attack() and w.hook is not None                   # E 강화 일격 = 갈고리
    _clear_effects()
    _run(frames(1.0))
    assert w.hook is None and w.ready


def test_putting_the_chain_away_also_drops_its_hook():
    room, p = _chain_world()
    w = p.weapon
    tc.set_gauge(p, 65)
    assert p.request_enhance()
    assert p.request_attack() and w.hook is not None
    hook = w.hook
    assert p.swap_weapon()
    assert w.hook is None and hook not in game_world.world[game_world.LAYER_EFFECT]


def test_gauntlet_ult_gather_wiped_by_a_room_change_releases_the_weapon():
    _meteor()                                       # K3: 유성 돌진(되돌림 값)의 상태. '천 개의 주먹'은 tests/test_k3_ults.py
    room, p, foes, u = tu.cast('gauntlet', [], player_x=600.0)
    _run(3)
    w = p.weapon
    assert u.phase == 'gather' and w.ult_gather
    _clear_effects()
    _run(2)
    assert not w.ult_gather and w.rush is None


def test_gauntlet_ult_rush_wiped_by_a_room_change_stops_the_rush():
    _meteor()                                       # K3: 유성 돌진(되돌림 값)의 상태. '천 개의 주먹'은 tests/test_k3_ults.py
    room, p, foes, u = tu.cast('gauntlet', [], player_x=600.0)
    w = p.weapon
    _run(frames(config.ULT_GAUNTLET_GATHER) + 2)
    assert u.phase == 'rush' and w.rush is not None and w.rush.get('ult') is u
    _clear_effects()
    _run(2)
    assert w.rush is None and w.rush_velocity() is None


def test_player_room_change_hook_clears_weapon_and_charge_state():
    room, p, e = ca._jump_charge('pipe')
    assert p.charge_dive is not None
    p.dash_strike_queued = True
    p.on_room_change()
    assert p.charge_dive is None and charge.dive_velocity(p) is None
    assert not charge.active(p) and not p.dash_strike_queued
    assert p.active_ult is None


def test_enter_room_runs_the_player_room_change_hook_before_wiping_effects():
    import test_stage as ts
    stage, p = ts.make_stage()
    seen = []
    real = p.on_room_change

    def spy():
        seen.append(len(game_world.world[game_world.LAYER_EFFECT]))
        real()
    p.on_room_change = spy
    marker = weapon.DashStreak((0, 0, 10, 0))
    game_world.add_object(marker, game_world.LAYER_EFFECT)
    stage.enter_room(stage.coord)
    assert seen and seen[0] >= 1                # 이펙트를 지우기 전에 불렸다 (무기가 자기 이펙트를 정리할 수 있게)


def test_enter_room_with_a_chain_mid_swing_can_attack_again():
    import test_stage as ts
    stage, p = ts.make_stage()
    p.give_weapon('chain')
    w = p.weapon
    p.mouse_x, p.mouse_y = p.x + 300, p.center[1]
    assert p.request_attack() and w.swing is not None
    stage.enter_room(stage.coord)
    for _ in range(frames(1.0)):
        game_world.update(1 / 60)
    assert w.swing is None and w.hook is None and w.ready


# ----- 1-3 쌍권총 장전과 차징 -----
def _pistol(gauge=40):
    room, p = ca._world('pistol', gauge)
    return room, p, p.weapon


def test_pistol_does_not_charge_while_reloading_and_resumes_after():
    room, p, w = _pistol()
    w.ammo = 0
    assert w.start_reload()
    p.attack_held = True
    p.request_attack()                                                 # 빈 탄창: 쏘지 못한다
    for _ in range(frames(config.PISTOL_RELOAD) - 2):
        _run(1)
        assert not charge.active(p), '장전 중에 차징이 찼다'
        assert w.last_kind != 'charge'
    _run(4)
    assert not w.reloading and w.ammo == config.PISTOL_MAG
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 4)          # 누르고 있으면 장전이 끝난 뒤부터 다시 센다
    assert w.last_kind == 'charge'
    assert w.ammo == config.PISTOL_MAG - 1                              # 차징 한 발은 탄 한 발


def test_pistol_charge_shot_uses_one_round():
    room, p, w = _pistol()
    ca._press(p)                                                       # 누르는 순간 평타 한 발
    assert w.ammo == config.PISTOL_MAG - 1
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) + 3)
    assert w.last_kind == 'charge'
    assert w.ammo == config.PISTOL_MAG - 2


def test_pistol_cannot_fire_a_charge_on_its_last_reload():
    """가득 찬 순간 장전 중이면(마지막 발을 차징 중에 다른 길로 썼다) 장전이 끝날 때까지 나가지 않는다."""
    room, p, w = _pistol()
    assert w.charge_ready()
    w.ammo = 0
    w.start_reload()
    assert not w.charge_ready()


def test_pistol_jump_charge_uses_one_round_and_needs_ammo():
    room, p, e = ca._jump_charge('pistol')
    w = p.weapon
    assert w.last_kind == 'charge_plunge'
    assert w.ammo == config.PISTOL_MAG - 1                              # 점프 차징 한 발 (이 도우미는 누르기만 하고 평타를 쏘지 않는다)
    room, p = ca._world('pistol')
    w = p.weapon
    w.ammo = 0
    w.start_reload()
    p.attack_held = True
    p.request_jump()
    _run(frames(0.6))
    assert w.last_kind != 'charge_plunge' and p.charge_dive is None


# ----- 1-4 철파이프 궁극기 빛 -----
def test_pipe_ult_path_bloom_is_centred_on_the_path():
    class FakeImg:
        w = h = 256

        def opacify(self, a):
            pass
    calls = []
    real_image, real_added = assets.image, assets.draw_image_added
    assets.image = lambda path: FakeImg()
    assets.draw_image_added = lambda img, x, y, *a, **k: calls.append((x, y))
    try:
        weapon.PipeUltPath._bloom(500, 300, (80, 160, 255), 1.0)
    finally:
        assets.image, assets.draw_image_added = real_image, real_added
    assert calls == [(500, 300 - 128)], calls                          # x는 가운데(draw_image 규약), y만 아래 가장자리로


# ----- 1-6 궁극기 동안 교체·공격·차징 -----
def test_cannot_swap_weapons_during_an_ultimate():
    room, p, foes, u = tu.cast('pistol', [300])
    assert p.weapons[0] is not None
    assert p.weapon.weapon_id == 'pistol'
    _run(3)
    assert not p.swap_weapon(strike=True)
    assert p.weapon.weapon_id == 'pistol'
    tu.run_out_ultimate()
    assert p.swap_weapon()


def test_no_attack_or_charge_while_a_long_ultimate_runs_past_its_cooldown():
    for wid in ('chain', 'gauntlet'):
        room, p, foes, u = tu.cast(wid, [260, 560], player_x=500.0)
        _run(frames(config.ULT_COOLDOWN) + 2)
        assert u in game_world.world[game_world.LAYER_EFFECT], wid       # 궁극기는 아직 진행 중
        assert p.weapon.cooldown == 0                                    # 예전에는 여기서 다시 칠 수 있었다
        kind = p.weapon.last_kind
        assert not p.request_attack(), wid
        assert p.weapon.last_kind == kind, wid
        p.attack_held = True
        _run(frames(config.CHARGE_DELAY) + 4)
        if u in game_world.world[game_world.LAYER_EFFECT]:
            assert not charge.active(p), wid
        p.attack_held = False
        tu.run_out_ultimate()
        _run(frames(config.ULT_COOLDOWN))
        assert p.active_ult is None
        assert p.request_attack(), wid                                   # 끝나면 다시 친다



def test_chain_ult_after_the_awaken_cut_in_can_be_drawn_before_its_first_update():
    """검토 밖에서 찾은 것: 증강 '궁극기 각성'이면 컷인이 끝나는 순간(세계 update 뒤) 궁극기가 생겨, 첫 update보다 그리기가 먼저 온다.
    사슬 궁극기는 그때 단계(stage)가 없어 AttributeError로 게임이 꺼졌다."""
    import cut_in
    import mutations
    room, p, foes = tu.stacked(90, 3, [300])
    tu.give(p, 'chain')
    mutations.give(p, 'ult_awaken')
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    assert p.request_attack() and cut_in.running()
    for _ in range(200):
        if not cut_in.running():
            break
        cut_in.update(1 / 60)
    (u,) = tu.ultimates()
    assert not u.started
    u.draw()                                     # 꺼지지 않는다

# ----- 1-8 내려찍기·돌진 중 대시 -----
def test_dash_during_jump_charge_dive_cancels_the_dive_and_dashes():
    room, p, e = ca._jump_charge('pipe')
    assert p.charge_dive is not None
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1] + 20
    slots = p.dash_slots
    p.request_dash()
    assert p.state == 'DASH' and p.dash_slots == slots - 1
    assert p.charge_dive is None
    x = p.x
    _run(3)
    assert p.x - x > 40, '대시가 수평으로 나가지 않았다'


def test_dash_during_gauntlet_charge_rush_cancels_the_rush():
    room, p = ca._world('gauntlet')
    ca._hold_to_full(p)
    w = p.weapon
    assert w.rush is not None
    p.mouse_x, p.mouse_y = p.x - 400, p.center[1]                       # 뒤로 대시
    p.request_dash()
    assert p.state == 'DASH' and w.rush is None
    x = p.x
    _run(3)
    assert p.x < x - 40


def test_dash_is_refused_while_an_ultimate_pins_the_player():
    room, p, foes, u = tu.cast('gauntlet', [], player_x=600.0)
    _run(3)
    assert u.phase == 'gather'
    slots = p.dash_slots
    p.request_dash()
    assert p.state != 'DASH' and p.dash_slots == slots                 # 칸만 쓰고 제자리에 묶이지 않는다


def test_overload_stun_cancels_the_jump_charge_dive():
    room, p, e = ca._jump_charge('pipe')
    assert p.charge_dive is not None
    landed = []
    real = p.weapon.charge_land
    p.weapon.charge_land = lambda x, y: landed.append((x, y)) or real(x, y)
    p.gauge.stun_timer = config.OVERLOAD_STUN
    _run(frames(1.0))
    assert p.charge_dive is None and not landed


# ----- 1-11 교체하면 남은 둘째 타·예약 평타를 버린다 -----
def test_pipe_followup_is_dropped_when_put_away():
    room, p = ca._world('pipe')
    p.give_weapon('chain')
    p.swap_weapon(0)
    pipe = p.weapon
    assert pipe.weapon_id == 'pipe'
    e = ca._enemy(room, p, 110)
    pipe.charge_attack()
    assert pipe.followup is not None
    assert p.swap_weapon()
    assert pipe.followup is None
    hp = e.hp
    _run(frames(1.0))
    p.swap_weapon()
    _run(frames(0.5))
    assert e.hp == hp, '다시 들자 입력 없이 내려쳤다'


def test_queued_dash_strike_is_dropped_on_swap():
    room, p = ca._world('pipe')
    p.give_weapon('chain')
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    p.request_dash()
    assert p.state == 'DASH'
    p.dash_strike_queued = True
    assert p.swap_weapon()
    assert not p.dash_strike_queued


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    failed = 0
    style = config.ULT_GAUNTLET_STYLE
    for t in tests:
        try:
            t()
        except Exception as ex:                    # 처음(고치기 전)에는 어느 것이 실패하는지 모두 본다
            failed += 1
            print('실패', t.__name__, type(ex).__name__, ex)
        config.ULT_GAUNTLET_STYLE = style
    if failed:
        raise SystemExit(f'{failed}개 실패')
    print(f'{len(tests)}개 통과')
