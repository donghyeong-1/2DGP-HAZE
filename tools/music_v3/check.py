"""곡 악보 점검 (소리 없이): 노래 줄 길이가 마디에 맞는지, 센 박의 노래 음이 화음과 부딪치지 않는지.
실행: python tools/music_v3/check.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import songs  # noqa: E402
from score import chord  # noqa: E402

MELODIC = ('bell', 'ep', 'box', 'lead', 'glass', 'choir_hi')


def chord_at(s, beat):
    b = int(beat // s.bpb) % s.bars
    for off, ln, c in s.chords_in_bar(b):
        if off <= beat - b * s.bpb + 1e-6 < off + ln:
            return c
    return s.chords_in_bar(b)[-1][2]


def check(s):
    out = []
    for track, start, end in s.seqs:
        ln = end - start
        if abs(ln / s.bpb - round(ln / s.bpb)) > 1e-6:
            out.append(f'  길이: {track} {start / s.bpb:.0f}마디부터 {ln}박 (마디 단위가 아님)')
    clash = 0
    total = 0
    for track in MELODIC:
        for beat, beats, p, vel, kw in s.events.get(track, []):
            if p is None or abs(beat - round(beat)) > 1e-6 or beats < 0.75:
                continue
            total += 1
            c = chord_at(s, beat % s.total_beats)
            root, ivs, _ = chord(c)
            pcs = {(root + i) % 12 for i in ivs}
            if any((p - q) % 12 in (1, 11) for q in pcs) and p % 12 not in pcs:
                clash += 1
                out.append(f'  부딪침: {track} {beat / s.bpb:.2f}마디 음 {p} / 화음 {c}')
    return out, clash, total


if __name__ == '__main__':
    for name, fn in songs.SONGS.items():
        s = fn()
        out, clash, total = check(s)
        print(f'{name}: 센 박 노래 음 {total}개 중 반음 부딪침 {clash}개')
        for line in out:
            print(line)
