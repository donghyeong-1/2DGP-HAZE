"""효과음 v5 (W-F, 2026-11-29). 사용자: "메이플스토리, 스컬, 하데스, 실크송의 효과음을 참고하여(비슷한 캐릭터가 존재하면
해당 캐릭터의 효과음, 그리고 몬스터들의 효과음)들을 먼저 확인하고 해당 효과음과 비슷하게 제작해서 다시 효과음들을 가지고 온다."

참고 게임의 소리 파일은 받거나 열지 않는다. 글 자료(개발자 인터뷰·사운드 디자인 글·위키의 기술 설명)로 '소리의 짜임'을
정리하고(docs/sfx_reference.md), 그 짜임을 따라 numpy·scipy 코드로만 새로 합성한다(외부 음원·AI 생성 없음, S4의 원칙 그대로).
결과는 새 묶음 assets/sfx_v5/ (config.SFX_SET = 'v5'로 쓴다. 기본은 v1 그대로: 사용자가 들어 보고 정한다).

- 설계는 tools/sfx_v5/ (weapons: 무기·차징·궁극기, creatures: 재질·몸·적·보상, flow: v4 설계를 물려받는 소리).
  합성 도구(dsp)와 몇몇 조각은 tools/sfx_v4의 것을 다시 쓴다. 표는 docs/opus/TASKS.md 'W-F'.
- 새로 설계한 소리는 이름·변주로 고정한 난수('v5', 이름, 변주). 물려받은 소리는 v4의 렌더를 그대로 불러 v4와 같은 파일.
- 공통 마무리(v4와 같은 틀): 길이 맞춤 -> 28Hz 아래 덜기 -> 합성 잔향 -> 끝 줄이기 -> 종류별 목표 크기 + 최대 -1.25dBFS.
  v5는 자주 나는 소리(변주가 있는 것)의 잔향을 0.6배로 줄인다(여러 번 들어도 지치지 않게: 참고 문법 4).

사용:
  python tools/make_sfx_v5.py                    (assets/sfx_v5 모두 굽기 + MANIFEST.json)
  python tools/make_sfx_v5.py --only punch_1 hit (그 이름만)
  python tools/make_sfx_v5.py --out <폴더>       (다른 폴더에 굽기)
필요: numpy, scipy (게임 실행에는 필요 없다)
"""
import argparse
import json
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_sfx_v4 as G4  # noqa: E402
from sfx_v4 import dsp as D  # noqa: E402
from sfx_v5 import kit  # noqa: E402
from sfx_v5 import SOUNDS  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'assets', 'sfx_v5')
CEILING_DB = G4.CEILING_DB
FREQUENT_WET = 0.6          # 변주가 있는(자주 나는) 소리의 잔향 배율


def file_names(name):
    k = SOUNDS[name]['variants']
    return [name] + [f'{name}_v{i}' for i in range(2, k + 1)]


def render(name, v):
    """소리 하나(변주 v)를 만들어 float 배열로 돌려준다."""
    spec = SOUNDS[name]
    if spec['origin'] == 'v4':
        return G4.render(name, v)                       # v4 설계 그대로 (같은 난수·같은 마무리)
    rng = D.make_rng('v5', name, v)
    kit.CTX['sec'] = spec['sec']
    try:
        x = np.asarray(spec['fn'](rng, v), dtype=float)
    finally:
        kit.CTX['sec'] = None
    n = D.n_of(spec['sec'])
    x = np.concatenate([x, np.zeros(max(0, n - len(x)))])[:n]
    x = D.highpass(x, 28)
    room = spec['room']
    if room != 'dry':
        wet = spec['wet'] if spec['wet'] is not None else kit.ROOMS[room]['wet']
        if spec['variants'] > 1:
            wet *= FREQUENT_WET
        x = D.reverb(x, kit.room_ir(room), wet)
    x = D.fade(x, 0.0003, min(0.04, spec['sec'] * 0.2))
    return D.master(x, spec['target'], CEILING_DB)


def write_wav(path, x):
    data = np.clip(np.round(x * 32767), -32767, 32767).astype('<i2').tobytes()
    with wave.open(path, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(D.RATE)
        f.writeframes(data)


def bake(names, out=OUT):
    """names의 소리(변주 모두)를 out 폴더에 wav로 쓴다. 쓴 파일 이름 목록을 돌려준다."""
    os.makedirs(out, exist_ok=True)
    written = []
    for name in names:
        for v, fname in enumerate(file_names(name)):
            write_wav(os.path.join(out, fname + '.wav'), render(name, v))
            written.append(fname)
    return written


def manifest():
    groups = {}
    sounds = {}
    for name, s in SOUNDS.items():
        sounds[name] = dict(group=s['group'], target=s['target'], length=s['sec'], variants=s['variants'], room=s['room'],
                            situation=s['note'], design=s['technique'], reference=s.get('ref', ''), origin=s['origin'],
                            files=file_names(name), synth='code')
        groups.setdefault(s['group'], []).append(name)
    return dict(about='효과음 v5: 참고 게임의 소리 문법을 따라 코드로 합성 (tools/make_sfx_v5.py, W-F 2026-11-29). '
                      'origin v4 = v4 설계 그대로', ceiling_db=CEILING_DB, rate=D.RATE, sounds=sounds, groups=groups)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args(argv)
    names = a.only or list(SOUNDS)
    bad = [n for n in names if n not in SOUNDS]
    if bad:
        raise SystemExit(f'모르는 이름: {bad}')
    written = bake(names, a.out)
    if not a.only:
        with open(os.path.join(a.out, 'MANIFEST.json'), 'w', encoding='utf-8') as f:
            json.dump(manifest(), f, ensure_ascii=False, indent=1)
    print(f'{len(names)}종, 파일 {len(written)}개 -> {a.out}')


if __name__ == '__main__':
    main()
