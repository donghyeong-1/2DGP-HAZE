"""X3 쌍권총 확인 촬영 (2026-11-29): 실제 창(모니터 2)에서 게임의 play_mode.draw()를 그대로 찍는다.
설정·저장 파일은 임시 폴더로 돌린다(사용자 것을 건드리지 않는다). 스테이지 1 보스 방(5,0)을 비우고 쓴다.

  python tools/x3_pistol_shots.py shots/review
    -> X3_pistols_ult_seq.png     쌍권총 궁극기 '기탄 포격' 전 과정 (시전부터 0.067초 간격 연속 프레임)
    -> X3_pistols_vs_pipe.png     같은 시각의 쌍권총(왼쪽) / 철파이프(오른쪽) 궁극기 나란히
    -> X3_pistols_ult_up.png      난사 중 마우스를 위로 돌릴 때 (조준을 따라가는지)
    -> X3_pistols_aim.png         평타 조준 여덟 방향 (총알이 조준점으로 가는지)
    -> X3_pistols_shot_seq.png    평타 한 발의 연속 프레임 (킥·반동·섬광·탄피·벽 탄흔)
    -> X3_pistols_rail_seq.png    강화 2단계 '관통 일섬'의 연속 프레임
    -> X3_pistols_reload.png      14발을 다 쓴 뒤 장전 HUD와 저스트 대시 장전
"""
import ctypes
import inspect
import os
import random
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
os.chdir(ROOT)
from PIL import Image, ImageDraw  # noqa: E402

W, H = 1920, 1080
STEP = 4                    # 연속 프레임 간격 (60fps 기준 4프레임 = 0.067초)


class Cam:
    def __init__(self):
        import pico2d.pico2d as p2
        from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, open_canvas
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
        import play_mode
        self.p2 = p2
        self.buf = (ctypes.c_ubyte * (W * H * 4))()
        self.draw_src = inspect.getsource(play_mode.draw)

    def grab(self):
        import sdl2
        from pico2d import clear_canvas
        import play_mode
        clear_canvas()
        ns = dict(play_mode.__dict__)
        ns['update_canvas'] = lambda: None
        ns['clear_canvas'] = lambda: None
        exec(self.draw_src + '\ndraw()', ns)
        sdl2.SDL_RenderReadPixels(self.p2.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32, self.buf, W * 4)
        return Image.frombuffer('RGBA', (W, H), bytes(self.buf), 'raw', 'RGBA', 0, 1).convert('RGB')


def scene(weapon_id, gauge, enemies, stages=0, seed=7):
    """보스 방을 비우고 주인공(무기·게이지)과 적(종류, 주인공에서 x 거리, 체력)을 세운다. stages번 E를 눌러 둔다."""
    import boss_intro
    import camera
    import config
    import effects
    import enemy_kinds
    import game_framework
    import game_world
    import play_mode
    import transition
    random.seed(seed)
    config.BOSS_INTRO = False
    boss_intro.reset_all()
    effects.reset()
    game_framework.stack[:] = [play_mode]
    play_mode.enter()
    p = play_mode.player
    play_mode._go_stage('practice')                       # 연습장: 평평하고 넓다 (불러낸 적에게 맞아도 쓰러지지 않는다)
    stage = play_mode.stage
    for o in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(o)
    p.x = 700.0
    step(20, p)
    camera.snap(p, stage.room)
    transition.reveal(0.0)
    p.give_weapon(weapon_id)
    p.gauge.value = gauge
    p.gauge.zone = p.gauge._zone_of(gauge)
    for _ in range(stages):
        assert p.request_enhance()
    foes = []
    for kind, dx, hp in enemies:
        e = enemy_kinds.make(kind, p.x + dx, p.y, stage.room, p)
        e.hp = e.max_hp = hp
        e.stats = dict(e.stats, speed=0.0)
        game_world.add_object(e, game_world.LAYER_ENEMY)
        foes.append(e)
    step(20, p)
    return p, foes


def step(n, p, aim=None, each=None):
    import camera
    import game_framework
    import play_mode
    for _ in range(n):
        p.hp = p.max_hp
        if aim is not None:
            wx, wy = aim() if callable(aim) else aim
            p.mouse_screen = camera.to_screen(wx, wy)
        if each:
            each()
        game_framework.frame_time = 1 / 60
        play_mode.update()


_FONT = []


def label(img, text):
    from PIL import ImageFont
    if not _FONT:
        fonts = [f for f in os.listdir(os.path.join(ROOT, 'assets', 'fonts')) if f.lower().endswith('.ttf')]
        _FONT.append(ImageFont.truetype(os.path.join(ROOT, 'assets', 'fonts', sorted(fonts)[0]), 22))
    d = ImageDraw.Draw(img)
    w = int(d.textlength(text, font=_FONT[0]))
    d.rectangle((0, 0, 14 + w, 30), fill=(0, 0, 0))
    d.text((7, 4), text, fill=(255, 255, 255), font=_FONT[0])
    return img


def sheet(tiles, cols, path):
    tw, th = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new('RGB', (tw * cols, th * rows))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * tw, (i // cols) * th))
    out.quantize(256, method=Image.Quantize.MEDIANCUT).save(path, optimize=True)   # 저장소에 올리므로 256색으로 (5MB 아래)
    print('저장', path, out.size, os.path.getsize(path) // 1024, 'KB')


def crop_box(p, up=470, down=150):
    """주인공 발 높이를 기준으로 위 up, 아래 down만큼 자른다 (화면 좌표는 위가 0)."""
    import camera
    _sx, sy = camera.to_screen(p.x, p.y)
    y = H - sy
    return (0, max(0, int(y - up)), W, min(H, int(y + down)))


def ult_frames(cam, weapon_id, frames=26, aim_fn=None):
    """궁극기 시전 순간부터 STEP 프레임마다 찍는다. 반환: [(게임 시각, 그림)]"""
    p, foes = scene(weapon_id, 90, [('slum', 330, 9000), ('hound', 620, 9000), ('guard', 900, 9000), ('slum', -420, 9000)], stages=3)
    target = (p.x + 900, p.center[1])
    step(2, p, aim=target)
    p.request_attack()
    out = []
    t = 0.0
    for i in range(frames):
        aim = target
        if aim_fn:
            aim = aim_fn(p, i)
        out.append((t, cam.grab().crop(crop_box(p))))
        step(STEP, p, aim=aim)
        t += STEP / 60
    return out


def main(dest):
    os.makedirs(dest, exist_ok=True)
    cam = Cam()

    # 1) 쌍권총 궁극기 전 과정
    pis = ult_frames(cam, 'pistol', frames=44)
    tiles = [label(img.resize((img.width // 2, img.height // 2), Image.NEAREST), f'pistol t={t:.2f}s') for t, img in pis]
    sheet(tiles, 4, os.path.join(dest, 'X3_pistols_ult_seq.png'))

    # 2) 철파이프와 나란히 (같은 시각)
    pip = ult_frames(cam, 'pipe', frames=44)
    pairs = []
    for (t, a), (_t2, b) in list(zip(pis, pip))[::2]:
        row = Image.new('RGB', (a.width, a.height // 2))
        row.paste(a.resize((a.width // 2, a.height // 2), Image.NEAREST), (0, 0))
        row.paste(b.resize((b.width // 2, b.height // 2), Image.NEAREST), (a.width // 2, 0))
        label(row, f't={t:.2f}s   왼쪽 쌍권총 / 오른쪽 철파이프')
        pairs.append(row)
    sheet(pairs, 1, os.path.join(dest, 'X3_pistols_vs_pipe.png'))

    # 3) 난사 중 위로 돌리기
    def up(p, i):
        return (p.x + 500, p.center[1] + 420) if i >= 9 else (p.x + 900, p.center[1])
    upf = ult_frames(cam, 'pistol', frames=16, aim_fn=up)
    sheet([label(img.resize((img.width // 2, img.height // 2), Image.NEAREST), f't={t:.2f}s') for t, img in upf[4:16:1]][:8], 2,
          os.path.join(dest, 'X3_pistols_ult_up.png'))

    # 4) 평타 조준 여덟 방향
    import math
    tiles = []
    for deg in (0, 30, 60, -30, 150, 180, 210, 100):
        p, foes = scene('pistol', 35, [])
        cx, cy = p.center
        tx, ty = cx + math.cos(math.radians(deg)) * 420, cy + math.sin(math.radians(deg)) * 420
        step(2, p, aim=(tx, ty))
        p.weapon.cooldown = 0
        p.request_attack()
        step(5, p, aim=(tx, ty))
        img = cam.grab()
        d = ImageDraw.Draw(img)
        import camera
        sx, sy = camera.to_screen(tx, ty)
        sy = H - sy
        d.ellipse((sx - 10, sy - 10, sx + 10, sy + 10), outline=(255, 60, 60), width=3)
        tiles.append(label(img.crop(crop_box(p, 640, 300)).resize((960, 470), Image.NEAREST), f'{deg}도 (빨간 원 = 조준점)'))
    sheet(tiles, 2, os.path.join(dest, 'X3_pistols_aim.png'))

    # 5) 평타 한 발: 킥·반동·섬광·탄피, 벽 쪽으로 쏴서 탄흔
    p, foes = scene('pistol', 35, [('slum', 380, 9000)])
    tgt = (p.x + 380, foes[0].center[1])
    step(2, p, aim=tgt)
    tiles = []
    for i in range(8):
        if i in (0, 3):
            p.weapon.cooldown = 0
            p.request_attack()
        tiles.append(label(cam.grab().crop(crop_box(p, 380, 140)).resize((960, 260), Image.NEAREST), f'평타 {i * 2}프레임'))
        step(2, p, aim=tgt)
    p.weapon.cooldown = 0
    wall = (p.x - 3000, p.center[1] + 40)
    step(2, p, aim=wall)
    p.request_attack()
    step(40, p, aim=wall)
    tiles.append(label(cam.grab().crop(crop_box(p, 380, 140)).resize((960, 260), Image.NEAREST), '왼쪽 벽에 쏜 뒤 0.67초 (탄흔)'))
    sheet(tiles, 1, os.path.join(dest, 'X3_pistols_shot_seq.png'))

    # 6) 강화 2단계 관통 일섬
    p, foes = scene('pistol', 90, [('slum', 380, 9000), ('hound', 760, 9000)], stages=2)
    tgt = (p.x + 900, foes[0].center[1])
    step(2, p, aim=tgt)
    p.request_attack()
    tiles = []
    for i in range(8):
        tiles.append(label(cam.grab().crop(crop_box(p, 380, 140)).resize((960, 260), Image.NEAREST), f'관통 일섬 {i * 2}프레임'))
        step(2, p, aim=tgt)
    sheet(tiles, 1, os.path.join(dest, 'X3_pistols_rail_seq.png'))

    # 7) 장전: 14발 다 쓰기 -> 장전 막대 -> 저스트 대시 대신 바로 채우기(finish_reload)
    p, foes = scene('pistol', 35, [('slum', 600, 9000)])
    tgt = (p.x + 600, foes[0].center[1])
    for _ in range(14):
        p.weapon.cooldown = 0
        p.request_attack()
        step(1, p, aim=tgt)
    step(12, p, aim=tgt)
    a = cam.grab()
    ammo = p.weapon.ammo
    p.weapon.finish_reload('장전')
    step(4, p, aim=tgt)
    b = cam.grab()
    sheet([label(a, f'14발 뒤 장전 중 (ammo {ammo})'), label(b, '저스트 대시로 장전이 끝난 순간')], 1,
          os.path.join(dest, 'X3_pistols_reload.png'))
    from pico2d import close_canvas
    close_canvas()


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'shots', 'review'))
