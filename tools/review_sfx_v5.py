"""효과음 v5 검토 자료 (W-F, 2026-11-29). 아무도 소리를 들을 수 없어서 수치와 그림으로 본다.

생성기(tools/make_sfx_v5.py)와 따로 둔 도구다: 생성기는 어떤 음원도 읽지 않고, 이 도구만 다 구운 v1·v4·v5 파일을 읽어
나란히 그린다. 새 사건(v5에만 있는 이름)은 v1·v4 칸에 그 묶음이 지금 그 자리에서 내는(빌리는) 소리를 그린다.

  python tools/review_sfx_v5.py shots/review
    -> W-F_sfx_table.md (소리마다 v4 | v5: 길이·재생 크기·앞 무음·밝기·저음, 종류별 중앙값)
    -> W-F_<계열>.png  (계열별 파형 + 스펙트로그램, 왼쪽부터 v1 | v4 | v5, 같은 시간 축)
"""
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

DIRS = {'v1': os.path.join(ROOT, 'assets', 'sfx_v1'), 'v4': os.path.join(ROOT, 'assets', 'sfx_v4'),
        'v5': os.path.join(ROOT, 'assets', 'sfx_v5')}
R = M.RATE

# 새 사건 -> 예전 묶음이 그 자리에서 내는 소리 (코드의 assets.play_new 둘째 인자. 여럿이면 첫째, 없으면 None = 조용)
BORROW = {'charge_start': None, 'charge_full': 'pickup', 'charge_dive': 'swing_plunge', 'charge_land': 'swing_critical',
          'charge_pipe': 'swing_3', 'charge_pipe_smash': None, 'charge_pistol': 'shot_big', 'charge_gauntlet': 'dash',
          'charge_chain': 'chain_throw_enhanced', 'charge_land_pistol': 'shot_critical', 'charge_land_chain': None,
          'punch_1': 'swing_1', 'punch_2': 'swing_2', 'punch_3': 'swing_3', 'gauntlet_rush': 'dash', 'gauntlet_burst': None,
          'gauntlet_wall': 'land', 'ult_gauntlet_gather': 'enhance_3', 'ult_gauntlet_rush': 'dash',
          'ult_gauntlet_punch': 'impact_gauntlet', 'ult_gauntlet_crash': 'impact_gauntlet', 'ult_gauntlet_wall': 'impact_pipe_heavy',
          'chain_swing_1': 'chain_throw', 'chain_swing_2': 'chain_throw', 'chain_swing_3': 'chain_throw',
          'chain_swing_air': 'chain_throw', 'chain_sweep': 'chain_throw', 'chain_reel': 'chain_clash',
          'ult_chain_release': 'ult_hit', 'ult_chain_volley': 'ult_hit', 'ult_chain_pull': 'chain_clash',
          'pistol_reload': 'ui_move', 'pistol_reload_done': 'ui_select', 'pistol_shell': None, 'shot_rail': 'shot_big',
          'ult_ki_shot': 'shot_big', 'pipe_enh2_blur': None, 'orb_absorb': None,
          'enemy_trap_spike': None, 'enemy_trap_vent': None, 'enemy_trap_laser': None}

FAMILIES = [
    ('charge', '공통 차징·무기별 차징', ['charge_start', 'charge_full', 'charge_dive', 'charge_land', 'charge_pipe', 'charge_pipe_smash',
                                  'charge_pistol', 'charge_land_pistol', 'charge_gauntlet', 'charge_chain', 'charge_land_chain']),
    ('gauntlet', '건틀릿 (평타·돌진·궁극기)', ['punch_1', 'punch_2', 'punch_3', 'impact_gauntlet', 'gauntlet_rush', 'gauntlet_burst',
                                      'gauntlet_wall', 'ult_gauntlet_gather', 'ult_gauntlet_rush', 'ult_gauntlet_punch',
                                      'ult_gauntlet_crash', 'ult_gauntlet_wall']),
    ('chain', '사슬 (휘두르기·갈고리·궁극기)', ['chain_swing_1', 'chain_swing_2', 'chain_swing_3', 'chain_swing_air', 'chain_sweep',
                                       'chain_reel', 'chain_throw', 'chain_latch', 'chain_latch_heavy', 'chain_clash',
                                       'ult_chain_release', 'ult_chain_volley', 'ult_chain_pull']),
    ('pistol', '쌍권총 (사격·장전·탄피·일섬·기 탄)', ['shot', 'shot_v2', 'shot_critical', 'shot_big', 'shot_rail', 'pistol_reload',
                                          'pistol_reload_done', 'pistol_shell', 'impact_pistol', 'ult_ki_shot']),
    ('pipe', '철파이프 (휘두르기·타격·블러)', ['swing_1', 'swing_2', 'swing_3', 'swing_air', 'swing_dash', 'swing_enh2', 'impact_pipe',
                                       'impact_pipe_heavy', 'impact_pipe_plunge', 'impact_enh2', 'pipe_enh2_blur']),
    ('material', '맞는 쪽 재질·함정', ['hit_flesh', 'hit_beast', 'hit_small', 'hit_armor', 'hit_mech', 'hit_crystal', 'hit_ethereal',
                                 'hit_boss_metal', 'hit_organic', 'enemy_trap_spike', 'enemy_trap_vent', 'enemy_trap_laser']),
    ('enemy', '적 예고·처치', ['windup_slum', 'windup_thrower', 'windup_hound', 'windup_guard', 'windup_drone', 'windup_cart',
                          'enemy_die', 'kill_streak_1', 'kill_streak_6', 'kill_last']),
    ('body', '움직임·맞음·보상·구슬', ['dash', 'jump', 'double_jump', 'land', 'step', 'hit', 'pickup', 'absorb_1', 'absorb_done',
                                 'orb_absorb', 'enhance_1', 'enhance_3']),
]


def _font(size=14):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('malgun.ttf', size)
    except OSError:
        return ImageFont.load_default()


def source(name, s):
    """(파일 경로, 칸에 적을 말). 새 사건은 v1·v4에서 그 묶음이 빌려 내는 소리."""
    p = os.path.join(DIRS[s], name + '.wav')
    if os.path.exists(p):
        return p, ''
    base = name.rsplit('_v', 1)[0] if name[-3:-1] == '_v' else name
    alt = BORROW.get(base)
    if alt:
        q = os.path.join(DIRS[s], alt + '.wav')
        if os.path.exists(q):
            return q, f'(새 사건: {alt} 빌림)'
    return None, '(새 사건: 예전엔 조용)' if base in BORROW else '(없음)'


def sheet(path, title, rows, span):
    from PIL import Image, ImageDraw
    cols = [('2차 발표 v1 (기본)', 'v1'), ('합성 v4', 'v4'), ('참고 v5 (이번)', 'v5')]
    cw, wh, sh = 470, 56, 84
    rowh = wh + sh + 28
    img = Image.new('RGB', (200 + len(cols) * (cw + 16) + 10, 60 + rowh * len(rows)), (16, 18, 22))
    d = ImageDraw.Draw(img)
    font = _font(13)
    d.text((10, 8), f'W-F {title}  (가로 {span:.2f}초, 스펙트로그램 0~11kHz: 아래가 낮은 음, 밝을수록 큼)', fill=(240, 220, 160), font=_font(16))
    for j, (ct, _) in enumerate(cols):
        d.text((200 + j * (cw + 16), 34), ct, fill=(200, 200, 200), font=font)
    for i, name in enumerate(rows):
        y0 = 60 + i * rowh
        d.text((10, y0 + 56), name, fill=(230, 230, 230), font=font)
        for j, (_ct, s) in enumerate(cols):
            x0 = 200 + j * (cw + 16)
            p, note = source(name, s)
            if p is None:
                d.text((x0 + 4, y0 + 56), note, fill=(120, 120, 120), font=font)
                continue
            x = M.read_wav(p)[0]
            m = M.measure(x)
            n = int(span * R)
            xs = np.zeros(n)
            xs[:min(n, len(x))] = x[:n]
            colv = xs[:cw * (n // cw)].reshape(cw, -1)
            mid = y0 + wh // 2
            wave_col = (120, 200, 230) if not note else (150, 150, 150)
            for c in range(cw):
                lo, hi = colv[c].min(), colv[c].max()
                d.line([(x0 + c, mid - int(hi * wh / 2)), (x0 + c, mid - int(lo * wh / 2))], fill=wave_col)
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
            if note:
                d.text((x0 + 4, y0 + 2), note, fill=(230, 180, 120), font=font)
            d.text((x0 + 4, y0 + wh + sh + 5), f"{m['length']:.2f}s  크기 {m['loud_db']:.1f}  앞 {m['lead_ms']:.1f}ms  "
                                               f"밝기 {m['centroid']:.0f}Hz  저음 {m['low']:.2f}", fill=(170, 170, 170), font=font)
    img.save(path)


def table(path):
    import assets
    man = json.load(open(os.path.join(DIRS['v5'], 'MANIFEST.json'), encoding='utf-8'))['sounds']
    lines = ['# W-F 효과음 v5 수치 (tools/review_sfx_v5.py)', '',
             '재생 크기 = 가장 큰 50ms RMS(dBFS) + 묶음 배율(v4 SFX_V4_LEVEL, v5 SFX_V5_LEVEL). 앞 = 최대값의 3%를 처음 넘는 시각(ms).',
             '밝기 = 스펙트럼 중심(Hz), 저음 = 200Hz 아래 에너지 비율. 출처 v4 = v4 설계 그대로. 아무도 귀로 듣지 않았다.', '',
             '| 이름 | 종류 | 출처 | 길이 v4→v5 | 재생 크기 v4→v5 | 앞 v5(ms) | 밝기 v4→v5 | 저음 v4→v5 |',
             '|---|---|---|---|---|---|---|---|']
    groups = {}
    for name in sorted(man):
        g = man[name]['group']
        b = M.measure_file(os.path.join(DIRS['v5'], name + '.wav'))
        pb = b['loud_db'] + 20 * np.log10(assets.sfx_gain(name, 'v5'))
        p4, note = source(name, 'v4')
        if p4:
            a = M.measure_file(p4)
            pa = a['loud_db'] + 20 * np.log10(assets.sfx_gain(os.path.basename(p4)[:-4], 'v4'))
            old = (f"{a['length']:.2f}", f'{pa:.1f}', f"{a['centroid']:.0f}", f"{a['low']:.2f}")
        else:
            old = ('-', '-', '-', '-')
        groups.setdefault(g, []).append((pb, b['centroid'], b['low'], b['lead_ms']))
        lines.append(f"| {name} | {g} | {man[name]['origin']}{' ' + note if note else ''} | {old[0]}→{b['length']:.2f} | "
                     f"{old[1]}→{pb:.1f} | {b['lead_ms']:.2f} | {old[2]}→{b['centroid']:.0f} | {old[3]}→{b['low']:.2f} |")
    lines += ['', '## 종류별 중앙값 (v5)', '', '| 종류 | 수 | 재생 크기 | 밝기 | 저음 | 앞 최대(ms) |', '|---|---|---|---|---|---|']
    for g, rs in sorted(groups.items()):
        a = np.array(rs)
        med = np.median(a, axis=0)
        lines.append(f'| {g} | {len(rs)} | {med[0]:.1f} | {med[1]:.0f} | {med[2]:.2f} | {a[:, 3].max():.2f} |')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def main(folder):
    os.makedirs(folder, exist_ok=True)
    table(os.path.join(folder, 'W-F_sfx_table.md'))
    for key, title, rows in FAMILIES:
        longest = max(M.measure_file(os.path.join(DIRS['v5'], r + '.wav'))['length'] for r in rows)
        sheet(os.path.join(folder, f'W-F_{key}.png'), title, rows, float(np.clip(longest, 0.25, 1.0)))
    print('->', folder)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'shots', 'review'))
