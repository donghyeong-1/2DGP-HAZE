"""G3 확인 시트: 폴더들의 frame_*.png를 한 줄씩, 3배, 어두운 배경에 발 줄(빨강)을 그어 늘어놓는다.
실행: python sheet.py 출력.png 폴더1 [폴더2 ...]   (폴더 이름 대신 파일 하나도 된다: 한 칸)"""
import glob
import os
import sys

from PIL import Image, ImageDraw

RAW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 3


def frames(rel):
    p = os.path.join(RAW, rel)
    if os.path.isfile(p):
        return [p]
    fs = glob.glob(os.path.join(p, 'frame_*.png'))
    return sorted(fs, key=lambda f: int(os.path.basename(f)[6:-4]))


def main():
    out, rows = sys.argv[1], [frames(r) for r in sys.argv[2:]]
    w = max(len(r) for r in rows) * 96 * S
    sheet = Image.new('RGBA', (w + 160, len(rows) * 96 * S), (34, 36, 44, 255))
    d = ImageDraw.Draw(sheet)
    for j, (name, r) in enumerate(zip(sys.argv[2:], rows)):
        d.text((4, j * 96 * S + 4), name, fill=(230, 230, 230, 255))
        for i, f in enumerate(r):
            im = Image.open(f).convert('RGBA').resize((96 * S, 96 * S), Image.NEAREST)
            x, y = 160 + i * 96 * S, j * 96 * S
            sheet.alpha_composite(im, (x, y))
            d.line((x, y + 93 * S, x + 96 * S - 2, y + 93 * S), fill=(200, 60, 60, 255))
            d.text((x + 3, y + 3), str(i), fill=(160, 160, 160, 255))
    sheet.save(out)


if __name__ == '__main__':
    main()
