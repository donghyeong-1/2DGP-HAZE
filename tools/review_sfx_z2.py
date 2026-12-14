"""Z2 (2026-12-14) N-00 효과음 비교판: 줄마다 왼쪽 = 예전(S5·N1·N2 합성, assets/sfx_v6_s5), 오른쪽 = Z2(assets/sfx_v6).
맨 위 줄은 사용자가 합격을 준 ElevenLabs 소리(철파이프 명중 impact_pipe, 철파이프 휘두르기 swing_1)를 같은 그림법으로 기준 삼아 둔다.
파형(소리 길이 끝에 빨간 줄) + 스펙트로그램(0~11kHz) + 띠 막대(파랑 <120Hz / 초록 ~1kHz / 노랑 1~4kHz / 빨강 >4kHz).

  python tools/review_sfx_z2.py --batch 1 --out shots/review/Z2_batch1.png
  python tools/review_sfx_z2.py --names origin_fan z2_hurt --out shots/review/Z2_x.png
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))
import review_sfx_s5 as RS  # noqa: E402
import make_sfx_z2 as Z  # noqa: E402
import sfx_metrics as M  # noqa: E402

V6 = os.path.join(ROOT, 'assets', 'sfx_v6')
OLD = Z.KEEP
R = M.RATE


def board(names, path, title, ref=('impact_pipe', 'swing_1'), old_dir=None, labels=None):
    """old_dir: 왼쪽 줄의 폴더 (기본 assets/sfx_v6_s5). labels: (왼쪽 제목, 오른쪽 제목). Z2-fix는 assets/sfx_v6_z2a(12/14 Z2판)."""
    old_dir = old_dir or OLD
    from PIL import Image, ImageDraw
    cw, wh, sh = 520, 40, 58
    rowh = wh + sh + 24
    rows = [('ref', n) for n in ref] + [('z2', n) for n in names]
    img = Image.new('RGB', (230 + 2 * (cw + 16) + 10, 70 + rowh * len(rows)), (16, 18, 22))
    d = ImageDraw.Draw(img)
    font = RS._font(12)
    d.text((10, 8), title + '  (가로는 줄마다 긴 쪽에 맞춤, 스펙트로그램 0~11kHz, 막대 파랑 <120Hz / 초록 ~1kHz / 노랑 1~4kHz / 빨강 >4kHz)',
           fill=(240, 220, 160), font=RS._font(14))
    left, right = labels or ('예전 (S5·N1·N2 코드 합성)', 'Z2 (녹음·ElevenLabs 층 + 받침)')
    d.text((230, 40), left, fill=(200, 200, 200), font=font)
    d.text((230 + cw + 16, 40), right, fill=(200, 200, 200), font=font)
    for i, (kind, n) in enumerate(rows):
        y0 = 70 + i * rowh
        new = os.path.join(V6, n + '.wav')
        old = os.path.join(old_dir, n + '.wav')
        has_old = kind == 'z2' and os.path.exists(old)
        ln = len(M.read_wav(new)[0]) / R
        if has_old:
            ln = max(ln, len(M.read_wav(old)[0]) / R)
        span = 0.5 if ln <= 0.5 else (1.0 if ln <= 1.0 else (2.0 if ln <= 2.0 else 3.0))
        d.text((10, y0 + 22), n, fill=(230, 230, 230) if kind == 'z2' else (160, 220, 160), font=font)
        d.text((10, y0 + 40), f'가로 {span:.1f}초', fill=(140, 140, 140), font=font)
        if kind == 'ref':
            d.text((10, y0 + 58), '기준: 합격한 ElevenLabs', fill=(160, 220, 160), font=font)
            RS._draw(img, d, new, 230 + cw + 16, y0, cw, wh, sh, span, (140, 220, 140), font, n)
            continue
        if has_old:
            RS._draw(img, d, old, 230, y0, cw, wh, sh, span, (120, 200, 230), font, n)
        else:
            d.text((240, y0 + 40), '(예전에는 소리가 없던 사건: 새 z2_*)', fill=(150, 150, 150), font=font)
        RS._draw(img, d, new, 230 + cw + 16, y0, cw, wh, sh, span, (240, 120, 110), font, n)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--batch', type=int, nargs='*')
    ap.add_argument('--names', nargs='*')
    ap.add_argument('--out', required=True)
    ap.add_argument('--old', help='왼쪽 줄 폴더 (예: assets/sfx_v6_z2a = 12/14 Z2판)')
    ap.add_argument('--left', default=None)
    ap.add_argument('--right', default=None)
    ap.add_argument('--title', default=None)
    a = ap.parse_args()
    names = list(a.names or [])
    if a.batch:
        names += [n for n, s in Z.SOUNDS.items() if s['batch'] in a.batch and n not in names]
    labels = (a.left, a.right) if a.left and a.right else None
    board(names, a.out, a.title or f"Z2 N-00 효과음 묶음 {a.batch or ''}", old_dir=os.path.join(ROOT, a.old) if a.old else None, labels=labels)
    print('->', a.out)


if __name__ == '__main__':
    main()
