"""배경음악 v3 비교판 (S5). 곡마다 전체 파형 + 스펙트로그램 + 구간 표시 + 반복 이음새 확대, 크기 표.

- 그림: shots/review/S5_<곡>.png, 표: shots/review/S5_loudness.md
- 새 곡(assets/music_v3)은 Ogg를 풀어서 잰다(게임이 실제로 트는 소리).
- 크기 표의 예전 곡(assets/music) 줄은 크기 숫자(LUFS 근사·RMS·최대값)만 잰다. 이 도구는 생성기와 따로이고
  생성기(tools/make_music_v3.py, tools/music_v3/)는 어떤 오디오 파일도 읽지 않는다.
실행: python tools/music_v3_review.py [--only title ...]
필요: numpy, soundfile, Pillow
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'music_v3'))
import dsp  # noqa: E402
import songs  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'shots', 'review')
FONT = os.path.join(ROOT, 'assets', 'fonts', 'Galmuri11.ttf')
W = 1600
BG, FG, DIM, ACC, SEC = (14, 16, 22), (220, 225, 235), (110, 118, 135), (120, 230, 220), (240, 180, 90)


def decode(path):
    import soundfile as sf
    x, sr = sf.read(path, always_2d=True, dtype='float64')
    return x.T, sr


def colormap(v):
    """0~1 -> 어두운 남색 -> 청록 -> 노랑."""
    stops = np.array([[10, 12, 30], [30, 40, 110], [40, 150, 170], [150, 230, 140], [255, 240, 120]], float)
    v = np.clip(v, 0, 1) * (len(stops) - 1)
    i = np.minimum(v.astype(int), len(stops) - 2)
    f = (v - i)[..., None]
    return (stops[i] * (1 - f) + stops[i + 1] * f).astype(np.uint8)


def spectrogram(mono, sr, width, height):
    n = 2048
    hop = max(1, (len(mono) - n) // width)
    win = np.hanning(n)
    frames = np.lib.stride_tricks.sliding_window_view(mono, n)[::hop][:width] * win
    mag = np.abs(np.fft.rfft(frames, axis=1))
    freqs = np.fft.rfftfreq(n, 1 / sr)
    # 로그 주파수 축 30Hz ~ 16kHz
    edges = np.geomspace(30, 16000, height + 1)
    rows = []
    for k in range(height):
        sel = (freqs >= edges[k]) & (freqs < edges[k + 1])
        rows.append(mag[:, sel].mean(axis=1) if sel.any() else mag[:, np.argmin(np.abs(freqs - edges[k]))])
    S = 20 * np.log10(np.array(rows) + 1e-9)
    S = (S - (S.max() - 80)) / 80
    return colormap(S[::-1])


def board(name, x, sr, song, out_path):
    font = ImageFont.truetype(FONT, 11)
    big = ImageFont.truetype(FONT, 22)
    H = 820
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    dur = x.shape[1] / sr
    d.text((20, 14), f'S5 배경음악 v3 · {name}', font=big, fill=FG)
    d.text((20, 44), f'{song.bpm:.0f} BPM · {song.bars}마디 · {dur:.1f}초 · {dsp.loudness(x):.1f} LUFS(근사) · '
                     f'RMS {dsp.rms_db(x):.1f}dB · 최대 {dsp.peak_db(x):.2f}dBFS', font=font, fill=DIM)
    doc = (songs.SONGS[name].__doc__ or '').strip().splitlines()[0]
    d.text((20, 60), doc, font=font, fill=DIM)
    # 파형
    top, h = 90, 150
    mono = x.mean(axis=0)
    cols = np.array_split(mono, W - 40)
    for i, c in enumerate(cols):
        lo, hi = float(c.min()), float(c.max())
        d.line([(20 + i, top + h / 2 - hi * h / 2), (20 + i, top + h / 2 - lo * h / 2)], fill=ACC)
    lim = dsp.db(-1.0)
    for yv in (lim, -lim):
        yy = top + h / 2 - yv * h / 2
        d.line([(20, yy), (W - 20, yy)], fill=(120, 60, 60))
    # 스펙트로그램
    st, sh = top + h + 20, 300
    spec = spectrogram(mono, sr, W - 40, sh)
    im.paste(Image.fromarray(spec), (20, st))
    for f in (100, 1000, 10000):
        yy = st + sh - int(np.log(f / 30) / np.log(16000 / 30) * sh)
        d.text((24, yy - 12), f'{f}Hz' if f < 1000 else f'{f // 1000}kHz', font=font, fill=FG)
    # 구간 표시
    bar_s = song.bpb * 60 / song.bpm
    for label, b0, nb in song.sections:
        x0 = 20 + b0 * bar_s / dur * (W - 40)
        d.line([(x0, top - 6), (x0, st + sh)], fill=SEC)
        d.text((x0 + 4, top - 8), f'{label} ({b0}~{b0 + nb - 1})', font=font, fill=SEC)
    # 이음새 확대: 끝 50ms | 처음 50ms
    zt, zh = st + sh + 40, 180
    d.text((20, zt - 22), '반복 이음새 확대: 곡 끝 50ms | 곡 처음 50ms (가운데 줄이 이음새). 왼쪽 채널', font=font, fill=FG)
    n = int(0.05 * sr)
    seam = np.concatenate([x[0, -n:], x[0, :n]])
    m = max(1e-6, float(np.max(np.abs(seam))))
    pts = [(20 + i * (W - 40) / len(seam), zt + zh / 2 - seam[i] / m * zh * 0.45) for i in range(len(seam))]
    d.line(pts, fill=ACC)
    d.line([(W / 2, zt), (W / 2, zt + zh)], fill=SEC)
    jump = float(np.max(np.abs(x[:, 0] - x[:, -1])))
    typ = float(np.percentile(np.abs(np.diff(x, axis=1)), 99.9))
    d.text((20, zt + zh + 8), f'이음새의 한 표본 차이 {jump:.4f} (곡 안의 표본 차이 99.9% 지점 {typ:.4f}). '
                              f'끝 50ms RMS {dsp.rms_db(x[:, -n:]):.1f}dB / 처음 50ms RMS {dsp.rms_db(x[:, :n]):.1f}dB',
           font=font, fill=FG)
    im.save(out_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    names = a.only or list(songs.SONGS)
    rows = []
    for name in names:
        x, sr = decode(os.path.join(ROOT, 'assets', 'music_v3', name + '.ogg'))
        board(name, x, sr, songs.SONGS[name](), os.path.join(OUT, f'S5_{name}.png'))
        old = None
        for ext in ('.ogg', '.mp3', '.wav'):
            p = os.path.join(ROOT, 'assets', 'music', name + ext)
            if os.path.exists(p):
                old = decode(p)[0]
                break
        rows.append((name, x, old))
        print('판', name)
    lines = ['# S5 배경음악 크기 표 (새 v3 곡과 예전 v2 곡)', '',
             'LUFS는 BS.1770 비슷한 K 가중 통합 크기(근사). v3는 Ogg를 푼 소리. 예전 곡은 크기 숫자만 쟀다.', '',
             '| 곡 | v3 길이 | v3 LUFS | v3 RMS | v3 최대 | v2 길이 | v2 LUFS | v2 RMS | v2 최대 |', '|---|---|---|---|---|---|---|---|---|']
    for name, x, old in rows:
        o = (f'{old.shape[1] / 44100:.1f}초 | {dsp.loudness(old):.1f} | {dsp.rms_db(old):.1f} | {dsp.peak_db(old):.1f}'
             if old is not None else '- | - | - | -')
        lines.append(f'| {name} | {x.shape[1] / 44100:.1f}초 | {dsp.loudness(x):.1f} | {dsp.rms_db(x):.1f} | '
                     f'{dsp.peak_db(x):.2f} | {o} |')
    if not a.only:
        with open(os.path.join(OUT, 'S5_loudness.md'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
