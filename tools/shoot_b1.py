"""B1 (2026-12-11) 원형의 검 칸마다 실제 창 사진: 연습장에서 칸마다 시작 / 한창 / 닿음 세 장을 원래 크기로 찍는다.

사용자 (12/11) "원형의 검 공중 공격시 항상 아래로만 공격하고, 궁극기랑 강화단계에 따른 스킬들의 차별점을 만들어라 ...
이펙트도 좀더 있어야할듯". 바꾸기 전('before')과 뒤('after')를 같은 장면·같은 프레임으로 찍어 나란히 놓는다.

tools/frame_check.py와 같은 프레임 순서(입력 -> draw -> update -> draw, 정지는 지우지 않는다)로 돌린다.
설정·저장은 임시 폴더 (사용자 파일을 읽지도 쓰지도 않는다). 창은 두 번째 모니터(--display 2).
  python tools/shoot_b1.py --display 2 --tag before            # 모든 칸 -> shots/review/b1/before/<칸>.png
  python tools/shoot_b1.py --display 2 --tag after combo enh1  # 일부 칸
  python tools/shoot_b1.py --pair                              # before·after를 위아래로 붙인 판 shots/review/B1_cells_<칸>.png
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import frame_check as fc  # noqa: E402

OUT = os.path.join(ROOT, 'shots', 'review')
W, H = 760, 470                    # 잘라 내는 크기 (원래 크기, 축소 없음)


def practice_play(weapon='blades', muts=()):
    """연습장에 들어가 원형의 검을 받고, 연습장 허수아비를 치운다 (자리를 장면마다 정하려고)."""
    import game_world
    import mutations
    import play_mode
    import practice
    fc.fresh_play(stage=0, weapon=None)
    play_mode._go_stage('practice')
    st, p = play_mode.stage, play_mode.player
    practice.set_weapon(p, weapon)
    i = next(k for k, w in enumerate(p.weapons) if w is not None and w.weapon_id == weapon)
    p.swap_weapon(i, strike=False)
    for e in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(e)
    for mid in muts:
        mutations.give(p, mid)
    import camera
    camera.snap(p, st.room)
    return st, p


def foes(p, st, xs, y=None):
    return [fc.dummy(p.x + d, p, st.room, y=y) for d in xs]


def enh(level, gauge=None):
    def go(p):
        fc.set_gauge(p, gauge or (95 if level >= 3 else 90 if level == 2 else 65))
        for _ in range(level):
            p.request_enhance()
    return go


def chain(*fs):
    def go(p):
        for f in fs:
            f(p)
    return go


def air(lift=150):
    def go(p):
        fc._airborne(p, lift)
    return go


def aim(dx, dy=0.0):
    def go(p):
        fc.aim(p, dx, dy)
    return go


def dash(p):
    p.request_dash()


# 칸: 이름 -> (설명, 준비(st, p) -> {프레임: 입력}, 찍을 프레임 셋 (시작·한창·닿음), 자른 가운데 (p 기준 dx, dy))
def cell(desc, prep, frames, at=(160, 110), muts=(), weapon='blades', size=None, cols=3, band=False):
    return dict(desc=desc, prep=prep, frames=frames, at=at, muts=muts, weapon=weapon, size=size or (W, H), cols=cols, band=band)


def watch_band(seen):
    """B1-fix 디버그 판: 공중 평타·내려찍기를 누른 순간의 판정 띠 (시작점, 방향, 길이, 반폭)를 seen에 적는다."""
    import blades
    spin, plunge = blades.Blades._attack_spin, blades.Blades._attack_plunge

    def spin2(self, enhanced):
        if not enhanced:
            (cx, cy), (ax, ay), k = self.owner.center, self._aim(), self._reach()
            seen.append((cx, cy, ax, ay, blades.RAIN['length'] * k - blades.RAIN['half'] * k, blades.RAIN['half'] * k))
        return spin(self, enhanced)

    def plunge2(self, enhanced):
        if not enhanced:
            (cx, cy), k = self.owner.center, self._reach()
            seen.append((cx, cy, 0.0, -1.0, blades.PLUNGE['length'] * k, blades.PLUNGE['half'] * k))
        return plunge(self, enhanced)
    blades.Blades._attack_spin, blades.Blades._attack_plunge = spin2, plunge2
    return lambda: (setattr(blades.Blades, '_attack_spin', spin), setattr(blades.Blades, '_attack_plunge', plunge))


def draw_band(img, band):
    """판정 띠를 초록 테두리로 겹친다 (판정은 선 위 점마다 반폭만큼 넓힌 상자: 끝도 반폭만큼 나온다)."""
    import camera
    from PIL import Image, ImageDraw
    cx, cy, ax, ay, length, half = band
    nx, ny = -ay, ax
    pts = []
    for along, side in ((-half, -1), (length + half, -1), (length + half, 1), (-half, 1)):
        wx, wy = cx + ax * along + nx * half * side, cy + ay * along + ny * half * side
        sx, sy = camera.to_screen(wx, wy)
        pts.append((sx, img.height - sy))
    over = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    d.polygon(pts, fill=(60, 255, 120, 38), outline=(60, 255, 120, 255), width=2)
    sx0, sy0 = camera.to_screen(cx, cy)
    sx1, sy1 = camera.to_screen(cx + ax * (length + half), cy + ay * (length + half))
    d.line([(sx0, img.height - sy0), (sx1, img.height - sy1)], fill=(60, 255, 120, 160), width=1)
    return Image.alpha_composite(img.convert('RGBA'), over).convert('RGB')


def _ground(xs=(230, 420)):
    def prep(st, p):
        foes(p, st, xs)
        return {}
    return prep


def _taps(n, xs=(230, 420), dy=0.0):
    def prep(st, p):
        foes(p, st, xs)
        fc.aim(p, 400, dy)
        acts = {}
        for k in range(n):
            acts[22 * k] = fc.press
            acts[22 * k + 1] = fc.release
        return acts
    return prep


def _enh_ground(level):
    def prep(st, p):
        foes(p, st, (230, 300, 420))
        fc.aim(p, 400)
        return {0: chain(enh(level), fc.press), 1: fc.release}
    return prep


def _enh_air(level, dx=300, dy=120):
    def prep(st, p):
        foes(p, st, (200, 330), y=p.y)
        return {0: chain(enh(level), air(160), aim(dx, dy), fc.press), 1: fc.release}
    return prep


def _enh_plunge(level):
    def prep(st, p):
        foes(p, st, (30, 70))
        return {0: chain(enh(level), air(200), aim(0, -400), fc.press), 1: fc.release}
    return prep


def _enh_dash(level):
    def prep(st, p):
        foes(p, st, (200, 330))
        fc.aim(p, 400)
        return {0: chain(enh(level), dash, fc.press), 1: fc.release}
    return prep


def _air(dx, dy, xs=(90, 160), ys=None):
    def prep(st, p):
        if ys is None:
            foes(p, st, xs)
        else:
            for x, y in zip(xs, ys):
                fc.dummy(p.x + x, p, st.room, y=p.y + y)
        return {0: chain(air(160), aim(dx, dy), fc.press), 1: fc.release}
    return prep


def _plunge(st, p):
    foes(p, st, (40, 60))
    return {0: chain(air(160), aim(0, -400), fc.press), 1: fc.release}


def _charge(st, p):
    foes(p, st, (230, 420, 560))
    fc.aim(p, 400)
    return {0: fc.press, 100: fc.release}


def _air_charge(st, p):
    foes(p, st, (120, 200))
    return {0: chain(air(200), fc.press), 110: fc.release}


def _dash(st, p):
    foes(p, st, (230, 420))
    fc.aim(p, 400)
    return {0: chain(dash, fc.press), 1: fc.release}


def _exec(st, p):
    import config
    es = foes(p, st, (160,))
    es[0].dash_marks = config.DASH_MARKS - 1
    es[0].dash_mark_left = 3.0
    fc.aim(p, 400)
    return {0: chain(dash, fc.press), 1: fc.release}


def _swap(st, p):
    foes(p, st, (230, 420))
    p.give_weapon('pipe')
    fc.aim(p, 400)

    def go(p):
        i = next(i for i, x in enumerate(p.weapons) if x is not None and x.weapon_id == 'blades')
        p.swap_cool = 0.0
        p.swap_weapon(i, strike=True)
    j = next(i for i, x in enumerate(p.weapons) if x is not None and x.weapon_id == 'pipe')
    p.swap_weapon(j, strike=False)
    return {0: go}


def _detonate(st, p):
    """격발: 철파이프로 각인을 남기고 원형의 검으로 바꿔 친다."""
    foes(p, st, (150,))
    p.give_weapon('pipe')
    fc.aim(p, 400)
    j = next(i for i, x in enumerate(p.weapons) if x is not None and x.weapon_id == 'pipe')
    p.swap_weapon(j, strike=False)

    def back(p):
        i = next(i for i, x in enumerate(p.weapons) if x is not None and x.weapon_id == 'blades')
        p.swap_cool = 0.0
        p.swap_weapon(i, strike=False)
        p.weapon.cooldown = 0.0
    return {-40: fc.press, -39: fc.release, -6: back, 0: fc.press, 1: fc.release}


def _ult(kind):
    def prep(st, p):
        foes(p, st, (260, 420, -240))
        fc.aim(p, 400)
        if kind == 'jump':
            return {0: chain(air(180), fc.ult_ready, fc.press), 1: fc.release}
        if kind == 'dash':
            return {0: chain(fc.ult_ready, dash, fc.press), 1: fc.release}
        return {0: chain(fc.ult_ready, fc.press), 1: fc.release}
    return prep


def _ult_wide(st, p):
    foes(p, st, (260, 520, 760, -300))
    fc.aim(p, 400)
    return {0: chain(fc.ult_ready, fc.press), 1: fc.release}


def _rain_evo(st, p):
    foes(p, st, (220,))
    fc.aim(p, 400)
    return {0: fc.press, 1: fc.release, 22: fc.press, 23: fc.release, 70: fc.press, 71: fc.release}


def _prison_evo(st, p):
    foes(p, st, (200,))
    fc.aim(p, 400)
    return {0: chain(dash, fc.press), 1: fc.release}


def _fan_evo(st, p):
    foes(p, st, (230, 360))
    fc.aim(p, 400)
    return {0: fc.press, 1: fc.release, 22: fc.press, 23: fc.release, 44: fc.press, 45: fc.release}


def _whirl(st, p):
    foes(p, st, (120, -120))
    fc.aim(p, 400)
    return {0: dash}


def _recall(st, p):
    foes(p, st, (220,))
    fc.aim(p, 400)

    def back(p):
        fc.aim(p, -400)
        p.request_dash()
    return {0: fc.press, 1: fc.release, 30: back}


def _veil(st, p):
    es = foes(p, st, (230,))
    fc.aim(p, 400)

    def strike(p):
        p.invuln_left = 0.0
        p.take_hit(10, source=es[0])
    return {0: enh(1, 70), 20: strike}


CELLS = {
    'orbit': cell('떠 있는 모습', _ground(()), (0, 40, 80), at=(0, 80)),
    'combo1': cell('1타 찌르기', _taps(1), (2, 6, 12)),
    'combo2': cell('2타 엇갈려 베기', _taps(2), (24, 28, 34)),
    'combo3': cell('3타 부채꼴 쓸기', _taps(3), (46, 52, 60)),
    'enh1': cell('강화 1단계 (지상)', _enh_ground(1), (2, 8, 16)),
    'enh1_burst': cell('강화 1단계 터짐 (임팩트 프레임 뒤 멈춤 -> 가시)', _enh_ground(1), (12, 18, 22)),
    'enh2_end': cell('강화 2단계 끝 꽂힘 (임팩트 프레임 뒤)', _enh_ground(2), (47, 50, 54)),
    'enh2': cell('강화 2단계 (지상)', _enh_ground(2), (2, 12, 30)),
    'enh1_air': cell('강화 1단계 (공중)', _enh_air(1), (2, 8, 16), at=(140, 160)),
    'enh2_air': cell('강화 2단계 (공중)', _enh_air(2), (2, 12, 30), at=(140, 160)),
    'enh1_plunge': cell('강화 1단계 내려찍기', _enh_plunge(1), (2, 6, 12), at=(40, 60)),
    'enh2_plunge': cell('강화 2단계 내려찍기', _enh_plunge(2), (2, 6, 12), at=(40, 60)),
    'enh1_dash': cell('강화 1단계 대시', _enh_dash(1), (3, 8, 14), at=(200, 110)),
    'enh2_dash': cell('강화 2단계 대시', _enh_dash(2), (3, 8, 14), at=(200, 110)),
    'charge': cell('지상 차징', _charge, (102, 110, 124), at=(280, 110)),
    'air': cell('공중 평타 (오른쪽)', _air(300, 0, xs=(200, 330), ys=(150, 150)), (2, 6, 12), at=(150, 170)),
    'air_up': cell('공중 평타 (위)', _air(0, 400, xs=(0,), ys=(420,)), (2, 6, 12), at=(0, 330)),
    'air_diag': cell('공중 평타 (오른쪽 위)', _air(300, 300, xs=(220, 0), ys=(380, 0)), (2, 6, 12), at=(140, 260)),
    'air_down': cell('공중 평타 (아래 = 내려찍기)', _plunge, (2, 6, 12), at=(40, 60)),
    'air_charge': cell('점프 차징', _air_charge, (104, 116, 130), at=(40, 80)),
    'dash': cell('대시 평타', _dash, (3, 8, 14), at=(200, 110)),
    'exec': cell('대시 처형', _exec, (10, 30, 50), at=(160, 110)),
    'swap': cell('교체기 검 날리기', _swap, (2, 6, 12), at=(200, 110)),
    'detonate': cell('격발 (철파이프 각인 -> 원형의 검)', _detonate, (2, 6, 12), at=(150, 110)),
    'ult_basic': cell('궁극기 (지상)', _ult('basic'), (2, 30, 60), at=(120, 160)),
    'ult_jump': cell('궁극기 (공중)', _ult('jump'), (2, 30, 60), at=(120, 200)),
    'ult_dash': cell('궁극기 (대시)', _ult('dash'), (2, 30, 60), at=(120, 160)),
    'ult_seq': cell('궁극기 차례 (맺힘 -> 쏟아짐 -> 대검)', _ult_wide, (4, 16, 26, 34, 44, 54, 64, 68, 74), at=(330, 300),
                    size=(1400, 760), cols=3),
    # B1-fix: 하늘이 화면 가로 전체에 걸치는지 보려고 화면 너비 그대로 (원래 크기). 쏟아지는 박자 사이를 두 프레임 간격으로 두 판
    'ult_full': cell('궁극기 차례 (화면 너비, 맺힘 -> 쏟아짐 -> 빛 -> 대검)', _ult_wide, (4, 18, 26, 34, 44, 54, 68, 73, 80), at=(330, 260),
                     size=(1920, 880), cols=3),
    'ult_rain_a': cell('궁극기 쏟아짐 두 프레임 간격 (앞)', _ult_wide, tuple(range(30, 46, 2)), at=(330, 260), size=(1920, 880), cols=2),
    'ult_rain_b': cell('궁극기 쏟아짐 두 프레임 간격 (뒤)', _ult_wide, tuple(range(46, 62, 2)), at=(330, 260), size=(1920, 880), cols=2),
    'air_band': cell('공중 평타 판정 띠 (오른쪽, 초록 = 판정)', _air(300, 0, xs=(200, 330), ys=(150, 150)), (2, 6, 12), at=(150, 170), band=True),
    'air_up_band': cell('판정 띠 (위)', _air(0, 400, xs=(0,), ys=(420,)), (2, 6, 12), at=(0, 330), band=True),
    'air_diag_band': cell('판정 띠 (오른쪽 위)', _air(300, 300, xs=(220, 0), ys=(380, 0)), (2, 6, 12), at=(140, 260), band=True),
    'air_down_band': cell('판정 띠 (아래 = 내려찍기)', _plunge, (2, 6, 12), at=(40, 60), band=True),
    'mut_rain': cell('증강 검 비 (박힌 검 진화)', _rain_evo, (74, 84, 96),
                     muts=('bstick_wound', 'bstick_evo')),
    'mut_prison': cell('증강 검 감옥', _prison_evo, (8, 30, 46), muts=('borbit_evo',), at=(200, 110)),
    'mut_fan': cell('증강 부채 베기', _fan_evo, (46, 60, 72), muts=('bret_evo',)),
    'mut_whirl': cell('증강 휘도는 검', _whirl, (16, 22, 30), muts=('borbit_dash',), at=(0, 110)),
    'mut_recall': cell('증강 검 거두기', _recall, (31, 36, 42), muts=('bstick_wound', 'bstick_recall'), at=(100, 110)),
    'mut_veil': cell('증강 검 장막', _veil, (4, 21, 26), muts=('borbit_veil',), at=(60, 110)),
}


def shoot(win, name, tag):
    import play_mode
    c = CELLS[name]
    st, p = practice_play(c['weapon'], c['muts'])
    r = fc.Runner()
    r.run(0.4)
    acts = c['prep'](st, p)
    pre = {k: f for k, f in acts.items() if k < 0}
    if pre:
        lead = -min(pre)
        r.run(lead / 60, {k + lead: f for k, f in pre.items()})
    acts = {k: f for k, f in acts.items() if k >= 0}
    x0, y0 = p.x, p.y
    grabs = {}
    bands = []
    undo = watch_band(bands) if c.get('band') else None
    last = max(c['frames'])

    def on_draw(rr):
        n = rr.frame - base[0]
        if os.environ.get('B1_LOG_ULT'):
            import game_world
            us = [o for o in game_world.world[game_world.LAYER_EFFECT] if getattr(o, 'is_ultimate', False)]
            print('frame', n, ['%.3f' % u.time for u in us])
        if os.environ.get('B1_LOG_FX') and n in c['frames']:
            import game_world
            print('fx', n, sorted(set((type(o).__name__, getattr(o, 'name', '')) for o in game_world.world[game_world.LAYER_EFFECT])))
        if n in c['frames']:
            dx, dy = c['at']
            pl = play_mode.player
            img = win.read()
            if bands:
                img = draw_band(img, bands[0])
            grabs[n] = fc_crop(img, x0 + dx * (1 if pl is None else 1), y0 + dy, *c['size'])
    base = [r.frame]
    r.on_draw = on_draw
    try:
        r.run((last + 2) / 60, acts)
    finally:
        if undo:
            undo()
    tiles = [grabs[k] for k in sorted(grabs)]
    out = os.path.join(OUT, 'b1', tag, f'{name}.png')
    import shoot_w2 as sw
    sw.strip(tiles, out, cols=c['cols'], label=f'{tag} | {name}: {c["desc"]} | 프레임 {", ".join(str(k) for k in sorted(grabs))} (원래 크기)')


def fc_crop(img, wx, wy, w=None, h=None):
    import shoot_w2 as sw
    return sw.crop_at(img, wx, wy, w or W, h or H)


def pair(names):
    from PIL import Image
    for name in names:
        a = os.path.join(OUT, 'b1', 'before', f'{name}.png')
        b = os.path.join(OUT, 'b1', 'after', f'{name}.png')
        if not (os.path.exists(a) and os.path.exists(b)):
            continue
        ia, ib = Image.open(a), Image.open(b)
        out = Image.new('RGB', (max(ia.width, ib.width), ia.height + ib.height + 6), (200, 200, 200))
        out.paste(ia, (0, 0))
        out.paste(ib, (0, ia.height + 6))
        path = os.path.join(OUT, f'B1_cells_{name}.png')
        out.save(path)
        print('저장', os.path.relpath(path, ROOT))


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('cells', nargs='*', default=list(CELLS))
    ap.add_argument('--display', type=int, default=None)
    ap.add_argument('--tag', default='after')
    ap.add_argument('--pair', action='store_true')
    a = ap.parse_args()
    if a.pair:
        pair(a.cells)
        return
    import shoot_w2 as sw
    win = sw.Window(a.display)
    try:
        for name in a.cells:
            shoot(win, name, a.tag)
    finally:
        win.close()


if __name__ == '__main__':
    main()
