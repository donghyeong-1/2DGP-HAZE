"""E3 효과음 검토 자료 (2026-11-30). 아무도 소리를 들을 수 없어서 수치와 그림으로 본다.

E2판(assets/sfx_v6_e2, 지킨 소리는 assets/sfx_v6 그대로)과 E3판(assets/sfx_v6)을 종류별로 나란히 그린다.
칸마다 파형 + 스펙트로그램 + 무게감 지표(1kHz 아래 weight, 4kHz 위 high, 120Hz 아래 sub, 앞 40ms 세기 attack, 재생 크기).
맨 위 줄은 합격 기준(사용자가 합격이라 한 철파이프 평타 명중·건틀릿 명중·쌍권총 사격).

  python tools/review_sfx_e3.py shots/review
    -> E3_<종류>.png, E3_sfx_table.md (이름·사건·프롬프트·고른 이유·E2 -> E3 수치)
"""
import argparse
import csv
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
import make_sfx_e3 as E  # noqa: E402

V6 = os.path.join(ROOT, 'assets', 'sfx_v6')
E2 = os.path.join(ROOT, 'assets', 'sfx_v6_e2')
R = M.RATE
REF = ('impact_pipe', 'impact_gauntlet', 'shot')
SHEETS = [
    ('chain_basic', '1 사슬 평타 (채찍 1·2타·3타 회오리·점프 채찍·딱)', ('chain_swing_1', 'chain_swing_2', 'chain_swing_3',
                                                                 'chain_swing_air', 'chain_crack', 'chain_crack_ground',
                                                                 'chain_cinch', 'chain_latch', 'chain_latch_heavy', 'chain_clash')),
    ('chain_throw', '1 사슬 갈고리 던지기 (구간·강화)', ('chain_throw', 'chain_throw_fade', 'chain_throw_awake', 'chain_throw_critical',
                                                 'chain_throw_enhanced')),
    ('chain_charge', '1 사슬 차징·찍기 (회전·serpent·spread·quake)', ('charge_chain', 'chain_serpent', 'chain_bite', 'chain_squeeze',
                                                                'chain_spread', 'chain_reel_in', 'charge_land_chain', 'chain_quake')),
    ('dash', '2 대시 공격 (철파이프·건틀릿·사슬)', ('swing_dash', 'impact_pipe_dash', 'gauntlet_rush', 'gauntlet_burst', 'gauntlet_wall',
                                           'chain_sweep', 'chain_reel')),
    ('exec', '2 표식 처형 (대시 3타)', ('exec_start', 'exec_pipe_clang', 'exec_hit_pipe', 'exec_gauntlet_pulse',
                                   'exec_gauntlet_uppercut', 'exec_hit_gauntlet', 'exec_chain_wrap', 'exec_chain_cinch',
                                   'exec_hit_chain')),
    ('ult_pipe', '3 철파이프 궁극기', ('ult_cast_pipe', 'pipe_ult_blink', 'pipe_ult_surge', 'ult_final_pipe')),
    ('ult_gauntlet', '3 건틀릿 궁극기', ('ult_cast_gauntlet', 'ult_gauntlet_gather', 'ult_gauntlet_pulse_1', 'ult_gauntlet_pulse_3',
                                    'ult_gauntlet_rush', 'ult_gauntlet_punch', 'ult_gauntlet_crash', 'ult_gauntlet_combo_2',
                                    'ult_gauntlet_wall', 'ult_final_gauntlet', 'ult_gauntlet_collapse')),
    ('ult_chain', '3 사슬 궁극기', ('ult_cast_chain', 'ult_chain_unbind', 'ult_chain_release', 'ult_chain_volley', 'ult_chain_pull',
                                'ult_chain_gather', 'ult_final_chain')),
]
ROWS = 11


def _font(size=14):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('malgun.ttf', size)
    except OSError:
        return ImageFont.load_default()


def path_e2(name):
    """E2판 파일: 다시 만든 이름은 sfx_v6_e2, 지킨 이름은 sfx_v6 그대로, E3 새 이름은 없음(쌍권총과 같이 쓰던 공통 소리)."""
    p = os.path.join(E2, name + '.wav')
    if os.path.exists(p):
        return p, ''
    if name in E.KEEP:
        return os.path.join(V6, name + '.wav'), '(지킴: E3와 같은 파일)'
    old = {'ult_cast_pipe': 'ult_cast', 'ult_cast_gauntlet': 'ult_cast', 'ult_cast_chain': 'ult_cast',
           'exec_hit_pipe': 'impact_enh2', 'exec_hit_gauntlet': 'impact_enh2', 'exec_hit_chain': 'impact_enh2'}.get(name)
    if old:
        return os.path.join(V6, old + '.wav'), f'(E2는 공통 {old})'
    return None, ''


def play_db(name, path):
    import assets
    m = M.measure_file(path)
    folder = os.path.basename(os.path.dirname(path))
    import config
    g = config.SFX_V6_LEVEL * (config.SFX_GAIN_V6.get(name, 1.0) if folder == 'sfx_v6' else 1.0)
    _ = assets
    return m['loud_db'] + 20 * np.log10(g)


def _draw(img, d, path, name, x0, y0, cw, wh, sh, span, col, font, note=''):
    from PIL import Image
    x = M.read_wav(path)[0]
    w = E.weight_metrics(x)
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
    yb = y0 + wh + sh + 4                                      # 무게감 막대: weight(초록) high(빨강) sub(파랑)
    for k, (key, c) in enumerate((('weight', (110, 210, 120)), ('high', (230, 100, 90)), ('sub', (110, 150, 240)))):
        d.rectangle([x0 + k * 70, yb, x0 + k * 70 + int(60 * w[key]), yb + 8], fill=c)
        d.rectangle([x0 + k * 70, yb, x0 + k * 70 + 60, yb + 8], outline=(70, 70, 70))
    d.text((x0 + 215, yb - 4), f"{len(x) / R:.2f}s 재생 {play_db(name, path):.1f}dB  w{w['weight']:.2f} h{w['high']:.2f} "
                               f"s{w['sub']:.2f} 앞{w['attack']:.2f}", fill=(175, 175, 175), font=font)
    if note:
        d.text((x0 + 4, y0 + 2), note, fill=(230, 180, 120), font=font)


def sheet(path, title, rows):
    from PIL import Image, ImageDraw
    cw, wh, sh = 560, 54, 80
    rowh = wh + sh + 30
    lens = [M.measure_file(os.path.join(V6, r + '.wav'))['length'] for r in rows if os.path.exists(os.path.join(V6, r + '.wav'))]
    span = 2.5 if max(lens) > 1.0 else (1.0 if max(lens) > 0.5 else 0.5)
    rows = list(REF) + list(rows)
    img = Image.new('RGB', (250 + 2 * (cw + 16) + 10, 64 + rowh * len(rows)), (16, 18, 22))
    d = ImageDraw.Draw(img)
    font = _font(13)
    d.text((10, 8), f'E3 {title}  (가로 {span:.1f}초, 스펙트로그램 0~11kHz 아래가 낮은 음. 막대: 초록 1kHz 아래 / 빨강 4kHz 위 / 파랑 120Hz 아래)',
           fill=(240, 220, 160), font=_font(15))
    for j, ct in enumerate(('E2판 (사용자 불합격)', 'E3판 (이번)')):
        d.text((250 + j * (cw + 16), 36), ct, fill=(200, 200, 200), font=font)
    for i, name in enumerate(rows):
        y0 = 64 + i * rowh
        ref = i < len(REF)
        d.text((10, y0 + 40), name, fill=(150, 220, 150) if ref else (230, 230, 230), font=font)
        if ref:
            d.text((10, y0 + 60), '합격 기준(지킴)', fill=(150, 220, 150), font=font)
        p2, note = path_e2(name)
        if p2:
            _draw(img, d, p2, name, 250, y0, cw, wh, sh, span, (120, 200, 230), font, note)
        else:
            d.text((254, y0 + 50), '(E2에 없음)', fill=(130, 130, 130), font=font)
        p3 = os.path.join(V6, name + '.wav')
        if os.path.exists(p3):
            _draw(img, d, p3, name, 250 + cw + 16, y0, cw, wh, sh, span, (240, 190, 120), font)
    img.save(path)


def table(path):
    with open(os.path.join(V6, 'MANIFEST.json'), encoding='utf-8') as f:
        man = json.load(f)['sounds']
    prompts = {}
    with open(E.PROMPTS, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            prompts.setdefault(r['name'], {})[r['layer']] = r['prompt_en']
    lines = ['# E3 효과음 수치 (tools/review_sfx_e3.py)', '',
             '무게감 지표: weight = 1kHz 아래 에너지 비율, high = 4kHz 위, sub = 120Hz 아래, 앞 = 앞 40ms 안 최대값 / 전체 최대값.',
             '합격 기준(지킨 소리): impact_pipe w0.84 h0.03, impact_gauntlet w0.47 h0.11, swing_1 w0.80 h0.03. E2 사슬은 h0.73~0.98(목걸이 짤랑).',
             '고른 이유: 얼굴 겹(a) 후보마다 겹(b·공용 층·합성 붐·잔향)을 다 쌓아 구운 뒤 점수(E2 점수 + 무게 벌점)가 가장 낮은 것, '
             '변주는 서로 스펙트럼이 다른 것. 재생 크기 = 가장 큰 50ms RMS + 묶음 배율(config.SFX_GAIN_V6 포함). 아무도 귀로 듣지 않았다.', '',
             '| 우선 | 이름 | 사건 | 재생 크기 E2→E3 | weight E2→E3 | high E2→E3 | 길이 | 겹 | 고른 이유 | 프롬프트(얼굴) |',
             '|---|---|---|---|---|---|---|---|---|---|']
    names = sorted((n for n, s in man.items() if s['origin'].startswith('elevenlabs_e3')), key=E.priority)
    for name in names:
        s = man[name]
        p3 = os.path.join(V6, name + '.wav')
        p2, _ = path_e2(name)
        w3 = E.weight_metrics(M.read_wav(p3)[0])
        if p2:
            w2 = E.weight_metrics(M.read_wav(p2)[0])
            l2, ww, hh = f"{play_db(name, p2):.1f}", f"{w2['weight']:.2f}", f"{w2['high']:.2f}"
        else:
            l2 = ww = hh = '-'
        lay = s.get('layers') or {}
        parts = []
        if lay.get('b'):
            parts.append('b')
        parts += [q[0] for q in (lay.get('pool') or [])]
        if lay.get('sub'):
            parts.append('합성붐')
        if lay.get('verb'):
            parts.append('잔향')
        if lay.get('pitch'):
            parts.append(f"{lay['pitch']:+g}반음")
        if s['origin'] == 'elevenlabs_e3_derived':
            why = f"{s['derived_from']} {s['semitones']:+d}반음"
        else:
            pk = s['picked'][0]
            why = f"점수 {pk['total']} (E2부분 {pk['base']}), 원본 {os.path.basename(s['sources'][0])}"
        pr = prompts.get(name, {}).get('a', '') or prompts.get(s.get('derived_from', ''), {}).get('a', '')
        lines.append(f"| {E.priority(name)[0]} | {name} | {s['situation']} | {l2}→{play_db(name, p3):.1f} | {ww}→{w3['weight']:.2f} | "
                     f"{hh}→{w3['high']:.2f} | {s['length']} | {' + '.join(parts) or '-'} | {why} | {pr} |")
    lines += ['', '## 지킨 소리 (바이트 그대로)', '', '| 이름 | 까닭 |', '|---|---|']
    lines += [f'| {n} | {r} |' for n, r in sorted(E.KEEP.items())]
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


def rest_sheets(folder):
    with open(os.path.join(V6, 'MANIFEST.json'), encoding='utf-8') as f:
        man = json.load(f)['sounds']
    used = {n for _, _, rows in SHEETS for n in rows}
    by = {}
    for n, s in man.items():
        if s['origin'].startswith('elevenlabs_e3') and n not in used:
            by.setdefault(s['group'], []).append(n)
    out = []
    for g, names in sorted(by.items()):
        for k in range(0, len(names), ROWS):
            part = names[k:k + ROWS]
            suffix = f'_{k // ROWS + 1}' if len(names) > ROWS else ''
            out.append((f'rest_{g}{suffix}', f'4 그 밖 ({g}{suffix})', part))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder', nargs='?', default=os.path.join(ROOT, 'shots', 'review'))
    ap.add_argument('--only', nargs='*', help='그릴 판 이름 (chain_basic, dash, ...)')
    a = ap.parse_args()
    os.makedirs(a.folder, exist_ok=True)
    table(os.path.join(a.folder, 'E3_sfx_table.md'))
    for key, title, rows in SHEETS + rest_sheets(a.folder):
        if a.only and key not in a.only:
            continue
        rows = [r for r in rows if os.path.exists(os.path.join(V6, r + '.wav'))]
        if rows:
            sheet(os.path.join(a.folder, f'E3_{key}.png'), title, rows)
    print('->', a.folder)


if __name__ == '__main__':
    main()
