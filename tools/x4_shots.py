"""X4 확인 촬영: 차징 바(네 무기)와 건틀릿 궁극기를 실제 창에서 연속 프레임으로 찍어 비교판을 만든다.

사용자(11/29): "차징 시 캐릭터 위에 차징바가 없음" -> 실제 창에서 좌클릭을 누르고 있는 동안 머리 위 바가 보이는지
프레임마다 확인한다. 게임의 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다 (tools/capture.py와 같은 방식).
설정·저장 파일은 임시 폴더로 돌린다(사용자 파일을 건드리지 않는다). 창은 HAZE_DISPLAY(두 번째 모니터)에 뜬다.

  python tools/x4_shots.py bar --out shots/review              # 네 무기 차징 바 (0.05초 간격, 1920과 1280x720 축소판)
  python tools/x4_shots.py ult --out shots/review              # 건틀릿 궁극기 전 과정 (적 넷 일렬, 0.05초 간격)
  python tools/x4_shots.py lines --out shots/review            # 처음 요청 줄별 확인 (건틀릿 주먹·돌진 차징·내려찍기·강화 2단계)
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

DT = 1 / 60


class Shooter:
    def __init__(self, display=None):
        import meta
        import options
        tmp = tempfile.mkdtemp()
        options.PATH = os.path.join(tmp, 'options.json')       # 사용자 설정·저장을 건드리지 않는다
        meta.PATH = os.path.join(tmp, 'save.json')
        meta.reset()
        from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, open_canvas
        import config
        SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
        open_canvas(config.SCREEN_W, config.SCREEN_H)
        from window_place import place_window
        place_window(display)
        self.W, self.H = config.SCREEN_W, config.SCREEN_H
        self.buf = (ctypes.c_ubyte * (self.W * self.H * 4))()
        import play_mode
        self.draw_src = inspect.getsource(play_mode.draw)

    def new_room(self, cell=(5, 0), weapon=None, gauge=None):
        import camera
        import game_world
        import play_mode
        import stage as stage_mod
        import transition
        game_world.clear() if hasattr(game_world, 'clear') else None
        play_mode.enter()
        p = play_mode.player
        stage = stage_mod.next_stage(play_mode.stage)
        play_mode.stage, play_mode.room = stage, stage.room
        for o in game_world.world[game_world.LAYER_UI]:
            if hasattr(o, 'stage'):
                o.stage = stage
        stage.enter_room(cell, 'L')
        play_mode.room = stage.room
        camera.snap(p, stage.room)
        transition.reveal(0.0)
        for o in list(game_world.world[game_world.LAYER_ENEMY]):
            game_world.remove_object(o)
        if weapon and weapon != 'pipe':
            p.give_weapon(weapon)
        if gauge is not None:
            p.gauge.value = gauge
            p.gauge.zone = p.gauge._zone_of(gauge)
        self.p = p
        return p

    def spawn(self, kind, dx, dy=0.0):
        import enemy_kinds
        import game_world
        import play_mode
        p = self.p
        e = enemy_kinds.make(kind, p.x + dx, p.y + dy, play_mode.room, p)
        e.stats = dict(e.stats, speed=0.0, sight=0)       # 촬영용: 다가와 때리지 않는다 (맞으면 차징이 끊긴다)
        game_world.add_object(e, game_world.LAYER_ENEMY)
        return e

    def step(self, n=1, god=True):
        import game_framework
        import play_mode
        for _ in range(n):
            if god:
                self.p.hp = self.p.max_hp
            game_framework.frame_time = DT
            play_mode.update()

    def grab(self):
        from pico2d import clear_canvas
        import pico2d.pico2d as p2
        import play_mode
        from PIL import Image
        from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_RenderReadPixels
        clear_canvas()
        ns = dict(play_mode.__dict__)
        ns['update_canvas'] = lambda: None
        ns['clear_canvas'] = lambda: None
        exec(self.draw_src + '\ndraw()', ns)
        SDL_RenderReadPixels(p2.renderer, None, SDL_PIXELFORMAT_RGBA32, self.buf, self.W * 4)
        return Image.frombuffer('RGBA', (self.W, self.H), bytes(self.buf), 'raw', 'RGBA', 0, 1).convert('RGB')

    def screen_of(self, x, y):
        """세계 좌표 -> 이미지 좌표 (위가 0)."""
        import camera
        cx, cy = camera.offset()
        return int(x + cx), self.H - int(y + cy)

    def mouse_at(self, wx, wy):
        import camera
        cx, cy = camera.offset()
        self.p.mouse_screen = (int(wx + cx), int(wy + cy))
        self.p._sync_mouse()

    def press(self):
        self.p.attack_held = True
        self.p.request_attack()

    def release(self):
        self.p.attack_held = False

    def close(self):
        from pico2d import close_canvas
        close_canvas()


def label(img, text):
    from PIL import ImageDraw, ImageFont
    from PIL import Image
    base = Image.new('RGB', (img.width, img.height + 28), (0, 0, 0))
    base.paste(img, (0, 28))                   # 글자 띠는 그림 위에 따로 붙인다 (그림을 가리지 않게)
    img = base
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(os.path.join(ROOT, 'assets', 'fonts', 'galmuri11.ttf'), 22)
    except Exception:
        try:
            font = ImageFont.truetype('malgun.ttf', 20)
        except Exception:
            font = ImageFont.load_default()
    d.text((6, 3), text, fill=(255, 240, 120), font=font)
    return img


def sheet(tiles, cols, path):
    from PIL import Image
    tw, th = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new('RGB', (tw * cols + 4 * (cols - 1), th * rows + 4 * (rows - 1)), (40, 40, 40))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * (tw + 4), (i // cols) * (th + 4)))
    out.save(path, optimize=True)
    if os.path.getsize(path) > 4_500_000:              # 저장소 큰 파일 기준(5MB) 아래로: 256색으로 줄여 다시 저장
        out.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
    print('비교판:', path, os.path.getsize(path) // 1000, 'KB')


def crop_around(s, img, wx, wy, w, h, up=0.8):
    sx, sy = s.screen_of(wx, wy)
    box = (sx - w // 2, sy - int(h * up), sx - w // 2 + w, sy - int(h * up) + h)
    return img.crop(box)


# ----- 차징 바 -----
def shoot_bar(s, out):
    """네 무기: 누르는 순간부터 0.05초 간격으로 1.3초. 1920 원래 크기 잘라 내기 + 1280x720으로 줄인 화면에서의 크기."""
    import charge
    from PIL import Image
    for wid in ('pipe', 'pistol', 'gauntlet', 'chain'):
        p = s.new_room(weapon=wid, gauge=40)
        s.spawn('guard', 700)
        s.step(20)
        s.mouse_at(p.x + 400, p.y + 60)
        s.press()
        tiles, small = [], []
        t = 0.0
        for i in range(26):
            img = s.grab()
            st = 'full' if p.charge_flash > 0 else (f'{charge.ratio(p):.2f}' if charge.active(p) else '-')
            tiles.append(label(crop_around(s, img, p.x, p.y, 300, 260), f'{wid} t={t:.2f}s 바 {st}'))
            if i % 2 == 0:
                half = img.resize((1280, 720), Image.NEAREST)
                sx, sy = s.screen_of(p.x, p.y)
                sx, sy = sx * 2 // 3, sy * 2 // 3
                small.append(label(half.crop((sx - 100, sy - 150, sx + 100, sy + 30)), f'720p t={t:.2f}'))
            s.step(3)
            t += 3 * DT
        s.release()
        sheet(tiles, 6, os.path.join(out, f'x4_bar_{wid}.png'))
        sheet(small, 7, os.path.join(out, f'x4_bar_{wid}_720p.png'))


# ----- 건틀릿 궁극기 -----
def shoot_ult(s, out, every=3, count=64, tag='x4_ult'):
    """적 넷을 일렬로 세우고 마우스를 오른쪽에 둔 채 궁극기. 0.05초 간격으로 전 과정."""
    import game_world
    p = s.new_room(cell=(0, 0), weapon='gauntlet', gauge=95)   # 시작 방: 화면 안에 높은 벽 블록이 있다 (벽 붕괴가 보이게)
    for dx in (520, 640, 760, 900):
        e = s.spawn('guard', dx)
        e.hp = e.max_hp = 2000            # 날아가는 모습을 끝까지 보려고 (피해 합은 그대로)
    s.step(10)
    p.gauge.value = 95
    p.gauge.zone = p.gauge._zone_of(95)
    for _ in range(3):                    # E 세 번 = 궁극기 (tests/test_ultimate.py의 cast와 같다)
        p.request_enhance()
        s.step(1)
    s.mouse_at(p.x + 600, p.y + 50)
    s.press()
    s.step(1)
    s.release()
    tiles = []
    t = 0.0
    floor = p.y
    import camera
    for i in range(count):
        img = s.grab()
        ult = next((o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == 'GauntletUlt'), None)
        phase = getattr(ult, 'phase', 'end') if ult else 'end'
        sy = s.screen_of(p.x, floor)[1]                 # 바닥 띠만 (위아래 배경·HUD 없이), 1920 폭을 절반으로
        band = img.crop((0, max(0, sy - 430), 1920, max(0, sy - 430) + 520)).resize((960, 260))
        tiles.append(label(band, f't={t:.2f}s {phase}' + (f' 연쇄 {ult.chain}' if ult and getattr(ult, 'chain', 0) else '')))
        s.step(every)
        t += every * DT
    sheet(tiles, 4, os.path.join(out, f'{tag}.png'))
    camera.focus = None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('scene', choices=('bar', 'ult', 'lines'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--display', type=int)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    s = Shooter(a.display)
    try:
        if a.scene == 'bar':
            shoot_bar(s, a.out)
        elif a.scene == 'ult':
            shoot_ult(s, a.out)
        else:
            import x4_lines
            x4_lines.run(s, a.out)
    finally:
        s.close()


if __name__ == '__main__':
    main()
