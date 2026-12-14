"""S6 효과음 v1 (2026-11-29, 사용자 "효과음 우리 처음 도입 했던 것들을 기본으로 적용 시켜줘 2주차 발표때 사용했던 효과음").
창·오디오 없이: python tests/test_sfx_v1.py

- 기본 묶음은 'v1'(assets/sfx_v1, tools/make_sfx_v1.py가 git 기록에서 바이트 그대로 꺼낸다). 다른 폴더로 넘어가지 않는다.
- 11/18 파일 21개는 b2d216c의 것과 바이트까지 같다 (git이 있으면 git과, 없어도 MANIFEST의 sha256과).
- 출처는 모두 코드 합성: b2d216c(11/18) / e64650d(Kenney 이전 make_sfx) / v4(make_sfx_v4). 녹음이 섞이지 않는다.
- 소리 크기: 11/18·Kenney 이전 파일은 그때의 음량(11/18은 균형표 없이 SFX_VOLUME 그대로, Kenney 이전은 그때의 SFX_GAIN),
  v4에서 온 것은 v4 규칙.
- 11/18에 한 소리였던 사건은 v1에서 한 소리만: 적을 맞히면 적 쪽 소리 하나(무기 쪽 impact_* 겹침 없음),
  휘두르면 구간 소리 하나(accent_* 겹침 없음).
- 효과음 듣기의 V: v1 -> v4 -> v3 -> v3s2 -> v2.
"""
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import assets  # noqa: E402

V1 = os.path.join(ROOT, 'assets', 'sfx_v1')
SHOW = 'b2d216c'
PRE = 'e64650d'
NAMES_1118 = ('dash', 'death', 'double_jump', 'enemy_die', 'enemy_hit', 'enhance', 'hit', 'jump', 'land', 'overload',
              'overload_zap', 'pickup', 'stun_end', 'swing', 'swing_awake', 'swing_critical', 'swing_enhanced', 'swing_fade',
              'throw', 'warn_high', 'warn_low')
ORIGINS = (SHOW, f'{SHOW} renamed', f'{PRE} pre-kenney', 'v4')


def _manifest():
    with open(os.path.join(V1, 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)


def _read(name):
    with open(os.path.join(V1, name + '.wav'), 'rb') as f:
        return f.read()


def _git(rev, path):
    try:
        r = subprocess.run(['git', 'show', f'{rev}:{path}'], cwd=ROOT, capture_output=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def test_v1_stays_selectable_and_never_falls_back():
    assert config.SFX_SET == 'v6'                                     # 11/29 기본 v5, 11/30 E2 기본 ElevenLabs v6: v1은 비교용으로 남는다
    assert config.SFX_DIRS['v1'] == 'sfx_v1'
    assert config.SFX_CHAIN['v1'] == ('sfx_v1',)
    assert config.SFX_CHAIN['v4'] == ('sfx_v4',)                     # 예전 묶음은 그대로 남는다
    for k in ('v2', 'v3', 'v3s2'):
        assert config.SFX_CHAIN[k][-1] == 'sfx', k
    assert assets.sfx_path('no_such_sound_xyz', 'v1') is None


def test_the_21_show_files_are_byte_identical_to_b2d216c():
    man = _manifest()['sounds']
    for n in NAMES_1118:
        data = _read(n)
        assert man[n]['origin'] == SHOW and man[n]['from'] == n, n
        assert hashlib.sha256(data).hexdigest() == man[n]['sha256'], n
        old = _git(SHOW, f'assets/sfx/{n}.wav')
        if old is not None:                                           # git 기록이 있으면 그 파일과 바이트까지
            assert data == old, n


def test_every_name_the_game_plays_has_its_own_v1_file():
    import test_sfx_v4
    have = {f[:-4] for f in os.listdir(V1) if f.endswith('.wav')}
    expected = test_sfx_v4.expected_names()
    assert not sorted(expected - have), sorted(expected - have)
    assert set(_manifest()['sounds']) == have
    for n in expected:
        p = assets.sfx_path(n, 'v1')
        assert p and os.path.basename(p) == n + '.wav', (n, p)        # 대신 소리로 풀리지 않는다
        assert os.path.basename(os.path.dirname(p)) == 'sfx_v1', (n, p)


def test_every_file_comes_from_code_synthesis():
    """출처가 셋 중 하나이고, 꺼낸 파일이 정말 그 출처의 파일이다 (git이 있으면 git에서, v4는 지금 sfx_v4에서)."""
    man = _manifest()['sounds']
    for n, row in man.items():
        assert row['origin'] in ORIGINS, (n, row['origin'])
        data = _read(n)
        assert hashlib.sha256(data).hexdigest() == row['sha256'], n
        if row['origin'] == 'v4':
            with open(os.path.join(ROOT, 'assets', 'sfx_v4', row['from'] + '.wav'), 'rb') as f:
                assert f.read() == data, n
        else:
            rev = PRE if row['origin'].startswith(PRE) else SHOW
            old = _git(rev, f"assets/sfx/{row['from']}.wav")
            if old is not None:
                assert old == data, (n, rev, row['from'])


def test_source_commits_generators_read_no_audio():
    """두 커밋의 make_sfx.py는 오디오를 쓰기만 한다 (Kenney·녹음 원본을 읽지 않는다)."""
    for rev in (SHOW, PRE):
        text = _git(rev, 'tools/make_sfx.py')
        if text is None:
            continue
        text = text.decode('utf-8')
        for b in ("'rb'", '"rb"', 'sfx_src', 'kenney', 'load_wav', 'soundfile', 'librosa', 'pydub', '.ogg'):
            assert b.lower() not in text.lower(), (rev, b)
        for line in text.splitlines():
            if 'wave.open(' in line:
                assert '"wb"' in line or "'wb'" in line, (rev, line)


def test_v1_gain_follows_the_era_of_each_file():
    man = _manifest()['sounds']
    for n in NAMES_1118 + ('hit_flesh', 'kill_streak_3', 'swing_1', 'enhance_2'):  # 11/18: 균형표 없이 그대로
        assert man[n]['origin'].startswith(SHOW), n
        assert abs(assets.sfx_gain(n, 'v1') - config.SFX_V1_LEVEL) < 1e-9, n
    assert config.SFX_V1_LEVEL == 1.0
    old = _git(PRE, 'src/config.py')
    era = {}
    if old is not None:
        m = re.search(r'^SFX_GAIN = (\{.*?\})', old.decode('utf-8'), re.S | re.M)
        era = eval(re.sub(r'#[^\n]*', '', m.group(1)))
    for n, row in man.items():
        if row['origin'] == f'{PRE} pre-kenney':
            base = re.sub(r'_v[23]$', '', n)
            assert abs(assets.sfx_gain(base, 'v1') - config.SFX_V1_LEVEL * config.SFX_GAIN_V1.get(base, 1.0)) < 1e-9, n
            if era:
                assert config.SFX_GAIN_V1.get(base, 1.0) == era.get(base, 1.0), (n, config.SFX_GAIN_V1.get(base), era.get(base))
        elif row['origin'] == 'v4':
            g = config.SFX_V4_LEVEL * config.SFX_GAIN_V4.get(n, 1.0) * (config.FOOTSTEP_VOLUME if n == 'step' else 1.0)
            assert abs(assets.sfx_gain(n, 'v1') - g) < 1e-9, n


class Recorder:
    def __enter__(self):
        self.names, self._old = [], assets.play_sound
        assets.play_sound = self.names.append
        return self

    def __exit__(self, *exc):
        assets.play_sound = self._old


def _hit_sounds(wid, sfx_set):
    import test_combat as tc
    old = config.SFX_SET
    config.SFX_SET = sfx_set
    try:
        room, p = tc.make_world()
        if wid != 'pipe':
            p.give_weapon(wid)
        e = tc.freeze(tc.add_enemy('slum', p.x + 100, room, p))
        e.hp = e.max_hp = 1000
        with Recorder() as rec:
            p.weapon._hit(e, 1, 0, config.ZONE_FX['NORMAL'], extra=False)
        return rec.names
    finally:
        config.SFX_SET = old


def test_v1_enemy_hit_makes_one_sound_like_1118():
    for wid in ('pipe', 'pistol', 'gauntlet'):
        names = _hit_sounds(wid, 'v1')
        assert names == ['hit_flesh'], (wid, names)                  # 적 쪽 소리 하나 (파일은 11/18 enemy_hit)
        assert _manifest()['sounds']['hit_flesh']['from'] == 'enemy_hit'
        assert 'impact_' + wid in _hit_sounds(wid, 'v4')               # v4는 예전처럼 겹친다


def _swing_sounds(zone, enhanced, sfx_set):
    import test_combat as tc
    old = config.SFX_SET
    config.SFX_SET = sfx_set
    try:
        room, p = tc.make_world()
        p.gauge.value = float({'FADE': 10, 'NORMAL': 35, 'AWAKE': 65, 'CRITICAL': 92}[zone])
        p.gauge.zone = p.gauge._zone_of(p.gauge.value)
        assert p.gauge.zone == zone
        with Recorder() as rec:
            p.weapon._swing_sound('swing_1', enhanced)
        return rec.names
    finally:
        config.SFX_SET = old


def test_v1_swing_makes_the_one_zone_sound_of_1118():
    want = {'FADE': 'swing_fade', 'NORMAL': 'swing', 'AWAKE': 'swing_awake', 'CRITICAL': 'swing_critical'}
    for zone, name in want.items():
        assert _swing_sounds(zone, False, 'v1') == [name], zone
        assert _swing_sounds(zone, True, 'v1') == ['swing_enhanced'], zone
    assert _swing_sounds('AWAKE', False, 'v4') == ['swing_1', 'accent_awake']   # v4는 그대로


def test_sfx_room_v_cycles_with_v1_kept():
    import sfx_mode
    sfx_mode.listen = None
    assert sfx_mode.LISTEN_SETS == ('v6', 'v6e3', 'v6e2', 'v5', 'v6s5', 'v1', 'v4', 'v3', 'v3s2', 'v2')  # E2: ElevenLabs v6, 참고 v5가 앞. E3: E2판 v6. E4: E3판 v6. Z2: N-00 S5 합성판
    assert sfx_mode.LISTEN_NAMES['v1'] == '2차 발표 소리'
    assert sfx_mode.listen_order('ui_move') == ['v6', 'v1', 'v4', 'v3', 'v3s2', 'v2']    # 메뉴 소리는 v5가 v4 설계 그대로라 v4 자리에서
    assert sfx_mode.listen_order('impact_pipe') == ['v6', 'v6e3', 'v5', 'v1', 'v4', 'v3', 'v2']   # 11/30 기본 v6, E4: 보완 전 E3판
    assert sfx_mode.mark_key() == 'marks_v6'


if __name__ == '__main__':
    fails = 0
    for k, fn in sorted(globals().items()):
        if k.startswith('test_') and callable(fn):
            try:
                fn()
                print('ok  ', k)
            except Exception as e:  # noqa: BLE001
                fails += 1
                print('FAIL', k, repr(e)[:300])
    sys.exit(1 if fails else 0)
