"""E4 효과음 검토 자료 (2026-11-30). 아무도 소리를 들을 수 없어서 수치와 그림으로 본다.

E3판(assets/sfx_v6_e3, E4가 바꾸기 전)과 E4판(assets/sfx_v6)을 묶음마다 나란히 그린다(파형 + 스펙트로그램 + 띠 막대).
맨 위 줄은 비교 기준(바꾸지 않은 쌍권총 명중 impact_pistol, 건틀릿 명중 impact_gauntlet, 사슬 평타 딱 chain_crack).

  python tools/review_sfx_e4.py shots/review
    -> E4_<묶음>.png, E4_sfx_table.md (바꾸기 전·후: 앞소리 세기, 띠 비율, RMS, 길이, 게임 안 재생 크기)
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))
import sfx_metrics as M  # noqa: E402
import make_sfx_e4 as E  # noqa: E402
import config  # noqa: E402

V6 = os.path.join(ROOT, 'assets', 'sfx_v6')
E3 = os.path.join(ROOT, 'assets', 'sfx_v6_e3')
R = M.RATE
REF = ('impact_pistol', 'impact_gauntlet', 'chain_crack')
SHEETS = [('pistol', '1·2 쌍권총 기본 발사 + 기탄포', E.GROUPS[1][1] + ('shot_v2', 'shot_v3') + E.GROUPS[2][1]),
          ('chain_ult', '3 사슬 궁극기', E.GROUPS[3][1]),
          ('pipe_basic', '4 철파이프 기본 공격', ('swing_1', 'swing_2', 'swing_3', 'impact_pipe', 'impact_pipe_v2', 'impact_pipe_v3',
                                          'impact_pipe_heavy')),
          ('pipe_ult', '5 철파이프 궁극기', E.GROUPS[5][1] + ('pipe_ult_blink_v2',)),
          ('charge_orb', '6 차징 · 7 게이지 흡수', E.GROUPS[6][1] + ('orb_absorb', 'orb_absorb_v2', 'orb_absorb_v3', 'orb_swoop'))]


def _font(size=14):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('malgun.ttf', size)
    except OSError:
        return ImageFont.load_default()


def base(f):
    return re.sub(r'_v\d$', '', f)


def play_db(f, folder):
    """게임 안 재생 크기: 가장 큰 50ms RMS + 묶음 배율(E3판은 그때 배율 SFX_GAIN_V6_E3)."""
    table = config.SFX_GAIN_V6_E3 if folder == E3 else config.SFX_GAIN_V6
    g = config.SFX_V6_LEVEL * table.get(base(f), 1.0)
    return M.measure_file(path_of(f, folder))['loud_db'] + 20 * math.log10(g)


def path_of(f, folder):
    p = os.path.join(folder, f + '.wav')
    if os.path.exists(p):
        return p
    return os.path.join(V6, f + '.wav') if folder == E3 else None      # 기준 줄: 바꾸지 않은 파일


def _draw(img, d, path, f, folder, x0, y0, cw, wh, sh, span, col, font):
    from PIL import Image
    x = M.read_wav(path)[0]
    m = E.metrics(x)
    n = int(span * R)
    xs = np.zeros(n)
    xs[:min(n, len(x))] = x[:n]
    colv = xs[:cw * (n // cw)].reshape(cw, -1)
    mid = y0 + wh // 2
    for c in range(cw):
        lo, hi = colv[c].min(), colv[c].max()
        d.line([(x0 + c, mid - int(hi * wh / 2)), (x0 + c, mid - int(lo * wh / 2))], fill=col)
    d.line([(x0, mid), (x0 + cw, mid)], fill=(50, 60, 70))
    lx = x0 + int(len(x) / n * cw)
    if lx < x0 + cw:
        d.line([(lx, y0), (lx, y0 + wh)], fill=(200, 90, 90))
    seg = 256 if span < 0.6 else 512
    f_, _t, Z = signal.spectrogram(xs, fs=R, nperseg=seg, noverlap=seg * 3 // 4)
    Z = 10 * np.log10(Z[f_ <= 11000] + 1e-12)
    Z = np.clip((Z - (Z.max() - 70)) / 70, 0, 1)
    spec = Image.fromarray((np.flipud(Z) * 255).astype(np.uint8), 'L').resize((cw, sh), Image.BILINEAR)
    img.paste(Image.merge('RGB', (spec, spec.point(lambda v: int(v * 0.8)), spec.point(lambda v: int(v * 0.5)))),
              (x0, y0 + wh + 2))
    yb = y0 + wh + sh + 4               # 띠 막대: 파랑 120Hz 아래 / 초록 120Hz~1kHz / 노랑 1~4kHz / 빨강 4kHz 위
    xb = x0
    for key, c in (('sub', (110, 150, 240)), ('lowmid', (110, 210, 120)), ('mid', (230, 200, 90)), ('high', (230, 100, 90))):
        w = int(200 * m[key])
        if w:
            d.rectangle([xb, yb, xb + w, yb + 8], fill=c)
        xb += w
    d.rectangle([x0, yb, x0 + 200, yb + 8], outline=(70, 70, 70))
    d.text((x0 + 210, yb - 4), f"{m['length']:.2f}s 재생 {play_db(os.path.basename(path)[:-4], folder):.1f}dB  앞{m['front']:.0f}dB "
                               f"RMS {m['rms']:.0f}", fill=(175, 175, 175), font=font)


def sheet(path, title, rows):
    from PIL import Image, ImageDraw
    cw, wh, sh = 560, 54, 80
    rowh = wh + sh + 30
    lens = [E.metrics(M.read_wav(os.path.join(V6, r + '.wav'))[0])['length'] for r in rows]
    span = 2.5 if max(lens) > 1.0 else (1.0 if max(lens) > 0.5 else 0.5)
    rows = list(REF) + list(rows)
    img = Image.new('RGB', (250 + 2 * (cw + 16) + 10, 64 + rowh * len(rows)), (16, 18, 22))
    d = ImageDraw.Draw(img)
    font = _font(13)
    d.text((10, 8), f'E4 {title}  (가로 {span:.1f}초, 스펙트로그램 0~11kHz. 막대: 파랑 <120Hz / 초록 ~1kHz / 노랑 1~4kHz / 빨강 >4kHz)',
           fill=(240, 220, 160), font=_font(15))
    for j, ct in enumerate(('E3판 (보완 전)', 'E4판 (이번)')):
        d.text((250 + j * (cw + 16), 36), ct, fill=(200, 200, 200), font=font)
    for i, f in enumerate(rows):
        y0 = 64 + i * rowh
        ref = i < len(REF)
        d.text((10, y0 + 40), f, fill=(150, 220, 150) if ref else (230, 230, 230), font=font)
        if ref:
            d.text((10, y0 + 60), '기준(바꾸지 않음)', fill=(150, 220, 150), font=font)
        _draw(img, d, path_of(f, E3), f, E3, 250, y0, cw, wh, sh, span, (120, 200, 230), font)
        _draw(img, d, os.path.join(V6, f + '.wav'), f, V6, 250 + cw + 16, y0, cw, wh, sh, span, (240, 190, 120), font)
    img.save(path)


def table(path):
    with open(os.path.join(V6, 'MANIFEST.json'), encoding='utf-8') as fh:
        man = json.load(fh)['sounds']
    lines = ['# E4 효과음 진단표 (tools/review_sfx_e4.py)', '',
             '바꾸기 전 = E3판(assets/sfx_v6_e3, 그때 배율), 바꾼 뒤 = E4판(assets/sfx_v6). 아무도 귀로 듣지 않았다.',
             '- 앞소리 = 앞 10ms의 5ms RMS 최대 / 전체 5ms RMS 최대(dB, 0이면 가장 센 순간이 맨 앞)',
             '- 띠 비율 = 에너지 비율 sub(<120Hz) / 중저역(120Hz~1kHz) / 중역(1~4kHz) / 고역(>4kHz)',
             '- RMS = 소리 나는 곳의 RMS(dBFS), 재생 = 가장 큰 50ms RMS + 20log10(SFX_V6_LEVEL x 배율) (게임 안 크기 비교용)',
             '- 크레딧: ElevenLabs 0 남음(2026-11-30 확인, quota_exceeded) -> 새 원본 없이 있는 원본 + 코드 합성 층', '']
    for gi, (gname, names) in E.GROUPS.items():
        lines += [f'## {gi} {gname}', '',
                  '| 파일 | 앞소리 dB | sub | 중저역 | 중역 | 고역 | RMS | 길이 s | 재생 dB | 배율 |',
                  '|---|---|---|---|---|---|---|---|---|---|']
        for n in names:
            for f in man[n]['files']:
                a = E.metrics(M.read_wav(os.path.join(E3, f + '.wav'))[0])
                b = E.metrics(M.read_wav(os.path.join(V6, f + '.wav'))[0])
                ga, gb = config.SFX_GAIN_V6_E3.get(n, 1.0), config.SFX_GAIN_V6.get(n, 1.0)

                def ab(k, fmt='{:.2f}'):
                    return f"{fmt.format(a[k])} → {fmt.format(b[k])}"
                lines.append(f"| {f} | {ab('front', '{:.1f}')} | {ab('sub')} | {ab('lowmid')} | {ab('mid')} | {ab('high')} | "
                             f"{ab('rms', '{:.1f}')} | {ab('length')} | {play_db(f, E3):.1f} → {play_db(f, V6):.1f} | {ga:g} → {gb:g} |")
        lines += ['', '| 이름 | 겹 (E4) | 원본 |', '|---|---|---|']
        for n in names:
            s = man[n]
            src = ', '.join(os.path.basename(q) if not q.startswith('code:') else '코드 합성' for q in s['sources'][:6])
            lines.append(f"| {n} | {s['layers']} | {src}{' 외' if len(s['sources']) > 6 else ''} |")
        lines.append('')
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder', nargs='?', default=os.path.join(ROOT, 'shots', 'review'))
    a = ap.parse_args()
    os.makedirs(a.folder, exist_ok=True)
    table(os.path.join(a.folder, 'E4_sfx_table.md'))
    for key, title, rows in SHEETS:
        sheet(os.path.join(a.folder, f'E4_{key}.png'), title, rows)
    print('->', a.folder)


if __name__ == '__main__':
    main()
