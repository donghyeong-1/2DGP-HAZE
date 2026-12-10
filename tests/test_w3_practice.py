"""W3 (2026-12-11) 연습장에서 원형의 검을 바로 쓴다 (창 없이). 실행: python tests/test_w3_practice.py

사용자 (12/11): "테스트 모드? 거기에서 바로 최종보스 무기 안 얻고 사용가능하도록 하자."
- 연습 메뉴 '무기 받기'에 다섯 무기(철파이프·쌍권총·건틀릿·사슬·원형의 검)가 모두 있다. 원형의 검은 얻지 않았어도 받는다.
- 연습장에서 받은 것은 저장(meta.state['blades'], 'blades_out', 시작 무기 칸)을 바꾸지 않는다.
- 연습장을 나가 은신처로 돌아오면 원래 무기 구성이다. 테스트 모드 바로가기(F6)로 연습장에서 구역으로 가도
  '들고 나감'을 적지 않는다 (가진 적 없는 검이라 잃을 것도 없다).
사용자의 실제 저장·설정 파일은 열지 않는다.
"""
import os
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')

import log  # noqa: E402

log.PATH = os.path.join(tempfile.mkdtemp(), 'haze_log.txt')
import options  # noqa: E402

options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
import meta  # noqa: E402

meta.PATH = os.path.join(tempfile.mkdtemp(), 'meta.json')

import game_framework  # noqa: E402
import mutations as mu  # noqa: E402

R = meta.RELIC


def fresh(owned=False):
    meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
    meta.reset()
    meta.lost_in_run = False
    meta.lost_notice = False
    if owned:
        meta.take_relic()
    meta.save()
    return meta.PATH


def _read(path):
    with open(path, 'rb') as f:
        return f.read()


def _enter_practice():
    import play_mode
    play_mode.hide_cursor = lambda: None
    game_framework.stack[:] = [play_mode]
    play_mode.enter()
    play_mode._go_stage('practice')
    import practice_mode as pm
    pm.stage, pm.player = play_mode.stage, play_mode.player
    game_framework.stack[:] = [play_mode, pm]
    return play_mode, pm


def _take(pm, wid):
    import practice
    pm.index['weapon'] = practice.WEAPONS.index(wid)
    pm.run('weapon')


def test_all_five_weapons_are_in_the_practice_list():
    import practice
    import practice_mode as pm
    assert set(practice.WEAPONS) == {'pipe', 'pistol', 'gauntlet', 'chain', R}
    for wid in practice.WEAPONS:
        assert wid in pm.WEAPON_NAMES, f'{wid}의 이름이 연습 메뉴에 없다'


def test_practice_gives_the_blades_without_owning_them_and_save_stays():
    path = fresh(owned=False)
    before = _read(path)
    play_mode, pm = _enter_practice()
    _take(pm, R)
    p = play_mode.player
    assert p.weapon.weapon_id == R, '연습장에서 원형의 검을 쥐지 못했다'
    assert '원형의 검' in pm.value_label('weapon')
    assert not meta.state['blades'] and not meta.state['blades_out']
    assert meta.state['start_first'] == 'pipe' and meta.state['start_weapon'] is None
    assert _read(path) == before, '연습장에서 원형의 검을 받았더니 저장 파일이 바뀌었다'
    # 원형의 검 증강을 받아 바로 쓸 수 있다
    for mid in ('bstick_wound', 'bret_cut', 'borbit_guard'):
        pm.index['augment'] = pm.augment_ids().index(mid)
        pm.run('augment')
        assert mu.has(p, mid) and mu.active(p, mid)


def test_leaving_practice_gives_back_the_original_loadout():
    path = fresh(owned=False)
    before = _read(path)
    play_mode, pm = _enter_practice()
    _take(pm, R)
    _take(pm, 'chain')
    game_framework.change_mode = lambda m: (game_framework.stack.pop(), game_framework.stack.append(m), m.enter())
    game_framework.pop_mode = lambda: game_framework.stack.pop()
    pm.run('hideout')
    p = play_mode.player
    assert play_mode.stage.name == 'hideout'
    ids = [w.weapon_id if w else None for w in p.weapons]
    assert R not in ids, f'은신처로 돌아왔는데 연습장의 원형의 검이 남았다: {ids}'
    assert ids == ['pipe', None]
    assert not mu.owned(p)
    assert _read(path) == before


def test_test_mode_jump_from_practice_does_not_mark_a_relic_you_never_owned():
    """연습장에서 받은 검을 들고 F6(테스트 모드)로 구역에 가도 '들고 나감'을 적지 않고, 죽어도 잃을 것이 없다."""
    fresh(owned=False)
    play_mode, pm = _enter_practice()
    _take(pm, R)
    play_mode._test_jump('stage1')
    assert play_mode.stage.name == 'stage1'
    assert not meta.state['blades_out'], '가진 적 없는 원형의 검을 들고 나간 판으로 적었다'
    assert not play_mode.player.no_death, '연습장의 쓰러지지 않음이 구역까지 따라갔다'
    p = play_mode.player
    meta.finish_run(p, escaped=False, zone='stage1')
    assert not meta.state['blades'] and not meta.lost_in_run
    assert meta.state['last']['weapon'] != R and R not in meta.state['last']['weapons'], \
        '가진 적 없는 원형의 검이 직전 판 기록에 남았다'


def test_owned_blades_in_practice_do_not_change_the_rack():
    path = fresh(owned=True)
    before = _read(path)
    play_mode, pm = _enter_practice()
    _take(pm, R)
    assert meta.state['blades'] and not meta.state['blades_out']
    assert meta.state['start_first'] == 'pipe'
    assert _read(path) == before


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
