"""배경음악 v3 (S5, 2026-11-29). 사용자: "배경음악도 코드로 새로 만들어줘".

외부 음원·샘플·사운드폰트·AI 생성 없이, 음표(작곡)와 악기 소리(합성)를 모두 코드로 만든다.
곡 설계표는 docs/opus/TASKS.md 'S5 배경음악 v3 코드 작곡' 절. 곡 정의는 tools/music_v3/songs.py.

- 결과: assets/music_v3/<이름>.ogg (Ogg Vorbis, 44.1kHz 스테레오). 게임은 config.MUSIC_SET = 'v3'일 때 이 폴더만 쓴다.
- 반복: 곡 끝의 꼬리(잔향·딜레이·긴 음)를 처음에 접어 넣어 끝 -> 처음이 이어진다 (score.Song.render).
- 결정적: 곡 이름으로 난수를 고정하고, Ogg 스트림 일련번호도 이름으로 고정한다 (두 번 구워도 같은 파일).
- 이 생성기는 어떤 오디오 파일도 읽지 않는다 (tests/test_music_v3.py가 확인).

사용:
  python tools/make_music_v3.py                 (8곡 모두)
  python tools/make_music_v3.py --only title    (그 곡만)
  python tools/make_music_v3.py --wav DIR       (확인용 wav도 DIR에)
필요: numpy, scipy, soundfile(libsndfile 1.1 이상, Vorbis 쓰기)
"""
import argparse
import io
import os
import sys
import time
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'music_v3'))
import dsp  # noqa: E402
import songs  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, 'assets', 'music_v3')
VORBIS_LEVEL = 0.55          # libsndfile 압축 단계 (0 = 가장 좋은 음질, 1 = 가장 작은 파일). 0.55 ≈ 128kbps 안팎


# ------------------------------------------------------------------ Ogg 일련번호 고정
def _ogg_crc_table():
    tab = []
    for i in range(256):
        r = i << 24
        for _ in range(8):
            r = ((r << 1) ^ 0x04C11DB7) if r & 0x80000000 else (r << 1)
        tab.append(r & 0xFFFFFFFF)
    return tab


_CRC = _ogg_crc_table()


def _ogg_crc(data):
    c = 0
    for b in data:
        c = ((c << 8) ^ _CRC[((c >> 24) & 0xFF) ^ b]) & 0xFFFFFFFF
    return c


def fix_ogg_serial(data, serial):
    """libsndfile은 Ogg 스트림 일련번호를 매번 무작위로 고른다. 페이지마다 이름으로 정한 번호로 바꾸고 CRC를 다시 계산한다."""
    out = bytearray(data)
    i = 0
    while i < len(out):
        assert out[i:i + 4] == b'OggS', '올바른 Ogg 페이지가 아니다'
        nseg = out[i + 26]
        segs = out[i + 27:i + 27 + nseg]
        size = 27 + nseg + sum(segs)
        out[i + 14:i + 18] = serial.to_bytes(4, 'little')
        out[i + 22:i + 26] = b'\0\0\0\0'
        out[i + 22:i + 26] = _ogg_crc(bytes(out[i:i + size])).to_bytes(4, 'little')
        i += size
    return bytes(out)


def encode_ogg(x2, name):
    import soundfile as sf
    buf = io.BytesIO()
    data = np.ascontiguousarray(x2.T.astype(np.float32))
    # 한 번에 통째로 쓰면 libsndfile의 Vorbis 쓰기가 스택 넘침으로 죽는다(1.2.2, 긴 곡): 8192 프레임씩 나눠 쓴다
    with sf.SoundFile(buf, 'w', dsp.SR, 2, format='OGG', subtype='VORBIS', compression_level=VORBIS_LEVEL) as f:
        for i in range(0, len(data), 8192):
            f.write(data[i:i + 8192])
    return fix_ogg_serial(buf.getvalue(), zlib.crc32(name.encode()) & 0x7FFFFFFF)


def build(name, out_dir=OUT_DIR, wav_dir=None, verbose=True):
    t0 = time.time()
    song = songs.SONGS[name]()
    x = song.render()
    data = encode_ogg(x, name)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, name + '.ogg')
    with open(path, 'wb') as f:
        f.write(data)
    if wav_dir:
        import soundfile as sf
        os.makedirs(wav_dir, exist_ok=True)
        sf.write(os.path.join(wav_dir, name + '.wav'), x.T, dsp.SR, subtype='PCM_16')
    if verbose:
        print(f'{name:8s} {song.bpm:5.0f}BPM {song.bars:3d}마디 {x.shape[1] / dsp.SR:6.1f}초  '
              f'{dsp.loudness(x):6.1f}LUFS 최대 {dsp.peak_db(x):5.1f}dBFS  {len(data) / 1e6:4.2f}MB  ({time.time() - t0:.0f}초)')
    return path, song, x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--wav')
    ap.add_argument('--out', default=OUT_DIR)
    a = ap.parse_args()
    names = a.only or list(songs.SONGS)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=min(4, len(names))) as ex:          # 곡마다 따로 (결과는 같다)
        for f in [ex.submit(build, n, a.out, a.wav, False) for n in names]:
            path, song, x = f.result()
            print(f'{song.name:8s} {song.bpm:5.0f}BPM {song.bars:3d}마디 {x.shape[1] / dsp.SR:6.1f}초  '
                  f'{dsp.loudness(x):6.1f}LUFS 최대 {dsp.peak_db(x):5.1f}dBFS  {os.path.getsize(path) / 1e6:4.2f}MB', flush=True)


if __name__ == '__main__':
    main()
