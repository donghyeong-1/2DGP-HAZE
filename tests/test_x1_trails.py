"""X1 (2026-12-15) 보스방에 들어갈 때 잔상이 남는 버그 (창 없이). 실행: python tests/test_x1_trails.py

사용자 (12/15) "대쉬를 쓰면서 들어가거나 최종보스 무기를 가지고 보스방 들어가면 잔상이 막 남아있는 버그".
재현(tools/x1_shots.py, 창): 보스방 앞 방에서 문으로 대시하며 들어가면 등장씬 내내 대시 잔상 8개가 앞 방 좌표에 얼어 있었고,
원형의 검을 들고 들어가면 여섯 자루가 앞 방에서 서 있던 자리(새 방에서 1100~2800px 떨어진 곳)에 떠 있었다.
원인: (1) 방을 옮길 때 대시 잔상을 지우지 않았다. (2) 원형의 검은 플레이어를 새 방 입구에 놓기 전에 제자리로 돌아갔다
(Stage.enter_room이 on_room_change를 _place_player보다 먼저 부른다). (3) 등장씬·컷인 동안 world가 멈춰 잔상이 늙지 않았다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import math  # noqa: E402

import boss_intro as bi  # noqa: E402
import config  # noqa: E402
import effects  # noqa: E402
import game_framework  # noqa: E402
import game_world  # noqa: E402
import zone_card  # noqa: E402
from player import Player  # noqa: E402

DT = 1 / 60


def _boss_stage(name='stage2', weapon=None):
    """보스방 바로 앞 방(깬 것으로)에 서 있는 실제 Stage와 play_mode."""
    import play_mode
    import stage as stage_mod
    game_world.clear()
    effects.reset()
    bi.reset_all()
    zone_card.freezing = zone_card.showing = False
    p = Player(0, 0, None)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    st = stage_mod.Stage(p, name=name, seed=1)
    st.start()
    if weapon:
        p.give_weapon(weapon)
    card = zone_card.ZoneCard(st)
    intro = bi.BossIntro(st, p, card)
    game_world.add_object(card, game_world.LAYER_UI)
    game_world.add_object(intro, game_world.LAYER_UI)
    boss_c = stage_mod.boss_room(st)
    before = st.neighbour(boss_c, 'L')
    st.cleared.add(before)
    st.enter_room(before, None)
    play_mode.stage, play_mode.player, play_mode.room = st, p, st.room
    game_framework.frame_time = DT
    zone_card.freezing = zone_card.showing = False
    return st, p, intro, boss_c


def _walk_in(st, p, boss_c, dash=False, attack=False):
    """오른쪽 문으로 걸어(대시해) 보스방에 들어가 등장씬이 멈출 때까지."""
    import play_mode
    p.x = st.room.width - config.TILE * 4.5
    p.y = st.room.door_center('R')[1]
    p.face_dir = 1
    p.mouse_x, p.mouse_y = p.x + 400, p.y + 60
    p.right = True
    for _ in range(int(6 / DT)):
        p.mouse_x, p.mouse_y = p.x + 400, p.y + 60
        p.hp = p.max_hp
        if dash and st.coord != boss_c and st.room.width - p.x < 330 and p.state != 'DASH':
            p.request_dash()
        if attack and st.coord != boss_c and st.room.width - p.x < 300 and attack is True:
            p._try_attack()
            attack = 'done'
        zone_card.freezing = False
        play_mode.update()
        if bi.freezing:
            break
    p.right = False
    assert st.coord == boss_c and bi.freezing, '보스방에 들어가 등장씬이 시작됐다'


def _run_frozen(seconds):
    import play_mode
    for _ in range(int(seconds / DT)):
        play_mode.update()


def _blades_off(p):
    rig = p.weapon.rig
    return max(math.hypot(b.x - rig.slot(b.i)[0], b.y - rig.slot(b.i)[1]) for b in rig.blades)


def test_dash_into_boss_room_leaves_no_frozen_afterimages():
    st, p, intro, boss_c = _boss_stage()
    _walk_in(st, p, boss_c, dash=True)
    w = st.room.width
    assert all(0 <= g[0] <= w for g in p.afterimages), '앞 방 좌표의 잔상이 새 방에 남지 않는다'
    _run_frozen(config.AFTERIMAGE_LIFE + 0.1)
    assert bi.freezing, '아직 등장씬 중'
    assert p.afterimages == [], f'등장씬이 도는 동안 잔상은 수명대로 사라진다 (남은 {len(p.afterimages)})'
    game_world.clear()


def test_room_change_clears_dash_afterimages():
    st, p, intro, boss_c = _boss_stage()
    p.afterimages.append([p.x, p.y, 1, config.AFTERIMAGE_LIFE, ('n09_idle', 1)])
    st.enter_room(boss_c, 'L')
    assert p.afterimages == [], '방을 옮기면 앞 방의 대시 잔상을 지운다'
    game_world.clear()


def test_blades_wait_at_the_new_door_during_the_intro():
    st, p, intro, boss_c = _boss_stage(weapon='blades')
    _walk_in(st, p, boss_c)
    off = _blades_off(p)
    assert off < 40, f'원형의 검은 새 방 입구의 주인공 둘레에 떠 있다 (가장 먼 검 {off:.0f}px)'
    _run_frozen(0.8)
    assert _blades_off(p) < 40
    game_world.clear()


def test_thrown_blades_come_home_at_the_new_door_and_ghosts_fade():
    st, p, intro, boss_c = _boss_stage(weapon='blades')
    _walk_in(st, p, boss_c, attack=True)
    assert _blades_off(p) < 40, '날아가던 검도 새 방 입구의 주인공 둘레로'
    rig = p.weapon.rig
    for b in rig.blades:                                         # 멈춘 동안 검 잔상·스미어가 남아 있었다면 수명대로 사라진다
        b.ghosts.append([b.x, b.y, 0.0, 0.0])
        b.smear = 0.08
    _run_frozen(0.4)
    assert all(not b.ghosts and b.smear == 0 for b in rig.blades), '등장씬 동안 검 잔상·스미어도 사라진다'
    game_world.clear()


def test_fight_afterimage_life_is_unchanged():
    """싸움 중의 대시 잔상 수명·간격은 그대로 (config 값)."""
    assert config.AFTERIMAGE_LIFE == 0.30 and config.AFTERIMAGE_INTERVAL == 0.016
    st, p, intro, boss_c = _boss_stage()
    p.afterimages.append([p.x, p.y, 1, config.AFTERIMAGE_LIFE, ('n09_idle', 1)])
    p._update_afterimages(0.1)
    assert abs(p.afterimages[0][3] - (config.AFTERIMAGE_LIFE - 0.1)) < 1e-9
    game_world.clear()


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
