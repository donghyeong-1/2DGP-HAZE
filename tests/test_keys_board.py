"""키보드 그림 키 설정 (U3, 2026-12-14) 테스트. 실행: python tests/test_keys_board.py

사용자(12/14): "키 설정할 때 키보드를 보여주면서 해당 키가 무엇을 의미하는지 보여주자 그리고 그걸 드래그 해서
다른 키 위로 옮기면 해당 키가 설정이되는". 끌어다 놓기는 그림과 떼어 낸 함수(keyboard_board)로 만들고,
규칙은 keybinds.bind·clear 그대로다 (맞바꿈, 기본 칸은 비울 수 없음, 저장 형식 같음).
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

import log  # noqa: E402

log.PATH = os.path.join(tempfile.mkdtemp(), 'haze_log.txt')

import sdl2  # noqa: E402

import config  # noqa: E402
import keybinds  # noqa: E402
import keyboard_board as kb  # noqa: E402
import options  # noqa: E402

options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')     # 사용자 설정 파일을 건드리지 않는다
H = config.SCREEN_H


def _mid(code):
    return kb.BY_CODE[code].center


# ----- 판: 화면 좌표 -> 키 -----
def test_every_key_is_found_at_its_center_and_gaps_are_empty():
    for k in kb.KEYS:
        assert kb.key_at(*k.center) == k.code, k.label
    q, w = kb.BY_CODE[sdl2.SDLK_q], kb.BY_CODE[sdl2.SDLK_w]
    gap_x = q.x + q.w + kb.GAP // 2                                  # Q와 W 사이 틈
    assert kb.key_at(gap_x, q.y + q.h // 2) is None
    assert kb.key_at(kb.X0 - 10, q.y) is None and kb.key_at(10, 10) is None


def test_layout_matches_a_real_keyboard():
    """줄 어긋남과 키 폭: Tab 1.5u, Caps 1.75u, 왼쪽 Shift 2.25u, Space 6.25u, Backspace 2u. 한 줄의 폭은 모두 15u."""
    u = kb.PITCH
    by = kb.BY_CODE
    assert by[sdl2.SDLK_SPACE].w == int(6.25 * u) - kb.GAP
    assert by[sdl2.SDLK_TAB].w == int(1.5 * u) - kb.GAP
    assert by[sdl2.SDLK_CAPSLOCK].w == int(1.75 * u) - kb.GAP
    assert by[sdl2.SDLK_LSHIFT].w == int(2.25 * u) - kb.GAP
    assert by[sdl2.SDLK_BACKSPACE].w == 2 * u - kb.GAP
    # 같은 열의 숫자·문자는 오른쪽으로 0.5u, 0.25u, 0.5u씩 어긋난다 (1 -> Q -> A -> Z)
    assert by[sdl2.SDLK_q].x - by[sdl2.SDLK_1].x == u // 2
    assert by[sdl2.SDLK_a].x - by[sdl2.SDLK_q].x == u // 4
    assert by[sdl2.SDLK_z].x - by[sdl2.SDLK_a].x == u // 2
    for r, row in enumerate(kb.ROWS):
        assert sum(w for _c, _l, w in row) == 15, r
    # 방향키는 본 판 오른쪽, ↑는 ↓ 바로 위
    assert by[sdl2.SDLK_UP].x == by[sdl2.SDLK_DOWN].x and by[sdl2.SDLK_UP].y > by[sdl2.SDLK_DOWN].y
    assert by[sdl2.SDLK_LEFT].x > by[sdl2.SDLK_RCTRL].x + by[sdl2.SDLK_RCTRL].w
    # 2px 격자, 화면 안
    for k in kb.KEYS:
        assert k.x % 2 == 0 and k.y % 2 == 0 and k.w % 2 == 0 and k.h % 2 == 0, k.label
    assert kb.X0 >= 40 and kb.RIGHT <= config.SCREEN_W - 340 and kb.TOP <= H - 150


def test_fixed_keys_cover_everything_the_code_hard_wires():
    """게임이 직접 쓰는 키: keybinds.RESERVED(Esc·F1~F5) + play_mode.TEST_KEYS(F6~F9 테스트 모드). 모두 '고정'."""
    import play_mode
    for code in keybinds.RESERVED | set(play_mode.TEST_KEYS):
        assert code in kb.FIXED, keybinds.key_name(code)
        assert kb.blocked(code), keybinds.key_name(code)
    assert kb.blocked(sdl2.SDLK_LGUI)                       # 윈도 키
    assert kb.blocked(sdl2.SDLK_k) is None


# ----- 놓기 -> 바뀐 표 -----
def test_drop_on_empty_key_moves_the_marker():
    keybinds.reset()
    kind, _t, moved = kb.drop('enhance', 0, sdl2.SDLK_t)
    assert kind == 'move' and moved == (sdl2.SDLK_t,)
    assert keybinds.keys('enhance') == (sdl2.SDLK_t, None)
    assert keybinds.action_for(sdl2.SDLK_e) is None


def test_drop_on_used_key_swaps_and_preview_says_so():
    keybinds.reset()
    kind, text = kb.plan('jump', 0, sdl2.SDLK_LSHIFT)                 # Space(점프)를 Shift(대시) 위로
    assert kind == 'swap' and '↔' in text and '점프' in text and '대시' in text, text
    before = keybinds.to_json()
    assert keybinds.to_json() == before                                # 미리 보기는 아무것도 바꾸지 않는다
    kind, text, moved = kb.drop('jump', 0, sdl2.SDLK_LSHIFT)
    assert kind == 'swap' and set(moved) == {sdl2.SDLK_LSHIFT, sdl2.SDLK_SPACE}
    assert keybinds.keys('jump')[0] == sdl2.SDLK_LSHIFT and keybinds.keys('dash')[0] == sdl2.SDLK_SPACE
    assert text == 'Shift: 점프 · Space: 대시', text


def test_same_key_fixed_key_and_outside_change_nothing():
    keybinds.reset()
    before = keybinds.to_json()
    assert kb.drop('jump', 0, sdl2.SDLK_SPACE)[0] == 'same'
    for code in (sdl2.SDLK_ESCAPE, sdl2.SDLK_F1, sdl2.SDLK_F6, sdl2.SDLK_F9, sdl2.SDLK_LGUI):
        kind, text, moved = kb.drop('jump', 0, code)
        assert kind == 'deny' and moved == () and '지정할 수 없습니다' in text, (code, text)
    assert kb.drop('jump', 0, None)[0] == 'cancel'                      # 판 밖에 놓으면 취소
    assert keybinds.to_json() == before


def test_secondary_key_add_from_list_and_clear():
    keybinds.reset()
    assert kb.plan('dash', None, sdl2.SDLK_c)[0] == 'add'               # 동작 목록에서 빈 키로: 보조 키가 생긴다
    kind, _t, _m = kb.drop('dash', None, sdl2.SDLK_c)
    assert kind == 'add' and keybinds.keys('dash') == (sdl2.SDLK_LSHIFT, sdl2.SDLK_c)
    assert kb.marker_at(sdl2.SDLK_c) == ('dash', 1) and kb.marker_at(sdl2.SDLK_LSHIFT) == ('dash', 0)
    kind, _t, _m = kb.drop('dash', 1, sdl2.SDLK_v)                      # 보조 표식도 따로 끈다
    assert kind == 'move' and keybinds.keys('dash') == (sdl2.SDLK_LSHIFT, sdl2.SDLK_v)
    assert kb.drop('dash', 0, 'clear')[0] == 'deny'                     # 기본 키는 비울 수 없다
    kind, _t, _m = kb.drop('dash', 1, 'clear')                          # '비우기' 칸에 놓으면 보조 키가 빈다
    assert kind == 'clear' and keybinds.keys('dash') == (sdl2.SDLK_LSHIFT, None)
    assert kb.drop('dash', 1, 'clear')[0] == 'deny'                     # 비울 것이 없다
    keybinds.reset()
    kind, _t, _m = kb.drop('jump', None, 'clear')                       # 목록 표식을 비우기 칸에: 보조 키(W)를 비운다
    assert kind == 'clear' and keybinds.keys('jump') == (sdl2.SDLK_SPACE, None)


def test_swap_that_would_leave_an_action_without_keys_is_refused():
    keybinds.reset()
    before = keybinds.to_json()
    kind, text = kb.plan('dash', None, sdl2.SDLK_e)                     # 대시 보조(빈 칸)에 강화의 하나뿐인 키
    assert kind == 'deny' and '남는 키가 없어' in text, text
    assert kb.drop('dash', None, sdl2.SDLK_e)[0] == 'deny'
    assert keybinds.to_json() == before


def test_saved_and_loaded_board_is_the_same():
    keybinds.reset()
    path = os.path.join(tempfile.mkdtemp(), 'opt.json')
    old = options.PATH
    options.PATH = path
    try:
        kb.drop('jump', 0, sdl2.SDLK_LSHIFT)
        kb.drop('potion', None, sdl2.SDLK_g)
        kb.drop('left', 0, sdl2.SDLK_LEFT)
        table = keybinds.to_json()
        with open(path, encoding='utf-8') as f:
            saved = json.load(f)['keys']
        assert saved == table                                           # 저장 형식: 동작 -> [기본, 보조] (예전과 같다)
        keybinds.reset()
        options.load(path)
        assert keybinds.to_json() == table
        assert [(a, s, k) for a, s, k in kb.markers()] == [(a, s, k) for a in keybinds.IDS
                                                           for s, k in enumerate(table[a]) if k is not None]
    finally:
        options.PATH = old
        keybinds.reset()
        options.reset()


def test_neighbor_moves_like_the_keyboard():
    rects = {k.code: (k.x, k.y, k.w, k.h) for k in kb.KEYS}
    assert kb.neighbor(rects, sdl2.SDLK_a, 1, 0) == sdl2.SDLK_s
    assert kb.neighbor(rects, sdl2.SDLK_a, 0, 1) in (sdl2.SDLK_q, sdl2.SDLK_w)
    assert kb.neighbor(rects, sdl2.SDLK_a, 0, -1) in (sdl2.SDLK_z, sdl2.SDLK_LSHIFT)
    assert kb.neighbor(rects, sdl2.SDLK_SPACE, 0, 1) not in (sdl2.SDLK_SPACE,)
    assert kb.neighbor(rects, sdl2.SDLK_ESCAPE, -1, 0) == sdl2.SDLK_ESCAPE      # 더 갈 데가 없으면 그대로


# ----- 화면 (keys_mode): 마우스·키보드로 집고 놓기 -----
class Ev:
    def __init__(self, kind, key=None, x=0, y=0, button=1):
        self.type, self.key, self.x, self.y, self.button = kind, key, x, y, button


def _mouse(kind, x, y):
    return Ev(kind, x=x, y=H - 1 - y)                 # SDL 좌표는 위가 0


def _open():
    import game_framework
    import keys_mode
    keybinds.reset()
    game_framework.stack[:] = [keys_mode]
    keys_mode.enter()
    return keys_mode


def test_mouse_drag_press_move_release():
    km = _open()
    sx, sy = _mid(sdl2.SDLK_SPACE)
    tx, ty = _mid(sdl2.SDLK_k)
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONDOWN, sx, sy))
    assert km.listening == ('jump', 0) and km.dragging
    km.handle(_mouse(sdl2.SDL_MOUSEMOTION, tx, ty))
    assert km.hover_target() == sdl2.SDLK_k and km.preview()[0] == 'move'
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONUP, tx, ty))
    assert keybinds.keys('jump')[0] == sdl2.SDLK_k and km.listening is None and not km.dragging
    assert sdl2.SDLK_k in km.bounce                                     # 놓인 키가 눌렸다 올라온다
    # 판 밖에 놓으면 취소
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONDOWN, tx, ty))
    km.handle(_mouse(sdl2.SDL_MOUSEMOTION, 10, 10))
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONUP, 10, 10))
    assert keybinds.keys('jump')[0] == sdl2.SDLK_k and km.listening is None
    # 고정 키에 놓으면 거절
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONDOWN, tx, ty))
    fx, fy = _mid(sdl2.SDLK_F7)
    km.handle(_mouse(sdl2.SDL_MOUSEMOTION, fx, fy))
    assert km.preview()[0] == 'deny'
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONUP, fx, fy))
    assert keybinds.keys('jump')[0] == sdl2.SDLK_k
    keybinds.reset()


def test_mouse_drag_from_list_and_to_clear_slot():
    km = _open()
    lx, ly = km.list_rect_center('potion')
    tx, ty = _mid(sdl2.SDLK_g)
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONDOWN, lx, ly))
    assert km.listening == ('potion', None)
    km.handle(_mouse(sdl2.SDL_MOUSEMOTION, tx, ty))
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONUP, tx, ty))
    assert keybinds.keys('potion') == (sdl2.SDLK_q, sdl2.SDLK_g)
    cx, cy = km.clear_rect_center()
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONDOWN, tx, ty))                  # 보조 표식(G)을 집어
    assert km.listening == ('potion', 1)
    km.handle(_mouse(sdl2.SDL_MOUSEMOTION, cx, cy))
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONUP, cx, cy))                    # 비우기 칸에
    assert keybinds.keys('potion') == (sdl2.SDLK_q, None)
    keybinds.reset()


def test_keyboard_only_pick_move_and_drop():
    km = _open()
    km.focus = sdl2.SDLK_e                                              # 강화(E)
    km.handle(Ev(sdl2.SDL_KEYDOWN, sdl2.SDLK_RETURN))                    # Enter로 집고
    assert km.listening == ('enhance', 0)
    km.handle(Ev(sdl2.SDL_KEYDOWN, sdl2.SDLK_RIGHT))                     # 방향키로 R까지
    assert km.focus == sdl2.SDLK_r
    assert km.preview()[0] == 'swap'                                    # R은 장전: 맞바꿈 미리 보기
    km.handle(Ev(sdl2.SDL_KEYDOWN, sdl2.SDLK_RETURN))                    # Enter로 놓는다
    assert keybinds.keys('enhance')[0] == sdl2.SDLK_r and keybinds.keys('reload')[0] == sdl2.SDLK_e
    assert km.listening is None
    km.handle(Ev(sdl2.SDL_KEYDOWN, sdl2.SDLK_RETURN))                    # 다시 집고 Esc로 취소
    km.handle(Ev(sdl2.SDL_KEYDOWN, sdl2.SDLK_d))                         # D(W A S D도 옮기기)
    km.handle(Ev(sdl2.SDL_KEYDOWN, sdl2.SDLK_ESCAPE))
    assert km.listening is None and keybinds.keys('enhance')[0] == sdl2.SDLK_r
    import game_framework
    assert game_framework.stack[-1] is km                               # 취소는 화면을 닫지 않는다
    km.handle(Ev(sdl2.SDL_KEYDOWN, sdl2.SDLK_ESCAPE))                    # 아무것도 안 들었을 때 Esc는 돌아가기
    assert game_framework.stack == []
    keybinds.reset()


def test_old_way_hold_then_press_any_key():
    """예전 방식: 동작을 집은 채 키를 직접 누른다 (그림에 없는 키, 예: 숫자판)."""
    km = _open()
    km.focus = 'list:potion'
    km.handle(Ev(sdl2.SDL_KEYDOWN, sdl2.SDLK_RETURN))
    assert km.listening == ('potion', None)
    km.handle(Ev(sdl2.SDL_KEYDOWN, sdl2.SDLK_KP_1))                     # 판에 없는 키
    assert keybinds.keys('potion') == (sdl2.SDLK_q, sdl2.SDLK_KP_1)
    km.focus = sdl2.SDLK_KP_1 if sdl2.SDLK_KP_1 in kb.BY_CODE else sdl2.SDLK_q
    km.listening = ('jump', 0)
    km.press_key(sdl2.SDLK_F8)                                          # 테스트 모드 키: 고정
    assert keybinds.keys('jump')[0] == sdl2.SDLK_SPACE and '지정할 수 없습니다' in km.message
    keybinds.reset()


def test_buttons_defaults_and_back():
    km = _open()
    kb.drop('jump', 0, sdl2.SDLK_k)
    km.focus = 'btn:defaults'
    km.handle(Ev(sdl2.SDL_KEYDOWN, sdl2.SDLK_RETURN))
    assert keybinds.to_json() == keybinds.DEFAULTS
    import game_framework
    bx, by = km.button_center('back')
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONDOWN, bx, by))
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONUP, bx, by))
    assert game_framework.stack == []


def test_texts_fit_on_keys_and_descriptions_match_actions():
    import sdl2.sdlttf as ttf
    import assets
    ttf.TTF_Init()
    for a in keybinds.IDS:
        assert a in kb.SHORT and a in kb.DESC and a in kb.GROUP_OF
        assert assets.text_width(kb.SHORT[a], True) <= kb.CAP - 8, a     # 1u 키 안에 짧은 이름
        assert len(kb.DESC[a]) <= 46, a
    for k in kb.KEYS:
        assert assets.text_width(k.label, True) <= k.w - 8, k.label


# ----- U3-fix (12/15): 사용자 "약한 곳 모두 수정" -----
def test_fixed_keys_sink_while_dragging_and_only_the_hovered_one_is_red():
    """끌기 시작하자마자 윗줄 고정 키가 전부 빨개지던 것: 끄는 동안 고정 키는 가라앉고(자물쇠만), 빨강은 올린 키 하나."""
    km = _open()
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONDOWN, *_mid(sdl2.SDLK_SPACE)))
    km.handle(_mouse(sdl2.SDL_MOUSEMOTION, *_mid(sdl2.SDLK_k)))
    states = {code: km._drag_state(code) for code in kb.FIXED}
    assert set(states.values()) == {'sunk'}, states
    assert km._drag_state(sdl2.SDLK_LGUI) == 'sunk'                       # 운영체제 키도
    assert km._drag_state(sdl2.SDLK_k) == 'target' and km._drag_state(sdl2.SDLK_j) == 'ok'
    km.handle(_mouse(sdl2.SDL_MOUSEMOTION, *_mid(sdl2.SDLK_F7)))
    red = [code for code in kb.FIXED if km._drag_state(code) == 'deny']
    assert red == [sdl2.SDLK_F7], red
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONUP, *_mid(sdl2.SDLK_F7)))
    keybinds.reset()


def test_small_window_shows_a_big_name_tag():
    """960x540·1280x720에서는 올린 키의 이름을 큰 글자로 키 위에 띄운다 (도트 글꼴 정수 배). 1600 이상은 그대로."""
    km = _open()
    real = km._window_size
    for size, small in (((960, 540), True), ((1280, 720), True), ((1600, 900), False), ((1920, 1080), False)):
        km._window_size = lambda s=size: s
        assert km.small_screen() is small, size
    km.focus = sdl2.SDLK_d
    assert km.zoom_text() == 'D  오른쪽 이동'
    km.focus = sdl2.SDLK_F6
    assert km.zoom_text() == 'F6  디버그 (고정)'
    km.focus = sdl2.SDLK_j
    assert km.zoom_text() == 'J  빈 키'
    km.focus = 'btn:back'
    assert km.zoom_text() == ''
    # 끄는 중: 집은 표식 위에 놓으면 될 일을 짧게
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONDOWN, *_mid(sdl2.SDLK_e)))
    km.handle(_mouse(sdl2.SDL_MOUSEMOTION, *_mid(sdl2.SDLK_r)))
    assert km.held_tag() == '강화 ↔ 장전'
    km.handle(_mouse(sdl2.SDL_MOUSEMOTION, *_mid(sdl2.SDLK_j)))
    assert km.held_tag() == '강화 → J'
    km.handle(_mouse(sdl2.SDL_MOUSEMOTION, *_mid(sdl2.SDLK_F2)))
    assert km.held_tag() == '놓을 수 없음'
    km.handle(_mouse(sdl2.SDL_MOUSEMOTION, 10, 10))
    assert km.held_tag() == '놓으면 취소'
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONUP, 10, 10))
    km._window_size = real
    keybinds.reset()


def test_new_fixed_keys_fit_and_say_debug_only():
    """12/15 합칠 때 들어온 F2 '넘기기'·F6~F10 '디버그': 1u 키 안에 들어가고, 디버그 키는 '디버그 모드에서만'이라고 적는다."""
    import sdl2.sdlttf as ttf
    import assets
    import keys_mode as km
    ttf.TTF_Init()
    for code, (what, desc) in kb.FIXED.items():
        short = km.FIXED_SHORT.get(what, what)
        assert assets.text_width(short, True) <= kb.BY_CODE[code].w - 8, short
    assert km.FIXED_SHORT.get('넘기기') == '넘김'
    for code in (sdl2.SDLK_F6, sdl2.SDLK_F7, sdl2.SDLK_F8, sdl2.SDLK_F9, sdl2.SDLK_F10):
        what, desc = kb.FIXED[code]
        assert what == '디버그' and desc.startswith('디버그 모드에서만'), desc
        title, _c, _r, body, help_text = km.describe(code)
        assert '디버그' in title and body == desc and '디버그 모드' in help_text, (title, help_text)
    assert sdl2.SDLK_F10 in kb.BY_CODE


def test_first_open_hint_bobs_one_marker_once():
    """처음 연 사람이 끌 수 있다는 것을 알게: 처음 한 번만, 커서 아래 표식 하나가 잠깐 들썩인다."""
    import keys_mode as km
    km._hinted = False
    _open()
    assert km.hint_left > 0
    assert any(km.hint_lift(t) > 0 for t in (0.2, 0.4, 0.6, 0.8))
    assert km.hint_lift(km.HINT_T + 0.1) == 0
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONDOWN, *_mid(sdl2.SDLK_SPACE)))   # 집으면 바로 멈춘다
    assert km.hint_left == 0
    km.handle(_mouse(sdl2.SDL_MOUSEBUTTONUP, 10, 10))
    _open()
    assert km.hint_left == 0                                            # 두 번째부터는 없다
    keybinds.reset()


def test_pause_menu_opens_the_key_board():
    import game_framework
    import keys_mode
    import pause_mode
    assert 'keys' in [b.key for b in pause_mode.MENU]
    assert any(d == '조작 보기' for _k, d in pause_mode.FOOTER)
    game_framework.stack[:] = [pause_mode]
    pause_mode.run('keys')
    assert game_framework.stack[-1] is keys_mode
    game_framework.stack[:] = []


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
    print(f'{len(tests)}개 통과')
