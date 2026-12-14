"""U3(2026-12-14) 키보드 그림 키 설정 촬영: 실제 창(모니터 2)에서 게임의 그리기 코드 그대로 찍는다.
설정·저장 파일은 임시 폴더로 돌린다 (u1_shots.Shooter).
  python tools/u3_shots.py <출력 폴더>        -> U3_<장면>.png (원래 크기)
장면: 기본, 키에 올림, 끄는 중, 맞바꿈 미리 보기, 못 놓는 키, 보조 키, 960x540, 패드로 들어옴, 일시정지에서 연 것, 예전 화면과 나란히.
"""
import ctypes
import os
import subprocess
import sys
import types

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
os.chdir(ROOT)
from u1_shots import H, W, Shooter  # noqa: E402


def old_keys_mode():
    """main(3b68381a)의 예전 keys_mode를 따로 불러온다 (나란히 놓을 예전 화면)."""
    src = subprocess.run(['git', 'show', '3b68381a:src/keys_mode.py'], capture_output=True, text=True,
                         encoding='utf-8', cwd=ROOT).stdout
    mod = types.ModuleType('keys_mode_old')
    mod.__file__ = 'keys_mode_old.py'
    exec(compile(src, 'keys_mode_old.py', 'exec'), mod.__dict__)
    mod.update_canvas = lambda: None
    return mod


def main():
    out = sys.argv[1]
    s = Shooter(out)
    import sdl2
    import game_framework as gf
    import input_device
    import keybinds
    import keyboard_board as kb
    import keys_mode as km
    import options_mode
    import pause_mode
    import play_mode
    import title_mode
    title_mode.update_canvas = lambda: None

    def mid(code):
        return kb.BY_CODE[code].center

    def at(xy, held=None, drag=False, src=None):
        km.mouse_xy = xy
        km.pointer = km.name_at(*xy)
        km.use_pointer = True
        if km.pointer is not None:
            km.focus = km.pointer
        km.listening, km.dragging, km.drag_from = held, drag, src

    # 판 안에서 연 것처럼: 은신처 판 -> 일시정지 -> 설정 -> 키 설정
    s.new_run(11)
    s.go('hideout') if False else None
    s.run(30)

    def open_from_options():
        gf.stack[:] = [title_mode, options_mode, km]
        title_mode.enter() if hasattr(title_mode, 'enter') else None
        options_mode._under = title_mode
        km.enter()
        km._under = options_mode

    keybinds.reset()
    open_from_options()
    s.grab('U3_base', km)
    import time
    t0 = time.perf_counter()
    for _ in range(30):
        km.draw()
    print(f'그리기 한 번 {(time.perf_counter() - t0) / 30 * 1000:.1f}ms (내보내기 없이)')
    at(mid(sdl2.SDLK_SPACE))
    s.grab('U3_hover', km)
    at(mid(sdl2.SDLK_e))
    s.grab('U3_hover_enhance', km)
    sx = mid(sdl2.SDLK_SPACE)
    at((mid(sdl2.SDLK_k)[0] - 10, mid(sdl2.SDLK_k)[1] + 6), held=('jump', 0), drag=True, src=sdl2.SDLK_SPACE)
    s.grab('U3_drag', km)
    at((mid(sdl2.SDLK_LSHIFT)[0] + 8, mid(sdl2.SDLK_LSHIFT)[1] + 4), held=('jump', 0), drag=True, src=sdl2.SDLK_SPACE)
    s.grab('U3_swap_preview', km)
    at((mid(sdl2.SDLK_F6)[0] + 6, mid(sdl2.SDLK_F6)[1] + 2), held=('jump', 0), drag=True, src=sdl2.SDLK_SPACE)
    s.grab('U3_deny', km)
    # 놓은 직후: 맞바꿈 (두 키가 밝다, 놓인 키가 눌렸다)
    at(mid(sdl2.SDLK_LSHIFT), held=('jump', 0), drag=True, src=sdl2.SDLK_SPACE)
    km.drop_at(sdl2.SDLK_LSHIFT)
    gf.frame_time = 0.03
    km.update()
    s.grab('U3_swap_done', km)
    keybinds.reset()
    km.enter()
    km._under = options_mode
    # 보조 키: 동작 목록의 물약을 G로 -> 두 표식
    lx = km.list_rect_center('potion')
    at((mid(sdl2.SDLK_g)[0] + 4, mid(sdl2.SDLK_g)[1] + 4), held=('potion', None), drag=True, src='list:potion')
    s.grab('U3_secondary_drag', km)
    km.drop_at(sdl2.SDLK_g)
    km.bounce.clear()
    km.message_left = 0
    km.message = ''
    at(mid(sdl2.SDLK_g))
    s.grab('U3_secondary', km)
    # 비우기 칸으로 끄는 중
    at(km.clear_rect_center(), held=('potion', 1), drag=True, src=sdl2.SDLK_g)
    s.grab('U3_clear_drag', km)
    keybinds.reset()
    # 키보드만: 커서가 R 위, 강화를 집은 채
    km.enter()
    km._under = options_mode
    km.use_pointer = False
    km.focus = sdl2.SDLK_r
    km.listening, km.drag_from = ('enhance', 0), sdl2.SDLK_e
    s.grab('U3_keyboard_hold', km)
    km.listening = km.drag_from = None
    # 패드로 들어옴
    input_device.use(input_device.PAD)
    km.focus = sdl2.SDLK_SPACE
    s.grab('U3_pad', km)
    input_device.use(input_device.KEYBOARD)
    # 일시정지에서 연 것 (+ 일시정지 화면 자체)
    p = s.new_run(11)
    s.go('stage1', 'combat')
    s.run(40)
    gf.stack[:] = [play_mode, pause_mode]
    pause_mode.enter()
    pause_mode.selected = 2
    s.grab('U3_pause_menu', pause_mode)
    gf.stack[:] = [play_mode, pause_mode, km]
    km.enter()
    s.grab('U3_from_pause', km)
    # 960x540: 창을 실제로 줄여 렌더러가 내보내는 크기 그대로 읽는다
    import pico2d.pico2d as p2
    sdl2.SDL_SetWindowSize(p2.window, 960, 540)
    sdl2.SDL_RenderSetLogicalSize(p2.renderer, W, H)
    at(mid(sdl2.SDLK_SPACE))
    km.draw()
    small = (ctypes.c_ubyte * (960 * 540 * 4))()
    sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32, small, 960 * 4)
    Image.frombuffer('RGBA', (960, 540), bytes(small), 'raw', 'RGBA', 0, 1).convert('RGB').save(
        os.path.join(out, 'U3_960x540.png'))
    p2.update_canvas()
    sdl2.SDL_SetWindowSize(p2.window, W, H)
    # 예전 화면과 나란히
    old = old_keys_mode()
    gf.stack[:] = [title_mode, options_mode, old]
    old.enter()
    old._under = options_mode
    s.grab('U3_old', old)
    open_from_options()
    s.grab('U3_new', km)
    a = Image.open(os.path.join(out, 'U3_old.png'))
    b = Image.open(os.path.join(out, 'U3_new.png'))
    side = Image.new('RGB', (W * 2 + 20, H), (0, 0, 0))
    side.paste(a, (0, 0))
    side.paste(b, (W + 20, 0))
    side.save(os.path.join(out, 'U3_before_after.png'))
    from pico2d import close_canvas
    close_canvas()
    print('찍음', sorted(n for n in os.listdir(out) if n.startswith('U3_')))


if __name__ == '__main__':
    main()
