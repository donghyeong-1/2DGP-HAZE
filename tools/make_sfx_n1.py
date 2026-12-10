"""N1 (2026-12-11) N-00 새 연출의 효과음 (코드 합성, 외부 음원·AI 생성 없음, ElevenLabs 쓰지 않음).

S5(tools/make_sfx_s5.py)의 재료(결정 울림 glass·칼날 shing·쿵 sub·깨짐 crunch·바람 air ...)와 마무리(render: 잔향·크기·앞 무음)를
그대로 써서 한 벌로 들리게 한다. 새 이름 n1_*만 만든다 (S5 파일·항목은 건드리지 않는다).

  n1_ult_start   대검 궁극기 시작(화면이 멈추고 어두워짐): 낮은 '둥' + 거꾸로 빨려 드는 결정 울림 + 길게 우는 낮은 칼날
  n1_burst_suck  오버로드 모음(1.7초): 방의 공기가 빨려 드는 바람이 점점 높아지고 결정 떨림이 빨라진다
  n1_qi_charge   검기 날리기 모음(0.85초): 검 여섯이 떨며 달아오르는 높아지는 칼날 울림
  n1_qi_slash    검기 날리기 내리찍음: 무거운 휘두름 + 바닥 '쾅' + 검기가 달려 나가는 찢는 바람
  n1_great_crack 대검이 꽂힌 뒤 바닥이 갈라지는 소리 (우르릉 + 금 가는 딱딱 + 부스러기)

  python tools/make_sfx_n1.py              (assets/sfx_v6/n1_*.wav + assets/sfx_v6/MANIFEST.json 항목)
  python tools/make_sfx_n1.py --out <폴더>  (다른 폴더에만, MANIFEST 그대로)
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_sfx_s5 as S  # noqa: E402

D, K4 = S.D, S.K4
glass, shing, crack, sub, thud, crunch, shards, air = S.glass, S.shing, S.crack, S.sub, S.thud, S.crunch, S.shards, S.air
whistle, scrape, swell, low_shelf, body, rumble, tick, mix, pad, nz = (S.whistle, S.scrape, S.swell, S.low_shelf, S.body, S.rumble,
                                                                     S.tick, S.mix, S.pad, S.nz)
np = S.np
SRC = 'code:tools/make_sfx_n1.py'
S5_SOUNDS = dict(S.SOUNDS)
S.SOUNDS.clear()                   # 아래 @S.sound는 N1 이름만 등록한다 (굽고 나면 되돌린다)


@S.sound('n1_ult_start', 'big', -9.0, 1.3, room='hall', wet=0.28,
         event='N-00 대검 궁극기 시작: 화면이 멈추고 어두워짐')
def ult_start(rng, v):
    """낮은 '둥'(빨리 내려가는 사인 + 어두운 잡음) + 결정 울림이 거꾸로 빨려 드는 꼬리(부푼 뒤 끊김) + 길게 우는 낮은 칼날 '싱'."""
    sec = 1.3
    rev = glass(rng, 0.7, 0.5, 0.6, 0.8)[::-1] * swell(0.7, 0.05, 2.2)
    return low_shelf(mix(sec,
                         (tick(rng, sec), 0.0, 0.4),
                         (sub(sec, 90, 38, 0.18, 2.0), 0.0, 0.85),
                         (thud(rng, sec, 380, 0.08, 'brown'), 0.0, 0.5),
                         (pad(rev, sec), 0.0, 0.45),
                         (shing(rng, sec, 0.36, 0.6, 0.15), 0.05, 0.35),
                         (glass(rng, sec, 0.5, 0.8, 0.7), 0.7, 0.3)), 110, -4.0)


@S.sound('n1_burst_suck', 'boss', -12.0, 1.7, room='hall', wet=0.2,
         event='N-00 오버로드 모음: 방의 빛·공기가 빨려 든다')
def burst_suck(rng, v):
    """바람 띠가 낮은 데서 높은 데로 쓸리며 커진다(빨려 듦) + 결정 떨림(맥놀이가 빨라진다) + 끝 직전 높은 칼날 울림."""
    sec = 1.7
    n = D.n_of(sec)
    t = D.tvec(n)
    wind = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 180, 2600, 'log'), 2.2) * swell(sec, 0.08, 2.0)
    trem = (0.6 + 0.4 * np.sin(2 * np.pi * (4 + 18 * (t / sec) ** 2) * t))
    shimmer = glass(rng, sec, 0.8, 1.6, 0.8, beat=0.03) * trem * swell(sec, 0.1, 1.4)
    return low_shelf(mix(sec,
                         (tick(rng, sec), 0.0, 0.3),
                         (nz(wind), 0.0, 0.8),
                         (nz(shimmer), 0.0, 0.45),
                         (whistle(0.5, 1400, 2900) * swell(0.5, 0.1, 1.5), 1.15, 0.3),
                         (sub(sec, 70, 45, 1.2, 1.2) * swell(sec, 0.05, 2.5), 0.0, 0.35)), 110, -3.0)


@S.sound('n1_qi_charge', 'boss', -14.0, 0.85, room='room',
         event='N-00 검기 날리기 모음: 검 여섯이 떨며 달아오른다')
def qi_charge(rng, v):
    """높아지는 칼날 울림(휘파람 둘) + 떨리는 결정 + 칼날끼리 스치는 작은 '찰'."""
    sec = 0.85
    n = D.n_of(sec)
    t = D.tvec(n)
    hum = whistle(sec, 900, 2200, wob=0.03) * swell(sec, 0.08, 1.6) * (0.7 + 0.3 * np.sin(2 * np.pi * 26 * t))
    return mix(sec,
               (tick(rng, sec, 3600), 0.0, 0.35),
               (nz(hum), 0.0, 0.6),
               (scrape(rng, sec, 2000, 6000, 160, 5.0) * swell(sec, 0.05, 2.0), 0.0, 0.35),
               (shards(rng, sec, 9, 0.1, 0.65, 3000, 7500), 0.0, 0.3))


@S.sound('n1_qi_slash', 'impact', -9.5, 0.9, room='room',
         event='N-00 검기 날리기: 바닥을 내리찍어 검기가 달려 나간다')
def qi_slash(rng, v):
    """무거운 휘두름 바람(짧게) -> 바닥 '쾅'(팍 + 몸통 + 쿵) -> 검기가 찢으며 달려 나가는 바람(멀어진다) + 칼날 '싱'."""
    sec = 0.9
    hit = 0.07
    run = air(rng, 0.8, 600, 3800, 0.25, 1.4, 0.05, 900, 'pink', 0.25, 140)
    return low_shelf(mix(sec,
                         (air(rng, 0.14, 300, 2400, 0.6, 1.2, 0.5), 0.0, 0.5),
                         (crack(rng, sec, 1200, 8000, 0.003, 1800, 0.4), hit, 0.9),
                         (body(rng, sec, 150, 0.05, 1100), hit, 0.85),
                         (sub(sec, 110, 42, 0.09, 2.0), hit, 0.7),
                         (crunch(rng, sec, 0.06, 2200, 4200, 0.5), hit, 0.45),
                         (pad(run, sec), hit + 0.02, 0.6),
                         (shing(rng, sec, 0.55, 0.3, 0.3), hit, 0.35)), 110, -4.0)


@S.sound('n1_great_crack', 'material', -12.0, 1.2, room='hall', wet=0.22,
         event='대검이 꽂힌 바닥이 갈라짐(남음)')
def great_crack(rng, v):
    """금 가는 촘촘한 딱딱(점점 성겨진다) + 낮은 우르릉 + 돌·결정 부스러기가 떨어짐."""
    sec = 1.2
    return low_shelf(mix(sec,
                         (tick(rng, sec, 2200), 0.0, 0.3),
                         (crunch(rng, sec, 0.35, 900, 3000, 0.3), 0.0, 0.7),
                         (rumble(rng, sec, 90, 700, 0.5), 0.0, 0.6),
                         (K4.debris(rng, sec, 30, 600, 4000, 0.1, 1.0, 0.006), 0.05, 0.4),
                         (shards(rng, sec, 10, 0.1, 0.8, 2500, 6500), 0.0, 0.25)), 110, -4.0)


N1_SOUNDS = dict(S.SOUNDS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=S.OUT)
    a = ap.parse_args()
    try:
        done = S.bake(None, a.out, write_manifest=False)
        if a.out == S.OUT:
            path = os.path.join(S.OUT, 'MANIFEST.json')
            with open(path, encoding='utf-8') as fh:
                doc = json.load(fh)
            for name in N1_SOUNDS:
                e = S.manifest_entry(name)
                e.update(origin='n1_synth', sources=[SRC + '#' + name])
                doc['sounds'][name] = e
            doc['n1_names'] = list(N1_SOUNDS)
            if 'N1(' not in doc['about']:
                doc['about'] += ' N1(2026-12-11, tools/make_sfx_n1.py): N-00 궁극기·검기 날리기 연출 n1_* (코드 합성, S5 재료).'
            with open(path, 'w', encoding='utf-8', newline='\n') as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=1)
                fh.write('\n')
    finally:
        S.SOUNDS.clear()
        S.SOUNDS.update(S5_SOUNDS)
    print(f'N1 {len(N1_SOUNDS)}종, 파일 {len(done)}개 -> {a.out}')


if __name__ == '__main__':
    main()
