"""S5 N-00 원형 효과음 검토 자료 (2026-12-10). 아무도 소리를 들을 수 없어서 수치와 그림으로 본다.

  python tools/s5_sound_count.py            # 먼저: 봇 대결 기록 shots/review/S5_fight.json
  python tools/review_sfx_s5.py [폴더]      # -> S5_sfx_table.md, S5_sfx_wave.png, S5_timeline.png

- S5_sfx_table.md: 이름, 사건, 길이, 피크, 앞 무음, 밝기(스펙트럼 무게중심), 저역 비율, 변주 수, 고른 후보와 이유, 봇 대결 횟수·겹침
- S5_sfx_wave.png: 소리마다 왼쪽 = 예전에 빌려 쓰던 소리, 오른쪽 = 이번 전용 소리 (파형 + 스펙트로그램 + 띠 막대)
- S5_timeline.png: 봇 대결에서 실제로 난 패턴(찌르기, 칼날 회전, 대검, 오버로드 폭발)의 예고·발사·닿음 시각과 소리 시작·끝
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
import make_sfx_s5 as S  # noqa: E402
import config  # noqa: E402
import assets  # noqa: E402

V6 = os.path.join(ROOT, 'assets', 'sfx_v6')
R = M.RATE
O = config.ORIGIN
BAND = (('sub', (110, 150, 240)), ('lowmid', (110, 210, 120)), ('mid', (230, 200, 90)), ('high', (230, 100, 90)))
WHY = {   # 고른 까닭 (모두 코드 합성 한 가지라 '후보'는 tools/make_sfx_s5.py의 겹 설계를 고친 판들 가운데 마지막 것)
    'origin_blade_fly': '빌린 swing_critical(주인공 치명 휘두르기)과 겹치지 않게 칼날 울림+도플러 휘파람. 여섯 자루가 겹쳐도 작게(-14)',
    'origin_volley_out': '여섯 자루가 한 번에 펼쳐지는 바람 + 칼날 다발. 휘두르기 묶음이라 주인공 타격보다 작게',
    'origin_volley_back': "돌아와 꽂히는 '착'을 돌아오는 시간(0.32초) 끝에 맞춤. 빌린 chain_latch(사슬)는 주인공 무기 소리라 버림",
    'origin_rain_fall': '빌린 소리가 없던 사건(첫 검이 내리꽂힐 때). 높은 휘파람이 내려감',
    'origin_blade_hit': '검이 벽·바닥에 박히는 짧은 유리+강철. 앞 무음 0. hit_crystal(주인공 타격의 결정 재질)과 갈림',
    'origin_blade_stick': "검 비가 꽂히는 '쿵+칭'. 0.09초 간격 여섯 번은 소리 수 제한이 걸러 셋까지 겹친다",
    'origin_guard_block': "막기 '팅'. 주인공 사슬 소리(chain_clash)를 빌렸던 자리. 셋째 변주가 밝은 편(고역 0.78)",
    'origin_prison': '검 감옥이 닫히는 순간(0.1초)에 맞춘 무거운 철컥 + 유리 울림',
    'origin_fan': '사라졌다 나타나 베는 부채꼴 베기. 낮은 몸통 + 넓은 칼날',
    'origin_blink': '사라짐: 높은 결정이 말려 들어가는 소리. 아크 순간이동(청록 기계음)과 갈림',
    'origin_appear': '빌린 소리가 없던 사건(다시 나타남). 베기 전(나타남 0.58·배율초)에 끝남',
    'origin_guard': '방어 자세 2.4초: 검이 빠르게 도는 낮은 윙윙 + 결정 울림. 확신이 낮은 소리',
    'origin_pillar': '결정 기둥이 솟는 쿵. 주인공 파이프 내리찍기(impact_pipe_plunge)를 빌렸던 자리',
    'origin_pillar_break': '기둥·대검이 부서지는 파편. 변주 셋',
    'origin_chunk_throw': '결정 덩어리 던지기의 무거운 바람',
    'origin_chunk_land': '덩어리가 떨어져 깨짐. 주인공 타격보다 2dB 남짓 작음(가장 가까운 소리)',
    'origin_great_warn': '대검 예고: 3페이즈 예고 1.34초 안에서 끝나는 상승음. 아크 장(ark_field)을 빌렸던 자리',
    'origin_great_fall': '대검이 떨어지는 0.356초에 꼭 맞춘 내려가는 바람, 닿기 직전이 가장 큼',
    'origin_great_impact': '대검 착지: 쿵 + 결정 울림 꼬리 2초. 주인공 궁극기 막타(ult_final_gauntlet)를 빌렸던 자리',
    'origin_meteor': '결정 낙하. 0.16초 간격이라 소리 수 제한(창 0.55초, 셋)',
    'origin_burst_charge': '오버로드 모으기 1.7초 = 터지기까지. 끝에서 바로 닫힘',
    'origin_burst': '오버로드 폭발. 주인공 오버로드(overload)와 헷갈리지 않게 붉은 결정 울림·파편을 크게 (중고역 +0.15 넘음)',
    'origin_kneel': '빌린 소리가 없던 사건(폭발 뒤 무릎). 결정이 식는 소리',
    'origin_summon': '동료 부르기·되살리기 끝. 아크 순간이동을 빌렸던 자리',
    'origin_absorb_stream': '쓰러진 동료의 결정이 빨려 가는 1.1초 = 흡수 시간',
    'origin_absorb': '흡수 끝(보스에게 닿음)',
    'origin_revive': '동료 되살리기 3초 동안 처음에 한 번. 주인공 강화음(enhance)을 빌렸던 자리. 확신이 낮은 소리',
    'origin_ally_windup': '빌린 소리가 없던 사건(동료 공격 준비). 동료 예고(가장 짧은 것)보다 짧게',
    'origin_ally_throw': '동료 투척. 변주 셋',
    'origin_bolt_pop': '빌린 소리가 없던 사건(볼트가 터짐). 작게(-16)',
    'origin_ally_fall': '동료가 결정 더미로 굳음',
    'origin_roar': '포효(등장·페이즈 전환·지휘 끝). 톱니파+포먼트로 만든 합성 목소리. 가장 확신이 낮다',
    'origin_death': '쓰러짐 첫 소리',
    'origin_shatter': '쓰러진 뒤 0.62초에 몸이 부서짐. 결정 파편 꼬리 1.8초',
}


def _font(size=14):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('malgun.ttf', size)
    except OSError:
        return ImageFont.load_default()


def _man():
    with open(os.path.join(V6, 'MANIFEST.json'), encoding='utf-8') as fh:
        return json.load(fh)['sounds']


def _fight():
    p = os.path.join(ROOT, 'shots', 'review', 'S5_fight.json')
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as fh:
        return json.load(fh)


def borrowed_path(name):
    b = _man()[name].get('borrowed')
    if not b or b.startswith('(') or b == 'none':
        return None, None
    b = b.split()[0].strip(',')
    return b, assets.sfx_path(b, 'v6')


def play_db(path, name):
    return M.measure_file(path)['loud_db'] + 20 * math.log10(assets.sfx_gain(name, 'v6'))


def table(path):
    man = _man()
    fight = _fight()
    runs = fight['runs'] if fight else []
    lines = ['# S5 N-00 원형 효과음 표 (tools/review_sfx_s5.py)', '',
             '- 만든 방법: 전부 코드 합성(tools/make_sfx_s5.py). ElevenLabs는 2026-12-10에 남은 크레딧 0(quota_exceeded)이라 쓰지 않았다(쓴 크레딧 0).',
             '  API로 만들 때 쓸 프롬프트는 docs/elevenlabs/prompts_s5.csv에 남겼다.',
             '- 아무도 귀로 듣지 않았다. 아래 수치와 S5_sfx_wave.png, S5_timeline.png로만 확인했다.',
             '- 길이 = 파일 길이(초), 피크 = dBFS, 앞 무음 = 처음 소리가 나기까지(ms), 밝기 = 스펙트럼 무게중심(Hz),',
             '  저역 = 250Hz 아래 에너지 비율(sfx_metrics), 띠 = sub(<120Hz)/중저역(~1kHz)/중역(1~4kHz)/고역(>4kHz),',
             '  재생 = 가장 큰 50ms RMS + 20log10(재생 배율) (주인공 철파이프 명중 impact_pipe = '
             f"{play_db(assets.sfx_path('impact_pipe', 'v6'), 'impact_pipe'):.1f}dB)",
             '- 봇 대결 = tools/s5_sound_count.py 세 판(시드 0·1·2, 철파이프, 무적 주인공)에서 난 횟수, 같은 이름 최대 겹침', '',
             '| 이름 | 사건 | 길이 | 피크 | 앞 무음 | 밝기 | 저역 | 띠 sub/중저/중/고 | 재생 dB | 변주 | 봇 대결 횟수 | 최대 겹침 | 예전에 빌린 소리 | 고른 까닭 |',
             '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for n in S.SOUNDS:
        s = man[n]
        ms = [M.measure_file(os.path.join(V6, f + '.wav')) for f in s['files']]
        es = [E.metrics(M.read_wav(os.path.join(V6, f + '.wav'))[0]) for f in s['files']]

        def rng(vals, fmt):
            lo, hi = min(vals), max(vals)
            return fmt.format(lo) if abs(hi - lo) < 1e-9 or fmt.format(lo) == fmt.format(hi) else f'{fmt.format(lo)}~{fmt.format(hi)}'
        bands = '/'.join(f"{np.mean([e[k] for e in es]):.2f}" for k, _ in BAND)
        cnt = '/'.join(str(r['summary']['origin'].get(n, 0)) for r in runs) if runs else '-'
        ov = max((r['summary']['same_name_overlap'].get(n, 0) for r in runs), default=0) if runs else '-'
        lines.append(f"| {n} | {s['situation']} | {rng([m['length'] for m in ms], '{:.2f}')} | "
                     f"{rng([m['peak_db'] for m in ms], '{:.1f}')} | {rng([m['lead_ms'] for m in ms], '{:.1f}')} | "
                     f"{rng([m['centroid'] for m in ms], '{:.0f}')} | {rng([m['low'] for m in ms], '{:.2f}')} | {bands} | "
                     f"{play_db(os.path.join(V6, n + '.wav'), n):.1f} | {s['variants']} | {cnt} | {ov} | {s['borrowed']} | {WHY.get(n, '')} |")
    lines += ['', '## 그대로 둔 소리', '',
              '- hit_boss_crystal(보스 몸이 맞는 소리), warn_low·warn_high(예고음)는 과제 표대로 그대로 쓴다.',
              '- 동료의 돌진·방패 밀치기는 일반 적 코드(src/enemy.py, 이번 범위 밖)가 내는 dash 그대로다.']
    if runs:
        lines += ['', '## 봇 대결 (tools/s5_sound_count.py)', '',
                  '| 시드 | 결과 | 시간 | 페이즈 시작 | N-00 소리 수 | 종류 | N-00끼리 최대 겹침 | 모든 소리 최대 겹침 | 제한으로 거름 |',
                  '|---|---|---|---|---|---|---|---|---|']
        for r in runs:
            sm = r['summary']
            lines.append(f"| {r['seed']} | {r['result']} | {r['time']}초 | {r['phase_t']} | {sum(sm['origin'].values())} | "
                         f"{len(sm['origin'])} | {sm['origin_overlap'][0]} | {sm['all_overlap'][0]} | {r['skips']} |")
        mx = fight['mixer']
        lines += ['', f"- SDL_mixer(소리 장치 dummy)로 origin_* 파일 {mx['ok']}개를 읽었고, 못 읽은 것 {len(mx['bad'])}개.",
                  '- 모든 소리 최대 겹침에는 주인공 휘두르기·명중·구슬 소리가 들어 있다(믹서 채널 32).']
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')


def _draw(img, d, path, x0, y0, cw, wh, sh, span, col, font, label):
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
    seg = 256 if span < 0.8 else 512
    f_, _t, Z = signal.spectrogram(xs, fs=R, nperseg=seg, noverlap=seg * 3 // 4)
    Z = 10 * np.log10(Z[f_ <= 11000] + 1e-12)
    Z = np.clip((Z - (Z.max() - 70)) / 70, 0, 1)
    spec = Image.fromarray((np.flipud(Z) * 255).astype(np.uint8), 'L').resize((cw, sh), Image.BILINEAR)
    img.paste(Image.merge('RGB', (spec, spec.point(lambda v: int(v * 0.8)), spec.point(lambda v: int(v * 0.5)))),
              (x0, y0 + wh + 2))
    yb = y0 + wh + sh + 4
    xb = x0
    for key, c in BAND:
        w = int(160 * m[key])
        if w:
            d.rectangle([xb, yb, xb + w, yb + 7], fill=c)
        xb += w
    d.rectangle([x0, yb, x0 + 160, yb + 7], outline=(70, 70, 70))
    mm = M.measure(x)
    d.text((x0 + 168, yb - 5), f"{label}  {m['length']:.2f}s  밝기 {mm['centroid']:.0f}Hz  앞무음 {mm['lead_ms']:.1f}ms",
           fill=(175, 175, 175), font=font)


def wave(path):
    from PIL import Image, ImageDraw
    cw, wh, sh = 520, 40, 58
    rowh = wh + sh + 24
    names = list(S.SOUNDS)
    img = Image.new('RGB', (230 + 2 * (cw + 16) + 10, 70 + rowh * len(names)), (16, 18, 22))
    d = ImageDraw.Draw(img)
    font = _font(12)
    d.text((10, 8), 'S5 N-00 원형 효과음: 왼쪽 = 예전에 빌려 쓰던 소리, 오른쪽 = 이번 전용 소리(첫 변주). 가로는 줄마다 긴 쪽에 맞춤, '
                    '스펙트로그램 0~11kHz, 막대 파랑 <120Hz / 초록 ~1kHz / 노랑 1~4kHz / 빨강 >4kHz', fill=(240, 220, 160), font=_font(14))
    d.text((230, 40), '예전 (빌린 소리)', fill=(200, 200, 200), font=font)
    d.text((230 + cw + 16, 40), '이번 (origin_*, 코드 합성)', fill=(200, 200, 200), font=font)
    for i, n in enumerate(names):
        y0 = 70 + i * rowh
        b, bp = borrowed_path(n)
        mine = os.path.join(V6, n + '.wav')
        ln = len(M.read_wav(mine)[0]) / R
        if bp:
            ln = max(ln, len(M.read_wav(bp)[0]) / R)
        span = 0.5 if ln <= 0.5 else (1.0 if ln <= 1.0 else 2.5)
        d.text((10, y0 + 22), n, fill=(230, 230, 230), font=font)
        d.text((10, y0 + 40), f'가로 {span:.1f}초', fill=(140, 140, 140), font=font)
        if bp:
            _draw(img, d, bp, 230, y0, cw, wh, sh, span, (120, 200, 230), font, b)
        else:
            d.text((240, y0 + 40), '(예전에는 소리가 없던 사건)', fill=(150, 150, 150), font=font)
        _draw(img, d, mine, 230 + cw + 16, y0, cw, wh, sh, span, (240, 120, 110), font, n)
    img.save(path)


def _theory(pattern, phase, cmd):
    """그림 쪽 시각(공격 시작에서 초): [(시각, 무엇)]. src/origin.py의 _run_* 그대로."""
    wm = O['windup_mult'][phase]
    out = []
    if pattern == 'thrust':
        n = 1 if cmd else O['thrust_count'][phase - 1]
        aim, lock, gap = O['thrust_aim'] * wm, O['thrust_lock'], O['thrust_gap'] * wm
        for k in range(n):
            t0 = 0.2 + k * gap
            out += [(t0 + aim - lock, f'겨눔 고정{k + 1}', 'warn'), (t0 + aim, f'발사{k + 1}', 'go')]
    elif pattern == 'volley':
        a = O['volley_align'] * wm
        tot = a + O['volley_out'] + O['volley_hold'] + O['volley_back']
        for w in range(1 if phase == 1 else 2):
            s = w * tot
            out += [(s, '정렬(예고)', 'warn'), (s + a, '펼침', 'go'), (s + a + O['volley_out'], '끝 닿음', 'hit'),
                    (s + a + O['volley_out'] + O['volley_hold'], '돌아옴', 'go'), (s + tot, '꽂힘', 'hit')]
    elif pattern == 'greatblade':
        warn = O['great_warn'] * wm
        fall = (1250 + 30) / O['great_speed']
        out += [(0.0, '예고 시작', 'warn'), (O['great_track'] * wm, '자리 고정', 'warn'), (warn, '떨어짐', 'go'),
                (warn + fall, '닿음', 'hit')]
    elif pattern == 'burst':
        out += [(0.0, '모으기 시작', 'warn'), (O['burst_warn'], '폭발', 'hit')]
    return out


def timeline(path):
    from PIL import Image, ImageDraw
    fight = _fight()
    if not fight:
        print('S5_fight.json이 없다: 먼저 python tools/s5_sound_count.py')
        return
    want = ('thrust', 'volley', 'greatblade', 'burst')
    found = []
    for r in fight['runs']:
        fr = r['frames']
        for i, (t, st, pat, ph) in enumerate(fr):
            if st == 'ATTACK' and pat in want and pat not in [f[0] for f in found]:
                cmd = i > 0 and fr[i - 1][1] == 'COMMAND'
                end = fr[i + 1][0] if i + 1 < len(fr) else t + 4
                found.append((pat, ph, cmd, t - 1 / 60, end, r))
    order = {p: k for k, p in enumerate(want)}
    found.sort(key=lambda f: order[f[0]])
    W, lx, sc = 1500, 230, None
    panels = []
    for pat, ph, cmd, t0, t1, r in found:
        plays = [(t - t0, f) for t, f in r['plays'] if t0 - 0.05 <= t <= t1 + 0.6
                 and (f.startswith('origin_') or f.startswith('warn_'))]
        names = []
        for _t, f in plays:
            b = re.sub(r'_v\d$', '', f)
            if b not in names:
                names.append(b)
        panels.append((pat, ph, cmd, t1 - t0, plays, names, r['seed']))
    span = max(p[3] for p in panels) + 0.9
    sc = (W - lx - 30) / span
    hgt = 60 + sum(120 + 26 * len(p[5]) for p in panels)
    img = Image.new('RGB', (W, hgt), (16, 18, 22))
    d = ImageDraw.Draw(img)
    font = _font(12)
    d.text((10, 8), 'S5 박자: 봇 대결(tools/s5_sound_count.py)에서 실제로 난 소리(막대 = 시작~파일 끝)와 그림 쪽 시각(세로줄: '
                    '노랑 예고 / 하양 발사 / 빨강 닿음). 0초 = 공격 시작', fill=(240, 220, 160), font=_font(14))
    y = 50
    title = {'thrust': '찌르기', 'volley': '칼날 회전(여섯 자루 펼침·돌아옴)', 'greatblade': '대검', 'burst': '오버로드 폭발'}
    for pat, ph, cmd, dur, plays, names, seed in panels:
        h = 90 + 26 * len(names)
        d.rectangle([lx, y + 26, W - 30, y + h], outline=(60, 60, 70))
        d.text((10, y + 4), f"{title[pat]}  ({ph}페이즈{' 지휘 중' if cmd else ''}, 시드 {seed}, 공격 {dur:.2f}초)",
               fill=(230, 230, 230), font=_font(13))
        for k in range(int(span * 10) + 1):
            x = lx + int(k * 0.1 * sc)
            d.line([(x, y + 26), (x, y + 30 if k % 5 else y + 36)], fill=(90, 90, 100))
            if k % 5 == 0:
                d.text((x + 2, y + 30), f'{k / 10:.1f}', fill=(120, 120, 130), font=font)
        d.rectangle([lx, y + 48, lx + int(dur * sc), y + 54], fill=(70, 70, 90))
        d.text((10, y + 44), '공격 상태', fill=(150, 150, 170), font=font)
        for t, what, kind in _theory(pat, ph, cmd):
            x = lx + int(t * sc)
            c = {'warn': (230, 200, 90), 'go': (235, 235, 235), 'hit': (235, 90, 80)}[kind]
            d.line([(x, y + 40), (x, y + h)], fill=c)
            d.text((x + 2, y + 56 + (hash(what) % 2) * 12), what, fill=c, font=font)
        for j, nm in enumerate(names):
            yy = y + 90 + 26 * j
            d.text((10, yy - 2), nm, fill=(240, 150, 140) if nm.startswith('origin_') else (180, 180, 120), font=font)
            for t, f in plays:
                if re.sub(r'_v\d$', '', f) != nm:
                    continue
                p = os.path.join(V6, f + '.wav')
                if not os.path.exists(p):
                    p = assets.sfx_path(f, 'v6')
                ln = len(M.read_wav(p)[0]) / R
                xa, xb = lx + int(t * sc), lx + int((t + ln) * sc)
                d.rectangle([xa, yy, max(xa + 2, xb), yy + 14], fill=(200, 90, 80) if nm.startswith('origin_') else (150, 150, 90))
                d.line([(xa, yy - 3), (xa, yy + 17)], fill=(255, 255, 255))
        y += h + 30
    img.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder', nargs='?', default=os.path.join(ROOT, 'shots', 'review'))
    a = ap.parse_args()
    os.makedirs(a.folder, exist_ok=True)
    table(os.path.join(a.folder, 'S5_sfx_table.md'))
    wave(os.path.join(a.folder, 'S5_sfx_wave.png'))
    timeline(os.path.join(a.folder, 'S5_timeline.png'))
    print('->', a.folder)


if __name__ == '__main__':
    main()
