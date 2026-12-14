"""최종 보스 N-00 원형의 배경음악 (Z1, 2026-12-14 사용자: "최종 보스전 효과음이랑 배경음악 너무 빈약함."). 창 없이:
python tests/test_z1_origin_music.py

- N-00이 살아 있으면 전용 곡, 페이즈마다 맞는 판(origin_p1·p2·p3). 쓰러지면 끝 곡(origin_end, 한 번만).
- 페이즈가 바뀌어도 위치가 이어진다(같은 무리의 곡은 지금 위치에서 시작), 무리 밖에서 들어오면 처음(도입)부터.
- 파일이 없거나 config.ORIGIN_MUSIC이 False면 예전처럼 아크 곡.
- 음악 낮추기(music_dip): 페이즈 전환·궁극기 멈춤·주인공이 쓰러질 때. 설정 크기를 넘지 않고, 시간이 지나면 돌아온다.
- 파일: 세 판의 길이가 표본까지 같고 90초 이상, 최고값 -1dBFS 아래, 반복 이음매에 딸깍이 없고, 크기가 다른 보스 곡과 ±2dB 안.
- Z1-fix (2026-12-15 "약한 곳 모두 수정"): 합성 합창을 쓰지 않는다, 선율·화음 악기는 4마디마다 색이 바뀐다(8마디 넘게
  같은 음색 없음), 저음 악기는 킥이 칠 때 킥 대역에서 비키고 그 깊이는 3페이즈에서 가장 크다, 테이프 흔들림과 대역 나누기가
  반복 이음매를 끊지 않는다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'music_v3'))

import assets  # noqa: E402
import config  # noqa: E402
import options  # noqa: E402

V3 = os.path.join(ROOT, 'assets', 'music_v3')
PHASES = ('origin_p1', 'origin_p2', 'origin_p3')


class FakeRoom:
    locked = True


class FakeStage:
    def __init__(self, boss):
        self.name, self.room, self.boss = 'stage3', FakeRoom(), boss


def origin_boss(phase=1, alive=True):
    import origin
    b = origin.Origin.__new__(origin.Origin)
    b.alive, b.phase, b.kind = alive, phase, 'origin'
    return b


def music(stage):
    import play_mode
    return play_mode.music_for(stage)


class Clock:
    """assets의 시계를 손으로 돌린다 (music_dip은 실제 시간으로 돌아온다)."""
    def __init__(self):
        self.t = 1000.0
        self._old = assets._now

    def __enter__(self):
        assets._now = lambda: self.t
        assets.reset_music_dip()
        return self

    def __exit__(self, *exc):
        assets._now = self._old
        assets.reset_music_dip()


# ----------------------------------------------------------------------------------------------- 곡 고르기
def test_origin_alive_plays_its_own_song_by_phase():
    for ph, name in zip((1, 2, 3), PHASES):
        assert music(FakeStage(origin_boss(ph))) == name, ph


def test_origin_dead_plays_the_end_song_once():
    assert music(FakeStage(origin_boss(3, alive=False))) == 'origin_end'
    assert assets.music_loops('origin_end') == 1                     # 한 번만 (반복하지 않는다)
    assert assets.music_loops('origin_p1') == -1 and assets.music_loops('ark') == -1


def test_other_bosses_unchanged():
    from ark import Ark
    a = Ark.__new__(Ark)
    a.alive = True
    assert music(FakeStage(a)) == 'ark'
    a.alive = False
    assert music(FakeStage(a)) == 'combat'                             # 쓰러진 아크는 예전처럼 (끝 곡은 N-00만)


def test_switch_off_or_missing_file_falls_back_to_ark():
    old = config.ORIGIN_MUSIC
    try:
        config.ORIGIN_MUSIC = False
        assert music(FakeStage(origin_boss(2))) == 'ark'
        assert music(FakeStage(origin_boss(3, alive=False))) == 'combat'
    finally:
        config.ORIGIN_MUSIC = old
    real = assets.music_path
    try:
        assets.music_path = lambda name, music_set=None: None if name.startswith('origin') else real(name, music_set)
        assert music(FakeStage(origin_boss(2))) == 'ark'                 # 파일이 없으면 아크 곡 (꺼지지 않는다)
    finally:
        assets.music_path = real


def test_phase_change_keeps_the_position():
    # 같은 무리(origin_p*) 사이: 지금 위치에서 이어 간다
    assert assets.music_start_pos('origin_p1', 'origin_p2', 37.25) == 37.25
    assert assets.music_start_pos('origin_p2', 'origin_p3', 61.0) == 61.0
    # 무리 밖(아크 곡·정적)에서 들어오면 도입부터
    assets._music_pos['origin_p1'] = 50.0
    assert assets.music_start_pos(None, 'origin_p1', 12.0) == 0.0
    assert assets.music_start_pos('ark', 'origin_p1', 12.0) == 0.0
    assert assets.music_start_pos('origin_p3', 'origin_end', 70.0) == 0.0  # 끝 곡은 늘 처음부터
    # 다른 곡은 예전처럼 곡마다 기억한 자리
    assets._music_pos['explore'] = 20.0
    assert assets.music_start_pos('combat', 'explore', 3.0) == 20.0
    assert assets.music_fade_ms('origin_p1', 'origin_p2') < assets.MUSIC_FADE_MS
    assert assets.music_fade_ms('origin_p3', 'origin_end') == 0          # 끊기는 순간 바로 일격


def test_play_music_without_audio_only_remembers_the_name():
    assert not config.SOUND_ENABLED
    for name in PHASES + ('origin_end', None, 'ark'):
        assets.play_music(name)
        assert assets.current_music == name
    assets.play_music(None)


# ----------------------------------------------------------------------------------------------- 낮추기
def test_dip_lowers_then_recovers_and_never_exceeds_setting():
    with Clock() as c:
        assert assets.music_gain() == 1.0
        assets.music_dip(0.35, hold=0.45, release=0.5)
        assert abs(assets.music_gain() - 0.35) < 1e-9
        c.t += 0.45 + 0.25
        assert 0.35 < assets.music_gain() < 1.0
        c.t += 0.3
        assert assets.music_gain() == 1.0
        assets.music_dip(0.6, hold=1.0)
        assets.music_dip(0.3, hold=0.2)                                 # 겹치면 더 낮은 쪽
        assert abs(assets.music_gain() - 0.3) < 1e-9
        c.t += 0.5
        assert abs(assets.music_gain() - 0.6) < 1e-9
        for level in range(0, options.VOLUME_MAX + 1):
            old = options.music_level
            options.music_level = level
            try:
                for duck in (0.55, 1.0):
                    assets.music_duck = duck
                    v = assets.music_volume()
                    assert 0 <= v <= options.volume(config.MUSIC_VOLUME, level), (level, duck, v)
            finally:
                options.music_level = old
                assets.music_duck = 1.0
        assets.music_dip(5.0, hold=1.0)                                 # 1을 넘는 값은 1로
        assert assets.music_gain() <= 1.0


def test_phase_shift_and_ultimates_dip_the_music():
    import test_o3_origin as t3
    with Clock():
        room, p, b = t3.make(phase=1)
        b.next_phase = 2
        b._begin_shift()
        assert assets.music_gain() < 0.6                                # 페이즈 전환의 정적
    for name in ('greatblade', 'burst'):
        with Clock():
            room, p, b = t3.make(phase=3)
            b.self_gauge = 90.0
            b.start_pattern(name)
            low = 1.0
            for _ in range(240):
                t3.run(1, p)
                low = min(low, assets.music_gain())
            assert low < 0.6, name                                      # 궁극기 멈춤


def test_player_down_dips_the_music():
    import play_mode

    class Dead:
        state, dead_time = 'DEAD', 0.0
    old = play_mode.player
    try:
        with Clock():
            play_mode.player = Dead()
            music(FakeStage(origin_boss(3)))
            assert assets.music_gain() < 0.6
    finally:
        play_mode.player = old


# ----------------------------------------------------------------------------------------------- 파일
def _decode(name):
    import soundfile as sf
    x, sr = sf.read(os.path.join(V3, name + '.ogg'), always_2d=True, dtype='float64')
    return x.T, sr


def test_files_same_length_loop_long_enough_and_fit():
    import dsp
    lens = set()
    for name in PHASES + ('origin_end',):
        p = os.path.join(V3, name + '.ogg')
        assert os.path.getsize(p) < 3_000_000, name
        x, sr = _decode(name)
        assert sr == 44100 and x.shape[0] == 2
        assert dsp.peak_db(x) <= -1.0, (name, dsp.peak_db(x))
        if name != 'origin_end':
            lens.add(x.shape[1])
            assert x.shape[1] / sr >= 90.0, name
    assert len(lens) == 1, lens                                         # 페이즈가 바뀌어도 같은 자리


def test_loop_seam_has_no_click():
    import numpy as np
    import dsp
    for name in PHASES:
        x, sr = _decode(name)
        d = np.abs(np.diff(x, axis=1))
        jump = float(np.max(np.abs(x[:, 0] - x[:, -1])))
        assert jump <= max(float(np.percentile(d, 99.5)), 0.02), (name, jump)
        k = int(0.002 * sr)
        around = np.concatenate([x[:, -k:], x[:, :k]], axis=1)
        assert float(np.max(np.abs(np.diff(around, axis=1)))) <= max(float(np.percentile(d, 99.9)), 0.03), name
        m = int(0.02 * sr)
        assert min(dsp.rms_db(x[:, -m:]), dsp.rms_db(x[:, :m])) > -45, name


def test_loudness_matches_the_other_boss_songs():
    import dsp
    ref = [dsp.loudness(_decode(n)[0]) for n in ('ark', 'boss')]
    for name in PHASES:
        lk = dsp.loudness(_decode(name)[0])
        for r in ref:
            assert abs(lk - r) <= 2.0, (name, lk, r)


def test_end_song_hits_at_once_and_fades_to_silence():
    import dsp
    x, sr = _decode('origin_end')
    assert 15 <= x.shape[1] / sr <= 35
    assert dsp.rms_db(x[:, :int(0.3 * sr)]) > -30                       # 끊기는 순간의 일격
    assert dsp.rms_db(x[:, -int(0.5 * sr):]) < -60                      # 끝은 조용히 (반복하지 않는다)


def _built_song(v1=False):
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'music_origin'))
    import numpy as np
    import kit
    import origin_song
    real = kit.wind_bed
    kit.wind_bed = lambda L, rng, xfade=2.0: np.zeros((2, L))             # 녹음 재료(저장소 밖) 없이 악보만
    try:
        return origin_song, origin_song.build(v1)
    finally:
        kit.wind_bed = real


def test_fix_no_synth_choir_and_colors_change_every_4_bars():
    import instruments as I
    og, s = _built_song()
    assert all(tr['inst'] is not I.choir for tr in s.tracks.values())
    for name in ('cello', 'brass', 'lead', 'choir_hi', 'bowl', 'strings'):
        tr = s.tracks[name]
        assert tr['colors'] and len(tr['colors']) >= 2 and tr['loose'] and tr['tape'], name
        cols = tr['colors']
        for b in range(og.BARS - 8):                                       # 어느 8마디를 잡아도 색이 둘 이상
            seen = {id(cols[(bb // 4) % len(cols)]) for bb in range(b, b + 8)}
            assert len(seen) >= 2, (name, b)
    _, old = _built_song(v1=True)
    assert any(tr['inst'] is I.choir for tr in old.tracks.values())           # --v1은 예전 판 그대로 (되돌리기)


def test_fix_low_instruments_step_aside_for_the_kick_most_in_phase_3():
    og, s = _built_song()
    for name in ('drone', 'bass'):
        kick = [d for lo, hi, key, d in s.tracks[name]['sc'] if key == 'kick']
        assert kick, name
        d = kick[0]
        assert d[3] >= d[2] >= d[1] > 0, (name, d)
    snare = [d for lo, hi, key, d in s.tracks['bowl']['sc'] if key == 'snare' and lo < 300]
    assert snare and snare[0][3] == max(snare[0].values())
    assert s.sc_times('kick', 3) and s.sc_times('snare', 3) and not s.sc_times('snare', 1)


def test_fix_tape_and_band_split_keep_the_loop_seamless():
    import numpy as np
    import dsp
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'music_origin'))
    import origin_song as og
    L = int(4.0 * dsp.SR)
    t = np.arange(L) / dsp.SR
    x = np.stack([np.sin(2 * np.pi * 220 * t), np.sin(2 * np.pi * 75 * t)])
    y = og.tape(x, 8.0, 2.0, seed='test')
    d = np.abs(np.diff(y, axis=1)).max()
    assert np.abs(y[:, 0] - y[:, -1]).max() <= d * 1.01                   # 이음매 뜀이 곡 안의 이웃 차보다 크지 않다
    assert abs(dsp.rms_db(y) - dsp.rms_db(x)) < 0.1
    b = og.band_split(x, 45, 110)
    assert dsp.rms_db(b[1]) > dsp.rms_db(x[1]) - 0.5                       # 75Hz는 남고
    assert dsp.rms_db(b[0]) < dsp.rms_db(x[0]) - 40                        # 220Hz는 빠진다


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
