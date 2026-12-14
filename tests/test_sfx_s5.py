"""S5 최종 보스 N-00 원형 전용 효과음 (2026-12-10, 사용자 "최종보스 스킬 효과음 제작하기"). 창·오디오 없이:
python tests/test_sfx_s5.py

- N-00은 주인공·아크의 소리를 빌려 썼다. S5는 전용 이름 origin_*을 v6 폴더(assets/sfx_v6)에 더한다(tools/make_sfx_s5.py, 코드 합성:
  ElevenLabs 크레딧이 0이었다). 빌려 쓰던 원래 소리는 바이트 하나 바꾸지 않는다(tests/s5_keep_sha256.json = S5 전 v6 파일 전부).
- 게임은 assets.play_new('origin_…', '빌린 소리')로 부른다: v6에서는 전용 소리, 다른 묶음에서는 예전에 빌리던 소리 그대로.
- 자주 나는 소리는 변주 셋, 한꺼번에 여러 번 나면 config.SFX_LIMIT로 거른다(겹쳐 깨지지 않게).
- 길이는 그림의 박자에 맞춘다: 돌아와 꽂힘 0.315초, 대검 떨어짐 = 떨어지는 시간, 예고는 예고 시간 안, 모으기 = 터지기 전까지.
"""
import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import config  # noqa: E402
import assets  # noqa: E402

V6 = os.path.join(ROOT, 'assets', 'sfx_v6')
O = config.ORIGIN


def _manifest():
    with open(os.path.join(V6, 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)['sounds']


def _calls():
    """src/origin*.py의 play_new 호출: [(새 이름, 빌린 소리 또는 None)]."""
    out = []
    for f in ('origin.py', 'origin_allies.py', 'origin_hazards.py'):
        text = open(os.path.join(ROOT, 'src', f), encoding='utf-8').read()
        out += [(a, b or None) for a, b in re.findall(r"play_new\('(origin_[a-z_]+)'(?:, '([a-z0-9_]+)')?\)", text)]
    return out


def _read(name):
    import sfx_metrics as M
    return M.read_wav(os.path.join(V6, name + '.wav'))[0]


def _play_db(name):
    import sfx_metrics as M
    return M.measure_file(assets.sfx_path(name, 'v6'))['loud_db'] + 20 * math.log10(assets.sfx_gain(name, 'v6'))


def test_borrowed_and_all_old_v6_files_are_byte_identical():
    with open(os.path.join(HERE, 's5_keep_sha256.json'), encoding='utf-8') as f:
        keep = json.load(f)['files']
    assert len(keep) >= 285
    for name, sha in keep.items():
        with open(os.path.join(V6, name), 'rb') as fh:
            assert hashlib.sha256(fh.read()).hexdigest() == sha, name
    for _new, old in _calls():
        if old:
            assert old + '.wav' in keep or old + '.wav' in os.listdir(os.path.join(ROOT, 'assets', 'sfx_v5')), old


def test_every_origin_call_has_its_own_v6_file_and_manifest_entry():
    import make_sfx_s5 as S
    man = _manifest()
    calls = _calls()
    names = {n for n, _ in calls}
    assert len(names) >= 30, sorted(names)
    assert names == set(S.SOUNDS), sorted(names ^ set(S.SOUNDS))           # 만든 것은 모두 게임이 부른다
    for n in names:
        assert assets.has_own(n, 'v6'), n
        s = man[n]
        if s['origin'].startswith('z2_'):                                  # Z2 (12/14): 녹음 재료·ElevenLabs 층으로 다시 만듦 (tests/test_sfx_z2.py)
            assert s['sources'][-1] == 'code:tools/make_sfx_z2.py#' + n and s['s5_origin'] == 's5_synth', n
        else:
            assert s['origin'] == 's5_synth' and s['sources'] == ['code:tools/make_sfx_s5.py#' + n], n
        assert s['files'] == S.file_names(n), n
    for n, old in calls:                                                   # 빌린 소리는 표(MANIFEST borrowed)와 같다
        assert man[n]['borrowed'] in ((old,) if old else ('(없음)',)) or old in man[n]['borrowed'], (n, old, man[n]['borrowed'])


def test_old_sets_keep_the_borrowed_sound():
    import test_sfx_v5
    for n, old in _calls():
        for s in ('v5', 'v1', 'v4'):
            assert not assets.has_own(n, s), (n, s)
        got = test_sfx_v5._played('v5', lambda: assets.play_new(n, old) if old else assets.play_new(n))
        assert got == ([old] if old else []), (n, got)
        got = test_sfx_v5._played('v6', lambda: assets.play_new(n, old) if old else assets.play_new(n))
        assert got == [n], (n, got)


def test_frequent_sounds_have_three_different_variants():
    import sfx_metrics as M
    for n in config.SFX_VARIANTS_S5:
        files = [n, n + '_v2', n + '_v3']
        xs = [_read(f) for f in files]
        for i in range(3):
            for j in range(i + 1, 3):
                assert M.spectrum_distance(xs[i], xs[j]) > 0.15, (n, i, j)
        old = assets._variant_turn.pop(n, None)
        try:
            assert [assets.variant_of(n) for _ in range(4)] == files + [n]     # 차례로 돈다
        finally:
            assets._variant_turn.pop(n, None)
            if old is not None:
                assets._variant_turn[n] = old
    for n in ('origin_blade_fly', 'origin_blade_hit', 'origin_blade_stick', 'origin_meteor', 'origin_guard_block'):
        assert n in config.SFX_VARIANTS_S5, n


def test_limit_stops_six_blades_from_stacking():
    clock = [0.0]
    old_clock, old_recent, old_enabled, old_sound = assets.sfx_clock, dict(assets._recent), config.SOUND_ENABLED, assets.sound
    played = []

    class Fake:
        def __init__(self, n):
            self.n = n

        def set_volume(self, v):
            pass

        def play(self):
            played.append((clock[0], self.n))
    try:
        assets.sfx_clock = lambda: clock[0]
        assets._recent.clear()
        config.SOUND_ENABLED = True
        assets.sound = lambda name, sfx_set=None: Fake(name)
        for _ in range(6):                                                 # 여섯 자루가 한 프레임에
            assets.play_sound('origin_blade_fly')
        assert len(played) == 1, played
        played.clear()
        clock[0] = 10.0
        for k in range(6):                                                 # 검 비: 0.09초 간격 여섯
            clock[0] = 10.0 + 0.09 * k
            assets.play_sound('origin_blade_stick')
        assert 3 <= len(played) <= 5, played
        assert all(b - a >= 0.07 - 1e-9 for (a, _), (b, _) in zip(played, played[1:]))
        played.clear()
        for k in range(5):                                                 # 결정 낙하: 0.16초 간격 다섯 -> 창 0.45초 안 셋까지
            clock[0] = 20.0 + 0.16 * k
            assets.play_sound('origin_meteor')
        assert len(played) >= 4, played
        played.clear()
        assets.play_sound('impact_pipe')                                   # 표에 없는 소리는 거르지 않는다
        assets.play_sound('impact_pipe')
        assert len(played) == 2
    finally:
        assets.sfx_clock, config.SOUND_ENABLED, assets.sound = old_clock, old_enabled, old_sound
        assets._recent.clear()
        assets._recent.update(old_recent)
    for n in config.SFX_LIMIT:
        assert n in _manifest(), n


def _env(x, win=0.005):
    h = int(44100 * win)
    k = len(x) // h
    return np.sqrt((x[:k * h].reshape(k, h) ** 2).mean(axis=1))


def test_lengths_follow_the_picture_timing():
    import sfx_metrics as M
    man = _manifest()
    length = {n: man[n]['length'] for n in man if n.startswith('origin_')}
    p3 = O['windup_mult'][3]
    assert length['origin_great_warn'] <= O['great_warn'] * p3 + 1e-6          # 대검 예고(3페이즈 1.34초) 안에 끝난다
    fall = (1250 + 30) / O['great_speed']                                       # GreatBlade: 바닥 + 1250에서 바닥 - 30까지
    assert abs(length['origin_great_fall'] - fall) < 0.01, (length['origin_great_fall'], fall)
    assert abs(length['origin_burst_charge'] - O['burst_warn']) < 1e-6          # 모으기 = 터지기 전까지
    assert length['origin_appear'] <= O['fan_appear'] * min(O['windup_mult'].values()) + 1e-6   # 나타나서 베기 전에 끝
    assert length['origin_ally_windup'] <= min(config.ENEMY_STATS['origin_' + k]['windup'] for k in 'abcd')
    assert length['origin_guard'] <= O['guard_time'] + 1e-6
    assert length['origin_absorb_stream'] <= O['absorb_time'] + 1e-6
    env = _env(_read('origin_volley_back'))                                     # 돌아와 꽂히는 '착'이 돌아오는 시간 끝에
    k = int(np.argmax(env[40:])) + 40
    assert abs(k * 0.005 - O['volley_back']) < 0.02, k * 0.005
    for n in ('origin_great_fall', 'origin_burst_charge'):                       # 닿기 직전이 크고 끝에서 바로 닫힌다
        e = _env(_read(n))
        assert e[-12:-2].max() > 0.6 * e.max() or e[-30:-2].max() > 0.6 * e.max(), n
    for n in man:                                                                # 닿는 소리는 앞 무음 없이
        if n.startswith('origin_') and man[n]['group'] in ('impact', 'material'):
            for f in man[n]['files']:
                assert M.measure(_read(f))['lead_ms'] <= 1.0, f


def test_n00_sounds_are_one_family_and_differ_from_the_hero():
    import make_sfx_e4 as E4
    burst, hero = E4.metrics(_read('origin_burst')), E4.metrics(_read('overload'))
    assert burst['mid'] + burst['high'] > hero['mid'] + hero['high'] + 0.15, (burst, hero)    # 높은 결정 울림·파편으로 갈린다
    hero = _play_db('impact_pipe')
    for n in ('origin_blade_fly', 'origin_blade_hit', 'origin_blade_stick', 'origin_volley_out', 'origin_guard_block',
              'origin_bolt_pop', 'origin_ally_throw', 'origin_pillar_break'):
        assert _play_db(n) < hero - 3, n                                       # 자주 나는 N-00 소리는 주인공 타격보다 3dB 넘게 작다
    for n in ('origin_chunk_land', 'origin_meteor'):
        assert _play_db(n) < hero - 1, n                                       # 떨어져 부딪는 큰 소리도 주인공 타격보다는 작다
    for n, s in _manifest().items():
        if not n.startswith('origin_'):
            continue
        for f in s['files']:
            m = E4.metrics(_read(f))
            assert m['sub'] < 0.75, (f, m['sub'])                                  # 작은 스피커에서도 얼굴이 들린다
            assert m['high'] < 0.8, (f, m['high'])                                 # 짤랑(고역 쏠림)이 아니다


def test_tool_is_offline_and_prompts_are_recorded():
    tool = open(os.path.join(ROOT, 'tools', 'make_sfx_s5.py'), encoding='utf-8').read().lower()
    for b in ('urllib', 'requests', 'http', 'api_key', 'xi-api-key'):
        assert b not in tool, b
    import csv
    with open(os.path.join(ROOT, 'docs', 'elevenlabs', 'prompts_s5.csv'), encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    import make_sfx_s5 as S
    assert {r['name'] for r in rows} <= set(S.SOUNDS) | {'origin_volley_dock'}


def test_sfx_room_lists_n00_and_credits_count():
    import sfx_mode
    sfx_mode._catalog = None
    cats = dict(sfx_mode.catalog())
    assert 'N-00 원형' in cats and 'origin_fan' in cats['N-00 원형'], list(cats)
    sfx_mode._catalog = None
    import credits_mode
    text = ' '.join(t for _, t in credits_mode.CREDITS)
    assert 'n1_qi_slash' in cats['N-00 원형'], cats['N-00 원형']   # N1: 궁극기·검기 소리도 같은 묶음
    assert 'n2_burst' in cats['N-00 원형'], cats['N-00 원형']      # N2: 눈 띠·페이즈·폭발 소리도 같은 묶음
    assert '효과음 291종' in text                                  # 244 + N1 n1_* 5종 + W3 mut_* 16종 + N2 n2_* 4종 + B1 b1_* 9종 + Z2 z2_* 10종 + Z2-fix door_* 3종


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
