"""E2 효과음 v6 (2026-11-30, 사용자 "ElevenLabs api 키 연결했는데 이걸로 효과음들 제작하고 적용해봐"). 창·오디오 없이:
python tests/test_sfx_v6.py

- v6(assets/sfx_v6, tools/make_sfx_v6.py)은 ElevenLabs Sound Effects로 만든 원본(사용자가 웹에서 만든 15종 + API)을 다듬은 묶음.
  기본 묶음이다. v6에 없는 이름은 v5 합성을 쓴다(config.SFX_CHAIN['v6'] = ('sfx_v6', 'sfx_v5')).
- 게임이 부르는 모든 이름(변주 포함, 새 사건 소리 포함)이 v6 -> v5에서 제 이름의 파일로 찾아진다.
- 파일 규칙은 v5와 같다: 44.1kHz 16비트 모노, 최대 -1.2dBFS 이하, 무음 아님, 앞 무음이 짧다, 길이 범위, 목표 크기,
  같은 이름의 변주끼리 다르다(서로 다른 생성본).
- 다듬는 도구는 API를 부르지 않는다. API 도구는 키를 헤더에만 쓴다.
- 효과음 듣기의 V: v6 -> 참고 v5 -> ... 크레딧에 ElevenLabs 출처가 있고 소리 수가 맞다.
"""
import json
import os
import re
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import assets  # noqa: E402

V6 = os.path.join(ROOT, 'assets', 'sfx_v6')
QUICK = ('impact', 'material', 'shot', 'ui', 'hurt')


def _names(folder):
    return sorted(f[:-4] for f in os.listdir(folder) if f.endswith('.wav'))


def _manifest():
    with open(os.path.join(V6, 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)


def test_v6_is_default_and_falls_back_to_v5():
    assert config.SFX_SET == 'v6'                                         # 11/30 사용자 "적용해봐"
    assert config.SFX_DIRS['v6'] == 'sfx_v6' and config.SFX_CHAIN['v6'] == ('sfx_v6', 'sfx_v5')
    assert abs(assets.sfx_gain('impact_pipe', 'v6') - config.SFX_V6_LEVEL * config.SFX_GAIN_V6.get('impact_pipe', 1.0)) < 1e-9
    kept = _manifest()['kept_v5']
    for n in kept:                                                        # v6에 없는 이름은 v5 파일
        p = assets.sfx_path(n, 'v6')
        assert os.path.basename(os.path.dirname(p)) == 'sfx_v5', (n, p)


def test_every_name_the_game_plays_is_found_through_v6():
    import test_sfx_v5
    for n in test_sfx_v5.expected_names():
        p = assets.sfx_path(n, 'v6')
        assert p and os.path.basename(p) == n + '.wav', (n, p)
        assert assets.has_own(n, 'v6'), n


def test_most_names_are_elevenlabs_and_sources_are_recorded():
    doc = _manifest()
    man = doc['sounds']
    assert len(man) >= 190 and len(doc['kept_v5']) <= 10, (len(man), doc['kept_v5'])
    user = [n for n, s in man.items() if s['origin'] in ('elevenlabs_user', 'elevenlabs_mixed')
            or (s['origin'] == 'elevenlabs_e4' and any('sfx_src/elevenlabs/' in x for x in s['sources']))]   # E4: 사용자 원본을 얼굴로 겹쳐 구움
    assert len(user) >= 10, user                                          # 사용자가 웹에서 만든 15종에서 골랐다 (E3: 합격해 지킨 것만 남음)
    for n in ('dash', 'impact_pipe', 'swing_1', 'impact_gauntlet', 'shot'):
        assert any('sfx_src/elevenlabs/' in s for s in man[n]['sources']), n
    for n, s in man.items():
        ok = ('assets/sfx_src/elevenlabs', 'code:tools/make_sfx_e4.py') if s['origin'] in ('elevenlabs_e4', 'e4_synth') else ('assets/sfx_src/elevenlabs',)
        if s['origin'] == 's5_synth':                                     # S5: N-00 전용 소리는 코드 합성 (ElevenLabs 크레딧 0)
            ok = ('code:tools/make_sfx_s5.py',)
        if s['origin'] == 'n1_synth':                                     # N1: N-00 궁극기·검기 날리기 소리도 코드 합성 (ElevenLabs 안 씀)
            ok = ('code:tools/make_sfx_n1.py',)
        if s['origin'] == 'n2_synth':                                     # N2: N-00 눈 띠·페이즈 정적·오버로드 폭발도 코드 합성
            ok = ('code:tools/make_sfx_n2.py',)
        if s['origin'] == 'w3_synth':                                     # W3: 주인공 증강 소리도 코드 합성 (tools/make_sfx_w3.py)
            ok = ('code:tools/make_sfx_w3.py',)
        if s['origin'] == 'b1_synth':                                     # B1: 원형의 검 새 기술 소리도 코드 합성 (tools/make_sfx_b1.py)
            ok = ('code:tools/make_sfx_b1.py',)
        if s['origin'] in ('z2_mix', 'z2_lumina', 'z2_elevenlabs', 'z2_synth'):   # Z2: N-00 소리를 lumina 녹음 재료·E3 ElevenLabs 층 + 받침으로 다시 만듦
            ok = ('assets/sfx_src/lumina_z2/', 'assets/sfx_src/elevenlabs_e3/', 'code:tools/make_sfx_z2.py')
        assert s['sources'] and all(x.startswith(ok) for x in s['sources']), n   # E4: 차징·흡수는 코드 합성(e4_synth)
        assert len(s['files']) == s['variants'], n
        if s['origin'] == 'elevenlabs_derived':
            assert s['derived_from'] in man, n


def test_files_format_peak_lead_length_and_loudness():
    import sfx_metrics as M
    man = _manifest()['sounds']
    files = {f: (n, s) for n, s in man.items() for f in s['files']}
    assert set(files) == set(_names(V6))
    for f, (n, s) in files.items():
        path = os.path.join(V6, f + '.wav')
        with wave.open(path, 'rb') as w:
            assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 44100), f
        m = M.measure_file(path)
        assert m['peak_db'] <= -1.19 and not m['clip'], (f, m['peak_db'])
        assert m['peak_db'] > -20 and m['loud_db'] > -40, (f, m['peak_db'], m['loud_db'])
        lead = 1.0 if s['group'] in QUICK else 5.0
        assert m['lead_ms'] <= lead, (f, m['lead_ms'], s['group'])
        if n in config.SFX_VARIANTS or n in config.SFX_VARIANTS_NEW or n in config.SFX_VARIANT_COUNT:
            assert 0.1 <= m['length'] <= 0.45, (f, m['length'])
        top = 2.5 if s['origin'].startswith(('elevenlabs_e3', 'elevenlabs_e4', 's5_synth', 'n1_synth', 'n2_synth', 'b1_synth', 'z2_')) else 1.0   # E3·E4: 궁극기·큰 소리는 꼬리를 길게 (make_sfx_e3.LONG_OK), S5 방벽 2.4초, N1 N-00 궁극기·오버로드 모음 1.7초
        assert 0.05 <= m['length'] <= top, (f, m['length'])
        assert abs(m['length'] - s['length']) < 0.002, (f, m['length'], s['length'])   # v5와 같은 게임 길이
        assert abs(m['loud_db'] - s['target']) <= 1.5, (f, m['loud_db'], s['target'])


def test_variants_are_different_generations():
    import sfx_metrics as M
    man = _manifest()['sounds']
    groups = [(n, 3) for n in config.SFX_VARIANTS + config.SFX_VARIANTS_NEW] + list(config.SFX_VARIANT_COUNT.items())
    for name, k in groups:
        files = [name] + [f'{name}_v{i}' for i in range(2, k + 1)]
        if name not in man:
            continue
        assert man[name]['files'] == files, name
        faces = [s for s in man[name]['sources'] if not os.path.basename(s).startswith('_') and '__b__' not in s]
        assert len(set(faces)) == k, name                                 # 서로 다른 원본 (E3: 얼굴 겹 a. 공용 층 '_…'·몸통 b는 빼고 센다)
        xs = [M.read_wav(os.path.join(V6, f + '.wav'))[0] for f in files]
        for i in range(k):
            for j in range(i + 1, k):
                assert M.spectrum_distance(xs[i], xs[j]) > 0.15, (name, i, j)


def test_play_new_and_mix_work_on_v6():
    import math
    import sfx_metrics as M
    import test_sfx_v5
    assert test_sfx_v5._played('v6', lambda: assets.play_new('charge_full', 'pickup')) == ['charge_full']
    assert test_sfx_v5._played('v6', lambda: assets.play_new('punch_1', 'swing_1', borrow=False)) == ['punch_1']

    def loud(n):
        return M.measure_file(assets.sfx_path(n, 'v6'))['loud_db'] + 20 * math.log10(assets.sfx_gain(n, 'v6'))
    for hit in ('impact_pipe', 'impact_gauntlet', 'impact_pipe_heavy', 'chain_latch'):
        for soft in ('swing_1', 'swing', 'punch_1', 'chain_swing_1', 'dash', 'jump', 'land', 'ui_move', 'step', 'orb_absorb'):
            assert loud(hit) > loud(soft) + 3, (hit, soft)


def test_tools_keep_the_key_out_and_the_baker_offline():
    baker = open(os.path.join(ROOT, 'tools', 'make_sfx_v6.py'), encoding='utf-8').read().lower()
    for b in ('urllib', 'requests', 'http', 'api_key', 'xi-api-key'):
        assert b not in baker, b
    gen = open(os.path.join(ROOT, 'tools', 'elevenlabs_gen.py'), encoding='utf-8').read()
    assert gen.count('xi-api-key') == 1                                   # 요청 머리글 한 곳에서만
    assert not re.search(r'print\([^)]*\bkey\b', gen) and 'key=' not in gen.replace('key=lambda', '')
    log = os.path.join(ROOT, 'assets', 'sfx_src', 'elevenlabs_api', 'LOG.md')
    assert os.path.exists(log)
    text = open(log, encoding='utf-8').read()
    assert 'sk_' not in text and 'xi-api-key' not in text


def test_sfx_room_puts_v6_first_then_v5():
    import sfx_mode
    sfx_mode.listen = None
    sfx_mode._catalog = None
    assert sfx_mode.LISTEN_SETS[:4] == ('v6', 'v6e3', 'v6e2', 'v5') and sfx_mode.LISTEN_NAMES['v6'] == 'ElevenLabs v6'
    assert sfx_mode.listen_order('impact_pipe')[:3] == ['v6', 'v6e3', 'v5']
    assert sfx_mode.listen_order('impact_knife')[0] == 'v6' and 'v5' not in sfx_mode.listen_order('impact_knife')  # 같은 파일은 한 번
    sfx_mode._catalog = None


def test_exe_build_includes_the_default_sound_folders():
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import build_exe
    for folder in config.SFX_CHAIN[config.SFX_SET]:
        assert 'assets/' + folder in build_exe.INCLUDE, folder


def test_credits_name_elevenlabs():
    import credits_mode
    text = ' '.join(t for _, t in credits_mode.CREDITS)
    assert '효과음: ElevenLabs Sound Effects (elevenlabs.io) · 일부 코드 합성' in text
    assert '비상업' in text


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
