"""효과음 v6 검토 자료 (E2, 2026-11-30). 아무도 소리를 들을 수 없어서 수치와 그림으로 본다.

v5(코드 합성)와 v6(ElevenLabs)를 종류별로 나란히 그린다. v6에 없는 이름은 게임이 v5를 쓴다(칸에 적는다).

  python tools/review_sfx_v6.py shots/review
    -> E2_<종류>.png  (파형 + 스펙트로그램, 왼쪽 v5 | 오른쪽 v6, 같은 시간 축)
    -> E2_sfx_table.md (소리마다 v5 -> v6: 길이·재생 크기·앞 무음·밝기·저음, 원본과 고른 수치)
    -> E2_candidates_<이름>.png (--cand 이름...: 그 소리의 원본 후보 전부, 다듬기 전)
"""
import argparse
import json
import os
import sys

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))
import sfx_metrics as M  # noqa: E402
import make_sfx_v6 as G  # noqa: E402

V5 = os.path.join(ROOT, 'assets', 'sfx_v5')
V6 = os.path.join(ROOT, 'assets', 'sfx_v6')
R = M.RATE
GROUP_TITLE = {'swing': '휘두르기·주먹', 'impact': '타격', 'material': '맞는 쪽 재질·함정', 'hurt': '주인공 맞음', 'move': '움직임',
               'shot': '총', 'chain': '사슬', 'enemy': '적 처치·던지기', 'ui': '메뉴', 'mech': '장전·탄피', 'charge': '차징',
               'accent': '구간 색·표식·연쇄', 'reward': '보상·흡수·구슬', 'windup': '적 예고', 'gauge': '게이지·강화·박동',
               'big': '큰 소리(오버로드·궁극기 마무리)', 'boss': '보스·궁극기', 'amb': '환경음'}
ROWS_PER_SHEET = 12


def _font(size=14):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('malgun.ttf', size)
    except OSError:
        return ImageFont.load_default()


def _draw(img, d, x, x0, y0, cw, wh, sh, span, col, font, note=''):
    from PIL import Image
    m = M.measure(x)
    n = int(span * R)
    xs = np.zeros(n)
    xs[:min(n, len(x))] = x[:n]
    colv = xs[:cw * (n // cw)].reshape(cw, -1)
    mid = y0 + wh // 2
    peak = max(1e-6, float(np.abs(xs).max()))
    scale = 1.0 if peak > 0.2 else 0.9 / peak                 # 원본 후보는 크기가 제각각: 작은 것은 키워 그린다
    for c in range(cw):
        lo, hi = colv[c].min() * scale, colv[c].max() * scale
        d.line([(x0 + c, mid - int(hi * wh / 2)), (x0 + c, mid - int(lo * wh / 2))], fill=col)
    d.line([(x0, mid), (x0 + cw, mid)], fill=(50, 60, 70))
    lx = x0 + int(len(x) / n * cw)
    if lx < x0 + cw:
        d.line([(lx, y0), (lx, y0 + wh)], fill=(200, 90, 90))
    seg = 256 if span < 0.5 else 512
    f_, _t, Z = signal.spectrogram(xs, fs=R, nperseg=seg, noverlap=seg * 3 // 4)
    Z = 10 * np.log10(Z[f_ <= 11000] + 1e-12)
    Z = np.clip((Z - (Z.max() - 70)) / 70, 0, 1)
    spec = Image.fromarray((np.flipud(Z) * 255).astype(np.uint8), 'L').resize((cw, sh), Image.BILINEAR)
    img.paste(Image.merge('RGB', (spec, spec.point(lambda v: int(v * 0.8)), spec.point(lambda v: int(v * 0.5)))),
              (x0, y0 + wh + 2))
    if note:
        d.text((x0 + 4, y0 + 2), note, fill=(230, 180, 120), font=font)
    d.text((x0 + 4, y0 + wh + sh + 5), f"{m['length']:.2f}s  크기 {m['loud_db']:.1f}  앞 {m['lead_ms']:.1f}ms  "
                                       f"밝기 {m['centroid']:.0f}Hz  저음 {m['low']:.2f}", fill=(170, 170, 170), font=font)


def sheet(path, title, rows, man6):
    from PIL import Image, ImageDraw
    cw, wh, sh = 560, 56, 84
    rowh = wh + sh + 28
    span = 1.0 if any(G.v5_manifest()[r]['length'] > 0.5 for r in rows) else 0.5
    img = Image.new('RGB', (260 + 2 * (cw + 16) + 10, 60 + rowh * len(rows)), (16, 18, 22))
    d = ImageDraw.Draw(img)
    font = _font(13)
    d.text((10, 8), f'E2 {title}  (가로 {span:.2f}초, 스펙트로그램 0~11kHz: 아래가 낮은 음, 밝을수록 큼)', fill=(240, 220, 160),
           font=_font(16))
    for j, ct in enumerate(('코드 합성 v5 (지난 기본)', 'ElevenLabs v6 (이번 기본)')):
        d.text((260 + j * (cw + 16), 34), ct, fill=(200, 200, 200), font=font)
    for i, name in enumerate(rows):
        y0 = 60 + i * rowh
        base = name if name in man6 else name.rsplit('_v', 1)[0]
        info = man6.get(base)
        d.text((10, y0 + 50), name, fill=(230, 230, 230), font=font)
        if info:
            org = {'elevenlabs_user': '사용자 원본', 'elevenlabs_api': 'API', 'elevenlabs_mixed': '사용자+API',
                   'elevenlabs_derived': f"{info.get('derived_from')} {info.get('semitones', 0):+d}반음"}[info['origin']]
            d.text((10, y0 + 70), org, fill=(150, 200, 160), font=font)
        _draw(img, d, M.read_wav(os.path.join(V5, name + '.wav'))[0], 260, y0, cw, wh, sh, span, (120, 200, 230), font)
        p6 = os.path.join(V6, name + '.wav')
        x1 = 260 + cw + 16
        if os.path.exists(p6):
            _draw(img, d, M.read_wav(p6)[0], x1, y0, cw, wh, sh, span, (240, 190, 120), font)
        else:
            d.text((x1 + 4, y0 + 56), '(v6에 없음: 게임은 v5를 쓴다)', fill=(130, 130, 130), font=font)
    img.save(path)


def candidates_sheet(path, name):
    from PIL import Image, ImageDraw
    spec = G.v5_manifest()[name]
    rows = G.candidates(name)
    cw, wh, sh = 900, 56, 84
    rowh = wh + sh + 28
    img = Image.new('RGB', (420 + cw + 10, 60 + rowh * len(rows)), (16, 18, 22))
    d = ImageDraw.Draw(img)
    font = _font(13)
    d.text((10, 8), f"E2 후보 {name} (게임 길이 {spec['length']}초, 원본 그대로 가로 1.5초)", fill=(240, 220, 160), font=_font(16))
    for i, (p, src) in enumerate(rows):
        y0 = 60 + i * rowh
        x, clipped = G.load_raw(p)
        m = G.analyse(name, x, clipped, spec['length'], spec['group'])
        d.text((10, y0 + 30), os.path.basename(p) + ('  (사용자)' if src == 'elevenlabs_user' else '  (API)'), fill=(230, 230, 230), font=font)
        d.text((10, y0 + 50), f"점수 {m['score']}  시작 {m['onset_ms']}ms  창 +{m['shift_ms']}ms", fill=(170, 200, 170), font=font)
        d.text((10, y0 + 70), f"남김 {m['keep']}  사건 {m['events']}  목소리 {m['voiced']}  잘림 {m['clipped']}", fill=(170, 200, 170), font=font)
        _draw(img, d, x, 420, y0, cw, wh, sh, 1.5, (240, 190, 120), font)
        s = G.window(x, spec['length'], spec['group'])
        a, b = 420 + int(s / (1.5 * R) * cw), 420 + int((s + spec['length'] * R) / (1.5 * R) * cw)
        d.rectangle([a, y0, min(b, 420 + cw), y0 + wh], outline=(120, 240, 140))       # 게임에 쓰는 창
    img.save(path)


def table(path, man6):
    import assets
    man5 = G.v5_manifest()
    lines = ['# E2 효과음 v6 수치 (tools/review_sfx_v6.py)', '',
             '재생 크기 = 가장 큰 50ms RMS(dBFS) + 묶음 배율. 앞 = 최대값의 3%를 처음 넘는 시각(ms). 밝기 = 스펙트럼 중심(Hz),',
             '저음 = 200Hz 아래 에너지 비율. 고른 수치: 원본의 시작(ms) / 게임 길이 창에 든 에너지 비율 / 사건 수 / 목소리 주기성.',
             '아무도 귀로 듣지 않았다.', '',
             '| 이름 | 종류 | 출처 | 길이 v5→v6 | 재생 크기 v5→v6 | 앞 v6(ms) | 밝기 v5→v6 | 저음 v5→v6 | 고른 원본 (시작/남김/사건/목소리) |',
             '|---|---|---|---|---|---|---|---|---|']
    for name in man5:
        a = M.measure_file(os.path.join(V5, name + '.wav'))
        pa = a['loud_db'] + 20 * np.log10(assets.sfx_gain(name, 'v5'))
        info = man6.get(name)
        if not info:
            lines.append(f"| {name} | {man5[name]['group']} | v5 그대로 | {a['length']:.2f} | {pa:.1f} | - | {a['centroid']:.0f} | "
                         f"{a['low']:.2f} | - |")
            continue
        b = M.measure_file(os.path.join(V6, name + '.wav'))
        pb = b['loud_db'] + 20 * np.log10(assets.sfx_gain(name, 'v6'))
        if info['origin'] == 'elevenlabs_derived':
            pick = f"{info['derived_from']} {info['semitones']:+d}반음"
        else:
            pick = '; '.join(f"{os.path.basename(s)} {m['onset_ms']}/{m['keep']}/{m['events']}/{m['voiced']}"
                             for s, m in zip(info['sources'], info['picked']))
        lines.append(f"| {name} | {info['group']} | {info['origin'].replace('elevenlabs_', '')} | {a['length']:.2f}→{b['length']:.2f} | "
                     f"{pa:.1f}→{pb:.1f} | {b['lead_ms']:.2f} | {a['centroid']:.0f}→{b['centroid']:.0f} | {a['low']:.2f}→{b['low']:.2f} | {pick} |")
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder', nargs='?', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--cand', nargs='*')
    a = ap.parse_args()
    os.makedirs(a.folder, exist_ok=True)
    if a.cand:
        for n in a.cand:
            candidates_sheet(os.path.join(a.folder, f'E2_candidates_{n}.png'), n)
        return
    with open(os.path.join(V6, 'MANIFEST.json'), encoding='utf-8') as f:
        man6 = json.load(f)['sounds']
    man5 = G.v5_manifest()
    table(os.path.join(a.folder, 'E2_sfx_table.md'), man6)
    by = {}
    for n, s in man5.items():
        by.setdefault(s['group'], []).append(n)
    for g, names in by.items():
        for k in range(0, len(names), ROWS_PER_SHEET):
            part = names[k:k + ROWS_PER_SHEET]
            suffix = f'_{k // ROWS_PER_SHEET + 1}' if len(names) > ROWS_PER_SHEET else ''
            sheet(os.path.join(a.folder, f'E2_{g}{suffix}.png'), GROUP_TITLE.get(g, g) + suffix, part, man6)
    print('->', a.folder)


if __name__ == '__main__':
    main()
