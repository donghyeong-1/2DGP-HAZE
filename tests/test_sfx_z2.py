"""Z2 (2026-12-14) 최종 보스 N-00 싸움 효과음 다시 만들기. 창·오디오 없이: python tests/test_sfx_z2.py

사용자(12/14): "효과음, 그리고 배경음악 작업 진행하자. 최종 보스전 효과음이랑 배경음악 너무 빈약함."
- 예전 N-00 소리(S5·N1·N2, 코드 합성)는 이름 그대로 내용만 바꿨다(tools/make_sfx_z2.py): 몸통은 lumina-sfx 녹음 재료와
  E3 ElevenLabs 층. 예전 판은 assets/sfx_v6_s5에 남아 효과음 듣기 V로 비교한다(config.SFX_CHAIN['v6s5']).
- 소리가 없던 사건은 z2_* 새 이름: 게임이 부르는 이름은 모두 파일·묶음 표가 있고, 만든 새 이름은 모두 게임이 부른다.
- 자주 나는 새 소리는 변주 셋 + 소리 수 제한. 검 감옥의 맞물림은 파일 0.1초(모여들기 시작에 부른다).
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'z2'))

import numpy as np  # noqa: E402

import config  # noqa: E402
import assets  # noqa: E402

V6 = os.path.join(ROOT, 'assets', 'sfx_v6')
OLD = os.path.join(ROOT, 'assets', 'sfx_v6_s5')
SRC_FILES = ('origin.py', 'origin_allies.py', 'origin_hazards.py', 'n2_fx.py', 'boss_intro.py')
Z2_ORIGINS = ('z2_mix', 'z2_lumina', 'z2_elevenlabs', 'z2_synth')


def _man(folder=V6):
    with open(os.path.join(folder, 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)


def _calls():
    """N-00 코드의 play_new 첫 인자 (origin_*·n1_*·n2_*·z2_*)."""
    out = set()
    for f in SRC_FILES:
        text = open(os.path.join(ROOT, 'src', f), encoding='utf-8').read()
        out |= set(re.findall(r"play_new\('((?:origin|n1|n2|z2)_[a-z0-9_]+)'", text))
        if "'n2_cutin_short'" in text:                                       # n2_fx: play_new('n2_cutin' if full else 'n2_cutin_short')
            out.add('n2_cutin_short')
    stage = open(os.path.join(ROOT, 'src', 'stage.py'), encoding='utf-8').read()     # Z2-fix: 문 소리는 stage가 부른다
    out |= set(re.findall(r"'(z2_door_[a-z_]+)'", stage))
    return out


def _read(path):
    import sfx_metrics as M
    return M.read_wav(path)[0]


def test_rebuilt_names_keep_their_names_and_old_copy_is_kept():
    import make_sfx_z2 as Z
    doc = _man()
    man, old = doc['sounds'], _man(OLD)['sounds']
    rebuilt = [n for n in doc['z2_names'] if not Z.SOUNDS[n]['new']]
    assert len(rebuilt) >= 43, rebuilt                                          # 묶음 1 검 9종 + 묶음 2 큰 순간 16종 + 묶음 3 나머지 18종 (N-00 소리 전부)
    for n in rebuilt:
        e = man[n]
        assert e['origin'] in Z2_ORIGINS and e['s5_origin'] in ('s5_synth', 'n1_synth', 'n2_synth', 'b1_synth'), n
        assert e['sources'][-1] == 'code:tools/make_sfx_z2.py#' + n, n
        assert any(s.startswith(('assets/sfx_src/lumina_z2/', 'assets/sfx_src/elevenlabs_e3/')) for s in e['sources']), n
        assert old[n]['files'] == e['files'], n                              # 이름·변주 수 그대로 (코드가 안 바뀐다)
        for f in e['files']:
            a, b = open(os.path.join(V6, f + '.wav'), 'rb').read(), open(os.path.join(OLD, f + '.wav'), 'rb').read()
            assert a != b, f
        assert old[n]['origin'] == e['s5_origin'], n
    assert config.SFX_CHAIN['v6s5'] == ('sfx_v6_s5', 'sfx_v6', 'sfx_v5')
    for f in os.listdir(OLD):                                                 # 남긴 것은 N-00 소리뿐
        assert f == 'MANIFEST.json' or re.sub(r'(_v\d)?\.wav$', '', f) in rebuilt, f


def test_every_n00_call_has_a_file_and_every_new_name_is_called():
    import make_sfx_z2 as Z
    man = _man()['sounds']
    calls = _calls()
    for n in calls:
        assert n in man and assets.has_own(n, 'v6'), n
        for f in man[n]['files']:
            assert os.path.exists(os.path.join(V6, f + '.wav')), f
    new = {n for n, s in Z.SOUNDS.items() if s['new']}
    assert new <= calls, sorted(new - calls)                                    # 만든 새 소리는 모두 게임이 부른다
    assert len(new) >= 10, new
    for n in new:
        assert man[n]['origin'] in Z2_ORIGINS, n


def test_old_sets_stay_as_before():
    import test_sfx_v5
    got = test_sfx_v5._played('v5', lambda: assets.play_new('z2_hurt', 'hit_boss_crystal'))
    assert got == ['hit_boss_crystal'], got                                     # 예전 묶음·다른 보스는 그대로
    got = test_sfx_v5._played('v6', lambda: assets.play_new('z2_hurt', 'hit_boss_crystal'))
    assert got and got[0].startswith('z2_hurt'), got
    for n in ('z2_blade_return', 'z2_blade_dock', 'z2_blade_pull', 'z2_hero_cut', 'z2_blade_hum', 'z2_phase_burst',
              'z2_room_quake', 'z2_scorch', 'z2_descend'):
        assert test_sfx_v5._played('v5', lambda n=n: assets.play_new(n)) == [], n   # 예전 묶음에서는 조용히 (예전처럼)
    src = open(os.path.join(ROOT, 'src', 'gatekeeper.py'), encoding='utf-8').read() + open(
        os.path.join(ROOT, 'src', 'ark.py'), encoding='utf-8').read()
    assert 'z2_' not in src                                                     # 다른 보스의 소리는 건드리지 않았다


def test_frequent_new_sounds_vary_and_are_limited():
    import sfx_metrics as M
    import make_sfx_z2 as Z
    for n, s in Z.SOUNDS.items():
        if s['variants'] == 3:
            assert n in config.SFX_VARIANTS_S5 or config.SFX_VARIANTS_Z2.get(n) == 3, n
            xs = [_read(os.path.join(V6, f + '.wav')) for f in Z.file_names(n)]
            for i in range(3):
                for j in range(i + 1, 3):
                    assert M.spectrum_distance(xs[i], xs[j]) > 0.15, (n, i, j)
    for n in ('z2_hurt', 'z2_blade_pull', 'z2_blade_return', 'z2_blade_dock', 'z2_blade_hum', 'z2_hero_cut',
              'z2_room_quake', 'z2_scorch'):
        assert n in config.SFX_LIMIT, n
    for n in config.SFX_LIMIT:
        if n.startswith('z2_'):
            assert n in _man()['sounds'], n


def _env(x, win=0.005):
    h = int(44100 * win)
    k = len(x) // h
    return np.sqrt((x[:k * h].reshape(k, h) ** 2).mean(axis=1))


def test_prison_clash_lands_when_the_blades_meet():
    env = _env(_read(os.path.join(V6, 'origin_prison.wav')))
    k = int(np.argmax(env))
    assert abs(k * 0.005 - 0.1) <= 0.02, k * 0.005                             # 모여드는 0.1초 뒤 맞물림
    text = open(os.path.join(ROOT, 'src', 'origin.py'), encoding='utf-8').read()
    i, j = text.index("pd['converge'] = True"), text.index("pd['closed'] = True")
    assert i < j and "play_new('origin_prison'" in text[i:j] and "play_new('origin_prison'" not in text[j:j + 600]


def test_big_moments_follow_the_picture():
    """묶음 2: 내려옴은 포효(내려옴 끝) 앞에서 닫히고 내려오기 첫 장면에 부른다. 페이즈 전환의 정적(n2_phase)은 터짐(0.8초) 앞에서
    닫히고 터짐 z2_phase_burst는 shift_burst에서. 오버로드 모으기와 빨려 듦은 1.7초 끝이 크다. 큰 한 방은 첫 0.02초부터 세다."""
    man = _man()['sounds']
    O = config.ORIGIN
    assert man['z2_descend']['length'] <= O['intro'] - 0.05
    text = open(os.path.join(ROOT, 'src', 'origin.py'), encoding='utf-8').read()
    i = text.index("if self.intro_left > 0:\n            if self.intro_left >= O['intro']:")
    assert "play_new('z2_descend')" in text[i:i + 200]
    assert man['n2_phase']['length'] <= 0.8 + 1e-6
    fx = open(os.path.join(ROOT, 'src', 'n2_fx.py'), encoding='utf-8').read()
    j = fx.index('def shift_burst')
    assert "play_new('z2_phase_burst')" in fx[j:j + 600]
    for n, fn in (('z2_room_quake', 'def room_hit'), ('z2_scorch', 'def scar')):
        k = fx.index(fn)
        assert f"play_new('{n}')" in fx[k:k + 900], n
    for n in ('origin_burst_charge', 'n1_burst_suck'):
        e = _env(_read(os.path.join(V6, n + '.wav')))
        assert int(np.argmax(e)) * 0.005 > 1.2, n                                 # 터지기 직전이 가장 크다
    for n in ('origin_great_impact', 'origin_burst', 'n2_burst', 'origin_death', 'origin_shatter'):
        e = _env(_read(os.path.join(V6, n + '.wav')))
        assert e[:4].max() >= 0.6 * e.max(), (n, e[:4].max() / e.max())           # 닿는 순간부터 세다 (몸통이 늦게 부풀지 않는다)


def test_big_moments_duck_the_frequent_small_sounds():
    """덕킹: 큰 N-00 순간(config.SFX_DUCK, 초)이 나면 그동안 자주 나는 작은 N-00 소리(config.SFX_DUCKED, 배율)를 줄여 낸다.
    다른 소리(주인공 타격 등)는 그대로. 창이 지나면 원래 크기."""
    now = [10.0]
    old_clock, old_enabled, old_sound = assets.sfx_clock, config.SOUND_ENABLED, assets.sound
    vols = []

    class W:
        def set_volume(self, v):
            vols.append(v)

        def play(self):
            pass
    try:
        assets.sfx_clock = lambda: now[0]
        config.SOUND_ENABLED = True
        assets.sound = lambda name, sfx_set=None: W()
        assets._recent.clear()
        assets._duck.clear()
        assets.play_sound('z2_hurt')
        full = vols[-1]
        assets.play_sound('origin_burst')
        now[0] += 0.1
        assets.play_sound('z2_hurt')
        assert vols[-1] < full * 0.8, (vols[-1], full)                           # 폭발 바로 뒤 피격은 작게
        assets.play_sound('impact_pipe')
        pipe = vols[-1]
        now[0] += config.SFX_DUCK['origin_burst'] + 0.1
        assets.play_sound('z2_hurt')
        assert vols[-1] == full                                                   # 창이 지나면 원래 크기
        assets.play_sound('impact_pipe')
        assert vols[-1] == pipe                                                   # 주인공 소리는 줄이지 않는다
    finally:
        assets.sfx_clock, config.SOUND_ENABLED, assets.sound = old_clock, old_enabled, old_sound
        assets._recent.clear()
        assets._duck.clear()
    for n in list(config.SFX_DUCK) + list(config.SFX_DUCKED):
        assert n in _man()['sounds'], n
    assert all(0.0 < g < 1.0 for g in config.SFX_DUCKED.values())


def test_overload_layers_do_not_stack_into_a_clip():
    """오버로드 폭발은 네 겹이 같은 프레임에 난다(origin_burst + n2_burst + 방 흔들림 + 그을음). 게임 크기로 더해도 -1dBFS 아래.
    대검 충격(+ 바닥 갈라짐 + 방 흔들림), 페이즈 전환(포효 + 정적, 0.8초 뒤 터짐 + 방 흔들림)도."""
    import sfx_metrics as M
    import options

    def at(n):
        g = assets.sfx_gain(n, 'v6')
        return _read(os.path.join(V6, n + '.wav')) * options.volume(config.SFX_VOLUME * g, options.VOLUME_DEFAULT) / 128.0

    for group in ((('origin_burst', 0.0), ('n2_burst', 0.0), ('z2_room_quake', 0.0), ('z2_scorch', 0.0)),
                  (('origin_great_impact', 0.0), ('n1_great_crack', 0.0), ('z2_room_quake', 0.0), ('z2_scorch', 0.0)),
                  (('origin_roar', 0.0), ('n2_phase', 0.0), ('z2_phase_burst', 0.8), ('z2_room_quake', 0.8))):
        buf = np.zeros(int(44100 * 3))
        for n, t in group:
            x = at(n)
            i = int(t * 44100)
            buf[i:i + len(x)] += x
        peak = 20 * np.log10(np.abs(buf).max())
        assert peak <= -1.0, (group[0][0], round(peak, 2))


def test_phase3_qi_with_six_blades_does_not_clip():
    """가장 시끄러운 N-00 순간: 3페이즈 검기. 모음(0.71초) -> 내려찍기(검기 + 그을음 + 방 흔들림) + 여섯 자루가 바닥에 닿음(0.02초 간격)
    + 주인공이 베임 -> 0.32초 뒤 같은 쪽으로 한 번 더. 게임의 재생 길(assets.play_sound: 소리 수 제한 + 덕킹 + 크기)로 내고
    파일을 그 크기로 더해도 -1dBFS 아래."""
    import options
    clock = [0.0]
    old_clock, old_enabled, old_sound = assets.sfx_clock, config.SOUND_ENABLED, assets.sound
    plays = []

    class W:
        def __init__(self, f):
            self.f, self.v = f, 0

        def set_volume(self, v):
            self.v = v

        def play(self):
            plays.append((clock[0], self.f, self.v))
    script = [(0.0, 'n1_qi_charge')]
    for k, t0 in enumerate((0.714, 0.714 + 0.32)):
        script += [(t0, 'n1_qi_slash'), (t0, 'z2_scorch'), (t0, 'z2_room_quake')]
        script += [(t0 + 0.01 + 0.02 * i, 'origin_blade_hit') for i in range(6)]
        script += [(t0 + 0.04, 'z2_hero_cut')]
        script += [(t0 + 0.2 + 0.02 * i, 'z2_blade_return') for i in range(6)]
    try:
        config.SOUND_ENABLED = True
        assets.sfx_clock = lambda: clock[0]
        assets.sound = lambda name, sfx_set=None: W(name)
        assets._recent.clear()
        assets._duck.clear()
        for t, n in sorted(script, key=lambda s: s[0]):
            clock[0] = t
            assets.play_sound(n)
    finally:
        assets.sfx_clock, config.SOUND_ENABLED, assets.sound = old_clock, old_enabled, old_sound
        assets._recent.clear()
        assets._duck.clear()
    buf = np.zeros(44100 * 3)
    for t, f, v in plays:
        x = _read(os.path.join(V6, f + '.wav')) * v / 128.0
        i = int(t * 44100)
        buf[i:i + len(x)] += x
    assert sum(1 for p in plays if p[1].startswith('origin_blade_hit')) <= 6                 # 열둘 가운데 제한이 거른다
    peak = 20 * np.log10(np.abs(buf).max())
    assert peak <= -1.0, round(peak, 2)
    assert options.volume(config.SFX_VOLUME * assets.sfx_gain('n1_qi_slash', 'v6'), options.sfx_level) > 0


def test_new_sounds_are_one_family_and_not_synth_only():
    """몸통이 녹음 재료: 예전 합성판과 스펙트럼이 갈리고(같은 소리로 들리지 않게), 1kHz 아래 몸통이 비지 않고,
    고역 쏠림·저역 쏠림이 없다. 크기는 묶음 기준(목표 ±1.5dB, 최대 -1.2dBFS 아래)."""
    import sfx_metrics as M
    import make_sfx_e4 as E4
    man = _man()['sounds']
    for n in _man()['z2_names']:
        e = man[n]
        for f in e['files']:
            x = _read(os.path.join(V6, f + '.wav'))
            m, q = E4.metrics(x), M.measure(x)
            assert q['peak_db'] <= -1.19 and not q['clip'], (f, q['peak_db'])
            assert abs(q['loud_db'] - e['target']) <= 1.5, (f, q['loud_db'], e['target'])
            assert m['sub'] < 0.75 and m['high'] < 0.6, (f, m)
            assert m['sub'] + m['lowmid'] > 0.15, (f, m)
            if os.path.exists(os.path.join(OLD, f + '.wav')):
                assert M.spectrum_distance(x, _read(os.path.join(OLD, f + '.wav'))) > 1.0, f


def test_tool_is_offline_and_records_the_licence():
    tool = open(os.path.join(ROOT, 'tools', 'make_sfx_z2.py'), encoding='utf-8').read().lower()
    for b in ('urllib', 'requests', 'http', 'xi-api-key', 'elevenlabs_api_key'):
        assert b not in tool, b
    assets_md = open(os.path.join(ROOT, 'docs', 'ASSETS.md'), encoding='utf-8').read()
    assert 'lumina-sfx' in assets_md and 'Lumina Open Game Audio License' in assets_md
    gi = open(os.path.join(ROOT, '.gitignore'), encoding='utf-8').read()
    assert 'assets/sfx_src/lumina_z2/*.wav' in gi                              # 재료 원본은 묶음으로 올리지 않는다(라이선스)


def test_sfx_room_lists_new_names_and_v_goes_to_the_old_synth():
    import sfx_mode
    sfx_mode._catalog = None
    cats = dict(sfx_mode.catalog())
    sfx_mode._catalog = None
    for n in _man()['z2_names']:
        if n.startswith('z2_door'):                                               # Z2-fix: 문 소리는 '문' 종류
            assert n in cats['문'], n
        elif not n.startswith('b1_'):                                           # b1_*은 주인공 무기 소리 (제자리 그대로)
            assert n in cats['N-00 원형'], n
    sfx_mode._order_cache.clear()
    assert sfx_mode.listen_order('origin_fan') == ['v6', 'v6s5']
    assert sfx_mode.listen_order('z2_hurt') == ['v6']
    sfx_mode._order_cache.clear()
    assert abs(assets.sfx_gain('origin_fan', 'v6s5') - config.SFX_V6_LEVEL) < 1e-9



# ======================= Z2-fix (12/15): 문 =======================
def _stage_plays(fn):
    """test_stage의 손으로 짠 배치에서 fn(stage, player)를 돌리며 난 효과음 이름(play_sound 첫 인자)을 모은다."""
    import test_stage as ts
    got = []
    real = assets.play_sound
    assets.play_sound = lambda name: got.append(name)
    try:
        stage, p = ts.make_stage()
        got.clear()
        fn(ts, stage, p, got)
    finally:
        assets.play_sound = real
    return got


def test_door_sounds_follow_the_bars():
    """사용자(12/15) "문 열릴 때 소리도 추가해줘": 방을 깨 창살이 부서지는 프레임에 door_open(보스·관문 방, 그 방을 깨서
    황금방이 열리면 door_open_heavy), 싸울 방에 들어서 문이 잠기는 프레임에 door_close. 같은 소리가 연달아 나지 않는다."""
    def run(ts, stage, p, got):
        ts.go(stage, p, 'R')                                                    # 허브: 들어서면 잠긴다
        assert stage.room.locked and got.count('z2_door_close') == 1, got
        got.clear()
        for _ in range(400):
            ts.kill_all()
            before = stage.room.locked
            stage.update()
            if before and not stage.room.locked:
                break
        assert not stage.room.locked
        assert got.count('z2_door_open') == 1 and 'z2_door_close' not in got, got   # 열리는 바로 그 프레임에 한 번
        got.clear()
        ts.at_door(stage, p, 'L')                                               # 깬 방을 오가도 잠기지 않으니 소리 없음
        ts.at_door(stage, p, 'R')
        assert 'z2_door_close' not in got and 'z2_door_open' not in got, got
    _stage_plays(run)
    src = open(os.path.join(ROOT, 'src', 'stage.py'), encoding='utf-8').read()
    i = src.index('effects.doors_open(self.room)')
    assert "'z2_door_open_heavy' if" in src[i:i + 3000]                            # 보스·관문·황금방은 무겁게
    assert config.SFX_VARIANTS_Z2.get('z2_door_open') == 3 and config.SFX_VARIANTS_Z2.get('z2_door_close') == 3
    assert config.SFX_VARIANTS_Z2.get('z2_door_open_heavy') == 2
    seq = [assets.variant_of('z2_door_open') for _ in range(30)]
    assert all(a != b for a, b in zip(seq, seq[1:])) and len(set(seq)) == 3, seq


def test_door_sounds_are_quiet_and_leave_the_low_end_to_the_last_kill():
    """문 열림은 방의 마지막 적 소리(kill_last, 깊은 일격+종)와 같은 순간에 난다: 그보다 6dB 넘게 작고, 저역(<120Hz)은 kill_last보다
    적게(뭉개지지 않게), 0.6~1.0초. 닫힘은 더 작다. 창살 조각이 떨어지는 0.2~0.6초에도 소리가 이어진다."""
    import make_sfx_e4 as E4
    import sfx_metrics as M
    man = _man()['sounds']
    kl = E4.metrics(_read(os.path.join(V6, 'kill_last.wav')))
    for n in ('z2_door_open', 'z2_door_open_heavy', 'z2_door_close'):
        e = man[n]
        assert e['origin'] in Z2_ORIGINS and n in _man()['z2_names'], n
        assert any('lumina_z2' in s for s in e['sources']), n
        for f in e['files']:
            x = _read(os.path.join(V6, f + '.wav'))
            m, q = E4.metrics(x), M.measure(x)
            assert q['loud_db'] <= kl['loud'] - 6 and q['lead_ms'] <= 1.0, (f, q)
            assert m['sub'] < kl['sub'], (f, m['sub'], kl['sub'])
            if n != 'z2_door_close':
                assert 0.6 <= len(x) / 44100 <= 1.0, f
                env = _env(x)
                assert env[int(0.2 / 0.005):int(0.6 / 0.005)].max() > env.max() * 0.25, f
    assert man['z2_door_close']['target'] < man['z2_door_open']['target'] < man['z2_door_open_heavy']['target']



def test_six_weak_sounds_got_their_edge_back():
    """Z2-fix (12/15): Z2가 자신 없다고 적은 여섯 소리. 예전 판(assets/sfx_v6_z2a)은 1~4kHz가 3~13%라 먹먹하거나(포효·방벽·검기
    모음·검 폭풍) 저역이 반을 넘었다(빨아들임). 다시 짠 판은 칼날·결정의 가운데 결이 들리고, 예전 판은 되돌릴 수 있게 남는다."""
    import make_sfx_e4 as E4
    keep = os.path.join(ROOT, 'assets', 'sfx_v6_z2a')
    floor = {'origin_roar': 0.12, 'origin_guard': 0.3, 'n1_qi_charge': 0.25, 'n1_burst_suck': 0.1, 'b1_storm_spin': 0.15}
    for n, lo in floor.items():
        for f in _man()['sounds'][n]['files']:
            new, old = E4.metrics(_read(os.path.join(V6, f + '.wav'))), E4.metrics(_read(os.path.join(keep, f + '.wav')))
            assert new['mid'] >= lo and new['mid'] > old['mid'] * 2, (f, new['mid'], old['mid'])
    assert E4.metrics(_read(os.path.join(V6, 'n1_burst_suck.wav')))['sub'] < 0.3                 # 예전 0.51 (우르릉뿐)
    assert E4.metrics(_read(os.path.join(V6, 'origin_roar.wav')))['sub'] < 0.15                  # 예전 0.26
    assert os.path.exists(os.path.join(keep, 'z2_scorch.wav'))
    assert 'comb(' not in open(os.path.join(ROOT, 'tools', 'make_sfx_z2.py'), encoding='utf-8').read().split('def roar')[1][:2500]



def _game_wav(name):
    """게임 크기(설정 8/8, 덕킹 없음)의 표본."""
    import options
    x = np.frombuffer(assets._samples(assets.sfx_path(name, 'v6')), '<i2').astype(np.float32) / 32768.0
    return x * (options.volume(config.SFX_VOLUME * assets.sfx_gain(name, 'v6'), options.VOLUME_DEFAULT) / 128.0)


def _cut_db(g):
    return -20 * np.log10(max(g, 1e-6))


def test_hit_bundle_keeps_its_shape_and_cuts_stay_inside_the_limits():
    """Z2-fix (12/15) 지휘 둘째: 재질 겹(쇠·살·돌의 차이)과 휘두름은 타격감의 절반이다. 줄이는 양에 한도: 주인공 명중 최대 -3dB,
    재질 겹·휘두름·발사 최대 -6dB, 한 타 안에서 명중과 재질 겹의 상대 크기는 2dB 안. 예고는 줄이지 않는다. 같은 프레임의 같은 이름
    겹(적 둘을 한 번에 친 둘째 명중)과 덜 중요한 소리(강조·발소리)는 -14dB까지. 먼저 온 재질 겹이 명중보다 많이 줄어 있지 않게
    새 명중이 오면 묶음을 1.0에서 다시 푼다."""
    assert config.SFX_HEADROOM
    cls = {n: assets.headroom_class(n) for n in ('warn_low', 'windup_guard', 'impact_pipe_heavy', 'exec_hit', 'hit_armor_crystal',
                                                 'swing_3', 'z2_hurt', 'accent_awake', 'step', 'orb_absorb', 'origin_great_impact')}
    assert cls == {'warn_low': 'warn', 'windup_guard': 'warn', 'impact_pipe_heavy': 'hit', 'exec_hit': 'hit', 'hit_armor_crystal': 'layer',
                   'swing_3': 'layer', 'z2_hurt': 'layer', 'accent_awake': 'low', 'step': 'low', 'orb_absorb': 'low',
                   'origin_great_impact': 'other'}, cls
    names = ['swing_3', 'accent_awake', 'hit_armor_crystal', 'impact_pipe_heavy', 'impact_pipe_heavy', 'z2_hurt', 'warn_low']
    xs = [_game_wav(n) for n in names]
    raw = np.zeros(max(len(x) for x in xs))
    for x in xs:
        raw[:len(x)] += x
    assert 20 * np.log10(np.abs(raw).max()) > 3.0                              # 예전: 그대로 더하면 넘친다
    room = assets.Headroom()
    for n, x in zip(names, xs):
        room.start(1.0, x, None, name=n)
    cut = [_cut_db(e['g']) for e in room.live]
    hit = cut[3]
    assert hit <= 3.0 + 1e-6, cut                                               # 명중 최대 -3dB
    for i in (0, 2, 5):                                                         # 재질 겹·휘두름: -6dB 안, 명중보다 2dB 넘게 더 줄지 않는다
        assert cut[i] <= 6.0 + 1e-6 and cut[i] - hit <= 2.0 + 1e-6, cut
    assert cut[1] <= 14.0 + 1e-6 and cut[4] <= 14.0 + 1e-6, cut                # 강조·둘째 명중(같은 이름 겹)
    assert cut[6] == 0.0, cut                                                   # 예고는 줄이지 않는다
    mixed = np.zeros(len(raw))
    for e in room.live:
        mixed[:len(e['x'])] += e['x'] * e['g']
    assert 20 * np.log10(np.abs(mixed).max()) < 20 * np.log10(np.abs(raw).max()) - 3.0
    room2 = assets.Headroom()                                                   # 넘치지 않으면 아무것도 줄이지 않는다
    assert room2.start(0.0, _game_wav('impact_pipe'), None, name='impact_pipe')[0] == 1.0
    assert room2.start(0.8, _game_wav('swing_1'), None, name='swing_1')[0] == 1.0


def test_old_sounds_are_pressed_before_the_new_hit():
    """이미 나고 있는 것(앞 소리의 꼬리)을 먼저 누르고 새 타격 묶음은 그대로 둔다."""
    room = assets.Headroom()
    room.start(0.0, _game_wav('origin_great_impact'), None, name='origin_great_impact')
    room.start(0.0, _game_wav('n2_burst'), None, name='n2_burst')
    for n in ('swing_1', 'hit_armor', 'impact_pipe'):
        room.start(0.1, _game_wav(n), None, name=n)
    old = [e for e in room.live if e['t'] == 0.0]
    new = [e for e in room.live if e['t'] == 0.1]
    assert min(e['g'] for e in old) < 1.0, [e['g'] for e in old]
    if any(e['g'] < 1.0 for e in new):                                          # 새 묶음을 줄였다면 앞 소리는 이미 바닥(-14dB)까지 눌렀다
        assert all(_cut_db(e['g']) >= 14.0 - 1e-3 for e in old), [(e['name'], e['g']) for e in room.live]
    # 앞 소리 하나: 그것을 먼저 바닥까지 누르고, 새 묶음은 효과음만으로 -1 dBFS를 넘는 만큼만 (휘두름+재질+명중만으로 -0.8 dBFS라 1.5dB 안)
    for first in ('origin_great_impact', 'kill_last', 'overload'):
        room = assets.Headroom()
        room.start(0.0, _game_wav(first), None, name=first)
        for n in ('swing_1', 'hit_armor', 'impact_pipe'):
            room.start(0.1, _game_wav(n), None, name=n)
        got = [(e['name'], round(_cut_db(e['g']), 2)) for e in room.live]
        assert got[0][1] >= 13.9 and all(c <= 1.5 for _, c in got[1:]), got


def test_play_sound_sets_the_channel_volume_from_the_headroom():
    """게임 길: play_sound가 채널을 받아 채널 크기를 여유 맞추기 배율로 둔다 (pico2d Wav.play는 채널 번호를 버려서 직접 부른다)."""
    got = []
    real = (assets.sound, assets._play_chunk, assets.sfx_clock, config.SOUND_ENABLED)

    class W:
        def set_volume(self, v):
            pass
    try:
        config.SOUND_ENABLED = True
        assets.sfx_clock = lambda: 5.0
        assets.sound = lambda name, sfx_set=None: W()
        assets._play_chunk = lambda wav, gain: got.append(gain) or 3
        assets.headroom.clear()
        assets._recent.clear()
        for n in ('swing_3', 'impact_pipe_heavy', 'impact_pipe_heavy', 'accent_awake', 'hit_armor_crystal', 'z2_hurt'):
            assets.play_sound(n)
        assert got[0] == 1.0 and _cut_db(got[1]) <= 3.0 + 1e-6, got            # 처음 휘두름은 그대로, 명중은 -3dB 안
        assert min(got) < 1.0 and all(_cut_db(g) <= 14.0 + 1e-6 for g in got), got
        assert all(e.get('ch') == 3 for e in assets.headroom.live)
    finally:
        assets.sound, assets._play_chunk, assets.sfx_clock, config.SOUND_ENABLED = real
        assets.headroom.clear()
        assets._recent.clear()


def test_headroom_leaves_room_for_the_music():
    """지휘(12/15): '효과음 + 새 N-00 곡(3페이즈 판, 설정 8/8)을 합쳐 0dBFS를 넘지 않게'. 효과음 한도 = 음악까지 -0.3 dBFS에서
    지금 음악 크기의 최대(config.SFX_HEADROOM_MUSIC_PEAK)를 뺀 것. 음악을 끄면 효과음끼리 -1 dBFS."""
    import options
    keep = options.music_level
    try:
        options.music_level = options.VOLUME_DEFAULT
        mus = config.SFX_HEADROOM_MUSIC_PEAK * options.volume(config.MUSIC_VOLUME, options.VOLUME_DEFAULT) / 128.0
        assert abs(assets.headroom_ceiling() + mus - assets.HEADROOM_TOTAL) < 1e-6
        assert assets.headroom_ceiling() + mus < 1.0
        options.music_level = 0
        assert abs(assets.headroom_ceiling() - assets.HEADROOM_CEIL) < 1e-6
    finally:
        options.music_level = keep


def test_whole_fight_mixes_leave_only_short_clips():
    """N-00 봇 대결 5판(Z2_timeline_after)과 일반 방 60판(Z2fix_rooms_before: 큰 방 셋·문지기·크래셔·아크 x 무기 다섯 x 시드 둘)을
    SDL_mixer처럼(소리 시작을 1024표본 묶음 경계로) 더하면(tools/z2/mixdown.py) 예전에는 +6.9·+8.4 dBFS까지 넘쳤다.
    지휘(12/15 둘째): 타격 묶음은 한도 안에서만 줄이고 남는 넘침은 받아들이되, 이어서 잘리는 길이가 2~3ms를 넘지 않아야 한다.
    여유 맞추기를 켜면 판 최대가 4dB 넘게 내려가고, 한 번에 이어서 잘리는 길이는 1ms 안이다."""
    import mixdown as MX
    import balance_table as BT
    for path, step, before in (('Z2_timeline_after.json', 1, 6.87), ('Z2fix_rooms_before.json', 3, 8.41)):
        with open(os.path.join(ROOT, 'shots', 'review', path), encoding='utf-8') as fh:
            runs = json.load(fh)['runs'][::step]
        MX.FIX[0], MX.QUANT[0] = True, 1024
        try:
            for r in runs:
                a = np.abs(MX.mix(r))
                assert 20 * np.log10(a.max()) < before - 4.0, (path, r['seed'], 20 * np.log10(a.max()))
                assert BT.longest_run(a > 1.0) <= 44, (path, r['seed'], BT.longest_run(a > 1.0) / 44.1)
        finally:
            MX.FIX[0], MX.QUANT[0] = False, 0


def test_headroom_switch_turns_it_all_off():
    """지휘(12/15 둘째): 한 줄로 끌 수 있게. config.SFX_HEADROOM = False면 12/14처럼 채널 크기를 건드리지 않는다."""
    got = []
    real = (assets.sound, assets._play_chunk, assets.sfx_clock, config.SOUND_ENABLED, config.SFX_HEADROOM)

    class W:
        def set_volume(self, v):
            pass
    try:
        config.SOUND_ENABLED, config.SFX_HEADROOM = True, False
        assets.sfx_clock = lambda: 7.0
        assets.sound = lambda name, sfx_set=None: W()
        assets._play_chunk = lambda wav, gain: got.append(gain) or 3
        assets.headroom.clear()
        assets._recent.clear()
        for n in ('swing_3', 'impact_pipe_heavy', 'impact_pipe_heavy', 'accent_awake', 'hit_armor_crystal', 'z2_hurt'):
            assets.play_sound(n)
        assert got and all(g == 1.0 for g in got) and not assets.headroom.live, got
    finally:
        assets.sound, assets._play_chunk, assets.sfx_clock, config.SOUND_ENABLED, config.SFX_HEADROOM = real
        assets.headroom.clear()
        assets._recent.clear()


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
