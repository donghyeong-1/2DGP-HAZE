"""W1 (2026-12-10) 원형의 검 고르기 창: N-00이 남긴 검 앞에서 상호작용하면 위에 쌓아 연다(push_mode).

두 줄: '가져갑니다'(영구 저장, 은신처 무기 걸이에 걸림, 들고 나간 판에서 죽으면 잃음) / '두고 떠납니다'.
은신처 NPC 창(mist)과 같은 모양: 멈춘 게임 화면 위 어둠 + 가는 테두리 판 하나 + 고른 줄 뒤집기 + 커서, 아래 키 안내.
W/S·위/아래로 줄, Enter·Space로 확인, 마우스로 올리고 눌러도 된다. Esc·상호작용 키로 닫으면 고르지 않은 채 돌아간다
(검은 그대로 남고 엔딩도 기다린다. 시간이 지나도 저절로 넘어가지 않는다).
글은 초안 (지휘 쪽 글 검토 전).
"""
from pico2d import SDL_KEYDOWN, SDL_QUIT, SDLK_ESCAPE, clear_canvas, get_events, update_canvas

import assets
import config
import game_framework
import hud_kit as kit
import keybinds

W, H = config.SCREEN_W, config.SCREEN_H
PANEL_W, PANEL_H = 1000, 420
PANEL_X, PANEL_Y = (W - PANEL_W) // 2, (H - PANEL_H) // 2
ROW_H = 110
TITLE = '원형의 검'
SUB = 'N-00의 검 여섯 자루가 떠 있습니다'      # 이름 뒤에 받침 따라 바뀌는 조사를 붙이지 않는다 (사용자 규칙)
TAKE = '가져갑니다'
LEAVE = '두고 떠납니다'
TAKE_DESC = '은신처 무기 걸이에 걸립니다. 들고 나간 판에서 죽거나 판을 포기하면 잃습니다'
LEAVE_DESC = '검을 이 자리에 남기고 탑을 빠져나갑니다'

relic = None             # 고르는 대상 (relic.Relic, 여는 쪽이 정한다)
selected = 0
_under = None


def rows():
    return [(TAKE, TAKE_DESC), (LEAVE, LEAVE_DESC)]


def enter():
    global selected, _under
    selected = 0
    _under = game_framework.stack[-2] if len(game_framework.stack) >= 2 else None


def exit():
    pass


def pause():
    pass


def resume():
    pass


def act(i):
    """줄 i를 골랐다: 검에 알리고 창을 닫는다."""
    if relic is not None:
        relic.choose(i == 0)
    assets.play_sound('ui_select')
    if game_framework.stack and game_framework.stack[-1] is __import__(__name__):
        game_framework.pop_mode()


def _buttons():
    top = PANEL_Y + PANEL_H - 150
    return [kit.Button(str(i), r[0], PANEL_X + 40, top - i * ROW_H, PANEL_W - 80, ROW_H - 14) for i, r in enumerate(rows())]


def handle_events():
    global selected
    buttons = _buttons()
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if event.type == SDL_KEYDOWN and (event.key == SDLK_ESCAPE or keybinds.is_interact(event.key)):
            game_framework.pop_mode()
            return
        selected, action = kit.menu_pick(buttons, selected, event, H)
        if action == 'click':
            act(selected)
            return


def update():
    pass


def draw():
    import mist_pick as mp
    clear_canvas()
    if _under is not None and hasattr(_under, 'draw_frozen'):
        kit.frozen_backdrop(_under.draw_frozen)
    mp.backdrop()
    buttons = _buttons()
    lo, hi = buttons[-1].y, buttons[0].y + buttons[0].h
    left, width = buttons[0].x - mp.PAD, buttons[0].w + 2 * mp.PAD
    top = hi + mp.PAD_Y                                   # 판 윗변: 제목·부제·아이콘은 판 위에 (판이 부제를 덮지 않게)
    mp.panel(left, lo - mp.PAD_Y, width, top - (lo - mp.PAD_Y))
    kit.text(left, top + 78, TITLE, (255, 120, 140), big=True)
    kit.text(left + 2, top + 34, SUB, mp.FAINT, small=True)
    icon = assets.image('ui/icon_w_blades.png')
    assets.draw_image(icon, left + width - icon.w // 2 - 6, top + 14)
    b0, b1 = buttons[0], buttons[1]
    mp.sep(b0.x + 16, b0.y - (b0.y - b1.y - b1.h) // 2 - 1, b0.w - 32)
    for i, (title, desc) in enumerate(rows()):
        b = buttons[i]
        hot = i == selected
        mp.pick(b.x + 34, b.y + b.h - 30, title, hot, mp.TEXT)
        kit.text(b.x + 34, b.y + 24, desc, mp.BODY if hot else mp.SOFT, small=True)
    mp.keys([('W S', '선택'), ('Enter', '확인'), ('Esc', '닫기')])
    update_canvas()
