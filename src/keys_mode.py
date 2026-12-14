"""키 설정 창 (U3, 2026-12-14: 키보드 그림). 설정 > 키 설정, 일시정지 > 조작 보기에서 위에 쌓아 연다.

사용자(12/14): "키 설정할 때 키보드를 보여주면서 해당 키가 무엇을 의미하는지 보여주자 그리고 그걸 드래그 해서
다른 키 위로 옮기면 해당 키가 설정이되는".
- 화면에 실제 배치의 키보드(keyboard_board)와 마우스를 그린다. 동작이 걸린 키에는 동작 표식(작은 그림 + 짧은 이름)을
  묶음 색(이동·전투·무기·그 밖)으로 얹고, 게임이 직접 쓰는 키(Esc·F1~F9)는 '고정'으로 자물쇠를 단다.
- 표식을 끌어 다른 키에 놓으면 그 키로 바뀐다. 다른 동작이 쓰던 키면 맞바뀐다(keybinds.bind 그대로). 놓기 전에 미리 보인다.
  판 밖에 놓으면 취소. 아래 동작 목록에서 빈 키로 끌면 보조 키, '비우기' 칸에 놓으면 보조 키를 비운다.
- 마우스 없이: W A S D·방향키로 옮기고 Enter로 집고 Enter로 놓고 Esc로 취소. 집은 채 다른 키를 누르면 그 키로 바로
  지정한다(예전 방식: 그림에 없는 키도). 집지 않았을 때 키를 누르면 그 키로 커서가 간다(무엇을 하는 키인지 보려고).
- 마지막 장치가 게임패드면 오른쪽에 패드 배치를 읽기 전용으로 보인다.
마우스 클릭은 누르고 끌어 떼거나, 눌렀다 떼어 집은 뒤 놓을 키를 다시 누른다.
"""
from pico2d import (SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_MOUSEMOTION, SDL_QUIT, SDLK_BACKSPACE,
                    SDLK_DELETE, SDLK_DOWN, SDLK_ESCAPE, SDLK_KP_ENTER, SDLK_LEFT, SDLK_RETURN, SDLK_RIGHT, SDLK_SPACE,
                    SDLK_UP, SDLK_a, SDLK_d, SDLK_s, SDLK_w, clear_canvas, get_events, update_canvas)

import assets
import config
import game_framework
import hud_kit as kit
import keybinds
import keyboard_board as kb
import mist_menu as mm

W, H = config.SCREEN_W, config.SCREEN_H
# 묶음 색 (흰 그림에 곱한다). 경고 노랑은 쓰지 않는다
COLORS = {'move': (110, 196, 255), 'combat': (255, 128, 168), 'weapon': (186, 150, 255), 'etc': (150, 236, 190),
          'fixed': (112, 120, 128)}
EMPTY_RIM = (58, 74, 80)          # 동작이 없는 키
OS_RIM = (40, 48, 54)             # 운영체제 키
DENY = (168, 66, 80)              # 끄는 중 못 놓는 키 (자물쇠와 함께)
FIXED_SHORT = {'일시정지': '정지', '개발용': '개발', '넘기기': '넘김'}   # 1u 키에 들어가게 (설명 칸에는 원래 이름)
LABEL_ON, LABEL_OFF, LABEL_FIXED = (196, 232, 216), (96, 124, 126), (120, 128, 136)

LIST_Y, CHIP_W, CHIP_H, CHIP_GAP = 300, 112, 52, 10           # 아래 동작 목록
CLEAR_W = 150
DESC_X, DESC_Y = kb.X0, 132                                   # 설명 칸 (왼쪽 아래)
RCOL = kb.RIGHT + 60                                          # 오른쪽 기둥 (마우스·묶음·패드)
MOUSE_X, MOUSE_Y = RCOL + 6, 740
BUTTONS = (kit.Button('defaults', '기본값으로', 1360, 150, 240, 56), kit.Button('back', '돌아가기', 1620, 150, 240, 56))
BOUNCE_T, GLOW_T, MSG_T = 0.22, 0.8, 4.0
NAV = {SDLK_w: (0, 1), SDLK_UP: (0, 1), SDLK_s: (0, -1), SDLK_DOWN: (0, -1),
       SDLK_a: (-1, 0), SDLK_LEFT: (-1, 0), SDLK_d: (1, 0), SDLK_RIGHT: (1, 0)}
ENTER = (SDLK_RETURN, SDLK_KP_ENTER)

focus = SDLK_a                 # 커서 자리: 키 코드 / 'list:<동작>' / 'clear' / 'btn:<키>' / 'mouse:<자리>'
pointer = None                 # 마우스 아래 자리 (판 밖이면 None)
use_pointer = False            # 마지막 입력이 마우스인가 (놓을 자리를 마우스로 정한다)
mouse_xy = (0, 0)
listening = None               # 집은 표식 (동작, 칸). 칸 None = 동작 목록에서 집은 것 (보조 키를 만든다)
dragging = False               # 마우스 단추를 누른 채 끄는 중
drag_from = None
message = ''
message_left = 0.0
bounce = {}                    # 키 코드 -> 남은 시간: 놓인 키가 눌렸다 올라온다
glow = {}                      # 키 코드 -> 남은 시간: 맞바뀐 두 키가 잠깐 밝다
_under = None


def enter():
    global focus, pointer, use_pointer, listening, dragging, drag_from, message, message_left, _under
    focus = keybinds.keys('left')[0] if keybinds.keys('left')[0] in kb.BY_CODE else SDLK_a
    pointer, use_pointer, listening, dragging, drag_from = None, False, None, False, None
    message, message_left = '', 0.0
    bounce.clear()
    glow.clear()
    _under = game_framework.stack[-2] if len(game_framework.stack) >= 2 else None


def exit():
    pass


def pause():
    pass


def resume():
    pass


# ----- 자리 -----
def list_rect(action):
    i = keybinds.IDS.index(action)
    return kb.X0 + i * (CHIP_W + CHIP_GAP), LIST_Y, CHIP_W, CHIP_H


def clear_rect():
    n = len(keybinds.IDS)
    return kb.X0 + n * (CHIP_W + CHIP_GAP) + 20, LIST_Y, CLEAR_W, CHIP_H


MOUSE_ROWS = {'left': 832, 'right': 794, 'move': 756}         # 마우스 옆 설명 줄 (글자 가운데 y)


def mouse_rect(part):
    return RCOL + 92, MOUSE_ROWS[part] - 18, 190, 36


def rects():
    """커서가 갈 수 있는 모든 자리 {이름: (x, y, w, h)}."""
    out = {k.code: (k.x, k.y, k.w, k.h) for k in kb.KEYS}
    for a in keybinds.IDS:
        out[f'list:{a}'] = list_rect(a)
    out['clear'] = clear_rect()
    for b in BUTTONS:
        out[f'btn:{b.key}'] = (b.x, b.y, b.w, b.h)
    for part in MOUSE_ROWS:
        out[f'mouse:{part}'] = mouse_rect(part)
    return out


def _center(r):
    x, y, w, h = r
    return x + w // 2, y + h // 2


def list_rect_center(action):
    return _center(list_rect(action))


def clear_rect_center():
    return _center(clear_rect())


def button_center(key):
    b = next(b for b in BUTTONS if b.key == key)
    return b.x + b.w // 2, b.y + b.h // 2


def name_at(mx, my):
    for name, (x, y, w, h) in rects().items():
        if x <= mx < x + w and y <= my < y + h:
            return name
    return None


def hover_target():
    """놓을 자리: 키 코드, 'clear', 아니면 None (판 밖 = 취소)."""
    name = pointer if use_pointer else focus
    if isinstance(name, int) or name == 'clear':
        return name
    return None


def preview():
    """집은 표식을 지금 자리에 놓으면 어떻게 되는가 (종류, 글). 집지 않았으면 None."""
    if listening is None:
        return None
    return kb.plan(listening[0], listening[1], hover_target())


# ----- 동작 -----
def _say(text):
    global message, message_left
    message, message_left = text, MSG_T


def _pick(marker, from_name):
    global listening, drag_from
    listening, drag_from = marker, from_name
    _say('')
    assets.play_sound('ui_select')


def _finish(kind, text, moved):
    """놓기 결과: 소리·움직임·글."""
    global listening, dragging, drag_from
    listening, dragging, drag_from = None, False, None
    _say(text)
    if kind in ('move', 'swap', 'add', 'clear'):
        assets.play_sound('ui_value')
        for code in moved:
            if code is not None:
                bounce[code] = BOUNCE_T
        if kind == 'swap':
            for code in moved:
                glow[code] = GLOW_T
    elif kind == 'deny':
        assets.play_sound('ui_back')
    elif kind == 'cancel':
        _say('취소했습니다')
        assets.play_sound('ui_back')


def drop_at(target):
    action, slot = listening
    _finish(*kb.drop(action, slot, target))


def press_key(key):
    """집은 표식에 키를 바로 넣는다 (예전 방식. 테스트에서도 쓴다). 처리 결과 글을 message에 남긴다.
    Esc는 취소, Backspace·Delete는 보조 칸 비우기, 고정 키는 거절. 그 밖은 판 위에 놓은 것과 같다."""
    if listening is None:
        return
    action, slot = listening
    if key == SDLK_ESCAPE:
        _finish('cancel', '', ())
        return
    if key in (SDLK_BACKSPACE, SDLK_DELETE):
        if slot == 0:
            _finish('deny', '기본 칸은 비울 수 없습니다', ())
        else:
            _finish(*kb.drop(action, slot, 'clear'))
        return
    why = kb.blocked(key)
    if why:
        name = kb.FIXED.get(key, ('', ''))[0]
        reason = {'일시정지': '일시정지', '디버그': '디버그 모드', '넘기기': '조작 익히기'}.get(name, '개발') + '용이라' if name else ''
        _finish('deny', f'{keybinds.key_name(key)} 키는 {reason} 지정할 수 없습니다' if reason else why, ())
        return
    kind, text, moved = kb.drop(action, slot, key)
    if kind == 'same':
        text = f'{keybinds.key_name(key)}: {keybinds.NAMES[action]}'
    _finish(kind, text, moved)


def _run_button(key):
    if key == 'defaults':
        keybinds.reset_defaults()
        _say('기본 키로 되돌렸습니다')
        assets.play_sound('ui_value')
        for code in kb.BY_CODE:
            if kb.marker_at(code):
                bounce[code] = BOUNCE_T
    else:
        game_framework.pop_mode()


def _activate(name):
    """커서 자리에서 Enter (집지 않았을 때)."""
    if isinstance(name, int):
        m = kb.marker_at(name)
        if m:
            _pick(m, name)
        elif kb.blocked(name):
            _say(kb.blocked(name))
            assets.play_sound('ui_back')
        else:
            _say('빈 키입니다. 표식을 집어 이 키에 놓으세요')
    elif isinstance(name, str) and name.startswith('list:'):
        _pick((name[5:], None), name)
    elif isinstance(name, str) and name.startswith('btn:'):
        _run_button(name[4:])
    elif name == 'clear':
        _say('보조 키 표식을 집어 이 칸에 놓으면 비워집니다')


def _move_focus(dx, dy):
    global focus, use_pointer
    use_pointer = False
    new = kb.neighbor(rects(), focus, dx, dy)
    if new != focus:
        focus = new
        assets.play_sound('ui_move')


def handle(event):
    """이벤트 하나 (테스트에서도 부른다)."""
    global focus, pointer, use_pointer, mouse_xy, dragging, listening
    if event.type == SDL_QUIT:
        game_framework.quit()
        return
    if event.type == SDL_MOUSEMOTION:
        mouse_xy = (event.x, H - 1 - event.y)
        pointer = name_at(*mouse_xy)
        use_pointer = True
        if pointer is not None and pointer != focus:
            focus = pointer
        return
    if event.type == SDL_MOUSEBUTTONDOWN:
        mouse_xy = (event.x, H - 1 - event.y)
        pointer = name_at(*mouse_xy)
        use_pointer = True
        if pointer is not None:
            focus = pointer
        if listening is not None:                     # 눌렀다 떼어 집은 표식: 다음 누름이 놓기 (오른쪽 단추는 취소)
            if getattr(event, 'button', 1) == 3:
                _finish('cancel', '', ())
            else:
                drop_at(hover_target())
            return
        if getattr(event, 'button', 1) != 1:
            return
        name = pointer
        if isinstance(name, int) and kb.marker_at(name):
            _pick(kb.marker_at(name), name)
            dragging = True
        elif isinstance(name, str) and name.startswith('list:'):
            _pick((name[5:], None), name)
            dragging = True
        elif name is not None:
            _activate(name)
        return
    if event.type == SDL_MOUSEBUTTONUP:
        if not dragging:
            return
        mouse_xy = (event.x, H - 1 - event.y)
        pointer = name_at(*mouse_xy)
        use_pointer = True
        dragging = False
        if pointer == drag_from:                       # 제자리에서 뗐다: 들고 있는다 (다음 누름에 놓는다)
            _say('놓을 키를 누르세요 (오른쪽 단추·Esc 취소)')
            return
        drop_at(hover_target())
        return
    if event.type != SDL_KEYDOWN:
        return
    key = event.key
    if listening is not None:
        if key in NAV:
            _move_focus(*NAV[key])
        elif key in ENTER:
            drop_at(focus if isinstance(focus, int) or focus == 'clear' else None)
        else:
            press_key(key)
        return
    if key == SDLK_ESCAPE:
        game_framework.pop_mode()
    elif key in NAV:
        _move_focus(*NAV[key])
    elif key in ENTER or key == SDLK_SPACE:
        _activate(focus)
    elif key in (SDLK_BACKSPACE, SDLK_DELETE) and isinstance(focus, int) and kb.marker_at(focus) \
            and kb.marker_at(focus)[1] == 1:
        a = kb.marker_at(focus)[0]
        _finish(*kb.drop(a, 1, 'clear'))
    elif key in kb.BY_CODE:                           # 누른 키로 커서를 옮긴다 (무엇을 하는 키인지 본다)
        focus, use_pointer = key, False
        assets.play_sound('ui_move')


def handle_events():
    top = game_framework.stack[-1] if game_framework.stack else None
    for event in get_events():
        handle(event)
        if (game_framework.stack[-1] if game_framework.stack else None) is not top:
            return                                     # 닫혔다 (남은 이벤트는 아래 화면 몫)


def update():
    global message, message_left
    dt = game_framework.frame_time
    for table in (bounce, glow):
        for code in list(table):
            table[code] -= dt
            if table[code] <= 0:
                del table[code]
    if message_left > 0:
        message_left -= dt
        if message_left <= 0:
            message = ''


# ----- 그리기 -----
def _t(x, y, s, color, small=False, center=False, right=False):
    """그림자 있는 글자 (kit.text와 같은 모양, 글자 그림을 한 번만 만든다)."""
    if right:
        x -= assets.text_width(s, small)
    kit.text_cached(x + 2, y - 2, s, kit.SHADOW, small, center)
    kit.text_cached(x, y, s, color, small, center)


def _mix(c, d, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c, d))


def _group_color(action):
    return COLORS[kb.GROUP_OF[action]]


def _icon(name, cx, y, color):
    img = assets.image(f'ui/kb_icon_{name}.png')
    assets.draw_clip_tinted(img, 0, 0, img.w, img.h, int(cx) - img.w // 2, int(y), color)


def _marker(action, cx, y, color, sub=False):
    """동작 표식: 위에 작은 그림, 아래 짧은 이름 (y는 표식 아래 끝)."""
    _icon(action, cx, y + 26, color)
    kit.text_cached(int(cx), y + 12, kb.SHORT[action], color, small=True, center=True)


def _drag_state(code):
    """끄는 중 이 키의 모습: None (끌지 않음) / 'target' / 'partner' / 'deny' / 'ok'."""
    if listening is None:
        return None
    t = hover_target()
    blocked = kb.blocked(code) is not None
    if code == t:
        return 'deny' if blocked or (preview() and preview()[0] == 'deny') else 'target'
    if t is not None and isinstance(t, int):
        kind = preview()[0] if preview() else None
        if kind == 'swap' and code in keybinds.keys(listening[0]) and \
                code == keybinds.keys(listening[0])[1 if listening[1] is None else listening[1]]:
            return 'partner'
    return 'deny' if blocked else 'ok'


def _draw_key(k):
    code = k.code
    m = kb.marker_at(code)
    fixed = code in kb.FIXED
    os_key = code in kb.OS_KEYS
    on = focus == code and not (use_pointer and pointer is None)
    st = _drag_state(code)
    held = listening is not None and drag_from == code
    press = bounce.get(code, 0) > BOUNCE_T * 0.45
    x, y, w, h = k.x, k.y, k.w, k.h
    if press:                                              # 눌렸다 올라온다: 처음 절반은 턱 없이 4px 낮게
        h -= 4
    body = 'kb_cap_down' if press else ('kb_cap_hot' if on or st == 'target' else ('kb_cap' if m else 'kb_cap_off'))
    kit.nine(f'ui/{body}.png', x, y, w, h)
    if m:
        rim = _group_color(m[0])
    elif fixed:
        rim = COLORS['fixed']
    elif os_key:
        rim = OS_RIM
    else:
        rim = EMPTY_RIM
    thick = on
    if st == 'ok':
        rim = _mix(rim, (230, 240, 236), 0.5)
    elif st == 'deny':
        rim = DENY
    elif st == 'target':
        rim, thick = _group_color(listening[0]), True
    elif st == 'partner':
        rim, thick = _group_color(m[0]) if m else rim, True
    if code in glow:
        rim = _mix(rim, (255, 255, 255), min(1.0, glow[code] / GLOW_T * 1.4))
        thick = True
    kit.nine('ui/kb_rim_thick.png' if thick else 'ui/kb_rim.png', x, y, w, h, tint=rim, center=False)
    top = y + h
    lc = LABEL_ON if m else (LABEL_FIXED if fixed else LABEL_OFF)
    if on or st == 'target':
        lc = (236, 246, 240)
    kit.text_cached(x + 10, top - 17, k.label, lc, small=True)
    cx = x + w // 2
    if m:
        color = _group_color(m[0])
        if held:
            color = _mix(color, (14, 20, 26), 0.65)        # 들어 올린 자리는 흐리게 남긴다
        _marker(m[0], cx, y + 4, color)
        if m[1] == 1:
            _icon('sub', x + w - 14, top - 22, _mix(color, (14, 20, 26), 0.25))
    elif fixed:
        _icon('lock', cx, y + 30, COLORS['fixed'])
        what = kb.FIXED[code][0]
        kit.text_cached(cx, y + 16, FIXED_SHORT.get(what, what), COLORS['fixed'], small=True, center=True)
    elif st == 'deny' or (os_key and on):
        _icon('lock', cx, y + 30, DENY if st == 'deny' else OS_RIM)


def _draw_chip(action, x, y, w, h, hot, color, label=None, icon=None):
    kit.nine('ui/kb_cap_hot.png' if hot else 'ui/kb_cap.png', x, y, w, h)
    kit.nine('ui/kb_rim_thick.png' if hot else 'ui/kb_rim.png', x, y, w, h, tint=color, center=False)
    img = assets.image(f'ui/kb_icon_{icon or action}.png')
    name = label or kb.SHORT[action]
    tw = assets.text_width(name, True)
    left = x + (w - img.w - 6 - tw) // 2
    assets.draw_clip_tinted(img, 0, 0, img.w, img.h, left, y + (h - img.h) // 2 + 2, color)
    kit.text_cached(left + img.w + 6, y + h // 2 + 1, name, color, small=True)


def _draw_list():
    _t(kb.X0, LIST_Y + CHIP_H + 26, '동작 목록', mm.PH_SOFT, small=True)
    _t(kb.X0 + 110, LIST_Y + CHIP_H + 26, '빈 키로 끌면 보조 키가 생깁니다', mm.PH_DIM_TEXT, small=True)
    for a in keybinds.IDS:
        x, y, w, h = list_rect(a)
        name = f'list:{a}'
        hot = focus == name and not (use_pointer and pointer is None)
        color = _group_color(a)
        if listening is not None and drag_from == name:
            color = _mix(color, (14, 20, 26), 0.6)
        _draw_chip(a, x, y, w, h, hot, color)
        keys = '/'.join(keybinds.key_name(k) for k in keybinds.keys(a) if k is not None)
        _t(x + w // 2, y - 16, keys, mm.PH_DIM_TEXT, small=True, center=True)
    x, y, w, h = clear_rect()
    st = None
    if listening is not None and hover_target() == 'clear':
        st = preview()[0]
    color = DENY if st == 'deny' else ((230, 240, 236) if st == 'clear' else (120, 136, 140))
    _draw_chip(None, x, y, w, h, focus == 'clear' or st is not None, color, label='비우기', icon='clear')
    _t(x + w // 2, y - 16, '보조 키만', mm.PH_DIM_TEXT, small=True, center=True)


def _draw_mouse():
    img = assets.image('ui/kb_mouse.png')
    assets.draw_image(img, MOUSE_X + img.w // 2, MOUSE_Y)
    hot = focus if isinstance(focus, str) and focus.startswith('mouse:') else None
    for side, part in (('l', 'left'), ('r', 'right')):
        tone = COLORS[dict((p, g) for p, _n, g, _d in kb.MOUSE)[part]]
        over = assets.image(f'ui/kb_mouse_{side}.png')
        c = tone if hot == f'mouse:{part}' else _mix(tone, (14, 20, 26), 0.72)
        assets.draw_clip_tinted(over, 0, 0, over.w, over.h, MOUSE_X, MOUSE_Y, c)
    for part, name, group, _d in kb.MOUSE:
        x, y, w, h = mouse_rect(part)
        on = hot == f'mouse:{part}'
        word = {'left': '좌클릭', 'right': '우클릭', 'move': '움직임'}[part]
        _icon({'left': 'attack', 'right': 'dash', 'move': 'aim'}[part], x + 8, y + 11, COLORS[group])
        _t(x + 24, y + h // 2, word, mm.PH if on else mm.PH_SOFT, small=True)
        _t(x + 24 + assets.text_width(word, True) + 10, y + h // 2, name, COLORS[group], small=True)
    _t(RCOL, 880, '마우스', mm.PH, small=True)
    _t(RCOL + 76, 880, '변경할 수 없습니다', mm.PH_DIM_TEXT, small=True)


def _draw_legend():
    y = 664
    _t(RCOL, y, '묶음', mm.PH_SOFT, small=True)
    for i, g in enumerate(('move', 'combat', 'weapon', 'etc', 'fixed')):
        ry = y - 42 - i * 36
        kit.nine('ui/kb_cap.png', RCOL, ry - 13, 26, 26)
        kit.nine('ui/kb_rim.png', RCOL, ry - 13, 26, 26, tint=COLORS[g], center=False)
        _t(RCOL + 38, ry, kb.GROUP_NAMES[g], COLORS[g], small=True)
    _t(RCOL + 100, y - 42 - 4 * 36, '게임이 직접 쓰는 키', mm.PH_DIM_TEXT, small=True)
    ry = y - 42 - 5 * 36 - 6
    _icon('sub', RCOL + 13, ry - 7, mm.PH_SOFT)
    _t(RCOL + 38, ry, '보조 키', mm.PH_SOFT, small=True)


PAD_ROWS = (('L스틱', '이동', 'move'), ('A', '점프', 'move'), ('B  LT', '대시', 'move'), ('R스틱', '조준', 'etc'),
            ('X', '공격', 'combat'), ('RB  RT', '강화', 'combat'), ('LB', '교체', 'weapon'), ('Y', '사용', 'etc'),
            ('십자↑', '물약', 'combat'), ('R스틱 누르기', '장전', 'weapon'))


def _draw_pad():
    """게임패드 배치 (읽기 전용, input_device.PAD_LABELS·pause_mode.pad_controls와 같은 배치)."""
    _t(RCOL, 880, '게임패드', mm.PH, small=True)
    _t(RCOL + 100, 880, '변경할 수 없습니다', mm.PH_DIM_TEXT, small=True)
    img = assets.image('ui/kb_pad.png')
    assets.draw_image(img, RCOL + 110, 720)
    for i, (btn, name, g) in enumerate(PAD_ROWS):
        ry = 686 - i * 32
        kw = mm.keycap(RCOL, ry - 15, btn)
        _t(RCOL + kw + 10, ry, name, COLORS[g], small=True)


def _keys_text(action):
    k0, k1 = keybinds.keys(action)
    return f'기본 {keybinds.key_name(k0)}' + (f' · 보조 {keybinds.key_name(k1)}' if k1 is not None else '')


def describe(name):
    """설명 칸 세 줄: (제목, 묶음 색 또는 None, 오른쪽 글, 설명, 도움말). 테스트에서도 쓴다."""
    if isinstance(name, int):
        label = keybinds.key_name(name)
        m = kb.marker_at(name)
        note = kb.MENU_NOTES.get(name)
        if m:
            a, slot = m
            return (f'{label}  {keybinds.NAMES[a]}' + (' (보조 키)' if slot else ''), _group_color(a), _keys_text(a),
                    kb.DESC[a], (note + ' · ' if note else '') + '끌어서 다른 키에 놓으면 변경됩니다')
        if name in kb.FIXED:
            what, desc = kb.FIXED[name]
            return f'{label}  고정 · {what}', COLORS['fixed'], '', desc, '이 키에는 동작을 지정할 수 없습니다'
        if name in kb.OS_KEYS:
            return f'{label}', COLORS['fixed'], '', kb.OS_KEYS[name], ''
        return (f'{label}  빈 키', None, '', note or '동작이 없는 키입니다', '표식을 끌어 이 키에 놓으면 지정됩니다')
    if isinstance(name, str) and name.startswith('list:'):
        a = name[5:]
        return (keybinds.NAMES[a], _group_color(a), _keys_text(a), kb.DESC[a], '빈 키로 끌면 보조 키가 생깁니다')
    if name == 'clear':
        return '비우기', None, '', '보조 키 표식을 여기에 놓으면 보조 키가 비워집니다', '기본 키는 비울 수 없습니다'
    if isinstance(name, str) and name.startswith('mouse:'):
        part = name[6:]
        _p, what, g, desc = next(m for m in kb.MOUSE if m[0] == part)
        word = {'left': '좌클릭', 'right': '우클릭', 'move': '마우스 움직임'}[part]
        return f'{word}  {what}', COLORS[g], '', desc, '마우스는 변경할 수 없습니다'
    if name == 'btn:defaults':
        return '기본값으로', None, '', '모든 키를 처음 배치로 되돌립니다', ''
    if name == 'btn:back':
        return '돌아가기', None, '', '키 설정을 닫습니다 (바꾼 키는 바로 저장되었습니다)', ''
    return '', None, '', '', ''


def _draw_desc():
    if listening is not None:
        a = listening[0]
        title = f'{keybinds.NAMES[a]}  집음' + (' (보조 키 만들기)' if listening[1] is None else '')
        color, right, body = _group_color(a), _keys_text(a), kb.DESC[a]
        kind, text = preview()
        help_color = DENY if kind == 'deny' else ((230, 240, 236) if kind in ('swap', 'move', 'add', 'clear') else mm.PH_SOFT)
        help_text = text
    else:
        title, color, right, body, help_text = describe(focus)
        help_color = mm.PH_SOFT
        if message:
            help_text, help_color = message, mm.PH
    if title:
        tx = DESC_X
        if color is not None:
            kit.nine('ui/kb_cap.png', tx, DESC_Y + 90, 24, 24)
            kit.nine('ui/kb_rim.png', tx, DESC_Y + 90, 24, 24, tint=color, center=False)
            tx += 36
        _t(tx, DESC_Y + 102, title, mm.PH)
        if right:
            _t(1240, DESC_Y + 102, right, mm.PH_SOFT, small=True, right=True)
    if body:
        _t(DESC_X, DESC_Y + 62, body, mm.PH_TEXT, small=True)
    if help_text:
        _t(DESC_X, DESC_Y + 26, help_text, help_color, small=True)


def _draw_held():
    """집은 표식: 마우스면 커서를 따라오고, 키보드면 고른 키 위에 떠 있다."""
    if listening is None:
        return
    a = listening[0]
    color = _group_color(a)
    if use_pointer:
        cx, cy = mouse_xy
    else:
        r = rects().get(focus)
        if r is None:
            return
        cx, cy = r[0] + r[2] // 2, r[1] + r[3] + 30
    x, y = int(cx) // 2 * 2 - kb.CAP // 2, int(cy) // 2 * 2 - kb.CAP // 2
    assets.draw_rect_color(x + 6, y - 6, kb.CAP, kb.CAP, (0, 0, 0), 0.5)     # 들어 올린 그림자
    kit.nine('ui/kb_cap_hot.png', x, y, kb.CAP, kb.CAP)
    kit.nine('ui/kb_rim_thick.png', x, y, kb.CAP, kb.CAP, tint=color, center=False)
    _marker(a, x + kb.CAP // 2, y + 4, color)
    kind, text = preview()
    if kind == 'swap':
        short = text.split(':')[0]
        tw = assets.text_width(short, True)
        ly = y + kb.CAP + 22                                   # 집은 표식 위 (아래 키를 가리지 않게)
        mm.shade(x + kb.CAP // 2 - tw // 2 - 6, ly - 14, x + kb.CAP // 2 + tw // 2 + 6, ly + 14)
        _t(x + kb.CAP // 2, ly, short, (236, 246, 240), small=True, center=True)
    elif kind == 'deny':
        _icon('lock', x + kb.CAP - 12, y + kb.CAP - 22, DENY)


KEYS_FOOTER = [('W S', '위아래'), ('A D', '좌우'), ('Enter', '집기'), ('Esc', '돌아가기')]
HOLD_FOOTER = [('W S', '위아래'), ('A D', '좌우'), ('Enter', '놓기'), ('아무 키', '바로 지정'), ('Esc', '취소')]


def _footer():
    return HOLD_FOOTER if listening is not None else KEYS_FOOTER


def draw_board():
    import input_device
    head_y = 956
    mm.shade(kb.X0 - 12, kb.BOTTOM - 8, kb.RIGHT + 12, kb.TOP + 8, 'wide')
    mm.shade(kb.X0 - 12, DESC_Y, 1880, LIST_Y + CHIP_H + 40)
    mm.shade(RCOL - 12, 350, 1880, 900)
    mm.text_shade(kb.X0, head_y, '키 설정', big=True)
    mm.footer_shade(_footer(), raw=listening is not None)
    mm.terminal([('TOWER SURVEILLANCE // INPUT MAP', mm.PH)])
    mm.title(kb.X0, head_y, '키 설정')
    _t(kb.X0 + 180, head_y - 4, '표식을 끌어 다른 키에 놓으면 그 키로 변경됩니다', mm.PH_SOFT, small=True)
    for k in kb.KEYS:
        _draw_key(k)
    _draw_list()
    if input_device.is_pad():
        _draw_pad()
    else:
        _draw_mouse()
        _draw_legend()
    _draw_desc()
    for b in BUTTONS:
        mm.pick(b.x + b.w // 2, b.y + b.h // 2, b.label, focus == f'btn:{b.key}')
    _draw_held()
    mm.footer(_footer(), raw=listening is not None)


def draw():
    clear_canvas()
    if _under is not None and hasattr(_under, 'draw_scene'):
        kit.frozen_backdrop(_under.draw_scene)     # R1: 멈춘 게임이면 안내 카드·이름표 없이
    elif _under is not None and hasattr(_under, 'draw_frozen'):
        _under.draw_frozen()
    mm.dim(mm.scene_dim(_under) if kit.is_mist() else 1.0)
    draw_board()
    update_canvas()
