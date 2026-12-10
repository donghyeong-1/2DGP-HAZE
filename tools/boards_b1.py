"""B1 (2026-12-11) 원형의 검 비교판 shots/review/B1_*.png (지휘 안의 완료 기준).

  B1_air.png         공중 평타 네 방향 (오른쪽·위·오른쪽 위·아래 = 내려찍기), shots/review/b1/after/에서 모은다
  B1_ladder.png      강화 1단계 · 2단계 · 궁극기를 한 줄에 (한 장으로 갈리는가)
  B1_ult.png         궁극기 아홉 장면 (맺힘 -> 쏟아짐 -> 대검)
  B1_float.png       떠 있는 검: 강화 0·1·2·3단계 (칼끝 잔광, 단계 색 기운)
  B1_busy.png        가장 바쁜 순간: 2단계 폭풍 + 적 여덟 + 적의 노란 예고
  B1_bright.png      밝은 방에서 1·2단계·궁극기
  B1_reduce_flash.png 번쩍임 줄이기 끔/켬
사용: HAZE_DISPLAY=2 python tools/boards_b1.py --display 2 [판 이름...]   (air·ladder·ult는 tools/shoot_b1.py --tag after를 먼저)
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))

import frame_check as fc  # noqa: E402
import shoot_b1 as sb  # noqa: E402

OUT = os.path.join(ROOT, 'shots', 'review')
AFTER = os.path.join(OUT, 'b1', 'after')
TW, TH = sb.W, sb.H


def tile(cell, k):
    """shoot_b1 띠 그림(위 글자 24px + 760x470 칸들)에서 k번째 칸."""
    from PIL import Image
    im = Image.open(os.path.join(AFTER, cell + '.png'))
    return im.crop((k * TW, 24, (k + 1) * TW, 24 + TH))


def from_cells(name, picks, label, cols):
    import shoot_w2 as sw
    tiles = [tile(c, k) for c, k, _ in picks]
    sw.strip(tiles, os.path.join(OUT, name), cols=cols, label=label, notes=[n for _, _, n in picks])


def board_air(win=None):
    from_cells('B1_air.png', [('air', 1, '오른쪽'), ('air_up', 1, '위'), ('air_diag', 1, '오른쪽 위'), ('air_down', 1, '아래 = 내려찍기')],
               'B1 공중 평타 네 방향 (가운데 장면, 원래 크기)', 2)


def board_ladder(win=None):
    from_cells('B1_ladder.png', [('enh1', 2, '1단계 모여 터지기 (보라, 한 점 한 방)'), ('enh2', 1, '2단계 검 폭풍 (금, 둘레를 돌며 네 번)'),
                                 ('ult_basic', 1, '궁극기 진홍 심판 (하늘의 검이 화면 전체에)')],
               'B1 강화 1단계 · 2단계 · 궁극기 (한 장씩, 원래 크기)', 3)


def board_ult(win=None):
    import shutil
    shutil.copy(os.path.join(AFTER, 'ult_seq.png'), os.path.join(OUT, 'B1_ult.png'))
    print('저장 shots/review/B1_ult.png')


def _grab(win, prep, frames, at, size=(TW, TH), play=None):
    """연습장(또는 play()가 만든 판)에서 prep(st, p)의 입력을 넣고 frames에 찍는다."""
    import play_mode
    st, p = (play or sb.practice_play)()
    r = fc.Runner()
    r.run(0.4)
    acts = prep(st, p)
    x0, y0 = p.x, p.y
    got = {}
    base = [r.frame]

    def on_draw(rr):
        n = rr.frame - base[0]
        if n in frames and n not in got:
            got[n] = sb.fc_crop(win.read(), x0 + at[0], y0 + at[1], *size)
    r.on_draw = on_draw
    r.run((max(frames) + 2) / 60, acts)
    _ = play_mode
    return [got[k] for k in sorted(got)]


def board_float(win):
    import shoot_w2 as sw
    tiles = []
    for level in range(4):
        def prep(st, p, level=level):
            fc.set_gauge(p, 95)
            for _ in range(level):
                p.request_enhance()
            return {}
        tiles += _grab(win, prep, (30,), (0, 90), size=(420, 300))
    sw.strip(tiles, os.path.join(OUT, 'B1_float.png'), cols=4, label='B1 떠 있는 검: 강화 0 · 1 · 2 · 3단계 (원래 크기)',
             notes=['0단계 (칼끝 잔광)', '1단계 보라', '2단계 금', '3단계 진홍'])


def _busy_prep(st, p):
    """적 여덟(움직이고 공격한다: 노란 예고가 뜬다) 사이에서 2단계 폭풍."""
    import enemy_kinds
    import game_world
    p.no_death = True
    for dx, kind in ((200, 'slum'), (300, 'guard'), (420, 'thrower'), (-220, 'slum'), (520, 'hound'), (-360, 'guard'),
                     (640, 'thrower'), (360, 'knight')):
        try:
            e = enemy_kinds.make(kind, p.x + dx, p.y, st.room, p)
        except Exception:                                   # noqa: BLE001  없는 종류면 슬럼
            e = enemy_kinds.make('slum', p.x + dx, p.y, st.room, p)
        e.hp = e.max_hp = 10 ** 6
        game_world.add_object(e, game_world.LAYER_ENEMY)
    fc.aim(p, 400)
    return {220: sb.chain(sb.enh(2), fc.press), 221: fc.release}      # 적이 다가와 예고를 시작한 뒤


def board_busy(win):
    import shoot_w2 as sw
    tiles = _grab(win, _busy_prep, (226, 236, 248, 258), (200, 140), size=(1100, 600))
    sw.strip(tiles, os.path.join(OUT, 'B1_busy.png'), cols=2,
             label='B1 가장 바쁜 순간: 강화 2단계 폭풍 + 적 여덟(공격 예고 노랑) (원래 크기)',
             notes=['폭풍 시작', '두 바퀴째', '끝 꽂힘', '흩어짐'])


def _bright_play():
    """밝은 방: 판 1~3단계 첫 방 가운데 화면이 가장 밝은 곳 (찍어 보고 고른다)."""
    import play_mode
    _, st, p = fc.fresh_play(stage=_bright_play.stage, weapon='blades')
    i = next(k for k, w in enumerate(p.weapons) if w is not None and w.weapon_id == 'blades')
    p.swap_weapon(i, strike=False)
    _ = play_mode
    return st, p


_bright_play.stage = 1


def board_bright(win):
    import numpy as np
    import shoot_w2 as sw
    best = None
    for stage in (1, 2, 3, 4, 5, 6):
        _bright_play.stage = stage
        try:
            shot = _grab(win, lambda st, p: {}, (10,), (0, 120), size=(1100, 600), play=_bright_play)[0]
        except Exception:                                   # noqa: BLE001
            continue
        lum = float(np.asarray(shot.convert('L')).mean())
        print(f'  판 {stage}: 밝기 {lum:.1f}')
        if best is None or lum > best[0]:
            best = (lum, stage)
    _bright_play.stage = best[1]
    tiles = []
    for level, frames in ((1, (10,)), (2, (14,)), (3, (52,))):
        def prep(st, p, level=level):
            sb.foes(p, st, (230, 330, 450))
            fc.aim(p, 400)
            go = fc.ult_ready if level == 3 else sb.enh(level)
            return {0: sb.chain(go, fc.press), 1: fc.release}
        tiles += _grab(win, prep, frames, (200, 150), size=(900, 520), play=_bright_play)
    sw.strip(tiles, os.path.join(OUT, 'B1_bright.png'), cols=3, label=f'B1 밝은 방 (판 {best[1]}, 밝기 {best[0]:.0f}): 1단계 · 2단계 · 궁극기',
             notes=['1단계', '2단계', '궁극기'])


def board_reduce(win):
    import options
    import shoot_w2 as sw
    tiles, notes = [], []
    keep = options.reduce_flash
    try:
        for flag in (False, True):
            options.reduce_flash = flag
            for level, frames in ((1, (8,)), (2, (36,)), (3, (72,))):
                def prep(st, p, level=level):
                    sb.foes(p, st, (230, 330, 450))
                    fc.aim(p, 400)
                    go = fc.ult_ready if level == 3 else sb.enh(level)
                    return {0: sb.chain(go, fc.press), 1: fc.release}
                tiles += _grab(win, prep, frames, (200, 150), size=(760, 470))
                notes.append(f"{'켬' if flag else '끔'} · {('1단계 터짐', '2단계 끝 꽂힘', '궁극기 대검')[level - 1]}")
    finally:
        options.reduce_flash = keep
    sw.strip(tiles, os.path.join(OUT, 'B1_reduce_flash.png'), cols=3, label='B1 번쩍임 줄이기: 윗줄 끔 · 아랫줄 켬 (원래 크기)', notes=notes)


BOARDS = dict(air=board_air, ladder=board_ladder, ult=board_ult, float=board_float, busy=board_busy, bright=board_bright,
              reduce=board_reduce)
NEED_WINDOW = ('float', 'busy', 'bright', 'reduce')


# ----- B1-fix (12/11): 지휘 쪽이 원래 크기 사진으로 고른 셋의 전(B1) / 후. shots/review/b1/b1/ = B1, b1/fix/ = 고친 뒤 -----
B1DIR = os.path.join(OUT, 'b1', 'b1')
FIXDIR = os.path.join(OUT, 'b1', 'fix')


def _tile_of(folder, cell, k, w=TW, h=TH):
    from PIL import Image
    im = Image.open(os.path.join(folder, cell + '.png'))
    return im.crop((k * w, 24, (k + 1) * w, 24 + h))


def _stack(paths, out, label):
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(p) for p in paths]
    w = max(i.width for i in ims)
    board = Image.new('RGB', (w, sum(i.height for i in ims) + 6 * (len(ims) - 1) + 24), (10, 10, 14))
    y = 24
    for i in ims:
        board.paste(i, (0, y))
        y += i.height + 6
    font = ImageFont.truetype(os.path.join(ROOT, 'assets', 'fonts', 'Galmuri11.ttf'), 12)
    ImageDraw.Draw(board).text((6, 5), label, fill=(230, 230, 230), font=font)
    board.save(os.path.join(OUT, out))
    print('저장 shots/review/' + out)


def board_fix_air(win=None):
    import shoot_w2 as sw
    tiles, notes = [], []
    for cell, name in (('air', '오른쪽'), ('air_up', '위'), ('air_diag', '오른쪽 위'), ('air_down', '아래 = 내려찍기')):
        tiles += [_tile_of(B1DIR, cell, 1), _tile_of(FIXDIR, cell + '_band', 1)]
        notes += [f'B1 {name}', f'B1-fix {name} (초록 = 판정 띠)']
    sw.strip(tiles, os.path.join(OUT, 'B1fix_air.png'), cols=2,
             label='B1-fix 공중 검 쏘기: 왼쪽 B1(반폭 120, 한 줄기) / 오른쪽 고친 뒤(540x90, 여섯 줄기가 띠 폭에 나란히, 초록 = 실제 판정) 가운데 장면, 원래 크기',
             notes=notes)
    _stack([os.path.join(FIXDIR, c + '_band.png') for c in ('air', 'air_up', 'air_diag', 'air_down')], 'B1fix_air_band.png',
           'B1-fix 공중 판정 띠 디버그 판: 네 방향, 프레임 2·6·12 (초록 = 누른 순간의 판정 띠, 원래 크기)')


def board_fix_ladder(win=None):
    import shoot_w2 as sw
    picks = [('enh1', 2, '1단계 모여 터지기'), ('enh2', 1, '2단계 검 폭풍')]
    tiles = [_tile_of(B1DIR, c, k) for c, k, _ in picks] + [_tile_of(B1DIR, 'ult_basic', 1)]
    tiles += [_tile_of(FIXDIR, c, k) for c, k, _ in picks]
    # 궁극기: 하늘이 화면 위쪽 전체로 올라가 760x470 칸에 다 들어오지 않는다 -> 화면 너비 판(ult_full)의 프레임 44(빛줄기가 꽂히는 순간)를 원래 크기로 잘라 쓴다
    from PIL import Image
    full = Image.open(os.path.join(FIXDIR, 'ult_full.png'))
    fw, fh = 1920, 880
    k = 4
    x0, y0 = (k % 3) * fw, 24 + (k // 3) * fh
    tiles.append(full.crop((x0 + 380, y0 + fh - TH, x0 + 380 + TW, y0 + fh)))
    notes = ['B1 ' + n for _, _, n in picks] + ['B1 궁극기'] + ['B1-fix ' + n for _, _, n in picks] + ['B1-fix 궁극기 (B1fix_ult.png 프레임 44 일부)']
    sw.strip(tiles, os.path.join(OUT, 'B1fix_ladder.png'), cols=3, label='B1-fix 단계 사다리: 위 B1 / 아래 고친 뒤 (같은 프레임, 원래 크기)',
             notes=notes)
    _stack([os.path.join(B1DIR, 'enh1.png'), os.path.join(FIXDIR, 'enh1.png'), os.path.join(FIXDIR, 'enh1_burst.png'),
            os.path.join(B1DIR, 'enh2.png'), os.path.join(FIXDIR, 'enh2.png'), os.path.join(B1DIR, 'enh2_end.png'),
            os.path.join(FIXDIR, 'enh2_end.png')], 'B1fix_enh.png',
           'B1-fix 강화 1·2단계: B1 1단계 / 고친 1단계 / 고친 1단계 터짐(임팩트 프레임 뒤) / B1 2단계 / 고친 2단계 / B1 2단계 끝 / 고친 2단계 끝 (원래 크기)')


def board_fix_ult(win=None):
    import shutil
    for src, dst in (('ult_full', 'B1fix_ult.png'), ('ult_rain_a', 'B1fix_ult_rain_a.png'), ('ult_rain_b', 'B1fix_ult_rain_b.png')):
        shutil.copy(os.path.join(FIXDIR, src + '.png'), os.path.join(OUT, dst))
        print('저장 shots/review/' + dst)


BOARDS.update(fix_air=board_fix_air, fix_ladder=board_fix_ladder, fix_ult=board_fix_ult)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('boards', nargs='*', default=list(BOARDS))
    ap.add_argument('--display', type=int, default=None)
    a = ap.parse_args()
    win = None
    if any(b in NEED_WINDOW for b in a.boards):
        import shoot_w2 as sw
        win = sw.Window(a.display)
    try:
        for b in a.boards:
            BOARDS[b](win)
    finally:
        if win is not None:
            win.close()


if __name__ == '__main__':
    main()
