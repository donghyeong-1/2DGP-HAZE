"""UX1 (2026-12-09) 'core' 스킨 확인 촬영: 실제 창(모니터 2)에서 같은 순간을 'mist'와 'core'로 한 장씩 찍는다.
설정·저장 파일은 임시 폴더로 돌린다 (u1_shots.Shooter). 장면마다 화면 연출(postfx)을 지운다 (U1-3).

  python tools/ux1_shots.py <출력 폴더> [장면 ...]     <장면>_mist.png, <장면>_core.png (이름을 주면 그것만)
  python tools/ux1_shots.py --list
  python tools/ux1_shots.py --boards <출력 폴더>       찍은 그림 -> shots/review/UX1_*.png (비교판, 원래 크기 잘라 보기)
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import u1_shots as u1  # noqa: E402  (Shooter, _room, _gauge, _clear_enemies)

SCENES = []
SKINS = ('mist', 'core')


def scene(fn):
    SCENES.append(fn.__name__)
    return fn


def pair(s, name, mod=None, before=None):
    """같은 순간을 mist·core로 한 장씩. before(skin)는 찍기 전에 부른다 (스킨마다 다시 맞출 것)."""
    import config
    import postfx
    for skin in SKINS:
        config.UI_SKIN = skin
        postfx.stop()
        postfx._zoom = None
        if before:
            before(skin)
        s.grab(f'{name}_{skin}', mod)
    config.UI_SKIN = 'mist'


# ----- 타이틀 -----
def _title(s):
    import title_mode
    import title_storm
    import transition
    s.gf.stack[:] = [title_mode]
    title_mode.enter()
    transition.tick(5.0)
    title_mode._storm[0] = title_storm.Storm(seed=1)
    title_mode._storm[0].wait = 1e9
    title_mode.age = 3.0                                   # 등 깜빡임 없는 순간 (FLICK_SEQ -1)
    return title_mode


def _storm(phase, plate=0, glow_left=None):
    import title_mode
    import title_storm
    storm = title_storm.Storm(seed=1)
    if phase:
        storm.force(phase)
        storm.plate = plate
        if glow_left is not None:
            storm.seq[0][1] = storm._glow_total * glow_left
    title_mode._storm[0] = storm


@scene
def title(s):
    tm = _title(s)
    for i in range(4):
        tm.selected = i
        _storm(None)
        pair(s, f'title_sel{i}', tm)
    tm.selected = 0
    for n in range(3):
        _storm('bolt', n)
        pair(s, f'title_bolt{n + 1}', tm)
        _storm('flash', n)
        pair(s, f'title_flash{n + 1}', tm)
    _storm('dark', 1)
    pair(s, 'title_dark', tm)
    _storm('glow', 0, glow_left=0.8)
    pair(s, 'title_glow', tm)
    import options
    import title_storm
    old = options.reduce_flash
    options.reduce_flash = True                           # 메모리에서만 (options.PATH는 임시 폴더)
    storm = title_storm.Storm(seed=1)
    storm._start()
    tm._storm[0] = storm
    pair(s, 'title_reduce', tm)
    options.reduce_flash = old
    _storm(None)
    for k, t in ((0, 0.55), (4, 1.27)):                   # 등 깜빡임 조각이 얹힌 순간 (core만 다르다)
        tm.age = t
        pair(s, f'title_flick{k}', tm)


# ----- HUD -----
ROOMS = (('dark', 51, 'stage1', 'combat'), ('bright', 53, 'stage2', 'combat'), ('tower', 57, 'stage3', 'combat'))


def _hud_room(s, room, weapons=('pipe', 'pistol')):
    _tag, seed, zone, kind = room
    p, st = u1._room(s, seed, zone, kind, weapons)
    u1._clear_enemies()
    p.mouse_screen = (1180, 520)
    return p, st


@scene
def hud(s):
    import curse
    import items
    import mutations as mu
    for room in ROOMS:
        tag = room[0]
        p, st = _hud_room(s, room)
        u1._gauge(p, 38)
        s.run(2)
        pair(s, f'hud_{tag}_normal')
        u1._gauge(p, 70)
        s.run(2)
        pair(s, f'hud_{tag}_awake')
        u1._gauge(p, p.gauge.cap - 3)
        p.hp = p.max_hp * 0.2
        s.run(2)
        pair(s, f'hud_{tag}_critical')
        u1._gauge(p, 9)
        for it in ('cap', 'absorb', 'steady', 'power', 'power'):
            items.apply(p, it)
        mu.give(p, 'tide_cost')
        curse.take(p, curse.CARD + 'frail')
        s.run(2)
        pair(s, f'hud_{tag}_fade_items_curse')


@scene
def hud_enhance(s):
    p, st = _hud_room(s, ROOMS[0], ('pipe', 'gauntlet'))
    for lv in (1, 2, 3):
        u1._gauge(p, 95)
        p.gauge.enhance_level = 0
        for _ in range(lv):
            p.gauge.use_enhance()
        s.run(1)
        pair(s, f'hud_enh{lv}')


@scene
def hud_overload(s):
    p, st = _hud_room(s, ROOMS[1])
    u1._gauge(p, p.gauge.cap - 1)
    p.gauge.add(10, 'hit')
    s.run(30)
    pair(s, 'hud_overload')


@scene
def hud_boss(s):
    import play_mode
    p = s.new_run(58)
    play_mode._test_jump('boss')
    s.run(240)
    u1._gauge(p, 55)
    pair(s, 'hud_boss')


@scene
def hud_door_hint(s):
    import game_world
    import play_mode
    import tutorial
    p, st = u1._room(s, 54, 'stage1', 'combat')
    u1._clear_enemies()
    s.run(150)
    play_mode.clear_notice = 0.0
    t = next((o for o in game_world.world[game_world.LAYER_UI] if isinstance(o, tutorial.Tutorial)), None)
    if t is not None:
        t.current, t.left = 'gauge', 2.0
    pair(s, 'hud_door_hint')


# ----- 증강 카드 -----
@scene
def cards(s):
    import curse
    import mutation_mode
    import play_mode
    sets = (('common', ['combo_speed', 'link_bind', 'dshot_load']),
            ('evo', ['ult_awaken', 'link_share', 'crash_wall']),
            ('synergy', ['duo_vortex_collapse', 'duo_bolt_bowl', 'link_burst']),
            ('curse', ['bloom_crit', curse.CARD + 'lowcap', 'air_hang']))
    for (tag, seed, zone, kind), (name, ids) in zip(ROOMS + (ROOMS[0],), sets):
        p = s.new_run(seed)
        s.go(zone, kind)
        s.run(40)
        s.gf.stack[:] = [play_mode, mutation_mode]
        mutation_mode.setup(p, ids)
        mutation_mode.enter()
        mutation_mode.age = 5.0
        for sel in (0, 1):
            mutation_mode.selected = sel
            pair(s, f'cards_{name}_{tag}_sel{sel}', mutation_mode)


# ----- 비교판 -----
REVIEW = os.path.join(ROOT, 'shots', 'review')
PAD, LABEL = 12, 34
BG = (20, 20, 24)


def _font(size=22):
    try:
        return ImageFont.truetype('malgun.ttf', size)
    except OSError:
        return ImageFont.load_default()


def board(rows, path, cols=2):
    """rows: [(글, 그림 경로 또는 PIL 그림), ...]를 cols칸 격자로 (줄이지 않는다)."""
    ims = [(t, Image.open(p).convert('RGB') if isinstance(p, str) else p) for t, p in rows]
    cw = max(im.width for _t, im in ims)
    rh = []
    for r in range(0, len(ims), cols):
        rh.append(max(im.height for _t, im in ims[r:r + cols]))
    out = Image.new('RGB', (cols * (cw + PAD) + PAD, sum(h + LABEL + PAD for h in rh) + PAD), BG)
    d = ImageDraw.Draw(out)
    f = _font()
    y = PAD
    for ri, r in enumerate(range(0, len(ims), cols)):
        for ci, (t, im) in enumerate(ims[r:r + cols]):
            x = PAD + ci * (cw + PAD)
            d.text((x, y + 4), t, fill=(230, 230, 230), font=f)
            out.paste(im, (x, y + LABEL))
        y += rh[ri] + LABEL + PAD
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    return path


def crop(path, box):
    return Image.open(path).convert('RGB').crop(box)


# 잘라 보기 자리 (화면 px, 위가 0): 원래 크기
CROPS = {
    'gauge': (560, 0, 1360, 130), 'weapon_e_panel': (1380, 880, 1920, 1080), 'hp_dash': (0, 0, 560, 200),
    'minimap': (1560, 0, 1920, 260), 'boss_bar': (460, 940, 1460, 1080),
}


def boards(src):
    made = []

    def p(name, skin):
        return os.path.join(src, f'{name}_{skin}.png')

    def have(name):
        return os.path.exists(p(name, 'mist')) and os.path.exists(p(name, 'core'))
    names = sorted({f[:-9] for f in os.listdir(src) if f.endswith('_mist.png')})
    for name in names:
        if not have(name):
            continue
        screen = name.split('_')[0]
        made.append(board([(f'{name} · mist (전)', p(name, 'mist')), (f'{name} · core (후)', p(name, 'core'))],
                          os.path.join(REVIEW, f'UX1_{screen}_before_after_{name[len(screen) + 1:]}.png'), cols=1))
    # 부품 잘라 보기 (원래 크기, 전·후 나란히)
    hud_names = [n for n in names if n.startswith('hud_') and have(n)]
    for part, box in CROPS.items():
        rows = []
        for n in hud_names:
            if part == 'boss_bar' and n != 'hud_boss':
                continue
            for skin in ('mist', 'core'):
                rows.append((f'{n} · {skin}', crop(p(n, skin), box)))
        if rows:
            made.append(board(rows, os.path.join(REVIEW, f'UX1_crop_{part}.png')))
    card_names = [n for n in names if n.startswith('cards_') and n.endswith('sel1') and have(n)]
    rows = [(f'{n} · {skin}', crop(p(n, skin), (300, 220, 1620, 860))) for n in card_names for skin in ('mist', 'core')]
    if rows:
        made.append(board(rows, os.path.join(REVIEW, 'UX1_crop_card_frame.png')))
    if have('title_sel0'):
        rows = []
        for box in ((0, 300, 960, 760), (960, 300, 1920, 760), (300, 0, 1260, 300)):
            for skin in ('mist', 'core'):
                rows.append((f'title {box} · {skin}', crop(p('title_sel0', skin), box)))
        made.append(board(rows, os.path.join(REVIEW, 'UX1_crop_title_roofs_lamps.png')))
        storm = ['title_sel0', 'title_bolt1', 'title_flash1', 'title_dark', 'title_flash2', 'title_glow', 'title_flash3', 'title_reduce']
        made.append(board([(f'{n} · core', p(n, 'core')) for n in storm if have(n)], os.path.join(REVIEW, 'UX1_title_storm.png')))
    made += _extra_boards(src, p, have)
    for m in made:
        print('비교판', m)
    return made


# HUD 글자 자리 (화면 px): 4배로 키워 전·후 글자 읽힘을 본다
READ_BOXES = {'체력 숫자': (300, 30, 460, 70), '게이지 글자': (860, 66, 1060, 112), '오른쪽 표시': (1640, 180, 1900, 320),
              '무기 이름·강화': (1670, 895, 1910, 945)}


def _up(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def flow(cells, path, width=2400):
    """크기가 제각각인 그림을 왼쪽부터 채우고 넘치면 다음 줄로 (줄이지 않는다)."""
    f = _font(18)
    place, x, y, row_h = [], PAD, PAD, 0
    for t, im in sorted(cells, key=lambda c: (-c[1].height, c[0])):
        w = max(im.width, int(f.getlength(t)))
        if x + w > width and x > PAD:
            x, y, row_h = PAD, y + row_h + LABEL + PAD, 0
        place.append((t, im, x, y))
        x += w + PAD
        row_h = max(row_h, im.height)
    out = Image.new('RGB', (width, y + row_h + LABEL + PAD * 2), BG)
    d = ImageDraw.Draw(out)
    for t, im, x, y in place:
        d.text((x, y + 4), t, fill=(230, 230, 230), font=f)
        out.paste(im, (x, y + LABEL))
    out.save(path)
    return path


def _extra_boards(src, p, have):
    made = []
    hn = 'hud_dark_normal'
    if have(hn):
        rows = [(f'{label} · {skin} ×4', _up(crop(p(hn, skin), box), 4)) for label, box in READ_BOXES.items()
                for skin in ('mist', 'core')]
        made.append(board(rows, os.path.join(REVIEW, 'UX1_readability.png')))
    # 부품 모음: mist 짝과 나란히 4배
    ui = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'ui')
    parts = sorted(f[3:] for f in os.listdir(ui) if f.startswith('uk_') and f.endswith('.png'))
    cells = []
    for f in parts:
        a, b = Image.open(os.path.join(ui, 'um_' + f)).convert('RGBA'), Image.open(os.path.join(ui, 'uk_' + f)).convert('RGBA')
        k = 4 if max(a.size) <= 40 else 2 if max(a.size) <= 120 else 1
        cell = Image.new('RGB', (a.width * k * 2 + 12, a.height * k), BG)
        for i, im in enumerate((a, b)):
            cell.paste(_up(im, k), (i * (a.width * k + 12), 0), _up(im, k))
        cells.append((f'{f[:-4]} ×{k} (mist | core)', cell))
    made.append(flow(cells, os.path.join(REVIEW, 'UX1_set.png')))
    # pixelcore 보기: 칠한 색 / 빛 / 최종 (타이틀 평소)
    out = os.path.join(src, '..', 'px', 'ui_title', 'out')
    views = [(v, os.path.join(out, f)) for v, f in (('albedo (칠한 색)', 'night_albedo.png'), ('light (빛)', 'night_light.png'),
                                                      ('final (최종)', 'night.png')) if os.path.exists(os.path.join(out, f))]
    if views:
        made.append(board(views, os.path.join(REVIEW, 'UX1_views.png'), cols=1))
    return made


def main():
    if '--list' in sys.argv:
        print('\n'.join(SCENES))
        return
    if sys.argv[1] == '--boards':
        boards(sys.argv[2])
        return
    out = sys.argv[1]
    want = sys.argv[2:] or SCENES
    s = u1.Shooter(out)
    g = globals()
    for name in want:
        g[name](s)
        print('찍음', name)
    from pico2d import close_canvas
    close_canvas()


if __name__ == '__main__':
    main()
