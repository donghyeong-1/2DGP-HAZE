"""W1 (2026-12-10) 원형의 검 화면 확인: 실제 창(pico2d)으로 장면마다 찍어 shots/review/W1_*.png로 저장한다.

설정·저장·기록은 임시 폴더 (사용자 파일을 읽지도 쓰지도 않는다). 창은 두 번째 모니터(HAZE_DISPLAY=2 또는 --display 2).
  python tools/shoot_w1.py --display 2                # 전부
  python tools/shoot_w1.py --display 2 pickup moves   # 일부 (pickup rack lost moves ult family hud boss)
잘라 낸 그림은 원래 크기(축소 없음). 전체 화면이 필요한 장면만 절반으로 줄인 판을 따로 붙인다.
"""
import ctypes
import inspect
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, HERE)
OUT = os.path.join(ROOT, 'shots', 'review')
DT = 1 / 60
TMP = tempfile.mkdtemp(prefix='haze_w1_')
os.environ['HAZE_LOG_PATH'] = os.path.join(TMP, 'log.txt')

import options  # noqa: E402
import meta  # noqa: E402
options.PATH = os.path.join(TMP, 'options.json')
meta.PATH = os.path.join(TMP, 'save.json')


class Shooter:
    def __init__(self, display):
        from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, open_canvas
        import config
        SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
        open_canvas(config.SCREEN_W, config.SCREEN_H)
        from window_place import place_window
        place_window(display)
        self.W, self.H = config.SCREEN_W, config.SCREEN_H
        self.buf = (ctypes.c_ubyte * (self.W * self.H * 4))()
        import play_mode
        self.src = inspect.getsource(play_mode.draw)
        for name in ('play_mode', 'relic_mode', 'npc_mode', 'ending_mode'):
            mod = __import__(name)
            mod.update_canvas = lambda: None

    def read(self):
        import pico2d.pico2d as p2
        from PIL import Image
        from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_RenderReadPixels
        SDL_RenderReadPixels(p2.renderer, None, SDL_PIXELFORMAT_RGBA32, self.buf, self.W * 4)
        return Image.frombuffer('RGBA', (self.W, self.H), bytes(self.buf), 'raw', 'RGBA', 0, 1).convert('RGB')

    def game(self):
        from pico2d import clear_canvas
        import play_mode
        import transition
        transition.reveal(0.0)                 # 전환 점묘는 벽시계로 걷힌다: 시뮬레이션은 빠르니 걷힌 상태로 찍는다
        clear_canvas()
        ns = dict(play_mode.__dict__)
        ns['update_canvas'] = lambda: None
        ns['clear_canvas'] = lambda: None
        exec(self.src + '\ndraw()', ns)
        return self.read()

    def mode(self, mod):
        import transition
        transition.reveal(0.0)
        mod.draw()
        return self.read()

    def close(self):
        from pico2d import close_canvas
        close_canvas()


def run(seconds, god=True, each=None):
    import game_framework
    import play_mode
    import effects
    for i in range(int(round(seconds / DT))):
        if god and play_mode.player is not None:
            play_mode.player.hp = play_mode.player.max_hp
        game_framework.frame_time = DT
        play_mode.update()
        if each:
            each(i)
    effects.hit_stop_left = 0.0


def fresh_play(stage=1, weapon=None, blades=False, first=None):
    """새 판: 은신처에서 시작해 stage까지 넘기고 방의 적을 지운다."""
    import camera
    import game_framework
    import game_world
    import play_mode
    import stage as stage_mod
    import transition
    meta.reset()
    if blades:
        meta.take_relic()
    if first:
        meta.set_start_first(first)
    play_mode.hide_cursor = lambda: None
    game_framework.stack[:] = [play_mode]
    play_mode.enter()
    st = play_mode.stage
    for _ in range(stage):
        st = stage_mod.next_stage(st)
    play_mode.stage, play_mode.room = st, st.room
    for o in game_world.world[game_world.LAYER_UI]:
        if hasattr(o, 'stage'):
            o.stage = st
    play_mode.message_time = 0.0
    play_mode.clear_notice = 0.0
    import tutorial
    meta.state['hints'] = list(tutorial.HINTS)
    p = play_mode.player
    if stage:
        for o in list(game_world.world[game_world.LAYER_ENEMY]):
            game_world.remove_object(o)
    if weapon:
        p.give_weapon(weapon)
    camera.snap(p, st.room)
    transition.reveal(0.0)
    return play_mode, st, p


def dummy(x, p, room, hp=10 ** 6, kind='slum'):
    import enemy_kinds
    import game_world
    e = enemy_kinds.make(kind, x, p.y, room, p)
    e.stats = dict(e.stats, speed=0.0, sight=0)
    e.hp = e.max_hp = hp
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return e


def crop_at(img, wx, wy, w, h, dy=0):
    import camera
    sx, sy = camera.to_screen(wx, wy)
    H = img.height
    x0 = int(sx - w / 2)
    y0 = int(H - sy - h / 2 - dy)
    x0 = max(0, min(img.width - w, x0))
    y0 = max(0, min(H - h, y0))
    return img.crop((x0, y0, x0 + w, y0 + h))


def strip(tiles, path, cols=None, label=None):
    from PIL import Image, ImageDraw
    cols = cols or len(tiles)
    tw, th = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new('RGB', (tw * cols, th * rows + (24 if label else 0)), (10, 10, 14))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * tw, (i // cols) * th + (24 if label else 0)))
    if label:
        from PIL import ImageFont
        font = ImageFont.truetype(os.path.join(ROOT, 'assets', 'fonts', 'Galmuri11.ttf'), 12)
        ImageDraw.Draw(out).text((6, 5), label, fill=(230, 230, 230), font=font)
    out.save(path)
    print('저장', path)


# ----------------------------------------------------------------------------------------------------------------
def shoot_pickup(sh):
    """N-00이 쓰러진 뒤 남은 검 (세상) + 고르기 창."""
    import config
    import game_framework
    import origin
    import relic
    import relic_mode
    import stage as stage_mod
    play_mode, st, p = fresh_play(stage=0)
    config.BOSS_INTRO = False
    game_framework.change_mode = lambda m: None
    game_framework.push_mode = lambda m: None
    play_mode._go_stage('stage3')
    st = play_mode.stage
    st.enter_room(stage_mod.boss_room(st), 'L')
    p = play_mode.player
    p.no_death = True
    st.boss.take_damage(10 ** 6, from_x=p.x)
    run(2.0)
    b = st.boss
    b.finish_intro()
    b.phase, b.command_done = 3, True
    b.take_damage(10 ** 7, from_x=p.x)
    run(1.2)
    mid = sh.game()
    run(origin.DEATH_SCENE)
    r = b.relic
    p.x, p.y = r.x - 150, r.floor_y
    p.mouse_x, p.mouse_y = r.x, p.center[1]
    run(0.5)
    world = sh.game()
    strip([crop_at(mid, r.x, r.floor_y + 160, 900, 560), crop_at(world, r.x, r.floor_y + 160, 900, 560)],
          os.path.join(OUT, 'W1_pickup_world.png'), label='N-00 쓰러진 직후 / 장면이 끝나고 다가감 (원래 크기)')
    game_framework.stack[:] = [play_mode, relic_mode]
    relic_mode.relic = r
    relic_mode.enter()
    img = sh.mode(relic_mode)
    img.save(os.path.join(OUT, 'W1_pickup.png'))
    print('저장 W1_pickup.png')
    game_framework.stack[:] = [play_mode]


def shoot_rack(sh):
    import game_framework
    import npc_mode
    play_mode, st, p = fresh_play(stage=0, blades=True, first='blades')
    rack = next(n for n in st.npcs if n.kind == 'armory')
    p.x = rack.x - 160
    run(1.0)
    img = sh.game()
    strip([crop_at(img, rack.x, rack.y + 150, 700, 460)], os.path.join(OUT, 'W1_rack_world.png'),
          label='은신처 무기 걸이 위에 떠 있는 원형의 검 (시작 첫 칸)')
    npc_mode.kind = 'armory'
    npc_mode.player = p
    game_framework.stack[:] = [play_mode, npc_mode]
    npc_mode.enter()
    rows = npc_mode.rows() if hasattr(npc_mode, 'rows') else []
    for i, row in enumerate(rows):
        if 'blades' in str(row):
            npc_mode.selected = i
            break
    img = sh.mode(npc_mode)
    img.save(os.path.join(OUT, 'W1_rack.png'))
    print('저장 W1_rack.png')
    game_framework.stack[:] = [play_mode]


def shoot_lost(sh):
    import ending_mode
    import game_framework
    play_mode, st, p = fresh_play(stage=1, blades=True, first='blades')
    meta.begin_run(p)
    p.death_cause = '실험체 N-07'
    ending_mode.result = 'dead'
    game_framework.stack[:] = [ending_mode]
    ending_mode.enter()
    run_mode(ending_mode, 2.0)
    img = sh.mode(ending_mode)
    img.save(os.path.join(OUT, 'W1_lost.png'))
    print('저장 W1_lost.png')
    import game_world
    import play_mode
    game_world.clear()
    meta.reset()
    meta.take_relic()
    meta.begin_run(play_mode.player)               # 검을 들고 나간 판 (표시가 저장에 남음) -> 포기하고 새로 시작
    play_mode.hide_cursor = lambda: None
    game_framework.stack[:] = [play_mode]
    play_mode.enter()
    run(0.3)
    img = sh.game()
    img.resize((sh.W // 2, sh.H // 2)).save(os.path.join(OUT, 'W1_lost_quit.png'))
    print('저장 W1_lost_quit.png (판을 포기해 잃은 알림, 절반 크기)')


def run_mode(mod, seconds):
    import game_framework
    for _ in range(int(seconds / DT)):
        game_framework.frame_time = DT
        if hasattr(mod, 'update'):
            mod.update()


MOVES = ('orbit', 'combo', 'enh1', 'enh2', 'charge', 'air', 'plunge', 'land', 'dash', 'exec', 'swap')


def _setup_move():
    play_mode, st, p = fresh_play(stage=1, weapon='blades')
    run(0.5)
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    return play_mode, st, p


def shoot_moves(sh, only=None):
    for move in only or MOVES:
        play_mode, st, p = _setup_move()
        w = p.weapon
        room = st.room
        foes = [dummy(p.x + 230, p, room), dummy(p.x + 420, p, room)]
        frames, times, act = [], [], None
        cx, cy = p.x + 160, p.y + 120
        if move == 'orbit':
            times = [0.0, 0.7, 1.4, 2.1]
        elif move == 'combo':
            def act(t):
                if t in (0, 22, 44):
                    p.request_attack()
            times = [0.05, 0.12, 0.42, 0.48, 0.78, 0.86]
        elif move in ('enh1', 'enh2'):
            _gauge(p, 90 if move == 'enh2' else 65)
            for _ in range(2 if move == 'enh2' else 1):
                p.request_enhance()
            p.request_attack()
            times = [0.03, 0.18, 0.24, 0.42, 0.6]        # 강화 타격의 흰 실루엣 순간(0.1·0.3 근처)은 건너뛴다
        elif move == 'charge':
            w.charge_attack()
            foes.append(dummy(p.x + 560, p, room))
            times = [0.04, 0.1, 0.22, 0.36, 0.48]
            cx = p.x + 300
        elif move in ('air', 'plunge'):
            p.y += 150                                   # 방 천장 아래 (낮은 방이라 더 올리면 화면 밖)
            p.on_ground = False
            p.state = 'FALL'
            for e in foes:
                e.x = p.x + (40 if move == 'plunge' else 90)
            if move == 'plunge':
                p.mouse_x, p.mouse_y = p.x, p.y - 400
            w.try_attack()
            times = [0.03, 0.08, 0.14, 0.22, 0.32]
            cx, cy = p.x + 40, p.y - 20
        elif move == 'land':
            foes[0].x = p.x + 150
            w.charge_land(p.x, p.y)
            times = [0.03, 0.1, 0.25, 0.45, 0.7]
            cx = p.x
        elif move == 'dash':
            p.request_dash()
            p.request_attack()
            times = [0.03, 0.08, 0.14, 0.22, 0.32]
            cx = p.x + 260
        elif move == 'exec':
            ex = w.dash_execution(foes[0])
            import game_world
            game_world.add_object(ex, game_world.LAYER_EFFECT)
            times = [0.05, 0.15, 0.26, 0.4, 0.6]
            cx = foes[0].x - 60
        elif move == 'swap':
            p.give_weapon('pipe')
            i = next(i for i, x in enumerate(p.weapons) if x is not None and x.weapon_id == 'blades')
            p.swap_cool = 0.0
            p.swap_weapon(i, strike=True)
            times = [0.03, 0.1, 0.18, 0.28]
            cx = p.x + 200
        t = 0.0
        k = 0
        for target in times:
            while t + 1e-6 < target:
                import effects
                effects.hit_stop_left = 0.0
                if act:
                    act(k)
                run(DT)
                k += 1
                t += DT
            img = sh.game()
            frames.append(crop_at(img, cx, cy, 760, 470))
        strip(frames, os.path.join(OUT, f'W1_moves_{move}.png'), label=f'{move}: ' + ', '.join(f'{x:.2f}s' for x in times))


def _gauge(p, v):
    p.gauge.value = float(v)
    p.gauge.zone = p.gauge._zone_of(float(v))


def shoot_ult(sh):
    play_mode, st, p = _setup_move()
    room = st.room
    foes = [dummy(p.x + 280, p, room), dummy(p.x + 420, p, room), dummy(p.x - 260, p, room)]
    _gauge(p, 95)
    for _ in range(3):
        p.request_enhance()
    p.request_attack()
    frames = []
    times = [0.05, 0.2, 0.32, 0.46, 0.6, 0.78, 0.88, 0.97, 1.1, 1.3]
    t = 0.0
    import effects
    for target in times:
        while t + 1e-6 < target:
            effects.hit_stop_left = 0.0
            run(DT)
            t += DT
        img = sh.game()
        frames.append(crop_at(img, p.x + 80, p.y + 130, 900, 520))
    strip(frames, os.path.join(OUT, 'W1_ult_strip.png'), cols=5, label='진홍 심판: ' + ', '.join(f'{x:.2f}' for x in times))
    _ = foes


def shoot_family(sh):
    tiles = []
    for wid in ('pipe', 'pistol', 'gauntlet', 'chain', 'blades'):
        play_mode, st, p = fresh_play(stage=1, weapon=None if wid == 'pipe' else wid)
        run(0.6)
        a = sh.game()
        p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
        dummy(p.x + 200, p, st.room)
        p.request_attack()
        run(0.1)
        b = sh.game()
        tiles += [crop_at(a, p.x, p.y + 100, 420, 340), crop_at(b, p.x + 80, p.y + 100, 420, 340)]
    strip(tiles, os.path.join(OUT, 'W1_family.png'), cols=2,
          label='철파이프 / 쌍권총 / 건틀릿 / 사슬 / 원형의 검 (서기, 평타 0.1초)')


def shoot_hud(sh):
    play_mode, st, p = fresh_play(stage=1, weapon='blades')
    run(0.8)
    img = sh.game()
    img.save(os.path.join(OUT, 'W1_hud_full.png'))
    img.crop((0, 0, 900, 300)).save(os.path.join(OUT, 'W1_hud.png'))
    img.crop((0, sh.H - 300, 900, sh.H)).save(os.path.join(OUT, 'W1_hud_bottom.png'))
    print('저장 W1_hud.png (왼쪽 위, 원래 크기) W1_hud_bottom.png W1_hud_full.png')


def shoot_boss(sh):
    import balance_sim
    import config
    import game_framework
    import stage as stage_mod
    play_mode, st, p = fresh_play(stage=0, blades=True, first='blades')
    config.BOSS_INTRO = False
    game_framework.change_mode = lambda m: None
    game_framework.push_mode = lambda m: None
    play_mode._go_stage('stage3')
    st = play_mode.stage
    st.enter_room(stage_mod.boss_room(st), 'L')
    p = play_mode.player
    p.no_death = True
    p.give_weapon('blades')
    st.boss.take_damage(10 ** 6, from_x=p.x)
    run(2.0)
    b = st.boss
    b.finish_intro()
    state = {}
    frames = []
    for k in range(8):
        run(0.45, each=lambda i: balance_sim.bot_step(p, 'dodge', 'blades', state))
        img = sh.game()
        frames.append(img.resize((sh.W // 2, sh.H // 2)))
    strip(frames, os.path.join(OUT, 'W1_vs_boss.png'), cols=2, label='N-00과 원형의 검 (봇, 0.45초마다, 절반 크기)')


SCENES = dict(pickup=shoot_pickup, rack=shoot_rack, lost=shoot_lost, moves=shoot_moves, ult=shoot_ult, family=shoot_family,
              hud=shoot_hud, boss=shoot_boss)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('scenes', nargs='*', default=list(SCENES))
    ap.add_argument('--display', type=int, default=None)
    ap.add_argument('--moves', nargs='*')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    sh = Shooter(a.display)
    try:
        for name in a.scenes:
            if name == 'moves':
                shoot_moves(sh, a.moves)
            else:
                SCENES[name](sh)
    finally:
        sh.close()


if __name__ == '__main__':
    main()
