"""T4 (2026-12-14) 설정의 디버그 모드로 원형의 검 쓰기와 F10 최종 보스 방 (창 없이). 실행: python tests/test_t4_debug.py

사용자 (12/14): "실행파일에도 설정창에서 바로 디버그 모드 통해서 보스 무기 사용이 가능하도록 하고"
- 설정의 '테스트 모드' 줄 이름은 '디버그 모드'. 켜면 바로 아래 '원형의 검 쓰기' 줄이 열린다(끄면 닫힌다).
- '원형의 검 쓰기'에서 1번·2번 칸을 고르면 그 칸에 원형의 검이 바로 들린다(은신처·판 중). 타이틀에서 고르면 게임을 시작할 때 든다.
- 디버그 모드에서는 은신처 무기 걸이에도 원형의 검이 나온다. 걸이에서 골라도 저장(시작 무기 칸)은 바뀌지 않는다.
- 이렇게 든 검은 연습장의 빌린 검(W3)과 같다: 저장에 '가짐'·'들고 나감'을 적지 않고, 죽거나 포기해도 잃지 않으며, 디버그 모드를 꺼도 저장이 깨끗하다.
- F10(디버그 모드에서만): 탑 꼭대기 방의 최종 보스 N-00 원형 앞으로 바로 간다 (아크는 건너뛴다).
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
import game_world  # noqa: E402

R = meta.RELIC


def fresh(owned=False):
    meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
    meta.reset()
    meta.lost_in_run = False
    meta.lost_notice = False
    if owned:
        meta.take_relic()
    meta.save()
    options.test_mode = False
    options.relic_slot = None
    import options_mode
    options_mode._layout()                         # 설정 창은 열 때(enter)·디버그 모드를 바꿀 때 줄을 다시 정한다
    return meta.PATH


def _read(path):
    with open(path, 'rb') as f:
        return f.read()


def _play():
    import play_mode
    play_mode.hide_cursor = lambda: None
    game_framework.stack[:] = [play_mode]
    play_mode.enter()
    return play_mode


def _debug_on():
    if not options.test_mode:
        import options_mode
        options_mode.change('test', 1)
    assert options.test_mode


def _lend(slot):
    """설정 창의 '원형의 검 쓰기' 줄에서 slot(0·1) 칸을 누른다."""
    import options_mode
    row = options_mode.ROWS.index('relic')
    _v, _t, x, _w = options_mode._segments('relic')[slot]
    assert options_mode.click(x + 5, options_mode.ROW_Y[row])


def _ids(p):
    return [w.weapon_id if w else None for w in p.weapons]


def test_row_is_named_debug_mode_and_opens_the_relic_row():
    import options_mode
    fresh()
    names = [n for n, _, _ in options_mode.lines()]
    assert '디버그 모드' in names and '테스트 모드' not in names
    assert 'relic' not in options_mode.ROWS, '디버그 모드가 꺼졌는데 원형의 검 줄이 보인다'
    _debug_on()
    rows = options_mode.ROWS
    assert rows[rows.index('test') + 1] == 'relic', '원형의 검 줄이 디버그 모드 바로 아래에 열리지 않았다'
    assert '원형의 검 쓰기' in [n for n, _, _ in options_mode.lines()]
    assert len(options_mode.lines()) == len(options_mode.ROWS)
    assert len(options_mode.ROW_Y) == len(options_mode.ROWS)
    # 줄이 하나 늘어도 화면 안, 버튼과 겹치지 않는다
    assert options_mode.PANEL_Y >= 0 and options_mode.PANEL_Y + options_mode.PANEL_H <= 1080
    assert options_mode.ROW_Y[-1] > options_mode.back_button.y + options_mode.back_button.h
    options_mode.change('test', 1)
    assert not options.test_mode and 'relic' not in options_mode.ROWS


def test_lend_in_hideout_holds_the_blades_without_touching_the_save():
    path = fresh()
    before = _read(path)
    pm = _play()
    _debug_on()
    _lend(0)
    p = pm.player
    assert p.weapons[0].weapon_id == R and p.weapon is p.weapons[0], f'1번 칸에 원형의 검을 들지 않았다: {_ids(p)}'
    _lend(1)
    assert _ids(p).count(R) == 1, f'원형의 검이 두 칸에 겹쳤다: {_ids(p)}'
    assert p.weapon.weapon_id == R
    assert not meta.state['blades'] and not meta.state['blades_out']
    assert _read(path) == before, '디버그 모드로 원형의 검을 들었더니 저장 파일이 바뀌었다'


def test_lend_mid_run_works():
    fresh()
    pm = _play()
    _debug_on()
    pm._test_jump('stage2')
    _lend(1)
    assert pm.player.weapons[1].weapon_id == R and pm.player.weapon.weapon_id == R


def test_rack_shows_blades_in_debug_mode_but_keeps_the_saved_loadout():
    import npc_mode
    path = fresh()
    before = _read(path)
    pm = _play()
    npc_mode.kind, npc_mode.player = 'armory', pm.player
    keys = [r[3] for r in npc_mode.rows()]
    assert 'f_' + R not in keys, '디버그 모드가 꺼졌는데 무기 걸이에 원형의 검이 있다'
    _debug_on()
    keys = [r[3] for r in npc_mode.rows()]
    assert 'f_' + R in keys and 'w_' + R in keys, '디버그 모드인데 무기 걸이에 원형의 검이 없다'
    npc_mode.act('f_' + R)
    assert pm.player.weapons[0].weapon_id == R and pm.player.weapon.weapon_id == R
    assert meta.state['start_first'] == 'pipe' and meta.state['start_weapon'] is None
    assert _read(path) == before, '무기 걸이에서 빌린 원형의 검이 저장에 적혔다'
    npc_mode.act('w_' + R)
    assert pm.player.weapons[1].weapon_id == R and _ids(pm.player).count(R) == 1
    assert _read(path) == before
    npc_mode.act('w_chain')                        # 다른 무기를 고르면 저장된 구성으로 돌아가고 그것을 저장한다
    assert _ids(pm.player) == ['pipe', 'chain'] and meta.state['start_weapon'] == 'chain'


def test_lent_blades_are_not_lost_on_death_and_not_recorded():
    path = fresh()
    pm = _play()
    _debug_on()
    _lend(0)
    pm._begin_run()                                # 출발 문
    assert not meta.state['blades_out'], '빌린 원형의 검을 들고 나간 판으로 적었다'
    meta.finish_run(pm.player, escaped=False, zone='stage1')
    assert not meta.lost_in_run, '빌린 원형의 검인데 죽었더니 잃은 무기로 떴다'
    assert not meta.state['blades']
    last = meta.state['last']
    assert last['weapon'] != R and R not in last['weapons'], '빌린 원형의 검이 직전 판 기록에 남았다'
    meta.load()
    assert not meta.state['blades'] and not meta.state['blades_out'] and meta.state['start_first'] == 'pipe'
    assert meta.PATH == path


def test_abandoning_a_run_with_lent_blades_loses_nothing():
    fresh()
    pm = _play()
    _debug_on()
    _lend(1)
    pm._test_jump('stage1')
    pm.enter()                                     # 판 포기 -> 은신처
    assert not meta.lost_notice and pm.message != pm.LOST_NOTICE


def test_turning_debug_off_leaves_a_clean_save_and_rack():
    import npc_mode
    path = fresh()
    before = _read(path)
    pm = _play()
    _debug_on()
    npc_mode.kind, npc_mode.player = 'armory', pm.player
    npc_mode.act('f_' + R)
    import options_mode
    options_mode.change('test', 1)                 # 끈다
    assert R not in meta.weapons_available()
    assert 'f_' + R not in [r[3] for r in npc_mode.rows()]
    assert _read(path) == before
    meta.load()
    assert meta.state['start_first'] == 'pipe' and not meta.state['blades']


def test_owned_blades_still_save_on_the_rack_in_debug_mode():
    """원형의 검을 실제로 가진 사람은 디버그 모드여도 예전처럼 걸이 선택이 저장된다."""
    import npc_mode
    fresh(owned=True)
    pm = _play()
    _debug_on()
    npc_mode.kind, npc_mode.player = 'armory', pm.player
    npc_mode.act('f_' + R)
    assert meta.state['start_first'] == R


def test_pick_at_title_is_given_when_the_game_starts():
    import options_mode
    path = fresh()
    before = _read(path)
    game_framework.stack[:] = []
    _debug_on()
    _lend(1)
    assert options.relic_slot == 1
    pm = _play()
    assert pm.player.weapons[1].weapon_id == R and pm.player.weapon.weapon_id == R
    assert options.relic_slot is None, '한 번 준 뒤에도 요청이 남았다'
    assert _read(path) == before
    # 디버그 모드를 끄면 남은 요청도 없어진다
    game_framework.stack[:] = []
    _lend(0)
    options_mode.change('test', 1)
    assert options.relic_slot is None


def test_f10_goes_to_the_final_boss():
    from pico2d import SDLK_F10
    fresh()
    pm = _play()
    assert pm.TEST_KEYS.get(SDLK_F10) == 'final'
    _debug_on()
    pm._test_jump('final')
    st = pm.stage
    assert st.name == 'stage3'
    assert getattr(st.boss, 'kind', None) == 'origin', f'F10으로 N-00 앞에 서지 않았다: {getattr(st.boss, "kind", None)}'
    kinds = [getattr(o, 'kind', None) for o in game_world.world[game_world.LAYER_ENEMY]]
    assert 'ark' not in kinds, 'F10인데 아크가 방에 남았다'
    assert st.room.locked
    # 한 번 더 눌러도 N-00 하나
    pm._test_jump('final')
    kinds = [getattr(o, 'kind', None) for o in game_world.world[game_world.LAYER_ENEMY]]
    assert kinds.count('origin') == 1 and 'ark' not in kinds


def test_bottom_line_names_f10():
    import ui
    assert 'F10' in ui.TEST_MODE_LINE and '디버그 모드' in ui.TEST_MODE_LINE


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
