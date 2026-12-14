"""S4 효과음 v4 (2026-11-29, 사용자 "다운한 효과음들을 가지고 합성하는 등의 작업으로 효과음을 제작하지말고
너가 직접 그냥 해당 상황에 맞는 효과음을 바닥부터 제작해줘"). 창·오디오 없이: python tests/test_sfx_v4.py

- 기본 묶음은 'v4'(assets/sfx_v4, tools/make_sfx_v4.py가 외부 음원·AI 없이 코드로 합성한다).
- v4는 예전 폴더로 넘어가지 않는다: 게임이 부르는 모든 이름(변주 포함)이 sfx_v4 안에 제 이름의 파일로 있다.
- 생성기는 오디오 파일을 읽지 않는다(wave 읽기·다른 효과음 폴더·녹음 원본 경로가 코드에 없다). 쓰기만 한다.
- 파일 규칙: 44.1kHz 16비트 모노, 최대 -1.2dBFS 이하, 무음 아님, 앞 무음이 짧다(타격·UI는 1ms 안),
  길이 범위, 같은 이름의 변주끼리 서로 다르다, 생성기를 다시 돌리면 같은 파일(결정적).
- 효과음 듣기의 V 순서: v4 -> v3 -> v3s2 -> v2.
"""
import json
import os
import re
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import config  # noqa: E402
import assets  # noqa: E402

V4 = os.path.join(ROOT, 'assets', 'sfx_v4')
OLD_DIRS = ('sfx', 'sfx_v3', 'sfx_v3_s2')
QUICK = ('impact', 'material', 'shot', 'ui', 'hurt')          # 누르거나 맞는 순간 나는 소리: 앞 무음 1ms 안


def _names(folder):
    return sorted(f[:-4] for f in os.listdir(folder) if f.endswith('.wav'))


def _manifest():
    with open(os.path.join(V4, 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)


def _literal_names():
    found = set()
    for f in os.listdir(os.path.join(ROOT, 'src')):
        if f.endswith('.py'):
            text = open(os.path.join(ROOT, 'src', f), encoding='utf-8').read()
            found |= set(re.findall(r"play_sound\('([a-z0-9_]+)'(?=\)| if )", text))
    return found


def expected_names():
    """게임이 부를 수 있는 모든 소리 파일 이름 (변주 포함)."""
    import ambience
    import drama
    names = set()
    for d in OLD_DIRS:                                       # 예전 묶음에 있던 이름 전부
        names |= set(_names(os.path.join(ROOT, 'assets', d)))
    names |= set(config.SFX_FALLBACK)                        # 대신 소리로 풀리던 이름
    names |= _literal_names()
    names |= {f'kill_streak_{k}' for k in range(1, drama.STREAK_MAX + 1)}
    names |= {f'absorb_{k}' for k in range(1, 6)} | {f'enhance_{k}' for k in range(1, 4)}
    names |= {f'swing_enh{k}' for k in range(1, 4)} | {f'impact_enh{k}' for k in range(1, 4)}
    names |= {f'ult_final_{w}' for w in ('pipe', 'pistol', 'gauntlet', 'chain')}
    names |= {f'hit_{m}' for m in config.HIT_MATERIAL.values()} | {'enemy_hit'}
    names |= set(config.ENEMY_WINDUP_SOUND.values()) | set(ambience.SOUNDS.values())
    names |= {fx['sound'] for fx in config.ZONE_FX.values()} | {config.ENHANCED_FX['sound']}
    names |= {'accent_awake', 'accent_critical'} | set(drama.NEW_SOUNDS)
    for z in ('FADE', 'NORMAL', 'AWAKE', 'CRITICAL'):
        for e in (False, True):
            names |= {drama.pistol_sound(z, e), drama.chain_sound(z, e), drama.latch_sound(z, e)}
    for n in list(names):
        if n in config.SFX_VARIANTS:
            names |= {n, n + '_v2', n + '_v3'}
    for n, k in config.SFX_VARIANT_COUNT.items():
        names |= {n} | {f'{n}_v{i}' for i in range(2, k + 1)}
    return names


def test_v4_is_the_default_set_and_never_falls_back_to_old_folders():
    assert config.SFX_SET in ('v1', 'v4', 'v5', 'v6')        # 11/29 기본 v5, 11/30 v6. v4는 SFX_SET만 바꾸면 돌아간다
    assert config.SFX_DIRS['v4'] == 'sfx_v4'
    assert config.SFX_CHAIN['v4'] == ('sfx_v4',)
    for k in ('v2', 'v3', 'v3s2'):                           # 예전 묶음은 그대로
        assert config.SFX_CHAIN[k][-1] == 'sfx', k


def test_every_name_the_game_plays_has_its_own_v4_file():
    have = set(_names(V4))
    missing = sorted(expected_names() - have)
    assert not missing, missing
    for n in expected_names():
        p = assets.sfx_path(n, 'v4')
        assert p and os.path.basename(p) == n + '.wav', (n, p)                    # 대신 소리(SFX_FALLBACK)로 풀리지 않는다
        assert os.path.basename(os.path.dirname(p)) == 'sfx_v4', (n, p)
    assert assets.sfx_path('no_such_sound_xyz', 'v4') is None


def test_old_sets_still_resolve_as_before():
    assert os.path.basename(assets.sfx_path('potion', 'v2')) == 'enhance.wav'
    assert os.path.basename(assets.sfx_path('ui_value', 'v2')) == 'pickup.wav'
    assert os.path.basename(os.path.dirname(assets.sfx_path('impact_pipe', 'v3'))) == 'sfx_v3'
    assert assets.sfx_path('step', 'v2') is None


def test_v4_gain_uses_its_own_level():
    assert abs(assets.sfx_gain('impact_pipe', 'v4') - config.SFX_V4_LEVEL * config.SFX_GAIN_V4.get('impact_pipe', 1.0)) < 1e-9
    old = config.FOOTSTEP_VOLUME
    try:
        config.FOOTSTEP_VOLUME = 0.5
        assert abs(assets.sfx_gain('step', 'v4') - config.SFX_V4_LEVEL * config.SFX_GAIN_V4.get('step', 1.0) * 0.5) < 1e-9
    finally:
        config.FOOTSTEP_VOLUME = old


def _generator_sources():
    files = [os.path.join(ROOT, 'tools', 'make_sfx_v4.py')]
    pkg = os.path.join(ROOT, 'tools', 'sfx_v4')
    files += [os.path.join(pkg, f) for f in sorted(os.listdir(pkg)) if f.endswith('.py')]
    return {f: open(f, encoding='utf-8').read() for f in files}


def test_generator_reads_no_audio_files():
    srcs = _generator_sources()
    assert len(srcs) >= 2
    banned = ("'rb'", '"rb"', 'sfx_src', "'sfx'", '"sfx"', 'sfx_v3', 'load_wav', 'Mix_Load', 'read_wav', 'sfx_kit',
              'sfx_metrics', 'wavfile.read', 'soundfile', 'audioread', 'pydub', 'librosa', '.ogg', '.mp3', '.flac',
              'Downloads', 'elevenlabs', 'pixellab', 'urllib', 'requests')
    for path, text in srcs.items():
        low = text.lower()
        for b in banned:
            assert b.lower() not in low, (os.path.basename(path), b)
        for m in re.finditer(r'wave\.open\(([^)]*)\)', text):
            assert "'wb'" in m.group(1), (os.path.basename(path), m.group(0))
        assert not re.search(r'\bopen\([^)]*\.wav', text), os.path.basename(path)


def test_files_format_peak_lead_and_length():
    import sfx_metrics as M
    man = _manifest()['sounds']
    for n in _names(V4):
        base = re.sub(r'_v\d$', '', n)
        assert base in man, n
        path = os.path.join(V4, n + '.wav')
        with wave.open(path, 'rb') as f:
            assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (1, 2, 44100), n
        m = M.measure_file(path)
        assert m['peak_db'] <= -1.19 and not m['clip'], (n, m['peak_db'])
        assert m['peak_db'] > -20 and m['loud_db'] > -40, (n, m['peak_db'], m['loud_db'])     # 무음이 아니다
        lead = 1.0 if man[base]['group'] in QUICK else 5.0
        assert m['lead_ms'] <= lead, (n, m['lead_ms'], man[base]['group'])
        if base in config.SFX_VARIANTS or base in config.SFX_VARIANT_COUNT:
            assert 0.1 <= m['length'] <= 0.45, (n, m['length'])
        assert 0.05 <= m['length'] <= 1.0, (n, m['length'])
        assert abs(m['loud_db'] - man[base]['target']) <= 1.5, (n, m['loud_db'], man[base]['target'])


def test_variants_of_one_name_differ():
    import sfx_metrics as M
    have = set(_names(V4))
    groups = [(n, 3) for n in config.SFX_VARIANTS] + list(config.SFX_VARIANT_COUNT.items())
    for name, k in groups:
        files = [name] + [f'{name}_v{i}' for i in range(2, k + 1)]
        assert all(f in have for f in files), name
        xs = [M.read_wav(os.path.join(V4, f + '.wav'))[0] for f in files]
        for i in range(k):
            for j in range(i + 1, k):
                a, b = xs[i], xs[j]
                if len(a) == len(b):
                    assert abs(a - b).max() > 1e-3, (name, i, j)
                assert M.spectrum_distance(a, b) > 0.15, (name, i, j, M.spectrum_distance(a, b))


def test_generator_is_deterministic():
    import make_sfx_v4 as G
    out = tempfile.mkdtemp()
    some = ['impact_pipe', 'step', 'ult_final_chain', 'amb_forge', 'ui_select', 'hit_crystal']
    G.bake(some, out)
    for n in some:
        for f in os.listdir(out):
            if f.endswith('.wav') and re.sub(r'_v\d$', '', f[:-4]) == n:
                with open(os.path.join(out, f), 'rb') as a, open(os.path.join(V4, f), 'rb') as b:
                    assert a.read() == b.read(), f


def test_mix_keeps_hits_above_swings_and_movement():
    import math
    import sfx_metrics as M

    def loud(n):
        return M.measure_file(assets.sfx_path(n, 'v4'))['loud_db'] + 20 * math.log10(assets.sfx_gain(n, 'v4'))
    for hit in ('impact_pipe', 'impact_gauntlet', 'impact_pipe_heavy'):
        for soft in ('swing_1', 'swing', 'dash', 'jump', 'land', 'ui_move', 'step'):
            assert loud(hit) > loud(soft) + 3, (hit, soft)


def test_sfx_room_v_cycles_v4_v3_s2_old():
    import sfx_mode
    sfx_mode.listen = None
    old = config.SFX_SET
    try:                                                     # S6: 게임이 v4를 쓰면 v4 -> v1 -> v3 -> S2 -> 예전
        config.SFX_SET = 'v4'
        assert sfx_mode.listen_order('ui_move') == ['v4', 'v6', 'v1', 'v3', 'v3s2', 'v2']     # E2: ElevenLabs v6이 둘째
        assert sfx_mode.listen_order('impact_pipe') == ['v4', 'v6', 'v6e3', 'v5', 'v1', 'v3', 'v2']   # W-F: 참고 v5, E2: v6이 그 앞, E4: E3판
        assert sfx_mode.listen_order('step') == ['v4', 'v6', 'v6e2', 'v5', 'v3']     # v1의 발소리는 v4 파일 그대로, E3: E2판 발소리
        assert '합성 v4' in sfx_mode.listen_label()
        assert sfx_mode.toggle_listen('ui_move') == 'v6' and 'ElevenLabs v6' in sfx_mode.listen_label()
        assert sfx_mode.toggle_listen('ui_move') == 'v1' and '2차 발표 소리' in sfx_mode.listen_label()
        assert sfx_mode.toggle_listen('ui_move') == 'v3' and '녹음 v3' in sfx_mode.listen_label()
        assert sfx_mode.toggle_listen('ui_move') == 'v3s2'
        assert sfx_mode.toggle_listen('ui_move') == 'v2'
        assert sfx_mode.toggle_listen('ui_move') == 'v4'
        assert sfx_mode.mark_key() == 'marks_v4'
    finally:
        config.SFX_SET = old
    assert sfx_mode.LISTEN_NAMES == {'v6': 'ElevenLabs v6', 'v6e3': 'E3판 v6', 'v6e2': 'E2판 v6', 'v5': '참고 v5', 'v1': '2차 발표 소리', 'v4': '합성 v4', 'v3': '녹음 v3', 'v3s2': 'S2 소리',
                                     'v2': '예전 소리', 'v6s5': 'N-00 S5 합성판'}   # Z2: N-00 소리의 예전 합성판
    sfx_mode.listen = None


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
