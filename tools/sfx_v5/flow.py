"""효과음 v5 ③ v4 설계를 물려받는 소리 (W-F, 2026-11-29).

참고 게임의 문법으로 바꿀 까닭이 적거나(메뉴·환경음), 이미 그 짜임을 따르는 소리(보스 아크·오버로드·궁극기 시전·마무리)는
v4 설계를 그대로 쓴다. 같은 난수 키로 만들어 v4 파일과 같은 소리가 난다(효과음 듣기의 V에서는 v4와 같다고 건너뛴다).
문서 표(docs/opus/TASKS.md W-F)에 'v4 그대로'로 적는다. 들어 보고 바꿀 것이 생기면 weapons·creatures처럼 새로 쓴다.
"""
from .kit import inherit

UI = ('ui_move', 'ui_title_move', 'ui_value', 'ui_select', 'ui_start', 'ui_back')
AMB = ('amb_drip', 'amb_steam', 'amb_wind', 'amb_forge')
ARK = ('ark_bullet', 'ark_teleport', 'ark_roar', 'ark_absorb', 'ark_burst', 'ark_field')
GAUGE = ('warn_low', 'warn_high', 'zone_awake', 'heartbeat', 'overload', 'overload_zap', 'stun_end')
BIG = ('death', 'potion', 'drone_torch', 'ult_cast', 'ult_final_pipe', 'ult_final_knife', 'ult_final_pistol',
       'ult_final_gauntlet', 'ult_final_chain')
THROW = ('throw', 'throw_fade', 'throw_awake', 'throw_critical', 'throw_enhanced')

REASON = {UI: '메뉴: 메이플식 짧고 마른 클릭으로 이미 짜여 있다', AMB: '환경음: 실크송식 작은 물방울·증기, 이미 그 결',
          ARK: '보스 아크: 결정 보스의 고유 음색(하데스식 보스 전용 소리)', GAUGE: '게이지 신호: 경고음은 바꾸면 익힌 신호를 다시 배워야 한다',
          BIG: '큰 사건·궁극기 마무리: 이미 무기별 마무리 소리로 나뉘어 있다', THROW: '투척병 던지기: 적 공격 소리, 예고 소리가 먼저 바뀌었다'}

for group, why in REASON.items():
    for name in group:
        inherit(name, ref='v4 그대로 (' + why + ')')
