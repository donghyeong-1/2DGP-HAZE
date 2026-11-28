"""효과음 v4 검토 자료 (S4, 2026-11-29). 아무도 소리를 들을 수 없어서 수치와 그림으로 본다.

생성기(tools/make_sfx_v4.py)와 따로 둔 도구다: 생성기는 어떤 음원도 읽지 않고, 이 도구만 다 구운 v4와
비교할 v3(녹음 바탕) 파일을 읽어 표와 그림을 만든다.

  python tools/review_sfx_v4.py shots/review
    -> S4_sfx_table.md (소리마다 v3 | v4: 길이·크기·최대·앞 무음·밝기·저음, 종류별 중앙값)
    -> S4_<계열>.png  (계열별 파형 + 스펙트로그램, 왼쪽 v3 | 오른쪽 v4, 같은 시간 축)
"""
import json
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

V4 = os.path.join(ROOT, 'assets', 'sfx_v4')
V3 = os.path.join(ROOT, 'assets', 'sfx_v3')
R = M.RATE

FAMILIES = [
    ('swing', '휘두르기', ['swing', 'swing_1', 'swing_2', 'swing_3', 'swing_air', 'swing_dash', 'swing_plunge', 'swing_fade',
                        'swing_awake', 'swing_critical', 'swing_enh1', 'swing_enh2', 'swing_enh3', 'accent_awake', 'accent_critical']),
    ('impact', '무기 타격', ['impact_pipe', 'impact_pipe_v2', 'impact_pipe_heavy', 'impact_pipe_dash', 'impact_pipe_air',
                         'impact_pipe_plunge', 'impact_enh1', 'impact_enh2', 'impact_enh3', 'impact_gauntlet', 'impact_pistol', 'impact_knife']),
    ('gun_chain', '총·사슬', ['shot', 'shot_v2', 'shot_fade', 'shot_awake', 'shot_critical', 'shot_big', 'chain_throw', 'chain_throw_fade',
                           'chain_throw_awake', 'chain_throw_critical', 'chain_throw_enhanced', 'chain_latch', 'chain_latch_heavy', 'chain_clash']),
    ('material', '적 재질', ['enemy_hit', 'hit_flesh', 'hit_beast', 'hit_small', 'hit_armor', 'hit_mech', 'hit_armor_crystal',
                          'hit_crystal', 'hit_ethereal', 'hit_boss_metal', 'hit_boss_crystal', 'hit_organic']),
    ('enemy', '적', ['enemy_die', 'windup_slum', 'windup_thrower', 'windup_hound', 'windup_guard', 'windup_drone', 'windup_cart',
                    'drone_torch', 'throw', 'throw_fade', 'throw_awake', 'throw_critical', 'throw_enhanced']),
    ('boss', '보스·궁극기', ['ark_bullet', 'ark_teleport', 'ark_roar', 'ark_absorb', 'ark_burst', 'ark_field', 'ult_cast', 'ult_hit',
                         'ult_final_pipe', 'ult_final_pistol', 'ult_final_gauntlet', 'ult_final_chain', 'ult_final_knife']),
    ('gauge', '게이지·처치', ['warn_low', 'warn_high', 'zone_awake', 'heartbeat', 'overload', 'overload_zap', 'stun_end', 'enhance',
                          'enhance_1', 'enhance_2', 'enhance_3', 'kill_streak_1', 'kill_streak_3', 'kill_streak_6', 'kill_last']),
    ('ui', '메뉴·보상', ['ui_move', 'ui_title_move', 'ui_value', 'ui_select', 'ui_start', 'ui_back', 'pickup', 'absorb_1', 'absorb_3',
                       'absorb_5', 'absorb_done']),
    ('move', '움직임·발소리', ['dash', 'jump', 'double_jump', 'land', 'hit', 'death', 'potion', 'step', 'step_v2', 'step_v3', 'step_v4',
                          'step_v5', 'step_v6']),
    ('amb', '환경음', ['amb_drip', 'amb_steam', 'amb_wind', 'amb_forge']),
]


def _font(size=14):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('malgun.ttf', size)
    except OSError:
        return ImageFont.load_default()


def sheet(path, title, rows, span):
    from PIL import Image, ImageDraw
    cols = [('녹음 v3 (assets/sfx_v3)', V3), ('합성 v4 (assets/sfx_v4)', V4)]
    cw, wh, sh = 560, 64, 96
    rowh = wh + sh + 28
    img = Image.new('RGB', (190 + len(cols) * (cw + 20) + 10, 56 + rowh * len(rows)), (16, 18, 22))
    d = ImageDraw.Draw(img)
    font = _font(14)
    d.text((10, 8), f'{title}  (가로 {span:.2f}초, 스펙트로그램 0~11kHz 아래가 낮은 음, 밝을수록 큼)', fill=(240, 220, 160), font=_font(16))
    for j, (ct, _) in enumerate(cols):
        d.text((190 + j * (cw + 20), 32), ct, fill=(200, 200, 200), font=font)
    for i, name in enumerate(rows):
        y0 = 56 + i * rowh
        d.text((10, y0 + 60), name, fill=(230, 230, 230), font=font)
        for j, (_ct, folder) in enumerate(cols):
            x0 = 190 + j * (cw + 20)
            p = os.path.join(folder, name + '.wav')
            if not os.path.exists(p):
                d.text((x0 + 4, y0 + 60), '(없음)', fill=(120, 120, 120), font=font)
                continue
            x = M.read_wav(p)[0]
            m = M.measure(x)
            n = int(span * R)
            xs = np.zeros(n)
            xs[:min(n, len(x))] = x[:n]
            colv = xs[:cw * (n // cw)].reshape(cw, -1)
            mid = y0 + wh // 2
            for c in range(cw):
                lo, hi = colv[c].min(), colv[c].max()
                d.line([(x0 + c, mid - int(hi * wh / 2)), (x0 + c, mid - int(lo * wh / 2))], fill=(120, 200, 230))
            d.line([(x0, mid), (x0 + cw, mid)], fill=(50, 60, 70))
            lx = x0 + int(len(x) / n * cw)
            if lx < x0 + cw:
                d.line([(lx, y0), (lx, y0 + wh)], fill=(200, 90, 90))           # 파일 끝
            seg = 256 if span < 0.5 else 512
            f_, t_, Z = signal.spectrogram(xs, fs=R, nperseg=seg, noverlap=seg * 3 // 4)
            Z = 10 * np.log10(Z[f_ <= 11000] + 1e-12)
            Z = np.clip((Z - (Z.max() - 70)) / 70, 0, 1)
            spec = Image.fromarray((np.flipud(Z) * 255).astype(np.uint8), 'L').resize((cw, sh), Image.BILINEAR)
            img.paste(Image.merge('RGB', (spec, spec.point(lambda v: int(v * 0.8)), spec.point(lambda v: int(v * 0.5)))),
                      (x0, y0 + wh + 2))
            d.text((x0 + 4, y0 + wh + sh + 5), f"{m['length']:.2f}s  크기 {m['loud_db']:.1f}  최대 {m['peak_db']:.1f}  "
                                               f"앞 {m['lead_ms']:.1f}ms  밝기 {m['centroid']:.0f}Hz  저음 {m['low']:.2f}",
                   fill=(170, 170, 170), font=font)
    img.save(path)


def table(path):
    import assets
    import config
    man = json.load(open(os.path.join(V4, 'MANIFEST.json'), encoding='utf-8'))['sounds']
    lines = ['# S4 효과음 v4 수치 (tools/review_sfx_v4.py)', '',
             '크기 = 가장 큰 50ms RMS(dBFS, 파일), 재생 = 크기 + 묶음 배율(v3 SFX_V3_LEVEL, v4 SFX_V4_LEVEL). 앞 = 최대값의 3%를 처음 넘는 시각(ms).',
             '밝기 = 스펙트럼 중심(Hz), 저음 = 200Hz 아래 에너지 비율. 아무도 귀로 듣지 않았다.', '',
             '| 이름 | 종류 | 길이 v3→v4 | 재생 크기 v3→v4 | 최대 v4 | 앞 v4(ms) | 밝기 v3→v4 | 저음 v3→v4 |',
             '|---|---|---|---|---|---|---|---|']
    groups = {}
    for name in sorted(man):
        g = man[name]['group']
        a = M.measure_file(os.path.join(V3, name + '.wav'))
        b = M.measure_file(os.path.join(V4, name + '.wav'))
        pa = a['loud_db'] + 20 * np.log10(assets.sfx_gain(name, 'v3'))
        pb = b['loud_db'] + 20 * np.log10(assets.sfx_gain(name, 'v4'))
        groups.setdefault(g, []).append((pa, pb, a['centroid'], b['centroid'], a['low'], b['low'], b['lead_ms']))
        lines.append(f"| {name} | {g} | {a['length']:.2f}→{b['length']:.2f} | {pa:.1f}→{pb:.1f} | {b['peak_db']:.1f} | "
                     f"{b['lead_ms']:.2f} | {a['centroid']:.0f}→{b['centroid']:.0f} | {a['low']:.2f}→{b['low']:.2f} |")
    lines += ['', '## 종류별 중앙값', '', '| 종류 | 수 | 재생 크기 v3→v4 | 밝기 v3→v4 | 저음 v3→v4 | 앞 v4 최대(ms) |', '|---|---|---|---|---|---|']
    for g, rs in sorted(groups.items()):
        a = np.array(rs)
        med = np.median(a, axis=0)
        lines.append(f'| {g} | {len(rs)} | {med[0]:.1f}→{med[1]:.1f} | {med[2]:.0f}→{med[3]:.0f} | {med[4]:.2f}→{med[5]:.2f} | {a[:, 6].max():.2f} |')
    lines += ['', f'v3 배율 {config.SFX_V3_LEVEL}, v4 배율 {config.SFX_V4_LEVEL}']
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def main(folder):
    os.makedirs(folder, exist_ok=True)
    table(os.path.join(folder, 'S4_sfx_table.md'))
    for key, title, rows in FAMILIES:
        longest = max(M.measure_file(os.path.join(V4, r + '.wav'))['length'] for r in rows)
        sheet(os.path.join(folder, f'S4_{key}.png'), title, rows, float(np.clip(longest, 0.25, 1.0)))
    print('->', folder)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'shots', 'review'))
