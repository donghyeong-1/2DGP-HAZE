"""W2 (2026-12-10) 원형의 검 뒷정리·사거리·증강 화면 확인: 실제 창(pico2d)에서 tools/frame_check.py와 같은 프레임 순서
(입력 -> draw -> update -> draw, 정지는 지우지 않는다)로 돌리며 정해 둔 순간을 잘라 shots/review/W2_*.png로 저장한다.

설정·저장은 임시 폴더 (사용자 파일을 읽지도 쓰지도 않는다). 창은 두 번째 모니터(--display 2).
  python tools/shoot_w2.py --display 2                  # 전부
  python tools/shoot_w2.py --display 2 frames reach     # 일부 (frames reach muts cards)
  python tools/shoot_w2.py --display 2 reach --tag before   # 예전 코드(임시 worktree)에서 사거리 판만 (비교용)
잘라 낸 그림은 원래 크기(축소 없음). 전체 화면이 필요한 장면만 절반으로 줄인 판을 따로 붙인다.
"""
import ctypes
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import frame_check as fc  # noqa: E402

OUT = os.path.join(ROOT, 'shots', 'review')


class Window:
    def __init__(self, display):
        from pico2d import SDL_HINT_RENDER_SCALE_QUALITY, SDL_SetHint, open_canvas
        import config
        SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, b'0')
        open_canvas(config.SCREEN_W, config.SCREEN_H)
        from window_place import place_window
        place_window(display)
        fc._quiet_modes()
        self.W, self.H = config.SCREEN_W, config.SCREEN_H
        self.buf = (ctypes.c_ubyte * (self.W * self.H * 4))()

    def read(self):
        import pico2d.pico2d as p2
        from PIL import Image
        from sdl2 import SDL_PIXELFORMAT_RGBA32, SDL_RenderPresent, SDL_RenderReadPixels
        SDL_RenderReadPixels(p2.renderer, None, SDL_PIXELFORMAT_RGBA32, self.buf, self.W * 4)
        SDL_RenderPresent(p2.renderer)
        return Image.frombuffer('RGBA', (self.W, self.H), bytes(self.buf), 'raw', 'RGBA', 0, 1).convert('RGB')

    def close(self):
        from pico2d import close_canvas
        close_canvas()


def crop_at(img, wx, wy, w, h):
    import camera
    sx, sy = camera.to_screen(wx, wy)
    x0 = max(0, min(img.width - w, int(sx - w / 2)))
    y0 = max(0, min(img.height - h, int(img.height - sy - h / 2)))
    return img.crop((x0, y0, x0 + w, y0 + h))


def strip(tiles, path, cols=None, label=None, notes=None):
    from PIL import Image, ImageDraw, ImageFont
    cols = cols or len(tiles)
    tw, th = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    top = 24 if label else 0
    out = Image.new('RGB', (tw * cols, th * rows + top), (10, 10, 14))
    font = ImageFont.truetype(os.path.join(ROOT, 'assets', 'fonts', 'Galmuri11.ttf'), 12)
    d = ImageDraw.Draw(out)
    for i, t in enumerate(tiles):
        x, y = (i % cols) * tw, (i // cols) * th + top
        out.paste(t, (x, y))
        if notes:
            d.text((x + 6, y + 4), notes[i], fill=(255, 236, 160), font=font)
    if label:
        d.text((6, 5), label, fill=(230, 230, 230), font=font)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    print('저장', os.path.relpath(path, ROOT))


class Grab:
    """Runner.on_draw: 정해 둔 프레임(입력 뒤 프레임 수)에 화면을 읽어 둔다."""

    def __init__(self, win, at, where, base=0):
        self.win, self.at, self.where, self.base = win, set(at), where, base
        self.got = []

    def __call__(self, r):
        n = r.frame - self.base
        if n in self.at and not any(f == n for f, _ in self.got):
            img = self.win.read()
            x, y, w, h = self.where()
            self.got.append((n, crop_at(img, x, y, w, h)))


# ----------------------------------------------------------------------------------------------------------------
def shoot_frames12(win):
    """증강 12개를 모두 든 채로 원형의 검 장면 전부 (실제 창). W2_frames_all12.png"""
    fc.GIVE[:] = fc.blade_mutations()
    try:
        shoot_frames(win, fc.BLADES_SCENES, 'W2_frames_all12.png', '증강 12개를 모두 든 채로, ')
    finally:
        fc.GIVE[:] = []


def shoot_frames(win, scenes=None, out='W2_frames_all.png', head=''):
    """frame_check의 장면을 모두 실제 창에서 (매 프레임 그린다). 장면마다 넷을 잘라 한 판에."""
    import play_mode
    rows, notes = [], []
    for name, scene in (scenes or fc.BLADES_SCENES + fc.OTHER_ULTS):
        grabs = {}

        def on_draw(r, grabs=grabs):
            p = play_mode.player
            if p is None:
                return
            n = r.frame - 24                                  # 장면마다 처음 0.4초(24프레임)는 서 있기
            if n in (30, 36, 48, 70) and n not in grabs:
                grabs[n] = crop_at(win.read(), p.x + 120, p.y + 120, 640, 400)
        r = fc.Runner(on_draw=on_draw)
        ok = scene(r)
        print(f'  {name}: 그림 {r.draws}장', '' if ok else '(동작이 안 나감)')
        shots = [grabs[k] for k in sorted(grabs)][:4]
        while len(shots) < 4:
            shots.append(shots[-1] if shots else win.read().resize((640, 400)))
        rows += shots
        notes += [f'{name} {k}' for k in sorted(grabs)][:4] + [''] * (4 - len(grabs))
    half = [t.resize((t.width // 2, t.height // 2)) for t in rows]
    strip(half, os.path.join(OUT, out), cols=8, notes=notes,
          label=head + '실제 창, 입력 -> draw -> update -> draw, 정지 그대로: 모든 장면이 끝까지 돌았다 (절반 크기)')


def shoot_reach(win, tag='after'):
    """사거리 판: 같은 자리(가까운 모서리가 몸 가운데에서 300px)의 적에게 1·2·3타, 적이 없을 때 허공 찌르기. 원래 크기."""
    import blades
    import effects
    tiles, notes = [], []
    for i in range(3):
        for foe in (True, False):
            play_mode, st, p = fc.fresh_play()
            r = fc.Runner()
            r.run(0.4)
            fc.aim(p, 600)
            e = None
            if foe:
                e = fc.dummy(p.x + 320, p, st.room)
                left, _, _, _ = e.rect()
                e.x += (p.center[0] + 300) - left
            w = p.weapon
            peak = (6, 7, 9)[i]
            grab = Grab(win, {peak}, lambda: (p.x + 230, p.y + 110, 620, 300), base=r.frame)
            r.on_draw = grab

            def go(p, i=i):
                w.combo, w.combo_left = i, (1.0 if i else 0.0)
                w.cooldown = 0.0
                p.request_attack()
                effects.hit_stop_left = 0.0
            hp = e.hp if e else 0
            r.step(go)
            for _ in range(peak + 2):
                effects.hit_stop_left = 0.0
                r.step()
            tiles.append(grab.got[0][1] if grab.got else win.read().crop((0, 0, 620, 300)))
            hit = e is not None and e.hp < hp
            notes.append(f'{i + 1}타 ' + (('맞음' if hit else '안 맞음') if foe else '허공') + f'  REACH {blades.REACH[i]}')
    strip(tiles, os.path.join(OUT, f'W2_reach_{tag}.png'), cols=2, notes=notes,
          label=f'{tag}: 적의 가까운 모서리 = 몸 가운데에서 300px (원래 크기)')


def _mut_scene(win, muts, plan, where, at, name, label, foes=(260, 330), gauge=50):
    """증강을 준 채 plan(runner, p, foes)을 돌리며 at 프레임을 잘라 한 판으로."""
    import mutations
    play_mode, st, p = fc.fresh_play()
    for m in muts:
        mutations.give(p, m)
    r = fc.Runner()
    r.run(0.4)
    fc.aim(p, 600)
    fc.set_gauge(p, gauge)
    es = [fc.dummy(p.x + d, p, st.room) for d in foes]
    grab = Grab(win, at, lambda: where(p, es), base=r.frame)
    r.on_draw = grab
    plan(r, p, es)
    tiles = [t for _, t in sorted(grab.got, key=lambda g: g[0])]
    strip(tiles, os.path.join(OUT, f'W2_{name}.png'), cols=min(4, len(tiles)), label=label,
          notes=[f'{f}' for f, _ in sorted(grab.got, key=lambda g: g[0])])


def _thrusts(n, gap=16):
    def plan(r, p, es):
        w = p.weapon
        for k in range(n):
            def go(p):
                w.combo, w.combo_left, w.cooldown = 0, 0.0, 0.0
                p.request_attack()
            r.step(go)
            for _ in range(gap):
                r.step()
    return plan


def shoot_muts(win):
    import mutations as mu
    near = lambda p, es: (es[0].x - 40, es[0].y + 140, 760, 440)       # noqa: E731
    body = lambda p, es: (p.x + 120, p.y + 120, 760, 440)              # noqa: E731

    # 박힌 검: 찌르기 셋 -> 3타 터뜨리기 / 진화 검 비
    def stick_plan(r, p, es):
        _thrusts(2)(r, p, es)
        w = p.weapon

        def third(p):
            w.combo, w.combo_left, w.cooldown = 2, 1.0, 0.0
            p.request_attack()
        r.step(third)
        r.run(0.8)
    _mut_scene(win, ('bstick_wound', 'bstick_burst', 'bstick_mark'), stick_plan, near, (10, 20, 34, 42, 46, 52, 60, 72),
               'mut_stick', '박힌 검: 찌르기 둘이 적에 꽂혀 남는다(표식도 쌓임) -> 3타가 뽑아 터뜨린다 (원래 크기)')
    _mut_scene(win, ('bstick_wound', 'bstick_burst', 'bstick_evo'), lambda r, p, es: (_thrusts(3)(r, p, es), r.run(1.4)), near,
               (34, 52, 58, 64, 70, 76, 84, 100), 'mut_stick_evo', '진화 검 비: 셋째 자루가 박히는 순간 여섯 자루가 그 적 위로 쏟아진다 (원래 크기)')

    # 돌아오는 검: 네 자루 2타 + 되돌아 베기 / 진화 부채 베기
    def ret_plan(r, p, es):
        w = p.weapon
        r.step(lambda p: (setattr(w, 'combo', 0), setattr(w, 'cooldown', 0.0), p.request_attack()))
        r.run(0.3)
        r.step(lambda p: (setattr(w, 'cooldown', 0.0), p.request_attack()))
        r.run(0.8)
    _mut_scene(win, ('bret_cut', 'bret_quad', 'bret_reach'), ret_plan, body, (6, 12, 16, 24, 26, 30, 34, 40),
               'mut_return', '돌아오는 검: 1타 -> 2타 네 자루, 돌아오는 길에 한 번 더 (원래 크기)')

    def fan_plan(r, p, es):
        _thrusts(1, 0)(r, p, es)
        w = p.weapon
        for _ in range(2):
            r.step(lambda p: (setattr(w, 'cooldown', 0.0), p.request_attack()))
        r.run(0.9)
    _mut_scene(win, ('bret_evo',), fan_plan, lambda p, es: (p.x + 160, p.y + 120, 900, 520), (4, 8, 12, 16, 18, 20, 22, 26),
               'mut_return_evo', '진화 부채 베기: 3타 쓸기 뒤 반대로 더 넓게 되쓸며 밀어낸다 (원래 크기)', foes=(240, 400))

    # 맴도는 검: 검 방패 / 휘도는 검 / 진화 검 감옥
    def guard_plan(r, p, es):
        from projectile import Scrap
        import game_world
        r.step(lambda p: game_world.add_object(Scrap(p.x + 300, p.center[1] + 10, -1, 420.0, 5, p.room, p), game_world.LAYER_EFFECT))
        r.run(0.9)
    _mut_scene(win, ('borbit_guard',), guard_plan, lambda p, es: (p.x + 80, p.y + 110, 640, 360), (8, 14, 18, 20, 22, 26, 30, 40),
               'mut_orbit_guard', '검 방패: 날아온 쇳조각을 제자리의 검이 날아가 쳐낸다 (원래 크기)', foes=())

    def whirl_plan(r, p, es):
        p.face_dir = 1
        r.step(lambda p: p.request_dash())
        r.run(1.0)
    _mut_scene(win, ('borbit_dash',), whirl_plan, lambda p, es: (p.x, p.y + 110, 760, 420), (14, 17, 20, 23, 26, 29, 32, 40),
               'mut_orbit_whirl', '휘도는 검: 대시가 끝나면 검이 몸 둘레를 한 바퀴 돌며 벤다 (원래 크기)', foes=(330,))

    def prison_plan(r, p, es):
        p.face_dir = 1
        r.step(lambda p: (p.request_dash(), fc.press(p)))
        r.step(fc.release)
        r.run(1.4)
    _mut_scene(win, ('borbit_evo',), prison_plan, lambda p, es: (es[0].x, es[0].y + 110, 760, 440), (14, 20, 26, 34, 42, 48, 52, 60),
               'mut_orbit_evo', '진화 검 감옥: 대시 공격에 맞은 적을 여섯 자루가 둘러싸 묶고 한꺼번에 꽂힌다 (원래 크기)', foes=(200,))
    _ = mu


def shoot_cards(win):
    """증강 고르기 창(원형의 검 카드 셋)과 일시정지의 가진 증강."""
    import game_framework
    import mutation_mode
    import mutations
    import pause_mode
    play_mode, st, p = fc.fresh_play()
    fc.Runner().run(0.3)
    mutations.give(p, 'bstick_wound')
    mutation_mode.setup(p, ['bstick_burst', 'bret_cut', 'borbit_guard'])
    game_framework.stack[:] = [play_mode, mutation_mode]
    mutation_mode.update_canvas = lambda: None
    mutation_mode.enter()
    import game_framework as gf
    for _ in range(90):
        gf.frame_time = fc.DT
        if hasattr(mutation_mode, 'update'):
            mutation_mode.update()
    import transition
    transition.reveal(0.0)
    mutation_mode.draw()
    win.read().save(os.path.join(OUT, 'W2_cards.png'))
    print('저장 shots/review/W2_cards.png')
    for m in ('bstick_burst', 'bstick_evo', 'bret_cut', 'borbit_pulse'):
        mutations.give(p, m)
    game_framework.stack[:] = [play_mode, pause_mode]
    pause_mode.update_canvas = lambda: None
    pause_mode.enter()
    pause_mode.draw()
    win.read().save(os.path.join(OUT, 'W2_pause.png'))
    print('저장 shots/review/W2_pause.png')
    game_framework.stack[:] = [play_mode]


SCENES = dict(frames=shoot_frames, frames12=shoot_frames12, reach=shoot_reach, muts=shoot_muts, cards=shoot_cards)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('scenes', nargs='*', default=list(SCENES))
    ap.add_argument('--display', type=int, default=None)
    ap.add_argument('--tag', default='after')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    global OUT
    if a.out:
        OUT = a.out
    win = Window(a.display)
    try:
        for name in a.scenes:
            if name == 'reach':
                shoot_reach(win, a.tag)
            else:
                SCENES[name](win)
    finally:
        win.close()


if __name__ == '__main__':
    main()
