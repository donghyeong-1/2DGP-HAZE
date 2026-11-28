"""트랙별 크기 보고 (믹스 균형 잡기용, 소리 파일을 쓰지 않는다). 실행: python tools/music_v3/stems.py [곡 ...]
각 트랙의 LUFS 근사(소리가 나는 구간 기준)와 전체 대비 차이(LU)를 찍는다.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def report(name):
    import dsp
    import songs
    s = songs.SONGS[name]()
    s.render(stems=True)
    tot = sum(s.stems.values())
    lt = dsp.loudness(tot)
    lines = [f'== {name}: 합 {lt:.1f} LUFS (마스터 전)']
    for k, v in s.stems.items():
        lk = dsp.loudness(v)
        lines.append(f'  {k:9s} {lk:6.1f} LUFS ({lk - lt:+5.1f} LU)  RMS {dsp.rms_db(v):6.1f}')
    return '\n'.join(lines)


if __name__ == '__main__':
    import songs
    names = sys.argv[1:] or list(songs.SONGS)
    with ProcessPoolExecutor(max_workers=min(4, len(names))) as ex:
        for out in ex.map(report, names):
            print(out, flush=True)
