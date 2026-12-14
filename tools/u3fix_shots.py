"""U3-fix(2026-12-15) 키 설정 촬영: 끄는 동안 고정 키가 가라앉은 모습, 네 해상도, 새 고정 키, 처음 힌트.
실제 창(모니터 2)에서 게임의 그리기 코드 그대로 찍고, 창을 실제로 줄여 렌더러가 내보내는 크기 그대로 읽는다.
설정·저장 파일은 임시 폴더로 돌린다 (u1_shots.Shooter).
  python tools/u3fix_shots.py <출력 폴더>        -> U3fix_<장면>.png (원래 크기)
"""
import ctypes
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
os.chdir(ROOT)
from u1_shots import H, W, Shooter  # noqa: E402

SIZES = ((960, 540), (1280, 720), (1600, 900), (1920, 1080))


def main():
    out = sys.argv[1]
    s = Shooter(out)
    import sdl2
    import pico2d.pico2d as p2
    import game_framework as gf
    import keybinds
    import keyboard_board as kb
    import keys_mode as km
    import options_mode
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

    def shot(name, size=(W, H)):
        """창을 size로 줄여 그 크기 그대로 읽는다."""
        w, h = size
        sdl2.SDL_SetWindowSize(p2.window, w, h)
        sdl2.SDL_RenderSetLogicalSize(p2.renderer, W, H)
        km.draw()
        buf = (ctypes.c_ubyte * (w * h * 4))()
        sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32, buf, w * 4)
        Image.frombuffer('RGBA', (w, h), bytes(buf), 'raw', 'RGBA', 0, 1).convert('RGB').save(
            os.path.join(out, f'{name}.png'))
        p2.update_canvas()
        sdl2.SDL_SetWindowSize(p2.window, W, H)

    s.new_run(11)
    s.run(30)
    keybinds.reset()

    def open_from_options():
        gf.stack[:] = [title_mode, options_mode, km]
        title_mode.enter() if hasattr(title_mode, 'enter') else None
        options_mode._under = title_mode
        km.enter()
        km._under = options_mode
        km.hint_left = 0.0

    # 처음 연 힌트: 커서 아래(왼쪽 이동 A) 표식이 들썩이는 가장 높은 때
    km._hinted = False
    open_from_options()
    km._hinted = False
    km.enter()
    km._under = options_mode
    km.hint_left = km.HINT_T - (km.HINT_WAIT + km.HINT_BOB / 2)
    shot('U3fix_first_hint')
    open_from_options()

    # 1. 끄는 중: 고정 키는 가라앉고, 올린 키만
    at((mid(sdl2.SDLK_k)[0] - 10, mid(sdl2.SDLK_k)[1] + 6), held=('jump', 0), drag=True, src=sdl2.SDLK_SPACE)
    shot('U3fix_drag')
    at((mid(sdl2.SDLK_F7)[0] + 6, mid(sdl2.SDLK_F7)[1] + 2), held=('jump', 0), drag=True, src=sdl2.SDLK_SPACE)
    shot('U3fix_deny')
    at((mid(sdl2.SDLK_LSHIFT)[0] + 8, mid(sdl2.SDLK_LSHIFT)[1] + 4), held=('jump', 0), drag=True,
       src=sdl2.SDLK_SPACE)
    shot('U3fix_swap_preview')
    # 끄는 중 전후 (예전 사진 U3_drag.png와 나란히)
    before = os.path.join(ROOT, 'shots', 'review', 'U3_drag.png')
    if os.path.exists(before):
        a = Image.open(before).convert('RGB')
        b = Image.open(os.path.join(out, 'U3fix_drag.png'))
        side = Image.new('RGB', (W * 2 + 20, H), (0, 0, 0))
        side.paste(a, (0, 0))
        side.paste(b, (W + 20, 0))
        side.save(os.path.join(out, 'U3fix_drag_before_after.png'))

    # 2. 네 해상도: 키에 올림 (오른쪽 이동 D), 맞바꿈 미리 보기 (강화 E -> 장전 R)
    for size in SIZES:
        tag = f'{size[0]}x{size[1]}'
        at(mid(sdl2.SDLK_d))
        shot(f'U3fix_{tag}_hover', size)
        at((mid(sdl2.SDLK_r)[0] + 6, mid(sdl2.SDLK_r)[1] + 4), held=('enhance', 0), drag=True, src=sdl2.SDLK_e)
        shot(f'U3fix_{tag}_swap', size)
        at(mid(sdl2.SDLK_F6))
        shot(f'U3fix_{tag}_f6', size)
    # 3. 새 고정 키: F2 넘김, F10 디버그 (1920)
    at(mid(sdl2.SDLK_F2))
    shot('U3fix_f2')
    at(mid(sdl2.SDLK_F10))
    shot('U3fix_f10')
    from pico2d import close_canvas
    close_canvas()
    print('찍음', sorted(n for n in os.listdir(out) if n.startswith('U3fix_')))


if __name__ == '__main__':
    main()
