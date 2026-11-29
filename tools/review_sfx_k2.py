"""K2 새 동작 효과음 검토 자료 (2026-11-29). 아무도 소리를 들을 수 없어서 수치와 그림으로 본다.

생성기(tools/make_sfx_v5.py, tools/sfx_v5/)와 따로 둔 도구다: 생성기는 어떤 음원도 읽지 않고, 이 도구만 다 구운 파일을 읽어
나란히 그린다(W-F의 tools/review_sfx_v5.py와 같은 틀). 칸은 그 사건 자리에서 나는 소리:
  v1 (예전 묶음이 지금 내는 소리) | W-F v5 (K2 전: 빌리던 소리 또는 조용, 다시 만든 소리는 K2 전 파일) | K2 v5 (이번)
K2 전 파일은 git 기록(BEFORE 커밋)에서 꺼내 임시 폴더에 둔다.

  python tools/review_sfx_k2.py shots/review
    -> K2_sfx_table.md (소리마다 길이·재생 크기·앞 무음·밝기·저음, 사건과 예전 소리)
    -> K2_<계열>.png    (계열별 파형 + 스펙트로그램)
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))
import sfx_metrics as M  # noqa: E402

BEFORE = '0e3a6234'          # K2를 시작한 커밋 (W-F v5)
V1 = os.path.join(ROOT, 'assets', 'sfx_v1')
V5 = os.path.join(ROOT, 'assets', 'sfx_v5')
R = M.RATE

# 이름 -> (v1에서 그 자리 소리, W-F v5에서 그 자리 소리). None = 조용. '=' = 같은 이름(K2가 다시 만든 소리의 K2 전 파일)
SPOT = {
    'chain_swing_1': ('chain_throw', '='), 'chain_swing_2': ('chain_throw', '='), 'chain_swing_air': ('chain_throw', '='),
    'chain_swing_3': ('chain_throw', '='), 'chain_crack': (None, None), 'chain_crack_ground': (None, None),
    'chain_cinch': ('chain_latch', 'chain_latch'), 'chain_serpent': ('chain_throw_enhanced', 'charge_chain'),
    'chain_bite': ('chain_clash', 'chain_clash'), 'chain_squeeze': ('chain_latch', 'chain_latch'),
    'chain_quake': ('chain_clash', 'chain_clash'),
    'exec_start': ('swing_critical', 'swing_critical'), 'exec_chain_wrap': ('swing_critical', 'swing_critical'),
    'exec_chain_cinch': ('chain_clash', 'chain_clash'), 'exec_pipe_clang': ('impact_pipe_heavy', 'impact_pipe_heavy'),
    'exec_pistol_seeds': ('swing_critical', 'swing_critical'), 'exec_pistol_pop': (None, None),
    'exec_gauntlet_pulse': ('swing_critical', 'swing_critical'), 'exec_gauntlet_uppercut': (None, None),
    'mark_1': (None, None), 'mark_2': (None, None), 'mark_3': (None, None),
    'charge_land_pipe': (None, None), 'pipe_ult_blink': ('ult_hit', 'ult_hit'), 'pipe_ult_surge': (None, None),
    'pistol_dive_volley': (None, None), 'pistol_dive_shot': (None, None), 'ult_ki_sight': (None, None),
    'ult_ki_seed': ('ult_hit', 'ult_hit'), 'ult_ki_gather': ('ult_cast', 'ult_cast'), 'ult_ki_lance': ('shot_critical', 'shot_rail'),
    'ult_ki_burst': ('ult_hit', 'ult_hit'),
    'charge_land_gauntlet': (None, 'charge_land'), 'ult_gauntlet_gather': ('enhance_3', '='),
    'ult_gauntlet_pulse_1': (None, None), 'ult_gauntlet_pulse_2': (None, None), 'ult_gauntlet_pulse_3': (None, 'charge_full'),
    'ult_gauntlet_combo_2': (None, None), 'ult_gauntlet_combo_3': (None, None), 'ult_gauntlet_combo_4': (None, None),
    'ult_gauntlet_combo_5': (None, None), 'ult_gauntlet_collapse': (None, None),
    'ult_chain_unbind': (None, None), 'ult_chain_pull': ('chain_clash', '='), 'ult_chain_gather': ('chain_clash', 'chain_clash'),
}

FAMILIES = [
    ('chain_lash', '사슬 평타: 채찍 1·2타·점프, 땅에 튕김, 3타 회오리와 조임',
     ['chain_swing_1', 'chain_crack', 'chain_swing_2', 'chain_swing_air', 'chain_crack_ground', 'chain_swing_3', 'chain_cinch']),
    ('chain_move', '사슬 차징 serpent·찍기 균열 사슬·처형·궁극기 새 단계',
     ['chain_serpent', 'chain_bite', 'chain_squeeze', 'chain_quake', 'exec_chain_wrap', 'exec_chain_cinch', 'ult_chain_unbind',
      'ult_chain_pull', 'ult_chain_gather']),
    ('exec_mark', '대시 표식 1·2·3과 무기별 처형(대시 3타)',
     ['mark_1', 'mark_2', 'mark_3', 'exec_start', 'exec_pipe_clang', 'exec_pistol_seeds', 'exec_pistol_pop', 'exec_gauntlet_pulse',
      'exec_gauntlet_uppercut']),
    ('pipe', '철파이프 찍기 균열·궁극기 경로 빛줄기', ['charge_land_pipe', 'pipe_ult_blink', 'pipe_ult_surge']),
    ('pistol', '쌍권총 찍기 낙하 난사·궁극기 기탄 포격',
     ['pistol_dive_volley', 'pistol_dive_shot', 'ult_ki_sight', 'ult_ki_seed', 'ult_ki_gather', 'ult_ki_lance', 'ult_ki_burst']),
    ('gauntlet', '건틀릿 찍기 충격파 기둥·궁극기 3단 박동·N 연쇄·벽 붕괴',
     ['charge_land_gauntlet', 'ult_gauntlet_gather', 'ult_gauntlet_pulse_1', 'ult_gauntlet_pulse_2', 'ult_gauntlet_pulse_3',
      'ult_gauntlet_combo_2', 'ult_gauntlet_combo_5', 'ult_gauntlet_collapse']),
]
_before_dir = tempfile.mkdtemp()


def _before(name):
    """BEFORE 커밋의 assets/sfx_v5/<name>.wav를 임시 폴더로 꺼낸다 (없으면 None)."""
    path = os.path.join(_before_dir, name + '.wav')
    if not os.path.exists(path):
        r = subprocess.run(['git', 'show', f'{BEFORE}:assets/sfx_v5/{name}.wav'], cwd=ROOT, capture_output=True)
        if r.returncode != 0:
            return None
        with open(path, 'wb') as f:
            f.write(r.stdout)
    return path


def source(name, col):
    """(파일 경로 또는 None, 칸 메모)."""
    if col == 'k2':
        return os.path.join(V5, name + '.wav'), ''
    old1, oldv5 = SPOT[name]
    if col == 'v1':
        if old1 is None:
            return None, '(예전엔 조용)'
        return os.path.join(V1, old1 + '.wav'), f'({old1})'
    if oldv5 == '=':
        return _before(name), '(K2 전 파일)'
    if oldv5 is None:
        return None, '(W-F v5도 조용)'
    return _before(oldv5), f'({oldv5} 빌림)'


def _font(size=14):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('malgun.ttf', size)
    except OSError:
        return ImageFont.load_default()


def sheet(path, title, rows, span):
    from PIL import Image, ImageDraw
    cols = [('v1 (예전 묶음이 그 자리에서 내는 소리)', 'v1'), ('W-F v5 (K2 전)', 'wf'), ('K2 v5 (이번)', 'k2')]
    cw, wh, sh = 470, 56, 84
    rowh = wh + sh + 28
    img = Image.new('RGB', (200 + len(cols) * (cw + 16) + 10, 60 + rowh * len(rows)), (16, 18, 22))
    d = ImageDraw.Draw(img)
    font = _font(13)
    d.text((10, 8), f'K2 {title}  (가로 {span:.2f}초, 스펙트로그램 0~11kHz: 아래가 낮은 음, 밝을수록 큼)', fill=(240, 220, 160), font=_font(16))
    for j, (ct, _) in enumerate(cols):
        d.text((200 + j * (cw + 16), 34), ct, fill=(200, 200, 200), font=font)
    for i, name in enumerate(rows):
        y0 = 60 + i * rowh
        d.text((10, y0 + 56), name, fill=(230, 230, 230), font=font)
        for j, (_ct, col) in enumerate(cols):
            x0 = 200 + j * (cw + 16)
            p, note = source(name, col)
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
            wave_col = (120, 200, 230) if col == 'k2' else (150, 150, 150)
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
    man = json.load(open(os.path.join(V5, 'MANIFEST.json'), encoding='utf-8'))['sounds']
    lines = ['# K2 새 동작 효과음 수치 (tools/review_sfx_k2.py)', '',
             '재생 크기 = 가장 큰 50ms RMS(dBFS) + 묶음 배율(SFX_V5_LEVEL). 앞 = 최대값의 3%를 처음 넘는 시각(ms).',
             '밝기 = 스펙트럼 중심(Hz), 저음 = 200Hz 아래 에너지 비율. 아무도 귀로 듣지 않았다.', '',
             '| 이름 | 종류 | 변주 | 길이 | 재생 크기 | 앞(ms) | 밝기 | 저음 | v1 그 자리 | W-F v5 그 자리 |',
             '|---|---|---|---|---|---|---|---|---|---|']
    for _key, title, rows in FAMILIES:
        lines.append(f'| **{title}** | | | | | | | | | |')
        for name in rows:
            b = M.measure_file(os.path.join(V5, name + '.wav'))
            pb = b['loud_db'] + 20 * np.log10(assets.sfx_gain(name, 'v5'))
            o1, o5 = SPOT[name]
            lines.append(f"| {name} | {man[name]['group']} | {man[name]['variants']} | {b['length']:.2f} | {pb:.1f} | "
                         f"{b['lead_ms']:.2f} | {b['centroid']:.0f} | {b['low']:.2f} | {o1 or '조용'} | "
                         f"{'K2 전 파일' if o5 == '=' else (o5 or '조용')} |")
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def main(folder):
    os.makedirs(folder, exist_ok=True)
    table(os.path.join(folder, 'K2_sfx_table.md'))
    for key, title, rows in FAMILIES:
        longest = max(M.measure_file(os.path.join(V5, r + '.wav'))['length'] for r in rows)
        sheet(os.path.join(folder, f'K2_{key}.png'), title, rows, float(np.clip(longest, 0.25, 1.0)))
    print('->', folder)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'shots', 'review'))
