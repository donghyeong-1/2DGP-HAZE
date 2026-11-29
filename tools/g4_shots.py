"""G4 확인 촬영 (2026-11-29): G3 그림의 흠 세 곳을 고친 전·후를 실제 창에서 찍어 나란히 놓는다.

세 장면: 쌍권총 피격(총이 안 보이던 것), 건틀릿 점프 상승(머리선의 작은 검은 점), 쌍권총 낙하(흩어진 목도리 조각).
촬영은 tools/g3_shots.py의 shoot을 그대로 쓴다(실제 창·모니터 2, 설정·저장은 임시 폴더).

  python tools/g4_shots.py shoot <폴더> [--root <코드 폴더>]     # 전 = `git archive <커밋> src assets data`를 임시 폴더에 풀어 --root로
  python tools/g4_shots.py board <전 폴더> <후 폴더> [shots/review] [--tag 전이름]
      -> G4_fix_1x.png (원래 크기), G4_fix_zoom.png (몸 둘레를 4배, 화면 2px마다 격자 = 그림 도트 하나)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'tools'))
from g3_shots import FONT, shoot  # noqa: E402

SCENES = (('pistol', 'hurt1', '쌍권총 피격 1'), ('pistol', 'hurt2', '쌍권총 피격 2'),
          ('gauntlet', 'rise', '건틀릿 점프 상승'), ('pistol', 'fall', '쌍권총 낙하'))
ZOOM = 4
ZOOM_BOX = (60, 60, 240, 280)        # g3_shots의 몸 둘레(300x280) 안에서 확대할 곳 (머리 위 ~ 발 아래)


def _grid(img, step, color):
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    for x in range(0, img.width, step):
        d.line([(x, 0), (x, img.height)], fill=color)
    for y in range(0, img.height, step):
        d.line([(0, y), (img.width, y)], fill=color)


def board(before, after, out, tag='전'):
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(out, exist_ok=True)
    font = ImageFont.truetype(FONT, 20)
    big = ImageFont.truetype(FONT, 30)
    ib = json.load(open(os.path.join(before, 'index.json'), encoding='utf-8'))
    ia = json.load(open(os.path.join(after, 'index.json'), encoding='utf-8'))
    rows = ((before, ib, tag, (255, 220, 120)), (after, ia, '후', (140, 255, 200)))
    zw, zh = (ZOOM_BOX[2] - ZOOM_BOX[0]) * ZOOM, (ZOOM_BOX[3] - ZOOM_BOX[1]) * ZOOM
    for name, (cw, ch) in (('1x', (300, 280)), ('zoom', (zw, zh))):
        label_w, head = 120, 48
        img = Image.new('RGB', (label_w + (cw + 12) * len(SCENES), head + (ch + 30) * 2), (40, 40, 40))
        d = ImageDraw.Draw(img)
        for j, (_w, _k, title) in enumerate(SCENES):
            d.text((label_w + j * (cw + 12) + 8, 10), title, fill=(255, 255, 255), font=big)
        for r, (folder, idx, label, color) in enumerate(rows):
            y = head + r * (ch + 30)
            d.text((8, y + ch // 2 - 20), label, fill=color, font=big)
            for j, (wid, key, _t) in enumerate(SCENES):
                file, frame = idx[wid][key]
                cell = Image.open(os.path.join(folder, file)).convert('RGB')
                if name == 'zoom':
                    cell = cell.crop(ZOOM_BOX).resize((zw, zh), Image.NEAREST)
                    _grid(cell, 2 * ZOOM, (70, 70, 70))
                img.paste(cell, (label_w + j * (cw + 12), y))
                d.text((label_w + j * (cw + 12) + 4, y + ch + 4), f'{frame[0]} {frame[1]}', fill=color, font=font)
        path = os.path.join(out, f'G4_fix_{name}.png')
        img.save(path)
        print('저장', path)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'board':
        tag = sys.argv[sys.argv.index('--tag') + 1] if '--tag' in sys.argv else '전'
        args = [a for a in sys.argv[2:] if a not in ('--tag', tag)]
        board(args[0], args[1], args[2] if len(args) > 2 else os.path.join(HERE, 'shots', 'review'), tag)
    else:
        root = HERE
        if '--root' in sys.argv:
            root = os.path.abspath(sys.argv[sys.argv.index('--root') + 1])
        shoot(sys.argv[2], root)
