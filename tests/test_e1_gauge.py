"""E1 4부: 사냥개·간수의 게이지 규칙 (2026-12-09 지휘 쪽 결정).

DECISIONS의 '사냥개 -10, 간수 +15'는 맞았을 때 게이지의 최종 변화다(아크·크래셔 수치와 같은 방식).
피격 기본 손실 LOSS_DAMAGED(-5)까지 합친 값이므로 코드는 gauge_delta = NET - LOSS_DAMAGED로 넘긴다.
config.ENEMY_NET_GAUGE_ON 하나로 끌 수 있다(끄면 다른 적처럼 피격 기본 손실만).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config  # noqa: E402
import game_world  # noqa: E402
from test_combat import add_enemy, make_world, step  # noqa: E402


def _hit_delta(kind, how='melee'):
    """kind 적이 바로 옆의 주인공을 한 번 때렸을 때 게이지가 얼마나 변했나."""
    room, p = make_world(player_x=300.0)
    e = add_enemy(kind, 300.0 + 70, room, p)
    e.face_dir = -1
    p.invuln_left = 0.0
    p.gauge.value = 50.0
    before = p.gauge.value
    if how == 'melee':
        e._melee()
    elif how == 'contact':
        e.contact_hit = False
        e.x = p.x
        e._contact(e.stats['damage'])
    elif how == 'wave':
        e.x = p.x + 150                                            # 몸통 찍기는 닿지 않고 충격파만 닿는 거리
        e.struck = False
        e._move_heavy(0)
        for _ in range(40):
            step(1)
            if p.gauge.value != before:
                break
    assert p.hp < p.max_hp, (kind, how, '맞지 않았다')
    return round(p.gauge.value - before, 3)


def test_hound_bite_drains_gauge_ten_in_total():
    assert _hit_delta('hound') == -10


def test_hound_pounce_contact_drains_gauge_ten_in_total():
    assert _hit_delta('hound', 'contact') == -10


def test_guard_hit_raises_gauge_fifteen_in_total():
    assert _hit_delta('guard') == 15


def test_guard_shockwave_also_raises_gauge_fifteen():
    assert _hit_delta('guard', 'wave') == 15


def test_other_enemies_keep_the_plain_hit_loss():
    assert _hit_delta('slum') == config.LOSS_DAMAGED


def test_toggle_off_returns_to_the_plain_hit_loss():
    old = config.ENEMY_NET_GAUGE_ON
    config.ENEMY_NET_GAUGE_ON = False
    try:
        assert _hit_delta('hound') == config.LOSS_DAMAGED
        assert _hit_delta('guard') == config.LOSS_DAMAGED
    finally:
        config.ENEMY_NET_GAUGE_ON = old


def test_rule_covers_only_hound_and_guard():
    """보스(문지기 등)는 E2 몫이라 이 표에 넣지 않는다."""
    assert config.ENEMY_NET_GAUGE == {'hound': -10, 'guard': 15}
    assert config.ENEMY_STATS['gatekeeper']['gain_on_hit'] == 15 if 'gatekeeper' in config.ENEMY_STATS else True


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    game_world.clear()
    print(f'{len(tests)}개 통과')
