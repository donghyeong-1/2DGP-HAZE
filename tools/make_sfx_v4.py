"""효과음 v4 (S4, 2026-11-29). 사용자: "다운한 효과음들을 가지고 합성하는 등의 작업으로 효과음을 제작하지말고
너가 직접 그냥 해당 상황에 맞는 효과음을 바닥부터 제작해줘".

외부 음원 파일을 하나도 읽지 않고(녹음 자르기·겹치기·참고 분석 없음), AI 소리 생성도 쓰지 않고 numpy·scipy 코드로만
소리를 만든다. 결과는 새 묶음 assets/sfx_v4/ (config.SFX_SET = 'v4'). 예전 묶음은 그대로 두고 효과음 듣기의 V로 비교한다.

- 설계는 tools/sfx_v4/ (combat: 휘두르기·타격·총·사슬·재질, body: 움직임·적·게이지·보상, boss: 메뉴·보스·궁극기·환경).
  소리마다 어디서 나는지(코드)를 보고 앞소리/몸통/꼬리를 정했다. 표는 docs/opus/TASKS.md 'S4'.
- 소리마다 이름(과 변주 번호)으로 고정한 난수: 하나를 고쳐도 다른 소리가 바뀌지 않고, 다시 돌리면 같은 파일이 나온다.
- 공통 마무리: 길이 맞춤 -> 28Hz 아래 덜기 -> 합성 임펄스 응답 잔향(방 종류마다 하나) -> 끝 줄이기 ->
  종류별 목표 크기(가장 큰 50ms RMS, v3와 같은 표) + 최대 -1.25dBFS 아래(부드러운 리미터) -> 16비트 정수.
- 자주 나는 소리(config.SFX_VARIANTS)는 변주 셋, 발소리는 여섯: 음 높이·잡음·겹 시각이 다르다.

사용:
  python tools/make_sfx_v4.py                    (assets/sfx_v4 모두 굽기 + MANIFEST.json)
  python tools/make_sfx_v4.py --only step hit    (그 이름만)
  python tools/make_sfx_v4.py --out <폴더>       (다른 폴더에 굽기)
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
from sfx_v4 import dsp as D  # noqa: E402
from sfx_v4 import kit  # noqa: E402
from sfx_v4 import SOUNDS  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'assets', 'sfx_v4')
CEILING_DB = -1.25


def file_names(name):
    k = SOUNDS[name]['variants']
    return [name] + [f'{name}_v{i}' for i in range(2, k + 1)]


def render(name, v):
    """소리 하나(변주 v)를 만들어 float 배열로 돌려준다."""
    spec = SOUNDS[name]
    rng = D.make_rng('v4', name, v)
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
                            situation=s['note'], design=s['technique'], files=file_names(name), synth='code')
        groups.setdefault(s['group'], []).append(name)
    return dict(about='효과음 v4: 외부 음원·AI 생성 없이 코드 합성 (tools/make_sfx_v4.py, S4 2026-11-29)',
                ceiling_db=CEILING_DB, rate=D.RATE, sounds=sounds, groups=groups)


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
