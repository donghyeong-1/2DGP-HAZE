"""T4 (2026-12-14) 조작 익히기 확인 촬영: 실제 창(모니터 2)에서 게임의 그리기 코드 그대로 찍는다.

설정·저장 파일은 임시 폴더로 돌린다 (사용자 파일을 건드리지 않는다). 봇(tools/drill_bot.py)이 단계를 실제로 하는 동안
단계마다 첫 칸이 찬 순간을 한 장씩 찍는다. 그 밖에 권유 창, 다시 짚는 줄, 마침 화면, 게임패드 글자, 960x540 창.
  python tools/t4_shots.py [출력 폴더]      기본 shots/review (T4_drill_*.png, 원본 크기)
"""
import ctypes
import os
import sys
import tempfile

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.chdir(ROOT)
W, H = 1920, 1080


class Shooter:
    def __init__(self, out):
        import pico2d.pico2d as p2
        import sdl2
        from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, open_canvas
        import config
        import log
        import meta
        import options
        self.p2, self.sdl2, self.out = p2, sdl2, out
        os.makedirs(out, exist_ok=True)
        log.PATH = os.path.join(tempfile.mkdtemp(), 'haze_log.txt')
        meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
        meta.reset()
        options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
        import keybinds
        keybinds.reset()
        SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
        open_canvas(config.SCREEN_W, config.SCREEN_H)
        from window_place import place_window
        place_window(2)
        for name in ('play_mode', 'title_mode', 'drill_ask_mode'):
            __import__(name).update_canvas = lambda: None          # 화면에 내보내기 전에 읽는다
        config.BOSS_INTRO = False
        self.size = (W, H)

    def grab(self, name, mod=None):
        import play_mode
        import transition
        transition._left = 0.0
        (mod or play_mode).draw()
        w, h = self.size
        buf = (ctypes.c_ubyte * (w * h * 4))()
        self.sdl2.SDL_RenderReadPixels(self.p2.renderer, None, self.sdl2.SDL_PIXELFORMAT_RGBA32, buf, w * 4)
        path = os.path.join(self.out, f'T4_drill_{name}.png')
        Image.frombuffer('RGBA', (w, h), bytes(buf), 'raw', 'RGBA', 0, 1).convert('RGB').save(path)
        self.p2.update_canvas()
        print('찍음', path)

    def window(self, w, h):
        """창 크기를 바꾼다 (게임은 늘 1920x1080 논리 화면에 그리고 SDL이 줄인다: display.apply와 같다)."""
        self.sdl2.SDL_RenderSetLogicalSize(self.p2.renderer, W, H)
        self.sdl2.SDL_SetWindowSize(self.p2.window, w, h)
        self.size = (w, h)


def quiet_hints():
    """왼쪽 위 처음 안내 카드는 이 사진의 대상이 아니라 '본 것'으로 적는다 (임시 저장)."""
    import game_world
    import meta
    import tutorial
    meta.state['hints'] = list(tutorial.HINTS)
    for o in game_world.world[game_world.LAYER_UI]:
        if isinstance(o, tutorial.Tutorial):
            o.current, o.left = None, 0.0


def shoot_ask(s):
    import drill_ask_mode
    import game_framework
    import title_mode
    game_framework.stack[:] = [title_mode]
    title_mode.enter()
    for _ in range(90):
        game_framework.frame_time = 1 / 60
        title_mode.update()
    game_framework.stack.append(drill_ask_mode)
    drill_ask_mode.enter()
    s.grab('ask', drill_ask_mode)
    game_framework.stack[:] = []


def shoot_steps(s):
    import drill
    import drill_bot
    import play_mode
    pm = drill_bot.fresh_play(start_drill=True)
    quiet_hints()
    play_mode.message_time = 0.0
    shot = set()
    state = {'step': None, 'since': 0}

    def on_frame(bot):
        d = drill.current
        if d is None:
            return
        if d.finished:
            if 'finish' not in shot and d.finish_left < drill.FINISH_TIME - 0.4:
                shot.add('finish')
                s.grab('99_finish')
            return
        sid = d.step_id()
        if sid != state['step']:
            state['step'], state['since'] = sid, 0
        state['since'] += 1
        if sid not in shot and d.got:
            shot.add(sid)
            s.grab(f'{d.index + 1:02d}_{sid}')

    bot = drill_bot.Bot(pm, on_frame=on_frame)
    bot.run()
    return pm


def shoot_remind_pad_small(s):
    """다시 짚는 줄(가만히 REMIND_AFTER초), 같은 장면의 게임패드 글자, 960x540 창."""
    import drill
    import drill_bot
    import input_device
    pm = drill_bot.fresh_play(start_drill=True)
    quiet_hints()
    bot = drill_bot.Bot(pm)
    d = drill.current
    while d.step_id() != 'combo':
        d.next_step()
    bot.walk_to(bot.dummy_x() - 140)
    bot.frame(int(drill.REMIND_AFTER * 60) + 10)
    s.grab('remind')
    input_device.use(input_device.PAD)
    s.grab('pad')
    d.next_step()                                     # 공중 공격: 키가 셋인 단계
    bot.frame(20)
    s.grab('pad_air')
    input_device.reset()
    s.window(960, 540)
    s.grab('960x540')
    s.window(W, H)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'shots', 'review')
    s = Shooter(out)
    shoot_ask(s)
    shoot_steps(s)
    shoot_remind_pad_small(s)


if __name__ == '__main__':
    main()
