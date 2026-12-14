"""조작 익히기 권유 창 (T4 2026-12-14). 새 저장으로 타이틀의 '게임 시작'을 처음 누르면 한 번 묻는다 (drill.should_offer).

'예'면 연습장에서 조작 익히기로, '건너뛰기'(Esc도)면 은신처로. 어느 쪽이든 저장에 '물었다'를 적어 다시 묻지 않는다.
키보드 A/D·좌우·W/S로 고르고 Enter·Space로 확인, 마우스로 올리고 누른다. 패드는 메뉴 키(십자·A·B)로 온다.
모양은 타이틀 감시 단말과 같은 결: 제목 화면 위를 어둡게 하고 글자만 (판·긴 띠 없음).
"""
from pico2d import (SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_MOUSEMOTION, SDL_QUIT, SDLK_DOWN, SDLK_ESCAPE, SDLK_LEFT,
                    SDLK_RETURN, SDLK_RIGHT, SDLK_SPACE, SDLK_UP, SDLK_a, SDLK_d, SDLK_s, SDLK_w, clear_canvas,
                    get_events, update_canvas)

import assets
import config
import game_framework
import hud_kit as kit
import mist_menu as mm

W, H = config.SCREEN_W, config.SCREEN_H
QUESTION = '조작 익히기를 할까요?'
DETAIL = '연습장에서 이동부터 줍기까지 열한 단계를 직접 해 봅니다'
LATER = '타이틀이나 연습 메뉴의 \'조작 익히기\'로 언제든 다시 할 수 있습니다'
CHOICES = (('yes', '예'), ('skip', '건너뛰기'))
CHOICE_Y = H // 2 - 60
CHOICE_DX = 170                          # 두 항목 가운데의 좌우 거리
FOOTER = [('A D', '선택'), ('Enter', '확인'), ('Esc', '건너뛰기')]
selected = 0
_under = None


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


def choice_box(i):
    """i번 항목의 누르는 자리 (x, y, w, h)."""
    cx = W // 2 + (-CHOICE_DX if i == 0 else CHOICE_DX)
    return cx - 130, CHOICE_Y - 34, 260, 68


def choose(key):
    """고른 것을 한다. 어느 쪽이든 다시 묻지 않는다."""
    import drill
    import play_mode
    drill.mark('offered')
    play_mode.drill_on_enter = key == 'yes'
    assets.play_sound('ui_start')
    game_framework.pop_mode()
    game_framework.change_mode(play_mode)


def handle_events():
    global selected
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
            return
        if event.type in (SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN):
            mx, my = event.x, H - 1 - event.y
            for i in range(len(CHOICES)):
                x, y, w, h = choice_box(i)
                if x <= mx < x + w and y <= my < y + h:
                    if i != selected and event.type == SDL_MOUSEMOTION:
                        assets.play_sound('ui_move')
                    selected = i
                    if event.type == SDL_MOUSEBUTTONDOWN:
                        choose(CHOICES[i][0])
                        return
        elif event.type == SDL_KEYDOWN:
            if event.key == SDLK_ESCAPE:
                choose('skip')
                return
            if event.key in (SDLK_a, SDLK_d, SDLK_LEFT, SDLK_RIGHT, SDLK_w, SDLK_s, SDLK_UP, SDLK_DOWN):
                selected = 1 - selected
                assets.play_sound('ui_move')
            elif event.key in (SDLK_RETURN, SDLK_SPACE):
                choose(CHOICES[selected][0])
                return


def update():
    if _under is not None and hasattr(_under, 'update'):
        _under.update()                       # 타이틀 배경의 비·번개는 그대로 돈다


def draw():
    clear_canvas()
    if _under is not None and hasattr(_under, 'draw_scene'):
        _under.draw_scene()                   # 타이틀의 배경과 비만 (메뉴가 비쳐 '예'와 겹치지 않게)
    elif _under is not None and hasattr(_under, 'draw_frozen'):
        _under.draw_frozen()
    if kit.is_mist():
        mm.dim(0.6)
        mm.shade(W // 2 - 520, CHOICE_Y - 60, W // 2 + 520, H // 2 + 150)
        mm.footer_shade(FOOTER)
        mm.title(W // 2, H // 2 + 100, QUESTION, center=True)
        kit.text(W // 2, H // 2 + 46, DETAIL, mm.PH_TEXT, small=True, center=True)
        kit.text(W // 2, H // 2 + 14, LATER, mm.PH_SOFT, small=True, center=True)
        for i, (_k, label) in enumerate(CHOICES):
            x, y, w, h = choice_box(i)
            mm.pick(x + w // 2, CHOICE_Y, label, i == selected, mm.PH_MENU)
        mm.footer(FOOTER)
    else:
        kit.backdrop(0.9)
        kit.text(W // 2, H // 2 + 100, QUESTION, (240, 248, 255), center=True)
        kit.text(W // 2, H // 2 + 46, DETAIL, (200, 210, 228), small=True, center=True)
        kit.text(W // 2, H // 2 + 14, LATER, kit.FAINT, small=True, center=True)
        for i, (_k, label) in enumerate(CHOICES):
            x, y, w, h = choice_box(i)
            kit.text(x + w // 2, CHOICE_Y, label, (242, 246, 250) if i == selected else kit.FAINT, center=True)
        kit.footer(FOOTER)
    update_canvas()
