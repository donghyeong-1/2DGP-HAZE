"""S6 효과음 v1 (2026-11-29, 사용자 "효과음 우리 처음 도입 했던 것들을 기본으로 적용 시켜줘 2주차 발표때 사용했던 효과음").

2차 발표(11/18) 때 게임이 내던 효과음을 다시 모아 assets/sfx_v1/ 을 만든다. 새로 굽지 않고 git 기록에서 파일을
바이트 그대로 꺼낸다(다시 구우면 난수 고정 방식이 바뀌어 달라진다). 지금 게임이 부르는 이름 하나하나를 이 순서로 채운다:

  1. b2d216c  : 11/18 그때 있던 이름 -> 그 파일 그대로 (21개, 11/17 'tools/make_sfx.py' 코드 합성)
  2. renamed  : 11/18에 같은 사건이 다른 이름으로 소리를 냈다 -> 그때 그 이름의 11/18 파일
                (변주 _v2·_v3, 재질별 피격 hit_* = enemy_hit, 연속 처치 kill_streak_* = enemy_die,
                 공격 종류별 휘두르기 swing_1~ = swing, 강화 단계 swing_enh* = swing_enhanced, enhance_1~3 = enhance)
  3. e64650d  : 11/18에 없던 사건이지만 Kenney 녹음이 들어오기 직전(11/24 01:01, 98eb9a2의 부모)의 코드 합성 판이 있다
  4. v4       : 그것도 없다 -> 지금 기본이던 코드 합성 v4(assets/sfx_v4) 파일

어느 쪽도 녹음을 읽지 않는다: b2d216c·e64650d의 make_sfx.py는 파일을 쓰기만 하고, 각 커밋의 파일은 그 커밋의
make_sfx.py로 다시 구우면 바이트까지 같다(2026-11-29 확인). v4는 tools/make_sfx_v4.py(테스트가 읽기 금지를 지킨다).

결과 표: assets/sfx_v1/MANIFEST.json (이름 -> 출처·꺼낸 이름·사건·sha256).
사용: python tools/make_sfx_v1.py        (git이 있어야 한다)
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(ROOT, 'assets', 'sfx_v1')
V4 = os.path.join(ROOT, 'assets', 'sfx_v4')
SHOW = 'b2d216c'          # 11/17 15:25 경고음 2종 추가. 그 뒤 11/19 22:09까지 assets/sfx·make_sfx.py가 바뀌지 않았다
PRE_KENNEY = 'e64650d'    # 11/24 01:01. 다음 커밋 98eb9a2가 Kenney CC0 녹음을 섞었다

# 11/18 그때 소리가 난 사건 (src 코드 8c65412 기준)
EVENTS_1118 = {
    'dash': '대시 (주인공·보스)', 'death': '주인공 사망', 'double_jump': '2단 점프', 'jump': '점프', 'land': '착지',
    'enemy_die': '적 처치 (보스 포함)', 'enemy_hit': '적이 맞음 (보스 포함)', 'enhance': 'E 강화', 'hit': '주인공이 맞음',
    'overload': '오버로드 폭발', 'overload_zap': '오버로드 기절 중 전기', 'pickup': '아이템 줍기', 'stun_end': '기절이 풀림',
    'swing': '휘두르기 (노멀)', 'swing_fade': '휘두르기 (페이드)', 'swing_awake': '휘두르기 (각성)',
    'swing_critical': '휘두르기 (위험)', 'swing_enhanced': '휘두르기 (E 강화)', 'throw': '투척병이 던짐',
    'warn_high': '게이지 높음 경고', 'warn_low': '게이지 낮음 경고',
}
# 2. 지금 이름 -> 11/18에 같은 사건이 낸 이름
RENAMED_RULES = [
    (r'hit_[a-z_]+?(_v[23])?', 'enemy_hit', '적이 맞음: 지금은 재질마다 나뉜 소리. 11/18은 한 소리(enemy_hit)'),
    (r'kill_streak_[1-6]', 'enemy_die', '적 처치: 지금은 연속 처치 단계 소리. 11/18은 enemy_die 하나'),
    (r'swing_(1|2|3|air|dash|plunge)(_v[23])?', 'swing', '공격 종류별 휘두르기: 11/18은 구간 소리 하나 (v1에서는 구간 소리로 낸다)'),
    (r'swing_enh[1-3]', 'swing_enhanced', '강화 단계별 휘두르기: 11/18은 swing_enhanced 하나'),
    (r'enhance_[1-3]', 'enhance', 'E 강화 단계 소리: 11/18은 enhance 하나'),
]
# v1에서 내지 않는 겹친 소리 (11/18에 한 소리였던 사건이 지금 둘로 겹쳐 난다. 파일은 있지만 그 자리에서는 울리지 않는다)
SILENT_LAYERS = {
    'accent_awake': '각성 구간 휘두르기 위에 겹치던 색 소리 (v1은 swing_awake 하나)',
    'accent_critical': '위험 구간 휘두르기 위에 겹치던 색 소리 (v1은 swing_critical 하나)',
    'weapon impact': '적을 맞힐 때 무기 쪽 타격음(Weapon._impact_sound: impact_*)을 적 쪽 소리(hit_*) 위에 겹치던 것',
}
# 11/18에 소리가 없던 사건인데 지금은 난다: v1에서 켤지 끌지 사용자가 정할 거리
ASK_USER = {
    'step': '발소리 (11/18에는 없었다. 끄려면 config.FOOTSTEP_ON = False)',
    'ui_move': '메뉴 소리 (11/18 메뉴는 조용했다)', 'ui_select': '메뉴 소리', 'ui_back': '메뉴 소리',
    'ui_value': '메뉴 소리', 'ui_start': '메뉴 소리', 'ui_title_move': '타이틀 메뉴 소리',
}


def git_blob(rev, path):
    return subprocess.run(['git', 'show', f'{rev}:{path}'], cwd=ROOT, capture_output=True, check=True).stdout


def git_names(rev):
    out = subprocess.run(['git', 'ls-tree', '--name-only', f'{rev}:assets/sfx'], cwd=ROOT, capture_output=True,
                         check=True, text=True).stdout
    return {n[:-4] for n in out.split() if n.endswith('.wav')}


def game_names():
    """게임이 부를 수 있는 모든 소리 이름 (변주 포함). tests/test_sfx_v4.expected_names와 같은 모으기."""
    sys.path.insert(0, os.path.join(ROOT, 'src'))
    sys.path.insert(0, os.path.join(ROOT, 'tests'))
    import test_sfx_v4
    return sorted(test_sfx_v4.expected_names())


def classify(name, show, pre):
    """(출처, 꺼낼 이름, 설명)."""
    base = re.sub(r'_v[23]$', '', name)
    if name in show:
        return SHOW, name, EVENTS_1118[name]
    if base in show:
        return SHOW, base, f'{EVENTS_1118[base]}: 자주 나는 소리의 변주. 11/18에는 변주 없이 이 소리 하나'
    for pat, old, why in RENAMED_RULES:
        if re.fullmatch(pat, name):
            return SHOW, old, why
    if name in pre:
        return PRE_KENNEY, name, '11/18 뒤에 생긴 사건: Kenney 녹음이 들어오기 직전의 코드 합성 판'
    return 'v4', name, '11/24 뒤에 생긴 이름: 코드 합성 v4'


def build():
    show, pre = git_names(SHOW), git_names(PRE_KENNEY)
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    sounds = {}
    for name in game_names():
        src, old, why = classify(name, show, pre)
        if src == 'v4':
            with open(os.path.join(V4, name + '.wav'), 'rb') as f:
                data = f.read()
            origin = 'v4'
        else:
            data = git_blob(src, f'assets/sfx/{old}.wav')
            origin = SHOW if src == SHOW and old == name else (f'{SHOW} renamed' if src == SHOW else f'{PRE_KENNEY} pre-kenney')
        with open(os.path.join(OUT, name + '.wav'), 'wb') as f:
            f.write(data)
        row = {'origin': origin, 'from': old, 'event': why, 'sha256': hashlib.sha256(data).hexdigest()}
        if name in SILENT_LAYERS:
            row['silent_in_v1'] = SILENT_LAYERS[name]
        if name in ASK_USER:
            row['ask_user'] = ASK_USER[name]
        sounds[name] = row
    man = {
        'about': 'S6 효과음 v1 = 2차 발표(11/18) 때의 효과음. tools/make_sfx_v1.py가 git 기록에서 바이트 그대로 꺼냈다. '
                 '모두 코드 합성이다(외부 녹음·AI 없음).',
        'origins': {SHOW: '11/18 그때 그 이름의 파일 (11/17 make_sfx.py 합성)',
                    f'{SHOW} renamed': '11/18에 같은 사건이 낸 다른 이름의 파일',
                    f'{PRE_KENNEY} pre-kenney': 'Kenney 녹음이 들어오기 직전(11/24 01:01)의 make_sfx.py 합성',
                    'v4': '코드 합성 v4 (tools/make_sfx_v4.py)'},
        'silent_layers': SILENT_LAYERS,
        'sounds': sounds,
    }
    with open(os.path.join(OUT, 'MANIFEST.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(man, f, ensure_ascii=False, indent=1)
        f.write('\n')
    return sounds


if __name__ == '__main__':
    got = build()
    count = {}
    for row in got.values():
        count[row['origin']] = count.get(row['origin'], 0) + 1
    print(len(got), 'files ->', os.path.relpath(OUT, ROOT), count)
