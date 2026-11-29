"""철파이프 대시 3타(표식 처형)·궁극기를 실제 창에서 연속 프레임으로 찍는다 (X1, 2026-11-29).

게임의 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다(tools/capture.py와 같은 방식).
설정·저장 파일은 임시 폴더로 돌린다. 창은 --display(또는 HAZE_DISPLAY)의 모니터에 뜬다.

  python tools/shoot_pipe_fx.py --scene exec --out <폴더> [--every 3 --shots 12 --gauge 50]
  python tools/shoot_pipe_fx.py --scene ult  --out <폴더> [--every 4 --shots 24]
  python tools/shoot_pipe_fx.py --pair <전 폴더> <후 폴더> --out shots/review/X1_xxx.png --title "..."

결과: <폴더>/f_NN.png(전체 화면)와 strip.png(잘라 붙인 연속 프레임, 칸마다 시각 표시).
--pair는 두 폴더의 strip을 왼쪽(전)·오른쪽(후)으로 나란히 붙인다.
"""
import argparse
import ctypes
import inspect
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))


def _font(size):
    from PIL import ImageFont
    for path in (r'C:\Windows\Fonts\malgun.ttf', r'C:\Windows\Fonts\arial.ttf'):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def strip(images, labels, crop, cols, title):
    from PIL import Image, ImageDraw
    tiles = [im.crop(crop) for im in images]
    tw, th = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    head = 30
    sheet = Image.new('RGB', (tw * cols, th * rows + head), (12, 12, 16))
    d = ImageDraw.Draw(sheet)
    d.text((8, 6), title, fill=(230, 230, 230), font=_font(16))
    for i, (t, lab) in enumerate(zip(tiles, labels)):
        x, y = (i % cols) * tw, (i // cols) * th + head
        sheet.paste(t, (x, y))
        d.rectangle((x, y, x + tw - 1, y + th - 1), outline=(60, 60, 70))
        d.text((x + 6, y + 4), lab, fill=(255, 255, 120), font=_font(15))
    return sheet


def pair(before, after, out, title):
    from PIL import Image, ImageDraw
    a, b = Image.open(os.path.join(before, 'strip.png')), Image.open(os.path.join(after, 'strip.png'))
    gap, head = 16, 34
    w, h = a.width + gap + b.width, max(a.height, b.height) + head
    sheet = Image.new('RGB', (w, h), (6, 6, 8))
    sheet.paste(a, (0, head))
    sheet.paste(b, (a.width + gap, head))
    d = ImageDraw.Draw(sheet)
    d.text((8, 6), title, fill=(255, 255, 255), font=_font(18))
    d.text((8, head + 8), '전 (지금 main)', fill=(255, 140, 140), font=_font(18))
    d.text((a.width + gap + 8, head + 8), '후 (X1)', fill=(140, 255, 160), font=_font(18))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out)
    print('비교판:', out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--scene', choices=('exec', 'ult'))
    ap.add_argument('--out', required=True)
    ap.add_argument('--every', type=int, default=3)
    ap.add_argument('--shots', type=int, default=12)
    ap.add_argument('--lead', type=int, default=0, help='처형·궁극기가 시작되기 몇 프레임 전부터 찍을지')
    ap.add_argument('--gauge', type=float)
    ap.add_argument('--cols', type=int, default=4)
    ap.add_argument('--display', type=int)
    ap.add_argument('--pair', nargs=2)
    ap.add_argument('--title', default='')
    ap.add_argument('--seed', type=int, default=7)
    a = ap.parse_args()
    if a.pair:
        pair(a.pair[0], a.pair[1], a.out, a.title)
        return
    os.makedirs(a.out, exist_ok=True)
    import random
    random.seed(a.seed)                                    # 방 배치·불꽃을 같게 (전·후를 같은 방에서 비교)

    import options
    import meta
    tmp = tempfile.mkdtemp()
    options.PATH = os.path.join(tmp, 'options.json')       # 사용자 설정·저장을 건드리지 않는다
    meta.PATH = os.path.join(tmp, 'save.json')
    meta.reset()
    import tutorial
    meta.state['hints'] = list(tutorial.HINTS)             # 처음 안내판이 화면을 가리지 않게

    from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, clear_canvas, close_canvas, open_canvas
    import pico2d.pico2d as p2
    from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_RenderReadPixels
    from PIL import Image

    import camera
    import config
    import effects
    import enemy_kinds
    import game_framework
    import game_world
    import play_mode
    import stage as stage_mod
    import transition

    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
    open_canvas(config.SCREEN_W, config.SCREEN_H)
    from window_place import place_window
    place_window(a.display)
    W, H = config.SCREEN_W, config.SCREEN_H
    buf = (ctypes.c_ubyte * (W * H * 4))()
    draw_src = inspect.getsource(play_mode.draw)

    def grab():
        clear_canvas()
        ns = dict(play_mode.__dict__)
        ns['update_canvas'] = lambda: None
        ns['clear_canvas'] = lambda: None
        exec(draw_src + '\ndraw()', ns)
        SDL_RenderReadPixels(p2.renderer, None, SDL_PIXELFORMAT_RGBA32, buf, W * 4)
        return Image.frombuffer('RGBA', (W, H), bytes(buf), 'raw', 'RGBA', 0, 1).convert('RGB')

    def step(n=1):
        for _ in range(n):
            p.hp = p.max_hp
            game_framework.frame_time = 1 / 60
            play_mode.update()

    play_mode.enter()
    p = play_mode.player
    stage = stage_mod.next_stage(play_mode.stage)
    play_mode.stage, play_mode.room = stage, stage.room
    for o in game_world.world[game_world.LAYER_UI]:
        if hasattr(o, 'stage'):
            o.stage = stage
    stage.on_message = None                                # '다른 길은 닫혔습니다' 같은 글이 가리지 않게
    stage.enter_room((5, 0), 'L')                          # 보스 방: 가장 평평하다
    for o in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(o)
    room = stage.room
    p.x = room.width * 0.4
    for layer in game_world.world:                         # 구역 이름 띠(ZoneCard)를 걷는다
        for o in list(layer):
            if type(o).__name__ == 'ZoneCard':
                game_world.remove_object(o)
    step(20)
    camera.snap(p, room)
    transition.reveal(0.0)

    def foe(dx):
        e = enemy_kinds.make('slum', p.x + dx, p.y, room, p)
        e.stats = dict(e.stats, speed=0.0, sight=0)
        e.hp = e.max_hp = 10 ** 5
        game_world.add_object(e, game_world.LAYER_ENEMY)
        return e

    def gauge(v):
        p.gauge.value = float(v)
        p.gauge.zone = p.gauge._zone_of(float(v))

    def has(name):
        return any(type(o).__name__ == name for layer in game_world.world for o in layer)

    frames, labels = [], []
    history = []                                           # lead용: 최근 화면

    def shoot_until(trigger_name, start_fn, limit=200):
        """start_fn()을 부르고, trigger_name 객체가 생기는 프레임부터 찍는다."""
        start_fn()
        for _ in range(limit):
            if has(trigger_name):
                return True
            step()
            if a.lead:
                history.append(grab())
                del history[:-a.lead]
        return False

    if a.scene == 'exec':
        gauge(a.gauge if a.gauge is not None else 50)
        foe(130)

        def dash(toward, frames_after=70):
            p.mouse_x, p.mouse_y = p.x + 600 * toward, p.center[1]
            p.dash_slots = max(p.dash_slots, 1)
            p.weapon.cooldown = 0.0
            p.request_dash()
            step()
            p.attack_held = True
            p.request_attack()
            p.attack_held = False
            if frames_after:
                step(frames_after)
        dash(1)
        dash(-1)
        ok = shoot_until('DashExecution', lambda: dash(1, 0))
        title = f'철파이프 대시 3타(표식 처형), 게이지 {p.gauge.value:.0f}%, 0.{a.every * 100 // 60:02d}초 간격'
        cw, ch = 1100, 520
    else:
        gauge(a.gauge if a.gauge is not None else 90)
        for dx in (-330, 210, 420):
            foe(dx)
        step(10)
        for _ in range(3):
            p.request_enhance()
        p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
        ok = shoot_until('PipeUlt', lambda: p.request_attack())
        title = f'철파이프 궁극기, {a.every / 60:.3f}초 간격'
        cw, ch = 1880, 700
    if not ok:
        print('경고: 연출이 시작되지 않았다')
        sys.exit(1)
    sx, sy = camera.to_screen(p.x + (40 if a.scene == 'ult' else 0), p.y + 60)               # 주인공(시작 자리) 둘레를 잘라 낸다
    cx0 = max(0, min(W - cw, int(sx - cw / 2)))
    cy0 = max(0, min(H - ch, int(H - sy - ch * (0.72 if a.scene == 'ult' else 0.62))))
    crop = (cx0, cy0, cx0 + cw, cy0 + ch)
    for i, im in enumerate(history):
        frames.append(im)
        labels.append(f'-{(len(history) - i) / 60:.2f}s')
    for i in range(a.shots):
        if i:
            step(a.every)
        frames.append(grab())
        labels.append(f'+{i * a.every / 60:.2f}s')
    close_canvas()
    hurt = sum(1 for e in game_world.world[game_world.LAYER_ENEMY] if e.hp < e.max_hp)
    print('맞은 적', hurt, '/', len(game_world.world[game_world.LAYER_ENEMY]))
    for i, im in enumerate(frames):
        im.save(os.path.join(a.out, f'f_{i:02d}.png'))
    strip(frames, labels, crop, a.cols, title).save(os.path.join(a.out, 'strip.png'))
    print('연속 프레임:', os.path.join(a.out, 'strip.png'), '장수', len(frames))


if __name__ == '__main__':
    main()
