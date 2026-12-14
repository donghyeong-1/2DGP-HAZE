"""최종 보스 N-00 원형의 곡 《첫 번째》를 굽는다 (Z1, 2026-12-14). 사용자: "최종 보스전 효과음이랑 배경음악 너무 빈약함."

- 결과: assets/music_v3/origin_p1.ogg · origin_p2.ogg · origin_p3.ogg (페이즈마다 한 판, 길이가 표본 단위까지 같다)
        assets/music_v3/origin_end.ogg (쓰러진 뒤 한 번만: 마지막 일격의 여운 + 짧은 마무리)
  형식은 v3 묶음과 같다(Ogg Vorbis 44.1kHz 스테레오, make_music_v3.encode_ogg, 일련번호를 이름으로 고정).
- 악보·믹스: tools/music_origin/origin_song.py, 녹음 재료를 쓴 악기: kit.py, 재료(lumina-sfx, CC0 녹음): materials.py
- 재는 도구: tools/music_origin/measure.py (전·후 표와 스펙트로그램)
- make_music_v3.py의 다른 곡은 건드리지 않는다.

사용:
  python tools/make_music_origin.py              (네 파일 모두)
  python tools/make_music_origin.py --wav DIR    (확인용 wav도)
  python tools/make_music_origin.py --v1         (12/14 첫 판으로 되돌려 굽기: Z1-fix의 드럼 비키기·쇠 악기 없이)
  python tools/make_music_origin.py --stems DIR  (트랙별 wav, 믹스 확인용)
  python tools/make_music_origin.py --thicken ark boss   (3-4: v3의 아크·문지기/크래셔 곡에 녹음 재료 층을 덧입혀 다시 굽는다,
                                                         tools/music_origin/thicken.py. 예전 판은 make_music_v3.py --only ark boss)
  python tools/make_music_origin.py --preview OUT.wav   (굽지 않고, 구운 파일로 '한 판 듣기': 1페이즈 0~30초 -> 같은 자리에서
                                                         2페이즈 30~60초 -> 3페이즈 60~97.5초 -> 쓰러짐(끝 곡))
필요: numpy, scipy, soundfile, (재료가 없을 때만) Node 22.12+와 lumina-sfx 스킬
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'music_v3'))
sys.path.insert(0, os.path.join(HERE, 'music_origin'))
sys.path.insert(0, HERE)
import dsp  # noqa: E402
import materials  # noqa: E402
import origin_song  # noqa: E402
from make_music_v3 import encode_ogg, OUT_DIR  # noqa: E402

NAMES = ('origin_p1', 'origin_p2', 'origin_p3', 'origin_end')


def write(name, x, out_dir, wav_dir):
    data = encode_ogg(x, name)
    path = os.path.join(out_dir, name + '.ogg')
    with open(path, 'wb') as f:
        f.write(data)
    if wav_dir:
        import soundfile as sf
        os.makedirs(wav_dir, exist_ok=True)
        sf.write(os.path.join(wav_dir, name + '.wav'), x.T, dsp.SR, subtype='PCM_16')
    print(f'{name:11s} {x.shape[1] / dsp.SR:6.2f}초  {dsp.loudness(x):6.1f}LUFS  최대 {dsp.peak_db(x):5.1f}dBFS  {len(data) / 1e6:4.2f}MB', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--wav')
    ap.add_argument('--stems')
    ap.add_argument('--out', default=OUT_DIR)
    ap.add_argument('--preview')
    ap.add_argument('--thicken', nargs='+', choices=('ark', 'boss'))
    ap.add_argument('--v1', action='store_true', help='12/14 첫 판으로 굽는다 (Z1-fix 앞, 되돌리기용)')
    a = ap.parse_args()
    if a.thicken:
        import thicken
        materials.ensure_all()
        for name in a.thicken:
            _, x = thicken.thicken(name)
            write(name, x, a.out, a.wav)
        return
    if a.preview:
        preview(a.out, a.preview)
        return
    t0 = time.time()
    materials.ensure_all()
    song, phases = origin_song.render(a.v1)
    for ph, x in phases.items():
        write(f'origin_p{ph}', x, a.out, a.wav)
    if a.stems:
        import soundfile as sf
        os.makedirs(a.stems, exist_ok=True)
        for name, x in song.stems.items():
            sf.write(os.path.join(a.stems, name + '.wav'), x.T, dsp.SR, subtype='PCM_16')
    _, end = origin_song.render_end(a.v1)
    write('origin_end', end, a.out, a.wav)
    print(f'({time.time() - t0:.0f}초)')


def preview(out_dir, path, cuts=(30.0, 60.0)):
    """게임에서처럼 페이즈가 같은 자리에서 넘어가는 한 판을 wav 하나로 (귀로 확인용, 게임은 쓰지 않는다)."""
    import numpy as np
    import soundfile as sf
    x = {n: sf.read(os.path.join(out_dir, n + '.ogg'), always_2d=True)[0] for n in NAMES}
    a, b = (int(c * dsp.SR) for c in cuts)
    k = int(0.15 * dsp.SR)                                     # 게임의 MUSIC_LINK_FADE_MS(150ms)처럼 새 판이 짧게 커진다
    ramp = np.linspace(0, 1, k)[:, None]
    p2 = x['origin_p2'][a:b].copy()
    p2[:k] *= ramp
    p3 = x['origin_p3'][b:].copy()
    p3[:k] *= ramp
    y = np.concatenate([x['origin_p1'][:a], p2, p3, x['origin_end']])
    sf.write(path, y, dsp.SR, subtype='PCM_16')
    print('저장', path, f'{len(y) / dsp.SR:.1f}초 (1페이즈 0~{cuts[0]:.0f}초, 2페이즈 ~{cuts[1]:.0f}초, 3페이즈 ~97.5초, 끝 곡 24초)')


if __name__ == '__main__':
    main()
