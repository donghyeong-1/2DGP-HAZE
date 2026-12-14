"""T4 (2026-12-14) 조작 익히기 (src/drill.py, 창 없이). 실행: python tests/test_t4_drill.py

사용자 (12/14): "키 알려주는 그런 튜토리얼도 없으면 추가하자."
- 연습장에서 이동부터 줍기까지 한 단계씩. 그 동작을 실제로 해야 칸이 차고, 다른 동작으로는 넘어가지 않는다.
- 언제든 건너뛸 수 있다(F2·패드 Back). 마치면 저장에 'done', 건너뛰면 'offered'. 어느 쪽이든 은신처로 돌아가고 저장된 무기는 그대로.
- 새 저장이면 타이틀 '게임 시작'에서 한 번 묻는다. 판을 해 본 저장·'처음 안내'를 끈 사람에게는 묻지 않는다.
- 키 글자는 키 설정·게임패드를 따른다. 마친 사람에게는 은신처 '조작' 안내 카드를 띄우지 않는다.
사용자의 실제 저장·설정 파일은 열지 않는다 (tools/drill_bot.fresh_play가 임시 폴더를 쓴다).
"""
import os
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')

import drill_bot  # noqa: E402

pm = drill_bot.fresh_play(start_drill=False)          # 임시 log·설정·저장 경로를 먼저 잡는다

import drill  # noqa: E402
import game_framework  # noqa: E402
import input_device  # noqa: E402
import keybinds  # noqa: E402
import meta  # noqa: E402
import options  # noqa: E402


def fresh_save(**fields):
    meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
    meta.reset()
    meta.state.update(fields)
    meta.save()


def start():
    """새 저장으로 play_mode를 열고 조작 익히기를 시작한다."""
    options.show_hints = True
    input_device.reset()
    keybinds.reset_defaults()
    p = drill_bot.fresh_play(start_drill=True)
    return p, drill_bot.Bot(p)


def test_texts_fit_one_line():
    import drill_ask_mode
    texts = [drill.FINISH_TITLE, drill.FINISH_LINE, drill.SKIP_LABEL,
             drill_ask_mode.QUESTION, drill_ask_mode.DETAIL, drill_ask_mode.LATER]
    for s in drill.STEPS:
        texts += [s[1], s[3], s[4]] + [n for _g, n in s[5]]
    for t in texts:
        assert len(t) <= drill.TEXT_MAX, t


def test_starts_in_practice_with_safe_player():
    p, _bot = start()
    d = drill.current
    assert d is not None and d.step_id() == 'move'
    assert p.stage.name == 'practice'
    assert p.player.no_death
    assert [w.weapon_id if w else None for w in p.player.weapons] == ['pipe', None]


def test_other_actions_do_not_advance():
    """이동 단계에서 점프·공격·대시만 하면 칸이 차지 않는다. 점프 단계에서 걷기만 해도 마찬가지."""
    _p, bot = start()
    d = drill.current
    bot.tap('jump', frames=20, after=40)
    bot.click(hold=3, after=30)
    bot.tap('dash', frames=2, after=30)
    assert d.step_id() == 'move' and not d.got
    bot.do_move()
    assert bot.wait_step('move', 120)
    assert d.step_id() == 'jump'
    bot.tap('right', frames=40)
    bot.click(hold=3, after=30)
    assert d.step_id() == 'jump' and not d.got


def test_remind_line_after_a_while():
    _p, bot = start()
    d = drill.current
    assert d.lines()[2] is None
    bot.frame(int(drill.REMIND_AFTER * 60) + 5)
    assert d.lines()[2] == drill.STEPS[0][4]


def test_full_run_saves_done_and_returns_to_hideout():
    fresh_save()
    loadout = (meta.state['start_first'], meta.state['start_weapon'])
    p, bot = start()
    steps = bot.run()
    assert steps == list(drill.IDS), steps
    assert drill.current is None
    assert p.stage.name == 'hideout'
    assert meta.state['drill'] == 'done'
    assert (meta.state['start_first'], meta.state['start_weapon']) == loadout       # 빌려 준 파이프·쌍권총은 저장에 남지 않는다
    assert not drill.should_offer()
    import tutorial
    assert 'move' not in tutorial.wanted(p.player, p.stage)                              # 마친 사람에게는 '조작' 카드를 띄우지 않는다


def test_skip_any_time_goes_to_hideout_and_marks_offered():
    fresh_save()
    p, bot = start()
    done = bot.run(skip_at='combo')
    assert done == ['move', 'jump', 'dash', 'attack']
    assert drill.current is None and p.stage.name == 'hideout'
    assert meta.state['drill'] == 'offered'
    assert not drill.finished_before()


def test_f2_skips():
    from pico2d import SDL_KEYDOWN, SDLK_F2
    from types import SimpleNamespace
    fresh_save()
    p, bot = start()
    import play_mode
    real = play_mode.get_events
    play_mode.get_events = lambda: [SimpleNamespace(type=SDL_KEYDOWN, key=SDLK_F2)]
    try:
        play_mode.handle_events()
    finally:
        play_mode.get_events = real
    bot.frame(2)
    assert drill.current is None and p.stage.name == 'hideout'
    assert meta.state['drill'] == 'offered'


def test_skip_does_not_undo_done():
    fresh_save(drill='done')
    drill.mark('offered')
    assert meta.state['drill'] == 'done'


def test_offer_only_to_new_saves():
    options.show_hints = True
    fresh_save()
    assert drill.should_offer()
    fresh_save(runs=1)
    assert not drill.should_offer()                       # 판을 해 본 저장
    fresh_save(drill='offered')
    assert not drill.should_offer()                       # 이미 물었다
    fresh_save()
    options.show_hints = False
    assert not drill.should_offer()                       # '처음 안내'를 껐다
    options.show_hints = True
    meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
    with open(meta.PATH, 'w', encoding='utf-8') as f:     # 조작 익히기 전에 만든 저장 (drill 칸 없음, 판 기록 있음)
        f.write('{"runs": 3, "escapes": 0}')
    meta.loaded = False
    meta.load()
    assert meta.state['drill'] is None and not drill.should_offer()


def test_title_start_asks_once():
    import drill_ask_mode
    import play_mode
    import title_mode
    assert [b.key for b in title_mode.MENU] == ['start', 'drill', 'options', 'credits', 'quit']
    calls = []
    real = (game_framework.push_mode, game_framework.change_mode, game_framework.pop_mode)
    game_framework.push_mode = lambda m: calls.append(('push', m))
    game_framework.change_mode = lambda m: calls.append(('change', m))
    game_framework.pop_mode = lambda: calls.append(('pop', None))
    try:
        options.show_hints = True
        fresh_save()
        title_mode.run('start')
        assert calls == [('push', drill_ask_mode)]
        calls.clear()
        drill_ask_mode.choose('yes')
        assert play_mode.drill_on_enter and meta.state['drill'] == 'offered'
        assert calls == [('pop', None), ('change', play_mode)]
        play_mode.drill_on_enter = False
        calls.clear()
        title_mode.run('start')                           # 두 번째부터는 묻지 않는다
        assert calls == [('change', play_mode)] and not play_mode.drill_on_enter
        fresh_save()
        calls.clear()
        title_mode.run('start')
        drill_ask_mode.choose('skip')
        assert not play_mode.drill_on_enter and meta.state['drill'] == 'offered'
        calls.clear()
        title_mode.run('drill')                           # 타이틀의 '조작 익히기'로 언제든 다시
        assert calls == [('change', play_mode)] and play_mode.drill_on_enter
    finally:
        game_framework.push_mode, game_framework.change_mode, game_framework.pop_mode = real
        play_mode.drill_on_enter = False


def test_practice_menu_row():
    import practice_mode
    assert 'drill' in practice_mode.ROWS and practice_mode.NAMES['drill'] == '조작 익히기'


def test_keys_follow_pad_and_rebinding():
    from pico2d import SDLK_k
    input_device.reset()
    keybinds.reset_defaults()
    steps = {s[0]: s for s in drill.STEPS}
    assert drill.skip_label() == 'F2'
    assert drill.key_labels(steps['dash'][2]) == [keybinds.label('dash', first=True), '우클릭']
    assert keybinds.bind('jump', 0, SDLK_k)
    assert drill.key_labels(steps['jump'][2]) == ['K']                  # 바꾼 키가 그대로 보인다
    keybinds.reset_defaults()
    input_device.use(input_device.PAD)
    try:
        assert drill.key_labels(steps['jump'][2]) == ['A']
        assert drill.key_labels(steps['attack'][2]) == ['R스틱', 'X']
        assert drill.key_labels(steps['dash'][2]) == ['B']                # 패드에는 우클릭이 없다
        assert drill.key_labels(steps['swap'][2]) == ['LB']               # LB 셋은 하나로
        assert drill.skip_label() == 'Back'
    finally:
        input_device.reset()


def test_reload_step_only_with_pistol():
    """교체 단계 뒤 쌍권총을 들고 있지 않으면 장전 단계를 건너뛴다."""
    _p, _bot = start()
    d = drill.current
    while d.step_id() != 'swap':
        d.next_step()
    d.next_step()                                         # 파이프를 든 채로
    assert d.step_id() == 'potion'


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_') and callable(f)]
    for name, fn in tests:
        fn()
        print('통과', name)
    print(f'{len(tests)}개 통과')
