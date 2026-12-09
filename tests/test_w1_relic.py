"""W1 (2026-12-10) 원형의 검: 최종 보스 N-00의 무기를 들고 가기, 죽으면 잃기 (창 없이). 실행: python tests/test_w1_relic.py

사용자 (2026-12-09): "최종보스 죽이면 해당 무기 들고 갈 수 있다. 대신에 죽거나 하면 잃음"
지휘 쪽 설계 (사용자 확인 전):
- N-00이 쓰러지면 그 자리에 검 여섯 자루가 떠서 남는다. 다가가 상호작용하면 '가져갑니다 / 두고 떠납니다'를 고른다.
  고르기 전에는 엔딩으로 넘어가지 않는다. 이미 가지고 있으면 검은 남지 않고 지금 흐름 그대로.
- 가져가면 영구 저장(meta)에 남고 은신처 무기 걸이에 걸린다. 첫 칸·둘째 칸 어디에든 고를 수 있다. 판 안의 진열대·보상·보관인에서는 나오지 않는다.
- 원형의 검을 들고 나간 판에서 죽으면 잃는다. 판을 포기해도(은신처로·타이틀로), 게임이 꺼져도 잃는다(판이 시작될 때 '들고 나감'을 적어 둔다).
  걸어 두고 다른 무기로 나간 판에서는 잃지 않는다. 들고 나가 탈출하면 그대로 가진다.
- 옛 저장(이 칸이 없는 것)도 문제없이 읽힌다.
사용자의 실제 저장·설정 파일은 열지 않는다: options.PATH·meta.PATH를 임시 경로로 바꾼다.
"""
import json
import os
import random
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

import config  # noqa: E402
import game_framework  # noqa: E402
import game_world  # noqa: E402
import items  # noqa: E402
from player import Player  # noqa: E402

DT = 1 / 60
R = meta.RELIC


def fresh():
    meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
    meta.reset()
    meta.lost_in_run = False
    meta.lost_notice = False
    return meta.PATH


def new_player():
    game_world.clear()
    p = Player(0, 0, None)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    return p


def start_run(first=None, second=None):
    """은신처 무기 걸이에서 고르고 판을 시작한다 (출발 문을 지나는 순간)."""
    if first:
        assert meta.set_start_first(first)
    if second is not None:
        assert meta.set_start_weapon(second)
    p = new_player()
    meta.apply_to_player(p)
    meta.begin_run(p)
    return p


# ----- 얻기 -----
def test_taking_the_blades_is_saved_and_shows_on_the_rack():
    path = fresh()
    assert not meta.owns_relic()
    assert meta.take_relic()
    meta.load()
    assert meta.owns_relic(), '가져간 원형의 검이 저장에 남지 않았다'
    assert R in meta.weapons_available()
    import npc_mode
    npc_mode.kind = 'armory'
    keys = [r[3] for r in npc_mode.rows()]
    assert 'f_' + R in keys and 'w_' + R in keys, '무기 걸이의 두 칸에 원형의 검이 없다'
    desc = [r[2] for r in npc_mode.rows() if r[3] == 'f_' + R][0]
    assert '잃습니다' in desc, '걸이에서 고를 때 잃는다는 설명이 없다'
    assert meta.set_start_first(R) and meta.state['start_first'] == R
    with open(path, encoding='utf-8') as f:
        assert json.load(f)['start_first'] == R


def test_leaving_the_blades_keeps_nothing():
    fresh()
    import relic
    st = relic.Relic(960, 300, owner=None)
    st.settle_time = 0.0
    st.choose(False)
    assert not meta.owns_relic() and not st.pending
    import npc_mode
    npc_mode.kind = 'armory'
    assert all(R not in (r[3] or '') for r in npc_mode.rows())
    assert not meta.set_start_first(R) and not meta.set_start_weapon(R), '갖지 않은 원형의 검을 걸 수 있다'


def test_relic_choice_take_marks_owned():
    fresh()
    import relic
    st = relic.Relic(960, 300, owner=None)
    st.choose(True)
    assert meta.owns_relic() and not st.pending


# ----- 잃기 -----
def test_dying_with_the_blades_loses_them():
    fresh()
    meta.take_relic()
    p = start_run(first=R)
    assert p.weapons[0].weapon_id == R
    assert meta.state['blades_out']
    p.death_cause = '실험체 N-03'
    meta.finish_run(p, escaped=False, zone='stage2')
    assert not meta.owns_relic(), '들고 나간 판에서 죽었는데 원형의 검이 남았다'
    assert meta.lost_in_run, '사망 결과 화면이 잃은 것을 알 수 없다'
    assert meta.state['start_first'] == 'pipe' and R not in meta.weapons_available()
    meta.load()
    assert not meta.owns_relic() and meta.state['start_first'] == 'pipe'


def test_dying_with_the_blades_in_the_second_slot_also_loses_them():
    fresh()
    meta.take_relic()
    p = start_run(first='pipe', second=R)
    meta.finish_run(p, escaped=False, zone='stage1')
    assert not meta.owns_relic() and meta.state['start_weapon'] is None


def test_quitting_the_run_loses_them_too():
    """판 포기(은신처로·타이틀로)와 게임 끄기: 판이 시작될 때 적어 둔 '들고 나감'이 지워지지 않은 채 다시 읽힌다."""
    fresh()
    meta.take_relic()
    start_run(first=R)
    meta.state.clear()                       # 게임을 끄고 다시 켰다
    meta.load()
    assert not meta.owns_relic(), '들고 나간 판을 끄고 다시 켰는데 원형의 검이 남았다'
    assert meta.lost_notice, '은신처에서 잃은 것을 알릴 표시가 없다'
    fresh()
    meta.take_relic()
    start_run(first=R)
    import play_mode                         # 일시정지 '판 포기하고 은신처로' = play_mode를 새로 연다
    play_mode.hide_cursor = lambda: None
    game_framework.stack[:] = [play_mode]
    play_mode.enter()
    assert not meta.owns_relic(), '판을 포기했는데 원형의 검이 남았다'
    assert play_mode.message and play_mode.message_time > 0, '포기한 판에서 잃은 것을 은신처에서 알리지 않았다'
    assert all(w is None or w.weapon_id != R for w in play_mode.player.weapons)


def test_dying_with_another_weapon_keeps_them():
    fresh()
    meta.take_relic()
    p = start_run(first='pipe', second='chain')
    assert not meta.state['blades_out']
    meta.finish_run(p, escaped=False, zone='stage3')
    assert meta.owns_relic() and not meta.lost_in_run
    meta.state.clear()
    meta.load()
    assert meta.owns_relic()


def test_escaping_with_the_blades_keeps_them():
    fresh()
    meta.take_relic()
    p = start_run(first=R)
    meta.finish_run(p, escaped=True, zone='stage3')
    assert meta.owns_relic() and not meta.state['blades_out'] and not meta.lost_in_run
    meta.state.clear()
    meta.load()
    assert meta.owns_relic() and meta.state['start_first'] == R


def test_leaving_the_hideout_marks_the_run():
    """출발 문을 지나는 순간(은신처 -> 구역 1) 들고 있으면 적어 둔다. 은신처에 서 있기만 해서는 적지 않는다."""
    fresh()
    meta.take_relic()
    meta.set_start_first(R)
    import play_mode
    play_mode.hide_cursor = lambda: None
    game_framework.stack[:] = [play_mode]
    play_mode.enter()
    assert play_mode.stage.name == 'hideout' and not meta.state['blades_out']
    play_mode.stage.finished = True
    game_framework.frame_time = DT
    play_mode.update()
    assert play_mode.stage.name == 'stage1'
    assert meta.state['blades_out'], '들고 출발했는데 저장에 적지 않았다'


# ----- 판 안에서는 나오지 않는다 -----
def test_blades_never_appear_in_run_rewards_or_keeper():
    fresh()
    meta.take_relic()
    assert 'w_' + R in items.ITEMS and 'w_' + R not in items.WEAPON_ITEMS
    p = new_player()
    for seed in range(200):
        assert 'w_' + R not in items.roll_gold(random.Random(seed), 3, p)
    p.set_loadout('pipe', R)
    assert 'w_' + R not in meta.keepsake_options(p), '원형의 검을 보관인에게 맡길 수 있다'


# ----- 옛 저장 -----
def test_old_save_without_the_new_fields_loads():
    path = fresh()
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'crystals': 12, 'levels': {'hp': 1}, 'start_first': 'chain', 'start_weapon': 'pipe', 'beaten': ['heart']}, f)
    meta.state.clear()
    meta.load()
    assert meta.state['crystals'] == 12 and not meta.owns_relic() and not meta.state['blades_out']
    assert meta.state['start_first'] == 'chain' and meta.state['start_weapon'] == 'pipe'
    with open(path, 'w', encoding='utf-8') as f:            # 갖지 않은 원형의 검이 칸에 적혀 있으면(손으로 고친 저장) 무시
        json.dump({'start_first': R, 'start_weapon': R}, f)
    meta.load()
    assert meta.state['start_first'] == 'pipe' and meta.state['start_weapon'] is None
    with open(path, 'w', encoding='utf-8') as f:            # 이상한 값
        json.dump({'blades': 'yes please', 'blades_out': [1]}, f)
    meta.load()
    assert meta.owns_relic() is False


# ----- N-00이 쓰러진 뒤 -----
def _final_room():
    import play_mode
    import stage as stage_mod
    config.BOSS_INTRO = False
    play_mode.hide_cursor = lambda: None
    game_framework.stack[:] = [play_mode]
    modes = []
    game_framework.change_mode = lambda m: modes.append(m)
    game_framework.push_mode = lambda m: modes.append(m)
    play_mode.enter()
    play_mode._go_stage('stage3')
    st = play_mode.stage
    coord = stage_mod.boss_room(st)
    st.enter_room(coord, 'L')
    p = play_mode.player
    p.no_death = True
    ark = st.boss
    ark.take_damage(10 ** 6, from_x=p.x)
    _run(play_mode, p, 2.0)
    b = st.boss
    b.finish_intro()
    b.phase, b.command_done = 3, True
    b.take_damage(10 ** 7, from_x=p.x)
    assert not b.alive
    return play_mode, st, p, modes


def _run(play_mode, p, seconds):
    for _ in range(int(seconds / DT)):
        p.hp = p.max_hp
        game_framework.frame_time = DT
        play_mode.update()


def _relics():
    import relic
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, relic.Relic)]


def test_blades_stay_after_origin_falls_and_the_ending_waits_for_the_choice():
    import ending_mode
    import origin
    import relic
    import relic_mode
    fresh()
    play_mode, st, p, modes = _final_room()
    assert len(_relics()) == 1, 'N-00이 쓰러진 뒤 검이 남지 않았다'
    _run(play_mode, p, origin.DEATH_SCENE + 6.0)
    assert not [m for m in modes if m is ending_mode], '검을 고르기 전에 엔딩으로 넘어갔다'
    assert play_mode.clear_notice == 0.0
    r = _relics()[0]
    p.x, p.y = r.x, r.floor_y                  # 다가가서 상호작용
    p.interact_pressed = True
    _run(play_mode, p, 0.1)
    assert modes and modes[-1] is relic_mode, '상호작용으로 고르기 창이 열리지 않았다'
    assert [row[0] for row in relic_mode.rows()] == [relic_mode.TAKE, relic_mode.LEAVE]
    relic_mode.relic = r
    relic_mode.act(0)
    assert meta.owns_relic()
    _run(play_mode, p, 9.0)
    assert modes[-1] is ending_mode and ending_mode.result == 'clear', '고른 뒤 엔딩으로 가지 않았다'
    assert not _relics(), '고른 뒤에도 검이 남았다'
    assert isinstance(r, relic.Relic)


def test_no_blades_remain_when_already_owned():
    import ending_mode
    import origin
    fresh()
    meta.take_relic()
    play_mode, st, p, modes = _final_room()
    assert not _relics(), '이미 가지고 있는데 검이 또 남았다'
    _run(play_mode, p, origin.DEATH_SCENE + 9.0)
    assert modes and modes[-1] is ending_mode, '이미 가졌을 때 지금 흐름(엔딩)대로 가지 않았다'


def test_death_screen_names_the_lost_blades():
    import ending_mode
    fresh()
    meta.take_relic()
    p = start_run(first=R)
    import play_mode
    play_mode.player = p
    play_mode.stage = None
    p.death_cause = '실험체 N-07'
    ending_mode.result = 'dead'
    ending_mode.enter()
    rows = dict(ending_mode.summary)
    assert rows.get(ending_mode.LOST_ROW) == items.ITEMS['w_' + R]['name'], '사망 결과 화면에 잃은 원형의 검이 없다'


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
