"""O3-fix (2026-12-09) N-00 원형 손질 테스트 (창 없이). 실행: python tests/test_o3_fix.py

1. 쓰러진 뒤의 흐름: 아크 처치 -> N-00 등장 -> 처치 -> 엔딩. 지휘 검토: N-00의 마지막 말 위에 일반 방의 "방 클리어 / 열린 문으로
   이동하세요"가 겹쳤다. 그리고 보스 방은 문이 아니라 2.5초 뒤 저절로 엔딩으로 가서, 몸이 사라지는 5초 장면이 잘렸다.
   고친 뒤: 쓰러지는 장면(origin.DEATH_SCENE초)이 끝날 때까지 안내도 엔딩도 없다. 끝나면 최종 보스용 한 줄을 띄우고 엔딩으로 간다.
   아크가 쓰러지고 N-00이 내려오는 동안에도 방 클리어 안내는 없다.
2. 움직이는 빛(L2): N-00의 무거운 기술 시트가 진홍 번쩍임으로 등록되어 있다.
3. 예고는 구운 시트로 그린다 (작은 점 draw_dot을 늘어놓지 않는다).
사용자의 실제 저장·설정 파일은 열지 않는다: options.PATH·meta.PATH를 임시 경로로 바꾼다.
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

import config  # noqa: E402
import game_framework  # noqa: E402

DT = 1 / 60


def _final_room():
    """play_mode로 판을 열고 탑(stage3)의 끝 방(아크 -> N-00)에 들어간다. 엔딩으로 가는 것은 기록만 한다."""
    import play_mode
    import stage as stage_mod
    config.BOSS_INTRO = False
    play_mode.hide_cursor = lambda: None
    game_framework.stack[:] = [play_mode]
    modes = []
    game_framework.change_mode = lambda m: modes.append(m)
    play_mode.enter()
    play_mode._go_stage('stage3')
    st = play_mode.stage
    coord = stage_mod.boss_room(st)
    assert st.layout[coord].get('final') == 'origin'
    st.enter_room(coord, 'L')
    p = play_mode.player
    p.no_death = True
    return play_mode, st, p, modes


def _run(play_mode, p, seconds, watch=None):
    """실제 프레임으로 seconds초 돌린다 (주인공은 맞아도 버틴다). watch(t)가 False를 돌려주면 멈추고 그 시각을 돌려준다."""
    n = int(seconds / DT)
    for i in range(n):
        p.hp = p.max_hp
        game_framework.frame_time = DT
        play_mode.update()
        if watch is not None and watch(i * DT) is False:
            return i * DT
    return None


def test_final_boss_death_scene_is_not_covered_by_clear_notice_and_not_cut():
    import origin
    import relic
    relic.ENABLED = False      # W1: 원형의 검이 남지 않는 경우 (이미 가진 판). 검이 남아 고르기를 기다리는 흐름은 tests/test_w1_relic.py
    try:
        _death_scene_flow(origin)
    finally:
        relic.ENABLED = True


def _death_scene_flow(origin):
    play_mode, st, p, modes = _final_room()
    ark = st.boss
    ark.take_damage(10 ** 6, from_x=p.x)
    seen = []
    _run(play_mode, p, 2.0, lambda t: seen.append(play_mode.clear_notice))     # N-00이 내려오는 동안
    assert isinstance(st.boss, origin.Origin)
    assert max(seen) == 0.0, '아크가 쓰러지고 N-00이 내려오는 동안 방 클리어 안내가 떴다'
    b = st.boss
    b.finish_intro()
    b.phase, b.command_done = 3, True
    b.take_damage(10 ** 7, from_x=p.x)
    assert not b.alive

    def during(t):
        if b.dead_time >= origin.DEATH_SCENE - 0.05:
            return False
        assert play_mode.clear_notice == 0.0, f'쓰러지는 장면 {b.dead_time:.2f}초에 방 클리어 안내가 떴다'
        assert not modes, f'쓰러지는 장면 {b.dead_time:.2f}초에 엔딩으로 넘어갔다 (장면이 잘림)'
    assert _run(play_mode, p, origin.DEATH_SCENE + 3.0, during) is not None
    shown = []
    _run(play_mode, p, 1.0, lambda t: shown.append((play_mode.clear_notice, play_mode.clear_title, play_mode.clear_hint)))
    notice = [s for s in shown if s[0] > 0]
    assert notice, '쓰러지는 장면이 끝난 뒤 안내가 없다'
    assert notice[0][1] == play_mode.FINAL_CLEAR_TITLE and notice[0][2] == play_mode.FINAL_CLEAR_HINT
    _run(play_mode, p, 6.0, lambda t: False if modes else None)
    import ending_mode
    assert modes and modes[0] is ending_mode and ending_mode.result == 'clear', '장면이 끝난 뒤 엔딩으로 가지 않았다'


def test_ordinary_room_clear_keeps_plain_notice():
    import play_mode
    play_mode.hide_cursor = lambda: None
    game_framework.stack[:] = [play_mode]
    play_mode.enter()
    play_mode._on_room_cleared(play_mode.stage)
    assert play_mode.clear_notice > 0 and play_mode.clear_title == '방 클리어' and play_mode.clear_hint is None


def test_heavy_origin_sheets_flash_crimson():
    import light
    import origin
    for name in ('origin-burst', 'origin-great-impact', 'origin-meteor-impact', 'origin-phase', 'origin-death'):
        assert name in light.SHEET_FLASH, name
        r, life, color = light.SHEET_FLASH[name]
        assert color == origin.LIGHT_COLOR, name               # 진홍 (청록·흰 번쩍임이 아니다)
    assert light.SHEET_FLASH['origin-burst'][0] == 700 and light.SHEET_FLASH['origin-death'][0] == 700
    red, green, blue = origin.LIGHT_COLOR
    assert red > 200 and green < 90 and blue < 140


def test_origin_flash_follows_reduce_flash():
    import light
    light.clear()
    config.DYN_LIGHT = True
    options.reduce_flash = True
    light.on_sheet('origin-burst', 100, 100)
    assert not light.flashes
    options.reduce_flash = False
    light.on_sheet('origin-burst', 100, 100)
    assert len(light.flashes) == 1
    light.clear()


def test_telegraphs_are_baked_sheets_not_dots():
    """N1 (2026-12-11)에 예고 시트를 n1-*로 바꿨다 (판정 그대로의 면, 세 박자: src/warn_fx.py, tools/fx_n1.py)."""
    import inspect
    import origin
    import warn_fx
    src = inspect.getsource(origin.Origin._draw_telegraphs)
    assert 'draw_dot' not in src and 'draw_rect' not in inspect.getsource(warn_fx)
    for name in ('n1-prison-warn', 'n1-burst-warn', 'n1-fan-warn', 'n1-charge'):
        assert name in src and name in origin.FX
        assert os.path.exists(os.path.join(ROOT, 'assets', 'effects', name + '.png')), name
    assert 'draw_line' in src and 'draw_column' in src
    import effects
    info = effects.sheet_info('n1-aim')
    assert info['variants'] == info['directions'] == 128


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
