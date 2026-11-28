"""배경음악 v3 (S5, 2026-11-29 사용자: "배경음악도 코드로 새로 만들어줘"). 창 없이: python tests/test_music_v3.py

- 게임이 트는 곡 이름이 모두 assets/music_v3에 있다 (config.MUSIC_SET = 'v3', 기본값).
- 'v3'이면 다른 폴더(예전 곡)로 넘어가지 않는다. 'v2'면 예전 곡(assets/music).
- 생성기(tools/make_music_v3.py, tools/music_v3/)는 어떤 오디오 파일도 읽지 않고, 두 번 구우면 같은 파일이다.
- 곡 길이 1~3분, 최대값 -1dBFS 이하, 무음 아님, 5MB 미만.
- 반복 이음새: 끝과 처음이 튀지 않는다 (클릭 없음, 0.5초 크기 차이 6dB 미만, 무음 틈 없음).
필요: numpy, soundfile (도구 쪽 의존성, 게임 실행에는 필요 없다)
"""
import builtins
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'music_v3'))

import assets  # noqa: E402
import config  # noqa: E402

V3 = os.path.join(ROOT, 'assets', 'music_v3')


def game_track_names():
    """src에서 게임이 트는 곡 이름을 모은다: play_music('이름'), 보스의 MUSIC, 구역 곡 표, 잠긴 방 'combat'."""
    names = set()
    for p in glob.glob(os.path.join(ROOT, 'src', '*.py')):
        src = open(p, encoding='utf-8').read()
        names |= set(re.findall(r"play_music\('(\w+)'\)", src))
        names |= set(re.findall(r"^\s+MUSIC = '(\w+)'", src, re.M))
    import play_mode
    names |= set(play_mode.STAGE_MUSIC.values()) | {'hideout', 'combat', 'boss'}
    return names


def decode(name):
    import soundfile as sf
    x, sr = sf.read(os.path.join(V3, name + '.ogg'), always_2d=True, dtype='float64')
    return x.T, sr


def test_default_set_is_v3_and_every_game_track_exists():
    assert config.MUSIC_SET == 'v3'
    names = game_track_names()
    assert names >= {'title', 'hideout', 'explore', 'factory', 'tower', 'combat', 'boss', 'ark'}, names
    for name in names:
        p = assets.music_path(name)
        assert p and os.path.dirname(os.path.abspath(p)) == V3 and p.endswith('.ogg'), (name, p)


def test_v3_never_falls_back_to_old_songs():
    old = config.MUSIC_SET
    try:
        config.MUSIC_SET = 'v3'
        assert assets.music_path('no_such_song_xyz') is None
        for name in ('title', 'combat', 'ark'):
            assert '/music_v3/' in assets.music_path(name).replace('\\', '/')
        config.MUSIC_SET = 'v2'
        for name in ('title', 'combat', 'ark'):
            p = assets.music_path(name).replace('\\', '/')
            assert '/music/' in p and '/music_v3/' not in p, p
    finally:
        config.MUSIC_SET = old


def test_generator_source_reads_no_audio():
    files = [os.path.join(ROOT, 'tools', 'make_music_v3.py')] + glob.glob(os.path.join(ROOT, 'tools', 'music_v3', '*.py'))
    bad = re.compile(r"sf\.read|soundfile\.read|wave\.open|load_music|load_wav|'sfx|assets[/\\']+music'|"
                     r"os\.path\.join\([^)]*'music'\)|\.mp3|\.wav'|SoundFile\([^)]*'r'")
    for p in files:
        for i, line in enumerate(open(p, encoding='utf-8'), 1):
            code = line.split('#')[0]
            if 'sf.write(' in code:                                   # 확인용 wav를 쓰는 줄 (읽기 아님)
                continue
            assert not bad.search(code), f'{os.path.basename(p)}:{i}: {line.strip()}'


def test_generator_is_deterministic_and_opens_no_files():
    """한 곡(hideout)을 다시 구워 저장소의 파일과 바이트까지 같은지 본다. 그동안 파일을 하나도 열지 않는다."""
    import make_music_v3
    import songs
    opened = []
    real_open = builtins.open

    def spy(file, *a, **k):
        opened.append(str(file))
        return real_open(file, *a, **k)
    builtins.open = spy
    try:
        data = make_music_v3.encode_ogg(songs.SONGS['hideout']().render(), 'hideout')
    finally:
        builtins.open = real_open
    assert not [f for f in opened if not f.endswith('.py')], opened
    with open(os.path.join(V3, 'hideout.ogg'), 'rb') as f:
        assert f.read() == data, '생성기를 다시 돌린 결과가 저장소의 파일과 다르다 (곡을 고친 뒤 다시 굽지 않았다?)'


def test_length_peak_loudness_and_size():
    import dsp
    import songs
    for name in songs.SONGS:
        path = os.path.join(V3, name + '.ogg')
        assert os.path.getsize(path) < 5_000_000, name
        x, sr = decode(name)
        assert sr == 44100 and x.shape[0] == 2, name
        sec = x.shape[1] / sr
        assert 60 <= sec <= 180, (name, sec)
        s = songs.SONGS[name]()
        assert abs(x.shape[1] - s.length) <= 1, (name, x.shape[1], s.length)       # 마디 길이 그대로 (반복 박자가 맞다)
        assert dsp.peak_db(x) <= -1.0, (name, dsp.peak_db(x))
        assert dsp.loudness(x) > -26, (name, dsp.loudness(x))


def test_loop_seam_has_no_click():
    import numpy as np
    import dsp
    import songs
    for name in songs.SONGS:
        x, sr = decode(name)
        d = np.abs(np.diff(x, axis=1))
        typical = float(np.percentile(d, 99.5))
        jump = float(np.max(np.abs(x[:, 0] - x[:, -1])))
        assert jump <= max(typical, 0.02), (name, jump, typical)                    # 이음새의 한 걸음이 곡 안의 큰 걸음보다 작다
        n = int(0.5 * sr)                                                           # 끝 0.5초와 처음 0.5초의 크기가 비슷하다
        assert abs(dsp.rms_db(x[:, -n:]) - dsp.rms_db(x[:, :n])) < 6.0, name         # (첫 박의 새 음은 괜찮다: 절벽·무음만 잡는다)
        m = int(0.02 * sr)
        assert min(dsp.rms_db(x[:, -m:]), dsp.rms_db(x[:, :m])) > -45, name           # 이음새 양쪽에 빈 틈(무음)이 없다
        # 이음새 둘레 2ms의 최대 걸음도 곡 안의 걸음 수준
        k = int(0.002 * sr)
        around = np.concatenate([x[:, -k:], x[:, :k]], axis=1)
        assert float(np.max(np.abs(np.diff(around, axis=1)))) <= max(float(np.percentile(d, 99.9)), 0.03), name


def test_credits_music_line_matches_default_set():
    import credits_mode
    text = ' '.join(t for _, t in credits_mode.CREDITS)
    assert '코드로 작곡' in text
    for who in ('Alexandr Zhelanov', 'SouljahdeShiva', 'marcelofg55'):     # v3 기본에서는 CC-BY 곡을 쓰지 않는다
        assert who not in text, who


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
