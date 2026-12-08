"""PC1 (2026-12-09) pixelcore 방 하나 시험의 전·후 촬영: 구역 1 슬럼의 전투방 pillars_08을 실제 창(모니터 2)에서 실제 그리기 코드로 찍는다.
설정·저장 파일은 임시 폴더로 돌린다. 같은 시드·같은 프레임 수라 ROOM_ART만 바꿔 찍으면 같은 순간이다.

  python tools/pc1_shots.py <출력 폴더> [tiles|baked|baked_nolight]     장면을 pc1_<장면>.png로 찍는다
  python tools/pc1_shots.py --board <전 폴더> <후 폴더> <비교판 폴더> [빛 끈 폴더]
  python tools/pc1_shots.py --layers <bake_room 작업 폴더> <후 폴더> <비교판 폴더>
        PC1_before_after_<장면>.png(전체 화면 전·후), PC1_crop_<부분>.png(원래 크기로 자른 전·후), PC1_light_onoff.png

장면: a_enter 방에 막 들어선 조용한 순간 / b_fight 적과 싸우는 순간(봇) / c_dark 어두운 구석 / c_lamp 등불 아래 /
      d_on_plank 얇은 발판 위 / d_under_plank 발판 아래 / e_critical 위험 구간 / e_overload 오버로드 순간 / f_cleared 방 클리어 뒤 문
"""
import ctypes
import os
import random
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.chdir(ROOT)
from PIL import Image, ImageDraw  # noqa: E402

SCENES = ('a_enter', 'b_fight', 'c_dark', 'c_lamp', 'd_on_plank', 'd_under_plank', 'e_critical', 'e_overload', 'f_cleared')
W, H = 1920, 1080
TEMPLATE = 'pillars_08'                # hall_01은 실제 판에서 거의 안 나온다(400판에 1번): 12%의 판에 나오는 33x18 방
# 원래 크기로 자를 부분 (PIL 좌표: 위가 0). 카메라가 방 왼쪽 끝에 붙은 a_enter 화면 기준
#   wall_corner: 떠 있는 돌덩이(왼쪽) 모서리와 그 아래 등, plank: 가운데 비계 판자와 돌판, lamp: 오른쪽 등과 둘레,
#   floor: 바닥 윗면, door: 왼쪽 문 (pillars_08)
CROPS = {'wall_corner': (240, 500, 560, 840), 'plank': (700, 500, 1180, 760), 'lamp': (1400, 520, 1760, 900),
         'floor': (200, 860, 900, 1080), 'door': (0, 700, 300, 1080)}


def shoot(out, art='tiles'):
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
    config.ROOM_ART = 'tiles' if art == 'tiles' else 'baked'
    if art == 'baked_nolight':
        config.ROOM_LIGHTMAP = False
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
    open_canvas(config.SCREEN_W, config.SCREEN_H)
    from window_place import place_window
    place_window(2)
    import balance_sim
    import boss_intro
    import camera
    import effects
    import game_framework
    import game_world
    import play_mode
    import transition
    import zone_card
    play_mode.update_canvas = lambda: None
    config.BOSS_INTRO = False
    buf = (ctypes.c_ubyte * (W * H * 4))()

    def grab(name):
        play_mode.draw()
        sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32, buf, W * 4)
        Image.frombuffer('RGBA', (W, H), bytes(buf), 'raw', 'RGBA', 0, 1).convert('RGB').save(os.path.join(out, f'pc1_{name}.png'))
        p2.update_canvas()

    def new_run(seed):
        random.seed(seed)
        boss_intro.reset_all()
        effects.reset()
        game_framework.stack[:] = [play_mode]
        play_mode.enter()
        play_mode._test_jump('stage1')
        st = play_mode.stage
        coord = sorted(c for c in st.layout if st.type_of(c) == 'combat')[0]
        st.layout[coord]['template'] = TEMPLATE           # 시험할 방을 구역 1의 첫 전투방에 놓는다 (슬럼 테마 cell)
        st.templates[coord] = TEMPLATE                    # 판마다 고르는 변형 모양(stage._pick_template)보다 앞서게
        st.layout[coord].pop('high_haze', None)
        st.enter_room(coord, 'L')
        play_mode.room = st.room
        camera.snap(play_mode.player, st.room)
        return play_mode.player

    def run(n, god=True, bot=None, state=None):
        p = play_mode.player
        for _ in range(n):
            zone_card.freezing = False
            for o in list(game_world.world[game_world.LAYER_UI]):
                if isinstance(o, zone_card.ZoneCard):
                    game_world.remove_object(o)
            if bot:
                balance_sim.bot_step(p, bot, 'pipe', state)
            if god:
                p.hp = max(p.hp, p.max_hp * 0.6)
            game_framework.frame_time = 1 / 60
            play_mode.update()
        transition.reveal(0.0)
        transition.tick(5.0)

    def place(p, x, y, face=1):
        p.x, p.y, p.vx, p.vy = x, y, 0, 0
        p.mouse_screen = (1500 if face > 0 else 400, 520)
        camera.snap(p, play_mode.stage.room)

    def clear_enemies():
        for o in list(game_world.world[game_world.LAYER_ENEMY]):
            game_world.remove_object(o)

    def gauge(p, v):
        p.gauge.value = v
        p.gauge.zone = p.gauge._zone_of(v)

    t = config.TILE
    # (1) 방에 막 들어선 조용한 순간
    p = new_run(21)
    p.set_loadout('pipe', 'pistol')
    run(24)
    p.mouse_screen = (1500, 520)
    run(1)
    grab('a_enter')
    # (2) 적과 싸우는 순간: 봇이 철파이프로 싸운다 (타격 이펙트·탄환·적 예고)
    p = new_run(22)
    p.set_loadout('pipe', 'pistol')
    state = {}
    run(150, bot='dodge', state=state)
    grab('b_fight')
    # (3) 어두운 구석(왼쪽 위 긴 발판의 왼쪽 끝)과 등불 아래(가운데 얇은 발판 위)
    p = new_run(23)
    p.set_loadout('pipe', 'pistol')
    clear_enemies()
    run(10)
    place(p, 3.5 * t, 13 * t)
    run(20)
    grab('c_dark')
    place(p, 16.5 * t, 9 * t)
    run(20)
    grab('c_lamp')
    # (4) 얇은 발판 위에 선 모습과 그 아래(왼쪽 떠 있는 기둥 위)를 지나는 모습
    place(p, 9 * t, 13 * t, -1)
    run(20)
    grab('d_on_plank')
    place(p, 5.5 * t, 9 * t)
    p.right = True
    run(14)
    p.right = False
    grab('d_under_plank')
    # (5) 위험 구간(붉은 화면 효과)과 오버로드 순간
    p = new_run(24)
    p.set_loadout('pipe', 'pistol')
    run(30)
    gauge(p, p.gauge.cap - config.CRITICAL_MARGIN + 3)
    run(20)
    grab('e_critical')
    gauge(p, p.gauge.cap - 0.5)
    p.gauge.add(5, 'hit')
    run(6)
    grab('e_overload')
    # (6) 방 클리어 뒤 문이 열린 모습
    p = new_run(25)
    p.set_loadout('pipe', 'pistol')
    run(10)
    clear_enemies()
    run(200)
    place(p, 4 * t, 2 * t, -1)
    run(10)
    grab('f_cleared')
    close_canvas()
    print('ok', out)


def _label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 8 * len(text) + 16, 22), fill=(0, 0, 0))
    d.text((6, 5), text, fill=(255, 255, 120))
    return im


def board(before, after, out, nolight=None):
    os.makedirs(out, exist_ok=True)
    made = []
    for s in SCENES:
        a, b = os.path.join(before, f'pc1_{s}.png'), os.path.join(after, f'pc1_{s}.png')
        if not (os.path.exists(a) and os.path.exists(b)):
            continue
        im = Image.new('RGB', (W, H * 2 + 20), (20, 20, 24))
        im.paste(_label(Image.open(a), f'BEFORE {s}'), (0, 0))
        im.paste(_label(Image.open(b), f'AFTER {s}'), (0, H + 20))
        name = f'PC1_before_after_{s}.png'
        im.save(os.path.join(out, name))
        made.append(name)
    rows = ('a_enter', 'c_dark', 'c_lamp', 'd_on_plank', 'f_cleared')
    for part, box in CROPS.items():                    # 원래 크기로 자른 전·후: 장면마다 한 줄(왼쪽 전, 오른쪽 후)
        cw, ch = box[2] - box[0], box[3] - box[1]
        have = [s for s in rows if os.path.exists(os.path.join(after, f'pc1_{s}.png'))]
        if not have:
            continue
        im = Image.new('RGB', (cw * 2 + 30, (ch + 10) * len(have)), (20, 20, 24))
        for r, s in enumerate(have):
            for c, folder in enumerate((before, after)):
                src = Image.open(os.path.join(folder, f'pc1_{s}.png')).crop(box)
                im.paste(_label(src, f'{"BEFORE" if c == 0 else "AFTER"} {s}'), (c * (cw + 30), r * (ch + 10)))
        name = f'PC1_crop_{part}.png'
        im.save(os.path.join(out, name))
        made.append(name)
    if nolight:                                        # 빛 지도를 켠 것과 끈 것 (같은 순간)
        have = [s for s in ('c_dark', 'c_lamp', 'b_fight') if os.path.exists(os.path.join(nolight, f'pc1_{s}.png'))]
        hw, hh = W // 2, H // 2
        im = Image.new('RGB', (W + 20, (H + 20) * len(have)), (20, 20, 24))
        for r, s in enumerate(have):
            off = Image.open(os.path.join(nolight, f'pc1_{s}.png'))
            on = Image.open(os.path.join(after, f'pc1_{s}.png'))
            im.paste(_label(off.resize((hw, hh), Image.NEAREST), f'LIGHT MAP OFF {s} (1/2)'), (0, r * (H + 20)))
            im.paste(_label(on.resize((hw, hh), Image.NEAREST), f'LIGHT MAP ON {s} (1/2)'), (hw + 20, r * (H + 20)))
            p = _player_box(on)
            im.paste(_label(off.crop(p), 'OFF 1x'), (0, r * (H + 20) + hh + 10))
            im.paste(_label(on.crop(p), 'ON 1x'), (hw + 20, r * (H + 20) + hh + 10))
        im.save(os.path.join(out, 'PC1_light_onoff.png'))
        made.append('PC1_light_onoff.png')
    print(len(made), '장:', ', '.join(made))


def _player_box(im):
    """빛 지도 비교판에서 원래 크기로 자를 곳: 화면 가운데 아래쪽 (카메라가 주인공을 가운데 둔다)."""
    return (W // 2 - 480, H // 2 - 200, W // 2 + 480, H // 2 + 280)


def _checker(w, h, cell=16):
    im = Image.new('RGB', (w, h), (60, 60, 66))
    d = ImageDraw.Draw(im)
    for y in range(0, h, cell):
        for x in range((y // cell) % 2 * cell, w, cell * 2):
            d.rectangle((x, y, x + cell - 1, y + cell - 1), fill=(90, 90, 98))
    return im


def layers(work, after, out):
    """PC1_layers.png (원경·중경·방·발판·빛 지도를 따로, 그리고 게임 화면) · PC1_views.png (pixelcore 보기: 알베도·빛·최종).
    work: tools/bake_room.py 작업 폴더 (out/all*.png가 있는 곳). 그림은 절반으로 줄여 한 판에 (원래 크기는 assets/와 작업 폴더에)"""
    rooms, bg = os.path.join(ROOT, 'assets', 'rooms'), os.path.join(ROOT, 'assets', 'backgrounds')
    key = f'{TEMPLATE}_cell'
    tiles = [('far_cell_pc.png (far, fixed)', os.path.join(bg, 'far_cell_pc.png'), False),
             ('mid_cell_pc.png (mid, parallax, alpha)', os.path.join(bg, 'mid_cell_pc.png'), True),
             (f'{key}.png (room, alpha)', os.path.join(rooms, key + '.png'), True),
             (f'{key}_planks.png (thin platforms)', os.path.join(rooms, key + '_planks.png'), True),
             (f'{key}_light.png (light map, multiply)', os.path.join(rooms, key + '_light.png'), False),
             ('in game, combined (a_enter)', os.path.join(after, 'pc1_a_enter.png'), False)]
    hw, hh = 990, 540
    im = Image.new('RGB', (hw * 2 + 20, (hh + 30) * 3), (20, 20, 24))
    for i, (label, path, alpha) in enumerate(tiles):
        src = Image.open(path).convert('RGBA')
        src = src.crop((0, 0, min(src.width, 1980), src.height)).resize((min(src.width, 1980) // 2, src.height // 2), Image.NEAREST)
        base = _checker(src.width, src.height) if alpha else Image.new('RGB', src.size)
        base.paste(src, (0, 0), src)
        x, y = (i % 2) * (hw + 20), (i // 2) * (hh + 30)
        im.paste(_label(base, label + ' 1/2'), (x, y))
    im.save(os.path.join(out, 'PC1_layers.png'))
    vo = os.path.join(work, 'out')
    views = [('pixelcore albedo', 'all_albedo.png'), ('pixelcore light', 'all_light.png'), ('pixelcore final (1x = 2px dot)', 'all.png'),
             ('pixelcore normal', 'all_normal.png')]
    im = Image.new('RGB', (hw * 2 + 20, (hh + 10) * 2), (20, 20, 24))
    for i, (label, f) in enumerate(views):
        im.paste(_label(Image.open(os.path.join(vo, f)).convert('RGB'), label), ((i % 2) * (hw + 20), (i // 2) * (hh + 10)))
    im.save(os.path.join(out, 'PC1_views.png'))
    print('PC1_layers.png, PC1_views.png')


if __name__ == '__main__':
    if sys.argv[1] == '--board':
        board(*sys.argv[2:6])
    elif sys.argv[1] == '--layers':
        layers(*sys.argv[2:5])
    else:
        shoot(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'tiles')
