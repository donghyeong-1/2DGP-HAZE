"""머리 위 차징 바가 실제로 보이는가 (X4, 2026-11-29). 창 없이: python tests/test_charge_bar.py

사용자(11/29 두 번째): "차징 시 캐릭터 위에 차징바가 없음"
실제 창 촬영(tools/x4_shots.py bar)에서 바는 그려지고 있었지만 1920에서 64x8, 1280x720에서는 약 43x5로 작고,
회색 테두리가 어두운 배경에 묻히고, 이펙트 층보다 아래(주인공 층)에 그려져 총구 섬광·먼지에 가렸다. 그래서:
- 크기: 1280x720(2/3 축소)에서도 64x8 이상 = 원래 96x12 이상.
- 누르고 CHARGE_BAR_SHOW초부터 빈 바가 먼저 보인다(차오르기 시작 CHARGE_DELAY보다 앞). 짧은 클릭(0.1초 안)에는 안 보인다.
- 세계 층 맨 위(이펙트 층 다음, UI 아래)에 그린다: play_mode의 층 훅이 UI 층 직전에 부른다. 주인공 draw는 부르지 않는다.
- 바깥 어두운 테두리 + 밝은 테두리(차오를수록 밝아진다) + 속 + 앞머리 흰 줄.
"""
import inspect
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
import test_combat as tc  # noqa: E402

FPS = 60


def frames(seconds):
    return int(round(seconds * FPS))


def _world(wid='pipe'):
    room, p = tc.make_world()
    if wid != 'pipe':
        p.give_weapon(wid)
    tc.set_gauge(p, 40)
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    return room, p


def _run(n):
    for _ in range(n):
        effects.hit_stop_left = 0.0
        tc.step(1)


def _rects(p):
    """charge.draw가 그리는 사각형들 (left, bottom, w, h, color, alpha)."""
    got = []
    real = assets.draw_rect_color
    assets.draw_rect_color = lambda l, b, w, h, c, a=1.0: got.append((l, b, w, h, tuple(c), a))
    try:
        charge.draw(p)
    finally:
        assets.draw_rect_color = real
    return got


def test_bar_is_big_enough_even_at_720p():
    scale = 720 / config.SCREEN_H
    assert config.CHARGE_BAR_W * scale >= 64 and config.CHARGE_BAR_H * scale >= 8
    assert config.CHARGE_BAR_W % 2 == 0 and config.CHARGE_BAR_H % 2 == 0      # 2px 도트


def test_empty_bar_shows_before_it_starts_filling():
    assert 0.08 < config.CHARGE_BAR_SHOW < config.CHARGE_DELAY
    for wid in ('pipe', 'pistol', 'gauntlet', 'chain'):
        room, p = _world(wid)
        p.attack_held = True
        p.request_attack()
        _run(frames(config.CHARGE_BAR_SHOW) + 1)
        assert charge.bar_visible(p), wid
        assert not charge.active(p) and charge.ratio(p) == 0.0              # 아직 차오르지는 않는다 (빈 바)
        assert _rects(p), wid
        _run(frames(config.CHARGE_DELAY + 0.3))
        assert charge.active(p) and charge.bar_visible(p), wid


def test_short_tap_never_shows_the_bar():
    room, p = _world()
    p.attack_held = True
    p.request_attack()
    for _ in range(frames(0.08)):
        _run(1)
        assert not charge.bar_visible(p) and not _rects(p)
    p.attack_held = False
    _run(frames(0.5))
    assert not charge.bar_visible(p) and not _rects(p)


def test_bar_drawn_on_top_of_world_layers_not_inside_player():
    """이펙트(섬광·먼지·잔상)보다 위, UI 아래: play_mode 층 훅이 UI 층 직전에 그린다."""
    import play_mode
    import player as player_mod
    assert 'charge.draw(' not in inspect.getsource(player_mod.Player.draw)
    room, p = _world()
    calls = []
    real = charge.draw
    charge.draw = lambda pl: calls.append((pl, assets.draw_offset))
    old_player = play_mode.player
    play_mode.player = p
    try:
        for layer in range(game_world.LAYER_UI):
            play_mode._apply_shake(layer)
        assert calls == []
        play_mode._apply_shake(game_world.LAYER_UI)
        assert len(calls) == 1 and calls[0][0] is p
        assert assets.draw_offset == (0, 0)                                 # UI는 그대로 화면 좌표
    finally:
        charge.draw = real
        play_mode.player = old_player
        assets.draw_offset = (0, 0)


def test_bar_has_dark_outline_and_edge_brightens_as_it_fills():
    room, p = _world()
    p.attack_held = True
    p.request_attack()
    _run(frames(config.CHARGE_DELAY) + 6)
    low = _rects(p)
    w = config.CHARGE_BAR_W
    assert any(r[2] >= w + 8 and sum(r[4]) < 120 for r in low)             # 바깥 어두운 테두리 (밝은 배경에서도 보이게)
    _run(frames(config.CHARGE_TIME * 0.7))
    high = _rects(p)
    edge_low = next(r[4] for r in low if r[2] == w + 4)
    edge_high = next(r[4] for r in high if r[2] == w + 4)
    assert sum(edge_high) > sum(edge_low)
    fill_low = max(r[2] for r in low if r[4] == tuple(config.CHARGE_BAR_FILL))
    fill_high = max(r[2] for r in high if r[4] == tuple(config.CHARGE_BAR_FILL))
    assert fill_high > fill_low


def test_bar_hidden_when_not_held_and_after_death():
    room, p = _world()
    assert not charge.bar_visible(p) and not _rects(p)
    p.attack_held = True
    p.request_attack()
    _run(frames(0.5))
    p.state = 'DEAD'
    assert not _rects(p)


# ----- 점프 차징 (처음 요청 "점프 차징 공격은 공중에서 아래로 찍는 공격") 줄별 확인에서 찾은 것 -----
# 한 번 점프의 체공은 약 0.5초, 2단 점프도 약 1.1초인데 바가 차는 데 0.22 + 0.9 = 1.12초가 걸려,
# "뛰고 나서 누르면" 땅에 먼저 닿아 지상 차징(돌진)이 나갔다. 공중에서는 더 빨리 차고, 차는 동안은 천천히 떨어진다.
def _airborne_press(wid):
    room, p = _world(wid)
    _run(10)
    p.request_jump()
    _run(4)
    assert not p.on_ground
    p.attack_held = True
    p.request_attack()
    return room, p


def test_jump_then_hold_gives_the_plunge_before_landing_single_jump():
    for wid in ('pipe', 'pistol', 'gauntlet', 'chain'):
        room, p = _airborne_press(wid)
        fired = None
        for _ in range(frames(1.5)):
            _run(1)
            if p.weapon.last_kind in ('charge', 'charge_plunge'):
                fired = p.weapon.last_kind
                break
        assert fired == 'charge_plunge', (wid, fired)


def test_falling_is_slowed_while_charging_in_the_air():
    room, p = _airborne_press('pipe')
    lowest, seen = 0.0, 0
    for _ in range(frames(config.CHARGE_DELAY + 0.2)):
        _run(1)
        if charge.active(p) and not p.on_ground:
            seen += 1
            if seen > 2:                                               # 차오르기 시작한 프레임의 중력 한 번은 넘긴다
                lowest = min(lowest, p.vy)
    assert seen > 2
    assert lowest >= -config.CHARGE_AIR_FALL - 1e-6, lowest


def test_ground_charge_time_is_unchanged():
    room, p = _world('pipe')
    p.attack_held = True
    p.request_attack()
    _run(frames(config.CHARGE_DELAY + config.CHARGE_TIME) - 4)
    assert charge.active(p) and charge.ratio(p) < 1.0                  # 땅에서는 그대로 1.12초


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
    print(f'{len(tests)}개 통과')
