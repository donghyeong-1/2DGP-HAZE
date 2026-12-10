"""N2 (2026-12-11) N-00 원형의 검 세 번째 손질에서 새로 생긴 큰 순간의 효과음 (코드 합성, 외부 음원·AI 생성 없음, ElevenLabs 쓰지 않음).

N1(tools/make_sfx_n1.py)처럼 S5(tools/make_sfx_s5.py)의 재료와 마무리를 그대로 써서 N-00 소리와 한 벌로 들리게 한다.
새 이름 n2_*만 만든다 (S5·N1 파일·항목은 건드리지 않는다).

  n2_cutin        궁극기 멈춤 안의 눈 띠 (한 싸움에서 처음 한 번): 띠가 열리는 낮은 바람 + 눈이 번쩍이는 높은 결정 '칭' + 심장 같은 '둥'
  n2_cutin_short  두 번째부터의 짧은 눈 띠: 결정 '칭' 한 번과 작은 '둥'
  n2_phase        페이즈 전환의 정적: 방의 소리가 빨려 들며 꺼지는 낮은 숨 + 멀리서 울리는 결정 (터짐 앞의 빈 박자)
  n2_burst        오버로드 폭발: 찢어지는 '콰' + 불덩이가 겹으로 밀려 나가는 굉음 + 남는 불이 타는 꼬리

  python tools/make_sfx_n2.py              (assets/sfx_v6/n2_*.wav + assets/sfx_v6/MANIFEST.json 항목)
  python tools/make_sfx_n2.py --out <폴더>  (다른 폴더에만, MANIFEST 그대로)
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
SRC = 'code:tools/make_sfx_n2.py'
S5_SOUNDS = dict(S.SOUNDS)
S.SOUNDS.clear()                   # 아래 @S.sound는 N2 이름만 등록한다 (굽고 나면 되돌린다)


@S.sound('n2_cutin', 'boss', -13.0, 1.0, room='hall', wet=0.25,
         event='N-00 궁극기 멈춤 안의 눈 띠 (처음 한 번, 온전히)')
def cutin(rng, v):
    """띠가 열리는 낮은 바람(짧게 부푼다) -> 눈이 번쩍이는 높은 결정 '칭'(조금 어긋난 쌍둥이) + 칼날 '싱' + 심장 같은 낮은 '둥'."""
    sec = 1.0
    wind = air(rng, 0.3, 200, 1800, 0.5, 1.0, 0.4)
    return low_shelf(mix(sec,
                         (pad(wind, sec), 0.0, 0.45),
                         (glass(rng, sec, 2.0, 0.35, 1.2, beat=0.02), 0.14, 0.7),
                         (shing(rng, sec, 0.3, 0.9, 0.12), 0.14, 0.4),
                         (sub(sec, 70, 40, 0.14, 2.2), 0.16, 0.6),
                         (sub(sec, 64, 38, 0.1, 2.2), 0.44, 0.35)), 110, -3.0)


@S.sound('n2_cutin_short', 'boss', -15.0, 0.6, room='hall', wet=0.2,
         event='N-00 궁극기 멈춤 안의 눈 띠 (두 번째부터, 짧게)')
def cutin_short(rng, v):
    """결정 '칭' 한 번 + 작은 '둥' (처음 것보다 짧고 작다)."""
    sec = 0.6
    return low_shelf(mix(sec,
                         (tick(rng, sec, 4200), 0.0, 0.3),
                         (glass(rng, sec, 2.0, 0.25, 1.1, beat=0.02), 0.0, 0.7),
                         (sub(sec, 70, 42, 0.1, 2.2), 0.02, 0.45)), 110, -3.0)


@S.sound('n2_phase', 'boss', -14.0, 1.2, room='hall', wet=0.3,
         event='N-00 페이즈 전환: 방이 어두워지는 정적 (터짐 앞)')
def phase(rng, v):
    """방의 소리가 빨려 드는 낮은 숨(높은 데서 낮은 데로 쓸리며 작아진다) + 바닥 아래 울림 + 멀리서 한 번 우는 결정."""
    sec = 1.2
    n = D.n_of(sec)
    t = D.tvec(n)
    breath = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 2200, 160, 'log'), 2.0) * np.exp(-t / 0.45)
    return low_shelf(mix(sec,
                         (nz(breath), 0.0, 0.7),
                         (sub(sec, 60, 34, 0.5, 1.4) * swell(sec, 0.02, 1.0), 0.0, 0.55),
                         (glass(rng, sec, 0.5, 0.6, 0.5), 0.35, 0.3)), 110, -4.0)


@S.sound('n2_burst', 'impact', -9.0, 1.6, room='hall', wet=0.22,
         event='N-00 오버로드 폭발: 불덩이가 겹으로 밀려 나간다')
def burst(rng, v):
    """찢어지는 '콰'(팍 + 몸통 + 쿵) -> 겹으로 밀려 나가는 굉음(우르릉 둘, 조금씩 늦게) -> 남는 불이 타닥이는 꼬리 + 결정 부스러기."""
    sec = 1.6
    fire = K4.debris(rng, sec, 60, 900, 5000, 0.2, 1.5, 0.004)
    return low_shelf(mix(sec,
                         (crack(rng, sec, 900, 9000, 0.004, 1500, 0.5), 0.0, 0.9),
                         (body(rng, sec, 120, 0.08, 900), 0.0, 0.9),
                         (sub(sec, 90, 32, 0.35, 1.6), 0.0, 0.9),
                         (rumble(rng, sec, 70, 600, 0.7), 0.04, 0.7),
                         (rumble(rng, sec, 110, 900, 0.5), 0.14, 0.45),
                         (crunch(rng, sec, 0.2, 1400, 3800, 0.4), 0.02, 0.5),
                         (fire, 0.1, 0.35),
                         (shards(rng, sec, 12, 0.1, 1.0, 2500, 7000), 0.05, 0.3)), 110, -3.0)


N2_SOUNDS = dict(S.SOUNDS)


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
            for name in N2_SOUNDS:
                e = S.manifest_entry(name)
                e.update(origin='n2_synth', sources=[SRC + '#' + name])
                doc['sounds'][name] = e
            doc['n2_names'] = list(N2_SOUNDS)
            if 'N2(' not in doc['about']:
                doc['about'] += ' N2(2026-12-11, tools/make_sfx_n2.py): N-00 눈 띠·페이즈 정적·오버로드 폭발 n2_* (코드 합성, S5 재료).'
            with open(path, 'w', encoding='utf-8', newline='\n') as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=1)
                fh.write('\n')
    finally:
        S.SOUNDS.clear()
        S.SOUNDS.update(S5_SOUNDS)
    print(f'N2 {len(N2_SOUNDS)}종, 파일 {len(done)}개 -> {a.out}')


if __name__ == '__main__':
    main()
