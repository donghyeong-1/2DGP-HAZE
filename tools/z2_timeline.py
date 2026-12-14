"""Z2 (2026-12-14) N-00 싸움의 사건 표: 소리가 불린 시각과 그림 사건의 시각을 같이 적는다.

사용자(12/14): "효과음, 그리고 배경음악 작업 진행하자. 최종 보스전 효과음이랑 배경음악 너무 빈약함."
창 없이 tools/s5_sound_count.fight(무적 주인공 + 회피 봇, 1~3페이즈 끝까지)를 돌리면서 그림을 내는 함수들(n2_fx·origin_fx·검 출발·
보스 피격·주인공 피격)을 감싸 (게임 시각, 사건 이름)을 적는다. 소리는 assets.play_sound 길 그대로(소리 수 제한 포함)라
'불렸지만 걸러진 소리'도 따로 센다.

표의 칸 (사건마다):
- 소리: 같은 프레임(±0.1초 안) 가장 가까운 N-00 소리와 그 차이(ms, +면 소리가 늦다).
- 없음: 그 사건 가운데 0.1초 안에 N-00 소리가 하나도 없던 비율.
- 같은 소리를 쓰는 다른 사건.

  python tools/z2_timeline.py --seed 0 1 --out shots/review/Z2_timeline_before.json --md shots/review/Z2_events_before.md
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, HERE)

import s5_sound_count as SC  # noqa: E402

BUSY = {'hit_boss_crystal': 'N-00 피격', 'z2_hurt': 'N-00 피격', 'warn_low': 'ATTACK', 'warn_high': 'ATTACK'}
N00 = ('origin_', 'n1_', 'n2_', 'z2_', 'hit_boss_crystal', 'warn_low', 'warn_high')
# 감쌀 그림 함수: (모듈, 이름, 사건 이름 또는 함수(인자) -> 사건 이름)
HOOKS = [
    ('n2_fx', 'fold', '검 돌아감 시작(빛줄기로 접힘)'),
    ('n2_fx', 'reform', '검 제자리에서 맺힘'),
    ('n2_fx', 'stuck', '검 바닥에 짧게 꽂힘(금·새는 빛)'),
    ('n2_fx', 'pull', '꽂힌 검 뽑힘(파편)'),
    ('n2_fx', 'thorns', '검 비 꽂힘(가시 다발)'),
    ('n2_fx', 'rise_dust', '기둥·조각 먼지 기둥'),
    ('n2_fx', 'cast', '기술 시전(발밑 기운)'),
    ('n2_fx', 'scar', '바닥 자국(그을음·잔불)'),
    ('n2_fx', 'hero_cut', '주인공이 N-00에게 맞음'),
    ('n2_fx', 'room_hit', '방의 반응(천장 먼지·빛 깜빡임·킥)'),
    ('n2_fx', 'burst', '오버로드 폭발 그림'),
    ('n2_fx', 'ult_cutin', '눈 띠'),
    ('n2_fx', 'shift_begin', '페이즈 전환 정적'),
    ('n2_fx', 'shift_burst', '페이즈 전환 터짐'),
    ('origin_fx', 'impact', lambda a, k: f"바닥 금·먼지({a[2] if len(a) > 2 else k.get('weight', 'mid')})"),
    ('origin_fx', 'qi_slam', '검기 내려찍기'),
    ('origin_fx', 'ult_start', '궁극기 멈춤·어둠'),
    ('origin_fx', 'line_flash', '찌르기 빛줄'),
    ('origin_fx', 'great_pillar', '대검 빛기둥'),
]


def install(events, clock):
    import importlib
    undo = []
    for mod, name, label in HOOKS:
        m = importlib.import_module(mod)
        fn = getattr(m, name)

        def wrap(*a, _fn=fn, _label=label, **k):
            ev = _label(a, k) if callable(_label) else _label
            events.append((round(clock(), 4), ev))
            return _fn(*a, **k)
        setattr(m, name, wrap)
        undo.append((m, name, fn))
    import origin
    launch, take, block = origin.Blade._launch, origin.Origin.take_damage, origin.Origin._blocks

    def _launch(self, px, py):
        tag = (self.hurt or {}).get('tag') or self.o.pattern or '?'
        events.append((round(clock(), 4), f'검 출발 터짐({tag})'))
        return launch(self, px, py)

    def _take(self, damage, from_x=None, knock=1.0):
        before = (self.hp, self.alive)
        blocked = self._blocks(from_x) if self.alive and self.intro_left <= 0 and not self.hidden else None
        r = take(self, damage, from_x, knock)
        if blocked:
            events.append((round(clock(), 4), 'N-00 막음'))
        elif before[1] and self.hp < before[0]:
            events.append((round(clock(), 4), 'N-00 피격' + (' (무릎)' if self.state == 'KNEEL' else '')))
        return r
    origin.Blade._launch, origin.Origin.take_damage = _launch, _take
    undo += [(origin.Blade, '_launch', launch), (origin.Origin, 'take_damage', take)]
    return undo


def run(seed, weapon='pipe'):
    import assets
    events = []
    real_fight_clock = [None]

    def clock():
        return assets.sfx_clock()
    undo = install(events, clock)
    try:
        r = SC.fight(seed, weapon)
    finally:
        for m, name, fn in undo:
            setattr(m, name, fn)
    r['events'] = events
    del real_fight_clock
    return r


def base(f):
    return re.sub(r'_v\d$', '', f)


def table(runs, near=0.1):
    """사건 -> 줄. 소리 -> 함께 난 사건들."""
    rows, by_sound = {}, {}
    for r in runs:
        plays = [(t, base(f)) for t, f in r['plays'] if base(f).startswith(N00)]
        frames = [(t, f'상태 {st}' + (f' {pat}' if pat else '') + f' P{ph}') for t, st, pat, ph in r['frames']]
        evs = r['events'] + frames
        for t, ev in evs:
            row = rows.setdefault(ev, dict(n=0, silent=0, sounds={}, lag=[]))
            row['n'] += 1
            # 주인공이 N-00을 때리는 소리(hit_boss_crystal)와 예고(warn_*)는 그 사건 줄에만 센다 (자주 나서 다른 사건에 섞인다)
            own = [(pt, n) for pt, n in plays if n not in BUSY or BUSY[n] in ev]
            close = [(abs(pt - t), pt - t, n) for pt, n in own if abs(pt - t) <= near]
            if not close:
                row['silent'] += 1
                continue
            close.sort()
            for _d, lag, n in close[:3]:
                row['sounds'][n] = row['sounds'].get(n, 0) + 1
            row['lag'].append(close[0][1])
            for _d, _lag, n in close[:1]:
                by_sound.setdefault(n, set()).add(ev)
        for t, n in plays:
            by_sound.setdefault(n, set())
    return rows, {k: sorted(v) for k, v in by_sound.items()}


def counts(runs):
    c, sk = {}, {}
    for r in runs:
        for _t, f in r['plays']:
            c[base(f)] = c.get(base(f), 0) + 1
        for n, k in r['skips'].items():
            sk[n] = sk.get(n, 0) + k
    return c, sk


def write_md(runs, path, title):
    rows, by_sound = table(runs)
    c, sk = counts(runs)
    lines = [f'# {title}', '',
             f"시드 {[r['seed'] for r in runs]}, 결과 {[r['result'] for r in runs]}, 시간 {[r['time'] for r in runs]}초, "
             f"페이즈 시작 {[r['phase_t'] for r in runs]}", '',
             '## 그림 사건 -> 같은 프레임(0.1초 안)의 N-00 소리', '',
             '| 사건 | 횟수 | 소리 없음 | 함께 난 소리(횟수) | 소리 - 그림(ms, 가운데값) |', '|---|---|---|---|---|']
    for ev in sorted(rows, key=lambda e: (e.startswith('상태'), -rows[e]['n'])):
        r = rows[ev]
        lag = sorted(r['lag'])
        med = f"{lag[len(lag) // 2] * 1000:+.0f}" if lag else '-'
        snd = ', '.join(f'{n}({k})' for n, k in sorted(r['sounds'].items(), key=lambda x: -x[1])) or '**없음**'
        lines.append(f"| {ev} | {r['n']} | {r['silent']} | {snd} | {med} |")
    lines += ['', '## 소리 -> 몇 번 났나, 걸러진 수, 같은 소리를 쓰는 사건', '', '| 소리 | 난 횟수 | 걸러짐 | 함께 난 그림 사건 |',
              '|---|---|---|---|']
    for n in sorted(by_sound, key=lambda n: -c.get(n, 0)):
        lines.append(f"| {n} | {c.get(n, 0)} | {sk.get(n, 0)} | {'; '.join(by_sound[n]) or '-'} |")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, nargs='*', default=[0, 1])
    ap.add_argument('--weapon', default='pipe')
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review', 'Z2_timeline.json'))
    ap.add_argument('--md', default=os.path.join(ROOT, 'shots', 'review', 'Z2_events.md'))
    ap.add_argument('--title', default='Z2 N-00 싸움 사건 표')
    a = ap.parse_args()
    runs = []
    for s in a.seed:
        r = run(s, a.weapon)
        r['summary'] = SC.summary(r)
        runs.append(r)
        sm = r['summary']
        print(f"시드 {s}: {r['result']} {r['time']}초, 페이즈 {r['phase_t']}, N-00 소리 {sum(sm['origin'].values())}번, "
              f"그림 사건 {len(r['events'])}개, 전체 최대 {sm['all_overlap'][0]}겹", flush=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as fh:
        json.dump(dict(runs=runs), fh, ensure_ascii=False)
    write_md(runs, a.md, a.title)
    print('->', a.out, a.md)


if __name__ == '__main__':
    main()
