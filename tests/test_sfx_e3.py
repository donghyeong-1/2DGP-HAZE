"""E3 효과음 다시 만들기 (2026-11-30). 사용자: "권총은 합격, 파이프랑 건틀릿 기본공격은 합격 나머지는 불합격이다.
사슬 기본공격은 ... 목걸이 체인 흔들리는 소리가 난다. 다른 무기들 대쉬 공격도 너무 작고, 타격감도 안좋고 궁극기도 너무 웅장하지도 않고
전체적으로 문제가 있음. 다시 제작바람". 창·오디오 없이: python tests/test_sfx_e3.py

- 지킨 소리(쌍권총 전부, 철파이프·건틀릿 평타와 명중, 그 사건에 겹쳐 나는 공통 소리)는 E2 커밋(b0d53e30) 파일과 바이트가 같다.
- 쌍권총과 같이 쓰던 공통 소리(궁극기 시전 ult_cast, 처형 둘째 일격 impact_enh2)는 철파이프·건틀릿·사슬만 새 이름으로 나눴다.
  쌍권총과 예전 묶음은 공통 소리 그대로.
- 사슬 소리는 목걸이 짤랑이 아니다: 4kHz 위가 합격 소리 수준(<=0.2), 1kHz 아래가 많다. E2판은 4kHz 위가 0.7 넘었다.
- 대시 공격·처형·궁극기는 E2판보다 게임 안에서 크다(재생 크기 = 파일 크기 + 배율).
- 궁극기 마무리·시전은 길고(1.5초 넘음) 꼬리가 있다.
- E2판은 assets/sfx_v6_e2에 남아 효과음 듣기 V로 비교한다. 원본 기록에 키가 없다.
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
E2 = os.path.join(ROOT, 'assets', 'sfx_v6_e2')
CHAIN_BASIC = ('chain_swing_1', 'chain_swing_2', 'chain_swing_3', 'chain_swing_air', 'chain_crack', 'chain_crack_ground',
               'chain_cinch', 'chain_latch', 'chain_latch_heavy', 'chain_throw')
DASH = ('swing_dash', 'impact_pipe_dash', 'gauntlet_rush', 'gauntlet_burst', 'chain_sweep', 'chain_reel', 'exec_pipe_clang',
        'exec_gauntlet_uppercut', 'exec_chain_cinch')
ULT = ('ult_final_pipe', 'ult_final_gauntlet', 'ult_final_chain', 'ult_gauntlet_punch', 'ult_chain_release')


def _man():
    with open(os.path.join(V6, 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)['sounds']


def _play_db(path, name):
    import sfx_metrics as M
    return M.measure_file(path)['loud_db'] + 20 * math.log10(assets.sfx_gain(name, 'v6e2' if 'sfx_v6_e2' in path else 'v6'))


def test_kept_sounds_are_byte_identical_to_e2():
    import make_sfx_e3 as E
    with open(os.path.join(HERE, 'e3_keep_sha256.json'), encoding='utf-8') as f:
        want = json.load(f)['sha256']
    man = _man()
    import make_sfx_e4                                                     # E4(11/30)가 보완한 이름은 tests/test_sfx_e4.py가 지킨다
    e4 = set(make_sfx_e4.NAMES)
    files = [f for n in E.KEEP if n not in e4 for f in man[n]['files']]
    with open(os.path.join(ROOT, 'assets', 'sfx_v6_e3', 'MANIFEST.json'), encoding='utf-8') as h:
        e3 = json.load(h)['sounds']
    assert sorted(files + [f for n in E.KEEP if n in e4 for f in e3[n]['files']]) == sorted(want)
    for f in files:
        with open(os.path.join(V6, f + '.wav'), 'rb') as h:
            assert hashlib.sha256(h.read()).hexdigest() == want[f], f
    for n in ('shot', 'impact_pistol', 'ult_ki_lance', 'ult_final_pistol', 'exec_pistol_pop', 'pistol_reload', 'swing_1',
              'swing_2', 'swing_3', 'impact_pipe', 'impact_pipe_heavy', 'punch_1', 'punch_2', 'punch_3', 'impact_gauntlet'):
        assert n in E.KEEP, n                                              # 사용자가 합격이라 한 것
    assert not man['shot']['origin'].startswith('elevenlabs_e3')


def test_remade_sounds_are_e3_and_e2_copy_is_kept_for_v():
    import make_sfx_e3 as E
    man = _man()
    remade = [n for n, s in man.items() if s['origin'].startswith('elevenlabs_e3')
              or s.get('e3_origin', '').startswith('elevenlabs_e3')]   # E4가 E3판 위에 겹쳐 보완한 것도 E3에서 다시 만든 이름
    assert len(remade) >= 100, len(remade)
    for n in E.P1 + E.P2 + E.P3:                                           # 사용자 지시 1~3번은 모두 다시 만들었다
        assert man[n]['origin'].startswith(('elevenlabs_e3', 'elevenlabs_e4')), n   # E4: 사슬·철파이프 궁극기는 E3판 위에 보완
    with open(os.path.join(E2, 'MANIFEST.json'), encoding='utf-8') as f:
        e2 = json.load(f)['sounds']
    for n in remade:
        if n in E.NEW:
            continue
        assert n in e2, n
        for f in e2[n]['files']:
            assert os.path.exists(os.path.join(E2, f + '.wav')), f
    assert config.SFX_CHAIN['v6e2'] == ('sfx_v6_e2', 'sfx_v6', 'sfx_v5')
    import sfx_mode
    sfx_mode.listen = None
    assert sfx_mode.listen_order('chain_crack')[:2] == ['v6', 'v6e2']
    assert sfx_mode.listen_order('impact_pipe')[:3] == ['v6', 'v6e3', 'v5']   # 지킨 소리는 E2판이 같은 파일이라 건너뛴다 (E4: 보완 전 E3판이 둘째)
    total = sum(os.path.getsize(os.path.join(E2, f)) for f in os.listdir(E2))
    assert total < 8 * 1024 * 1024, total                                  # 다시 만든 이름만 (지킨 것은 남기지 않는다)


def test_chain_is_heavy_not_a_necklace():
    import make_sfx_e3 as E
    import sfx_metrics as M
    for n in CHAIN_BASIC:
        new = E.weight_metrics(M.read_wav(os.path.join(V6, n + '.wav'))[0])
        old = E.weight_metrics(M.read_wav(os.path.join(E2, n + '.wav'))[0])
        assert new['high'] <= 0.2 and new['weight'] >= 0.45, (n, new)      # 합격한 impact_gauntlet h0.11 w0.47
        if old['high'] > 0.3:                                              # E2판은 대부분 4kHz 위가 0.4~0.98 (latch_heavy만 원래 묵직)
            assert new['high'] < old['high'] - 0.2, (n, new, old)


def test_dash_execution_and_ultimates_are_louder_and_ultimates_are_long():
    import sfx_metrics as M
    for n in DASH + ULT:
        new = _play_db(os.path.join(V6, n + '.wav'), n)
        old = _play_db(os.path.join(E2, n + '.wav'), n)
        assert new >= old + 1.0, (n, new, old)
    for n in ('ult_final_pipe', 'ult_final_gauntlet', 'ult_final_chain', 'ult_cast_pipe', 'ult_cast_gauntlet', 'ult_cast_chain'):
        m = M.measure_file(os.path.join(V6, n + '.wav'))
        assert m['length'] >= 1.5, (n, m['length'])
    hit = _play_db(os.path.join(V6, 'impact_pipe.wav'), 'impact_pipe')    # 합격한 평타 명중보다 대시 명중이 크다
    assert _play_db(os.path.join(V6, 'impact_pipe_dash.wav'), 'impact_pipe_dash') > hit + 1.0


def test_shared_sounds_split_so_pistol_keeps_its_own():
    import test_sfx_v5
    for w in ('pipe', 'gauntlet', 'chain'):
        assert test_sfx_v5._played('v6', lambda: assets.play_new(f'ult_cast_{w}', 'ult_cast')) == [f'ult_cast_{w}']
        assert test_sfx_v5._played('v6', lambda: assets.play_new(f'exec_hit_{w}', 'impact_enh2')) == [f'exec_hit_{w}']
        assert test_sfx_v5._played('v5', lambda: assets.play_new(f'ult_cast_{w}', 'ult_cast')) == ['ult_cast']
    assert test_sfx_v5._played('v6', lambda: assets.play_new('ult_cast_pistol', 'ult_cast')) == ['ult_cast']
    assert test_sfx_v5._played('v6', lambda: assets.play_new('exec_hit_pistol', 'impact_enh2')) == ['impact_enh2']
    src = open(os.path.join(ROOT, 'src', 'weapon.py'), encoding='utf-8').read()
    assert "play_new(f'ult_cast_{self.weapon.weapon_id}', 'ult_cast')" in src
    assert "play_new(f'exec_hit_{w.weapon_id}', 'impact_enh2')" in src


def test_gains_stay_under_the_mixer_cap():
    for n, g in config.SFX_GAIN_V6.items():
        assert config.SFX_VOLUME * config.SFX_V6_LEVEL * g <= 128, n


def test_e3_log_has_no_key():
    log = os.path.join(ROOT, 'assets', 'sfx_src', 'elevenlabs_e3', 'LOG.md')
    text = open(log, encoding='utf-8').read()
    assert 'sk_' not in text and 'xi-api-key' not in text
    assert '크레딧' in text


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
