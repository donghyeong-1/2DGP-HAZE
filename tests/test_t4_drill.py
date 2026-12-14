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
    texts = [drill.FINISH_TITLE, drill.FINISH_LINE, drill.FINISH_AGAIN, drill.PICKUP_DESC, drill.SKIP_LABEL,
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
        assert drill.key_labels(steps['reload'][2]) == [drill.PAD_RELOAD]  # 겨누는 R스틱과 헷갈리지 않게 '누르기'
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


# ----- T4-fix (12/15): 사용자 "약한 곳 모두 수정" -----
def goto(d, sid):
    while d.step_id() != sid:
        d.next_step()


class no_canvas:
    """창 없이 그리기 함수를 돌린다: 글자·판·그림을 그리지 않고 글자와 판의 불투명도만 적어 둔다."""
    def __enter__(self):
        import assets
        import hud_kit
        import mist_menu
        from types import SimpleNamespace
        self.texts, self.alphas = [], []
        self.saved = [(assets, n, getattr(assets, n)) for n in ('text_width', 'draw_rect_color', 'image', 'draw_image')]
        self.saved += [(hud_kit, n, getattr(hud_kit, n)) for n in ('text', 'hud_panel', 'keycap')]
        self.saved += [(mist_menu, n, getattr(mist_menu, n)) for n in ('frame', 'keycap')]
        assets.text_width = lambda s, small=False, *a, **k: 10 * len(s)
        assets.draw_rect_color = lambda *a, **k: None
        assets.image = lambda *a, **k: SimpleNamespace(w=32, h=32)
        assets.draw_image = lambda *a, **k: None
        hud_kit.text = lambda x, y, s, *a, **k: self.texts.append(s)
        hud_kit.hud_panel = lambda kind, x, y, w, h, tone='line', alpha=hud_kit.HUD_WELL_ALPHA: self.alphas.append(alpha)
        hud_kit.keycap = mist_menu.keycap = lambda x, y, label, *a, **k: self.texts.append(label) or 40
        mist_menu.frame = lambda *a, **k: None
        return self

    def __exit__(self, *exc):
        for mod, n, f in self.saved:
            setattr(mod, n, f)


def test_wrong_inputs_never_advance():
    """단계마다 틀린 조작(다른 키, 너무 일찍 뗌, 허수아비가 없는 쪽으로 공격)으로는 칸이 차지 않는다."""
    p, bot = start()
    d = drill.current
    player = p.player

    def away():                                           # 허수아비 반대쪽(왼쪽 빈 곳)을 겨눈다 (다음 프레임에 들어간다)
        bot.aim = (player.x - 500, player.y + 60)
        bot.frame(1)

    goto(d, 'jump')
    bot.tap('jump', frames=3, after=40)                   # 짧게 한 번: 높이도 2단도 아니다
    bot.land()
    assert not d.got, d.got
    goto(d, 'dash')
    bot.walk_to(bot.dummy_x() - 170)
    bot.aim = (player.x - 400, player.y + 60)
    bot.frame(1)                                          # 겨눈 곳은 다음 프레임에 들어간다
    bot.tap('dash', frames=2, after=30)                   # 허수아비 반대쪽으로 대시
    bot.walk_to(bot.dummy_x() - 600)
    bot.aim = (player.x + 400, player.y + 60)
    bot.frame(1)
    bot.tap('dash', frames=2, after=30)                   # 너무 멀리서: 닿기 전에 멈춘다
    assert not d.got, d.got
    goto(d, 'attack')
    bot.walk_to(bot.dummy_x() - 110)
    away()
    for _ in range(4):
        bot.click(hold=3, after=30)
    assert not d.got, d.got
    goto(d, 'combo')
    bot.click(hold=3, after=40)
    bot.click(hold=8, after=40)                           # 차징이 차기 전에 뗐다
    assert not d.got, d.got
    goto(d, 'air')
    bot.click(hold=3, after=30)                           # 땅에서 친다
    assert not d.got, d.got
    goto(d, 'enhance')
    bot.walk_to(bot.dummy_x() - 110)
    bot.aim = (bot.dummy_x(), player.y + 60)
    bot.click(hold=3, after=30)                           # 강화 없이 친다
    assert not d.got, d.got
    away()
    bot.tap('enhance', frames=2, after=6)
    bot.click(hold=3, after=40)                           # 강화한 공격이 허공으로
    assert d.got == {'enh_use'}, d.got
    goto(d, 'swap')
    bot.tap('weapon1', frames=2, after=20)                # 이미 든 칸
    bot.tap('reload', frames=2, after=20)
    assert not d.got, d.got
    bot.tap('weapon2', frames=2, after=20)
    assert bot.wait_step('swap', 120) and d.step_id() == 'reload'
    away()
    for _ in range(4):                                    # 다 쏴서 저절로 장전되는 것은 장전 키가 아니다
        bot.click(hold=2, after=14)
    bot.frame(10)
    assert not d.got, d.got
    bot.frame(int(60 * 2.5))                              # 저절로 장전이 끝나 탄창이 가득해도 장전 키로 넘길 수 있다
    bot.tap('reload', frames=2, after=10)
    assert bot.wait_step('reload', 120), d.got
    assert d.step_id() == 'potion'
    bot.tap('interact', frames=2, after=20)
    bot.tap('jump', frames=2, after=20)
    bot.land()
    assert not d.got, d.got
    goto(d, 'pickup')
    bot.tap('interact', frames=2, after=20)               # 진열대에서 멀리
    assert not d.got, d.got


def test_enhance_step_refills_gauge():
    """강화를 헛되이 써서 게이지가 비용보다 적어져도 다시 채워 준다 (막히지 않는다)."""
    import config
    import practice
    p, _bot = start()
    d = drill.current
    goto(d, 'enhance')
    practice.set_gauge(p.player, config.ENHANCE_COST - 5)
    _bot.frame(3)
    assert p.player.gauge.value >= config.ENHANCE_COST


def test_step_clear_sound_and_mark():
    """단계의 칸이 다 차면 확인 소리가 한 번 나고, 카드에 '완료' 표시가 뜬다."""
    import assets
    played = []
    real = assets.play_sound
    assets.play_sound = lambda name, *a, **k: played.append(name)
    try:
        _p, bot = start()
        d = drill.current
        bot.do_move()
        assert d.cleared()
        assert played.count(drill.CLEAR_SOUND) == 1, played
        assert d.lines()[0].endswith(drill.CLEAR_MARK)
        assert bot.wait_step('move', 120)
        assert not d.cleared()
    finally:
        assets.play_sound = real


def test_card_is_opaque():
    """안내 카드의 바탕은 불투명 (뒤의 배경·이펙트가 비치지 않는다)."""
    _p, _bot = start()
    with no_canvas() as c:
        drill.current.draw()
    assert c.alphas and c.alphas[0] == 1.0, c.alphas


def test_pickup_text_fits_drill():
    """줍기 단계의 진열대·얻은 띠에 '(정비방 전용)' 같은 다른 방 꼬리말이 나오지 않는다."""
    import play_mode
    p, bot = start()
    d = drill.current
    goto(d, 'pickup')
    ped = d.pedestal
    bot.walk_to(ped.x)
    with no_canvas() as c:
        ped.draw()
    assert c.texts and not any('정비방' in t for t in c.texts), c.texts
    got = []
    real_pick = play_mode._on_pickup
    p.stage.on_pickup = lambda item_id, text: got.append(text)
    try:
        bot.tap('interact', frames=2, after=10)
    finally:
        p.stage.on_pickup = real_pick
    assert got and '정비방' not in got[0], got


def test_texts_follow_tone_rule():
    """설명 줄은 '~니다', 다시 짚는 줄은 '~세요' 또는 '~니다'로 끝난다 (DECISIONS 문구 말투 규칙)."""
    for s in drill.STEPS:
        assert s[3].endswith('니다'), s[3]
        assert s[4].endswith(('세요', '니다')), s[4]


def test_finish_says_where_to_replay():
    """마침 카드에 다시 하는 곳(타이틀·연습 메뉴)을 한 줄로 알린다."""
    assert '조작 익히기' in drill.FINISH_AGAIN and len(drill.FINISH_AGAIN) <= drill.TEXT_MAX
    _p, _bot = start()
    d = drill.current
    d.finish()
    with no_canvas() as c:
        d.draw()
    assert drill.FINISH_AGAIN in c.texts and drill.FINISH_TITLE in c.texts, c.texts


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_') and callable(f)]
    for name, fn in tests:
        fn()
        print('통과', name)
    print(f'{len(tests)}개 통과')
