"""G1 (2026-11-29) 무기를 바꾸면 주인공이 든 무기 그림도 바뀐다. 창 없이: python tests/test_weapon_art.py

사용자의 말: "무기 변경에 따른 무기에 맞는 에셋으로 변경이안됨."
원인: 공격 자세는 무기별 그림이 있지만, 대기·달리기·멈춤·점프·대시·피격·죽음 그림(hero6_idle 등)은 철파이프를 든 그림 한 벌뿐이라
네 무기가 모두 그것을 썼다. 지금 있는 무기별 그림으로 바꿀 수 있는 동작은 바꾼다 (Player.WEAPON_SKIN):
- 쌍권총: 대기·멈춤·방향 전환 = 겨눈 선 자세(hero6_pistol), 달리기·출발 = 달리며 겨누기 8장(hero6_pistol_run), 점프 = 공중 겨눔.
- 건틀릿·사슬: 대기·멈춤·방향 전환 = 무기 기준 선 자세 한 장(hero6_gauntlet_stand·hero6_chain_stand).
무기별 그림이 없는 동작(건틀릿·사슬의 달리기·점프, 네 무기의 대시·피격·죽음)은 아직 파이프 그림이다 (새로 그릴 목록, PROGRESS).

G3 (2026-11-29, 사용자 "있는 그림 + PixelLab으로 새로"): 쌍권총·건틀릿·사슬의 대기(숨쉬기)·달리기·점프·대시·피격·죽음을
PixelLab으로 새로 그렸다 (파이프 동작의 뼈대에서 무기 든 팔만 바꿈). 이제 세 무기는 어느 동작에서도 파이프를 든 그림을 쓰지 않는다.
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

PIPE_ONLY = {'hero6_idle', 'hero6_run', 'hero6_run_trans', 'hero6_jump',
             'hero6_dash', 'hero6_hurt', 'hero6_death'}       # 철파이프를 든 그림 (G3부터 세 무기는 하나도 쓰지 않는다)
BODY_SETS = ('n09_idle', 'n09_run', 'n09_jump', 'n09_dash', 'n09_hurt', 'n09_death')   # 무기와 상관없이 몸이 하는 동작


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
    for wid, want in (('pipe', 'hero6_idle'), ('pistol', 'hero6_pistol_idle'), ('gauntlet', 'hero6_gauntlet_idle'),
                      ('chain', 'hero6_chain_idle')):
        room, p = world_with(wid)
        assert drawn(p, 40) == [want], (wid, drawn(p, 40))


def test_swapping_changes_the_idle_art_right_away():
    room, p = world_with('pipe')
    assert drawn(p, 5) == ['hero6_idle']
    assert p.swap_weapon()                           # Q: 쌍권총
    assert drawn(p, 1) == ['hero6_pistol_idle']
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
    assert 'hero6_pistol_jump' in seen and not PIPE_ONLY & set(seen), seen


def test_gauntlet_and_chain_run_and_jump_with_their_weapon():
    for wid in ('gauntlet', 'chain'):
        room, p = world_with(wid)
        p.right = True
        seen = drawn(p, 40)
        p.right = False
        assert f'hero6_{wid}_run' in seen and not PIPE_ONLY & set(seen), (wid, seen)
        drawn(p, 20)
        p.request_jump()
        seen = drawn(p, 50)
        assert f'hero6_{wid}_jump' in seen and not PIPE_ONLY & set(seen), (wid, seen)


def test_dash_hurt_and_death_keep_the_weapon():
    for wid in ('pistol', 'gauntlet', 'chain'):
        room, p = world_with(wid)
        drawn(p, 30)
        p.request_dash()
        seen = drawn(p, 6)
        assert f'hero6_{wid}_dash' in seen and not PIPE_ONLY & set(seen), (wid, seen)
        drawn(p, 60)
        p.invuln_left = 0.0
        p.take_hit(1, 0, None)
        seen = drawn(p, 6)
        assert f'hero6_{wid}_hurt' in seen and not PIPE_ONLY & set(seen), (wid, seen)
        drawn(p, 60)
        p.die()
        seen = drawn(p, 50)                          # 0.8초: 쓰러짐 세 장을 다 지난다
        assert seen == [f'hero6_{wid}_death'], (wid, seen)
        assert p._body_frame()[1] == 3


def test_every_body_action_has_art_for_every_weapon():
    """표가 비어 있지 않다: 세 무기 모두 몸 동작 여섯에 자기 그림이 있고, 장수가 파이프 그림과 같다 (번호를 그대로 쓰므로)."""
    import player
    for wid in ('pistol', 'gauntlet', 'chain'):
        table = player.WEAPON_SKIN[wid]
        for old in BODY_SETS:
            assert old in table, (wid, old)
            new, n = table[old]
            assert new in sprites.SKIN, (wid, old, new)
            if n is None:
                assert sprites.count(new) == sprites.count(old), (wid, old, new, sprites.count(new), sprites.count(old))


def test_gauntlet_and_chain_stop_on_their_own_stance():
    for wid in ('gauntlet', 'chain'):
        room, p = world_with(wid)
        p.right = True
        drawn(p, 30)
        p.right = False
        seen = drawn(p, 12)                          # 멈춤 -> 선 자세 -> 숨쉬기 (G3)
        assert not PIPE_ONLY & set(seen) and f'hero6_{wid}_stand' in seen and seen[-1] == f'hero6_{wid}_idle', (wid, seen)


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
