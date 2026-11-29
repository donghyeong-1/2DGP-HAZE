"""G1 (2026-11-29) 무기를 바꾸면 주인공이 든 무기 그림도 바뀐다. 창 없이: python tests/test_weapon_art.py

사용자의 말: "무기 변경에 따른 무기에 맞는 에셋으로 변경이안됨."
원인: 공격 자세는 무기별 그림이 있지만, 대기·달리기·멈춤·점프·대시·피격·죽음 그림(hero6_idle 등)은 철파이프를 든 그림 한 벌뿐이라
네 무기가 모두 그것을 썼다. 지금 있는 무기별 그림으로 바꿀 수 있는 동작은 바꾼다 (Player.WEAPON_SKIN):
- 쌍권총: 대기·멈춤·방향 전환 = 겨눈 선 자세(hero6_pistol), 달리기·출발 = 달리며 겨누기 8장(hero6_pistol_run), 점프 = 공중 겨눔.
- 건틀릿·사슬: 대기·멈춤·방향 전환 = 무기 기준 선 자세 한 장(hero6_gauntlet_stand·hero6_chain_stand).
무기별 그림이 없는 동작(건틀릿·사슬의 달리기·점프, 네 무기의 대시·피격·죽음)은 아직 파이프 그림이다 (새로 그릴 목록, PROGRESS).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import sprites  # noqa: E402
import test_combat as tc  # noqa: E402

PIPE_ONLY = {'hero6_idle', 'hero6_run', 'hero6_run_trans', 'hero6_jump'}   # 철파이프를 든 그림 (이번에 바꿀 수 있는 동작)


def drawn(p, frames=1):
    """지금부터 frames 프레임 동안 그린 몸 그림 세트들 (새 그림 이름으로)."""
    seen = []
    for _ in range(frames):
        effects.hit_stop_left = 0.0
        tc.step(1)
        name, n = p._body_frame()
        new, _ = sprites.resolve(name, n)
        if new not in seen:
            seen.append(new)
    return seen


def world_with(wid):
    room, p = tc.make_world()
    p.give_weapon('pistol' if wid == 'pipe' else wid)
    if wid == 'pipe':
        assert p.swap_weapon()                        # Q로 다시 철파이프
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    assert p.weapon.weapon_id == wid
    return room, p


def test_idle_holds_the_weapon_in_hand():
    for wid, want in (('pipe', 'hero6_idle'), ('pistol', 'hero6_pistol'), ('gauntlet', 'hero6_gauntlet_stand'),
                      ('chain', 'hero6_chain_stand')):
        room, p = world_with(wid)
        assert drawn(p, 40) == [want], (wid, drawn(p, 40))


def test_swapping_changes_the_idle_art_right_away():
    room, p = world_with('pipe')
    assert drawn(p, 5) == ['hero6_idle']
    assert p.swap_weapon()                           # Q: 쌍권총
    assert drawn(p, 1) == ['hero6_pistol']
    assert p.swap_weapon()                           # Q: 다시 철파이프
    assert drawn(p, 1) == ['hero6_idle']


def test_pistol_runs_and_jumps_with_the_guns_drawn():
    room, p = world_with('pistol')
    p.right = True
    seen = drawn(p, 40)
    p.right = False
    assert 'hero6_pistol_run' in seen and not PIPE_ONLY & set(seen), seen
    seen = drawn(p, 12)                              # 멈춤
    assert not PIPE_ONLY & set(seen), seen
    p.request_jump()
    seen = drawn(p, 50)
    assert 'hero6_pistol_air' in seen and not PIPE_ONLY & set(seen), seen


def test_gauntlet_and_chain_stop_on_their_own_stance():
    for wid in ('gauntlet', 'chain'):
        room, p = world_with(wid)
        p.right = True
        drawn(p, 30)
        p.right = False
        seen = drawn(p, 12)                          # 멈춤 -> 선 자세
        assert not PIPE_ONLY & set(seen[1:]) and seen[-1] == f'hero6_{wid}_stand', (wid, seen)


def test_every_mapped_set_exists():
    import player
    for wid, table in player.WEAPON_SKIN.items():
        for old, (new, _n) in table.items():
            assert new in sprites.SKIN, (wid, old, new)   # 그림이 없으면 공통 그림으로 남지 않고 튕기지 않게


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
    assert config is not None
