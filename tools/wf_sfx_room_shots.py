"""W-F 효과음 v5 확인 촬영 (2026-11-29): 실제 창(모니터 2)에서 효과음 듣기 화면을 실제 그리기 코드로 찍는다.
설정·저장·표시 파일은 임시 폴더로 돌린다(사용자의 sfx_review.json을 건드리지 않는다). 아울러 v5의 모든 소리를 실제 오디오
(SDL_mixer)로 읽어 못 읽은 파일 수를 센다.

  python tools/wf_sfx_room_shots.py shots/review
    -> W-F_sfx_room.png    (기본 묶음 v1으로 열림, '차징' 종류의 새 사건 소리 = v5로 들려줌)
    -> W-F_sfx_room_v.png  ('타격'의 impact_pipe에서 V 한 번 = 참고 v5)
"""
import ctypes
import os
import random
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
os.chdir(ROOT)
from PIL import Image  # noqa: E402

W, H = 1920, 1080


def shoot(out):
    os.makedirs(out, exist_ok=True)
    import pico2d.pico2d as p2
    import sdl2
    from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, close_canvas, open_canvas

    import config
    import meta
    import options
    meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
    meta.reset()
    options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
    open_canvas(config.SCREEN_W, config.SCREEN_H)
    from window_place import place_window
    place_window(2)
    import assets
    import boss_intro
    import effects
    import game_framework
    import play_mode
    import practice_mode
    import sfx_mode
    import transition
    for mod in (play_mode, practice_mode, sfx_mode):
        mod.update_canvas = lambda: None
    config.BOSS_INTRO = False
    buf = (ctypes.c_ubyte * (W * H * 4))()

    def grab(name):
        transition._left = 0.0
        sfx_mode.draw()
        sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32, buf, W * 4)
        Image.frombuffer('RGBA', (W, H), bytes(buf), 'raw', 'RGBA', 0, 1).convert('RGB').save(os.path.join(out, name))
        p2.update_canvas()

    # 실제 오디오로 v5 소리를 모두 읽어 본다
    bad = [n for n in assets.sfx_names('v5') if assets.sound(n, 'v5') is None]
    print('v5 소리', len(assets.sfx_names('v5')), '못 읽음', len(bad), bad[:5])

    random.seed(22)
    boss_intro.reset_all()
    effects.reset()
    game_framework.stack[:] = [play_mode]
    play_mode.enter()
    p = play_mode.player
    play_mode._go_stage('practice')
    for _ in range(30):
        play_mode.update()
    practice_mode.stage, practice_mode.player = play_mode.stage, p
    game_framework.stack[:] = [play_mode, practice_mode, sfx_mode]
    sfx_mode.enter()
    sfx_mode.PATH = os.path.join(tempfile.mkdtemp(), 'sfx_review.json')
    sfx_mode.marks = {}
    labels = [label for label, _ in sfx_mode.catalog()]
    sfx_mode.cat = labels.index('차징')
    sfx_mode.row = sfx_mode.catalog()[sfx_mode.cat][1].index('charge_full')
    print('차징:', sfx_mode.current(), '->', sfx_mode.listen_label())
    grab('W-F_sfx_room.png')
    sfx_mode.cat = labels.index('타격')
    sfx_mode.row = sfx_mode.catalog()[sfx_mode.cat][1].index('impact_pipe')
    print('V 순서 impact_pipe:', sfx_mode.listen_order('impact_pipe'))
    sfx_mode.toggle_listen()
    print('V 한 번:', sfx_mode.listen_label())
    grab('W-F_sfx_room_v.png')
    close_canvas()


if __name__ == '__main__':
    shoot(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'shots', 'review'))
