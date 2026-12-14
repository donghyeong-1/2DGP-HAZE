"""E4 효과음 보완 (2026-11-30). 사용자: "권총 기본 발사 소리 현재 너무 가벼운 느낌이고, 궁극기도 마지막 발사 강력한 거 날릴때
임팩드가 부족함. 사슬은 궁극기만 변경하면 될듯. 파이프는 기본공격이랑 궁극기 보완필요" + "차징하는 소리도 다른 걸로 변경하고,
게이지 흡수 시 나는 소리도 다른걸로 변경". 창·오디오 없이: python tests/test_sfx_e4.py

- 바꾼 이름(tools/make_sfx_e4.NAMES, 일곱 묶음) 밖의 v6 파일은 E3 커밋(7312acf5)과 바이트가 같다.
- 바꾼 이름은 모두 E3판과 다르고, E3판은 assets/sfx_v6_e3에 남아 효과음 듣기 V로 (그때 배율로) 비교한다.
- 쌍권총 평타: 앞소리가 맨 앞, 1kHz 아래 몸통이 두껍고 저음 붐이 있다, 0.2~0.3초, 게임 안에서 조금 크다(연사 피로 때문에 4dB 안).
- 기탄포: 앞 20ms 안에 가장 큰 순간(큰 크랙 + 붐 동시), 게임 안에서 E3판보다 3dB 넘게 크고 1.5초 넘게 길다, 작은 스피커에서도 들린다.
- 사슬·철파이프 궁극기: E3판보다 크고, 120Hz 아래가 0.75 이하(얼굴이 묻히지 않게), 연달아 나는 난사·순간이동 베기는 앞이 또렷하다.
- 철파이프 평타: 명중의 앞소리(E3 -27dB)가 생겼고 쇳소리 중역이 늘었다, 휘두르기는 조금 크다.
- 차징: 코드 합성, 차오르는 시간 동안 소리가 커지고 높아진다. 가득 참은 짧고 또렷한 종소리.
- 게이지 흡수: 코드 합성, 고역(4kHz 위)이 거의 없다(E3판은 94%), 변주마다 음 높이가 다르다.
"""
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import assets  # noqa: E402

V6 = os.path.join(ROOT, 'assets', 'sfx_v6')
E3 = os.path.join(ROOT, 'assets', 'sfx_v6_e3')


def _man(folder=V6):
    with open(os.path.join(folder, 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)['sounds']


def _m(folder, f):
    import make_sfx_e4 as E
    import sfx_metrics as M
    return E.metrics(M.read_wav(os.path.join(folder, f + '.wav'))[0])


def _play(folder, n):
    """게임 안 재생 크기(dB) = 파일의 가장 큰 50ms RMS + 재생 배율 (E3판은 그때 배율)."""
    import re
    base = re.sub(r'_v\d$', '', n)                                          # 변주 파일은 제 이름의 배율
    return _m(folder, n)['loud'] + 20 * math.log10(assets.sfx_gain(base, 'v6e3' if folder == E3 else 'v6'))


def test_other_v6_files_are_byte_identical_to_e3():
    import make_sfx_e4 as E
    with open(os.path.join(HERE, 'e4_keep_sha256.json'), encoding='utf-8') as f:
        want = json.load(f)['sha256']
    man = _man()
    changed = {f for n in E.NAMES for f in man[n]['files']}
    have = sorted(f[:-4] for f in os.listdir(V6) if f.endswith('.wav'))
    added = {f for s in man.values() if s['origin'] in ('s5_synth', 'n1_synth', 'w3_synth', 'n2_synth', 'b1_synth') or s['origin'].startswith('z2_') for f in s['files']}   # Z2: N-00 소리 다시 만듦·새 사건   # S5·N1 N-00 전용 소리, W3 증강 소리는 새로 더한 파일
    assert sorted(set(have) - changed - added) == sorted(want)
    for f, h in want.items():
        with open(os.path.join(V6, f + '.wav'), 'rb') as w:
            assert hashlib.sha256(w.read()).hexdigest() == h, f


def test_e4_names_changed_and_e3_copy_is_kept_for_v():
    import make_sfx_e4 as E
    import sfx_mode
    man, e3 = _man(), _man(E3)
    assert set(E.NAMES) == set(e3)
    for n in E.NAMES:
        assert man[n]['origin'] in ('elevenlabs_e4', 'e4_synth'), n
        for f in e3[n]['files']:
            with open(os.path.join(E3, f + '.wav'), 'rb') as a:
                old = a.read()
            p = os.path.join(V6, f + '.wav')
            assert os.path.exists(p) and open(p, 'rb').read() != old, f
    assert man['charge_start']['origin'] == man['orb_absorb']['origin'] == 'e4_synth'
    total = sum(os.path.getsize(os.path.join(E3, f)) for f in os.listdir(E3))
    assert total < 4 * 1024 * 1024, total
    assert config.SFX_CHAIN['v6e3'] == ('sfx_v6_e3', 'sfx_v6', 'sfx_v5')
    sfx_mode.listen = None
    for n in ('shot', 'ult_ki_lance', 'impact_pipe', 'charge_full', 'orb_absorb'):
        assert sfx_mode.listen_order(n)[:2] == ['v6', 'v6e3'], n
    assert sfx_mode.listen_order('ult_final_chain')[:3] == ['v6', 'v6e3', 'v6e2']     # 사슬 궁극기는 E2판도 따로
    assert sfx_mode.listen_order('punch_1')[:2] == ['v6', 'v5']                        # E4가 안 바꾼 소리는 E3판이 같은 파일
    # E3판은 그때 배율로 듣는다
    assert abs(assets.sfx_gain('ult_final_chain', 'v6e3') - config.SFX_V6_LEVEL * 1.4) < 1e-9
    assert abs(assets.sfx_gain('shot', 'v6e3') - config.SFX_V6_LEVEL * 1.0) < 1e-9


def test_pistol_shot_is_heavier_but_short():
    for n in ('shot', 'shot_v2', 'shot_v3', 'shot_fade', 'shot_awake', 'shot_critical'):
        m, old = _m(V6, n), _m(E3, n)
        assert m['front'] >= -3.0, (n, m)                                   # 날카로운 앞소리가 맨 앞
        assert 0.2 <= m['length'] <= 0.3, (n, m)                           # 자주 쏘는 소리: 꼬리 포함 0.3초 안
        assert m['sub'] + m['lowmid'] >= 0.7 and m['sub'] >= old['sub'] + 0.05, (n, m, old)   # 두꺼운 몸통 + 저음 붐
    for n in ('shot', 'shot_awake', 'shot_critical', 'shot_big'):
        d = _play(V6, n) - _play(E3, n)
        assert 1.0 <= d <= 4.0, (n, d)                                     # 조금 크게 (연사 피로 때문에 4dB 안)
    man = _man()
    assert sum('sfx_src/elevenlabs/shot__' in s for s in man['shot']['sources']) == 3   # 합격한 사용자 원본 크랙 셋을 얼굴로


def test_ki_lance_has_a_big_front_and_is_much_bigger():
    m, old = _m(V6, 'ult_ki_lance'), _m(E3, 'ult_ki_lance')
    assert m['front'] >= -1.5, m                                           # 큰 크랙 + 붐이 맨 앞에 동시에
    assert m['length'] >= 1.5 and m['length'] > old['length'] + 0.5, m      # 긴 꼬리
    assert _play(V6, 'ult_ki_lance') >= _play(E3, 'ult_ki_lance') + 3.0
    assert m['sub'] <= 0.75 and m['mid'] + m['high'] >= 0.15, m             # 작은 스피커에서도 (찢어지는 굉음·파열음)


def test_chain_and_pipe_ultimates_are_bigger_and_not_only_sub():
    import make_sfx_e4 as E
    for n in E.GROUPS[3][1] + E.GROUPS[5][1]:
        m = _m(V6, n)
        assert _play(V6, n) >= _play(E3, n) + 0.5, n
        assert m['sub'] <= 0.75, (n, m)                                    # E3판은 0.8~0.89 (얼굴이 묻혔다)
    for n in ('ult_cast_chain', 'ult_final_chain', 'ult_cast_pipe', 'ult_final_pipe'):
        assert _m(V6, n)['length'] >= 1.9, n
    for n in ('ult_chain_volley', 'pipe_ult_blink', 'pipe_ult_blink_v2', 'pipe_ult_blink_v3', 'ult_final_chain', 'ult_final_pipe'):
        assert _m(V6, n)['front'] >= -6.0, (n, _m(V6, n))                    # 연달아 날 때·마무리: 앞이 또렷 (E3 -20, -8)


def test_pipe_basic_hits_have_a_metal_front_and_swings_are_bigger():
    for n in ('impact_pipe', 'impact_pipe_v2', 'impact_pipe_v3', 'impact_pipe_heavy'):
        m, old = _m(V6, n), _m(E3, n)
        assert m['front'] >= -4.0 and old['front'] <= -15.0, (n, m, old)   # 맞는 순간 '깡' (E3판은 앞 10ms가 -19~-27dB)
        assert m['mid'] >= old['mid'] - 0.02 and m['mid'] / m['sub'] > old['mid'] / old['sub'], (n, m, old)   # 쇳소리 중역이 저음에 견줘 늘었다
        assert _play(V6, n) >= _play(E3, n) + 1.0, n
    for n in ('swing_1', 'swing_2', 'swing_3'):
        assert _play(V6, n) >= _play(E3, n) + 1.0, n
        assert _m(V6, n)['sub'] + _m(V6, n)['lowmid'] >= 0.75, n            # 쇠파이프의 묵직한 바람


def test_charge_rises_and_full_is_a_short_clear_ding():
    import numpy as np
    import sfx_metrics as M
    import make_sfx_e4 as E
    x = M.read_wav(os.path.join(V6, 'charge_start.wav'))[0]
    assert abs(len(x) / M.RATE - config.CHARGE_TIME) < 0.01
    a, b = x[:len(x) // 3], x[len(x) * 2 // 3:]
    assert 20 * math.log10(np.sqrt((b ** 2).mean()) / np.sqrt((a ** 2).mean())) >= 4.0      # 차오를수록 커진다
    assert M.measure(b)['centroid'] > M.measure(a)['centroid'] * 1.3                           # 차오를수록 높아진다
    m = _m(V6, 'charge_full')
    assert m['length'] <= 0.5 and m['front'] >= -1.0 and 1000 <= m['pitch'] <= 4000, m
    for n in ('charge_start', 'charge_full'):
        old = M.read_wav(os.path.join(E3, n + '.wav'))[0]
        assert M.spectrum_distance(M.read_wav(os.path.join(V6, n + '.wav'))[0], old) > 3.0, n   # 지금과 확실히 다른 소리
    assert all(s.startswith('code:tools/make_sfx_e4.py') for s in _man()['charge_start']['sources'])
    assert E.GAIN['charge_full'] == 1.0


def test_orb_absorb_is_soft_and_varies_in_pitch():
    import sfx_metrics as M
    pitches = []
    for f in ('orb_absorb', 'orb_absorb_v2', 'orb_absorb_v3', 'orb_swoop'):
        m = _m(V6, f)
        assert m['high'] <= 0.1 and m['length'] <= 0.3, (f, m)            # 많이 겹쳐도 피로하지 않게 (E3판은 4kHz 위 94~100%)
        old = M.read_wav(os.path.join(E3, f + '.wav'))[0]
        assert M.spectrum_distance(M.read_wav(os.path.join(V6, f + '.wav'))[0], old) > 3.0, f
        if f != 'orb_swoop':
            pitches.append(m['pitch'])
    assert len({round(p / 20) for p in pitches}) == 3, pitches              # 변주마다 음 높이가 다르다
    for n in ('orb_absorb', 'orb_swoop'):
        assert _play(V6, n) <= _play(E3, n) + 3.0, n                        # 크게 하지 않는다


def test_gains_match_the_tool_and_stay_under_the_cap():
    import make_sfx_e3
    import make_sfx_e4 as E
    assert config.SFX_GAIN_V6_E3 == make_sfx_e3.GAIN                       # E3판 비교는 그때 배율
    for n in E.NAMES:
        assert config.SFX_GAIN_V6.get(n, 1.0) == E.GAIN[n], n
    for n, g in config.SFX_GAIN_V6.items():
        assert config.SFX_VOLUME * config.SFX_V6_LEVEL * g <= 128, n
    for n, g in config.SFX_GAIN_V6_E3.items():
        if n not in E.NAMES:
            assert config.SFX_GAIN_V6[n] == g, n                            # E4가 안 바꾼 소리의 배율은 그대로


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
