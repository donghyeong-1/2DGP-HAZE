"""게임 전체 수치 상수. 밸런싱은 이 파일만 고친다. (pico2d에 의존하지 않는다)"""

# 화면
# 2026-11-11: 1280x720/타일 40 -> 1920x1080/타일 60 (모든 크기 1.5배, 방은 그대로 32x18 칸). docs/DECISIONS.md
SCREEN_W = 1920
SCREEN_H = 1080
TILE = 60
ROOM_COLS = SCREEN_W // TILE  # 32
ROOM_ROWS = SCREEN_H // TILE  # 18
# 픽셀 아트는 확대·축소하지 않고 1배(원본 크기)로만 그린다. docs/pixel_rules.md 참고
# 방 그림 (PC1 2026-12-09 시험 -> M2 2026-12-10 구역 1 기본). 'baked' ROOM_ART_THEMES에 든 테마의 방은 pixelcore로 구운 그림으로
#   (assets/rooms/<템플릿>_<테마>.png, tools/bake_room.py, tools/pixelcore/README.md) / 'tiles' 모든 방을 예전 타일 세트로 (되돌리기)
#   테마를 켜기 전에 그 테마의 조합을 전부 굽는다 (tests/test_baked_room.py가 빠진 방이 없는지 본다)
ROOM_ART = 'baked'
ROOM_ART_THEMES = ('cell', 'foundry', 'haze', 'gold', 'shop', 'boss')   # M3a·M3b (2026-12-10): 구역 2 공장 22개, haze 22개, 황금방·정비방·보스방 하나씩. 모든 테마가 구운 그림
# M2-fix (2026-12-10): 구운 방 뒤에 깔 배경. 'old' 예전 그림(backgrounds/far_<테마>, mid_<테마>) 그대로 /
#   'old_veil' 예전 그림 위에 옅은 남색 안개 한 겹(ROOM_BG_VEIL: 구운 벽·발판이 배경에서 떠 보이게) / 'pc' pixelcore로 구운 새 배경(_pc)
ROOM_ART_BG = 'old_veil'
ROOM_BG_VEIL = ((14, 20, 34), 0.32)   # (색, 불투명도): 원경·중경 위, 방 그림 아래
# M3a (2026-12-10): 테마마다 배경의 밝기·색이 달라 안개도 테마별로 (없는 테마는 ROOM_BG_VEIL). 공장 배경은 밝은 주황 관이 많아 조금 더 짙게
ROOM_BG_VEIL_THEME = {'foundry': ((14, 9, 7), 0.52)}
ROOM_LIGHTMAP = False        # PC1의 구운 빛 지도(캐릭터 위에 곱하기). M2에서 뺐다: 늘 False (src/light.py가 그리는 층을 고를 때 읽는다)
# L2 (2026-12-09): 움직이는 빛. 주인공 둘레 빛 웅덩이와 무거운 기술의 번쩍임이 맵을 밝힌다 (src/light.py). False면 L2 전과 같은 그림
DYN_LIGHT = True

# 물리
GRAVITY = 3600.0           # px/s^2
MAX_FALL_SPEED = 1650.0    # px/s
RUN_SPEED = 480.0          # px/s
JUMP_SPEED = 1275.0        # px/s (한 번에 약 225px = 3.75타일)
MAX_JUMPS = 2              # 2단 점프
DROP_TIME = 0.2            # S+Space 로 얇은 바닥을 무시하는 시간(초)
COYOTE_TIME = 0.10         # 낭떠러지를 걸어 떨어진 뒤에도 땅 위 점프로 쳐 주는 시간(초)
JUMP_CUT = 0.5             # 점프 키를 일찍 떼면 남은 상승 속도에 곱한다 (짧게 누르면 낮게 뛴다. platformer 지침의 release cut)
INPUT_BUFFER = 0.12        # 공격·대시를 쓸 수 있게 되기 직전에 누른 것을 기억하는 시간(초) (11/22)
JUMP_BUFFER = 0.12         # 착지 직전에 누른 점프를 기억했다가 착지하면 뛰는 시간(초)

# 대시
DASH_SPEED = 2400.0        # px/s (거리 약 360px)
DASH_TIME = 0.15           # 초
DASH_DOWN_AIM = 0.5        # 땅 위에서 조준이 이 값보다 아래(y 성분)면 아래 대시: 얇은 발판은 뚫고, 단단한 바닥은 수평 대시
DASH_INVULN = 0.25         # 초 (무적 시간)
# 저스트 대시 (11/22 v5): 대시를 시작하고 JUST_WINDOW 안에 공격이 몸에 닿으면 슬로 모션 + 게이지 + 대시 한 칸 돌려받기
JUST_WINDOW = 0.2
JUST_GAIN = 5
JUST_SLOW = (0.35, 0.3)    # (실제 시간 초, 시간 배율)
DASH_SLOTS_BASE = 2
DASH_SLOTS_MAX = 5
DASH_RECHARGE = 1.5        # 슬롯 한 칸 충전 시간(초)

# 대시 잔상 (던그리드처럼 지나간 자리에 청록빛 그림자가 남았다가 사라진다)
AFTERIMAGE_INTERVAL = 0.016         # 이 간격(초)마다 잔상 하나를 남긴다
AFTERIMAGE_LIFE = 0.30              # 잔상이 사라지기까지의 시간(초)
AFTERIMAGE_COLOR = (110, 235, 225)  # 헤이즈의 청록빛 (스프라이트 색에 곱해진다)
AFTERIMAGE_ALPHA_STEPS = (0.60, 0.38, 0.18)  # 수명을 3등분해 단계별로 옅어진다 (연속 페이드 대신 계단식)

# 플레이어
PLAYER_HP = 100
# 주인공 프레임 세트: 접두어 -> (프레임 수, 발 기준점 x, 발 기준점 y). 기준점은 프레임 왼쪽 위 기준 px (Codex 마감 도구의 anchor)
PLAYER_FRAMES = {'n09_idle': (4, 21, 124), 'n09_hurt': (2, 41, 124), 'n09_jump': (4, 48, 125), 'n09_walk': (8, 36, 126),
                 'n09_swing_side': (3, 64, 149), 'n09_swing_up': (3, 77, 173), 'n09_swing_down': (3, 45, 149),
                 'n09_swing_upfwd': (3, 69, 145), 'n09_swing_downfwd': (3, 64, 143)}
PLAYER_FRAMES.update({'n09_dash': (2, 40, 79), 'n09_plunge': (2, 58, 142), 'n09_death': (3, 68, 124)})
DASH_FRAME_TIME = 0.07   # 대시 자세 두 프레임이 바뀌는 간격(초)
PLUNGE_POSE_TIME = 0.5   # 내려찍기 자세를 보여 주는 시간(초)
DEATH_FRAME_TIMES = (0.2, 0.45)   # 사망 프레임이 2번, 3번으로 넘어가는 시각(초). 3번(엎어짐)은 계속 유지
DEATH_SCREEN_DELAY = 1.3   # 사망한 뒤 쓰러지는 모습을 보여 주고 사망 화면으로 넘어가기까지의 시간(초)
SWING_LAST_FRAME = 4     # 휘두르기에서 보여 주는 마지막 그림 (1 젖힘, 2 휘두르는 중, 3 타격, 4 마무리에서 끝)
SWING_TIME = 0.30        # 공격 자세(젖힘·휘두르는 중·타격·마무리·회수 5프레임)를 보여 주는 시간(초)
# 타격 판정은 누르는 순간 나간다. 그래서 준비 프레임은 아주 짧게 스치고, 타격 프레임을 길게 보여 준 뒤 마무리로 넘어간다
SWING_PHASES = (0.06, 0.12, 0.45, 0.75)   # 진행률이 이 값들을 넘을 때마다 2번(휘두르는 중), 3번(타격), 4번(마무리), 5번(회수)
# 연타마다 모양이 다르다: 1타 = 젖힘→타격→마무리→회수, 2타 = 젖힘 없이 바로 타격(빠른 되치기),
# 3타 = 젖힘을 길게 끌고 크게 내딛는다. 판정은 누르는 순간이라, 맞혀서 타격 멈춤(히트 스톱)이 걸린 동안은
# 진행률과 상관없이 타격 자세 이상을 보인다(player._body_frame). 헛스윙일 때만 젖힘 -> 휘두르는 중이 다 보인다
SWING_STYLE_TIME = {1: 0.30, 2: 0.24, 3: 0.38}
SWING_STYLE_PHASES = {1: (0.06, 0.12, 0.45, 0.75), 2: (0.05, 0.1, 0.45, 0.75), 3: (0.16, 0.28, 0.6, 0.82)}
# v7 공격 v3: 2타(사선 반원)는 머리 위로 든 모습이 보여야 해서 젖힘을 아주 짧게 넣는다 (예전 2타는 젖힘 없이 바로 타격)
AIR_SWING_TIME = 0.30     # 공중 공격 자세(가로 베기·반원·올려베기 5장) 시간
DASH_CUT_POSE_TIME = 0.26  # 대시 평타 자세(낮은 돌진 가로 베기) 시간. 이동은 늦추지 않는다
FLAT_SLASH_LIFT = 36      # 가로 베기 납작한 호(-flat)를 몸 가운데보다 이만큼 위에 (호가 타원 아래 반쪽이라 발밑에 걸리지 않게)
SWING_MOVE_MULT = 0.3    # 휘두르는 동안 땅 위 이동 속도 배율 (선 자세로 미끄러지지 않게 거의 멈춘다)
SWING_LUNGE = {1: 230.0, 2: 170.0, 3: 420.0}   # 휘두를 때 조준 쪽으로 한 발 내딛는 속도(px/s). 3타는 크게
SWING_LUNGE_DECAY = 14.0  # 내딛는 속도가 줄어드는 빠르기(1/초)
IDLE_FRAME_TIME = 0.25   # 숨쉬는 대기 프레임 한 장의 시간(초)
JUMP_RISE_VY = 350.0     # 점프 프레임: vy가 이 값보다 크면 상승, 작고 -이 값보다 크면 정점, 그 아래면 하강
# 이동 그림 (Codex T19 달리기). 조준 쪽으로 움직이면 달리기 8장을 앞으로, 조준 반대쪽(뒷걸음)이면 같은 8장을 거꾸로 돌린다.
# 거꾸로 돌리면 디딘 발이 몸 앞쪽으로 밀려 나가므로 뒤로 물러나는 몸과 발이 맞는다 (11/18: 걷기 그림 역재생을 버렸다.
# 걷기 그림은 옷이 대기·달리기보다 밝게 그려져 색이 튀고, 보폭이 이동 거리의 절반이라 발이 미끄러졌다)
RUN_FRAME_PX = 32.0      # 달리기 한 장이 지나가는 거리(px). 그림에서 디딘 발이 한 장에 약 30px 뒤로 가므로 거의 미끄러지지 않는다
BACKPEDAL_SPEED_MULT = 0.75   # 뒷걸음 속도 배율 (조준을 유지한 채 물러날 때는 조금 느리다)
RUN_START_SPEED = 0.55   # 출발 자세 동안 속도가 이 배율에서 최고까지 오른다 (숙인 출발 자세로 최고 속도로 미끄러지지 않게)
RUN_START_TIME = 0.12    # 서 있다가 조준 쪽으로 달리기 시작할 때 출발 자세 두 장을 보여 주는 시간(초)
RUN_STOP_TIME = 0.16     # 멈출 때 제동 자세 두 장을 보여 주는 시간(초). 몸은 이미 멈춰 있다
RUN_STOP_MIN_RUN = 0.25  # 이만큼 넘게 앞으로 달렸을 때만 제동 자세 (짧게 톡 움직이면 그냥 선다)
RUN_TURN_TIME = 0.08     # 달리다가 조준이 뒤로 넘어가 보는 방향이 바뀔 때, 원래 보던 쪽으로 몸을 트는 자세를 보여 주는 시간(초)
SPRITE_FOOT_MARGIN = 1     # hibit 스프라이트의 발 아래 투명 여백(px). 그릴 때 이만큼 내려 바닥에 붙인다
PLAYER_HB_W = 42           # 충돌 박스 너비
PLAYER_HB_H = 108          # 충돌 박스 높이 (스프라이트 키 123px의 약 88%)
HIT_STUN = 0.25            # 피격 경직(초)
PROCEDURAL_MAPS = True     # v7 맵 절차 생성 (mapgen.py). False면 data/stages의 손으로 짠 배치
POTION_START = 2           # v7 물약: 판 시작 병 수
POTION_MAX = 3
POTION_HEAL = 35           # 한 병 회복량
POTION_COOLDOWN = 0.6      # 마신 뒤 다시 마실 수 없는 시간(초)
PLAYER_KNOCK_VX = 520.0    # v7 무게감: 주인공 피격 넉백 처음 속도(px/s). 경직 동안 줄어 멈춘다
PLAYER_KNOCK_VY = 260.0    # 땅에서 맞으면 살짝 뜬다
HIT_INVULN = 0.8           # 피격 뒤 무적(초). 연속으로 맞아 순식간에 죽는 것을 막는다

# 헤이즈 게이지
GAUGE_START = 30
GAUGE_CAP = 100
GAUGE_CAP_MAX = 160
GAUGE_DECAY_INTERVAL = 3.0  # 초마다
GAUGE_DECAY_AMOUNT = 1
HIGH_HAZE_INTERVAL = 2.0    # 고농도 방: 감소 대신 상승
HIGH_HAZE_AMOUNT = 1
GAIN_HIT = 3
# 타수 증가 (던그리드의 다단히트처럼): 높은 구간과 강화 공격은 한 번 맞을 때 추가 타격이 이어진다
EXTRA_HITS = {'FADE': 0, 'NORMAL': 0, 'AWAKE': 1, 'CRITICAL': 2, 'OVERLOAD': 2, 'DEAD': 0}
ENHANCED_EXTRA_HITS = 3     # 강화 공격은 구간과 상관없이 추가 3타
EXTRA_HIT_INTERVAL = 0.07   # 추가 타격 간격(초)
EXTRA_HIT_RATIO = 0.4       # 추가 타격 한 번의 피해 비율 (첫 타격 대비)
EXTRA_HIT_GAIN = 1          # 추가 타격 한 번에 오르는 게이지
GAIN_KILL = 8
GAIN_BOSS_HIT = 2
LOSS_DAMAGED = -5
ZONE_FADE_MAX = 20          # value < 20 이면 페이드 (1~19)
ZONE_NORMAL_MAX = 50        # value < 50 이면 노멀 (20~49), 각성은 50부터 (절대값)
CRITICAL_MARGIN = 10        # 위험은 cap-10 이상 (한계에 따라 움직임)
ENHANCE_COST = 25
ENHANCE_FLOOR = 5           # 사용 후 최소 이만큼 남아야 한다 (사용 가능 하한 = COST + FLOOR = 30)
ENHANCE_TIME = 12.0         # 강화 일격을 준비해 두는 최대 시간(초). 그 안에 공격하지 않으면 사라진다 (강화는 1회성)
# E 중첩 (11/19): E를 누를 때마다 단계 +1(최대 3), 단계마다 enhance_cost. 다음 공격 한 번에 모두 쓰인다.
# 1단계 = 강화 일격, 2단계 = 더 강한 판, 3단계 = 궁극기 (무기 x 기본·대시·점프, docs/plan_v4.md 1절)
ENHANCE_MAX_LEVEL = 3
ENHANCE_LEVELS = {1: dict(damage=2.5, reach=1.5, extra=3, blast=190, half=115, plunge=1.35),
                  2: dict(damage=4.0, reach=1.9, extra=5, blast=260, half=150, plunge=1.7)}
ENHANCE_STACK_MULT = {1: 1.0, 2: 1.6}
# 강화 2단계 전용 공격 (11/21): 쌍권총 파편(사방 8발, v7), 건틀릿 부채꼴(양옆 ±각도), 사슬 귀환 충격(주인공 둘레)
CHAIN_SHOCK_RADIUS = 260
CHAIN_SHOCK_MULT = 0.8          # 식칼·건틀릿·사슬의 강화 피해에 곱한다 (2단계)
# 철파이프 2단계 (11/20 사용자: 1단계와 다른 동작): 올려베기(피해 x RISE) -> SLAM_DELAY초 뒤 앞 아래로 내려찍기(x SLAM, 바닥 충격)
STAGE2_RISE_MULT = 1.5
STAGE2_SLAM_MULT = 2.8
STAGE2_SLAM_DELAY = 0.16      # 올려베기 3장(웅크림 -> 앞 수평 -> 머리 위)을 이 시간에 고르게 보여 준다
STAGE2_SLAM_FRAMES = (0.05, 0.09)   # 내려찍기 그림: 1번(두 손 들고 뜸) ~0.05초, 2번(45도) ~0.09초, 그 뒤 3번(바닥 타격)
STAGE2_SLAM_POSE = 0.42        # 내려찍기 자세 전체 시간 (3번에서 머문다)
STAGE2_SLAM_REACH = 1.25      # 내려찍기 범위: 강화 일격 범위(2단계) x 이 값, 앞쪽만
STAGE2_RISE_HOP = 260.0       # 올려베기에 맞은 적이 살짝 떠오르는 속도 (공중 적은 그대로)
# 궁극기 (3단계)
# 궁극기 v2 (2026-11-24): 화면 정지·컷인 띠 없음. 무기마다 구성이 다르다 (weapon.PipeUlt·PistolUlt·GauntletUlt·ChainUlt)
ULT_FLURRY_RADIUS = 520      # 철파이프 안개 난무: 이 안의 적 사이를 순간이동하며 벤다
ULT_FLURRY_TARGETS = 6       # 한 번에 노리는 적 수
ULT_LOCKON_RANGE = 900       # 쌍권총 록온 난사: 이 안에서 보이는 적 모두를 조준
ULT_METEOR_LENGTH = 620      # 건틀릿 유성 돌진(K3부터 되돌림 값 ULT_GAUNTLET_STYLE = 'meteor'): 돌진 거리
ULT_METEOR_SPEED = 1700.0
ULT_METEOR_RADIUS = 300      # 끝에서 터지는 반지름
ULT_PRISON_RADIUS = 520      # 사슬 감옥: 이 안의 적을 모두 끌어모은다
ULT_PRISON_HOLD = 2.5        # 끌어모은 뒤 묶어 두는 시간(초)
ULT_HITS = 5                 # 연속 타격 수
ULT_HIT_INTERVAL = 0.09
ULT_HIT_MULT = 1.4           # 한 번 타격 배율 (5번이면 기본 피해 x7)
ULT_BASE_DAMAGE = 20         # 궁극기 기본 피해: 무기와 상관없이 같다 (철파이프 기본 피해와 같은 값)
ULT_BOSS_CAP = 0.15          # 궁극기 한 번이 보스에게 줄 수 있는 피해 = 최대 체력의 15%
# O1 (2026-11-26): 실루엣 컷인(src/cut_in.py)과 강화 갈래 진화 '궁극기 각성'
UI_SKIN = 'mist'             # 2026-11-27 'mist' 타이틀 감시 단말 + 증강 선택 안개 미니멀(um_*, 나머지 화면은 plate와 같다) / 'plate' PixelLab 철판(upx_*) / 'plate_code' 코드 철판(up_*) / 'crystal' 예전 결정형(uc_*). hud_kit.skin()
HUD_WEAPON_ART = 'mix'      # 2026-11-27 W6 확정: 무기·E 패널 'row'의 그림 — 'mix' 결정·무기 칸 틀은 PixelLab, 마름모 테두리·배지·꼬리표·콤보 칸은 코드(기본, 사용자 결정) / 'code' 전부 코드 / 'px' 전부 PixelLab(P1 시험). 배치·동작은 같다
WEAPON_HINT_TIME = 2.0      # 2026-11-27 W5: 무기·E 패널 'row'의 공격 설명 줄을 무기를 바꾸거나 강화를 켜거나 형태가 바뀌거나 방에 들어선 뒤 이만큼(초)만 보여 준다
HUD_WEAPON_STYLE = 'row'    # 2026-11-27 W4 무기·E 패널 (mist 스킨에서만): 'row' 한 줄 1·2·E + 결정 소켓(기본, 사용자 '조사해서 세팅을 해줘', docs/REFERENCES.md) / 남겨 둔 값: 'da' W3 · 'flat' W1 전 모습 · 'a' 결정 소켓 · 'b' 감시 단말 · 'c' 문장 · 'd' 떠 있는 칸. src/weapon_panel.py
CUT_IN = True                # False면 보스 페이즈 전환·궁극기 각성의 컷인을 끈다
ULT_AWAKEN_MULT = 1.4        # 궁극기 각성: 궁극기 피해 배율
ULT_AWAKEN_BOSS_CAP = 0.20   # 궁극기 각성: 보스 피해 상한 (기본 ULT_BOSS_CAP 15%)
# 2026-11-20 사용자: 화면 전체가 아니라 새 이펙트(ult-nova)의 광역 공격. 범위를 약 절반으로 줄였다 (철파이프 평타 150px의 약 3배)
ULT_DIM = 0.3                # 시전할 때 화면을 어둡게 하는 정도 (화면 전체 기술처럼 보이지 않게 옅게, 전에는 0.6)
ULT_INVULN = 1.3             # 시전하는 동안 플레이어 무적
ULT_COOLDOWN = 0.9
ULT_POSE_TIME = 0.75         # 시전 자세를 보여 주는 시간 (Codex T23): 앞쪽 ULT_POSE_GATHER는 모으기, 나머지는 해방
ULT_POSE_GATHER = 0.12       # 시전 자세의 앞쪽 이만큼은 모으기, 나머지는 해방
OVERLOAD_DAMAGE_RATIO = 0.20
OVERLOAD_STUN = 1.5
OVERLOAD_RESET = 30
OVERLOAD_FLASH = 0.35        # 오버로드 순간 화면 전체가 하얗게 번쩍이는 시간(초)
OVERLOAD_HIT_STOP = 0.16     # (11/24부터 안 씀: 화면 정지 대신 느려진다)
OVERLOAD_GATHER = 0.3        # 오버로드: 기운이 주인공에게 모이며 어두워지는 시간(초, 실제 시간). 그 뒤에 터진다
OVERLOAD_FLASH_POP = 0.12    # 터지는 순간의 짧은 흰 번쩍임 (예전 0.35초 전체 섬광은 폭발 그림을 가렸다)

# 구간별 배율 (공격, 속도)
MULT_FADE = (0.8, 0.8)
# 페이드(약해진 상태)에서는 모든 공격이 똑같이 약해진다: 판정 범위 x FADE_REACH(페이드 궤적 그림 크기와 맞춤),
# 대시·점프·내려찍기의 추가 피해 배율도 사라진다(기본 공격과 같은 x1.0). 대시·점프 공격만 강하게 나가던 버그 수정(11/19)
FADE_REACH = 0.85
MULT_NORMAL = (1.0, 1.0)
MULT_AWAKE = (1.5, 1.25)
MULT_CRITICAL = (1.8, 1.35)

# 건틀릿 (2026-11-29 W-A: 건틀릿은 게이지를 태우지 않는다. 아래 하한은 haze_gauge.drain의 기본값으로만 남는다)
GAUNTLET_FLOOR = 25         # drain()이 이 아래로는 태우지 않는다 (지금 쓰는 무기 없음)

# 무기: 철파이프 (충전형, 3연타. 3타째에 게이지가 더 오른다)
PIPE_DAMAGE = 20
# 쌍권총 (v7, 2026-11-24, 식칼 대체, docs/plan_v7.md 1절): 좌우 총을 번갈아 쏜다. 누르고 있으면 이어서 쏜다.
# PISTOL_ZONE: 구간 -> (한 번에 나가는 총알 수, 양옆으로 퍼지는 각도(도)). 페이드는 느리게 한 발.
PISTOL_DAMAGE = 7
PISTOL_ZONE = {'DEAD': (1, 0), 'FADE': (1, 0), 'NORMAL': (1, 0), 'AWAKE': (2, 5), 'CRITICAL': (3, 9), 'OVERLOAD': (3, 9)}
PISTOL_COOLDOWN = 0.14       # 한 발 뒤 다음 발까지 (누르고 있으면 이 간격으로 이어서 쏜다)
PISTOL_FADE_COOLDOWN = 0.24  # 페이드: 힘이 빠져 느리게
PISTOL_SPEED = 2200.0
PISTOL_RANGE = 1000.0
PISTOL_HB = 18               # 총알 판정 상자 한 변(px)
PISTOL_GAIN = 1              # 총알 한 발 명중 게이지 (자주 맞으므로 작다)
PISTOL_MUZZLE = 46           # 몸 가운데에서 총구까지 (조준 방향)
PISTOL_DASH_COUNT = 3        # 대시 사격: 일자로 모은 3발, 관통
PISTOL_DASH_SPREAD = 2
PISTOL_BIG_MULT = 4.5        # E 강화: 두 총을 모아 쏘는 큰 한 발 (관통)
PISTOL_RECOIL = 620.0        # 큰 한 발의 반동 (뒤로 밀리는 속도 px/s)
PISTOL_SHRAPNEL = 8          # 강화 2단계: 큰 한 발이 처음 맞힌 자리에서 사방으로 튀는 파편 수
PISTOL_SHRAPNEL_MULT = 0.35  # 파편 피해 (큰 한 발 피해에 곱한다)
PISTOL_SHRAPNEL_RANGE = 320.0
# 헤이즈 건틀릿. 크기는 구간별. 2026-11-29 W-A: 평타 = 주먹 3연타, 누르고 있으면(공통 차징) 돌진 강타, 게이지 소모 없음
GAUNTLET_DAMAGE = 42          # 돌진 강타(완충) 한 방의 피해. 주먹은 여기에 GAUNTLET_PUNCH_MULT를 곱한다
PUNCH_TIME = {'throw': 0.26, 'blast': 0.32, 'blast_down': 0.32, 'shoot': 0.22, 'shoot_big': 0.3}   # 던지기·건틀릿 발사 자세를 보여 주는 시간(초)
GAUNTLET_SIZE = {'AWAKE': 1.3, 'CRITICAL': 1.6}
GAUNTLET_ENHANCED_MULT = 1.5
GAUNTLET_RADIUS = 34         # 충격파 반지름(px, 크기 1.0)
GAUNTLET_SPEED = 1050.0
GAUNTLET_LIFE = 0.45
GAUNTLET_COOLDOWN = 0.85      # 11/24 돌진 강타: 0.45 -> 0.85 (세게 박는 대신 공속이 느리다)
# 돌진 강타 (2026-11-24 사용자 요청 "기를 날리는 게 아니라 돌진해서 박는 강력한 공격"): 떼면 몸째 조준 쪽으로 돌진
GAUNTLET_RUSH_MAX = 380.0     # 차징 돌진 거리(px)
GAUNTLET_RUSH_QUICK = 210.0   # 대시·공중 짧은 돌진 거리(px)
GAUNTLET_RUSH_SPEED = 1500.0  # 돌진 속도(px/s). 내리꽂기는 x1.15
GAUNTLET_DIVE_TIME = 0.6      # 내리꽂기는 땅에 닿을 때까지, 길어도 이만큼(초)
GAUNTLET_RUSH_REACH = 30      # 몸 중심에서 주먹까지(px): 여기서 닿은 적에 박힌다
GAUNTLET_RUSH_HIT = 40        # 주먹 판정 반지름(px, 크기 1.0)
GAUNTLET_KNOCK = 900.0        # 맞은 적이 날아가는 처음 속도(px/s, 무게 1·크기 1). 천천히 줄어든다 (weapon.Fling)
GAUNTLET_IMPACT_RADIUS = 110  # 부딪힌 자리 둘레 충격 반지름(px, 크기 1.0)
GAUNTLET_SPLASH = 0.4         # 둘레 충격 피해 = 일격 x (강화면 x2)
# 정비방 업그레이드 (기획서 3.4 표, 0단계 -> 3단계). 게이지 용량·흡수·결핍 방지·대시는 단계마다 일정하게 늘어 items.py에서 계산한다
ENHANCE_COST_LEVELS = (25, 20, 17, 15)              # E 강화 비용(%)
OVERLOAD_RESIST_LEVELS = (0.20, 0.15, 0.10, 0.05)   # 오버로드 폭발 피해(최대 체력 비율)
GROWTH_ATTACK = 0.20         # 기본 성장(공격력) 한 단계: 공격력 +20%
GROWTH_HP = 25               # 기본 성장(체력) 한 단계: 최대 체력 +25
UPGRADE_PRICE_MULT = (1.0, 1.6, 2.6)   # 정비방 값 = 1단계 값 x 이 배율 (3단계는 크게)
# 균열방 (11/19): 처음 들어갈 때 최대 체력의 이 %를 낸다(올림, 체력이 그 이하면 못 들어감). 안에서 둘 중 하나:
# 업그레이드 두 단계 한꺼번에 / 균열의 분노(이번 판 공격력 +RIFT_FURY_ATTACK)
RIFT_HP_COST = 15
# 영구 성장 (11/19, src/meta.py): 판이 끝날 때 받는 헤이즈 결정과 정비사 강화 한 단계의 값
META_PER_ROOM = 2            # 방 하나당 (11/19 사용자 결정 1 -> 2: 스테이지 1 중간에 죽어도 가장 싼 강화 하나)
META_PER_END = 10            # 보스·관문
META_ESCAPE = 30             # 탈출(마지막 구역 클리어)
META_HP = 10                 # 최대 체력 +10 / 단계 (5단계)
META_ATTACK = 0.05           # 공격력 +5% / 단계 (5단계)
META_GAUGE = 5               # 시작 게이지 +5% / 단계 (3단계)
META_DASH = 0.1              # 대시 충전 -0.1초 / 단계 (3단계)
META_KEEPER_PRICE = 25       # 보관인 보관 칸 열기
RIFT_FURY_ATTACK = 0.30
# 헤이즈 사슬 (중거리 제어형). CHAIN_ZONE: 구간 -> (끌 수 있는 적 수, 사거리 배율, 끌려온 적 기절·충돌)
CHAIN_DAMAGE = 20
CHAIN_LASH_MULT = 1.35       # v8: 끌어오지 않는 기본 타격의 피해 배율 (당기기는 모으기 갈래 증강이나 E 강화로)
CHAIN_WALL_STOP = 56         # v8 증강 '벽 걸기': 벽 앞 이만큼에서 멈춘다(px)
CHAIN_RANGE = 420.0          # 노멀 사거리(px). 각성부터 x1.3
CHAIN_ZONE = {'DEAD': (1, 1.0, False), 'FADE': (1, 1.0, False), 'NORMAL': (1, 1.0, False),
              'AWAKE': (2, 1.3, False), 'CRITICAL': (2, 1.3, True), 'OVERLOAD': (2, 1.3, True)}
CHAIN_GAIN = 2               # 끌려온 적 1마리당 게이지(%). 보스는 끌려오지 않아도 맞으면 같은 만큼
CHAIN_SPEED = 1900.0         # 갈고리가 날아가는 속도
CHAIN_RETURN_SPEED = 2600.0  # 빈 갈고리가 돌아오는 속도
CHAIN_PULL_SPEED = 1100.0    # 걸린 적을 끌어오는 속도
CHAIN_PULL_GAP = 40          # 끌려온 적이 멈추는 자리: 플레이어 몸 앞에서 이만큼 떨어진 곳(px)
CHAIN_PULL_MAX_TIME = 0.6    # 이 시간 안에 못 끌어오면(지형에 걸림) 그 자리에서 끝낸다
CHAIN_HOOK_HB = 30           # 갈고리 판정 상자 한 변(px)
CHAIN_STUN = 1.0             # 위험 구간·E 강화: 끌려온 적 기절 시간(초)
CHAIN_CLASH_DAMAGE = 15      # 위험 구간: 함께 끌려온 적끼리 부딪쳐 받는 피해
CHAIN_COOLDOWN = 0.35        # 사슬이 돌아온 뒤 다음 던지기까지
# 무기별 대시·점프 공격 (11/19): 대시 중·직후 = 대시 공격, 공중 = 점프 공격 (철파이프와 같은 규칙)
GAUNTLET_QUICK_RATIO = 0.7   # 건틀릿 대시·점프 공격: 짧은 돌진의 세기 (완충 = 1). 게이지는 쓰지 않는다 (W-A)
CHAIN_DASH_REACH = 1.3       # 사슬 대시: 사거리 x1.3, 한 마리 더
CHAIN_DASH_EXTRA = 1
CHAIN_AIR_MULT = 1.3         # 사슬 점프: 피해 x1.3
CHAIN_ANCHOR_MULT = 1.5      # 끌려오지 않는 적(보스)에게는 갈고리가 박혀 피해 x1.5
# ----- W-B 사슬 개편 (2026-11-29 사용자: 중장거리 휘두르기, 피해는 세지 않게) -----
# 평타 = 휘두르기 3연타. 각도는 조준 방향 기준(도, +는 위쪽으로 돈 쪽): (시작, 끝)
# X2 (2026-11-29 사용자 두 번째 요청, 카데나 참고 docs/reference/X2_chain.md): 1타 앞 채찍 -> 2타 머리 뒤에서 넘겨 내려찍기 ->
# 3타 회오리(던지지 않는다: 몸 둘레를 한 바퀴 반 돌려 감은 뒤 조임). W-B의 '2타 올려침·3타 갈고리'를 대체한다
CHAIN_SWING_PATH = ((60.0, -40.0), (165.0, -55.0), (110.0, -430.0))
CHAIN_SWING_TIME = (0.14, 0.20, 0.42)       # 휘두르는 시간(초)
CHAIN_SWING_REACH = (360.0, 360.0, 300.0)   # 손에서 사슬 끝까지(px). 철파이프 150. 구간 사거리 배율(CHAIN_ZONE)이 곱해진다. H2: 1·2타 300 -> 360 (+20%)
CHAIN_SWING_MULT = (0.7, 0.7, 0.5)          # 피해 배율 (CHAIN_DAMAGE x). 3타는 감길 때 한 번, 다 돈 뒤 조임이 따로 친다
CHAIN_SWING_COOLDOWN = (0.36, 0.42, 0.0)    # 다음 휘두르기까지 (3타는 조임이 끝난 뒤 CHAIN_SNAP_COOLDOWN)
CHAIN_SWING_HALF = 20                       # 사슬 줄 판정 반폭(px)
CHAIN_COMBO_WINDOW = 0.5                    # 이 시간 안에 다시 치면 다음 타로 이어진다
CHAIN_AIR_PATH = (130.0, -170.0)            # 점프 평타: 위 앞에서 앞 아래를 지나 뒤 아래까지 크게 한 번 (300도)
CHAIN_AIR_TIME = 0.24
CHAIN_AIR_REACH = 270.0
CHAIN_AIR_COOLDOWN = 0.45
CHAIN_AIR_HOP = 220.0                       # 공중에서 휘두르면 살짝 떠오른다(px/s)
# 대시 평타 = 쓸어 당기기: 대시로 지나온 길(반폭 CHAIN_SWEEP_HALF)의 적을 모두 걸어 대시가 끝난 자리 앞으로 끌고 온다
CHAIN_SWEEP_HALF = 80
CHAIN_SWEEP_MULT = 1.0
CHAIN_SWEEP_COOLDOWN = 0.4
CHAIN_SWEEP_STUN = 0.35                     # 끌려와 멈춘 뒤 경직(초)
# ----- X2 사슬 다시 (2026-11-29): 3타 회오리·2타 밀어내기·대시 끌림 궤적 -----
CHAIN_SPIN_MULT = CHAIN_SWING_MULT[2]       # 3타 회오리에 감길 때 (10)
CHAIN_SPIN_REACH = (180.0, 300.0)           # 3타 회오리 반지름: 손에서 풀려 나가며 점점 커진다(px, 구간 배율이 곱해진다)
CHAIN_SPIN_TUG = 70                         # 감긴 적이 회오리 안쪽으로 끌리는 거리(px). 주인공 앞까지 끄는 것은 모으기 증강부터
CHAIN_SNAP_MULT = 1.0                       # 다 돈 뒤 감은 적을 한 번에 조인다. 끌어오지 않으면 x CHAIN_LASH_MULT (27 = 예전 한 방)
CHAIN_SNAP_COOLDOWN = 0.45                  # 조임 뒤 다음 1타까지
CHAIN_SNAP_HOP = 480                        # 반사 사슬(증강): 조임에서 이 거리 안의 다음 적으로 사슬이 튕겨 간다(px)
CHAIN_PUSH = 40                             # 2타 내려찍기에 맞은 적이 밀려나는 거리(px)
CHAIN_WHIP_LAG = 0.16                       # 휘두르는 사슬이 끝으로 갈수록 늦게 따라와 휘는 정도 (그리기만)
# 궁극기 '사슬 감옥' v3: 양손으로 사슬을 사방으로 난사 (ULT_HITS - 1번) -> 맞은 적을 주인공 둘레로 끌어당겨 마지막 일격
ULT_CHAIN_RADIUS = 560                      # 난사가 닿는 둘레(px). 전에는 ULT_PRISON_RADIUS 520
ULT_CHAIN_SPOKES = 12                       # 한 번 난사에 뻗는 사슬 갈래 수
ULT_CHAIN_SPOKE_LIFE = 0.2                  # 한 갈래가 뻗었다 돌아오는 시간(초)
ULT_CHAIN_PULL_TIME = 0.22                  # 마지막에 끌어당기는 시간(초)
ULT_CHAIN_RING = (70, 34)                   # 끌려온 적이 서는 자리: 주인공 양옆 첫 자리(px), 그 뒤로 한 마리마다 더
# X2 궁극기 '사슬 감옥' v4: 양손 해방(블러) -> 원형 난사 + 공간을 가로지르는 큰 사슬 -> 회오리로 끌어당김 -> 조임 (단계표 docs/opus/TASKS.md X2)
ULT_CHAIN_RELEASE = 0.20                    # 양손 해방: 사슬이 풀려 나오는 시간(초). 끝에 첫 방출 + 블러
ULT_CHAIN_VOLLEY_GAP = 0.11                 # 난사 사이(초). 난사는 ULT_HITS - 2번, 회오리 끌어당김이 한 몫, 조임이 마지막 한 몫
ULT_CHAIN_CROSS = 2                         # 난사마다 공간을 가로지르는 큰 사슬 수
ULT_CHAIN_VORTEX_TIME = 0.30                # 회오리 고리가 바깥에서 주인공 둘레로 조여 드는 시간(초)
# G1 (11/29 사용자 "당길 때 땅 주인공 쪽으로 사슬 다 당겨서 몸쪽에 사슬 다 올 때 블러 또 한번"): 회오리 동안 양쪽 땅을 따라
# 사슬이 몸 쪽으로 감겨 들어오고, 다 감긴 순간(gather) 블러 -> ULT_CHAIN_GATHER초 뒤 조임
ULT_CHAIN_REELS = 3                         # 한쪽 땅에 깔려 감겨 오는 사슬 수 (적 없이도 보이게)
ULT_CHAIN_REEL_LIFT = 6                     # 땅 사슬을 발바닥보다 이만큼 위에 (바닥 타일에 묻히지 않게)
ULT_CHAIN_REEL_BODY = 18                    # 다 감기면 사슬 끝이 몸 가운데에서 이만큼 (몸에 닿은 자리)
ULT_CHAIN_REEL_TOUCH = 52                   # 손에서 내려온 땅 사슬이 땅에 닿는 자리 (몸 가운데에서)
ULT_CHAIN_GATHER = 0.18                     # 다 감긴 뒤 조임까지 (초). 이 동안 둘째 블러가 번진다. 회오리+이것이 피해 숫자 합치기 창(0.52초) 안에
ULT_CHAIN_GATHER_BLUR = 0.24                # 둘째 블러 길이 (초). 조임 연출(FinisherCut)이 블러를 걷기 전에 거의 끝나게
ULT_CHAIN_NAME_LIFT = 300                   # 기술 이름 글자를 주인공 머리 위 이만큼에 (난사·회오리와 겹치지 않게)
# ----- Y2 사슬 (2026-11-29 사용자 세 번째: "크게 원으로 휘두르는 것이 아니라 앞으로 채찍처럼 ... 3타만 원으로" /
# "찍기( 공중 차징 공격)과 대시 평타 3타효과를 변경" / "궁극기 사용시 사슬들에게도 쌍권총 궁극기처럼 광원효과") -----
# 평타 1·2타(와 점프 평타) = 앞으로 뻗는 채찍: 조준선에서 CHAIN_LASH_TILT도 비낀 쪽에서 조준선으로 모이며 쭉 뻗고(판정은 뻗는 선),
# 끝이 CHAIN_LASH_CRACK 시점(0~1)에 '딱' 튕긴 뒤 되감긴다. 피해·사거리·쿨다운은 X2 그대로 (CHAIN_SWING_MULT·REACH·COOLDOWN)
CHAIN_LASH_TILT = (16.0, -16.0)             # 1타 위 -> 앞, 2타 아래 -> 앞 (도, 조준 기준 +가 위)
# (CHAIN_LASH_TIME·CHAIN_LASH_CRACK은 H2 블록에서 다시 정한다. Y2: (0.22, 0.28), ((0.48,), (0.40, 0.66)))
CHAIN_LASH_BACK = 0.4                       # 되감긴 끝의 길이 (사거리 x)
CHAIN_AIR_LASH = True                       # 점프 평타도 채찍 (False면 X2의 공중 크게 휘두르기)
CHAIN_AIR_TILT = 22.0                       # 점프 채찍: 위에서 조준선으로
# H3 (2026-11-29 사용자 "사슬 점프 평타 마우스 위치로 공격(대각 아래, 아래)추가"): 점프 채찍은 조준 벡터 그대로 뻗는다(8방향으로 끊지 않음).
# 아래로 쳐서 땅에 닿으면 땅까지만 뻗고 끝이 땅 윗면에서 '딱' 튕겨 오른다: (튕겨 오르는 높이 px, 걸리는 몫 0~1)
CHAIN_AIR_BOUNCE = (46.0, 0.34)
# 궁극기 사슬 빛 (쌍권총 '기탄 포격'처럼 빛 층 + 어두운 바탕): 심지(작은 빛 점) 간격·번짐(큰 빛) 간격(px)과 세기
ULT_CHAIN_LIGHT_CORE = (14, 0.55)
ULT_CHAIN_LIGHT_HALO = (46, 0.30)
ULT_CHAIN_LIGHT_TIP = 0.95                  # 갈고리 끝 밝은 점
ULT_CHAIN_SPOKE_GLOW = 0.65                 # 난사 갈래 빛 세기 (12갈래가 겹친다)
ULT_CHAIN_LIGHT_SKIP = 70                   # 갈래 빛은 손에서 이만큼 떨어진 곳부터 (주인공 둘레가 하얗게 뭉치지 않게)
ULT_CHAIN_TAIL = 6                          # 날아가는 갈래 끝이 지나온 자리 수 (꼬리 빛)
ULT_CHAIN_DIM = 0.42                        # 궁극기 동안 깔리는 어두운 바탕 세기 (빛이 돋보이게)
# 찍기 착지 = 균열 사슬: 땅에 박힌 사슬이 사방(바닥 좌우 + 비스듬히 위)으로 갈라져 뻗고, 맞은 적은 땅에서 솟은 사슬에 묶인다
CHAIN_QUAKE_CRACKS = 8
CHAIN_QUAKE_TIME = 0.55                     # 갈라져 뻗고 -> 머물고 -> 땅으로 꺼지는 시간(초)
# 대시 3타(표식 처형) = 사슬이 적을 휘감아(고리 CHAIN_EXEC_COILS개가 조여 듦) 조이는 마무리. 피해는 처형 그대로
CHAIN_EXEC_COILS = 4
# ----- H2 사슬 (2026-11-29 사용자: "사슬 차징 공격시 파이프 원형 공격이 나가는데 다른 공격이 나가도록" /
# "일반공격 1, 2타 범위를 조금더 늘리고, 뭔가 더 채찍처럼 나갈 수는 없나?") -----
# 평타 1·2타 채찍의 모양: 사슬을 CHAIN_LASH_SEGS 마디로 나누고, 마디마다 '감긴 각도(WIND) -> 조준선'으로 눕는 때를 손에서 끝으로
# 늦춘다(시간차 = 파동이 손에서 끝으로 전해진다). 끝 마디가 가장 늦게(첫 '딱' 시점), 가장 빠르게 눕는다. 판정은 '딱'의 순간에만 선을 따라.
CHAIN_LASH_TIME = (0.26, 0.30)              # 감고 -> 파동 -> '딱' -> 더 뻗음 -> 되감기 (초). 쿨다운(0.36·0.42)보다 짧아 연타 속도는 그대로
CHAIN_LASH_CRACK = ((0.40,), (0.36, 0.68))  # '딱' 시점 (1타 한 번, 2타는 되튀는 두 번째 파동이 끝에서 한 번 더)
CHAIN_LASH_WIND = (150.0, -135.0)           # 1타는 머리 위 뒤로 감겼다 앞으로, 2타는 아래 뒤로 감겼다 앞으로 (도, 조준 기준 +가 위)
CHAIN_LASH_SEGS = 14                        # 그리기·모양 계산 마디 수
CHAIN_LASH_FIRE0 = 0.06                     # 손 쪽 마디가 눕기를 마치는 때 (0~1). 끝 마디는 '딱' 시점에
CHAIN_LASH_TURN = 0.12                      # 마디 하나가 감긴 각도에서 조준선까지 눕는 데 걸리는 몫 (0~1)
CHAIN_LASH_OVER = (1.07, 14.0)              # 펴진 뒤 더 뻗는 길이 배율, 끝이 반대쪽으로 넘어가는 각도(도) -> 되튐
CHAIN_LASH_RIPPLE = 30.0                    # 2타 두 번째 파동의 휨(도)
CHAIN_LASH_RECOIL = 70.0                    # 되감길 때 끝이 감긴 쪽으로 말려 드는 각도(도)
CHAIN_LASH_GHOSTS = 6                       # 끝 잔상 수 (끝이 지나온 자리에 옅은 빛)
CHAIN_LASH_SHOCK = 46                       # '딱' 순간 끝의 작은 충격파 반지름(px)
# 지상 차징: 후보 셋을 실제 창에서 찍어 보고 'serpent'를 골랐다 (이유는 docs/opus/TASKS.md H2). 나머지는 비교용으로 남긴다.
# H4 (11/29 사용자 "양옆으로 사슬을 펼쳐서 주변으로 끌어오고 속박 후 맞은 적이 있다면 평타3타 회전베기"): 기본값을 'spread'로.
CHARGE_CHAIN_STYLE = 'spread'               # 'spread' 양옆 펼침 + 끌기 + 속박 + 3타 회오리 / 'serpent' 땅을 기는 사슬 / 'harpoon' 작살 / 'cross' X자 / 'circle' H2 전 원형
# serpent: 손에서 땅으로 내리꽂힌 사슬이 바닥을 따라 뱀처럼 꿈틀대며 앞으로 기어가(speed, 사거리 reach x 사슬 사거리 배율) 지나는
# 땅 위의 적을 물어(bite) 묶고, 멈추면 hold초 뒤 묶인 적을 한꺼번에 조이며(squeeze) 주인공 쪽으로 drag px 끌어온다. 벽·낭떠러지에서 멈춘다.
# 피해 합 bite + squeeze = 예전 차징(CHARGE_CHAIN mult 2.0)과 같다. 땅에서 높이 뜬 적은 닿지 않는다(바닥에서 high px 위까지).
CHARGE_SERPENT = dict(bite=0.6, squeeze=1.4, reach=560.0, speed=1300.0, hold=0.10, drag=110.0, high=90.0,
                      wiggle=(22.0, 110.0), squeeze_time=0.22, back_speed=2600.0,
                      lift=12.0)   # H3: 땅을 기는 사슬을 바닥선에서 lift px 위에 (꿈틀거림은 위로만, 고리·갈고리가 묻히지 않게)
# spread (H4): 손에서 발밑 땅에 내리꽂힌 사슬 두 줄이 왼쪽·오른쪽으로 동시에 땅을 따라 펼쳐진다(speed, 사거리 reach x 사슬 사거리 배율,
# serpent의 땅 규칙 그대로 - 벽·턱·낭떠러지에서 멈추고 바닥선 lift px 위로만). 지나는 땅 위의 적을 물어(bite) 묶고, 두 줄이 다 멈추면
# hold초 뒤 묶인 적을 주인공 앞(pull_gap px)까지 pull_speed로 끌어오고(최대 pull_time초, 보스·끌 수 없는 적은 그 자리), 끌려온 적을
# 속박(bind 피해 + stun초 경직, 고리가 조여 붙음)한 뒤 bind_time초에 평타 3타 회오리(같은 경로·시간·반지름, 감길 때 whirl)와
# 끝 조임(snap, 보스 가산 없음)이 이어진다. 아무도 안 걸리면 회오리 없이 거둔다(헛방).
# 한 적 피해 합 bite + bind + whirl + snap = 2.0 = 예전 차징(CHARGE_CHAIN mult)과 같다.
CHARGE_SPREAD = dict(bite=0.3, bind=0.2, whirl=0.5, snap=1.0, reach=560.0, speed=1800.0, hold=0.05,
                     pull_speed=2400.0, pull_time=0.26, pull_gap=40.0, bind_time=0.14, stun=0.7,
                     high=90.0, wiggle=(18.0, 110.0), back_speed=3000.0, lift=12.0,
                     # H7 (2026-11-29 사용자 "사슬 차징 시 땅으로 사슬날리지 말고 공중으로 날려"): path 'air'면 두 줄이 땅을 기지 않고
                     # 손(가슴 높이)에서 양옆 공중으로 날아간다. 길은 끝으로 갈수록 rise px까지 살짝 위로 휘고, 날아가는 동안 위아래로
                     # sway (폭 px, 물결 길이 px)만큼 출렁인다(판정은 출렁임 없는 길). 판정은 길 둘레 width px 안에 몸이 닿는 적
                     # (공중에 뜬 적·나는 적, 땅의 작은 적까지). 벽·천장·공중의 단단한 칸에서 멈춘다. 'ground'는 H4의 땅 길.
                     path='air', rise=24.0, width=54.0, sway=(10.0, 150.0))
# harpoon: 조준 쪽으로 아주 길게 던져 선 위의 적을 모두 꿰고 끌어온다 (E 강화 일격 '관통 갈고리'와 거의 같아 고르지 않음)
CHARGE_HARPOON = dict(mult=2.0, reach=1.6)
# cross: 사슬 두 줄을 X자로 교차해 앞을 두 번 후려친다 (줄마다 mult, 한 적이 최대 4번)
CHARGE_CROSS = dict(mult=0.5, reach=340.0, angle=40.0, time=0.12, gap=0.16)
PIPE_REACH = 150            # 몸 중심에서 닿는 거리(px)
PIPE_ARC_DEG = 65           # 조준 방향 기준 좌우 각도(도). 적 중심이 이 부채꼴 안이면 맞는다
PIPE_COOLDOWN = (0.30, 0.30, 0.55)  # 1·2·3타 뒤 다음 공격까지 (3타 뒤는 길게)
PIPE_COMBO_WINDOW = 0.55    # 이 시간 안에 다시 치면 다음 타로 이어진다
PIPE_FINISHER_MULT = 1.5    # 3타 대미지 배율
PIPE_FINISHER_GAIN = 6      # 3타 명중 시 게이지 (일반 타격은 GAIN_HIT)
HIT_STOP = 0.045            # 명중 시 화면이 잠깐 멈추는 시간(초)
KILL_STOP = 0.07            # v7 처치 순간 멈춤(초)
KILL_FLASH = 0.05           # v7 처치 순간 화면 번쩍임(초, 번쩍임 줄이기면 없음)
HIT_STOP_DAMAGED = 0.07     # 내가 맞았을 때 멈추는 시간(초)

# 화면 흔들림 (trauma 방식: 충격마다 trauma가 오르고 시간에 따라 줄며, 흔들림 폭은 trauma의 제곱에 비례한다)
SHAKE_MAX_OFFSET = 9        # 최대 흔들림(px, 정수로만 그린다)
SHAKE_DECAY = 2.2           # 초당 줄어드는 trauma
SHAKE_HIT = 0.16            # 일반 타격
SHAKE_FINISHER = 0.38       # 파이프 3타
SHAKE_KILL = 0.30           # 적 처치
SHAKE_DAMAGED = 0.5         # 내가 맞음
SHAKE_OVERLOAD = 1.0        # 오버로드 폭발
SHAKE_SLAM = 0.6            # v7 땅 강타(내려찍기·건틀릿 완충·보스 착지) 기본 세기, power를 곱한다

# 적 (hb = 충돌 박스 너비·높이, 스프라이트 키에서 위쪽 여유를 뺀 값)
# sight_dy: 이 높이 차(px) 안에 플레이어가 있어야 발견, reach_dy: 이 높이 차 안일 때만 공격(투척병은 같은 층만 노린다)
# leap: 위층의 플레이어를 쫓아 뛰어오르는 속도(0이면 못 뛴다)
# moves: (기술, 가중치) 목록. 첫 기술이 기본기(첫 공격). 기술 정의는 src/enemy.py MOVES
# speed_jitter: 적마다 이동 속도가 이 범위에서 조금씩 다르다, stagger: 가끔 비틀거리며 멈춤, retreat: 공격 뒤 물러나는 시간(초)
# approach: 이보다 멀면 다가오고 가까우면 멈춰 선다(투척병), back_speed: 뒷걸음 속도 배율
# patrol: 플레이어를 보기 전 제자리 좌우로 순찰하는 거리(px), keep_away: 이보다 가까우면 뒤로 뛴다, super_armor: 공격 중 경직 없음
ENEMY_STATS = {
    'slum': dict(hp=90, hb=(42, 102), speed=210.0, sight=700, sight_dy=480, attack_range=95, reach_dy=200, damage=12,
                 windup=0.45, attack_time=0.15, cooldown=1.1, gain_on_hit=0, sprite='enemy_slum_idle',
                 leap=1250.0, moves=[('swing', 3), ('combo', 2), ('lunge', 2)], lunge_speed=560.0,
                 speed_jitter=(0.85, 1.15), stagger=True, retreat=0.25, patrol=110,
                 frames=dict(walk='enemy_slum_walk', attack='enemy_slum_attack', hurt='enemy_slum_hurt')),
    'thrower': dict(hp=45, hb=(48, 108), speed=110.0, sight=900, sight_dy=130, attack_range=820, reach_dy=130, damage=10,
                    windup=0.55, attack_time=0.1, cooldown=2.2, gain_on_hit=0, sprite='enemy_thrower_idle',
                    projectile_speed=620.0, leap=0.0, moves=[('throw', 3), ('volley', 1), ('lob', 2)], keep_away=300,
                    approach=600, back_speed=0.8, walk_px=34.0,      # 11/21 T30: 600px보다 멀면 걸어서 다가오고, 300px 안이면 물러난다
                    frames=dict(walk='enemy_thrower_walk', back='enemy_thrower_back', attack='enemy_thrower_throw', hurt='enemy_thrower_hurt')),
    # 사냥개: 빠르고 약하다. 멀리서 달려와 물고, 위층도 뛰어오른다. walk_px: 달리기 프레임 한 장이 지나가는 거리(보폭이 커서 길게)
    'hound': dict(hp=50, hb=(84, 70), speed=400.0, sight=900, sight_dy=480, attack_range=110, reach_dy=120, damage=9,
                  windup=0.28, attack_time=0.12, cooldown=0.9, gain_on_hit=0, sprite='enemy_hound_idle', leap=1300.0,
                  moves=[('bite', 2), ('pounce', 3)], speed_jitter=(0.9, 1.1), retreat=0.55, patrol=160, walk_px=62.0,
                  frames=dict(walk='enemy_hound_run', attack='enemy_hound_bite', pounce='enemy_hound_pounce',
                              hurt='enemy_hound_hurt')),
    # 간수: 느리고 단단하다. 휘두르기 전 예고가 길고 맞으면 아프다. frames의 기술 이름 키는 그 기술 전용 동작 그림
    'guard': dict(hp=150, hb=(54, 126), speed=120.0, sight=700, sight_dy=300, attack_range=125, reach_dy=200, damage=22,
                  windup=0.8, attack_time=0.2, cooldown=1.8, gain_on_hit=0, sprite='enemy_guard_idle', leap=0.0,
                  moves=[('swing', 3), ('heavy', 2), ('bash', 2)], bash_speed=640.0, wave_damage=8, super_armor=True,
                  patrol=80, walk_px=40.0,
                  frames=dict(walk='enemy_guard_walk', attack='enemy_guard_swing', heavy='enemy_guard_heavy',
                              bash='enemy_guard_bash', hurt='enemy_guard_hurt')),
    # 공장 새 적 (11/22 v5, src/enemy_kinds.py, Codex T36·T37)
    # 용접 드론: 날아서 플레이어 머리 위 hover px에 머물다 아래로 불꽃(폭 flame_w). attack_range는 가로로 이만큼 가까우면 뿜는다
    'drone': dict(hp=45, hb=(80, 64), speed=240.0, sight=950, sight_dy=700, attack_range=60, reach_dy=700, damage=14,
                  windup=0.75, attack_time=0.55, cooldown=1.7, gain_on_hit=0, sprite='enemy_drone_idle', leap=0.0,
                  moves=[('torch', 1)], hover=250, flame_w=56),
    # 자폭 수레: 굴러와 예고 뒤 터진다(반경 blast_r, 플레이어 피해 damage). 맞으면 되밀려 굴러가 적·벽에 닿으면 터진다(적 피해 blast_enemy)
    'cart': dict(hp=70, hb=(100, 70), speed=290.0, sight=950, sight_dy=220, attack_range=120, reach_dy=160, damage=22,
                 windup=0.8, attack_time=0.05, cooldown=1.0, gain_on_hit=6, sprite='enemy_cart_idle', leap=0.0,
                 moves=[('arm', 1)], walk_px=26.0, blast_r=170, blast_enemy=60, return_speed=820.0,
                 frames=dict(walk='enemy_cart_roll', attack='enemy_cart_arm', hurt='enemy_cart_hurt')),

    # 구역 새 적 (11/22 v5, src/enemy_kinds.py, Codex T38~T42). 감시 눈·결정 기사·헤이즈 망령은 탑(스테이지 3), 쥐 떼·무당은 슬럼(스테이지 1)
    # 감시 눈: 벽에 붙은 포탑. 예고(렌즈가 밝아짐, 조준선) -> 레이저가 바닥을 훑는다(sweep rad). attack_range는 보이는 거리
    'eye': dict(hp=40, hb=(96, 96), speed=0.0, sight=1100, sight_dy=800, attack_range=1000, reach_dy=800, damage=12,
                windup=1.0, attack_time=0.7, cooldown=2.6, gain_on_hit=0, sprite='enemy_eye_idle', leap=0.0,
                moves=[('laser', 1)], beam_w=34, sweep=0.5),
    # 결정 기사: 걷다가 멀면 사라졌다 플레이어 옆에 나타나 벤다(blink_min~blink_max px 떨어져 있을 때, blink_cd 초마다). 가까우면 그냥 벤다
    'knight': dict(hp=110, hb=(52, 120), speed=140.0, sight=900, sight_dy=300, attack_range=150, reach_dy=160, damage=16,
                   windup=0.5, attack_time=0.3, cooldown=1.6, gain_on_hit=0, sprite='enemy_knight_idle', leap=0.0,
                   moves=[('slash', 1), ('blink', 1)], patrol=60, walk_px=44.0, blink_min=300, blink_max=900, blink_cd=4.0,
                   frames=dict(walk='enemy_knight_walk', attack='enemy_knight_slash', hurt='enemy_knight_hurt')),
    # 헤이즈 망령: 벽을 통과해 천천히 다가와 팔을 뻗어 빨아들인다(맞으면 게이지 gain_on_hit만큼 더 줄어든다). 맞으면 오래 흐트러진다
    'wraith': dict(hp=60, hb=(64, 100), speed=110.0, sight=1000, sight_dy=700, attack_range=140, reach_dy=700, damage=6,
                   windup=0.7, attack_time=0.3, cooldown=2.2, gain_on_hit=-8, sprite='enemy_wraith_idle', leap=0.0,
                   moves=[('grab', 1)], hover_side=110, stun=0.45),
    # 헤이즈 쥐: 작고 빠르고 한 대에 죽는다. 무리(PACK_SIZE마리)로 나온다. 사냥개처럼 물거나 덮친다
    'rat': dict(hp=18, hb=(64, 36), speed=340.0, sight=900, sight_dy=300, attack_range=70, reach_dy=80, damage=5,
                windup=0.25, attack_time=0.1, cooldown=0.8, gain_on_hit=0, sprite='enemy_rat_idle', leap=1250.0,
                moves=[('bite', 2), ('pounce', 3)], speed_jitter=(0.9, 1.2), retreat=0.3, patrol=120, walk_px=48.0,
                frames=dict(walk='enemy_rat_run', attack='enemy_rat_bite', pounce='enemy_rat_bite', hurt='enemy_rat_hurt')),
    # 누더기 무당: 뒤에서 거리를 두고(keep_away~approach) 보호막 없는 다른 적에게 보호막(shield_hp)을 건다. 직접 공격은 없다
    'shaman': dict(hp=45, hb=(46, 112), speed=105.0, sight=900, sight_dy=400, attack_range=650, reach_dy=300, damage=0,
                   windup=0.7, attack_time=0.1, cooldown=3.0, gain_on_hit=0, sprite='enemy_shaman_idle', leap=0.0,
                   moves=[('cast', 1)], keep_away=320, approach=520, back_speed=0.9, shield_hp=40, shield_range=650,
                   patrol=60, walk_px=40.0,
                   frames=dict(walk='enemy_shaman_walk', attack='enemy_shaman_cast', hurt='enemy_shaman_hurt')),
}
# 적 동작 프레임 세트: 접두어 -> (프레임 수, 발 기준점 x, 발 기준점 y). 파일은 assets/sprites/unified/<접두어>_<번호>.png
ENEMY_FRAMES = {'enemy_slum_walk': (4, 43, 118), 'enemy_slum_attack': (3, 35, 119), 'enemy_slum_hurt': (1, 39, 118),
                'enemy_thrower_throw': (3, 41, 124), 'enemy_thrower_hurt': (1, 32, 124)}
ENEMY_FRAMES.update({'boss_crasher_idle': (2, 96, 205), 'boss_crasher_smash': (3, 94, 246), 'boss_crasher_charge': (2, 100, 174),
                     'boss_crasher_leap': (3, 114, 210), 'boss_crasher_hurt': (1, 96, 196)})
# 그림 안에서 발이 캔버스 바닥보다 떠 있게 그려진 프레임의 뜬 높이(px). 이미 공중에 있는 몸에 또 띄우지 않도록 기준점을 낮춘다
ENEMY_FRAME_LIFT = {('boss_crasher_leap', 2): 41}
BOSS_IDLE_FRAME_TIME = 0.45      # 크래셔 대기 두 프레임이 바뀌는 간격(초)
BOSS_LAND_POSE_TIME = 0.3        # 도약 착지 자세를 보여 주는 시간(초)
# 경직 저항(초): 적이 경직에서 풀린 뒤 이 시간 동안은 맞아도 끊기지 않는다. 연타만으로 적을 묶어 두지 못하게 해서
# 예고(깜빡임)를 보고 피하는 플레이가 이득이 되게 한다. 적마다 ENEMY_STATS의 stagger_guard로 바꿀 수 있다
ENEMY_STAGGER_GUARD = 0.9
ENEMY_WALK_FRAME_PX = 44.0       # 적 걷기 프레임 한 장이 지나가는 이동 거리(px)
BOSS_LEAP_TIME = 0.8             # 보스 도약 체공 시간(초). 기둥·벽 뒤에 숨은 플레이어에게 넘어가 내려찍는다
BOSS_LEAP_SPEED_CAP = 760.0
BOSS_LAND_RADIUS = 210           # 도약 착지 충격 반경(px)
BOSS_LAND_DAMAGE = 20
# 크래셔 헤이즈 증기 분출(기획 3.2): 닿으면 게이지 +12% (피해 없음). 충격파(-20%)와 반대로 게이지를 올려 오버로드 쪽으로 민다.
# 게이지가 낮을 때는 일부러 들어가 채울 수도 있다
STEAM_GAUGE = 12

# 보스 크래셔 (기획 3.2: 충격파 게이지 -20%, 돌진은 변화 없음). 같은 표에 두고 Boss 클래스가 패턴을 쓴다
ENEMY_STATS['crasher'] = dict(
    hp=700, hb=(100, 180), speed=150.0, sight=2600, sight_dy=900, attack_range=190, reach_dy=260, damage=18,
    windup=0.5, attack_time=0.2, cooldown=0.9, gain_on_hit=0, sprite='boss_crasher_idle', leap=0.0,
    charge_speed=950.0, charge_time=0.55, charge_damage=24, wave_speed=520.0, wave_damage=12, wave_gauge=-15)
LEAP_COOLDOWN = 1.4          # 뛰어오른 뒤 다음 도약까지(초)
SPIKE_DAMAGE = 15            # 가시에 닿았을 때 피해 (게이지는 피격과 같이 -5)
SPIKE_BOUNCE = 900.0         # 가시에 닿으면 위로 튕겨 나가는 속도(px/s)
SPIKE_HEIGHT = 30            # 가시 타일에서 실제로 찌르는 높이(px, 타일 아래쪽)
# 헤이즈 조각 (재화). 적을 처치하면 떨어뜨리고, 정비방 업그레이드에 쓴다 (정비방은 3주차)
# 최종 보스 아크 (기획서 3.2, src/ark.py). 3페이즈, 게이지를 위아래로 크게 흔든다. 경직 없음
ENEMY_STATS['ark'] = dict(
    hp=1000, hb=(60, 150), speed=120.0, sight=2600, sight_dy=900, attack_range=170, reach_dy=260, damage=18,
    windup=0.6, attack_time=0.3, cooldown=1.1, gain_on_hit=0, sprite='boss_ark_idle', leap=0.0, walk_px=34.0)
# 게이지 수치는 '맞았을 때 최종 변화'(피격 기본 손실 LOSS_DAMAGED -5까지 합친 값). 코드는 gauge_delta = NET - LOSS_DAMAGED로 넘긴다
ARK_BULLET_NET = 5            # 헤이즈 탄막: 탄환 1발당 +5%
ARK_BULLET_DAMAGE = 6
ARK_BULLET_SPEED = 560.0
ARK_BULLET_COUNT = (5, 7, 9)  # 페이즈별 부채꼴 탄 수
ARK_BULLET_SPREAD = 50.0      # 부채꼴 전체 각도(도)
ARK_SLASH_NET = -10           # 순간이동 베기 (피해는 ENEMY_STATS['ark']['damage'])
ARK_SLASH_RANGE = 190         # 베기 앞쪽 사거리(px)
ARK_VANISH_TIME = 0.3         # 안개로 흩어지는 시간(초) 뒤 플레이어 옆에 나타난다
ARK_APPEAR_TIME = 0.45        # 나타난 뒤 베기 예고(초). 앞쪽 절반은 웅크린 '나타남' 자세, 뒤쪽은 손날을 당긴 자세
ARK_TELEPORT_GAP = 150        # 플레이어 뒤쪽 이 거리에 나타난다(px)
ARK_ABSORB_NET = -25          # 흡수 파동: 방 양끝에서 아크 쪽으로 조여 든다
ARK_OVERCHARGE_NET = 25       # 과충전 파동: 아크에서 바깥으로 퍼진다
ARK_WAVE_DAMAGE = 10
ARK_WAVE_SPEED = 520.0
ARK_WAVE_H = 80               # 파동 높이(px): 점프(약 225px)로 넘을 수 있다
ARK_FIELD_RATE = 5.0          # 오염 장판 위에 서 있으면 초당 +5%
ARK_FIELD_W = (300, 340, 400)  # 페이즈별 장판 폭(px)
ARK_FIELD_TIME = (5.0, 6.0, 7.0)   # 장판이 남는 시간(초)
ARK_PHASES = (0.66, 0.33)     # 체력 비율이 이 아래로 내려가면 2페이즈, 3페이즈
ARK_DEATH_FALL = 0.6          # 쓰러질 때 무릎 꿇은 자세(사망 1)를 보여 주는 시간(초), 그 뒤 엎어짐(사망 2)
SHARDS_PER_KILL = {'slum': 1, 'thrower': 2, 'hound': 1, 'guard': 3, 'drone': 2, 'cart': 2, 'eye': 2, 'knight': 4, 'wraith': 3, 'rat': 1, 'shaman': 3, 'crasher': 10, 'ark': 20}
# 정예 적 (11/21 퀄리티 계획 2-4): 일반 적에 수식어. 색 테두리와 이름으로 표시, 조각 2배
ELITE_MODS = {
    'swift': dict(name='질주', color=(90, 235, 220), speed=1.35, windup=0.8),
    'tough': dict(name='강철', color=(150, 180, 230), hp=2.2, weight=1.6),
    'volatile': dict(name='폭발', color=(255, 150, 60)),
}
ELITE_CHANCE = {'stage1': 0.10, 'stage2': 0.18, 'stage3': 0.25}   # 적 하나가 정예일 확률 (은신처·그 밖은 0)
ELITE_SHARD_MULT = 2
ELITE_BURST_DELAY = 0.6        # 폭발 정예가 쓰러진 뒤 터지기까지 (예고 고리가 조여 든다)
ELITE_BURST_RADIUS = 170
ELITE_BURST_DAMAGE = 14
ELITE_BURST_NET = 8            # 폭발에 맞으면 게이지 최종 +8% (헤이즈가 스며든다)

# E 강화 일격 (1회성): 게이지 ENHANCE_COST를 쓰면 **다음 공격 한 번**이 강화 일격이 된다. 쓰고 나면 사라진다.
# 강화 일격은 대미지가 크고 사거리·부채꼴이 넓으며, 맞은 적마다 안개 폭발이 일어나 주변 적에게 피해를 준다.
ENHANCE_DAMAGE_MULT = 2.5
ENHANCE_REACH_MULT = 1.5
ENHANCE_ARC_BONUS_DEG = 25
ENHANCE_BLAST_RADIUS = 190     # 맞은 적 주위로 퍼지는 안개 폭발
ENHANCE_BLAST_DAMAGE = 30
ENHANCE_STRIKE_COOLDOWN = 0.65  # 강화 일격 뒤 다음 공격까지

# 특수 공격 (대시 평타, 점프 평타). 아무 키 없이 상황으로 정해진다: 대시 중·직후 공격 = 대시 평타, 공중 공격 = 점프 평타
DASH_ATTACK_WINDOW = 0.22       # 대시가 끝난 뒤에도 이 시간(초) 안에 공격하면 대시 평타
DASH_STRIKE_MULT = 1.4          # 대미지 배율
DASH_STRIKE_HALF_WIDTH = 70     # 대시로 지나온 경로(직선) 양옆으로 이 반폭(px) 안의 적을 모두 벤다 (관통)
DASH_STRIKE_ENHANCED_HALF_WIDTH = 115   # 강화된 대시 평타는 경로 양옆이 더 넓다
DASH_STRIKE_COOLDOWN = 0.40
# 대시 공격 v2 (2026-11-24 사용자 요청 "이나리 같은 대시 공격"): 무기 4종 공통. weapon.dash_mark
# ----- 두 무기 조합 (v8 1절, src/combo.py): 각인과 격발 -----
IMPRINT_TIME = 4.0            # 각인이 남는 시간(초)
IMPRINT_LOCK = 2.0            # 격발된 적이 다시 각인되지 않는 시간(초)
DETONATE_DAMAGE = 14.0        # 격발의 추가 피해 (게이지 구간 배율을 따른다)
DETONATE_GAUGE = 2.0          # 격발하면 오르는 게이지(%)
DETONATE_SWAP_REFUND = 1.0    # 격발하면 줄어드는 교체기 쿨다운(초)
DETONATE_CRUSH = 2.0          # 건틀릿 격발 '분쇄'의 피해 배율
DETONATE_LAUNCH = 640.0       # 분쇄가 적을 띄우는 속도(px/s)
DETONATE_LAUNCH_HOLD = 0.6    # 뜬 동안 움직이지 못하는 시간(초)
DETONATE_BURST_RADIUS = 170   # 쌍권총 격발 '폭발탄'의 반지름(px)
DETONATE_BURST_RATIO = 0.6    # 폭발탄이 둘레 적에게 주는 피해 비율
# 교체기: 무기를 바꾸는 순간(Tab·1·2) 들어오는 무기의 기술이 나간다. 쿨 중이면 그냥 바뀐다
SWAP_COOLDOWN = 3.0           # 교체기 쿨다운(초)
SWAP_FOLLOW = 0.12            # 교체기 뒤 바로 이어 칠 수 있게 남기는 공격 쿨다운(초)
SWAP_PIPE_MULT = 1.3          # 철파이프 '발도 베기': 피해 배율
SWAP_PIPE_REACH = 1.45        #   사거리 배율 (넓게 벤다)
SWAP_PIPE_LUNGE = 460.0       #   한 발 내딛는 속도(px/s)
SWAP_PISTOL_MULT = 0.8        # 쌍권총 '물러나 쏘기': 한 발의 피해 배율 (3발)
SWAP_PISTOL_HOP = 620.0       #   뒤로 물러나는 속도(px/s)
SWAP_GAUNTLET_MULT = 1.2      # 건틀릿 '올려치기': 피해 배율
SWAP_GAUNTLET_REACH = 1.15    #   사거리 배율
SWAP_LAUNCH = 600.0           #   적을 띄우는 속도(px/s)
SWAP_CHAIN_MULT = 0.8         # 사슬 '낚아채기': 피해 배율
SWAP_CHAIN_RANGE = 520        #   끌어올 수 있는 거리(px)
SWAP_CHAIN_TIME = 0.2         #   끌려오는 시간(초)
# O5 강화 교체기 (2026-11-26, docs/plan_v8.md 3절): 강화 1~2단계가 준비된 채 교체기가 나가면 세진다 (3단계는 궁극기라 쓰지 않는다)
SWAP_ENHANCE_MULT = {1: 1.5, 2: 2.0}   # 강화 단계 -> 교체기 피해·범위 배율
SWAP_ENHANCE_SPREAD = 220     # 강화 교체기에 맞은 적 둘레 이 거리(px) 안 적에게도 들어오는 무기의 각인이 묻는다
BOSS_KILL_ZOOM_ON = True      # O6: 보스를 쓰러뜨린 순간 화면이 그쪽으로 고르게 당겨졌다 돌아온다 (False면 끈다)
BOSS_KILL_ZOOM = (0.06, 0.25, 0.35)   # (당기는 비율, 당기는 시간, 돌아오는 시간) 실제 시간 초
SWAP_ENHANCE_WINDOW = 0.6     # 교체기 뒤 이 시간(초) 안의 그 무기 타격이 각인을 퍼뜨린다 (탄환·끌어오기는 늦게 맞는다)
# ----- 물결 전투 (v8 5-2, src/stage.py): 전투방의 적이 물결로 나온다 -----
# v8 이벤트 방 (2026-11-25, 계획 5-4, src/events.py)
SPRING_NORMAL = 35            # 헤이즈 샘 '가라앉히기': 게이지를 이 값으로 (노멀 구간)
SPRING_AWAKE = 65             # '끌어올리기' (각성 구간)
SPRING_CRITICAL_BELOW = 5     # '들이붓기': 한계보다 이만큼 아래 (위험 구간)
DEAL_BLOOD_HP = 30            # 떠돌이 죄수 '증강 거래': 체력을 내고 증강 선택
DEAL_HEAL_SHARDS, DEAL_HEAL_HP = 12, 40       # '치료 거래': 조각을 내고 체력 회복
DEAL_SHARDS_HP, DEAL_SHARDS_GAIN = 20, 16     # '조각 거래': 체력을 내고 조각
# 도전방: 구역마다 전투방 하나. 시간 안에 모두 쓰러뜨리면 보상이 CHALLENGE_MULT배 (증강 보상은 조각을 더 준다)
CHALLENGE_ZONES = ('stage1', 'stage2', 'stage3')
CHALLENGE_BASE = 10.0         # 제한 시간(초) = 이 값 + 적 하나마다 CHALLENGE_PER_ENEMY
CHALLENGE_PER_ENEMY = 3.5     # 11/25 12 + 4.5n -> 10 + 3.5n: 시뮬레이션에서 이긴 판이 모두 제한의 절반 안에 끝났다 (docs/project/balance.md)
CHALLENGE_MULT = 2
CHALLENGE_BONUS_SHARDS = 8
# v8 구역별 장치 (2026-11-25, 계획 5-5, src/devices.py): 구역마다 한 가지
DEVICE_ROOM_CHANCE = 0.75     # 전투방에 장치가 놓일 확률
DEVICE_COUNT = {'crate': (2, 3), 'vent': (1, 2), 'laser': (1, 1)}     # 방 하나에 놓이는 수
CRATE_SHARDS = (1, 2)         # 슬럼 상자: 부서지면 나오는 조각
CRATE_REACH, CRATE_REACH_FAR = 170, 620       # 공격이 닿는 거리(px): 근접 / 쌍권총
VENT_IDLE, VENT_WARN, VENT_JET = 2.6, 0.7, 0.9    # 공장 증기 분출구: 쉼 / 예고 / 분출 (초)
VENT_HALF_WIDTH, VENT_HEIGHT = 40, 260        # 분출 기둥의 반폭·높이(px)
VENT_DAMAGE = 10              # 주인공이 닿으면 받는 피해
VENT_LAUNCH = 900.0           # 적이 닿으면 떠오르는 속도(px/s)
LASER_SPAN = 4                # 탑 감시 레이저: 좌우로 오가는 폭(칸, 한쪽)
LASER_SPEED = 0.9             # 오가는 빠르기(rad/s)
LASER_HALF_WIDTH = 22         # 빛줄기에 닿는 반폭(px)
LASER_DAMAGE, LASER_GAUGE = 8, 6              # 닿으면 받는 피해와 오르는 게이지 (최종 변화: 피격 기본 손실을 빼고도 +6)
LASER_COOL = 1.0              # 한 번 닿은 뒤 다시 닿기까지(초)
# 벽 튕김 (v8 4-1의 남은 부분, 2026-11-25): 떠 있는 적이 큰 공격을 맞으면 옆으로 날아가고, 벽에 부딪히면 튕기며 피해를 받는다
BLOW_SPEED = 620.0            # 날아가는 처음 속도(px/s, 무게 1)
BLOW_DRAG = 1.6               # 날아가는 동안 속도가 줄어드는 비율(1/s). 땅에서 밀릴 때는 9
WALL_BOUNCE_SPEED = 220.0     # 이 속도 이상으로 벽에 막히면 튕긴다
WALL_BOUNCE_DAMAGE = 12
WALL_BOUNCE_BACK = 0.4        # 튕겨 나오는 속도 비율
BOSS_REWARD_DELAY = 1.2       # 구역 보스(문지기·크래셔)를 쓰러뜨린 뒤 증강 선택 창이 뜨기까지(초): 쓰러지는 연출과 대사가 먼저 보이게
# 부서지는 발판 (v8 5-5의 남은 부분, 2026-11-25, devices.Crumble): 슬럼의 얇은 발판 한 토막
CRUMBLE_ROOM_CHANCE = 0.6     # 슬럼 전투방에 부서지는 발판이 생길 확률
CRUMBLE_DELAY = 0.6           # 올라선 뒤 무너지기까지(초)
CRUMBLE_BACK = 3.0            # 무너진 뒤 다시 생기기까지(초)
# v8 큰 방 (2026-11-25, 계획 5-3): 구역마다 두 화면짜리 전투방 수, 그 방의 적 무리 수 (세 물결로 나온다)
BIG_ROOMS_PER_ZONE = {'stage1': 2, 'stage2': 2, 'stage3': 1}
BIG_ROOM_PACKS = 8
WAVE_MIN_PACKS = 4            # 적 무리가 이만큼 이상이면 2물결
WAVE_THREE_PACKS = 6          # 이만큼 이상이면 3물결
WAVE_WARN = 0.6               # 다음 물결이 나오기 전 예고 시간(초)
# ----- 타격감 v8 (4절): 띄우기와 공중 연타, 카메라 킥, 조각 처치 -----
JUGGLE_MAX = 3                # 한 번 뜬 동안 맞아서 다시 뜨는 횟수
JUGGLE_POP = 360.0            # 떠 있는 적이 맞으면 다시 뜨는 속도(px/s)
JUGGLE_HOLD = 0.55            # 뜨거나 공중에서 맞은 적이 움직이지 못하는 시간(초)
JUGGLE_LAND = 0.25            # 떨어져 땅에 닿은 뒤의 경직(초)
JUGGLE_RISE = 470.0           # 철파이프 3타(올려베기)가 적을 띄우는 속도(px/s)
KICK_BIG = 12                 # 큰 타격의 카메라 킥(px): 공격 방향으로 화면이 밀렸다 돌아온다
KICK_DECAY = 16.0             # 킥이 돌아오는 빠르기 (클수록 빨리)
SHATTER_PIECES = (3, 4)       # 큰 공격으로 죽은 적의 그림을 자르는 칸 수 (가로, 세로)
SHATTER_LIFE = 0.7            # 조각이 흩어져 사라지는 시간(초)
# ----- 무기 형태 (v8 2절, src/forms.py): 형태 카드를 얻으면 땅에서 치는 기본 공격이 달라진다 -----
FORM_HEAVY_CHARGE = 0.5       # 철파이프 '중량 타격': 다 모으는 데 걸리는 시간(초)
FORM_HEAVY_HOLD = 1.2         #   다 모은 뒤 쥐고 있을 수 있는 시간(초). 지나면 저절로 나간다
FORM_HEAVY_MIN = 0.6          #   이 비율 이상 모아야 큰 일격 (아니면 느리고 센 베기)
FORM_HEAVY_MULT = 2.8         #   큰 일격의 피해 배율 (다 모았을 때)
FORM_HEAVY_REACH = 1.6        #   큰 일격의 사거리 배율
FORM_HEAVY_LAUNCH = 640.0     #   적을 띄우는 속도(px/s)
FORM_HEAVY_COOLDOWN = 0.45    #   큰 일격 뒤 쿨다운(초)
FORM_HEAVY_LIGHT = 1.45       #   짧게 누른 베기의 피해 배율
FORM_HEAVY_SLOW = 1.7         #   짧게 누른 베기의 쿨다운 배율 (기본 1타 대비)
FORM_SHOTGUN_PELLETS = 5      # 쌍권총 '산탄': 한 번에 나가는 발 수
FORM_SHOTGUN_SPREAD = 0.13    #   발 사이 각도(rad)
FORM_SHOTGUN_REACH = 300      #   총알이 닿는 거리(px)
FORM_SHOTGUN_MULT = 0.8       #   한 발의 피해 배율 (다섯 발이 다 맞는 것은 붙었을 때뿐)
FORM_SHOTGUN_RECOIL = 520.0   #   땅에서 반동으로 밀리는 속도(px/s)
FORM_SHOTGUN_HOP = 420.0      #   공중에서 아래로 쏘면 뜨는 속도(px/s)
FORM_SHOTGUN_COOLDOWN = 0.5   #   쿨다운(초)
FORM_JAB_MULT = 0.22          # 건틀릿 '연타': 잽 한 번의 피해 배율 (건틀릿의 기본 피해는 충전 강타 기준이라 크다)
FORM_JAB_THIRD = 1.8          #   세 번째 잽의 피해 배율 (잽 대비)
FORM_JAB_REACH = 0.95         #   사거리 배율
FORM_JAB_STEP = 240.0         #   잽마다 내딛는 속도(px/s)
FORM_JAB_COOLDOWN = 0.16      #   잽 사이 쿨다운(초)
FORM_JAB_WINDOW = 0.7         #   다음 잽이 이어지는 시간(초)
FORM_JAB_FOLLOW = 0.2         #   세 번째 잽 뒤 이 시간에도 누르고 있으면 돌진 강타
FORM_JAB_RUSH_RATIO = 0.75    #   이어지는 돌진 강타의 세기 (완충 = 1)
FORM_JAB_RUSH_DIST = 300.0    #   이어지는 돌진 거리(px)
FORM_ZIP_REACH = 560          # 사슬 '갈고리 이동': 걸 수 있는 거리(px)
FORM_ZIP_CONE = 0.6           #   조준 방향과의 코사인 (이 안의 적에게 건다)
FORM_ZIP_SPEED = 1400.0       #   날아가는 속도(px/s)
FORM_ZIP_STOP = 90            #   이만큼 가까워지면 걷어찬다(px)
FORM_ZIP_TIME = 0.6           #   이 시간 안에 닿지 못하면 끊긴다(초)
FORM_ZIP_MULT = 1.6           #   걷어차기의 피해 배율
DASH_MARK_WINDOW = 0.7          # 대시 공격을 누른 뒤 이 시간 안의 적중이 표식을 남긴다 (총알·사슬이 늦게 닿아도)
DASH_MARKS = 3                  # 표식이 이만큼 쌓이면 처형
DASH_MARK_TIME = 4.0            # 표식은 이 시간 동안 새로 안 쌓이면 사라진다(초)
DASH_EXEC_DAMAGE = 60           # 처형 일격 피해 (구간·강화 배율은 곱한다)
DASH_EXEC_BOSS = 0.5            # 보스는 처형 피해 x
DASH_EXEC_DELAY = 0.08          # 표식이 다 찬 뒤 처형 일격까지(초, 느려진 시간)
AIR_SPIN_MULT = 1.2             # 점프 평타(회전 베기) 대미지 배율
AIR_SPIN_REACH = 170            # 몸 둘레 360도 사거리(px)
AIR_HOP = 380.0                 # 회전 베기를 하면 살짝 떠오른다(px/s)
AIR_COOLDOWN = 0.50
PLUNGE_MULT = 1.6               # 공중에서 아래를 겨누고 치면 내려찍기: 아래로 꿰뚫고 맞으면 튕겨 오른다
PLUNGE_LENGTH = 300
PLUNGE_HALF_WIDTH = 80
PLUNGE_BOUNCE = 950.0
PLUNGE_AIM = -0.65              # 조준 y 성분이 이보다 작으면(아래를 향하면) 내려찍기
PLUNGE_COOLDOWN = 0.55

ENEMY_HIT_FLASH = 0.10       # 맞았을 때 붉게 번쩍이는 시간(초)
ENEMY_KNOCKBACK = 260.0      # 맞았을 때 밀려나는 속도(px/s). 실제로는 x 공격 크기(KNOCK_*) / 적 무게(ENEMY_WEIGHT)
# 손맛 (11/21 퀄리티 계획 1-5): 맞은 순간 흰 번쩍임 -> 붉게, 무게·공격 크기에 따른 밀림, 방 마지막 적에서 슬로 모션
ENEMY_WHITE_FLASH = 0.05     # 맞은 뒤 처음 이만큼은 하얗게 번쩍인다 (ENEMY_HIT_FLASH 안에서)
ENEMY_WEIGHT = {'hound': 0.7, 'slum': 1.0, 'thrower': 1.0, 'guard': 1.8, 'drone': 0.8, 'cart': 1.2,
                'eye': 99.0, 'knight': 1.2, 'wraith': 0.6, 'rat': 0.6, 'shaman': 1.0}   # 클수록 덜 밀린다
KNOCK_BIG = 1.8              # 큰 공격(3타·강화·궁극기 마지막 등 big=True)의 밀림 배율
SLOW_CLEAR = (0.45, 0.35)    # 방의 마지막 적을 쓰러뜨렸을 때 슬로 모션 (실제 시간 초, 시간 배율)
SLOW_BOSS = (1.1, 0.25)      # 보스를 쓰러뜨렸을 때
# 쓰러짐 (Codex T25): 쓰러지는 3장 -> 누워 있다가 헤이즈 조각으로 흩어진다
CORPSE_FRAMES = (0.09, 0.22)  # 1번 -> 2번, 2번 -> 3번이 되는 시간(초)
CORPSE_TIME = 0.9             # 누워 있는 데까지 (그 뒤 흩어지며 사라진다)
CORPSE_FADE = 0.35            # 흩어지며 사라지는 시간
HINT_TIME = 6.0               # 처음 안내판을 보여 주는 시간(초) (11/21 계획 2-5, src/tutorial.py)
AMB_GAP = (3.0, 8.0)          # 환경음 사이 간격(초, 무작위) (11/21 계획 2-3, src/ambience.py)
ENEMY_WINDUP_SOUND = {'slum': 'windup_slum', 'thrower': 'windup_thrower', 'hound': 'windup_hound', 'guard': 'windup_guard',
                      'drone': 'windup_drone', 'cart': 'windup_cart', 'eye': 'windup_drone', 'knight': 'windup_guard',
                      'wraith': 'windup_slum', 'rat': 'windup_hound'}
# 효과음 음량 균형 (11/21 계획 1-7): 소리마다 기본 음량에 곱한다. 자주 나는 소리는 작게, 큰 기술은 그대로나 조금 크게.
# 표에 없는 소리는 1.0
SFX_GAIN = {'land': 0.55, 'jump': 0.65, 'double_jump': 0.7, 'swing': 0.75, 'swing_fade': 0.7, 'swing_awake': 0.8,
            'enemy_hit': 0.7, 'impact_pipe': 1.0, 'impact_knife': 0.9, 'impact_pistol': 0.85, 'shot': 0.7, 'shot_big': 1.2, 'impact_gauntlet': 1.0, 'throw': 0.75,
            # v7 효과음 v3: 타격이 휘두르기보다 확실히 크게 (사용자: 타격음이 작다)
            'impact_pipe_heavy': 1.15, 'impact_pipe_dash': 1.0, 'impact_pipe_air': 0.95, 'impact_pipe_plunge': 1.15,
            'impact_enh1': 1.1, 'impact_enh2': 1.2, 'impact_enh3': 1.3, 'swing_1': 0.8, 'swing_2': 0.85, 'swing_3': 0.95,
            'swing_air': 0.8, 'swing_dash': 0.85, 'swing_plunge': 0.9, 'accent_awake': 0.6, 'accent_critical': 0.65,
            'enhance_1': 1.0, 'enhance_2': 1.1, 'enhance_3': 1.25,
            'chain_throw': 0.8, 'dash': 0.8, 'ult_hit': 0.8, 'windup_slum': 0.8, 'windup_thrower': 0.75,
            'windup_hound': 0.85, 'windup_guard': 0.9, 'ult_cast': 1.15, 'ark_roar': 1.1,
            'ult_final_pipe': 1.2, 'ult_final_knife': 1.2, 'ult_final_pistol': 1.2, 'ult_final_gauntlet': 1.2, 'ult_final_chain': 1.2,
            'throw_fade': 0.7, 'throw_awake': 0.8, 'chain_throw_fade': 0.75, 'chain_throw_awake': 0.8, 'heartbeat': 0.75,
            'zone_awake': 0.85, 'kill_last': 1.1,
            'amb_drip': 0.45, 'amb_steam': 0.35, 'amb_wind': 0.45, 'amb_forge': 0.4}   # 환경음은 작게
# 적 테두리·강한 공격 예고 (11/22 v5): 모든 적에 얇은 옅은 테두리(정예는 자기 색), 강한 기술은 예고 동안 머리 위 '!',
# 돌진 기술은 바닥에 가는 방향 표시
ENEMY_OUTLINE = (150, 165, 200)
SHIELD_COLOR = (120, 220, 255)     # 무당의 보호막 테두리 색 (11/22 v5)
PACK_SIZE = {'rat': 3}              # 한 스폰 칸에 이만큼 무리로 나오는 적 (11/22 v5)
STRONG_MOVES = ('heavy', 'bash', 'lunge', 'pounce', 'combo', 'volley', 'torch', 'arm', 'laser', 'grab')
RUSH_MOVES = {'lunge': 300, 'pounce': 340, 'bash': 380}     # 기술 -> 바닥 표시 길이(px)
# 자주 나는 소리: 3버전(<이름>, _v2, _v3)을 돌려 쓴다 (2026-11-22, tools/make_sfx.py가 음 높이·잡음을 조금 바꿔 만든다)
# v7 효과음 v3 (2026-11-24): 적이 맞을 때의 재질 소리 (assets/sfx/hit_<재질>.wav). 무기 소리(공격 종류)와 겹쳐 난다
HIT_MATERIAL = {'slum': 'flesh', 'thrower': 'flesh', 'shaman': 'flesh', 'hound': 'beast', 'rat': 'small',
                'guard': 'armor', 'knight': 'armor_crystal', 'drone': 'mech', 'cart': 'mech', 'eye': 'crystal',
                'wraith': 'ethereal', 'crasher': 'boss_metal', 'ark': 'boss_crystal'}
SFX_VARIANTS = ('swing', 'swing_fade', 'swing_awake', 'swing_critical', 'enemy_hit', 'impact_pipe', 'impact_knife', 'impact_gauntlet', 'hit', 'dash', 'jump', 'land', 'throw', 'shot', 'impact_pistol',
                'swing_1', 'swing_2', 'swing_3', 'swing_air', 'swing_dash', 'impact_pipe_dash', 'impact_pipe_air',   # v7 효과음 v3
                'hit_flesh', 'hit_beast', 'hit_small', 'hit_armor', 'hit_mech')
ENEMY_SPAWN_ORDER = ('slum', 'thrower')  # 방의 E 칸에 순서대로 배정한다 (스테이지 데이터가 생기기 전 임시)
PROJECTILE_HB = (30, 18)

# 화면 효과·UI 크기. 1920x1080에서는 원본 크기 효과와 14px 글자가 작아서, 정수 배율(최근접)로만 키운다.
# docs/pixel_rules.md "정수 배율 예외" 참고. 월드 스프라이트와 타일은 1배 그대로다.
EFFECT_SCALE = 2           # 타격 불꽃·휘두르기·연기 등 이펙트 시트 배율
FONT_SCALE = 2             # 글자는 14px/11px 원본의 정수 배(28/22px)로만 그린다. 큰 글자는 3배(42px)
DAMAGE_COLOR = (255, 238, 150)
DAMAGE_COLOR_FINISHER = (255, 170, 80)
DAMAGE_COLOR_ENHANCED = (130, 235, 225)

# 게이지 구간별 공격 효과 (docs/기획서.md 5.12). 구간이 높을수록 궤적이 크고 화려하고, 화면 흔들림·멈춤·소리도 세진다.
#   slash: 휘두르기 시트 / spark: 명중 효과 시트 / shake·stop: 화면 흔들림·타격 멈춤 배율 / sound: 휘두르기 소리 / damage_color: 데미지 숫자 색
ZONE_FX = {
    'FADE':     dict(slash='pipe-slash-fade', spark='hit-fade', spark_time=0.22, shake=0.6, stop=0.7, sound='swing_fade',
                     damage_color=(185, 140, 165)),
    'NORMAL':   dict(slash='pipe-slash', spark='hit-normal', spark_time=0.24, shake=1.0, stop=1.0, sound='swing',
                     damage_color=(255, 238, 150)),
    'AWAKE':    dict(slash='pipe-slash-awake', spark='hit-awake', spark_time=0.28, shake=1.3, stop=1.2, sound='swing_awake',
                     damage_color=(160, 255, 210)),
    'CRITICAL': dict(slash='pipe-slash-critical', spark='hit-critical', spark_time=0.32, shake=1.7, stop=1.5, sound='swing_critical',
                     damage_color=(255, 84, 92)),      # 11/24 사용자: 90% 이상은 레드
}
ZONE_FX['OVERLOAD'] = ZONE_FX['CRITICAL']
ZONE_FX['DEAD'] = ZONE_FX['FADE']
ENHANCED_FX = dict(slash='pipe-slash-enhanced', spark='hit-enhanced', spark_time=0.34, shake=1.9, stop=1.6, sound='swing_enhanced',
                   damage_color=(230, 190, 255), enhanced=True)
# 강화 단계별 색 (11/21): 1단계 보라, 2단계 금, 3단계(궁극기 준비) 진홍. 몇 번 강화했는지 색으로 읽힌다.
# 2·3단계 이펙트 시트(<이름>2·3)는 tools/recolor_fx.py가 보라 시트를 다시 칠해 만든다.
ENHANCE_LEVEL_COLOR = {1: (200, 160, 255), 2: (255, 206, 92), 3: (255, 96, 110)}
ENHANCED_FX_BY_LEVEL = {
    1: ENHANCED_FX,
    2: dict(ENHANCED_FX, slash='pipe-slash-enhanced2', spark='hit-enhanced2', damage_color=(255, 214, 120)),
    3: dict(ENHANCED_FX, slash='pipe-slash-enhanced3', spark='hit-enhanced3', damage_color=(255, 140, 140)),
}
# 충격 방사선 개수 (맞은 자리에서 퍼지는 선): 구간이 높을수록, 강화는 가장 많다. 추가 타격은 작게
IMPACT_RAYS = {'FADE': 4, 'NORMAL': 6, 'AWAKE': 8, 'CRITICAL': 10, 'OVERLOAD': 10, 'DEAD': 0, 'enhanced': 12}
IMPACT_RAYS_EXTRA = 3
# 대시 공격·별 섬광의 색: 게이지 구간을 따른다 (강화 중이면 ENHANCE_LEVEL_COLOR). 11/24 사용자 요청
ZONE_GLOW = {'DEAD': (143, 176, 216), 'FADE': (143, 176, 216), 'NORMAL': (46, 230, 214), 'AWAKE': (92, 220, 255),
             'CRITICAL': (255, 64, 78), 'OVERLOAD': (255, 64, 78)}
FINISHER_SLASH = 'pipe-slash-finisher'     # 3타는 구간과 상관없이 금색 큰 궤적
# 주인공 몸 주위 오라 (반복 재생). 노멀(20~49%)은 없다. E 강화 중에는 구간 오라 위에 겹친다
AURA_BY_ZONE = {'FADE': 'aura-fade', 'AWAKE': 'aura-awake', 'CRITICAL': 'aura-critical'}
AURA_ENHANCED = 'aura-enhanced'
AURA_STUN = 'aura-stun'      # 오버로드 기절 중: 몸에서 새어 올라 타는 붉은 불길 (과열, tools/make_fx2.py)

# 소리
SOUND_ENABLED = False      # main이 오디오를 켠 뒤 True로 바꾼다 (테스트·창 없는 실행에서는 꺼져 있다)
SFX_VOLUME = 64            # 0~128
# S2-2 (2026-11-27, 사용자 "효과음은 다 별로 ... 다시 해줘"): 효과음 묶음. 'v3' = 녹음 원본 바탕 새 묶음(assets/sfx_v3,
# tools/make_sfx_v3.py), 'v2' = 예전 묶음(assets/sfx, 합성 + Kenney). v3에 없는 이름은 예전 파일을 쓴다.
# 들어 보고 별로면 'v2'로 바꾸면 예전 소리로 돌아간다.
# S4 (2026-11-29, 사용자 "다운한 효과음들을 가지고 ... 너가 직접 그냥 해당 상황에 맞는 효과음을 바닥부터 제작해줘"):
# 기본 'v4' = 외부 음원·AI 없이 코드로 합성한 묶음(assets/sfx_v4, tools/make_sfx_v4.py). 예전 묶음은 비교용으로 남긴다.
# S6 (2026-11-29, 사용자 "효과음 우리 처음 도입 했던 것들을 기본으로 적용 시켜줘 2주차 발표때 사용했던 효과음"):
# 기본 'v1' = 2차 발표(11/18) 때의 소리(assets/sfx_v1, tools/make_sfx_v1.py가 git 기록에서 바이트 그대로 꺼냈다).
# 그때 없던 사건은 Kenney 이전 코드 합성 판, 그것도 없으면 v4. 모두 코드 합성이다. 'v4'로 바꾸면 S4 묶음으로 돌아간다.
# 2026-11-29 사용자 "기본 효과음 v5로 바꿔줘": 기본 'v5' = 참고 게임 소리 문법으로 코드 합성한 묶음(assets/sfx_v5, W-F). 'v1'로 바꾸면 2차 발표 소리.
# E2 (2026-11-30, 사용자 "ElevenLabs api 키 연결했는데 이걸로 효과음들 제작하고 적용해봐"): 기본 'v6' = ElevenLabs Sound Effects로
# 만든 원본을 다듬은 묶음(assets/sfx_v6, tools/make_sfx_v6.py). v6에 없는 이름은 v5 합성을 쓴다. 'v5'로 바꾸면 코드 합성 묶음으로 돌아간다.
SFX_SET = 'v6'
SFX_DIRS = {'v1': 'sfx_v1', 'v2': 'sfx', 'v3': 'sfx_v3', 'v3s2': 'sfx_v3_s2', 'v4': 'sfx_v4', 'v5': 'sfx_v5', 'v6': 'sfx_v6',
            'v6e2': 'sfx_v6_e2', 'v6e3': 'sfx_v6_e3'}
# 묶음마다 찾는 폴더 순서 (앞에 없으면 뒤). 'v3s2' = S2판 메뉴·착지 소리(S3에서 바꾸기 전)를 남긴 묶음, 그 밖은 v3와 같다
# 'v4'는 제 폴더만 본다: 빠진 소리가 녹음으로 채워지면 안 된다(모든 이름이 v4에 있다, tests/test_sfx_v4.py)
# 'v1'도 제 폴더만 본다 (모든 이름이 sfx_v1 안에 있다, tests/test_sfx_v1.py)
SFX_CHAIN = {'v1': ('sfx_v1',), 'v2': ('sfx',), 'v3': ('sfx_v3', 'sfx'), 'v3s2': ('sfx_v3_s2', 'sfx_v3', 'sfx'), 'v4': ('sfx_v4',),
             'v5': ('sfx_v5',),   # W-F: v5도 제 폴더만 본다 (모든 이름이 sfx_v5 안에 있다, tests/test_sfx_v5.py)
             'v6': ('sfx_v6', 'sfx_v5'),   # E2: v6에 없는 이름(예전 식칼 소리 등)은 v5 합성 (tests/test_sfx_v6.py)
             'v6e2': ('sfx_v6_e2', 'sfx_v6', 'sfx_v5'),
             'v6e3': ('sfx_v6_e3', 'sfx_v6', 'sfx_v5')}   # E4: 보완 전 E3판(E4가 바꾼 이름만 남김). 효과음 듣기 V 비교용   # E3: 다시 만들기 전 E2판(다시 만든 이름만 남김, 나머지는 v6과 같다). 효과음 듣기 V 비교용
# 묶음에 그 이름이 없을 때 대신 쓰는 소리: 예전 묶음의 물약 = 강화 소리, S3 메뉴 소리 이름 = 예전에 메뉴에 빌려 쓰던 소리
# (v4에는 모두 제 소리가 있어 쓰이지 않는다. 예전 묶음 v2에서만)
SFX_FALLBACK = {'potion': 'enhance', 'ui_value': 'pickup', 'ui_start': 'pickup', 'ui_title_move': 'swing_fade'}
SFX_NEW_ONLY = ('step',)                 # 예전 묶음(v2)에 없는 소리: v2에서는 조용하다 (대신 소리 없음)
SFX_VARIANT_COUNT = {'step': 6}          # 변주 수가 셋이 아닌 소리 (발소리는 원본 녹음 여섯 그대로). 이것은 직전과 다른 것을 무작위로
# S3 발소리 (2026-11-28, OpenGameArt "Footsteps"): 주인공이 땅에서 달리는 동안 발이 닿는 장마다. 예전 묶음(v2)에는 없다
FOOTSTEP_ON = True                       # 시끄러우면 False로 끈다
FOOTSTEP_VOLUME = 1.0                    # 발소리 크기 배율 (파일은 움직임 소리보다 3dB 작게 구웠다)
FOOTSTEP_FRAMES = (1, 5)                 # 달리기 8장 가운데 발이 땅에 닿는 장 (4·8번은 두 발이 다 떠 있다)
SFX_GAIN_V3 = {}                         # v3는 종류별 목표 크기를 파일에 구웠다: 소리별 보정 없음 (예전 SFX_GAIN은 v2 파일에만)
SFX_V3_LEVEL = 1.4                       # v3 파일 전체 배율(+2.9dB): 파일은 최대값 여유(-1.2dBFS)를 두고 구워 예전보다 작다. 타격 중앙값을 예전과 맞춤
SFX_GAIN_V4 = {}                         # v4도 종류별 목표 크기(v3와 같은 표)를 파일에 구웠다: 들어 보고 튀는 소리만 여기서 보정
SFX_V4_LEVEL = 1.4                       # v4 파일 전체 배율: v3와 같은 목표 크기·같은 배율이라 V로 비교할 때 크기가 같다
# S6 v1 크기: 11/18 파일은 그때처럼 균형표 없이 SFX_VOLUME 그대로(그때는 SFX_GAIN이 없었다). Kenney 이전 판에서 온 소리는
# 그 커밋(e64650d)의 SFX_GAIN 값 그대로. v4에서 온 소리는 v4 규칙(SFX_V4_LEVEL x SFX_GAIN_V4). 출처는 assets/sfx_v1/MANIFEST.json
SFX_V1_LEVEL = 1.0
SFX_GAIN_V1 = {'impact_pipe': 0.75, 'impact_knife': 0.7, 'impact_gauntlet': 0.8, 'chain_throw': 0.8, 'ult_hit': 0.8,
               'windup_slum': 0.8, 'windup_thrower': 0.75, 'windup_hound': 0.85, 'windup_guard': 0.9, 'ult_cast': 1.15,
               'ark_roar': 1.1, 'ult_final_pipe': 1.2, 'ult_final_knife': 1.2, 'ult_final_gauntlet': 1.2, 'ult_final_chain': 1.2,
               'throw_fade': 0.7, 'throw_awake': 0.8, 'chain_throw_fade': 0.75, 'chain_throw_awake': 0.8, 'heartbeat': 0.75,
               'zone_awake': 0.85, 'kill_last': 1.1,
               'amb_drip': 0.45, 'amb_steam': 0.35, 'amb_wind': 0.45, 'amb_forge': 0.4}
# ----- W-F 효과음 v5 (2026-11-29, 사용자 "메이플스토리, 스컬, 하데스, 실크송의 효과음을 참고하여 ... 비슷하게 제작해서
# 다시 효과음들을 가지고 온다"): 참고 게임의 소리 짜임(글 자료, docs/sfx_reference.md)을 따라 코드로 합성한 묶음
# (assets/sfx_v5, tools/make_sfx_v5.py). 기본 묶음은 v1 그대로 두고 효과음 듣기의 V로 비교한다. 쓰려면 SFX_SET = 'v5'.
# 무기 개편(W-A~W-E)의 새 사건은 v5에만 제 소리가 있다(assets.play_new): 다른 묶음에서는 예전에 빌리던 소리(없던 곳은 조용히) 그대로.
SFX_GAIN_V5 = {}                         # v5도 종류별 목표 크기(v4와 같은 표)를 파일에 구웠다: 들어 보고 튀는 소리만 여기서 보정
SFX_V5_LEVEL = 1.4                       # v5 파일 전체 배율 (v4와 같다: V로 비교할 때 크기가 같다)
# E2 v6도 v5와 같은 종류별 목표 크기를 파일에 구웠다. E3(11/30 사용자 "대쉬 공격도 너무 작고 ... 궁극기도 너무 웅장하지도 않고"):
# 대시 공격·처형·궁극기·사슬 타격은 재생 배율을 올려 게임 안에서 확실히 크게 (tools/make_sfx_e3.GAIN과 같은 표, 파일 최대값 규칙은 그대로)
SFX_GAIN_V6_E3 = {'impact_pipe_dash': 1.3, 'swing_dash': 1.2, 'gauntlet_rush': 1.25, 'gauntlet_burst': 1.25,
               'chain_sweep': 1.2, 'chain_reel': 1.2, 'exec_hit_pipe': 1.3, 'exec_hit_gauntlet': 1.3, 'exec_hit_chain': 1.3,
               'exec_pipe_clang': 1.25, 'exec_gauntlet_uppercut': 1.25, 'exec_chain_cinch': 1.25, 'chain_crack': 1.2,
               'chain_crack_ground': 1.2, 'chain_cinch': 1.2, 'ult_cast_pipe': 1.3, 'ult_cast_gauntlet': 1.3,
               'ult_cast_chain': 1.3, 'ult_final_pipe': 1.4, 'ult_final_gauntlet': 1.4, 'ult_final_chain': 1.4,
               'ult_gauntlet_punch': 1.35, 'ult_chain_release': 1.3, 'ult_gauntlet_wall': 1.25, 'ult_chain_gather': 1.25,
               'pipe_ult_surge': 1.2, 'ult_gauntlet_collapse': 1.25}
# E4(11/30 사용자 "권총 기본 발사 소리 현재 너무 가벼운 느낌 ... 궁극기도 마지막 발사 ... 임팩드가 부족함. 사슬은 궁극기만 ...
# 파이프는 기본공격이랑 궁극기 보완필요", 추가로 차징·게이지 흡수): 바꾼 소리의 재생 배율 (tools/make_sfx_e4.GAIN과 같은 표).
# 위 E3 표는 남겨 둔 E3판(assets/sfx_v6_e3)을 효과음 듣기 V로 그때 크기 그대로 듣는 데 쓴다. 상한: 64 x 1.4 x 1.42 = 127 <= 128
SFX_GAIN_V6 = {**SFX_GAIN_V6_E3,
               'shot': 1.1, 'shot_fade': 1.05, 'shot_awake': 1.1, 'shot_critical': 1.1, 'shot_big': 1.15, 'ult_ki_lance': 1.42,
               'ult_cast_chain': 1.4, 'ult_chain_unbind': 1.2, 'ult_chain_release': 1.42, 'ult_chain_volley': 1.15,
               'ult_chain_pull': 1.25, 'ult_chain_gather': 1.35, 'ult_final_chain': 1.42,
               'swing_1': 1.1, 'swing_2': 1.1, 'swing_3': 1.1, 'impact_pipe': 1.1, 'impact_pipe_heavy': 1.2,
               'ult_cast_pipe': 1.4, 'pipe_ult_blink': 1.25, 'pipe_ult_surge': 1.3, 'ult_final_pipe': 1.42}
SFX_V6_LEVEL = 1.4                       # v6 파일 전체 배율 (v5와 같다: V로 비교할 때 크기가 같다)
SFX_VARIANTS_NEW = ('punch_1', 'punch_2', 'chain_swing_1', 'chain_swing_2', 'pistol_shell', 'orb_absorb',
                    'gauntlet_burst', 'ult_gauntlet_crash',   # v5 새 소리 가운데 변주 셋을 돌려 쓰는 것 (자주 난다)
                    'chain_crack', 'pipe_ult_blink', 'pistol_dive_shot', 'ult_ki_seed', 'ult_ki_burst')   # K2 (11/29) 새 동작
# S5 (2026-12-10, 사용자 "최종보스 스킬 효과음 제작하기"): 최종 보스 N-00 원형 전용 소리 origin_* (assets/sfx_v6, tools/make_sfx_s5.py).
# v6에만 있다: 다른 묶음에서는 assets.play_new가 예전에 빌려 쓰던 소리(주인공·아크의 것)를 그대로 낸다.
SFX_VARIANTS_S5 = ('origin_blade_fly', 'origin_blade_hit', 'origin_blade_stick', 'origin_guard_block', 'origin_pillar_break',
                   'origin_chunk_throw', 'origin_chunk_land', 'origin_meteor', 'origin_ally_throw', 'origin_bolt_pop',
                   'origin_roar')    # 변주 셋을 차례로 돌린다 (SFX_VARIANTS와 같은 방식)
# 같은 소리가 한꺼번에 여러 번 날 때(검 여섯 자루, 0.09초 간격 검 비, 0.16초 간격 낙하) 겹쳐 깨지지 않게 거른다 (assets.play_sound):
# 이름 -> (최소 간격 초, 창 안 최대 수, 창 초). 직전 것과 간격보다 가깝거나 창 안에 이미 최대 수만큼 났으면 이번 것은 내지 않는다
SFX_LIMIT = {'origin_blade_fly': (0.06, 3, 0.3), 'origin_blade_hit': (0.05, 3, 0.25), 'origin_blade_stick': (0.07, 3, 0.36),
             'origin_guard_block': (0.08, 2, 0.25), 'origin_pillar_break': (0.05, 3, 0.3), 'origin_chunk_land': (0.06, 3, 0.3),
             'origin_meteor': (0.1, 3, 0.55), 'origin_ally_throw': (0.05, 3, 0.3), 'origin_bolt_pop': (0.05, 3, 0.25),
             'origin_blink': (0.1, 2, 0.4), 'origin_summon': (0.15, 2, 0.6), 'origin_absorb_stream': (0.2, 2, 1.1),
             'origin_absorb': (0.15, 2, 0.7), 'origin_ally_fall': (0.1, 2, 0.5), 'origin_ally_windup': (0.08, 2, 0.4)}
# Z2 (2026-12-14, 사용자 "최종 보스전 효과음이랑 배경음악 너무 빈약함"): N-00 소리를 녹음 재료·ElevenLabs 층으로 다시 만들었다
# (tools/make_sfx_z2.py, 이름 그대로). 예전 합성판(S5·N1·N2)은 assets/sfx_v6_s5: 효과음 듣기 V로 비교, 되돌리려면 그 파일을 sfx_v6에 복사.
# 새로 소리가 붙은 사건 z2_*: 검이 돌아감·맺힘·뽑힘, 꽂힌 검의 울림, N-00 피격, 주인공이 베임 등. 자주 나는 것은 변주 셋 + 소리 수 제한
SFX_DIRS['v6s5'] = 'sfx_v6_s5'
SFX_CHAIN['v6s5'] = ('sfx_v6_s5', 'sfx_v6', 'sfx_v5')
SFX_VARIANTS_S5 = SFX_VARIANTS_S5 + ('z2_hurt', 'z2_blade_pull', 'z2_blade_return', 'z2_blade_dock', 'z2_hero_cut')
SFX_LIMIT.update({'z2_hurt': (0.045, 3, 0.25), 'z2_blade_pull': (0.08, 2, 0.4), 'z2_blade_return': (0.06, 2, 0.3),
                  'z2_blade_dock': (0.06, 2, 0.3), 'z2_blade_hum': (0.15, 2, 1.2), 'z2_hero_cut': (0.1, 1, 0.2),
                  'z2_room_quake': (0.5, 1, 0.5), 'z2_scorch': (0.2, 2, 0.7)})
# Z2 덕킹 (assets.duck): 큰 N-00 순간이 나면 이 초 동안 ...
SFX_DUCK = {'origin_burst_charge': 1.75, 'origin_burst': 0.6, 'n2_burst': 0.6, 'origin_great_warn': 1.3, 'origin_great_impact': 0.7,
            'n2_phase': 0.8, 'z2_phase_burst': 0.5, 'n1_qi_slash': 0.35, 'origin_death': 0.8, 'origin_shatter': 0.8}
# ... 자주 나는 작은 N-00 소리를 이 배율로 낸다 (주인공·다른 적 소리는 그대로)
SFX_DUCKED = {'z2_hurt': 0.5, 'z2_scorch': 0.5, 'z2_hero_cut': 0.5, 'z2_blade_dock': 0.5, 'z2_blade_return': 0.4,
              'z2_blade_pull': 0.6, 'z2_blade_hum': 0.5, 'origin_blade_hit': 0.45, 'origin_blade_stick': 0.7, 'origin_guard_block': 0.7}
# W3 (2026-12-11): 주인공 증강 소리 mut_* (tools/make_sfx_w3.py). 검 비 꽂힘은 여섯이 이어 나고, 검 방패는 연달아 날 수 있다
SFX_VARIANTS_S5 = SFX_VARIANTS_S5 + ('mut_rain_land', 'mut_guard')
SFX_LIMIT.update({'mut_rain_land': (0.07, 3, 0.36), 'mut_guard': (0.08, 2, 0.25), 'mut_leech': (0.12, 2, 0.5),
                  'mut_seek': (0.05, 3, 0.25), 'mut_hover': (0.2, 1, 0.3)})
# B1 (2026-12-11): 원형의 검 새 기술 소리 b1_* (tools/make_sfx_b1.py). 폭풍 베기는 네 번 이어 나고, 쏟아짐은 네 번
SFX_VARIANTS_S5 = SFX_VARIANTS_S5 + ('b1_storm_cut',)
SFX_LIMIT.update({'b1_storm_cut': (0.08, 2, 0.25), 'b1_ult_rain': (0.09, 2, 0.3), 'b1_air_shot': (0.08, 2, 0.3)})
MUSIC_VOLUME = 44          # 0~128 (효과음보다 작게 깔린다)
# S5 (2026-11-29, 사용자 "배경음악도 코드로 새로 만들어줘"): 배경음악 묶음. 'v3' = 코드로 작곡·합성한 새 곡(assets/music_v3,
# tools/make_music_v3.py), 'v2' = 예전 OpenGameArt 곡(assets/music). 고른 묶음의 폴더만 쓴다(없는 곡은 조용하다, 넘어가지 않는다).
MUSIC_SET = 'v3'
MUSIC_DIRS = {'v2': 'music', 'v3': 'music_v3'}
MUSIC_SET_GAIN = {'v2': 1.0, 'v3': 1.0}   # 묶음 크기 배율 (v3 곡은 예전 곡 크기의 가운데값 근처로 구웠다: 1.0)
ORIGIN_MUSIC = True   # Z1 (2026-12-14): 최종 보스 N-00 전용 곡(페이즈별 origin_p1~3, 쓰러지면 origin_end). False면 예전처럼 아크 곡

# 개발용
DEBUG = False

# ----- v8 6일 차: 보스 등장씬 (스레드 v8/day6-boss, src/boss_intro.py) -----
# 보스방에 들어서면 카메라 이동 -> 대사 2~3줄 -> 이름 띠. False면 예전처럼 이름 띠(zone_card 보스 카드)만 바로 뜬다.
BOSS_INTRO = True

# ----- v8 6일 차: 구역 1 중간 보스 문지기 (스레드 v8/day6-boss, src/gatekeeper.py) -----
# 관문 방(gate)에서 정예 전투 대신 문지기와 싸운다. False면 예전 관문 정예 전투(간수·사냥개).
GATEKEEPER = True
# 그림은 PixelLab v6(키 208px = 104도트, 간수를 화풍 기준으로 만든 것, tools/apply_pixellab_char.py gatekeeper). Codex T50 그림은 도트 크기가 달라 쓰지 않는다. 패턴: 방패 돌진(charge) / 내려찍기(slam) / 증원 호출(call).
# gain_on_hit 15: 맞으면 게이지 +15 (간수 규칙). hp 480 -> 960 (E2 2026-12-09: 봇 기준 6.6~10.7초에 죽어 2페이즈를 거의 못 봤다, 15~25초를 노린다).
# E2에서 발판까지 닿게 되어 한 방 피해를 줄였다: damage 24 -> 18, charge_damage 20 -> 16
ENEMY_STATS['gatekeeper'] = dict(
    hp=960, hb=(96, 196), speed=140.0, sight=2400, sight_dy=700, attack_range=170, reach_dy=260, damage=18,
    windup=0.75, attack_time=0.3, cooldown=1.2, gain_on_hit=15, sprite='boss_gatekeeper_idle', leap=0.0,
    moves=[('slam', 3), ('charge', 3), ('call', 1)], walk_px=40.0,
    charge_speed=860.0, charge_damage=16, wave_speed=480.0, wave_damage=10, slam_reach=70, wall_stun=0.9,
    frames=dict(walk='boss_gatekeeper_walk', attack='boss_gatekeeper_heavy', slam='boss_gatekeeper_heavy',
                charge='boss_gatekeeper_bash', shove='boss_gatekeeper_bash', call='boss_gatekeeper_call',
                hurt='boss_gatekeeper_hurt'))
GATEKEEPER_CALL = dict(kinds=('slum', 'hound'), count=2, max_adds=3, every=8.0)   # 증원: 한 번에 count, 살아 있는 증원 최대 max_adds, 다시 부르기까지 every초
SHARDS_PER_KILL['gatekeeper'] = 6
HIT_MATERIAL['gatekeeper'] = 'armor'
ENEMY_WEIGHT['gatekeeper'] = 3.0
ENEMY_WINDUP_SOUND['gatekeeper'] = 'windup_guard'
STRONG_MOVES = STRONG_MOVES + ('slam', 'charge')     # 머리 위 '!' 예고
RUSH_MOVES['charge'] = 560                            # 방패 돌진 바닥 표시 길이(px)

# ----- v8 6일 차 대기열 2: 적 다듬기 (스레드 1 day6-boss, 행동·연출만) -----
ENEMY_OPENING = 0.35                  # 일반 적이 공격을 마치고 서 있는 빈틈(초). 쿨다운 안에서 흐른다 (공격 사이 시간은 그대로)
FALL_WARN_COLOR = (250, 220, 90)      # O7 색 언어: 적의 낙하 예고는 노랑 하나 (천장 고철 더미, 크래셔 고철 기둥)
ENEMY_OPENING_TINT = (165, 180, 215)  # 빈틈 동안 그림에 곱하는 색 (숨 고르는 푸른 회색)
ENEMY_SPACING = 1.3                   # 같은 바닥의 땅 적이 떨어져 서는 거리 (두 몸 너비 평균의 배수, 그림이 판정보다 넓어 1보다 크게)
ENEMY_SPREAD_SPEED = 260.0            # 겹쳐 선 적이 서로 밀려나는 속도(px/s)
# ----- 스레드 4 밸런스 (v8 7일 차, 2026-11-25): 초보자 모드 (설정 '초보자 모드', src/options.py) -----
# 켜면 받는 피해와 '줄어드는' 게이지만 줄인다. 게이지가 오르는 것, 내가 쓰는 비용(건틀릿 충전·E 강화), 0% 사망·100% 오버로드 규칙은 그대로.
EASY_DAMAGE_MULT = 0.6        # 받는 피해 배율 (적·투사체·장치·가시·오버로드). 반올림하되 1 아래로는 내리지 않는다
EASY_GAUGE_LOSS_MULT = 0.6    # 피격·적 기술·시간 경과·보스 지형으로 줄어드는 게이지 배율
EASY_GAUGE_LOSS_REASONS = ('damaged', 'decay', 'band')    # haze_gauge.add의 reason 중 완화하는 것

# ----- W-C 쌍권총 개편 (2026-11-29 사용자 요청: 조준·장전·타격감·2차 강화·궁극기, docs/opus/TASKS.md 'W-C') -----
PISTOL_AIM_MIN = 48           # 조준점이 총구에서 이보다 가까우면(또는 몸 뒤쪽이면) 총구->조준점 대신 몸->조준점 방향으로 쏜다 (방향이 튀지 않게)
PISTOL_MAG = 14               # 탄창: 방아쇠 한 번(구간 부채꼴 여러 발 포함) = 한 발
PISTOL_RELOAD = 0.9           # 장전 시간(초). 다 쓰면 저절로, 장전 키(기본 R)로 언제든. 저스트 대시면 바로 끝난다
PISTOL_KICK = 7.0             # 한 발마다 카메라 킥(px): 쏜 반대쪽으로 화면이 밀렸다 돌아온다 (X3: 3 -> 7, 참고 Nuclear Throne 320x240에서 6px)
PISTOL_BODY_KICK = 2          # 한 발마다 몸 그림이 쏜 반대쪽으로 밀리는 거리(화면 px, 2px 격자)
PISTOL_BODY_KICK_TIME = 0.05  # 몸 반동이 남는 시간(초)
PISTOL_SHOT_SHAKE = 0.04      # 한 발마다 흔들림 (아주 작게: 자주 쏘는 무기)
# 강화 2단계 '관통 일섬': 화면 끝까지 매우 빠르게 꿰뚫는 한 발 (2단계 파편은 처음 맞힌 자리에서 그대로)
PISTOL_RAIL_SPEED = 12000.0   # px/s (한 프레임 200px: 사이의 적은 쪼개 걸음으로 잰다)
PISTOL_RAIL_RANGE = 2200.0    # 화면 너비(1920)보다 길게
PISTOL_RAIL_SHAKE = 0.45      # 쏠 때 흔들림 (trauma)
PISTOL_RAIL_KICK = 14         # 쏠 때 카메라 킥(px, 쏜 반대쪽)
PISTOL_RAIL_BLUR = (0.22, 300)  # 총구 블러 (BlurSmear 수명 초, 가로 번짐 px)
PISTOL_RAIL_PULSE = 0.45      # 총구 공간 굴절 (postfx.pulse 세기). 번쩍임 줄이기면 블러·굴절 모두 없다
# 궁극기 '기탄 포격' (X3, 2026-11-29 사용자 "아직도 파이프 궁극기를 가져다 쓴 수준" + 메이플 총 계열 하이퍼·5차 참고, docs/reference/X3_pistols.md)
# 조준 고정 -> 점점 빨라지는 난사(기 탄이 적에 박힌다) -> 두 총을 모아 화면을 가로지르는 기탄포 -> 박힌 기운이 가까운 적부터 연쇄 폭발.
# 적 하나가 받는 피해 합은 다른 궁극기와 같다: 난사에서 ULT_HITS - 1번까지(1/ULT_HITS씩), 남은 몫은 폭발이 채운다.
PISTOL_ULT_LOCK = 0.3         # 조준 고정: 조준선만 뻗고 아직 쏘지 않는다(초)
PISTOL_ULT_SHOTS = 16         # 난사 수 (두 총 번갈아)
PISTOL_ULT_INTERVALS = (0.085, 0.042)   # 난사 간격: 첫 발 -> 마지막 발로 점점 빨라진다 (16발 약 0.95초)
PISTOL_ULT_HOLD = 0.22        # 마지막 난사 뒤 두 총을 모으는 시간(초): 총구에 기운이 모이고 조준선이 굵어진다
PISTOL_ULT_SPREAD = 2.5       # 난사가 흩어지는 각도(도, 양옆)
PISTOL_ULT_SPEED = 4200.0     # 난사 기 탄 속도
PISTOL_ULT_RANGE = 2200.0     # 화면 너비보다 길게 (벽에 닿으면 사라진다)
PISTOL_ULT_HB = 60            # 난사 기 탄 판정 상자 한 변 (bullet-ki-xl, 예전 44)
PISTOL_ULT_GAP = 0.16         # 적 하나에 난사 피해가 들어가는 최소 간격(초): 피해가 난사 전체에 퍼진다
PISTOL_ULT_TRAIL = (0.09, 8)   # 난사 기 탄이 지나간 자리의 빛줄기 (수명 초, 굵기 px. 길면 탄들이 한 줄 광선으로 이어져 보였다)
PISTOL_ULT_BLUR = (0.12, 150)  # 쏠 때마다 총구 블러 (가볍게: 수명 초, 가로 번짐 px)
PISTOL_ULT_PULSE_EVERY = 4    # 이 발마다 한 번 작은 공간 굴절 (매 발이면 화면이 계속 일렁인다)
PISTOL_ULT_PULSE = 0.2
PISTOL_ULT_LANCE_SPEED = 5200.0   # 기탄포 속도 (H5부터 판정은 빛줄기와 함께 첫 프레임에 끝까지 간다: 사거리 / 속도를 한 번에)
PISTOL_ULT_LANCE_RANGE = 2600.0   # 화면 너비(1920)보다 길게: 화면을 가로지른다
PISTOL_ULT_LANCE_HB = 120         # 기탄포 판정 상자 한 변
PISTOL_ULT_LANCE_SNAP = 10.0      # H5: 기탄포 조준이 수평에서 이 각도(도) 안이면 정확히 수평 일자로 쏜다
PISTOL_ULT_LANCE_BLUR = 0.36      # H5: 기탄포 빛줄기 위아래로 번지는 블러의 수명(초, BlurSmear axis)
PISTOL_ULT_LANCE_MUZZLE_BLUR = (0.3, 560)   # H6: 기탄포 총구 블러 (BlurSmear along: 수명 초, 쏜 방향으로 번지는 길이 px). 다른 발사(150·300)보다 크게
PISTOL_ULT_TEAR = (0.26, 36.0, 12.0, 240.0)  # H6: 빛줄기 위아래로 공간이 찢어짐 (postfx.tear: 실제 초, 틈 반폭 px, 색 번짐 px, 멀어지며 약해지는 거리 px)
PISTOL_ULT_LANCE_KICK = 22        # 기탄포 카메라 킥(px, 쏜 반대쪽)
PISTOL_ULT_LANCE_SLOW = (0.28, 0.4)   # 기탄포 순간 잠깐 느려진다 (실제 초, 시간 배율)
PISTOL_ULT_DETONATE_DELAY = 0.08  # 기탄포가 사라진 뒤 첫 폭발까지(초)
PISTOL_ULT_DETONATE_GAP = 0.07    # 씨앗이 박힌 적이 하나씩 터지는 간격(초, 가까운 적부터)
PISTOL_ULT_DIM = 0.42             # 궁극기 내내 배경을 어두운 청록으로 (철파이프의 푸른 어둠과 다르게)
PISTOL_RELOAD_SOUNDS = ('ui_move', 'ui_select')   # 장전 시작·끝 소리: 아직 전용 소리가 없어 메뉴 소리를 빌린다 (W-F에서 바꿀 것)
# ----- W-A 공통 차징 공격 (2026-11-29 사용자: "좌클릭 꾹 눌러서, 캐릭터 위 게이지가 가득 차면 차징 공격이 나간다") -----
# 누르는 순간에는 평타가 나간다(짧은 클릭 = 지금 그대로). 누른 채로 CHARGE_DELAY가 지나면 머리 위 게이지가 차오르고,
# CHARGE_TIME 뒤 가득 차는 순간 차징 공격이 나간다(떼기를 기다리지 않는다). 그 전에 떼면 취소. 맞거나 대시하면 취소.
# 땅 = 무기별 차징 공격(무기 클래스의 charge_attack), 공중 = 아래로 내리찍기(공통, 착지 피해·이펙트만 무기마다). 게이지는 쓰지 않는다.
CHARGE_DELAY = 0.22           # 누른 채로 이만큼 지나야 차오르기 시작 (평타 연타의 손맛을 지킨다: 보통 클릭은 0.1초 안에 뗀다)
CHARGE_TIME = 0.9             # 차오르기 시작해서 가득 찰 때까지(초)
CHARGE_MOVE = 0.45            # 차는 동안 땅 위 이동 속도 배율 (예전 건틀릿 충전과 같다)
CHARGE_BAR_W, CHARGE_BAR_H = 104, 14   # 머리 위 게이지 크기(px, 짝수 = 2px 도트). X4 11/29: 64x8은 1280x720에서 43x5로 '안 보였다'
CHARGE_BAR_LIFT = 26          # 머리 위 띄우는 높이(px)
CHARGE_FLASH = 0.22           # 가득 찬 순간 게이지가 반짝이는 시간(초)
CHARGE_BAR_EDGE = (128, 137, 152)    # mist HUD 기본 테두리 회백 (2026-11-27 H1)
CHARGE_BAR_BG = (9, 12, 21)          # 어두운 바탕 (증강 카드와 같은 색)
CHARGE_BAR_FILL = (222, 228, 236)    # 차오르는 속 (밝은 회백)
CHARGE_BAR_FULL = (255, 255, 255)
# 점프 차징 = 내려찍기: 곧장 빠르게 떨어져 착지 자리 둘레를 친다. 지금 있는 내려찍기(공중에서 아래 겨눔 + 클릭)는 빠른 판으로 남는다
CHARGE_PLUNGE_SPEED = 1700.0  # 떨어지는 속도(px/s)
CHARGE_PLUNGE_TIME = 1.4      # 길어도 이만큼 떨어지면 끝 (구덩이)
CHARGE_PLUNGE = {'pipe': dict(mult=2.6, radius=230),              # 철파이프: 크게 내리쳐 바닥 충격
                 'pistol': dict(mult=4.0, radius=190, shots=8),   # 쌍권총: 착지 충격 + 사방으로 탄 8발
                 'gauntlet': dict(mult=1.0, size=1.6),            # 건틀릿: 내리꽂기(완충 피해 그대로, 충격 반지름 x1.6)
                 'chain': dict(mult=2.2, radius=300, stun=0.8)}   # 사슬: 넓은 충격 + 잠깐 묶임
# 무기별 지상 차징 공격 (철파이프·쌍권총·사슬은 사용자가 정하지 않았다: 무기 성격대로 하나씩, 단순하게)
CHARGE_PIPE = dict(mult=3.0, reach=1.5)       # 철파이프: 크게 내려치는 일격 (앞 부채꼴, 사거리 x1.5, 바닥 충격)
CHARGE_PISTOL = dict(mult=6.0, recoil=700.0)  # 쌍권총: 두 총을 모은 관통 한 발 (반동)
CHARGE_CHAIN = dict(mult=2.0, radius=230)     # 사슬: H2 전 몸 둘레 한 바퀴 휘두르기(CHARGE_CHAIN_STYLE 'circle'). mult는 H2 차징 피해 합의 상한
CHARGE_COOLDOWN = 0.45        # 차징 공격 뒤 다음 공격까지(초). 건틀릿 돌진은 GAUNTLET_COOLDOWN
# ----- W-A 건틀릿 (2026-11-29 사용자: "기본공격은 그냥 주먹, 차징공격은 앞으로 돌진, 게이지 소모 안 하는 걸로") -----
GAUNTLET_PUNCH_MULT = (0.45, 0.45, 0.8)       # 주먹 1·2·3타 피해 (GAUNTLET_DAMAGE x)
GAUNTLET_PUNCH_COOLDOWN = (0.26, 0.26, 0.5)   # 1·2·3타 뒤 다음 공격까지
GAUNTLET_PUNCH_WINDOW = 0.55  # 이 시간 안에 다시 치면 다음 타
GAUNTLET_PUNCH_REACH = 0.9    # 사거리 (철파이프 사거리 x)
GAUNTLET_PUNCH_STEP = 240.0   # 주먹마다 내딛는 속도(px/s)
# 궁극기 '유성 돌진' v2 (K3 2026-12-09부터 되돌림 값: ULT_GAUNTLET_STYLE = 'meteor'. 지금은 '천 개의 주먹'): 모으기 -> 마우스 쪽 돌진 -> 처음 만난 적에게 강펀치(블러) -> 맞은 적이 날아가며 뒤 적들과 연쇄 추돌, 벽까지
ULT_GAUNTLET_GATHER = 0.5     # 모으는 시간(초): 제자리에 떠서 주먹을 당긴다. X4: 0.3 -> 0.5 (3단 박동이 보이게)
ULT_GAUNTLET_LENGTH = 900.0   # 아무도 못 만나면 이만큼 가고 끝 (px)
ULT_GAUNTLET_FLY = 1500.0     # 날아가는 속도(px/s). 줄지 않고 벽에 닿을 때까지
ULT_GAUNTLET_FLY_TIME = 3.0   # 길어도 이만큼 날면 멈춘다(초, 아주 넓은 방)
ULT_GAUNTLET_SHARES = dict(punch=0.6, crash=0.6, wall=0.4)   # 궁극기 피해 합(1.0)의 나눔: 첫 펀치 또는 추돌 + 벽 충돌
# ----- X4 (2026-11-29 사용자: "차징 시 캐릭터 위에 차징바가 없음") 머리 위 차징 바를 분명히 -----
# 실제 창에서 바는 그려졌지만 작고(1280x720에서 43x5) 회색 테두리가 어두운 배경에 묻혔고, 이펙트 층 아래에 그려져 섬광에 가렸다.
CHARGE_BAR_SHOW = 0.12        # 누른 채로 이만큼 지나면 빈 바가 먼저 보인다 (차오르기는 CHARGE_DELAY부터). 짧은 클릭(0.1초 안)엔 안 보인다
CHARGE_BAR_OUTLINE = (3, 5, 12)      # 바깥 어두운 테두리 2px (밝은 이펙트·배경 위에서도 윤곽이 남게)
CHARGE_BAR_EDGE_HI = (232, 238, 246) # 차오를수록 테두리가 CHARGE_BAR_EDGE에서 이 색으로 밝아진다
CHARGE_BAR_TICKS = 4          # 속을 이만큼 칸으로 나누는 가는 금 (얼마나 찼는지 한눈에)
# 점프 차징 줄별 확인 (X4): 한 번 점프 체공 약 0.5초 < 차는 시간 1.12초라 "뛰고 누르면" 땅에서 돌진이 나갔다.
CHARGE_AIR_RATE = 4.0         # 공중에서는 이 배로 빨리 찬다 (0.9초 -> 약 0.23초. 누르고 0.45초면 내려찍기)
CHARGE_AIR_FALL = 110.0       # 공중에서 바가 보이는 동안 떨어지는 속도 상한(px/s): 잠깐 떠서 모은다
# 건틀릿 궁극기 v3 연출 (X4, 메이플 주먹 계열 하이퍼·5차 스킬의 연출 문법, docs/reference/X4_gauntlet.md)
ULT_GAUNTLET_TICKS = (0.1, 0.25, 0.4)   # 모으기 3단 박동 시각(초): 단계마다 고리가 커진다, 셋째에 발밑이 갈라진다
ULT_GAUNTLET_PUNCH_STOP = 0.14    # 강펀치 순간 정지(초) (평타 큰 타격의 약 두 배)
ULT_GAUNTLET_PUNCH_SLOW = (0.12, 0.5)   # 정지 뒤 잠깐 느려짐 (초, 배율). 길면 펀치 빛이 덩어리로 남는다
ULT_GAUNTLET_CRASH_STOP = 0.05    # 연쇄 추돌마다 짧은 정지(초)
ULT_GAUNTLET_WALL_STOP = 0.16     # 벽 붕괴 마무리 정지(초)
ULT_GAUNTLET_WALL_GAP = 0.06      # 벽을 타고 아래에서 위로 터지는 폭발 셋의 간격(초)
# ----- W-E (2026-11-29): 방 정리 뒤 보상 타이밍 · 적 함정 피해 · 게이지 구슬 -----
# 방 보상(증강 창): 문은 마지막 적이 쓰러진 프레임에 열리고, 보상은 죽는 연출·공격 동작·슬로 모션이 끝난 뒤 이만큼 더 기다렸다가 준다
REWARD_GAP = 0.45             # 연출이 다 끝난 뒤의 틈(초)
REWARD_MAX_WAIT = 3.0         # 연출이 안 끝나도 이 시간(초, 방 정리부터)이 지나면 준다
# 적 함정: 가시·증기 분출구·감시 레이저가 적에게도 피해를 준다 (보스는 받지 않는다). 적은 스스로 들어가지 않는다
ENEMY_SPIKE_DAMAGE = 20       # 가시에 찔린 적이 받는 피해 (주인공은 SPIKE_DAMAGE 15 / 체력 100)
ENEMY_SPIKE_BOUNCE = 760.0    # 찔린 적이 튕겨 오르는 속도(px/s)
ENEMY_SPIKE_PUSH = 300.0      # 찔린 적이 가시 밖(가까운 쪽)으로 밀려나는 속도(px/s)
ENEMY_TRAP_COOL = 0.5         # 가시에 한 번 찔린 뒤 다시 찔리기까지(초)
ENEMY_VENT_DAMAGE = 16        # 분출 중인 증기에 닿은 적 (한 분출에 한 번, 떠오르는 것은 그대로)
ENEMY_LASER_DAMAGE = 14       # 레이저 빛줄기에 닿은 적 (적마다 LASER_COOL 동안 다시 닿지 않는다)
HAZARD_LOOKAHEAD = 10         # 적이 앞을 살피는 거리(px, 몸 앞 끝에서)
# 게이지 구슬: 타격·처치로 오르는 게이지는 맞은 적에게서 1%당 구슬 하나가 날아와 닿을 때 오른다 (src/gauge_orbs.py)
GAUGE_ORBS = True             # False면 예전처럼 바로 오른다
ORB_REASONS = ('hit', 'kill')  # 구슬로 오는 게이지 변화의 reason
ORB_BURST_MAX = 8             # 한 번에 나오는 구슬 수 상한 (넘는 양은 마지막 구슬에 합친다)
ORB_SCREEN_MAX = 36           # 화면 전체 구슬 수 상한 (넘으면 날아가는 구슬에 합친다)
ORB_FLIGHT_MIN, ORB_FLIGHT_MAX = 0.36, 0.48   # 날아가는 시간(초): 한 번에 나온 구슬은 조금씩 엇갈려 닿는다 (H8: 0.22~0.38에서)
ORB_STAGGER = 0.018           # 같은 번에 나온 구슬끼리 닿는 시간 차(초)
# H8 (2026-11-30, 사용자 "상대 주변으로 한번 빠졋다가 슈웅 들어오자. 위아래로 빠져서 주인공으로 날라오도록"):
# 튀어 나감(위·아래로 갈라짐, 빠르게 감속) -> 멈칫 -> 가속하며 휘어져 빨려 듦. 빨려 드는 시간 = 비행 - 튀어 나감 - 멈칫
ORB_POP_TIME = 0.12           # 맞은 적 주변에서 위·아래로 튀어 나가는 시간(초)
ORB_POP_REACH = (100, 145)    # 튀어 나가는 높이(px, 위·아래): 위로는 적 머리 위 체력 막대·피해 숫자를 넘어 보이게
ORB_POP_SIDE = 48             # 좌우 흩어짐(px): 같은 쪽 구슬끼리 부채꼴 + 흔들림, 주인공 반대쪽으로 조금 더
ORB_HOVER_TIME = 0.04         # 멈칫(초). 같은 번의 뒤 구슬은 ORB_STAGGER의 절반씩 더 머문다 (하나씩 빨려 들게)
ORB_SUCK_POW = 2.2            # 빨려 드는 구간의 가속 (진행 = u^이 값: 가까워질수록 빨라진다)
ORB_FLOOR_GAP = 14            # 아래로 빠진 구슬은 바닥 위 이 높이(px)에서 꺾인다 (바닥을 뚫고 들어가 보이지 않게)
ORB_SWOOP_GAP = 0.07          # '슈웅'(orb_swoop) 소리 사이 최소 간격(실제 초): 궁극기처럼 묶음이 몰려도 한 번
ORB_MAX_AGE = 0.6             # 이 시간(초)이 지나도 안 닿은 구슬의 양은 그냥 들어온다 (방을 옮겨 구슬이 사라졌을 때)
ORB_SOURCE_RANGE = 1200       # 맞은 적이 이 거리(px) 안이면 거기서 나온다 (아니면 주인공 앞)
# ----- W-D 철파이프 연출 정리 (2026-11-29 사용자 요청, docs/opus/TASKS.md 'W-D') -----
# 철파이프만 바뀐다. 다른 무기의 처형·궁극기는 그대로다.
PIPE_EXEC_GHOSTS = False          # 대시 공격 3타(표식 처형): 블러는 두고 주인공 잔상(블러의 주인공 번짐·대시 청록 잔상)은 그리지 않는다
PIPE_ENH2_BLUR = True             # E 강화 2단계 철파이프 공격(평타·점프·대시)이 맞으면 블러(BlurSmear) 한 번. 헛스윙은 없다
PIPE_ENH2_BLUR_LIFE = 0.3         # 그 블러의 길이(초). 큰 마무리(처형·궁극기)는 0.4. 촬영 1차 0.22·적 번짐 없음은 거의 안 보였다
PIPE_ENH2_BLUR_REACH = 360        # 그 블러가 가로로 번지는 반폭(px). 큰 마무리는 620
PIPE_ULT_GHOSTS = False           # 궁극기 '안개 난무': 순간이동 자리의 주인공 잔상, 시전·마무리 블러의 주인공 번짐
PIPE_ULT_STREAKS = False          # 궁극기: 순간이동마다 긋던 파란 짧은 궤적(DashStreak). 사용자가 지우라고 했다
PIPE_ULT_PATH = True              # 궁극기: 지나간 길을 파란 선 하나로 잇는다 (끄면 선 없이)
PIPE_ULT_PATH_COLOR = (40, 190, 255)   # 경로 선 색 (궁극기 마무리의 진한 파랑 ULT_DEEP['pipe']와 같다)
PIPE_ULT_PATH_GROW = 0.05         # 새 구간이 앞으로 뻗어 나가는 시간(초)
PIPE_ULT_PATH_FADE = 0.45         # 궁극기가 끝난 뒤 선이 가늘어지고 끊어지며 사라지는 시간(초)

# ----- X1 철파이프 다시 (2026-11-29 사용자 두 번째 지적, docs/opus/TASKS.md 'X1', 참고 docs/reference/X1_pipe_ult.md) -----
PIPE_EXEC_LINES = True            # 대시 3타(표식 처형): 화면을 가르는 긴 가로 빛줄기·그 대시의 궤적. X1이 False로 껐다가 H1에서 되돌림 (흰 속도선은 아래 EXEC_CLEAN)
PIPE_ULT_LINES = False            # 궁극기: 시전·마무리 블러의 가로 속도선, 마무리의 화면 가로 빛줄기를 그리지 않는다 (경로 빛줄기가 주인공)
PIPE_ULT_BAND = True              # K1: 궁극기 마무리의 화면을 가르는 긴 가로 빛줄기(FinisherCut band)는 그린다 (대시 3타 H1과 같이). 흰 속도선은 위 PIPE_ULT_LINES
PIPE_ULT_AIR_LIFT = (150, 240)    # 궁극기: 홀수 번째 순간이동은 적 발 위 이 높이(px)의 공중으로, 번갈아 (경로가 땅·공중으로 꺾여 한 줄로 겹치지 않는다)
PIPE_ULT_PATH_GLOW = (150, 235, 255)   # 경로 빛줄기의 번지는 빛 색 (궁극기 색 ULT_COLORS['pipe']와 같다)
PIPE_ULT_PATH_SURGE = 0.18        # 마무리: 경로 전체가 한꺼번에 가장 굵게 빛나는 시간(초, 실제 시간)

# ----- Y3 무기마다 다른 찍기·대시 3타 (2026-11-29 사용자 "각 무기 별로 찍기( 공중 차징 공격)과 대시 평타 3타효과를 변경하자") -----
# 철파이프·쌍권총·건틀릿만 (사슬은 Y2). 피해·판정·시간은 그대로, 그림만 무기마다 (시트는 tools/make_fx_y3.py).
# 대시 3타(표식 처형)의 색: 예전에는 게이지 구간 색(11/24)이었다. 무기마다 모양과 색이 분명히 다르게 무기 색으로.
Y3_EXEC_COLORS = {'pipe': (176, 204, 255), 'pistol': (92, 242, 206), 'gauntlet': (255, 150, 60)}   # 회백·청 / 민트 / 주황
Y3_PIPE_EXEC_STOP = 0.07          # 철파이프 처형 둘째 일격: 금속 섬광과 함께 짧은 정지(초). 0이면 정지 없음
Y3_PIPE_EXEC_CLANG = 0.3          # 그 금속 섬광(흰 별 + 회청 방사선)이 보이는 시간(초, 실제 시간)
Y3_PISTOL_EXEC_SEEDS = 6          # 쌍권총 처형: 적 몸에 박히는 탄 자국 수 (예고 0.24초 동안 차례로 박혀 둘째 일격에 한꺼번에 터진다)
Y3_PISTOL_EXEC_POP_GAP = 0.025    # 탄 자국끼리 터지는 시간 차(초)
Y3_GAUNTLET_EXEC_PULSES = 3       # 건틀릿 처형: 예고 동안 주황 박동 수
Y3_GAUNTLET_EXEC_LAUNCH = 760.0   # 건틀릿 처형 어퍼컷이 적을 띄우는 속도(px/s, combo.launch, 보스는 뜨지 않는다)
Y3_PISTOL_DIVE_SHOT = 0.045       # 쌍권총 찍기: 떨어지는 동안 아래로 난사하는 연출 간격(초, 판정 없는 탄 줄기)
Y3_PISTOL_DIVE_VOLLEY = 6         # 쌍권총 찍기: 떨어지기 시작하는 순간 아래로 쏘는 탄 줄기 수 (낙하가 0.05~0.2초로 짧아 한 묶음을 먼저)
# ----- Y1 (2026-11-29) '남은 적 N인데 화면에 적이 없다' 안전장치 (src/stage.py _rescue_lost, src/offscreen.py) -----
LOST_RESCUE_TIME = 1.5            # 잠긴 방에서 적(보스 제외)이 방 밖·벽 속에 이만큼(초) 넘게 있으면 가까운 스폰 자리로 옮긴다
# E1 (2026-12-09) 끼임 구조: 쫓는 중인데 이만큼(초) STALL_MOVE px도 못 움직이고 공격도 못 했으면 길을 다시 구하고,
# 그 두 배가 되면 연기와 함께 설 수 있는 자리로 옮긴다 (보스는 옮기지 않는다)
STALL_REPATH_TIME = 3.0
STALL_MOVE = 24.0
# E1 2부 길찾기 (src/enemy_nav.py)
NAV_AIR_SPEED = 380.0              # 길찾기로 뛸 때 공중에서 옆으로 가는 최소 속도(px/s)
NAV_LEAP_GAP = 0.35                # 길찾기 뛰기 사이 최소 간격(초)
FACE_DEADZONE = 24.0               # 주인공이 이 가로 거리 안(바로 위·아래)이면 돌아서지 않는다(px)
FACE_HOLD = 0.3                    # 한 번 돌아선 뒤 이 시간 동안은 다시 돌아서지 않는다(초)
WAKE_DELAY = (0.2, 1.2)            # 방이 잠기면(전투 시작) 자던 적이 이 사이에 엇갈려 깨어난다(초)
LOS_CHECK = 0.15                   # 시야(벽에 가렸는지) 검사 간격(초)
HEAR_TIME = 2.5                    # 주인공이 안 보인 지 이만큼 지나면 소리로 지금 자리를 안다(초)
LOOK_TIME = 1.0                    # 마지막으로 본 자리에 와서 두리번거리는 시간(초)
# E1 3부 무리·닿을 수 없을 때 (src/enemy.py _unreachable·_attack_side, src/enemy_kinds.py Drone 자리)
ATTACK_TOKENS = 3                  # 일반 적이 동시에 공격(예고 포함)하는 최대 수: 피할 수 없는 동시 공격만 막는다
SIDE_HOLD = 1.5                    # 다가갈 쪽(주인공 왼쪽/오른쪽)을 정하면 이 시간 동안 유지(초)
PROWL_DIST = 36.0                  # 기다리는 적이 서성이는 거리(px, 한쪽)
PROWL_SPEED = 0.35                 # 서성이는 속도(걷기의 배율)
PROWL_PAUSE = (0.5, 1.0)           # 서성이다 돌아설 때 멈추는 시간(초). 짧으면 떨어 보인다
ARRIVE_HOLD = 26.0                 # 다가갈 자리에 닿은 뒤, 무리에 밀려 이만큼 어긋나도 다시 걷지 않는다(px)
QUEUE_HOLD = 1.0                   # 동료 뒤에서 기다리는 자리를 이 시간 동안 유지(초, 줄 순서가 흔들려도)
FAR_REACH = 720.0                  # 닿을 수 없을 때 원거리 행동을 쓰는 최대 거리(px)
SLUM_TOSS_DAMAGE = 6               # 슬럼 고철 던지기(위층 주인공에게, 느린 포물선) 피해 (휘두르기 12의 절반)
SLUM_TOSS_TIME = 1.15              # 던진 고철이 닿기까지(초): 보통 포물선(0.85)보다 느리다
QUAKE_RANGE = 360.0                # 간수 울림 찍기: 주인공이 이 가로 거리 안의 위층(1~4줄 위)에 있으면 쓴다
QUAKE_WAVE_LIFE = 0.55             # 위층 바닥을 달리는 충격파 수명(초, 내려찍기 충격파와 같다)
LOB_REACH_DY = 420.0               # 투척병 포물선은 이 높이 차까지 (곧게 던지기는 reach_dy 그대로)
DRONE_SLOTS = ((-150, 0), (150, 0), (0, 130), (-145, 150), (145, 150))   # 드론이 기다리는 자리 (주인공 머리 위 hover 기준 가로·더 높이)
# E1-fix: 양옆 위 자리 ±90 → ±145. 가운데 위 자리와 높이 차가 20px뿐이라 둘 다 자리에서 ±28px 흔들리면 몸(가로 80)이 겹쳤다
DRONE_SLOTS_OUTER = ((-300, 80), (300, 80), (-250, 240), (250, 240), (-420, 200), (420, 200))  # E1-fix: 기본 자리가 벽에 막히거나 다 찼을 때 쓰는 바깥 자리
# (주인공이 벽에 붙으면 벽 쪽 자리를 못 써 드론 여럿이 한 자리를 함께 쓰며 겹쳤다. bridge_06 드론 6마리)
DRONE_DIVE_SIDE = 40               # 불꽃을 뿜으러 내려오는 드론의 가로 자리(±px). 동시에 둘까지
CROSS_HOP_VY = 820.0               # 주인공 건너편으로 갈 때 앞 동료를 뛰어넘는 낮은 뜀(px/s, 도약 힘이 이보다 센 적만)
STRONG_MOVES = STRONG_MOVES + ('quake',)
# E1-fix (2026-12-09): 조사 숫자 고치기 (docs/opus/TASKS.md E1-fix)
NAV_HIGH_LEAP = 1.2                # 뛰는 적(쥐·사냥개·슬럼)이 보통 뜀으로 닿을 수 없을 때 쓰는 높이 뛰기 배율 (1이면 끈다).
                                   # 도약 1250 -> 1500: 약 200px -> 290px (4줄 240px). 주인공의 2단 점프로만 오르던 단에 오른다
NAV_HIGH_WINDUP = 0.35             # 높이 뛰기 전에 웅크리는 시간(초, 먼지가 인다)
QUAKE_RISE_MAX = FAR_REACH         # 간수 울림 찍기가 닿는 위층 높이(px): 예전 4.2줄(252px)에서 원거리 행동 거리까지
HOLD_PROWL_PAUSE = (1.0, 1.6)      # 사거리 안에서 공격 차례를 기다리며 서성일 때 돌아서며 멈추는 시간(초, 치고 물러나기와 겹쳐 떨지 않게)
KEEP_AWAY_MARGIN = 40.0            # 투척병이 거리 두기(keep_away)로 물러날 때 이만큼 더 물러난다(px, 경계에서 되풀이하지 않게)

# E1 4부 게이지 규칙 (2026-12-09 지휘 쪽 결정, 사용자 확인 전): DECISIONS의 '사냥개 -10, 간수 +15'를 게임에 넣는다.
# 수치는 맞았을 때 게이지의 '최종 변화'(피격 기본 손실 LOSS_DAMAGED -5까지 합친 값, 아크·크래셔와 같은 방식).
# 사냥개는 물기·덮치기, 간수는 휘두르기·내려찍기·돌진·충격파·땅울림 모두. 문지기(보스)는 E2 몫이라 넣지 않는다.
# ENEMY_NET_GAUGE_ON = False로 끄면 다른 적처럼 피격 기본 손실(-5)만 남는다
ENEMY_NET_GAUGE_ON = True
ENEMY_NET_GAUGE = {'hound': -10, 'guard': 15}

# ----- H1 대시 3타(표식 처형) 바로잡기 (2026-11-29 사용자 "내가 삭제하라는 건 긴 파랑 줄이 아니라 ... 흰색 줄 여러개랑 주인공 잔상들임",
# docs/opus/TASKS.md 'H1') -----
# 이 무기들의 처형은 긴 가로 빛줄기(FinisherCut band)는 그리고, 블러의 짧고 가는 흰 가로 속도선(BlurSmear.lines·vlines)과
# 주인공 잔상(그 대시의 청록 잔상·블러의 주인공 번짐)은 그리지 않는다. 쌍권총은 범위 밖이라 예전(Y3) 그대로.
EXEC_CLEAN = ('pipe', 'chain', 'gauntlet')
EXEC_BAND = ('pipe', 'chain', 'gauntlet')   # 처형 위에 긴 가로 빛줄기를 그리는 무기 (사슬·건틀릿은 Y2·Y3가 뺀 것을 되돌림)
EXEC_TEXT = False                 # 처형 순간 '처형!' 글자 (사용자 "3타 공격시 나오는 처형 문구는 안나오도록")
# 대시 표식 모양 (사용자 "x 표시 대신에 다른 거 ... 다른 모양이면 좋을듯"). 그림은 tools/make_dash_marks.py가 굽는다
MARK_STYLES = ('diamond', 'chevron', 'ring')   # 다이아몬드 칸 셋이 하나씩 채워짐 / 아래를 가리키는 꺾쇠가 쌓임 / 고리가 1/3씩 닫힘
MARK_STYLE = 'diamond'

# ----- K3 궁극기 개편 (2026-12-09 사용자 "파이프, 건틀릿 지금 대쉬 처형이랑 비슷한 느낌이거나 너무 단조로움. 메이플 스토리 하이퍼나
# 5차 스킬보고 반영해서 제작하자", docs/opus/TASKS.md 'K3', 참고 docs/reference/K3_ults.md) -----
# 컷인·멈춤 '짧게만 허용' (11/24 '화면 멈춤·컷인 띠는 없앤다'를 일부 바꾼다): 철파이프·건틀릿만 시전 순간 짧게 멈추고 어두워진다.
ULT_CAST_STOP = 0.2               # 시전 순간 정지(초, 0.3 안쪽). 쌍권총·사슬은 그대로 멈추지 않는다
ULT_CAST_DIM = 0.62               # 시전 순간의 어둠 세기 (타일 층: 주인공·적·이펙트는 밝게 남는다). 멈춘 첫 장면부터 어둡다
ULT_CAST_DIM_LIFE = 0.55          # 그 어둠이 걷히는 시간(초, 게임 시간)
# 철파이프 '안개 난무' 다듬기: 순간이동 베기(자국이 쌓인다) -> 솟구쳐 거대한 헤이즈 파이프 -> 내려찍기 -> 헤이즈 기둥 물결
PIPE_ULT_FINALE = 'slam'          # 'slam' = K3 내려찍기와 기둥 / 'cut' = 예전 마무리(FinisherCut, 시전 정지 없음)
PIPE_ULT_SHARES = dict(slash=0.5, pillar=0.2, burst=0.3)   # 적 하나가 받는 궁극기 피해 합(1.0)의 나눔: 베기 5번 합 / 기둥 / 자국 폭발
PIPE_ULT_GATHER = 0.14            # 정지가 풀린 뒤 파이프에 헤이즈가 모이는 시간(초)
PIPE_ULT_RISE = 220               # 제자리로 돌아온 뒤 솟구치는 높이(px)
PIPE_ULT_RISE_MIN = 90            # 천장까지 이만큼도 안 남으면 솟구치지 않고 제자리에서 내려찍는다(px)
PIPE_ULT_RISE_TIME = 0.16         # 솟구치는 시간(초). 그동안 거대한 파이프가 머리 위에 맺힌다
PIPE_ULT_HANG = 0.12              # 꼭대기에서 거대한 파이프를 쳐든 채 머무는 시간(초)
PIPE_ULT_SWING = 0.07             # 머리 위에서 앞 아래로 내려찍는 시간(초)
PIPE_ULT_GIANT = 560              # 거대한 파이프 길이(화면 px, 손에서 끝까지 = k3-pipe-giant 시트 280 논리 px x 2). 화면 높이(1080)의 절반 이상
PIPE_ULT_SLAM_REACH = 160         # 솟구치지 못할 때(낮은 천장) 내려찍는 자리: 앞쪽 이만큼(px)
PIPE_ULT_SLAM_STOP = 0.07         # 내려찍는 순간 정지(초). K4-fix: 0.12 -> 닿음(PIPE_ULT_CONTACT) 0.05 + 정지 0.07 (합은 그대로)
PIPE_ULT_LAND = 0.14              # 내려찍은 뒤 바닥으로 내려서는 시간(초)
PIPE_ULT_DROP_MAX = 1400          # 공중에서 썼을 때 아래 바닥을 찾는 깊이(px). 없으면 그 높이에서 내려찍는다
PIPE_ULT_PILLARS = 7              # 기둥 수 (한쪽). 가운데 하나를 더해 모두 15
PIPE_ULT_PILLAR_GAP = 130         # 기둥 사이(px): 한쪽 7 x 130 = 910 -> 방 폭 대부분 (궁극기 둘레 ULT_FLURRY_RADIUS 520보다 넓게)
PIPE_ULT_PILLAR_STEP = 0.045      # 기둥이 하나씩 솟는 간격(초, 가까운 것부터)
PIPE_ULT_PILLAR_HIT = (96, 380)   # 기둥 하나의 판정 (너비, 높이 px)
PIPE_ULT_PILLAR_SPLASH = False    # True면 자국 없는 적도 기둥에 닿을 때 기둥 몫을 받는다 (범위가 방 전체로 넓어진다. 기본은 끔)
# 건틀릿 '천 개의 주먹' (예전 '유성 돌진'은 ULT_GAUNTLET_STYLE = 'meteor'로 돌아간다)
ULT_GAUNTLET_STYLE = 'fists'      # 'fists' = 천 개의 주먹 (제자리 난타 -> 거대한 주먹) / 'meteor' = 유성 돌진 (X4)
ULT_FISTS_GATHER = 0.26           # 정지가 풀린 뒤 한 번의 큰 박동으로 모으는 시간(초)
ULT_FISTS_VOLLEYS = 26            # 난타 수: 한 번마다 대상 적 모두에게 주먹 하나씩
ULT_FISTS_GAPS = (0.085, 0.024)   # 난타 간격: 처음 -> 끝으로 점점 촘촘해진다 (26번 약 1.3초)
ULT_FISTS_FLIGHT = 0.07           # 주먹이 날아와 꽂히는 시간(초)
ULT_FISTS_PER_VOLLEY = 3          # 한 번에 적마다 날아드는 주먹 수 (서로 다른 방향). 연타 수 = 난타 x 이 값 x 적 수
ULT_FISTS_STAGGER = 0.02          # 같은 번의 주먹들이 꽂히는 시차(초). K4-fix: 0.012 -> 0.02 (셋이 한 순간에 겹치지 않게)
ULT_FISTS_FROM = 210              # 주먹이 출발하는 거리(px, 적 가운데에서)
ULT_FISTS_REACH = (1000, 600)     # 난타 대상: 주인공 가운데에서 이 (가로, 세로) 안의 적 = 대략 화면 안. 벽 너머도 (11/19 궁극기 규칙)
ULT_FISTS_TARGETS = 8             # 한 번에 두들기는 적 수 (가까운 순)
ULT_FISTS_SHARES = dict(barrage=0.6, finale=0.4)   # 피해 합(1.0)의 나눔: 난타 전부 / 거대한 주먹과 충격파
ULT_FISTS_HOP = 70.0              # 맞을 때마다 적이 들썩이는 속도(px/s, 땅 위)
ULT_FISTS_HUSH = 0.3              # 난타가 멎은 뒤 정적(초): 거대한 주먹이 화면 위에서 내려와 머문다
ULT_FISTS_HOVER = (820, 470)      # 정적 동안 거대한 주먹 끝(마디)의 높이: 시작 -> 머무는 곳 (px, 찍을 자리 위. 화면 안에 보이게)
ULT_FISTS_FALL = 0.08             # 머물던 곳에서 내리꽂히는 시간(초)
ULT_FISTS_CLUSTER = 300           # 적이 몰린 곳: 이 거리 안의 적 수가 가장 많은 적 (보스가 있으면 보스)
ULT_FISTS_EMPTY = 320             # 적이 없으면 조준한 쪽 이만큼 앞 바닥(px)
ULT_FISTS_SLAM_STOP = 0.15        # 거대한 주먹이 닿는 순간 정지(초)
ULT_FISTS_WAVE_SPEED = 2600.0     # 바닥 충격파가 좌우로 퍼지는 속도(px/s)
ULT_FISTS_WAVE_MAX = 2200.0       # 충격파가 가는 최대 거리(px, 한쪽). 벽에 닿으면 멈춘다
ULT_FISTS_LAUNCH = 820.0          # 충격파에 맞은 적이 튕겨 오르는 속도(px/s, 보스는 뜨지 않는다)
ULT_FISTS_CRACK = 1.0             # 바닥 균열이 남는 시간(초)
# ----- K4 철파이프·건틀릿 궁극기 이펙트 다시 (2026-12-10 사용자 "파이썬 코드로 쭈욱 이은듯한 이펙트 효과 너무 별로임", docs/opus/TASKS.md 'K4') -----
# 피해 시각·몫·판정은 K3 그대로. 그림만: 실행 중에 두 점을 잇는 선·띠 대신 구운 시트(tools/make_fx_k4.py)와 주인공 잔상
PIPE_ULT_SLAM_PATH = False        # 내려찍기 마무리('slam')에서도 순간이동 자리를 잇는 빛 경로(PipeUltPath)를 그리는가. 'cut'은 PIPE_ULT_PATH를 따른다
PIPE_ULT_SLAM_GHOST = (0.55, 0.22)   # 'slam' 순간이동한 자리에 남는 주인공 잔상 (처음 불투명도, 수명 초). 궁극기 색 실루엣
PIPE_ULT_STREAK_MAX = 150         # 'slam' 순간이동마다 도착 자리 쪽에만 남는 짧은 궤적(DashStreak) 길이 상한(px). 출발점까지 잇지 않는다
PIPE_ULT_STREAK = (0.2, 12)       # 그 궤적의 (수명 초, 굵기 px)
PIPE_ULT_ERUPT_SPAN = 480         # 바닥 분출 시트(k4-pipe-erupt)가 덮는 반폭(px). 그 밖의 기둥 자리에는 작은 바닥 균열만 남긴다
ULT_FINALE_BLUR = (0.3, 420)      # 마무리 일격의 방향 블러 (쌍권총 기탄포 총구 블러와 같은 BlurSmear along: 수명 초, 길이 px). 번쩍임 줄이기면 없다
# 건틀릿 평타: 주먹마다 앞에서 터지는 압력(k4-punch, 두 겹 시트). 색은 구간 색 ZONE_GLOW (철파이프 평타처럼 구간을 따른다)
GAUNTLET_PUNCH_BURST = True       # 끄면 예전처럼 빛 번짐(bloom)만
GAUNTLET_PUNCH_BURST_AT = 70      # 주먹 자리: 몸 가운데에서 조준 방향으로 이만큼(px, 주먹 크기 배율을 곱한다)
# K4-fix (2026-12-10 지휘: 마무리 순간의 겹침): 호가 먼저 읽히고 -> 섬광·분출. 공통 폭발·별 섬광은 이 궁극기에서만 작게·짧게
PIPE_ULT_CONTACT = 0.05            # 호가 바닥에 닿은 장면만 보이는 시간(초, 60fps 3프레임). 그다음 정지·흑백 섬광·분출
PIPE_ULT_NOVA_TIME = 0.22          # 내려찍기의 공통 폭발(ult-nova-pipe) 재생 시간(초, 시트 기본 0.66). 분출 뒤에 그린다
PIPE_ULT_BURST_AFTER = 0.1         # 내려찍은 뒤 자국이 가장 일찍 터지는 시각(초): 분출의 윤곽이 먼저 선다 (늦은 자국은 그대로)

# ----- O3 최종 보스 '실험체 N-00 원형' (2026-12-09, src/origin.py · origin_hazards.py · origin_allies.py) -----
# 사용자: "최종 보스 헤이즈 심장? 이거 없애고 좀 강력한 보스를 구상하자", 무기 "떠다니는 결정 검", 검·이펙트는 빨강.
# 높이는 바닥 윗면에서 잰 px, 시간은 초. 게이지 수치(*_net)는 '맞았을 때 최종 변화'(피격 -5 포함). 아래 수치는 플레이 전 값이다.
ORIGIN = dict(
    hp=5600, hb=(64, 168), phases=(0.70, 0.40),
    hover=14, kneel_lift=8, rise_speed=520.0, speed=330.0, accel=1100.0, keep=(300, 520), near=170,
    intro=2.6, intro_drop=820,
    orbit_r=124, orbit_cy=96, orbit_speed=42.0,
    blade_return=1500.0,
    cooldown={1: 1.6, 2: 1.4, 3: 1.15}, windup_mult={1: 1.0, 2: 0.92, 3: 0.84},
    # 1 찌르기 (point): 한 자루씩 겨눠 날린다. 겨눔 aim초 중 끝 lock초는 방향이 고정된다
    thrust_count=(2, 3, 4), thrust_aim=0.66, thrust_lock=0.28, thrust_gap=0.50, thrust_speed=1550.0, thrust_range=1500,
    thrust_damage=6,
    # 2 검 비 (raise): 검이 위로 올랐다가 표시된 자리에 내리꽂힌다. 꽂힌 검은 stay초 남는다(닿으면 stuck_damage)
    rain_rise=0.45, rain_warn=0.95, rain_gap=0.09, rain_speed=2400.0, rain_damage=8, rain_spacing=150,
    rain_stay=(1.5, 1.8, 2.1), stuck_damage=5, stuck_w=30, stuck_h=80,
    # 3 순간이동 부채 베기 (sweep): 사라짐 -> 주인공 곁(검사된 자리)에 나타남 -> 예고 -> 부채꼴. 판정은 앞쪽 reach x 몸 위아래
    fan_vanish=0.30, fan_appear=0.58, fan_gap=170, fan_reach=250, fan_damage=10, fan_net=-12,
    # 4 검 방벽 (cross): 검이 빠르게 돌며 앞에서 오는 공격을 막는다. 그동안 자기 게이지가 오른다. 등 뒤·위에서는 맞는다
    guard_time=2.4, guard_gain=24.0, guard_block_gain=2.0, guard_above=110,
    # 5 검 감옥 (clench): 주인공 둘레에 검이 둥글게 선다(가운데는 예고 시작 때 고정) -> 한꺼번에 안으로 찌른다
    prison_r=230, prison_form=0.35, prison_warn=1.15, prison_damage=10, prison_net=8,
    # 6 일제 관통 (spread): 검 여섯이 사방으로 뻗었다가 돌아온다. 나갈 때·돌아올 때 두 번 판정. 2페이즈부터 두 번
    volley_align=0.7, volley_out=0.32, volley_hold=0.22, volley_back=0.32, volley_range=640, volley_damage=6,
    # 7 결정 기둥 (clench, 2페이즈~): 발밑과 옆에서 솟는다. 발밑 것은 솟자마자 깨지고, 옆 것은 stand초 벽이 된다
    pillar_warn=0.85, pillar_side=240, pillar_stand=2.2, pillar_damage=7,
    # 8 조각 던지기 (point, 2페이즈~): 포물선. 땅에 닿으면 작은 기둥
    chunk_count=(0, 3, 4), chunk_gap=0.32, chunk_flight=0.85, chunk_gravity=1800.0, chunk_damage=7, chunk_splash=70,
    # 9 대검 (spread, 3페이즈): 표시된 세로 줄에 내리꽂힌다. 이 싸움에서 가장 큰 한 방, 예고도 가장 길다
    great_warn=1.6, great_track=0.9, great_speed=3600.0, great_w=110, great_damage=20, great_net=-15, great_stay=1.1,
    # 10 결정 낙하 (raise, 3페이즈): 여러 곳에 떨어진다
    meteor_count=5, meteor_warn=1.0, meteor_gap=0.16, meteor_speed=2600.0, meteor_w=90, meteor_damage=9, meteor_spacing=200,
    # 11 검기 날리기 (sweep, 2페이즈~, N1 2026-12-11): 검 여섯이 모여 바닥을 내리찍으면 진홍 검기가 바닥을 타고 달린다.
    #    높이 qi_h(주인공 키의 2/3)라 뛰어넘거나 대시 무적으로 지나칠 수 있다. 게이지를 조금 더 깎는다(qi_net, drain_floor 규칙)
    #    N1-fix: 54x44 -> 72x56 (그림이 '허리 높이의 반달'로 작았다). 한 번 점프에서 발이 72px 위에 있는 시간 약 0.58초,
    #    검기가 주인공을 지나는 시간 (56+42)/640 = 0.15초 (tests/test_n1_qi.py). 3페이즈는 같은 쪽으로 qi_gap초 뒤 하나 더
    qi_warn=0.85, qi_speed=640.0, qi_h=72, qi_w=56, qi_range=1300, qi_damage=6, qi_net=-8, qi_gap=0.32,   # 피해 8->6: 봇 전후 비교로 보정 (docs/opus/TASKS.md N1)
    # 자기 게이지 (주인공의 각성을 늘 켜 둔 존재): 패턴을 시작할 때 오르고 방벽 동안 차오른다. 100%면 오버로드 폭발 -> 무릎
    self_gain=dict(thrust=10, rain=12, fan=12, guard=0, prison=14, volley=12, pillar=10, chunk=10, greatblade=16, meteor=14, qi=10),
    self_hit_gain=0.03,                    # 맞은 피해 1당 이만큼 (공격적으로 싸우면 오버로드가 빨리 온다)
    burst_warn=1.7, burst_r=400, burst_damage=14, burst_net=10, burst_cap=80,
    kneel_time=4.0, kneel_mult=1.6, kneel_recover=0.7,
    # 게이지 처형 막기 (E2 규칙): 게이지를 더 깎는 공격(*_net < -5)은 주인공 게이지가 drain_floor 이상일 때만 깎는다
    drain_floor=40, low_gauge=25,
    # 동료 실험체 (2페이즈 시작): 그동안 N-00은 위에서 지휘한다
    command_height=560, command_mult=0.2, command_every=4.2,
    # 동료는 2+2로 나온다 (넷이 한꺼번에면 검 여섯·보스와 겹쳐 화면이 읽히지 않고, 봇이 2페이즈를 넘지 못했다): 앞 무리가 흡수되면 wave_gap초 뒤 다음 무리
    ally_waves=(('a', 'b'), ('c', 'd')), wave_gap=1.0,
    absorb_delay=0.8, absorb_time=1.1, absorb_gain=10,
    revive_time=3.0, revive_retry=5.0, revive_hp=0.5,
    ally_blink_after=1.2, ally_blink_cool=3.0,     # 근접 동료: 주인공에게 닿지 못한 채 이만큼 쫓으면 주인공 층으로 옮긴다
    shards=40,
)
ENEMY_STATS['origin'] = dict(
    hp=ORIGIN['hp'], hb=ORIGIN['hb'], speed=0.0, sight=4000, sight_dy=2000, attack_range=0, reach_dy=2000, damage=0,
    windup=1.0, attack_time=0.1, cooldown=1.0, gain_on_hit=0, sprite='v6_origin_idle', leap=0.0, code_drawn=True)
# 동료 실험체: N-03 칼날 팔 돌격 / N-05 떠 있는 파편 원거리 / N-07 결정 방패 / N-08 결정 등불 지원 (이름·번호는 임시)
ENEMY_STATS['origin_a'] = dict(
    hp=240, hb=(46, 120), speed=250.0, sight=4000, sight_dy=900, attack_range=130, reach_dy=150, damage=8,
    windup=0.5, attack_time=0.25, cooldown=1.0, gain_on_hit=0, sprite='v6_origin_ally_a_idle', leap=900.0,
    moves=[('swing', 3), ('lunge', 3)], lunge_speed=780.0, walk_px=26.0, code_drawn=True)
ENEMY_STATS['origin_b'] = dict(
    hp=180, hb=(44, 118), speed=200.0, sight=4000, sight_dy=900, attack_range=700, reach_dy=700, damage=6,
    windup=0.6, attack_time=0.3, cooldown=2.4, gain_on_hit=0, sprite='v6_origin_ally_b_idle', leap=900.0,
    moves=[('throw', 3), ('volley', 1)], keep_away=320, approach=620, projectile_speed=620.0, back_speed=0.6,
    walk_px=26.0, code_drawn=True)
ENEMY_STATS['origin_c'] = dict(
    hp=340, hb=(54, 124), speed=170.0, sight=4000, sight_dy=900, attack_range=140, reach_dy=150, damage=7,
    windup=0.7, attack_time=0.3, cooldown=1.3, gain_on_hit=0, sprite='v6_origin_ally_c_idle', leap=850.0,
    moves=[('swing', 2), ('bash', 3)], bash_speed=640.0, walk_px=28.0, front_mult=0.25, code_drawn=True)
ENEMY_STATS['origin_d'] = dict(
    hp=200, hb=(44, 118), speed=190.0, sight=4000, sight_dy=900, attack_range=720, reach_dy=700, damage=5,
    windup=0.8, attack_time=0.3, cooldown=3.2, gain_on_hit=0, sprite='v6_origin_ally_d_idle', leap=850.0,
    moves=[('throw', 1)], keep_away=380, approach=680, projectile_speed=520.0, back_speed=0.6, walk_px=26.0, code_drawn=True)
for _k in ('origin', 'origin_a', 'origin_b', 'origin_c', 'origin_d'):
    HIT_MATERIAL[_k] = 'boss_crystal' if _k == 'origin' else 'armor_crystal'
SHARDS_PER_KILL['origin'] = ORIGIN['shards']
SHARDS_PER_KILL.update(origin_a=2, origin_b=2, origin_c=3, origin_d=3)
ENEMY_WEIGHT.update(origin_a=1.0, origin_b=0.9, origin_c=2.2, origin_d=0.9)

# Z2-fix (12/15) 문 소리: 변주 가운데 직전과 다른 것을 무작위로 (assets.variant_of). 이름 -> 변주 수. 예전 묶음에는 없다(play_new)
SFX_VARIANTS_Z2 = {'z2_door_open': 3, 'z2_door_close': 3, 'z2_door_open_heavy': 2}
# Z2-fix (12/15) 넘치지 않게 여유 맞추기 (assets.Headroom): 소리를 낼 때 울리는 소리들을 실제 표본으로 더해 한도(음악 몫을 비운 값)를
# 넘으면 이미 나고 있는 것부터 채널 크기를 줄인다(아래 종류·한도). False면 12/14처럼 줄이지 않는다 (한 줄로 끄기).
SFX_HEADROOM = True
SFX_HEADROOM_MUSIC_PEAK = 0.85   # Z2-fix: 가장 큰 곡(N-00 3페이즈 새 판, Z1-fix)의 파일 최대(-1.4 dBFS). 효과음 한도를 음악 최대만큼 비운다
# Z2-fix (12/15 둘째 지휘): 여유 맞추기의 종류(이름 앞부분, 위에서부터 먼저 맞는 것)와 줄이는 양의 한도(dB).
# 예고는 줄이지 않는다. 주인공 명중 최대 -3dB, 재질 겹·휘두름·발사 -6dB(한 타 안에서는 명중보다 2dB 넘게 더 줄지 않게).
# 'tail'은 0.06초 넘게 지난 앞 소리, 'twin'은 같은 프레임의 같은 이름 겹(적 둘을 한 번에 친 둘째 명중). SFX_HEADROOM = False면 12/14 그대로
SFX_HEADROOM_CLASSES = (
    ('warn', ('warn_', 'windup_')),
    ('hit', ('impact_', 'chain_crack', 'chain_latch', 'punch_', 'exec_', 'ult_hit')),
    ('layer', ('hit', 'z2_hurt', 'swing', 'shot', 'chain_swing', 'chain_sweep', 'chain_cinch', 'pistol_', 'throw', 'gauntlet_', 'b1_',
               'z2_hero_cut', 'origin_guard_block', 'origin_blade_hit', 'enemy_hit')),
    ('low', ('step', 'land', 'jump', 'dash', 'orb_', 'accent_', 'mark_', 'kill_streak_', 'absorb_', 'z2_blade_', 'z2_scorch')))
SFX_HEADROOM_CUT_DB = {'hit': 3.0, 'layer': 6.0, 'other': 6.0, 'low': 14.0, 'warn': 0.0, 'tail': 14.0, 'twin': 14.0}

