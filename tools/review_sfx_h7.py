"""H7 사슬 펼침·끌어옴 소리 비교판 (2026-11-29). 아무도 소리를 들을 수 없어서 파형과 스펙트로그램으로 본다.

생성기(tools/make_sfx_v5.py)와 따로 둔 도구: 다 구운 파일만 읽는다(K2 검토 도구 tools/review_sfx_k2.py와 같은 틀).
칸: 전 (BEFORE 커밋의 v5 = H4 땅 길에 맞춘 소리) | 후 (지금 v5 = H7 공중 길). 빨간 세로선 = 게임의 사건 시각.

  python tools/review_sfx_h7.py shots/review   -> shots/review/H7_sfx_chain_air.png
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sfx_metrics as M  # noqa: E402

BEFORE = '6db74978'          # H7 공중 길을 main에 합친 커밋 (소리는 H4 땅 길 그대로)
V5 = os.path.join(ROOT, 'assets', 'sfx_v5')
R = M.RATE
# 이름 -> (사건 설명, [(시각, 이름)])
ROWS = {
    'chain_spread': ('펼침: 두 줄이 손에서 양옆 공중으로 날아감 (1800px/s, 사거리 560)',
                     [(0.0, '차징 나감'), (0.31, '사거리 끝까지')]),
    'chain_reel_in': ('끌어옴: 걸린 적을 주인공 앞까지 (2400px/s, 최대 0.26초)',
                      [(0.0, '팽팽'), (0.26, '다 끌려옴')]),
}
SPAN = 0.5


def _before(name, tmp):
    path = os.path.join(tmp, name + '.wav')
    r = subprocess.run(['git', 'show', f'{BEFORE}:assets/sfx_v5/{name}.wav'], cwd=ROOT, capture_output=True)
    if r.returncode != 0:
        return None
    with open(path, 'wb') as f:
        f.write(r.stdout)
    return path


def _font(size=14):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('malgun.ttf', size)
    except OSError:
        return ImageFont.load_default()


def sheet(out):
    from PIL import Image, ImageDraw
    tmp = tempfile.mkdtemp()
    cols = [('전 (H4 땅 길: 내리꽂는 쿵 + 바닥 긁힘)', 'before'), ('후 (H7 공중 길: 공기를 가르는 휙 + 갈고리 쓸림)', 'after')]
    cw, wh, sh = 620, 70, 120
    rowh = wh + sh + 60
    img = Image.new('RGB', (220 + len(cols) * (cw + 20) + 10, 70 + rowh * len(ROWS)), (16, 18, 22))
    d = ImageDraw.Draw(img)
    font = _font(14)
    d.text((10, 8), f'H7 사슬 소리 (가로 {SPAN:.2f}초, 스펙트로그램 0~11kHz: 아래가 낮은 음, 밝을수록 큼, 빨간 선 = 게임 사건)',
           fill=(240, 220, 160), font=_font(17))
    for j, (ct, _) in enumerate(cols):
        d.text((220 + j * (cw + 20), 38), ct, fill=(200, 200, 200), font=font)
    for i, (name, (what, marks)) in enumerate(ROWS.items()):
        y0 = 70 + i * rowh
        d.text((10, y0 + 60), name, fill=(230, 230, 230), font=_font(16))
        d.text((10, y0 + wh + sh + 30), what, fill=(170, 170, 170), font=font)
        for j, (_ct, col) in enumerate(cols):
            x0 = 220 + j * (cw + 20)
            p = _before(name, tmp) if col == 'before' else os.path.join(V5, name + '.wav')
            x = M.read_wav(p)[0]
            m = M.measure(x)
            n = int(SPAN * R)
            xs = np.zeros(n)
            xs[:min(n, len(x))] = x[:n]
            colv = xs[:cw * (n // cw)].reshape(cw, -1)
            mid = y0 + wh // 2
            wave_col = (120, 200, 230) if col == 'after' else (150, 150, 150)
            for c in range(cw):
                lo, hi = colv[c].min(), colv[c].max()
                d.line([(x0 + c, mid - int(hi * wh / 2)), (x0 + c, mid - int(lo * wh / 2))], fill=wave_col)
            d.line([(x0, mid), (x0 + cw, mid)], fill=(50, 60, 70))
            f_, t_, Z = signal.spectrogram(xs, fs=R, nperseg=512, noverlap=384)
            Z = 10 * np.log10(Z[f_ <= 11000] + 1e-12)
            Z = np.clip((Z - (Z.max() - 70)) / 70, 0, 1)
            spec = Image.fromarray((np.flipud(Z) * 255).astype(np.uint8), 'L').resize((cw, sh), Image.BILINEAR)
            img.paste(Image.merge('RGB', (spec, spec.point(lambda v: int(v * 0.8)), spec.point(lambda v: int(v * 0.5)))),
                      (x0, y0 + wh + 2))
            for at, label in marks:
                lx = x0 + int(at / SPAN * cw)
                d.line([(lx, y0), (lx, y0 + wh + sh)], fill=(220, 80, 80))
                d.text((lx + 3, y0 + 2), label, fill=(230, 140, 140), font=_font(12))
            d.text((x0 + 4, y0 + wh + sh + 6), f"{m['length']:.2f}s  크기 {m['loud_db']:.1f}  앞 {m['lead_ms']:.1f}ms  "
                                               f"밝기 {m['centroid']:.0f}Hz  저음 {m['low']:.2f}", fill=(170, 170, 170), font=font)
    img.save(out)
    print('->', out)


if __name__ == '__main__':
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'shots', 'review')
    os.makedirs(folder, exist_ok=True)
    sheet(os.path.join(folder, 'H7_sfx_chain_air.png'))
