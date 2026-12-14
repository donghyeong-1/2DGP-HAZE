"""U3(2026-12-14) 실제 창 확인: 운영체제 마우스 입력(누름 -> 움직임 -> 뗌)으로 키 표식을 끌어 놓고, 판에 들어가 바꾼 키로 움직이는지 본다.

진짜 입력: Windows SetCursorPos·mouse_event·keybd_event로 커서와 키를 움직인다(게임은 SDL 이벤트로 받는다).
창은 두 번째 모니터(HAZE_DISPLAY=2), 설정·저장 파일은 임시 폴더. 실행 중에는 마우스·키보드를 건드리지 않는다.
  python tools/u3_live_check.py <사진 폴더> [--sdl]     (--sdl: 커서를 움직이지 않고 SDL 이벤트 큐로만)
순서: 설정 > 키 설정 화면에서 '오른쪽 이동' 표식(D)을 L 위로 끌어 놓는다 -> 은신처 판에서 L을 누르면 오른쪽으로 가고 D는 아무것도 안 한다.
"""
import ctypes
import ctypes.wintypes
import os
import sys
import tempfile
import time

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
os.chdir(ROOT)
user32 = ctypes.windll.user32
user32.SetProcessDPIAware()
LEFTDOWN, LEFTUP = 0x0002, 0x0004
KEYUP = 0x0002


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0] if args else tempfile.mkdtemp()
    os.makedirs(out, exist_ok=True)
    os.environ.setdefault('HAZE_DISPLAY', '2')
    import pico2d.pico2d as p2
    import sdl2
    from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, open_canvas
    import config
    import display
    import meta
    import options
    meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
    options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
    meta.reset()
    options.reset()
    import keybinds
    keybinds.reset()
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
    open_canvas(config.SCREEN_W, config.SCREEN_H)
    from window_place import place_window
    place_window()
    display.apply()
    import game_framework as gf
    import keyboard_board as kb
    import keys_mode
    import options_mode
    import play_mode
    import title_mode
    config.BOSS_INTRO = False

    def win_rect():
        x, y, w, h = ctypes.c_int(), ctypes.c_int(), ctypes.c_int(), ctypes.c_int()
        sdl2.SDL_GetWindowPosition(p2.window, ctypes.byref(x), ctypes.byref(y))
        sdl2.SDL_GetWindowSize(p2.window, ctypes.byref(w), ctypes.byref(h))
        return x.value, y.value, w.value, h.value

    def to_screen(lx, ly):
        x, y, w, h = win_rect()
        return x + int(lx * w / config.SCREEN_W), y + int((config.SCREEN_H - 1 - ly) * h / config.SCREEN_H)

    def frames(n):
        for _ in range(n):
            gf.frame_time = 1 / 60
            mode = gf.stack[-1]
            mode.handle_events()
            mode.update()
            mode.draw()
            time.sleep(1 / 60)

    def shot(name):
        x, y, w, h = win_rect()
        buf = (ctypes.c_ubyte * (w * h * 4))()
        gf.stack[-1].draw.__globals__['update_canvas'] = lambda: None
        gf.stack[-1].draw()
        sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32, buf, w * 4)
        Image.frombuffer('RGBA', (w, h), bytes(buf), 'raw', 'RGBA', 0, 1).convert('RGB').save(os.path.join(out, name))
        from pico2d import update_canvas
        gf.stack[-1].draw.__globals__['update_canvas'] = update_canvas
        update_canvas()

    gf.stack[:] = [title_mode, options_mode, keys_mode]
    options_mode._under = title_mode
    keys_mode.enter()
    keys_mode._under = options_mode
    sdl2.SDL_RaiseWindow(p2.window)
    frames(20)
    src, dst = kb.BY_CODE[sdl2.SDLK_d].center, kb.BY_CODE[sdl2.SDLK_l].center
    print('창', win_rect(), '끌기', src, '->', dst)
    os_input = '--sdl' not in sys.argv and user32.SetCursorPos(*to_screen(*src)) != 0
    info = sdl2.SDL_SysWMinfo()
    sdl2.SDL_VERSION(info.version)
    sdl2.SDL_GetWindowWMInfo(p2.window, ctypes.byref(info))
    hwnd = info.info.win.window
    wid = sdl2.SDL_GetWindowID(p2.window)

    def sdl_mouse(kind, lx, ly):
        """운영체제 입력을 못 넣을 때: 창 좌표의 마우스 이벤트를 SDL 큐에 넣는다 (렌더러의 논리 좌표 변환을 그대로 거친다)."""
        x, y, w, h = win_rect()
        ev = sdl2.SDL_Event()
        ev.type = kind
        wx, wy = int(lx * w / config.SCREEN_W), int((config.SCREEN_H - 1 - ly) * h / config.SCREEN_H)
        if kind == sdl2.SDL_MOUSEMOTION:
            ev.motion.windowID, ev.motion.x, ev.motion.y = wid, wx, wy
            ev.motion.state = sdl2.SDL_BUTTON_LMASK if keys_mode.dragging else 0
        else:
            ev.button.windowID, ev.button.x, ev.button.y = wid, wx, wy
            ev.button.button, ev.button.clicks = sdl2.SDL_BUTTON_LEFT, 1
            ev.button.state = sdl2.SDL_PRESSED if kind == sdl2.SDL_MOUSEBUTTONDOWN else sdl2.SDL_RELEASED
        sdl2.SDL_PushEvent(ctypes.byref(ev))

    def move(lx, ly):
        if os_input:
            user32.SetCursorPos(*to_screen(lx, ly))
        else:
            sdl_mouse(sdl2.SDL_MOUSEMOTION, lx, ly)

    def button(down, lx, ly):
        if os_input:
            user32.mouse_event(LEFTDOWN if down else LEFTUP, 0, 0, 0, 0)
        else:
            sdl_mouse(sdl2.SDL_MOUSEBUTTONDOWN if down else sdl2.SDL_MOUSEBUTTONUP, lx, ly)

    print('입력:', '운영체제 마우스(SetCursorPos·mouse_event)' if os_input else
          'SDL 이벤트 큐(SDL_PushEvent, ' + ('--sdl' if '--sdl' in sys.argv else '운영체제 입력이 막혀 있다: SetCursorPos 실패') + ')')
    move(*src)
    frames(8)
    print('커서 아래', keys_mode.pointer, keys_mode.mouse_xy)
    button(True, *src)                                       # 누름
    frames(6)
    picked = keys_mode.listening
    steps = 16
    for i in range(1, steps + 1):                           # 움직임
        t = i / steps
        move(src[0] + (dst[0] - src[0]) * t, src[1] + (dst[1] - src[1]) * t + 30 * (1 - abs(2 * t - 1)))
        frames(2)
        if i == steps // 2:
            shot('U3_live_drag.png')
    frames(4)
    preview = keys_mode.preview()
    button(False, *dst)                                      # 뗌
    frames(4)
    shot('U3_live_dropped.png')
    frames(20)
    right = keybinds.keys('right')
    ok_drag = picked == ('right', 0) and right[0] == sdl2.SDLK_l
    print('집음', picked, '미리 보기', preview, '-> 오른쪽 이동 키', [keybinds.key_name(k) for k in right], '통과' if ok_drag else '실패')
    with open(options.PATH, encoding='utf-8') as f:
        import json
        saved = json.load(f)['keys']['right']
    print('저장 파일의 오른쪽 이동', saved, saved[0] == sdl2.SDLK_l)

    # 판: 은신처에서 L·D를 진짜 키로 누른다
    import game_world
    import zone_card
    gf.stack[:] = [play_mode]
    play_mode.enter()
    p = play_mode.player
    for _ in range(40):
        zone_card.freezing = False
        frames(1)
    for o in list(game_world.world[game_world.LAYER_UI]):
        if isinstance(o, zone_card.ZoneCard):
            game_world.remove_object(o)
    frames(10)

    def key_event(kind, code):
        ev = sdl2.SDL_Event()
        ev.type = kind
        ev.key.windowID = wid
        ev.key.keysym.sym = code
        ev.key.state = sdl2.SDL_PRESSED if kind == sdl2.SDL_KEYDOWN else sdl2.SDL_RELEASED
        sdl2.SDL_PushEvent(ctypes.byref(ev))

    # 운영체제 키 입력은 게임 창이 맨 앞일 때만 (아니면 다른 프로그램에 글자가 들어간다): 아니면 SDL 이벤트 큐로
    key_os = os_input and user32.GetForegroundWindow() == hwnd
    print('키 입력:', '운영체제(keybd_event)' if key_os else 'SDL 이벤트 큐(게임 창이 맨 앞이 아니거나 --sdl)')

    def hold(vk, n):
        x0 = p.x
        code = {0x4C: sdl2.SDLK_l, 0x44: sdl2.SDLK_d, 0x41: sdl2.SDLK_a}[vk]
        if key_os:
            user32.keybd_event(vk, 0, 0, 0)
        else:
            key_event(sdl2.SDL_KEYDOWN, code)
        frames(n)
        if key_os:
            user32.keybd_event(vk, 0, KEYUP, 0)
        else:
            key_event(sdl2.SDL_KEYUP, code)
        frames(20)
        return p.x - x0

    moved_l = hold(0x4C, 40)        # L
    shot('U3_live_play.png')
    moved_d = hold(0x44, 40)        # D (예전 키)
    moved_a = hold(0x41, 40)        # A (왼쪽 그대로)
    ok_play = moved_l > 60 and abs(moved_d) < 5 and moved_a < -60
    print(f'L 누름 {moved_l:+.0f}px, D 누름 {moved_d:+.0f}px, A 누름 {moved_a:+.0f}px', '통과' if ok_play else '실패')
    from pico2d import close_canvas
    close_canvas()
    sys.exit(0 if ok_drag and ok_play else 1)


if __name__ == '__main__':
    main()
