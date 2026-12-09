"""O2-fix 최종 보스 N-00 원형 그림 손질 전·후 비교판 (2026-12-09). 결과는 shots/review/O2fix_*.png (커밋하지 않는다).

'전'은 O2를 main에 합친 커밋(BEFORE)의 그림과 skin_origin.json을 git에서 읽고, '후'는 지금 작업 폴더의 그림이다.
게임 그림(이미 도트 2px)을 그대로 놓는다(게임 화면 크기). 주인공은 지금 그림 hero6_idle_1.png.

실행: python tools/o2fix_boards.py
"""
import io
import json
import os
import subprocess

from PIL import Image, ImageDraw

import o2_origin_boards as ob

ROOT = ob.ROOT
BEFORE = '18528d32'          # O2 합치기 커밋 (손질 전)
GROUND_GAP = 270


def git_bytes(rel):
    return subprocess.run(['git', 'show', f'{BEFORE}:{rel}'], cwd=ROOT, capture_output=True, check=True).stdout


OLD_META = json.loads(git_bytes('assets/sprites/unified/skin_origin.json'))['frames']


def frame(name, n, old=False):
    rel = f'assets/sprites/unified/{name}_{n}.png'
    if old:
        return Image.open(io.BytesIO(git_bytes(rel))).convert('RGBA'), OLD_META[name]
    return Image.open(os.path.join(ROOT, rel)).convert('RGBA'), ob.META[name]


def put(c, name, n, x, ground, old=False, sil=False):
    im, (_, ax, ay) = frame(name, n, old)
    if sil:
        im = ob.silhouette(im)
    c.alpha_composite(im, (int(x - ax), int(ground - ay)))


def hero(c, x, ground):
    im = Image.open(os.path.join(ob.UNI, 'hero6_idle_1.png')).convert('RGBA')
    _, ax, ay = ob.HERO
    c.alpha_composite(im, (int(x - ax), int(ground - ay)))


def row_board(path, title, rows, cell=230, sil=False, light=False):
    """rows = [(줄 이름, [(세트, 번호, 옛 그림?), ...]), ...]. 줄마다 같은 바닥, 맨 앞에 주인공."""
    cols = max(len(r[1]) for r in rows)
    w, h = max(1300, 330 + cols * cell), 50 + len(rows) * GROUND_GAP
    bg = (205, 210, 220) if light else ob.BG
    c = Image.new('RGBA', (w, h), bg)
    d = ImageDraw.Draw(c)
    ink = (20, 24, 32) if light else ob.INK
    ob.label(c, (16, 12), title, 18, ink)
    for r, (name, cells) in enumerate(rows):
        ground = 50 + r * GROUND_GAP + 240
        d.line((0, ground, w, ground), fill=(150, 156, 170) if light else (40, 52, 72), width=2)
        ob.label(c, (16, ground - 200), name, 18, ink)
        if not sil:
            hero(c, 230, ground)
        for i, (setname, n, old) in enumerate(cells):
            x = 330 + i * cell + cell // 2
            hover = 0 if any(k in setname for k in ('kneel', 'death')) or 'ally' in setname else ob.HOVER
            put(c, setname, n, x, ground - hover, old, sil)
            ob.label(c, (x, ground + 6), f'{"전" if old else "후"} {setname.replace("v6_origin", "")[1:] or "p1"}_{n}', 14, ink, 'ma')
    c.save(os.path.join(ob.OUT, path))
    print(path, c.size)


def frames_of(name, old):
    meta = OLD_META if old else ob.META
    return [(name, n, old) for n in range(1, meta[name][0] + 1)]


def main():
    hurt = []
    for pre in ('v6_origin', 'v6_origin_p2', 'v6_origin_p3'):
        p = pre[10:] or 'p1'
        hurt.append((f'{p} 전', frames_of(f'{pre}_hurt', True)))
        hurt.append((f'{p} 후', frames_of(f'{pre}_hurt', False)))
    row_board('O2fix_hurt.png', 'O2-fix 피격: 그려진 충격 별·베는 선을 없앴다 (전: 처음 뽑은 클립 / 후: 몸만 젖혀지게 다시 뽑음)', hurt)

    phase = []
    for pre, nxt in (('v6_origin', 'v6_origin_p2'), ('v6_origin_p2', 'v6_origin_p3')):
        p = pre[10:] or 'p1'
        for old in (True, False):
            cells = [(f'{pre}_phase', n, old) for n in (5, 6, 7, 8)] + [(f'{nxt}_idle', 1, False)]
            phase.append((f'{p} {"전" if old else "후"}', cells))
    row_board('O2fix_phase.png', 'O2-fix 변신 5~8장 -> 다음 페이즈 대기 1장 (후: 긴 머리 그대로 몸을 펴며 결정이 돋는다)', phase)

    sweep = [('p1 전', frames_of('v6_origin_sweep', True)), ('p1 후', frames_of('v6_origin_sweep', False)),
             ('p2', frames_of('v6_origin_p2_sweep', False)), ('p3', frames_of('v6_origin_p3_sweep', False))]
    row_board('O2fix_sweep.png', 'O2-fix P1 휘두르기 (후: 오른쪽을 본 채 팔을 뒤로 당겼다가 앞아래로) + P2·P3', sweep)

    ges = []
    for old in (True, False):
        cells = []
        for g in ob.GESTURES:
            name = f'v6_origin_p3_{g}'
            cnt = (OLD_META if old else ob.META)[name][0]
            cells.append((name, cnt, old))
        ges.append((f'P3 {"전" if old else "후"}', cells))
    row_board('O2fix_p3_gestures.png', 'O2-fix P3 손동작 여섯의 끝 장 실루엣: point·raise·clench를 날개와 함께 다시 그림 '
              '(point·raise·sweep·cross·clench·spread 순)', ges, cell=260, sil=True, light=True)


if __name__ == '__main__':
    main()
