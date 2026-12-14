# 에셋 출처 (ASSETS)

사용한 모든 이미지·사운드는 아래에 기록한다. (이름 / 출처 URL / 라이선스 / 사용 위치)

## 지금 게임이 쓰는 에셋 (2026-11-27 기준, 이 표가 최신이다)
아래 날짜별 절은 만든 순서대로 쌓인 **기록**이다. 서로 어긋나면 이 표를 따른다. 외부에서 가져온 완성 에셋은 폰트, 기본 효과음 v6의 ElevenLabs 생성 원본(2026-11-30, 무료 플랜 비상업·출처 표기), 효과음 녹음 원본(Kenney·OpenGameArt 발소리, 2026-11-29부터 기본 묶음에서는 쓰지 않고 비교용 예전 묶음에만), 배경음악(OpenGameArt, 2026-11-29부터 기본은 코드로 만든 곡이고 OpenGameArt 곡은 v2 묶음으로 남음)이다.
2026-11-27 R2에서 게임이 실제로 불러오는 파일(`src/sprites.py`의 SKIN·skin_*.json, 그리는 코드의 그림 경로)과 원본 폴더를 맞대어 고쳤다(전에는 11-19 상태라 캐릭터를 Codex로 적고 있었다).
2026-11-27 S2-2에서 효과음을 녹음 원본 바탕의 새 묶음(`assets/sfx_v3`)으로 바꾸고 효과음 줄을 고쳤다. 2026-11-28 S3에서 메뉴 소리·발소리를 더했다.
2026-11-27 Q1에서 소품(무기 걸이·연습장 표지판·장치 셋·진열대·은신처 모루와 화로)을 PixelLab 그림으로 바꾸고 이 표를 고쳤다.
2026-11-27 I1에서 무기 아이콘 넷·아이템 아이콘 10종을 PixelLab 그림으로 바꾸고(형태·분노 아이콘은 새 그림에서 코드로) 이 표를 고쳤다.
2026-11-27 I1-fix에서 무기 아이콘 밝기, 공격력·균열의 분노(따로 뽑음)·흡수·결핍 방지를 고치고 이 표를 고쳤다.
2026-11-27 A1에서 사망·탈출·크레딧(1·3) 장면의 주인공을 Gemini G08 그림으로 바꾸고 이 표를 고쳤다(배경은 Codex 그대로).

| 구분 | 위치 | 만든 방법 | 출처·라이선스 |
|---|---|---|---|
| 주인공 N-09 모든 동작 | `assets/sprites/unified/hero6_*.png`, `hero6.json` (게임은 `n09_*` 이름을 고르고 `sprites.SKIN`이 `hero6_*`로 바꿔 그린다) | PixelLab(`create_image_pixflux`·`edit_image_pro_flash` 디자인, `animate_with_skeleton_v3`·`animate_image_pixminimax` 동작) → `tools/apply_pixellab_hero.py`(알파 정리, 기준 그림 색으로 다시 칠함, 최근접 2배). 기준 그림은 Gemini G01 A안. 기록 `assets/sprites/pixellab/hero_v6_test/GENERATION_LOG.md` (11-23·11-24·11-25 줄) | AI 생성물 (PixelLab) |
| 일반 적 11종·보스 셋(문지기·크래셔·아크. 헤이즈 심장 그림은 12-09 O3에서 게임 파일을 지움, PixelLab 원본 `assets/sprites/pixellab/heart_*_v6/`와 옛 카드 `assets/concept/boss_cards_old/`는 기록으로 남김) | `assets/sprites/unified/v6_<이름>_*.png`, `boss_gatekeeper_*.png`, `skin_<이름>.json` 15개 | PixelLab(`create_image_pro_flash` 디자인, `animate_with_skeleton_v3`·`animate_image_pixminimax` 동작) → `tools/apply_pixellab_char.py`(색 고정, PixelLab이 그린 효과 지우기, 최근접 2배), 심장은 `tools/apply_pixellab_heart.py`. 기록 `assets/sprites/pixellab/<이름>_v6/GENERATION_LOG.md` (11-23·11-25 줄) | AI 생성물 (PixelLab) |
| 은신처 NPC 셋·떠돌이 죄수, 헤이즈 샘 | `assets/sprites/unified/npc_<이름>_idle_1~2.png`, `assets/ui/event_spring_*.png` | PixelLab → `tools/apply_pixellab_event.py` (11-25 줄) | AI 생성물 (PixelLab) |
| 소품: 은신처 무기 걸이·연습장 표지판, 상자(+부서짐)·증기 분출구(+달아오름)·감시 레이저 머리, 진열대(제단·선반·품절 둘), 은신처 모루·화로(4장씩) | `assets/ui/hideout_armory.png`, `hideout_practice.png`, `device_crate*.png`, `device_vent*.png`, `device_laser.png`, `pedestal_gold·shop·gone·gone_shop.png`, `assets/props/hideout_anvil_1~4.png`, `hideout_brazier_1~4.png` | PixelLab(`create_image_pro_flash`, 부서진 상자는 `edit_image_pro_flash`, 화로 불꽃은 `animate_image_pixminimax`, 화풍 기준 = 간수) -> `tools/apply_pixellab_props.py`(색 고정, 떠 있는 점 지우기, 최근접 2배, 달아오름·품절은 같은 그림을 코드로 다시 칠함, 모루 불똥은 옛 Codex T28 장의 자리). 기록 `assets/sprites/pixellab/props_v6/GENERATION_LOG.md` (11-27 Q1). 그 전: 무기 걸이·표지판·장치는 코드 그림, 진열대·모루·화로는 Codex | AI 생성물 (PixelLab) |
| 대화 초상화 8장 | `assets/portraits/<인물>_1~2.png` | PixelLab(`create_image_pro_flash` + `edit_image_pro_flash`), 기준 그림은 Gemini G04 주인공 초상화 (11-25·11-26 줄) | AI 생성물 (PixelLab) |
| 보스 이름 카드 4장 | `assets/backgrounds/boss_card_<보스>.png` | 인물은 PixelLab 클로즈업, 배경은 구역 카드(Codex T33)를 어둡게, `tools/apply_pixellab_boss_cards.py` (11-26 줄) | AI 생성물 (PixelLab + Codex) |
| (시안, 게임에 아직 쓰지 않음) 최종 보스 '실험체 N-00 원형' 몸·검·얼굴 시안 각 셋 | `assets/sprites/pixellab/origin_v6/` | PixelLab `create_image_pro_flash`(몸·얼굴, 화풍 기준 = 간수·주인공 초상화)·`create_image_pixen`(검) -> `tools/o1_origin_boards.py`(알파 정리·떨어진 점 지우기). 기록 `assets/sprites/pixellab/origin_v6/GENERATION_LOG.md` (12-09 O1) | AI 생성물 (PixelLab) |
| 최종 보스(12-09 O3부터 게임에서 씀) '실험체 N-00 원형' 3페이즈 동작 12종, 동료 실험체 넷(남 둘·여 둘) 동작 5종, 붉은 결정 검 16방향·박힌 검·조각·기둥(솟음·섬·부서짐)·운석·대검, 대화 초상화 2장, 보스 이름 카드 | `assets/sprites/unified/v6_origin*_*.png`, `origin_*.png`, `skin_origin.json`, `assets/portraits/origin_1~2.png`, `assets/backgrounds/boss_card_origin.png`, 원본 `assets/sprites/pixellab/origin_v6/raw_o2/` | PixelLab(`create_image_pro_flash`·`edit_image_pro_flash`로 모습, `animate_image_pixminimax`로 동작, `create_image_pixen`으로 소품) -> `tools/apply_pixellab_origin.py`(44색 팔레트 고정, 2배). 초상화는 `tools/apply_pixellab_portraits.py`. 카드 배경은 구역 카드 `zone_haze`(Codex T33)를 어둡게 쓴다. 기준표 `assets/sprites/pixellab/origin_v6/FRAMES.md`, 기록 `GENERATION_LOG.md` 'O2' (12-09) | AI 생성물 (PixelLab, 카드 배경 Codex) |
| 원경·중경 배경판 | `assets/backgrounds/far_<테마>.png`, `mid_<테마>.png` | Codex T49(내장 image_gen) → `tools/apply_backdrops_v6.py`(정수 2배). gold·shop·boss는 같은 판에 테마 색 (11-25 줄) | AI 생성물 (Codex) |
| (M2 12-10, 구역 1 기본) 구운 방 그림: 슬럼(cell) 테마의 방 23개 전부 | `assets/rooms/<템플릿>_cell{,_planks,_plug}.png` + `.json`(격자 해시·씨앗·등 자리) 23벌, 테마 원경·중경 `assets/backgrounds/far_cell_pc.png`, `mid_cell_pc.png`(M2-fix부터 기본에서는 안 쓴다: 구운 방 뒤에 예전 `far_cell.png`·`mid_cell.png` + 안개 한 겹, `config.ROOM_ART_BG`). `config.ROOM_ART = 'baked'`, `ROOM_ART_THEMES = ('cell',)`일 때 그린다(기본). M2-fix(12-10)에 또렷한 돌(1px 줄눈·윗/아랫모서리·실루엣 테두리)로 23방 다시 구움, 달을 뺌. 합계 약 2.8MB(M2-fix 뒤, 방 하나 평균 120KB) | **코드로 그린 것(code-drawn)**. pixelcore(github.com/xikhar/pixelcore `d6ed15e`, Claude Code 스킬) 엔진으로 테마 장면 하나 `tools/pixelcore/room_cell/main.js`가 방 템플릿 격자에서 벽·발판·등·방마다 다른 것·배경을 그리고 빛을 계산, `tools/bake_room.py`가 찍은 그림을 게임 파일로(알파 0/255, 최근접 2배, 256색 이하, 검사). 굽는 법: `python tools/bake_room.py bake cell` (엔진은 저장소에 없다. 스킬 폴더의 것, Chrome + Vulkan), 자세히 `tools/pixelcore/README.md`. PC1의 빛 지도(`_lm`, `_light`)는 뺐다 | pixelcore MIT, 그림은 우리 코드의 출력. 다른 게임 화면·이미지는 입력으로 쓰지 않았다 |
| (M3a 12-10, 기본) 구운 방 그림 2차: 공장(foundry) 22방, 황금방(gold)·정비방(shop)·보스방(boss) 하나씩 | `assets/rooms/<템플릿>_<foundry·gold·shop·boss>{,_planks,_plug}.png` + `.json` 25벌, 테마 원경·중경 `assets/backgrounds/far_<테마>_pc.png`·`mid_<테마>_pc.png`(기본에서는 안 쓴다: 예전 `far_<테마>`·`mid_<테마>` + 안개). foundry 3.4MB, 나머지 0.42MB | **코드로 그린 것(code-drawn)**. pixelcore(github.com/xikhar/pixelcore `d6ed15e`, Claude Code 스킬) 엔진으로 테마 장면 `tools/pixelcore/room_foundry/main.js`(공장), `room_gold`·`room_shop`·`room_boss`(공장 장면의 틀에 색·치수·빛을 바꾼 것)가 방 템플릿 격자에서 벽·발판·방마다 다른 것을 그리고 빛을 계산, `tools/bake_room.py`가 게임 파일로. 굽는 법 `python tools/bake_room.py bake <테마> --no-bg` | pixelcore MIT, 그림은 우리 코드의 출력. 다른 게임 화면·이미지는 입력으로 쓰지 않았다 |
| (M3 12-10, 구역 3 기본) 구운 방 그림: 탑(haze) 테마의 방 22개 전부(균열방·고농도 방 포함) | `assets/rooms/<템플릿>_haze{,_planks,_plug}.png` + `.json` 22벌(88파일, 합계 약 2.6MB), 비교·테스트용 `assets/backgrounds/far_haze_pc.png`, `mid_haze_pc.png`(기본에서는 안 쓴다: 예전 `far_haze.png`·`mid_haze.png` + 안개). `ROOM_ART_THEMES = ('cell', 'haze')`일 때 그린다(기본) | **코드로 그린 것(code-drawn)**. pixelcore(github.com/xikhar/pixelcore `d6ed15e`, Claude Code 스킬) 엔진으로 테마 장면 `tools/pixelcore/room_haze/main.js`가 방 템플릿 격자에서 다듬은 청록 석재·강철 리브·천장 들보·강철 격자 통로·결정 등·방마다 다른 것(결정 틈·콘솔·해치·감시 창·케이블·문장·무너진 구석)을 그리고 빛을 계산, `tools/bake_room.py`가 게임 파일로(알파 0/255, 최근접 2배, 256색 이하, 검사). 굽는 법: `python tools/bake_room.py bake haze --no-bg` | pixelcore MIT, 그림은 우리 코드의 출력. 다른 게임 화면·이미지는 입력으로 쓰지 않았다 |
| (시험, UX1 12-09, UX1-2에서 2차로 다시 구움) 'core' 스킨 타이틀 배경: 같은 장면의 빛 상태 판 | `assets/backgrounds/title_core.png`(평소), `title_core_flash_1~3.png`(번쩍), `title_core_bolt_1~3.png`(줄기만), `title_core_glow.png`(잔광), `title_core_flick_0~7.png`(등불 깜빡임 조각). `config.UI_SKIN = 'core'`일 때만 그린다 | **코드로 그린 것(code-drawn)**. pixelcore(github.com/xikhar/pixelcore `d6ed15e`, Claude Code 스킬) 엔진으로 장면 코드 `tools/pixelcore/ui_title/main.js`가 비 오는 밤의 슬럼·감시탑·탐조등·위 들보와 등을 그리고 빛을 계산, `tools/bake_ui.py`가 찍은 그림을 게임 파일로(depth 보기로 하늘 가려내기, 최근접 2배, 알파 0/255, 검사). 번갯줄기 그림은 mist 판과 같은 PixelLab 조각(`um_bolt_1~3`, `tools/make_ui_mist.py long_bolt`)을 같은 자리에 얹었다. 굽는 법: `python tools/bake_ui.py setup <작업 폴더> title` → `shoot` → `finish` | pixelcore MIT, 그림은 우리 코드의 출력. 다른 게임 화면·이미지는 입력으로 쓰지 않았다 |
| (시험, UX1 12-09) 'core' 스킨 HUD 부품 | `assets/ui/uk_hud_frame_*.png`(9칸 판 테두리 13), `uk_fill_*_8~24.png`(막대 속 45), `uk_dash_*`·`uk_combo_*`·`uk_dot_off`·`uk_wp_d_*`·`uk_wp_row_*`(표시 점·무기 줄 바탕 23). 이름·크기는 짝인 mist 부품 `um_*`과 같고 `config.UI_SKIN = 'core'`일 때 플레이 중 HUD·문 위 보상 판·처음 안내 카드에서만 바꿔 낀다 | **코드로 그린 것(code-drawn)**. pixelcore(github.com/xikhar/pixelcore `d6ed15e`, Claude Code 스킬) 엔진으로 부품 장면 코드 `tools/pixelcore/ui_parts/main.js`가 mist 부품의 모양·색 역할을 받아 재질·무늬로 다시 칠하고, `tools/bake_ui.py`가 위 밝게·아래 어둡게·안쪽 그늘 역할을 나눠 넘긴 뒤 찍은 그림을 잘라 게임 파일로(최근접 2배, 알파 0/255, 검사). 굽는 법: `python tools/bake_ui.py setup <작업 폴더> hud` → `shoot` → `finish` | pixelcore MIT, 그림은 우리 코드의 출력. 다른 게임 화면·이미지는 입력으로 쓰지 않았다 |
| (시험, UX1 12-09) 'core' 스킨 증강 선택 카드 부품 | `assets/ui/uk_card_<common·rare·legendary·curse>[_hot].png`(카드 테두리 8), `uk_divider_*`(구분선 4), `uk_step_on/off`(진화 단계 점), `uk_mist_pool.png`(고른 카드 아래 안개 웅덩이). 이름·크기는 mist 짝 `um_*`과 같고 `config.UI_SKIN = 'core'`일 때 증강 선택 화면에서만 바꿔 낀다 | **코드로 그린 것(code-drawn)**. pixelcore(github.com/xikhar/pixelcore `d6ed15e`, Claude Code 스킬) 엔진으로 `tools/pixelcore/ui_parts/main.js`가 칠하고 `tools/bake_ui.py`가 잘라 게임 파일로(최근접 2배, 알파 0/255, 검사). 굽는 법: `python tools/bake_ui.py setup <작업 폴더> cards` → `shoot` → `finish` | pixelcore MIT, 그림은 우리 코드의 출력. 다른 게임 화면·이미지는 입력으로 쓰지 않았다 |
| (UX1-2 12-09. O3를 합친 뒤부터 게임에서 씀, `origin.FAR`) 최종 보스 N-00 결전 방 원경: 탑 꼭대기의 봉인실 | `assets/backgrounds/far_origin_core.png`(1920x1080, `room.set_far`로 화면에 고정해 중경 없이 그릴 그림. 배선은 보스 코드 작업(O3) 뒤에 따로) | **코드로 그린 것(code-drawn)**. pixelcore(github.com/xikhar/pixelcore `d6ed15e`, Claude Code 스킬) 엔진으로 장면 코드 `tools/pixelcore/arena_origin/main.js`가 깨져 열린 봉인 고리·끊어진 사슬·천장 구멍의 빛기둥·창백한 결정·기둥과 아치를 그리고 빛을 계산, `tools/bake_ui.py`가 찍은 그림을 최근접 2배로(검사: 빨강 없음, 가운데 싸움 띠 어둡게). 굽는 법: `python tools/bake_ui.py setup <작업 폴더> arena` → `shoot` → `finish` | pixelcore MIT, 그림은 우리 코드의 출력. 다른 게임 화면·이미지는 입력으로 쓰지 않았다 |
| 은신처 원경 | `assets/backgrounds/far_hideout.png` | Codex T22 (`generate2dmap`, 내장 image_gen) | AI 생성물 (Codex) |
| 사망·탈출 화면 | `assets/backgrounds/screen_death.png`, `screen_ending.png` | 배경 Codex T11 (`generate2dmap`), 인물은 11-27 Gemini G08(Antigravity 내장 image-generator, 모델 `gemini-3.1-flash-image`)이 지금 주인공으로 다시 그려 합성, `generate2dmap` `hibit_plate.py` 32색 마감 -> `tools/apply_g08_illust.py`. 보고 `docs/gemini/reports/G08.md`, 원본 `assets/sprites/gemini/illust_v2/`, 예전 그림 `illust_v2/before/` (그 전: 캐릭터 영역만 `tools/pixelize_chars.py`로 픽셀화, 11-22 줄) | AI 생성물 (Codex 배경 + Gemini 인물) |
| 엔딩 크레딧 장면 3장 | `assets/backgrounds/credits_1~3.png` | Codex T35 (내장 image_gen, hibit 마감). credits_1·credits_3의 주인공은 11-27 Gemini G08이 다시 그림(위 줄과 같은 방법, credits_3 목도리 끝은 `apply_g08_illust.py`가 청록으로 손질). credits_2(은신처 NPC 셋)는 그대로 | AI 생성물 (Codex 배경 + Gemini 인물) |
| 구역 제목 카드 3장 | `assets/backgrounds/zone_cell.png`, `zone_foundry.png`, `zone_haze.png` | Codex T33 (내장 image_gen, hibit 마감) | AI 생성물 (Codex) |
| 멈춘 방 장식 18종 | `assets/decor/<테마>_<이름>.png` | Codex T31 (내장 image_gen, hibit 마감), 11-23 `tools/pixel2x.py`로 2배 규격 | AI 생성물 (Codex) |
| 움직이는 배경 소품 10종 x 4장 (은신처 모루·화로는 위 소품 줄) | `assets/props/<테마>_<소품>_1~4.png` | Codex T28 (내장 image_gen, hibit 마감), 11-23 `tools/pixel2x.py` | AI 생성물 (Codex) |
| 무기 아이콘 넷·아이템 아이콘 10종·균열의 분노 | `assets/ui/icon_w_<무기>.png`, `assets/ui/icon_<아이템>.png`, `icon_fury.png` | PixelLab `create_image_pro_flash`(한 장에 24x24 칸으로 여럿, 무기는 Q1 걸이 그림·아이템은 증강 갈래 아이콘을 화풍 기준으로) -> `tools/apply_pixellab_icons.py`(칸 자르기, 떠 있는 조각 지우기, 색 고정, 무기 몸통 밝히기, 최근접 2배 48x48). 기록 `assets/sprites/pixellab/icons_v6/GENERATION_LOG.md` (11-27 I1, I1-fix: 무기 밝기를 HUD 칸 대비 기준으로, 공격력·분노를 따로 다시 뽑음, 흡수·결핍 방지는 다른 후보 장). 그 전: 무기는 코드 그림(`tools/make_weapons.py`), 아이템은 Codex T13(`assets/sprites/forge/icons_v1/`, 원본 그대로 남김) | AI 생성물 (PixelLab) |
| 형태 아이콘 넷 | `assets/ui/icon_f_<무기>.png` | `tools/make_form_icons.py`: 무기 아이콘(I1부터 PixelLab) + 코드로 그린 금별 | PixelLab 그림을 코드로 가공 |
| 스팀 상점 그림 (캡슐 4장·라이브러리 배경·로고) | `assets/store/` | Codex T29 + `tools/make_store_art.py`. 게임 안에서는 쓰지 않는다 | AI 생성물 (Codex) |
| UI 'mist' 스킨 (기본): 증강 카드 테두리·장식선·안개, 타이틀 로고·커서·꺾쇠, 번갯줄기 조각 | `assets/ui/um_card_*`, `um_divider_*`, `um_mist_pool`, `um_logo_title`, `um_cursor`, `um_bracket`, `um_bolt_1~3` | PixelLab(`create_image_pro_flash`·`create_ui_asset`) 원본을 `tools/make_ui_mist.py`가 자르고 색만 바꿈 (11-26·11-27 줄) | AI 생성물 (PixelLab) |
| HUD 무기·E 패널의 결정과 무기 칸 틀 (기본 그림 'mix') | `assets/ui/um_wpx_crystal_*`, `um_wpx_slot_*` | PixelLab `create_image_pro_flash`(P1 원본 `assets/sprites/pixellab/ui_wp_v1/raw/`) → `tools/make_ui_mist.py --wp`(색·틀 다듬기) (11-27 P1·W6 줄) | AI 생성물 (PixelLab) |
| 증강 갈래 아이콘 19장 | `assets/ui/up_mut_*.png` | PixelLab 기호 + `tools/make_ui_plate.py`가 코드로 그린 철 원판 (11-26 줄) | AI 생성물 (PixelLab) + 자체 제작 |
| UI 'mist' 코드 부품: HUD 판·막대·작은 표시, 메뉴 글자 뒤 어둠, 무기·E 패널 칸 바탕·배지·꼬리표·E 마름모 테두리, 증강 진행 칸, 고르는 화면 커서 | `assets/ui/um_hud_frame_*`, `um_fill_*`, `um_dash_*`, `um_combo_*`, `um_dot_off`, `um_wp_*`, `um_step_*`, `um_pick_cursor*`, `assets/light/menu_shade_*`, `title_shade*` | `tools/make_ui_mist.py`(numpy, code-drawn) | 자체 제작 |
| 타이틀 배경·대비 판·줄기 판·잔광 판 | `assets/backgrounds/title_mist.png`, `title_flash_1~3`, `title_bolt_1~3`, `title_glow` | `tools/make_ui_mist.py --storm`: 게임 속 배경(`far_cell`·`mid_cell`, Codex T49)에서 코드로 굽고, 줄기는 PixelLab 조각을 이어 붙임 | 자체 가공 (Codex·PixelLab 그림 바탕) |
| 옛 스킨 UI 부품(철판·크리스털) | `assets/ui/up_*` (갈래 아이콘 빼고), `upx_*`, `ui_*` | `up_*`는 `tools/make_ui_plate.py`(code-drawn), `upx_*`는 PixelLab `create_ui_asset` 원본을 `tools/apply_ui_plate.py`로, `ui_*`는 `tools/make_ui.py`(code-drawn). `config.UI_SKIN`을 바꿀 때만 쓴다. HUD의 하트·물약·조준점·미니맵 표시·조각·바늘은 mist에서도 `up_*`(code-drawn)를 쓴다 | 자체 제작 / PixelLab |
| 타일 세트 | `assets/tiles/tile_set_*.png` | `tools/make_world.py` (code-drawn), 11-23 `tools/pixel2x.py`로 2배 규격 | 자체 제작 |
| 전투 이펙트 | `assets/effects/`, 빛 시트 `assets/light/glow_*` | `tools/make_fx2.py` + `tools/fxkit.py`, `make_fx.py`, `make_slash_hq.py`, `make_aura.py`, `recolor_fx.py` (모두 code-drawn) | 자체 제작 |
| 보스 이펙트 25종 (E2 2026-12-09, E2-fx 같은 날 연타 1~3·증원 표시·등장·아크 사라짐·나타남을 다시 굽고 문지기 착지·밀쳐내기·던지는 고철 3종 추가): 크래셔 먼지·벽 충돌·내려치기 1~3·고철 예고·던지는 고철·낙진·게이지 충격파, 보스 타격, 아크 탄·손·흡수 파동·과충전 파동·안개 띠 둘·사라짐·나타남·베기, 기둥 착지, 결정 솟음, 증원 표시·등장, 문지기 뛰어 찍기 착지·밀쳐내기 | `assets/effects/{crasher-dust, crasher-crash, crasher-slam-1~3, rubble-mark, scrap-toss, dust-fall, shockwave-drain, boss-hit, orb-ark, ark-hand, wave-absorb-2, wave-overcharge-2, band-dense, band-clear, ark-vanish, ark-appear, ark-slash, pillar-impact, crystal-rise, summon-mark, summon-burst, gk-vault-land, gk-shove}.png/.json`, 빛 시트 `assets/light/glow_<같은 이름>.png` | `tools/fx_e2_boss.py`(레시피) + `tools/make_fx2.py --e2` + `tools/fxkit.py`. **코드로 그린 것(code-drawn)**, 이미지 생성 모델은 쓰지 않았다 | 자체 제작 |
| 일반 적 예고·발견 그림 (E1, 2026-12-09) | `assets/effects/warn-bang*`('!'), `rush-strip-r/-l`·`rush-head`(돌진·땅울림 바닥 띠), `eye-beam`·`eye-aim`(감시 눈 광선·조준선, 128방향 마디), `scrap-spin`(고철 탄 32방향), `knight-shards`(기사 순간이동 결정 조각), `alert-ping`(적이 주인공을 처음 봤을 때 머리 위 표시), 빛 시트 `assets/light/glow_<같은 이름>.png` | `tools/make_enemy_fx.py`(fxkit 사용, code-drawn). 게임에서는 `src/enemy_fx.py`가 그린다(보스 E2도 같은 함수를 쓴다) | 자체 제작 |
| 최종 보스 N-00 이펙트 25종 (O3 2026-12-09): 검 궤적·명중, 사라짐·나타남, 검 비·조각·대검·낙하 착지, 부채 베기, 방벽 막음, 감옥 닫힘, 기둥 솟음·깨짐, 대검 예고 기둥, 바닥 표시, 오버로드 모으기·폭발, 흡수, 동료 부름, 페이즈 전환, 쓰러짐, 기운 셋(P1~P3)과 무릎 기운 | `assets/effects/origin-*.png/.json`, 빛 시트 `assets/light/glow_origin-*.png` | `tools/fx_o3_origin.py`(레시피) + `tools/make_fx2.py --o3` + `tools/fxkit.py`. **코드로 그린 것(code-drawn)**, 이미지 생성 모델은 쓰지 않았다 | 자체 제작 |
| 최종 보스 N-00 예고 시트 4종 (O3-fix 2026-12-09): 조준 결정 조각 32방향(찌르기·일제 관통), 감옥 조이는 고리, 오버로드 차오르는 고리, 부채 호 | `assets/effects/origin-(aim, prison-ring, burst-ring, fan-warn).png/.json`, 빛 시트 `assets/light/glow_origin-(같은 넷).png` | `tools/fx_o3_origin.py`(`_register_states`) + `tools/make_fx2.py --o3` + `tools/fxkit.py`. **코드로 그린 것(code-drawn)**, 이미지 생성 모델은 쓰지 않았다 | 자체 제작 |
| 최종 보스 N-00 검 날리기 이펙트 7종 (O4 2026-12-10): 검 잔상 3단계 16방향, 출발 스미어 16방향, 출발 터짐 16방향, 지나간 길 빛줄기 16방향 x 3모양, 닿을 때 결정 파편 16방향, 꽂힐 때 반짝임, 대검 양옆 속도선 | `assets/effects/origin-(blade-ghost, blade-smear, blade-launch, wake, shard-hit, blade-dock, great-ghost).png/.json`, 빛 시트 `assets/light/glow_origin-(같은 일곱).png` | `tools/fx_o3_origin.py`(O4 절, `register_o4`) + `tools/make_fx2.py --o3` + `tools/fxkit.py`. 잔상·스미어·대검 속도선은 게임의 검 그림(`origin_blade_*`, `origin_greatblade_1`)을 진홍 색 띠로 다시 칠해 만든다. **코드로 그린 것(code-drawn)**, 이미지 생성 모델은 쓰지 않았다 | 자체 제작 |
| 보스 공격 이펙트·터지는 적 폭발 20종 (E3 2026-12-10): 크래셔 망치 휘두르기 둘·퍼 올려 던지기·땅 강타·도약 착지·이륙, 떨어진 고철·던진 고철 부서짐, 문지기 방패 내려찍기·돌진 흙먼지·이륙·벽 들이받기, 아크 시전 셋(청록·보라·노란 흰빛), 수레 폭발·폭발 정예 폭발·바닥 그을음·폭발 예고 둘. 같은 날 크래셔 연타 1~3(E2)을 판정 상자 폭에 맞게 다시 구움 | `assets/effects/{crasher-swing, crasher-swing-s, crasher-heave, crasher-stomp, crasher-land, crasher-takeoff, rubble-impact, scrap-impact, gk-slam, gk-charge-dust, gk-takeoff, gk-wall, ark-cast, ark-cast-violet, ark-cast-solar, cart-blast, volatile-blast, blast-scorch, blast-warn-cart, blast-warn-volatile}.png/.json`, 빛 시트 `assets/light/glow_<같은 이름>.png` | `tools/fx_e3.py`(레시피) + `tools/make_fx2.py --e3` + `tools/fxkit.py`. **코드로 그린 것(code-drawn)**, 이미지 생성 모델은 쓰지 않았다 | 자체 제작 |
| 한 판에 자주 보이던 약한 이펙트 9종 (F3 2026-12-14): 착지 먼지, 대시 출발 먼지(방향), 연기 한 줌, 일반 적이 헤이즈로 흩어짐, 상자 부서짐(판자·나뭇조각·흙먼지·조각 알갱이), 회복(물약·회복 보상), 문지기 내려찍기(흰 가시·바닥 충격), 물결 전투의 적 등장 예고·나타남. 게임은 예전 이름 `dust-land`·`puff`·`death-burst`·`gk-slam`을 부르면 새 시트를 그린다(`effects.F3_SWAP`) | `assets/effects/{f3-dust-land, f3-dash-kick, f3-puff, f3-death, f3-crate, f3-heal, f3-gk-slam, f3-surge, f3-appear}.png/.json`, 빛 시트 `assets/light/glow_<같은 이름>.png` | `tools/fx_f3.py`(레시피) + `tools/make_fx2.py --f3` + `tools/fxkit.py`. **코드로 그린 것(code-drawn)**, 이미지 생성 모델은 쓰지 않았다. pixelfx(MIT, patch-gg/pixelfx 커밋 `5294518`)의 heavy-landing·ground-slam·disintegrate·poof·heal을 나란히 놓고 박자·기법만 참고했다(코드·그림·시트는 가져오지 않음) | 자체 제작 |
| 보스·적 공격 예고(노랑) 시트 13종과 N-00 공격 연출 시트 10종 (N1 2026-12-11): 조준선 128방향 마디, 기둥·감옥·오버로드·부채 예고, 바닥 표시, '!' 둘, 모이는 점, 돌진 띠·머리, 검기 자국 128방향, 부채 초승달, 바닥 금·먼지, 검 달아오름, 바닥 빛, 대검 빛기둥, 폭발 고리, 재, 바닥 검기. N1-fix(2026-12-11)에서 4종 더함(검기 내리찍기 `n1-qi-slam`, 검기가 남긴 붉은 금 `n1-qi-scar`, 맴도는 검 칼끝 빛 `n1-orbit-glow`, 검 사이 불꽃 128방향 마디 `n1-arc`), 검기·폭발 고리·면 예고(부채·바닥 표시·감옥·오버로드)를 다시 구움 | `assets/effects/n1-*.png/.json`(27종), 빛 시트 `assets/light/glow_n1-*.png` | `tools/fx_n1.py`(예고), `tools/fx_n1_atk.py`(공격), fxkit으로 굽기 (code-drawn) | 자체 제작 |
| N-00 원형의 검 세 번째 손질 시트 22종 (N2 2026-12-11): 검을 감싸는 진홍 불길 16방향 x 4단계, 심 박동, 리본 꼬리 32방향, 앞머리 공기 원뿔, 옆 불티, 접힘·다시 맺힘, 꽂힌 자리 금·새는 빛, 뽑힐 때 파편, 검 비 빛줄기·결정 가시, 기둥 먼지 기둥, 낙하 불꼬리, 발밑 기운, 바닥 그을음·잔불 -> 어두운 자국, 주인공 위 베인 줄, 천장 먼지, 화면 가장자리 빛, 오버로드 폭발 불덩이·남는 불, 검기 길 빛 장막(노랑 예고), 궁극기 눈 띠 | `assets/effects/n2-*.png/.json`(22종), 빛 시트 `assets/light/glow_n2-*.png` | `tools/fx_n2.py`, fxkit으로 굽기 (code-drawn). 눈 띠 `n2-cutin`만 우리 PixelLab 그림 `assets/sprites/pixellab/origin_v6/face_a·face_b.png`의 눈 언저리를 잘라 4배(최근접)로 구움 | 자체 제작 |
| 결전 방 임시 원경 (O3 2026-12-09. 합친 뒤 `far_origin_core.png`로 바꿔 지금은 쓰지 않음) | `assets/backgrounds/far_origin.png` | `tools/make_far_origin.py`: 구역 3 원경 `far_haze.png`(Codex T49)를 어둡고 차갑게 다시 칠하고 방 가운데에 옅은 루비빛 기둥을 더함(코드 가공, 새 그림 생성 없음) | AI 생성물 (Codex) 원본 + 코드 색 조정 |
| 무기 그림(식칼·건틀릿 충격파 투사체) | `assets/sprites/unified/proj_*`, 옛 `assets/ui/icon_w_knife.png`(부르는 코드 없음) | `tools/make_weapons.py`, `tools/make_codeart.py` (code-drawn). 사슬 줄·갈고리·탄환은 실행 중 코드로 그림. 무기 아이콘 넷은 I1부터 PixelLab(위 줄) | 자체 제작 |
| 피해 숫자 픽셀 글꼴 | `assets/ui/dmg_tiny·small·big.png` | `tools/make_digits.py` (코드 그림) | 자체 제작 |
| 화면 분위기·빛 | `assets/ui/vignette.png`, `assets/backgrounds/fog_strip.png`, `assets/light/` | `tools/make_atmosphere.py`, `make_light.py`, `make_glow.py` (code-drawn) | 자체 제작 |
| 효과음 121종 (**기본 묶음 v1 = 2차 발표(11/18) 때의 소리**, 2026-11-29 S6) | `assets/sfx_v1/` (180개 파일, 이름마다 출처 `assets/sfx_v1/MANIFEST.json`) | `tools/make_sfx_v1.py`가 git 기록에서 바이트 그대로 꺼냄: 11/18 파일 21개(`b2d216c`의 `tools/make_sfx.py` 합성) + 같은 사건의 다른 이름 69개(같은 11/18 파일) + Kenney 이전 합성 56개(`e64650d`의 `tools/make_sfx.py`) + v4 합성 34개. 두 커밋의 make_sfx.py는 오디오를 쓰기만 하고 그 커밋 파일은 다시 구우면 바이트까지 같다. 녹음·AI 없음 | 자체 제작 (code-synthesized) |
| 효과음 121종 (비교용 묶음 v4, 2026-11-29 S4, 11-29 S6부터 기본 아님) | `assets/sfx_v4/` (180개 파일, 소리별 상황·설계 `assets/sfx_v4/MANIFEST.json`) | `tools/make_sfx_v4.py` + `tools/sfx_v4/`: 외부 음원 파일을 읽지 않고 numpy·scipy로 직접 합성(모드 합성·잡음 필터 쓸기·FM·톱니 + 모음 필터·합성 임펄스 응답 잔향·포화·압축). AI 소리 생성 없음 | 자체 제작 (code-synthesized) |
| **효과음 202종 + E3 새 이름 6종 (기본 묶음 v6 'ElevenLabs v6', 2026-11-30 E2, 같은 날 E3에서 111종 다시)** | `assets/sfx_v6/` (285개 파일, 이름마다 원본·고른 수치 `assets/sfx_v6/MANIFEST.json`) | **ElevenLabs Sound Effects**(https://elevenlabs.io, 모델 `eleven_text_to_sound_v3`)로 만든 원본을 `tools/make_sfx_v6.py`가 길이·크기만 다듬음(모노 44.1kHz, 앞 무음 자르기, 게임 길이로 자르고 꼬리 페이드, 종류별 목표 크기). 원본 출처: 사용자가 2026-11-29 웹에서 만든 15종 60개(`assets/sfx_src/elevenlabs/`, 커밋 안 함) 가운데 14종 + 발소리 3개, 나머지 172종은 2026-11-30 API로 만든 488개(`tools/elevenlabs_gen.py`, 원본 wav는 커밋 안 함, 프롬프트·설정·크레딧 `assets/sfx_src/elevenlabs_api/LOG.md`·`log.jsonl`) 가운데 고른 것, 15종은 고른 원본의 음 높이를 바꿈. v6에 없는 2종(예전 식칼 `impact_knife`·`ult_final_knife`)은 게임이 v5 합성을 쓴다 | **ElevenLabs 무료 플랜: 비상업 이용만, 공개할 때 출처 표기 필요("elevenlabs.io")**. 크레딧·영상 설명란에 표기. 판매·상업 배포를 하려면 유료 플랜에서 다시 만들어야 한다 |
| 효과음 N-00 원형 34종 (기본 묶음 v6에 더함, 2026-12-10 S5) | `assets/sfx_v6/origin_*.wav` (56개 파일, MANIFEST `origin` = `s5_synth`) | **코드 합성, 자체 제작**(`tools/make_sfx_s5.py`, numpy, 외부 소리·샘플 없음). ElevenLabs 크레딧이 0이라 쓰지 않았다(프롬프트만 `docs/elevenlabs/prompts_s5.csv`) | 우리 것. 다른 묶음(v1·v4·v5)에서는 예전에 빌리던 소리를 낸다 |
| 효과음 N-00 궁극기·검기 날리기 5종 (기본 묶음 v6에 더함, 2026-12-11 N1) | `assets/sfx_v6/n1_*.wav` (`n1_ult_start`, `n1_burst_suck`, `n1_qi_charge`, `n1_qi_slash`, `n1_great_crack`, MANIFEST `origin` = `n1_synth`) | **코드 합성, 자체 제작**(`tools/make_sfx_n1.py`, S5와 같은 numpy 재료, 외부 소리·샘플 없음, ElevenLabs 안 씀) | 자체 제작 |
| 효과음 N-00 눈 띠·페이즈 정적·오버로드 폭발 4종 (기본 묶음 v6에 더함, 2026-12-11 N2) | `assets/sfx_v6/n2_*.wav` (`n2_cutin`, `n2_cutin_short`, `n2_phase`, `n2_burst`, MANIFEST `origin` = `n2_synth`, 이름 목록 `n2_names`) | **코드 합성, 자체 제작**(`tools/make_sfx_n2.py`, S5와 같은 numpy 재료, 외부 소리·샘플 없음, ElevenLabs 안 씀) | 자체 제작 |
| 효과음 N-00 싸움 다시 만들기 (기본 묶음 v6, 2026-12-14 Z2) | `assets/sfx_v6/`의 `origin_*`·`n1_*`·`n2_*` 43종과 주인공 원형의 검 `b1_*` 9종(이름 그대로 내용만 바꿈), 새 사건 `z2_*` 10종, 모두 62종 (MANIFEST `origin` = `z2_mix`/`z2_lumina`/`z2_elevenlabs`, 이름 목록 `z2_names`, 이름마다 쓴 재료 `sources`). 예전 합성판은 `assets/sfx_v6_s5/`(b1 예전판은 `tools/make_sfx_b1.py`로 다시 구울 수 있음) | `tools/make_sfx_z2.py`가 겹쳐 구움(묶음 1~4, `--batch`). 섞음 점검 `tools/z2/mixdown.py`(사건 표를 SDL_mixer처럼 더해 넘침 계산), 실제 창 봇 대결 `tools/z2_window_fight.py`(직접 만든 도구, 라이선스 없음). 재료: ① **lumina-sfx**(`~/.claude/skills/lumina-sfx`, v1.5.0, 오프라인 소리 작업실) 레시피를 `tools/z2/lumina_render.mjs`로 시드 1·2·3 렌더(원본 `assets/sfx_src/lumina_z2/`, 커밋 안 함). 레시피가 쓰는 녹음은 모두 **CC0**(freesound.org, 작가·주소는 `assets/sfx_src/lumina_z2/credits.json`과 스킬의 `sources/recordings.json`), 녹음 없는 레시피는 Lumina 자체 설계 ② E3 때 받은 **ElevenLabs** 원본 공용 층(`assets/sfx_src/elevenlabs_e3/_boom` 등, 새 크레딧 0) ③ numpy 합성 받침(make_sfx_s5의 sub·glass) | **Lumina Open Game Audio License 1.0**: 게임에 넣어 배포·판매 가능, 출처 표기 의무 없음(기록만 남김), **소리 묶음·샘플 라이브러리로 재배포 금지**(그래서 재료 원본은 저장소에 올리지 않는다, `.gitignore`). 녹음 원본은 CC0. ElevenLabs 층은 위 v6 줄과 같은 조건(무료 플랜 비상업, 'elevenlabs.io' 표기) |
| 효과음 W3 증강 16종 (기본 묶음 v6에 더함, 2026-12-11 W3) | `assets/sfx_v6/mut_*.wav` (20개 파일, MANIFEST `origin` = `w3_synth`, 이름 목록 `w3_names`) | **코드 합성, 자체 제작**(`tools/make_sfx_w3.py`, numpy, S5 재료 함수를 다시 씀, 외부 소리·샘플·AI 생성 없음). 주인공 검 소리(검 비·검 감옥·부채·막기)는 N-00 `origin_*`와 겹치지 않게 낮은 쇠 울림으로 새로 짰다(`--check`로 스펙트럼 거리 확인). ElevenLabs 쓰지 않음 | 우리 것. 다른 묶음(v1·v4·v5)에서는 예전에 빌리던 소리를 낸다 |
| 효과음 B1 원형의 검 새 기술 9종 (기본 묶음 v6에 더함, 2026-12-11 B1) | `assets/sfx_v6/b1_*.wav` (11개 파일, MANIFEST `origin` = `b1_synth`, 이름 목록 `b1_names`) | **코드 합성, 자체 제작**(`tools/make_sfx_b1.py`, numpy, S5·W3 재료 함수를 다시 씀, 외부 소리·샘플·AI 생성 없음). 검 쏘기·모여 터지기·검 폭풍(돌기·베기 변주 3·끝)·궁극기(맺힘·쏟아짐·대검) | 우리 것. 다른 묶음(v1·v4·v5)에서는 가까운 예전 소리를 낸다 |
| 효과음 204종 (묶음 v5 '참고 v5', 2026-11-29 W-F, 같은 날 기본, 11-30 E2부터 기본 아님(v6에 없는 이름의 대신 소리·V 비교용), K2에서 새 동작 39종, H4에서 사슬 차징 2종, 11/30 H8에서 게이지 구슬 슈웅 1종 추가) | `assets/sfx_v5/` (289개 파일, 소리별 상황·설계·참고한 짜임 `assets/sfx_v5/MANIFEST.json`) | `tools/make_sfx_v5.py` + `tools/sfx_v5/`: 외부 음원 파일을 읽지 않고 numpy·scipy로 직접 합성(합성 도구는 v4 것). 참고 게임(메이플스토리·스컬·하데스·실크송)의 소리는 받거나 열지 않았고 글 자료만 참고(`docs/sfx_reference.md`). 37종은 v4 설계 그대로. AI 소리 생성 없음 | 자체 제작 (code-synthesized) |
| 효과음 121종 (비교용 묶음 v3, **기본 묶음에서는 쓰지 않음**, 효과음 듣기 V로만) | `assets/sfx_v3/` (예전 묶음 `assets/sfx/`는 되돌리기용으로 그대로, S2판 메뉴·착지는 `assets/sfx_v3_s2/`, `config.SFX_SET`) | `tools/make_sfx_v3.py`: 녹음 원본 141개(Kenney 135개 중 UI Audio 8개, OpenGameArt 발소리 6개)를 자르고·음 높이를 바꾸고·겹쳐 가공, 같은 방 잔향·종류별 목표 크기. 합성(numpy)은 낮은 울림·바람 한 줄 보조만. 원본 `assets/sfx_src/kenney/`(`SOURCE.md`, 묶음마다 `License.txt`), 소리별 원본은 `assets/sfx_v3/MANIFEST.json` (11-27 줄). 발소리 원본 `assets/sfx_src/opengameart_footsteps/`(`SOURCE.md`) (11-28 줄). 예전 묶음: `tools/make_sfx.py`(합성) + `tools/make_sfx_v2.py`(Kenney 74개) | 자체 가공 + Kenney (kenney.nl) **CC0 1.0** + OpenGameArt 발소리 **CC0**(목록 표기, 제출 전 사용자 확인) |
| 배경음악 8곡 (기본 묶음 v3) | `assets/music_v3/` | `tools/make_music_v3.py` + `tools/music_v3/`: 코드로 작곡·합성 (음원·샘플·사운드폰트·AI 생성 없음, 11-29 줄) | 자체 제작 |
| 최종 보스 N-00 곡 4개 + 아크·보스 곡 녹음 층 (v3 묶음) | `assets/music_v3/origin_p1·p2·p3·end.ogg`, 그리고 `ark.ogg`·`boss.ogg`(12-14 Z1 3-4: v3 악보에 녹음 층을 덧입혀 `make_music_origin.py --thicken`으로 다시 구움) | `tools/make_music_origin.py` + `tools/music_origin/`: 코드로 작곡·믹스, 북·쇳소리·사슬·바람은 lumina-sfx 스킬로 구운 녹음 재료(12-14 Z1 줄, 재료표 `tools/music_origin/MATERIALS.md`) | 곡은 자체 제작 · 재료는 freesound **CC0** 녹음, 가공은 Lumina Open Game Audio License 1.0(게임에 넣어 배포 가능, 소리 묶음 재배포 금지, 표기 의무 없음) |
| 배경음악 8곡 (예전 묶음 v2, 기본에서는 안 씀) | `assets/music/` | OpenGameArt.org에서 받은 곡 (11-24 줄: 곡명·작곡가·라이선스). `config.MUSIC_SET = 'v2'`를 고를 때만 쓰며, 그때는 CC-BY 3.0 곡 셋을 크레딧에 표시해야 한다(크레딧이 묶음을 따라 바뀐다). 예전 합성 곡은 지웠다 | **CC-BY 3.0** 3곡 · **CC0** 5곡 |
| 단색 점 | `assets/placeholder/px_*.png` | `tools/make_placeholder_assets.py` | 자체 제작 |
| 폰트 | `assets/fonts/Galmuri11.ttf`, `Galmuri14.ttf` | 갈무리 v2.40.4 (Lee Minseo) | **SIL OFL 1.1** (`assets/fonts/OFL.txt`) |
| (U3 12-14) 키 설정 키보드 그림 부품: 키 몸통 9칸 그림 넷(보통·눌림·밝음·빈 키), 테두리 둘(가는·굵은, 흰색에 묶음 색을 곱한다), 7x7 도트 작은 그림 18(동작 12·자물쇠·공격·조준·비우기·보조 표시), 마우스와 두 버튼 겹, 게임패드 | `assets/ui/kb_cap*.png`, `kb_rim*.png`, `kb_icon_*.png`, `kb_mouse*.png`, `kb_pad.png` (`src/keys_mode.py`가 설정 > 키 설정, 일시정지 > 조작 보기에서 그린다) | **코드로 그린 것(code-drawn)**. `tools/make_ui_keyboard.py`가 도트 1칸에 한 색으로 찍고 최근접 2배(알파 0/255). 키 배치는 실제 키보드(ANSI)의 줄 어긋남·키 폭을 따른 `src/keyboard_board.py` | 자체 제작 |

- 실행 파일 만들기: PyInstaller 6.22.3 (GPL-2.0 + 부트로더 예외: 만든 실행 파일은 우리 라이선스로 배포할 수 있다), `tools/build_exe.py`. 실행 파일에 SDL2 DLL(pysdl2-dll, zlib 라이선스)과 Galmuri 글꼴(OFL, `FONT_LICENSE_OFL.txt`로 같이 넣는다)이 들어간다. 실행 파일 아이콘은 12-14 T4부터 주인공 그림 `assets/sprites/unified/hero6_idle_1.png`(PixelLab, 위 주인공 줄)를 만들 때 정수 배로 늘려 ico로 굽는다(새 파일은 저장소에 없다).
- 쓰는 스킬·도구(개발용, 게임에 포함되지 않음)는 `docs/SKILLS.md`에 있다. agent-sprite-forge와 codixel은 MIT, gamedev-skills는 Apache-2.0.
- 엔딩 크레딧(`src/credits_mode.py`의 `CREDITS`)에 표기한다: Galmuri font by Lee Minseo (SIL OFL 1.1), AI 도구(Claude Code, Codex 내장 이미지 생성(모델명 미제공), PixelLab, Gemini, agent-sprite-forge MIT, ElevenLabs Sound Effects(효과음 원본, 무료 플랜 비상업·출처 표기)), 개발 환경(pico2d, transitions MIT, numpy, Pillow), 효과음 녹음 원본 Kenney CC0, 배경음악(기본 v3는 '코드로 작곡·합성' 한 줄과 최종 보스 곡 재료(freesound CC0 녹음, lumina-sfx로 가공) 한 줄, v2를 고르면 OpenGameArt와 CC-BY 곡의 곡명·작곡가·라이선스), 나머지는 자체 제작. 이 표가 바뀌면 크레딧도 함께 고친다.
- 게임에서 더는 쓰지 않는 것(기록용으로만 남음): `assets/sprites/unified_legacy/`, `assets/sprites/detailed/`, `assets/concept/`, `assets/presentation_examples/`(발표 자료용).
  `assets/sprites/unified/`의 예전 Codex 캐릭터 그림(`n09_*`, `enemy_*`, `boss_crasher_*`, `boss_ark_*`, `heart_*` 등. T02~T05·T10·T20·T23~T27·T30·T37~T46)은 파일은 남아 있지만 게임이 PixelLab 그림으로 바꿔 그린다
  (`sprites.SKIN`·skin_*.json이 덮지 않는 것은 `n09_knife`·`n09_walk` 둘이고 플레이어 코드가 고르지 않는다). 궁극기 컷인 띠 `assets/ui/ult_cutin.png`(Codex T23)도 부르는 코드가 없다(지금 컷인은 code-drawn `effects/cutin-disc`).

---

# 아래는 날짜별 기록

| 이름 | 출처 | 라이선스 | 사용 위치 |
|---|---|---|---|
| `n09.png` | Gemini (모델명 확인 필요), 2026-10-31 생성. 원본 `assets/concept/source/protagonist_illust.webp` | 생성물 이용 조건 확인 필요 | 이전 발표용 (현재 미사용) |
| `enemy_slum.png` | Gemini (모델명 확인 필요), 2026-10-31 생성. 원본 `assets/concept/source/enemy_sheet.webp` | 생성물 이용 조건 확인 필요 | 이전 발표용 (현재 미사용) |
| `enemy_thrower.png` | Gemini (모델명 확인 필요), 2026-10-31 생성. 원본 `assets/concept/source/enemy_sheet.webp` | 생성물 이용 조건 확인 필요 | 이전 발표용 (현재 미사용) |
| `enemy_hound.png` | Gemini (모델명 확인 필요), 2026-10-31 생성. 원본 `assets/concept/source/enemy_sheet.webp` | 생성물 이용 조건 확인 필요 | 이전 발표용 (현재 미사용) |
| `enemy_guard.png` | Gemini (모델명 확인 필요), 2026-10-31 생성. 원본 `assets/concept/source/enemy_sheet.webp` | 생성물 이용 조건 확인 필요 | 이전 발표용 (현재 미사용) |
| `boss_crasher.png` | Gemini (모델명 확인 필요), 2026-10-31 생성. 원본 `assets/concept/source/enemy_sheet.webp` | 생성물 이용 조건 확인 필요 | 이전 발표용 (현재 미사용) |
| `boss_ark.png` | Gemini (모델명 확인 필요), 2026-10-31 생성. 원본 `assets/concept/source/enemy_sheet.webp` | 생성물 이용 조건 확인 필요 | 이전 발표용 (현재 미사용) |

## 3차 발표 자료 (2026-11-30)
- `docs/demo_3rd.mp4`(시연 영상 64.6초, 1080p), `assets/presentation_examples/demo3_final_*.jpg`(그 영상의 정지 화면): `tools/record_demo.py`가 실제 게임을 돌려 찍은 화면과 게임의 효과음(v5)·배경음악(v3)을 합친 것. 화면과 소리 모두 이 저장소의 에셋이며 외부 음원·영상은 없다. 영상 인코딩은 ffmpeg(`imageio-ffmpeg` 패키지에 든 실행 파일, 개발 도구로만 쓰고 저장소에 넣지 않음).
- `assets/presentation_examples/git_daily_3rd.png`: `tools/make_presentation_3rd.py`가 git log로 그린 일별 커밋 그래프 (code-drawn).

## 새 발표용 이미지 (2026-10-31)

OpenAI 내장 이미지 생성 도구로 제작. 정확한 모델명은 도구에서 제공되지 않아 확인 필요. 생성물 이용 조건 확인 필요.

| 파일 | 대상 | 사용 위치 |
|---|---|---|
| `n09_codex.png` | 화이트 | 이전 PPT용 (현재 미사용) |
| `enemy_slum_codex.png` | 슬럼 폐인 | 이전 PPT용 (현재 미사용) |
| `enemy_thrower_codex.png` | 고철 투척병 | 이전 PPT용 (현재 미사용) |
| `enemy_hound_codex.png` | 안개 사냥개 | 이전 PPT용 (현재 미사용) |
| `enemy_guard_codex.png` | 중장갑 간수 | 이전 PPT용 (현재 미사용) |
| `boss_crasher_codex.png` | 크래셔 | 이전 PPT용 (현재 미사용) |
| `boss_ark_codex.png` | 아크 | 이전 PPT용 (현재 미사용) |

## 게임용 정적 스프라이트 시안 (2026-10-31)

OpenAI 내장 이미지 생성 도구로 직접 생성(모델명 미제공, 이용 조건 확인 필요). 원본은 `assets/sprites/source/`, 후처리 PNG는 `assets/sprites/`. 모두 오른쪽 방향의 기본 자세 1프레임이며 애니메이션은 미제작. 현재 게임에는 미연동.

| 파일 | 대상 | 캔버스 |
|---|---|---|
| `n09_idle.png` | 화이트 | 32×32 |
| `enemy_slum_idle.png` | 슬럼 폐인 | 32×32 |
| `enemy_thrower_idle.png` | 고철 투척병 | 32×32 |
| `enemy_hound_idle.png` | 안개 사냥개 | 32×32 |
| `enemy_guard_idle.png` | 중장갑 간수 | 32×32 |
| `boss_crasher_idle.png` | 크래셔 | 32×32 |
| `boss_ark_idle.png` | 아크 (악역 이미지 재생성) | 32×32 |

## 주인공 원본 기준 도트 기본 자세 시안 (2026-10-31)

`assets/sprites/detailed/`의 `n09_idle.png`, `enemy_slum_idle.png`, `enemy_thrower_idle.png`, `enemy_hound_idle.png`, `enemy_guard_idle.png`, `boss_crasher_idle.png`, `boss_ark_idle.png`: OpenAI 내장 이미지 생성 도구(모델명 미제공), 각 1536×1024 RGBA 원본. 게임 애니메이션 및 스프라이트 시트는 미제작이며 투명도와 픽셀 격자는 후처리 검증 필요. 이용 조건 확인 필요.
| `assets/sprites/unified/*_idle.png` (7종) | `assets/sprites/detailed/`의 Codex 생성 이미지를 `tools/pixelize_sprites.py`로 가공(80px 기준 축소, 공통 약 60색 팔레트, 외곽선). 생성 모델명 확인 필요 | 생성물 이용 조건 확인 필요 | 게임 구현용 임시 스프라이트 |

2026-10-31: `detailed/enemy_thrower_idle.png`, `detailed/enemy_guard_idle.png`를 OpenAI 내장 이미지 생성 도구(모델명 미제공)로 수정하고 `unified/`의 해당 두 파일에 기존 공통 팔레트를 적용했다. 이전 상세 원본은 `detailed/previous/`에 보존. 이용 조건 확인 필요.

2026-11-01: `assets/sprites/unified/n09_idle.png`는 발표 PPT 1·3장과 기획서 PPT 7장에, 적·보스 6종의 `*_idle.png`는 발표 PPT 8장과 기획서 PPT 12·13장에 사용한다. PPT 생성 시에만 원본 픽셀을 정수 배율로 확대하며 게임용 원본은 보존한다. 현재는 게임 구현용 임시 기본 자세 시안이다.

## 발표용 설계 목업 (2026-11-01)

`assets/presentation_examples/*.png` (15종): `tools/make_mockups.py`로 직접 그린 설계 스케치. 우리 스프라이트(`assets/sprites/unified/`)와 도형, 시스템 폰트(맑은 고딕)만 사용했고 외부 이미지는 쓰지 않았다. 실제 구현 화면이 아니며 그림에 "설계 목업"이라고 표시했다. 사용 위치: 발표 PPT 1~10장, 기획서 PPT 전반.

## 개발용 임시 이미지 (2026-11-05)
- `assets/placeholder/*.png` (타일, 배경, 단색 점): `tools/make_placeholder_assets.py`로 직접 생성한 이미지. 외부 에셋이 아니며 저작권 문제 없음. 실제 타일·UI 에셋을 정하면 교체한다.

## 폰트 (2026-11-07)
| 파일 | 제작자 | 출처 | 라이선스 | 용도 |
|---|---|---|---|---|
| `assets/fonts/Galmuri14.ttf`, `Galmuri11.ttf` (v2.40.4) | Lee Minseo (quiple) | https://github.com/quiple/galmuri | SIL OFL 1.1 (`assets/fonts/OFL.txt`) | 게임 안 글자 (14px 본문, 11px 작은 글자) |

- 폰트 파일은 수정하지 않고 그대로 포함한다. 파일 자체를 단독으로 판매하지 않는다.
- 엔딩 크레딧의 `[External Assets]`에 "Galmuri font by Lee Minseo (SIL OFL 1.1)"를 표기한다.

## 이펙트 (2026-11-07)
| 파일 | 제작자 | 출처 | 라이선스 | 비고 |
|---|---|---|---|---|
| `assets/effects/*` | patch-gg (pixelfx) | https://github.com/patch-gg/pixelfx | MIT (`pixelfx-LICENSE`, `pixelfx-NOTICE.md`) | pixelfx 코드로 렌더링 후 `tools/finish_effects.py`로 알파 디더·48색·15fps로 마무리. 일부 코드는 Hugo Duprez(Sprite Fusion VFX), rehan-remade(Hollow Crown)의 MIT 코드를 바탕으로 함 |

- pixelfx의 `Patch Pixel` 폰트(gallery/fonts)는 별도 권리라서 쓰지 않는다.
- 엔딩 크레딧에 pixelfx, Hugo Duprez, rehan-remade를 표기한다.

## 이미지 생성 스킬 (2026-11-07, 개발 도구이며 게임에 포함되지 않음)
- 설치된 스킬·도구 전체 현황은 `docs/SKILLS.md`.
- agent-sprite-forge (0x0funky, MIT, commit 6b3da5c): `~/.codex/skills`와 `~/.claude/skills`에 설치. 그 도구로 만든 에셋은 사용한 모델·날짜·프롬프트를 `docs/image_prompts.md`에 기록하고 이 표에 추가한다.
- awesome-gamedev-agent-skills (gamedev-skills, Apache-2.0, 2026-11-15): game-feel, platformer, input-systems, physics-tuning, level-design, game-ui-ux, roguelike, pygame-core 8개를 `~/.claude/skills`에 설치(참고 지침 문서이며 게임에 포함되지 않음). 자세한 평가는 `docs/REFERENCES.md`.
- codixel (mankidev, MIT, commit 604a9dc): `~/.claude/skills/codixel`에 설치(SKILL.md와 core/pixel.js).

## 주인공 스틸컷 시험 (2026-11-07)

| 파일 | 출처 | 라이선스 | 사용 위치 |
|---|---|---|---|
| `assets/sprites/forge/n09_idle_trial.png` | OpenAI Codex 내장 image_gen, 모델명 미제공. 기존 `unified/n09_idle.png` 참조, hibit 후처리 | 생성물 이용 조건 확인 필요 | 사용자 승인 전 시험 시안, 게임 미적용 |

| `assets/sprites/forge/hero_v2/n09_v2_idle.png` | Codex 내장 image_gen, 모델명 미제공, 2026-11-07. 기존 주인공 및 시험 원화 참조 | 생성물 이용 조건 확인 필요 | 승인 전 시험 시안, 게임 미적용 |

## 적·보스 마스터 v2 시험 (2026-11-07)

| 파일 | 출처 | 라이선스 | 사용 위치 |
|---|---|---|---|
| `assets/sprites/forge/enemy_slum_v2/enemy_slum_v2_idle.png` | Codex 내장 image_gen, 모델명 미제공. 기존 캐릭터와 주인공 v2 참조 | 생성물 이용 조건 확인 필요 | 승인 전 시험 시안, 게임 미적용 |
| `assets/sprites/forge/enemy_thrower_v2/enemy_thrower_v2_idle.png` | Codex 내장 image_gen, 모델명 미제공. 기존 캐릭터와 주인공 v2 참조 | 생성물 이용 조건 확인 필요 | 승인 전 시험 시안, 게임 미적용 |
| `assets/sprites/forge/enemy_guard_v2/enemy_guard_v2_idle.png` | Codex 내장 image_gen, 모델명 미제공. 기존 캐릭터와 주인공 v2 참조 | 생성물 이용 조건 확인 필요 | 승인 전 시험 시안, 게임 미적용 |
| `assets/sprites/forge/enemy_hound_v2/enemy_hound_v2_idle.png` | Codex 내장 image_gen, 모델명 미제공. 기존 캐릭터와 주인공 v2 참조 | 생성물 이용 조건 확인 필요 | 승인 전 시험 시안, 게임 미적용 |
| `assets/sprites/forge/boss_crasher_v2/boss_crasher_v2_idle.png` | Codex 내장 image_gen, 모델명 미제공. 기존 캐릭터와 주인공 v2 참조 | 생성물 이용 조건 확인 필요 | 승인 전 시험 시안, 게임 미적용 |
| `assets/sprites/forge/boss_ark_v2/boss_ark_v2_idle.png` | Codex 내장 image_gen, 모델명 미제공. 기존 캐릭터와 주인공 v2 참조 | 생성물 이용 조건 확인 필요 | 승인 전 시험 시안, 게임 미적용 |

## 현재 에셋 현황 요약 (2026-11-11, 위의 옛 표보다 우선)
| 구분 | 위치 | 만든 방법 | 출처·라이선스 | 상태 |
|---|---|---|---|---|
| 캐릭터 7종(주인공·적 4·보스 2) | `assets/sprites/unified/` | Codex(agent-sprite-forge `generate2dsprite` + `finish_frames` hibit)로 만든 납작한 원화를 `tools/finish_character.py`로 픽셀화. 원화·결과는 `assets/sprites/forge/` | AI 생성물. 이미지 모델명은 아래 참고 | 사용 중 (구 파일은 `unified_legacy/`) |
| 이펙트 8종 | `assets/effects/` | pixelfx 렌더 후 `tools/finish_effects.py` | pixelfx MIT (`pixelfx-LICENSE`) | 보관 (아직 게임 연결 전) |
| 폰트 | `assets/fonts/` | 갈무리 14px·11px | SIL OFL 1.1 (`OFL.txt`) | 사용 중 |
| 효과음 13종 (2주차에 휘두르기·적 피격·적 사망·투척 4종 추가) | `assets/sfx/` | `tools/make_sfx.py`로 코드 합성(사각파·삼각파·잡음). 외부 음원 없음 | 직접 제작, 제한 없음(CC0로 취급) | 점프·2단 점프·대시·착지·피격·사망·오버로드 연결, 줍기·E 강화는 연결 전 |
| 임시 타일·배경 | `assets/placeholder/` | `tools/make_placeholder_assets.py` | 직접 제작 | 실제 타일 에셋으로 교체 예정 |
| BGM | (없음) | | | 후보만 정함 (아래) |

**이미지 생성 모델 (확인된 범위)**: Codex CLI 0.144.4, 대화 모델 설정은 `gpt-6.1-sol`(`~/.codex/config.toml`). 캐릭터 이미지는 Codex 내장 image_gen 도구로 생성했고(`master.json`의 `route: host-image_gen`), **이미지 모델명은 도구가 반환하지 않아 알 수 없다**. 콘셉트 이미지(2026-10-31)는 Gemini이며 모델명은 기록이 없다. 제출 전에 Codex 앱·계정 화면 또는 공식 문서에서 이미지 생성 모델명과 이용 조건(상업·공개 사용 가능 여부)을 확인해 이 줄을 채운다.

**BGM 후보 (아직 내려받지 않음, 사용 전 각 페이지에서 라이선스를 직접 확인)**
- Dark Sci-Fi Audio Pack (SRG774, OpenGameArt, CC0로 표기, 루프용 트랙 5개) https://opengameart.org/content/dark-sci-fi-audio-pack
- Ambience Pack 1 - Sci Fi Horror (Joth, OpenGameArt, CC0로 표기, 약 1분 루프 5개) https://opengameart.org/content/ambience-pack-1-sci-fi-horror
- Elevator To Reactor (Hazmat Harry): 같은 페이지에 CC-BY 트랙이 섞여 있어 트랙별 확인 필요
- 쓰지 않는 것: Dark Ambience Loop (qubodup)는 CC-BY 3.0/GPL이라 조건이 까다롭다.

## 코드로 그린 에셋 (2026-11-11, 이미지 모델 없음, 직접 제작)
| 파일 | 만든 방법 | 비고 |
|---|---|---|
| `assets/ui/logo.png` (320×96) | `tools/codeart/make_logo.py`가 SVG를 생성 → agent-sprite-forge의 codeart2d 렌더러(`svg_render.py --crisp --strict-qc`)로 1배 렌더 | 타이틀 로고 "HAZE". 알파 0/255, 8색 |
| `assets/sprites/unified/proj_scrap.png` (42×24) | `tools/codeart/make_scrap.py` → codeart2d 렌더러 (`python tools/make_codeart.py proj_scrap`) | 고철 투척병이 던지는 고철 파이프 조각. 코드로 그린 것(code-drawn). 알파 0/255, 9색 |
| `assets/effects/pipe-slash.png`, `pipe-slash-finisher.png`, `pipe-slash-enhanced.png` (+ `.json`) | `tools/make_slash.py` → **codeart2d 스킬의 `fx_build.py`**(fx.v1 slash + sparks, `--route pixel --strict-qc`)가 그리고 시트로 묶음. 이미지 모델 없음 | 철파이프 휘두르기. 5방향(오른쪽·오른쪽 위·위·오른쪽 아래·아래)×6프레임, 왼쪽은 좌우 반전. 일반(청백), 3타(주황), E 강화(청록)에 충격 불꽃 포함. 알파 0/255, 팔레트 정확(스킬 QA 통과). code-drawn |
| `assets/effects/pipe-slash-fade/awake/critical.png`, `pipe-slash-enhanced.png` (+ `.json`) | `tools/make_slash.py` (codeart2d `fx_build.py`) | 게이지 구간(페이드·각성·위험)과 E 강화(보라)별 휘두르기. 구간마다 색·크기가 다름. code-drawn |
| `assets/effects/aura-fade/awake/critical/enhanced.png` (+ `.json`) | `tools/make_aura.py`: **주인공 실루엣**(n09_idle.png 알파) 거리장 + 위로 흐르는 주기적 fBm 노이즈로 **불꽃 혀**를 만들고 4톤+베이어 디더링으로 양자화, 불씨 입자와 지면 광채를 더함. 결과를 PixelSpec(codeart2d.pixelspec.v1)으로 만들어 **codeart2d `render_pixelspec.py --strict-qc`**로 검사·렌더링 (240×320, 16프레임 반복) | 구간별 오라 4종: 페이드(흐릿한 적갈색), 각성(청록 불꽃), 위험(크고 거센 주황 화염), 강화 준비(보라 에너지 소용돌이). 노멀은 없음. 발 아래 중앙이 기준점. 참고 방향은 픽셀 화염 오라 에셋팩들(OpenGameArt fire aura 128×128 14프레임, 에너지 오라 팩)의 구성과 크기이며 도면을 옮기지 않았다. code-drawn |
| `assets/effects/overload-burst.png` (+ `.json`) | `tools/make_aura.py` (codeart2d `fx_build.py`) | 오버로드 폭발 한 번(링+섬광+불꽃). code-drawn |
| `assets/effects/air-spin-enhanced.png` (+ `.json`) | `tools/make_slash.py` (codeart2d `fx_build.py`) | 강화된 점프 평타(보라 회전 베기). code-drawn |
| `assets/effects/dash-strike.png`, `air-spin.png` (+ `.json`) | `tools/make_slash.py` (codeart2d `fx_build.py`) | 내려찍기(dash-strike의 아래 방향)와 점프 평타(회전 베기 360도). 대시 평타는 시트가 아니라 `effects.PathSlash`가 지나온 경로를 사각 블록으로 그리는 직선(코드 그림, 정수 좌표) |
| `assets/sfx/swing_{fade,awake,critical,enhanced}.wav` | `tools/make_sfx.py` (코드 합성) | 구간·강화별 휘두르기 소리 4종 |
| `assets/tiles/tile_solid_{a,b,c}.png`, `tile_oneway.png`, `tile_spike.png` (40×40) | `tools/codeart/make_tiles.py` → 같은 렌더러 | 벽 3변형(칸 위치로 선택), 얇은 바닥, 가시. 알파 0/255, 3~9색 |
- 전체 재생성: `python tools/make_codeart.py`. 팔레트는 `tools/codeart/palette.json`.
- 이 에셋은 코드로 직접 그린 것이라 외부 저작권이 없고, 엔딩 크레딧에는 "code-drawn"으로 표기한다. (codeart2d 스킬은 MIT, `docs/ASSETS.md`의 agent-sprite-forge 항목 참고)
- 기존 `assets/placeholder/`의 타일은 더 이상 게임에서 쓰지 않는다 (배경 `bg.png`와 단색 점은 계속 사용).

2026-11-11 [Codex] T01 `assets/sprites/forge/n09_v3_idle.png`: Codex image_gen(모델명 미제공), 기존 주인공 참조 후 hibit 처리. 생성물 이용 조건 확인 필요, 검토 대기·게임 미적용.

2026-11-11 [Codex] T01 `assets/sprites/forge/n09_v3b_idle.png`. 프로젝트 주인공 참조로 Codex 내장 image_gen(모델명 미제공) 생성 후 generate2dsprite hibit 마감. 생성물 이용 조건 확인 필요. 검토 대기.

2026-11-11 [Codex] T02 `assets/sprites/forge/enemy_slum_v3_idle.png`, `enemy_thrower_v3_idle.png`, `enemy_guard_v3_idle.png`. 프로젝트 캐릭터를 참조해 Codex 내장 image_gen(모델명 미제공)으로 생성하고 generate2dsprite hibit 방식으로 마감했다. 생성물 이용 조건 확인 필요. 검토 대기.

2026-11-11 [Codex] T01~T03 캐릭터 7종 재제작 후보 `assets/sprites/forge/remake_t01_t03/finished/`. Codex 내장 image_gen(모델명 미제공, 생성물 이용 조건 확인 필요), agent-sprite-forge 6b3da5c(MIT), hibit 마감. 검토 대기.
| `assets/effects/aura-stun.png` (+ `.json`) | `tools/make_aura.py` (PixelSpec, codeart2d `render_pixelspec.py --strict-qc`) | 오버로드 기절 중 몸을 감싸는 전기 아크와 머리 위를 도는 별 (240×320, 16프레임 반복). `overload-burst`는 정수 2배로 다시 만듦. code-drawn |
| `assets/sfx/overload_zap.wav`, `stun_end.wav` | `tools/make_sfx.py` (합성) | 오버로드 폭발 치직 소리, 기절에서 깨어나는 소리. 직접 합성, 저작권 문제 없음 |
| `assets/effects/pipe-slash*.png`, `dash-strike.png`, `air-spin*.png` (+ `.json`) | `tools/make_slash_hq.py` (numpy + Pillow로 직접 그림, 이미지 모델 없음; 이전 `make_slash.py`의 fx_build 판을 대체) | 휘두르기 계열 검기 전부를 다시 만듦: 꼬리·머리가 뾰족한 초승달, 머리가 앞서고 꼬리가 따라잡는 스윙, 바깥 가장자리 흰 코어의 4톤+베이어 디더링, 1px 외곽선, 보조 호·링·섬광·불꽃. 190~310칸 격자에 그려 정수 2배(json scale=2). 방향 5종은 미리 돌려 그림. 구간·강화별 모양이 다르다. code-drawn |
| `assets/tiles/tile_set_<테마>.png` (cell, foundry, haze, gold, shop, boss) | `tools/make_world.py` (numpy + Pillow, 이미지 모델 없음, code-drawn) | v2(2026-11-17): 16열 x 9줄 타일 세트(칸 60x60, 캐릭터와 같은 1배 픽셀 밀도). 이어지는 석조 무늬 벽(이웃 마스크 16종 x 4사분면), 벽 속, 얇은 바닥, 가시, 벽 소품 6종, 매달린·바닥 소품 14종, 문틀·쇠창살·문 빛, 램프 빛. 배치는 `src/room.py`의 ATLAS 설명과 같다 |
| `assets/backgrounds/far_<테마>.png`, `mid_<테마>.png` | `tools/make_world.py` | 원경(1920x1080, 화면 고정): Codex 배경판(`assets/sprites/forge/backgrounds_v1`, T06)에 테마 색을 다시 입힌 것. 중경(1920x1200, 가로 반복 시차 배경): 코드로 그린 기둥·들보·사슬 실루엣. 이전 `bg_<테마>.png`와 `tools/make_tiles_hq.py`는 삭제 |

2026-11-16 [Codex] T04 n09_walk_v3b 및 T06 backgrounds_v1 제작 후보. Codex 내장 image_gen(모델명 미제공, 생성물 이용 조건 확인 필요), agent-sprite-forge 6b3da5c(MIT), hibit. 검토 대기.

2026-11-16 [Codex] T05 대기·공격·피격·점프 14프레임. Codex 내장 image_gen(모델명 미제공), agent-sprite-forge 6b3da5c(MIT), 기존 v3b 팔레트로 hibit. 검토 대기. docs/codex/reports/T05.md.
| `assets/sprites/unified/n09_walk_1~4.png` | Codex T04 결과(`forge/n09_walk_v3b/frames/`)를 2026-11-16 게임에 적용 | 주인공 걷기 4프레임(86x125, 발 기준점 x=37). 달리는 이동 거리에 맞춰 넘어간다(`config.WALK_FRAME_PX`). AI 생성 + hibit 후처리 |
| `assets/sprites/unified/{enemy_slum,enemy_thrower,enemy_guard,enemy_hound,boss_crasher,boss_ark}_idle.png` | Codex T02·T03 재제작(`forge/remake_t01_t03/finished/`)을 2026-11-16 게임에 적용 | 음영·디테일을 강화한 적·보스 6종으로 교체(사냥개는 fit판). 주인공 재제작판(T01 remake)은 걷기와 비율이 달라 보류 |
| `assets/sprites/unified/n09_idle_1~4.png`, `n09_hurt_1~2.png`, `n09_jump_1~4.png` | Codex T05 결과(`forge/n09_breathe_v3`, `n09_hurt_v3`, `n09_jump_v3b`)를 2026-11-16 게임에 적용 | 주인공 숨쉬기 대기 4·피격 2·점프(상승·정점·하강) 4프레임. 프레임마다 발 기준점이 달라 `config.PLAYER_FRAMES`의 기준점으로 맞춰 그린다. 공격 프레임(빈손 펀치)은 쓰지 않고 T07(철파이프 공격)로 다시 시킨다 |

2026-11-16 [Codex] T07 철파이프 공격 5방향 15프레임. Codex 내장 image_gen(모델명 미제공), agent-sprite-forge 6b3da5c(MIT), 기존 v3b 팔레트로 hibit. 검토 대기. docs/codex/reports/T07.md.
| `assets/sprites/unified/n09_swing_{side,up,down,upfwd,downfwd}_1~3.png` | Codex T07 결과(`forge/n09_swing_*_v3`)를 2026-11-16 게임에 적용 | 철파이프를 든 공격 자세 5방향 x 3프레임(준비·타격·마무리). 조준 방향으로 고르고 왼쪽은 좌우 반전. 방향마다 캔버스·발 기준점이 달라 `config.PLAYER_FRAMES`에 기준점을 둔다 |

2026-11-16 [Codex] T08 대시·내려찍기·사망 7프레임. Codex 내장 image_gen(모델명 미제공), agent-sprite-forge 6b3da5c(MIT), 기존 v3b 팔레트로 hibit. 검토 대기. docs/codex/reports/T08.md.
| `assets/sprites/unified/n09_dash_1~2.png`, `n09_plunge_1~2.png`, `n09_death_1~3.png` | Codex T08 결과(`forge/n09_dash_v3`, `n09_plunge_v3`, `n09_death_v3`)를 2026-11-16 게임에 적용 | 주인공 대시 자세 2·내려찍기(파이프를 아래로 겨눔) 2·사망(젖혀짐·무릎 꿇음·엎어짐) 3프레임. 캔버스와 발 기준점이 달라 `config.PLAYER_FRAMES`의 기준점으로 맞춰 그린다 |

2026-11-16 [Codex] T09 폐인·투척병 12프레임. Codex 내장 image_gen(모델명 미제공), agent-sprite-forge 6b3da5c(MIT), T02 재제작 팔레트로 hibit. 검토 대기. docs/codex/reports/T09.md.

2026-11-16 [Codex] T10 크래셔 11프레임. Codex 내장 image_gen(모델명 미제공), agent-sprite-forge 6b3da5c(MIT), T03 재제작 팔레트로 hibit. 검토 대기. docs/codex/reports/T10.md.
| `assets/sprites/unified/enemy_slum_{walk_1~4,attack_1~3,hurt_1}.png`, `enemy_thrower_{throw_1~3,hurt_1}.png` | Codex T09 결과(`forge/enemy_slum_walk_v3c_registered`, `enemy_slum_attack_v3`, `enemy_slum_hurt_v3`, `enemy_thrower_throw_v3`, `enemy_thrower_hurt_v3`)를 2026-11-16 게임에 적용 | 슬럼 걷기 4·공격 3(예고·타격·회복)·피격 1, 투척병 던지기 3·피격 1. 발 기준점은 `config.ENEMY_FRAMES` |

2026-11-16 [Codex] T11 사망·엔딩 화면 후보 2장 assets/sprites/forge/screens_v1/screen_*.png. Codex 내장 image_gen(모델명 미제공), agent-sprite-forge 6b3da5c(MIT), generate2dmap hibit 32색. 검토 대기. docs/codex/reports/T11.md.
| `assets/sprites/unified/boss_crasher_{idle_1~2,smash_1~3,charge_1~2,leap_1~3,hurt_1}.png` | Codex T10 결과(`forge/boss_crasher_*_v3`, 돌진은 `charge_v3b`)를 2026-11-16 게임에 적용 | 크래셔 대기 2·찍기(예고·내려침·마무리) 3·돌진 2·도약(웅크림·공중·착지) 3·피격 1프레임. 발 기준점은 `config.ENEMY_FRAMES`, 도약 공중 프레임은 뜬 높이(41px)만큼 기준점을 낮춘다 |
| `assets/backgrounds/screen_death.png`, `screen_ending.png` | Codex T11 결과(`forge/screens_v1/screen_*_v3.png`)를 2026-11-16 게임에 적용 | 사망 화면(쓰러진 주인공, 헤이즈가 걷히는 감옥 복도)과 엔딩 화면(탈출구로 걸어 나가는 뒷모습). 1920x1080 32색, 글자는 게임이 얹는다 |
| `assets/ui/icon_<id>.png` (cap absorb steady enhance resist dash power vigor heal shard), `assets/ui/pedestal_gold.png`, `pedestal_shop.png`, `pedestal_gone.png` | `tools/make_icons.py` (numpy + Pillow, 이미지 모델 없음) | 아이템 아이콘 10종(48x48, 24x24 격자의 정수 2배, 색 4~7개)과 진열대 3종(120x150). 진열대·HUD·황금방/정비방에 쓴다. Codex T13·T14가 합격하면 같은 이름으로 교체. code-drawn |
| `assets/presentation_examples/demo_combat_v2.png` | 실제 게임 캡처 (2026-11-17) | 2차 발표 1장 데모 화면 (각성 구간 전투, 충격선, HUD 아이콘) |

2026-11-17 [Codex] T13 아이템 아이콘 후보 10종 assets/sprites/forge/icons_v1/icon_*.png. Codex 내장 image_gen(모델명 미제공), agent-sprite-forge 6b3da5c(MIT), 팔레트 잠금 hibit. 검토 대기. docs/codex/reports/T13.md.

## HUD 조각 (2026-11-17, code-drawn, 자체 제작)
| 파일 | 만든 방법 | 비고 |
|---|---|---|
| `assets/ui/hud_*.png` 16개 (게이지 양끝 장식, 바늘, 대시 칸 on/off, 콤보 칸 off/on/fin, 조준점 ready/wait, 미니맵 아이콘 gold/boss/shop/haze, 하트, E 키) | `tools/make_hud.py` (Pillow, 이미지 모델 없음) | 도트 1px, 알파 0/255, 외곽선 #0b1020. 틀은 `src/ui.py`의 `_frame`이 사각형으로 입체 테두리를 그린다. 설계는 game-ui-ux 스킬 지침(색만으로 뜻을 전하지 않기, 글자 18px 이상, 대비)을 따랐다 |

## 배경음악 (2026-11-17, 자체 제작)
| 파일 | 만든 방법 | 비고 |
|---|---|---|
| `assets/music/title.wav` (27.4초), `explore.wav` (38.4초), `boss.wav` (27.4초) | `tools/make_music.py` (numpy로 직접 작곡·합성, 외부 음원·샘플 없음) | 22050Hz 모노 16비트, 반복 재생용(꼬리를 처음으로 넘겨 이음매 없음). D단조. 타이틀·엔딩은 느린 패드와 종소리, 탐험·전투는 100 BPM, 보스전은 140 BPM. 저작권 문제 없음 |
- 이전에 조사한 외부 BGM 후보(OpenGameArt)는 쓰지 않는다.

## Codex 에셋 적용 (2026-11-17)
- `assets/ui/icon_*.png` 10종, `assets/ui/pedestal_*.png` 3종, `assets/backgrounds/screen_title.png`, `assets/sprites/unified/n09_swing_*` 15프레임을 Codex 결과(T13, T14, T16, T15)로 교체했다. 모두 agent-sprite-forge + Codex 내장 image_gen(모델명 미제공)으로 만든 AI 생성물이다. 이전의 코드 그림 아이콘·진열대(`tools/make_icons.py`)는 더 쓰지 않는다.

2026-11-17 [Codex] T12 간수·사냥개 23프레임(`assets/sprites/forge/enemy_guard_*_v3/frames/`, `enemy_hound_*_v3*/frames/`). 자체 캐릭터 마스터를 참조해 Codex 내장 image_gen(모델명 미제공)으로 생성하고 기존 팔레트로 hibit 마감. 생성물 이용 조건 확인 필요. 2026-11-17 [Claude Code] 검토 합격, `tools/apply_enemy_frames.py`로 `assets/sprites/unified/enemy_{hound,guard}_*_N.png`에 복사해 게임에 적용.

2026-11-17 [Codex] T17 `assets/sprites/forge/n09_walk_v4/frames/` 8프레임. 기존 프로젝트 캐릭터 참조를 바탕으로 Codex 내장 image_gen(모델명 미제공) 생성, v3b 팔레트로 hibit 마감. 생성물 이용 조건 확인 필요. 검토 대기.

2026-11-17 [Codex] T17 v4b `assets/sprites/forge/n09_walk_v4b/frames/` 8장. 프로젝트 N-09 걷기 시안을 Codex 내장 image_gen(모델명 미제공)으로 편집한 뒤 v3b 팔레트로 마감. 생성물 이용 조건 확인 필요. 2026-11-17 [Claude Code] 검토 합격, `assets/sprites/unified/n09_walk_1~8.png`로 게임에 적용(T04의 4장을 대신함).

2026-11-17~18 [Codex] T18 `assets/sprites/forge/n09_swing_*_v5/frames/` 25장(기존 T15 15장, 새 중간·회수 10장). 프로젝트 N-09 원화를 참조해 generate2dsprite 0.5.0과 Codex 내장 image_gen(모델명 미제공)으로 제작하고 기존 v3b 팔레트로 hibit 마감. 원화·프롬프트 기록 `assets/sprites/forge/hero_pipe_v5/provenance.json`, 2026-11-18 [Claude Code] 검토 합격, `assets/sprites/unified/n09_swing_*_1~5.png`로 게임에 적용.

2026-11-18 [Codex] T19 `assets/sprites/forge/{n09_run_v1,n09_run_trans_v1}/frames/` 13장. 프로젝트 N-09 마스터를 참조해 generate2dsprite 0.5.0과 Codex 내장 image_gen(모델명 미제공)으로 제작하고 v3b 팔레트로 hibit 마감. 원화와 출처는 `assets/sprites/forge/hero_run_v1/provenance.json`, 2026-11-18 [Claude Code] 검토 합격, `assets/sprites/unified/n09_run_1~8.png`, `n09_run_trans_1~5.png`로 게임에 적용.

2026-11-18 [Codex] T20 assets/sprites/forge/boss_ark_*_v1/frames/ 12동작 23장. 프로젝트 자체 아크 마스터를 참조해 generate2dsprite 0.5.0 + Codex 내장 image_gen(모델명 미제공) 생성, 기존 아크 팔레트로 hibit 마감. 출처·원화·프롬프트는 assets/sprites/forge/ark_actions_v1/provenance.json. 2026-11-18 [Claude Code] 검토 합격, `tools/apply_enemy_frames.py`로 `assets/sprites/unified/boss_ark_*_N.png`에 복사.

2026-11-19 [Codex] T21 assets/sprites/forge/n09_run_v2/frames/ 달리기 8장. 프로젝트 자체 N-09 마스터를 참조한 Codex 내장 image_gen(모델명 미제공) 원화, generate2dsprite 0.5.0 처리, 기존 v3b 팔레트로 hibit 마감. 실제 출처·프롬프트는 assets/sprites/forge/hero_run_v2/provenance.json. 캔버스 105×129·기준점 (55,128), 교대 비율 0.87. 검토 대기.
| 균열의 분노 아이콘 | `assets/ui/icon_fury.png` | `tools/make_fury_icon.py`: Codex T13 공격력 아이콘(`icon_power.png`)의 색상을 보라로 돌림 (2026-11-19) | 자체 제작(파생) |
| 주인공 달리기 8장 (게임용) | `assets/sprites/unified/n09_run_1~8.png` | Codex T21(`forge/n09_run_v2`)에 `tools/soften_run_depth.py`로 앞뒤 팔다리 밝기 차이를 줄인 것 (2026-11-19) | 자체 제작(파생) |

2026-11-19 [Codex] T22 assets/sprites/forge/hideout_v1/far_hideout_v1.png(1920×1080·32색)과 npc_v1/npc_{mechanic,keeper,archivist}_idle_{1,2}.png(대기 6장). Codex 내장 image_gen(모델명 미제공), generate2dmap·generate2dsprite 0.5.0, 프로젝트 hibit 마감 도구로 자체 제작. 원화·도구·프롬프트·측정값은 각 폴더의 provenance.json, NPC 기준점 (64,130), 캔버스 128×132. 검토 대기.

2026-11-19 [Codex] T23 assets/sprites/forge/cutin_v1/cutin_hero_v1.png(1920×420·32색·이진 알파) 및 n09_ult_v1/frames/ult-{1,2}.png(140×132, 기준점 (64,130)). 프로젝트 주인공 마스터를 참조한 Codex 내장 image_gen(모델명 미제공) 생성, generate2dsprite·hibit_plate 0.5.0 및 프로젝트 hibit 도구로 마감. 출처·프롬프트·해시는 각 폴더의 provenance.json. 검토 대기.

2026-11-21 [Codex] T24 assets/sprites/forge/n09_stage2_v1/frames/{s2rise,s2slam}-1~3.png. 프로젝트 N-09 v3b 마스터를 참조한 자체 제작 파생 에셋. Codex 내장 image_gen(모델명 미제공), generate2dsprite 0.5.0 및 프로젝트 hibit 마감. 171×168, 공통 기준점 (70,161), 39색·이진 알파. 원화·프롬프트는 같은 폴더 raw/에 보관. 검토 대기.

2026-11-21 [Codex] T25 assets/sprites/forge/enemy_death_v1/{slum,thrower,guard,hound}/frames/ 수정용 스프라이트 16장(피격 ② 4장·사망 12장). 프로젝트 자체 마스터를 참조한 Codex 내장 image_gen(모델명 미제공)으로 제작하고 generate2dsprite 0.5.0과 기존 종별 hibit 팔레트로 마감. 원화·출처·프롬프트는 assets/sprites/forge/enemy_death_v1/provenance.json. 검토 대기.

2026-11-21 [Codex] T26 assets/sprites/forge/n09_weapon_poses_v1/{knife,gauntlet,chain}/frames/ 10장. 프로젝트 N-09 v3b 마스터와 식칼 투사체·건틀릿 아이콘·사슬 아이콘을 참조한 자체 제작 파생 에셋. Codex 내장 image_gen(모델명 미제공), generate2dsprite 0.5.0과 프로젝트 hibit 마감. 41색·이진 알파. 원화·출처·프롬프트는 assets/sprites/forge/n09_weapon_poses_v1/provenance.json. 검토 대기.

2026-11-21 [Codex] T27 assets/sprites/forge/crasher_walk_death_v1/frames/{walk-1~4,death-1~2}.png 6장. 프로젝트 자체 크래셔 마스터를 참조한 Codex 내장 image_gen(모델명 미제공), generate2dsprite 0.5.0 및 크래셔 기존 hibit 팔레트로 마감. 이진 알파, 불투명 전체 41색. 원화·출처·프롬프트는 assets/sprites/forge/crasher_walk_death_v1/provenance.json. 검토 대기.

2026-11-21 [Codex] T28 assets/sprites/forge/props_anim_v1/<테마>/<소품>/frames/ 배경 소품 12종 48 PNG 및 검토용 GIF 12개. 프로젝트 원경·타일을 참조한 자체 제작 에셋. Codex 내장 image_gen(모델명 미제공), generate2dsprite 0.5.0 및 Agent Sprite Forge hibit 마감기 0.5.0(MIT), 공통 32색·이진 알파·1배. 원화·출처·프롬프트 assets/sprites/forge/props_anim_v1/provenance.json. 검토 대기.

2026-11-21 [Codex] T29 assets/sprites/forge/store_art_v1/ 로고와 캡슐 4장·라이브러리 배경 1장. 프로젝트 자체 이미지 참조 에셋. Codex 내장 image_gen(모델명 미제공), generate2dmap·hibit_plate 0.5.0(MIT) 마감, 파일별 38~48색·1/2/4px 블록. 출처와 프롬프트는 assets/sprites/forge/store_art_v1/provenance.json. 검토 대기.

2026-11-21 [Codex] T30 assets/sprites/forge/thrower_walk_v1/frames/ 고철 투척병 걷기 4장·물러서기 2장. 프로젝트 자체 마스터 참조, Codex 내장 image_gen(모델명 미제공), generate2dsprite 0.5.0과 프로젝트 기존 히비트 팔레트로 마감. 105×131, 발 기준점 (62,127), 이진 알파와 41색. 출처·원화·프롬프트 assets/sprites/forge/thrower_walk_v1/provenance.json. 검토 대기.

2026-11-21 [Codex] T31 assets/sprites/forge/room_decor_v1/<테마>/<소품>.png 정지 장식 18종. 프로젝트 자체 원경·중경·타일·T28 소품 참조. Codex 내장 image_gen(모델명 미제공), generate2dsprite 및 Agent Sprite Forge Hibit 마감기 0.5.0(MIT). 파일별 9~24색·이진 알파·1배. 사용 예정 위치는 슬럼·공장·탑 방의 바닥과 벽·천장. 출처·프롬프트 assets/sprites/forge/room_decor_v1/provenance.json. 검토 대기.

2026-11-21 [Codex] T32 assets/sprites/forge/portraits_v1/<인물>_<1|2>.png 은신처 대화 UI용 초상화 8장. 프로젝트 자체 마스터와 게임 그림 참조, Codex 내장 image_gen(모델명 미제공), generate2dsprite 0.5.0(MIT)과 Pillow 마감, codixel(MIT) 비교판. 200×200, 인물별 공용 32색·이진 알파·1배. 출처와 프롬프트 assets/sprites/forge/portraits_v1/provenance.json. 검토 대기.

2026-11-21 [Codex] T33 assets/sprites/forge/zone_cards_v1/zone_<cell|foundry|haze>.png 구역 전환용 제목 카드 배경 3장. 프로젝트 자체 제목 화면·원경을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dmap 0.5.0(MIT) Hibit 마감, codixel(MIT) 비교판. 1920×400·불투명 32색·1배. 출처와 프롬프트 assets/sprites/forge/zone_cards_v1/provenance.json. 검토 대기.

2026-11-21 [Codex] T34 assets/sprites/forge/boss_cards_v1/boss_card_<crasher|ark>.png 보스방 입장용 카드 2장. 프로젝트 자체 캐릭터·원경·상점 그림 참조, Codex 내장 image_gen(모델명 미제공), generate2dmap 0.5.0(MIT) Hibit 마감, codixel(MIT) 비교판. 1920×400·불투명 32색·1배. 출처와 프롬프트 assets/sprites/forge/boss_cards_v1/provenance.json. 검토 대기.

2026-11-21 [Codex] T35 assets/sprites/forge/credits_scenes_v1/credits_<1|2|3>.png 엔딩 크레딧 배경 3장. 프로젝트 자체 탈출·제목·은신처 그림과 캐릭터 마스터 참조, Codex 내장 image_gen(모델명 미제공), generate2dmap 0.5.0(MIT) Hibit 마감, codixel(MIT) 비교판. 1920×1080·불투명 32색·1배. 출처와 프롬프트 assets/sprites/forge/credits_scenes_v1/provenance.json. 검토 대기.

2026-11-22 [Codex] T36 assets/sprites/forge/drone_v1/ 공장 비행 적 용접 드론 마스터 1장과 동작 13 PNG. 프로젝트 자체 원경·타일·적 그림을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dsprite 및 Agent Sprite Forge Hibit 0.5.0(MIT) 마감, codixel(MIT) 비교판. 마스터 키 90px, 동작 160×136·공통 41색·이진 알파·1배. 출처와 프롬프트 assets/sprites/forge/drone_v1/provenance.json. 검토 대기.

2026-11-22 [Codex] T37 assets/sprites/forge/cart_v1/ 공장 적 자폭 수레 마스터 1장과 동작 11 PNG. 프로젝트 자체 원경·타일·장식 수레·적을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dsprite 및 Agent Sprite Forge Hibit 0.5.0(MIT), codixel(MIT) 비교판. 마스터 키 75px, 동작 160×122·공통 41색·이진 알파·1배. 출처와 프롬프트 assets/sprites/forge/cart_v1/provenance.json. 검토 대기.

2026-11-22 [Codex] T43 assets/sprites/forge/boss_terrain_v1/ 고철 기둥·증기 밸브·용광로 배기구·결정 기둥 각 3장. 프로젝트 자체 원경·타일·소품을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dsprite 및 Agent Sprite Forge Hibit 0.5.0(MIT), codixel(MIT) 비교판. 소품별 공용 32색 이하·이진 알파·1배. 출처와 프롬프트 assets/sprites/forge/boss_terrain_v1/provenance.json. 검토 대기.

2026-11-22 [Claude Code] Codex T36·T37 적용: `assets/sprites/unified/enemy_drone_*`(비행 4·예고 2·분사 3·피격 2·잔해 2·정지 1), `enemy_cart_*`(굴러감 4·예고 3·피격 2·잔해 2·정지 1)로 복사(1배 그대로). 효과음 `windup_drone`·`drone_torch`·`windup_cart`는 `tools/make_sfx.py`로 직접 합성(numpy).

2026-11-22 [Claude Code] Codex T43 적용: `assets/props/boss/`(고철 기둥·증기 밸브·용광로 배기구·결정 기둥 각 3장, 1배 그대로)로 복사. 보스방 지형의 코드 임시 그림을 바꿨다.

2026-11-22 [Codex] T38 assets/sprites/forge/eye_v1/ 탑 벽 포탑 감시 눈 마스터 1장과 동작 10 PNG. 프로젝트 자체 아크·탑 원경·타일·감시 카메라·청록 패널을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dsprite 및 Agent Sprite Forge Hibit 0.5.0(MIT), codixel(MIT) 비교판. 마스터 키 96px, 동작 150×140·공용 46색·이진 알파·1배. 출처와 프롬프트 assets/sprites/forge/eye_v1/provenance.json. 검토 대기.

2026-11-22 [Codex] T39 assets/sprites/forge/knight_v1/ 탑 결정 기사 마스터 1장과 동작 14 PNG. 프로젝트 자체 간수·아크·탑 원경·타일을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dsprite 및 Agent Sprite Forge Hibit 0.5.0(MIT), codixel(MIT) 비교판. 마스터 키 132px, 동작 250×176·공용 41색·이진 알파·1배. 출처와 프롬프트 assets/sprites/forge/knight_v1/provenance.json. 검토 대기.

2026-11-22 [Codex] T40 assets/sprites/forge/wraith_v1/ 탑 헤이즈 망령 마스터 1장과 동작 10 PNG. 프로젝트 자체 각성 오라·아크·탑 원경·타일을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dsprite 및 Agent Sprite Forge Hibit 0.5.0(MIT), codixel(MIT) 비교판. 마스터 키 110px, 동작 192×156·공용 41색·이진 알파·1배. 출처와 프롬프트 assets/sprites/forge/wraith_v1/provenance.json. 검토 대기.

2026-11-22 [Codex] T41 assets/sprites/forge/rat_v1/ 슬럼 헤이즈 쥐 마스터 1장과 동작 9 PNG. 프로젝트 자체 사냥개·폐인·슬럼 원경·타일을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dsprite 및 Agent Sprite Forge Hibit 0.5.0(MIT), codixel(MIT) 비교판. 마스터 키 40px, 동작 124×68·공용 41색·이진 알파·1배. 출처와 프롬프트 assets/sprites/forge/rat_v1/provenance.json. 검토 대기.

2026-11-22 [Codex] T42 assets/sprites/forge/shaman_v1/ 슬럼 누더기 무당 마스터 1장과 동작 11 PNG. 프로젝트 자체 폐인·투척병·보관인·슬럼 원경·타일을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dsprite 및 Agent Sprite Forge Hibit 0.5.0(MIT), codixel(MIT) 비교판. 마스터 키 120px, 동작 192×188·공용 44색·이진 알파·1배. 출처와 프롬프트 assets/sprites/forge/shaman_v1/provenance.json. 검토 대기.

2026-11-22 [Codex] T44 assets/sprites/forge/mutation_ui_v1/ 문양 64×64 4장, 카드 테두리 300×420 3장, 보상 48×48 6장. 프로젝트 자체 UI 아이콘을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dsprite 및 Agent Sprite Forge Hibit 0.5.0(MIT), codixel(MIT) 비교판. 종류별 공용 32색 이하·이진 알파·1배, 테두리 120px 모서리 9분할. 출처와 프롬프트 assets/sprites/forge/mutation_ui_v1/provenance.json. 검토 대기.

2026-11-22 [Codex] T45 assets/sprites/forge/heart_core_v1/ 거대 보스 헤이즈 심장 본체 6장. 프로젝트 자체 아크 마스터·게임 스프라이트·보스 카드·탑과 보스방 원경을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dmap 및 Agent Sprite Forge Hibit 0.5.0(MIT), codixel(MIT) 비교판. 900×560·공용 41색·이진 알파·2px 블록·1배. 출처와 프롬프트 assets/sprites/forge/heart_core_v1/provenance.json. 검토 대기.

2026-11-22 [Codex] T48 assets/sprites/forge/foreground_v1/ 슬럼·공장·탑의 카메라 전경 후보 `fg_cell.png`·`fg_foundry.png`·`fg_haze.png`. 자체 중경을 참조한 Codex 내장 image_gen(모델명 미제공) 신규 생성, generate2dmap Agent Sprite Forge 0.5.0(MIT) 키잉, codixel 픽셀 코어(MIT) 반복 미리보기. 1920×1080·공용 남색 2색·이진 알파·1배. 출처와 프롬프트 assets/sprites/forge/foreground_v1/provenance.json. 검토 대기.

- 2026-11-22: `screen_title`·`screen_death`·`screen_ending`·`credits_1`·`boss_card_crasher`·`boss_card_ark`의 캐릭터 영역만 `tools/pixelize_chars.py`로 픽셀화(자체 가공, 원본 AI 그림은 `assets/concept/bg_ai_original/`). 캐릭터 검은 테두리는 실행 중 `assets.outline_image`로 만든다.
- 2026-11-22: Codex T44(내장 image_gen, 모델명 미제공) 결과를 `assets/ui/mut_*.png`(변이 문양 4), `card_frame_*.png`(카드 테두리 3), `reward_*.png`(방 보상 아이콘 6)으로 그대로 복사. AI 생성물.
2026-11-22 [Claude Code] T48 적용: `assets/backgrounds/fg_cell.png`·`fg_foundry.png`·`fg_haze.png` (Codex T48 foreground_v1 복사, 출처·라이선스는 위 T48 항목과 같음). `Room.draw_foreground`로 UI 아래에 시차 1.35배로 이어 붙여 그린다. 설정 옵션은 만들지 않았다(전투 높이가 비어 있어 가려지지 않음).
- 2026-11-22: Codex T38~T42(내장 image_gen, 모델명 미제공, Hibit 마감) 결과를 `assets/sprites/unified/enemy_(eye|knight|wraith|rat|shaman)_*.png`(59장)로 그대로 복사. AI 생성물. 출처·프롬프트는 `assets/sprites/forge/<이름>_v1/provenance.json`.

2026-11-22 [Codex] T46 assets/sprites/forge/heart_hands_v1/frames/ 헤이즈 심장 기계 오른손 8장. 프로젝트 자체 심장 본체와 아크 장갑을 참조한 Codex 내장 image_gen(모델명 미제공) 신규 생성, generate2dsprite 및 Agent Sprite Forge 0.5.0(MIT) Hibit 마감, codixel 픽셀 코어(MIT) 비교판. 260×260·본체 팔레트 중 공용 39색·이진 알파·2px 블록·1배. 출처와 프롬프트 assets/sprites/forge/heart_hands_v1/provenance.json. 검토 대기.

2026-11-22 [Codex] T47 assets/sprites/forge/heart_arena_v1/의 `far_heart.png`(결전 방 원경 1920×1080) 및 `boss_card_heart.png`(등장 카드 1920×400). 프로젝트 자체 탑·보스방 배경, 아크 카드, 헤이즈 심장 본체와 손을 참조한 Codex 내장 image_gen(모델명 미제공) 신규 생성, generate2dmap 및 Agent Sprite Forge 0.5.0(MIT) Hibit 마감. 파일당 불투명 32색·2px 블록·1배. 출처와 프롬프트 assets/sprites/forge/heart_arena_v1/provenance.json. 검토 대기.
- 2026-11-22: Codex T46·T47(내장 image_gen, 모델명 미제공, Hibit 마감) 결과를 그대로 복사해 게임에 적용. 손 8장 → `assets/sprites/unified/heart_hand_(idle|fist|palm|stun)_1·2.png`(왼손은 좌우 반전), 결전 방 원경 → `assets/backgrounds/far_heart.png`, 등장 카드 → `assets/backgrounds/boss_card_heart.png`. AI 생성물. 출처·프롬프트는 `assets/sprites/forge/heart_hands_v1/provenance.json`, `heart_arena_v1/provenance.json`.

2026-11-23 [Gemini] G01 `assets/sprites/gemini/hero_concepts_v1/` 새 주인공 디자인 시안 3안(`hero_{A,B,C}_{side,sheet,small}.png` 9장). Antigravity 내장 image-generator(모델명 미제공)로 원화 생성 후 PNG 변환, `*_small.png`는 Pillow로 1/24 축소 후 최근접 확대. 검토 대기. docs/gemini/reports/G01.md.
- 2026-11-23: 새 주인공(v6) `assets/sprites/unified/hero6_*.png`, `hero6.json` — PixelLab(pixellab.ai, MCP `create_image_pixflux`·`animate_image_pixminimax`, 체험판)으로 생성, 기준 그림은 Gemini G01 A안(머리를 흰색으로 칠함). 원본·옵션 기록 `assets/sprites/pixellab/hero_v6_test/GENERATION_LOG.md`. 마무리 `tools/apply_pixellab_hero.py`(기준 그림 15색 고정, 머리 위치 맞춤, 최근접 2배). **이용 조건(상업·학업)은 결제 전에 확인해 여기에 적는다.**
- 2026-11-23: 타일·장식·소품·전경(`assets/tiles`, `decor`, `props`, `backgrounds/fg_*`)을 `tools/pixel2x.py`로 2배 픽셀 규격으로 변환(code-drawn 처리, 원본 색만 사용). 원본은 `assets/concept/pixel1x_original/`.

2026-11-23 [Gemini] G04(부분) `assets/sprites/gemini/portraits_v1/hero_portrait.png`(1024×1024). Antigravity 내장 image-generator(`gemini-3.1-flash-image`)로 생성 후 PNG 변환. 나머지 NPC 3장 및 G02·G03은 429 할당량 소진(21:02 KST 초기화)으로 미완료. docs/gemini/reports/G04.md.

2026-11-23 [Codex] T49 `assets/sprites/forge/backdrops_v6/` 슬럼·공장·탑의 v6 원경 3장(960×540)과 반복 중경 3장(1440×540). 기존 프로젝트 배경의 구도를 참고해 Codex 내장 image_gen(모델명 미제공)으로 새로 생성하고 generate2dmap Agent Sprite Forge 0.5.0(MIT)와 Pillow로 마감했다. 파일당 32색·알파 0/255·1픽셀 논리 격자. 출처와 프롬프트 `assets/sprites/forge/backdrops_v6/provenance.json`. 검토 대기.
- 2026-11-23: 빛 번짐 `assets/light/bloom_128.png`, `bloom_256.png` — `tools/make_light.py` code-drawn. 이펙트 시트 전체를 점묘 없는 단색 면으로 다시 그림(make_slash_hq.py, make_fx.py), 예전 시트는 `assets/concept/effects_v6_dither/`.
- 2026-11-24: 주인공 공격 v3 `assets/sprites/unified/hero6_(swing_*, air1, air2, airup, dashcut, e1, s2rise, s2slam, plunge)_*.png` — PixelLab `animate_with_skeleton_v3`(첫 프레임 base96, 손·파이프 키포인트는 `assets/sprites/pixellab/hero_v6_test/raw/v3_kp/gen_v3.py`). 마무리 `tools/apply_pixellab_hero.py`(회색 초승달 제거 추가). 이펙트 `assets/effects/pipe-slash-*-flat.png`, `pipe-slash-finisher-rise.png`은 `tools/make_slash_hq.py`로 코드로 그림(code-drawn, 이미지 모델 없음).
- 2026-11-24: 손맛 다듬기 — `assets/ui/dmg_tiny·small·big.png`(tools/make_digits.py), `assets/light/dot_48.png`(make_light.py), `assets/light/glow_*.png`(make_glow.py: 이펙트 시트를 흐려 만든 빛), `assets/sfx/kill_streak_1~6.wav`·`absorb_done.wav`·`absorb_1~5.wav`(make_sfx.py 합성). 모두 코드로 만듦(code-drawn / code-synthesized, 외부 음원·이미지 모델 없음).
- 2026-11-24: 효과음 v2 녹음 원본 — Kenney(kenney.nl) Impact Sounds 1.0·Interface Sounds·Sci-fi Sounds·RPG Audio·Digital Audio, **CC0 1.0**(개인·교육·상업 사용 가능, 출처 표시 의무 없음). 쓰는 74개만 `assets/sfx_src/kenney/<묶음>/`(License.txt 포함). 가공 `tools/make_sfx_v2.py`(자르기·음 높이·겹치기, 합성 바람·쿵·종소리 추가) → `assets/sfx/*.wav`. 크레딧에 Kenney 표시.
- 2026-11-24: 배경음악 v2 — OpenGameArt.org에서 사용자 승인 후 받음 (`assets/music/`): title.ogg = Rise of Spirit / Alexandr Zhelanov (CC-BY 3.0), hideout.ogg = Galactic Temple / yd (CC0), explore.ogg = EmptyCity / yd (CC0), factory.mp3 = Gi-i Dark Ambient Techno / SouljahdeShiva (CC-BY 3.0), tower.ogg = Ancient Apparitions / marcelofg55 (CC-BY 3.0), combat.ogg = Dark Horse / Centurion_of_war (CC0), boss.mp3 = Battle Theme A / cynicmusic (CC0), ark.mp3 = The 9th Circle V2 / Joth (CC0). CC-BY 곡은 크레딧(credits_mode)에 곡명·작곡가·라이선스 표시. 예전 합성 곡(tools/make_music.py, code-synthesized)은 삭제.

2026-11-24 [Gemini] G05(1·2차) `assets/sprites/gemini/ui_concepts_v1/ui_{A,B,C}_{hud,pause}.png` 6장(1920×1080, 960×540 기준 2× 최근접 PNG). 기존 게임 캡처를 바탕으로 Antigravity 내장 image-generator(`gemini-3.1-flash-image`)로 UI 시안 편집 생성(B안 HUD 우상단 중복 사각형은 원본 캡처 배경 픽셀로 복원). 증강 카드 3장은 429 할당량 소진으로 미생성. 검토 대기(게임 미적용). docs/gemini/reports/G05.md.
- 2026-11-24: 쌍권총 — 겨눔 자세 `assets/sprites/unified/hero6_pistol_1.png`(PixelLab edit_image_pro_flash로 만든 base_pistols를 apply_pixellab_hero.py로), 아이콘 `assets/ui/icon_w_pistol.png`(make_weapons.py, code-drawn), 궁극기 폭발 `assets/effects/ult-nova-pistol`(make_fx.py)·빛(make_glow.py), 총알·총구 섬광은 실행 중 코드로 그림, 소리 shot·shot_*·impact_pistol·ult_final_pistol(make_sfx_v2.py: 합성 + Kenney CC0).
- 2026-11-29: 건틀릿·사슬 선 자세 `assets/sprites/unified/hero6_gauntlet_stand_1.png`·`hero6_chain_stand_1.png` — 11/24에 PixelLab(inpaint)으로 만든 무기 기준 그림 `assets/sprites/pixellab/hero_v6_test/raw/base_gauntlets.png`·`base_chain.png`을 `tools/apply_pixellab_hero.py`로 적용(새 생성 없음). 무기를 든 대기·멈춤에 쓴다(G1).
- 2026-11-24: 사슬 고리·작살 갈고리(`weapon.draw_chain`·`draw_hook`)와 건틀릿 돌진 궤적(`weapon.RushTrail`)은 실행 중 코드로 그린다(code-drawn, 새 파일 없음, 빛은 기존 `assets/light/dot_48.png`).
- 2026-11-24: 이펙트 v8 1차 — `assets/effects/hit-(fade·normal·awake·critical·enhanced·enhanced2·enhanced3).png`, `haze-blast.png`와 빛 시트 `assets/light/glow_<같은 이름>.png`를 `tools/make_fx2.py` + `tools/fxkit.py`로 다시 만듦(code-drawn, numpy, 이미지 모델 없음, 방식 참고는 `docs/REFERENCES.md`). 예전 시트는 git 기록에 있다.
- 2026-11-24: 이펙트 v8 2차 — `assets/effects/cut-mark(-big)`, `impact-rays(-big)`, `shock-ring-(s·m·l)`와 빛 시트(`assets/light/glow_<같은 이름>.png`): `tools/make_fx2.py` + `tools/fxkit.py`(code-drawn). 회색조로 굽고 게임이 색을 곱한다.
- 2026-11-24: 이펙트 v8 3차 — `assets/effects/flare.png`(별 섬광)과 `assets/light/glow_flare.png`: `tools/make_fx2.py`(code-drawn). 화풍 참고는 사용자가 준 INARI 화면(그림은 쓰지 않음).
- 2026-11-24: 이펙트 v8 4차 — `flare-s`(작은 별 섬광) 추가, 위험 구간을 레드로 다시 구움: `hit-critical`(make_fx2.py), `pipe-slash-critical(-flat)`(make_slash_hq.py), `aura-critical`(make_aura.py)와 그 빛 시트. 모두 code-drawn.
- 2026-11-24: 큰 마무리 연출 시트 `assets/effects/fin-burst.png`·`exec-crescent.png`와 빛 시트: `tools/make_fx2.py`(code-drawn, haze-fx 절차). 구성은 INARI 영상의 장면 순서를 참고(그림은 쓰지 않음). 처음 만든 도장 시트 exec-disc·exec-star는 삭제.
- 2026-11-24: 이펙트 v8 5차 — `assets/effects/pipe-slash*`(13종), `air-spin*`(4종), `puff`·`surge`·`dust-land`·`quake-blast`·`death-burst`, `ult-nova-*`(5종), `overload-burst`와 빛 시트를 `tools/make_fx2.py`(code-drawn, haze-fx 절차)로 다시 만듦.
- 2026-11-24: `assets/effects/overload-burst.png`(입자로만 만든 폭발)·`overload-gather.png`(모이는 기운)와 빛 시트: `tools/make_fx2.py`(code-drawn). 구성 방식은 pixelfx의 불덩이 입자를 참고(코드·결과물은 쓰지 않음).
- 2026-11-24: `glint`(맞부딪침 반짝임)는 만들었다가 같은 날 삭제(`assets/effects/glint.*`, `assets/light/glow_glint.png`): haze-inari 보류. 레시피는 `tools/make_fx2.py`에 보기 전용 시안으로 남아 있다(`--look glint`, `--look inari-smear`).
- 2026-11-24: 이펙트 v8 7차 — 입자 구성으로 다시 구움(`tools/make_fx2.py` pb_create·pring_create, code-drawn): `hit-*`(7종), `haze-blast`, `ult-nova-*`(5종), `death-burst`, `quake-blast`, 두 겹 시트 `impact-rays(-big)`·`shock-ring-s/m/l`와 그 빛 시트. `aura-stun`(오버로드 기절)은 전기 아크(make_aura.py)에서 붉은 불길 반복 시트로 (make_fx2.py stun_create, 빛 시트 `assets/light/glow_aura-stun.png` 추가).
- 2026-11-24: `assets/effects/flare.png`·`flare-s.png`와 빛 시트를 별 섬광 v2(진한 원반 + 주변광)로 다시 구움: `tools/make_fx2.py` flare_create(code-drawn). 구성은 사용자가 준 INARI 화면을 참고(그림은 쓰지 않음).
- 2026-11-24: 별 섬광 v4(`flare`, `flare-s`)와 충격 고리 v3(`shock-ring-s/m/l`)를 빛 층의 반투명 원·띠로 다시 구움, 타격 불꽃 `hit-*`와 `impact-rays(-big)`는 덩이를 빼고 불티 위주로 다시 구움: `tools/make_fx2.py`(code-drawn). 구성은 사용자가 준 INARI 화면을 참고(그림은 쓰지 않음).
- 2026-11-24: `hit-*`, `haze-blast`, `ult-nova-*`, `death-burst`, `quake-blast`, `impact-rays(-big)`, `shock-ring-s/m/l`, `flare`, `flare-s`와 그 빛 시트를 입자 개편 전 그림으로 되돌림 (같은 날 위의 7차·별 섬광 v2·v4 줄을 대신한다). `aura-stun`만 새 그림(붉은 불길)을 쓴다.
- 2026-11-25: 이벤트 방·장치 소품 `hud_map_event.png`(미니맵 표시), `device_crate.png`·`device_crate_broken.png`(슬럼 상자), `device_vent.png`·`device_vent_hot.png`(공장 증기 분출구), `device_laser.png`(탑 감시 레이저의 머리): `tools/make_event_props.py`(code-drawn, numpy + Pillow, 이미지 모델 없음). (헤이즈 샘 `event_spring_*`도 처음에는 이 도구의 코드 그림이었으나 같은 날 PixelLab 그림으로 바꿨다. 아래 줄.)
- 2026-11-25: 떠돌이 죄수 `assets/sprites/unified/npc_drifter_idle_1~2.png`와 헤이즈 샘 `assets/ui/event_spring_1~4.png`·`event_spring_dry.png`: **PixelLab**(유료 구독 Tier 1, MCP. `create_image_pro_flash` 디자인 + `animate_image_pixminimax` 숨쉬기·물결 + `edit_image_pro_flash` 마른 샘)으로 새로 생성, 화풍 기준은 우리 그림인 간수 `assets/sprites/pixellab/guard_v6/raw/base.png`. 원본·프롬프트·seed는 `assets/sprites/pixellab/drifter_v6/`·`spring_v6/`의 GENERATION_LOG.md, 적용은 `tools/apply_pixellab_event.py`(색 고정, 최근접 2배). 타인의 그림을 입력으로 쓰지 않았다. 이전 임시 그림(보관인 색 바꾸기, 코드 그림)과 Codex T51·T52 결과는 게임에 쓰지 않는다. 이용 조건은 PixelLab 약관(https://pixellab.ai/termsofservice), 맨 끝 표의 PixelLab 칸과 같다.
- 2026-11-25: `assets/effects/steam-jet.png·json`, `assets/light/glow_steam-jet.png`(공장 증기 분출): `tools/make_fx2.py` _steam_setup·_steam_draw(code-drawn, haze-fx 절차로 모아 보기 세 번).
- 2026-11-25: `assets/sprites/unified/boss_gatekeeper_*.png`(구역 1 중간 보스 문지기, 7동작 22장 + 정지 그림)과 `skin_gatekeeper.json`: 우리 간수 그림(`v6_guard_*`, PixelLab)을 `tools/make_gatekeeper.py`로 원본 도트 3배(화면 기준 1.5배)로 굽고 색을 바꾼 것(푸른 강철 -> 검은 무쇠·황동 테두리, 주황 빛 -> 붉은 빛). 새 출처 없음. 관문 경기장 방 `data/rooms/gate_arena.txt`는 `tools/build_rooms.py`.
- 2026-11-25 (Claude 프로젝트 스레드 4): `assets/effects/steam-jet.png·json`, `assets/light/glow_steam-jet.png`을 다시 구움(공장 증기 분출, 가늘다는 지적). `tools/make_fx2.py` steam_create(code-drawn): 김 덩이(FLAME) 기둥, 시드가 다른 세 줄(variant_seeds)을 분출구가 차례로 쓴다. haze-fx 절차로 모아 보기 세 번 + 겹쳐 띄운 시간표 + Xvfb 게임 화면 캡처로 확인.
- 2026-11-25: 화면 밖 적 표시 화살표 `assets/ui/hud_offscreen_l·r·u·d.png`와 `_dim` 4장(깜빡임용): `tools/make_offscreen_marker.py`(code-drawn, numpy + Pillow, 논리 16x16을 정수 2배, 90도 단위로 돌려 네 방향. 이미지 모델 없음).
- 2026-11-25: 황금방 형태 진열대 아이콘 `assets/ui/icon_f_pipe·pistol·gauntlet·chain.png`: `tools/make_form_icons.py`(code-drawn, numpy + Pillow). 우리 무기 아이콘(`icon_w_<무기>.png`)을 논리 24x24로 되돌려 왼쪽 위에 금색 네 갈래 별을 얹고 정수 2배. 새 출처 없음.

## 이미지 생성 도구·모델과 이용 조건 (최종 제출용 정리, 2026-11-25)
게임과 발표에 쓴 AI 이미지의 도구·모델·이용 조건을 한곳에 모았다. 위 날짜별 기록에서 옮겨 적은 것이고, **확인하지 못한 칸은 `(빈칸: 확인 필요)`로 둔다**. 추측으로 채우지 않는다. 사용자가 계정 화면·공식 약관에서 확인한 뒤 빈칸을 채우고, 그 날짜와 확인한 곳을 맨 오른쪽 칸에 적는다.

| 도구 | 게임·발표에서 쓰는 곳 | 이미지 모델명 | 모델명 근거 | 생성물 이용 조건 (공개·교육·상업 사용, 생성물 권리) | 확인한 날짜·곳 |
|---|---|---|---|---|---|
| Codex(OpenAI) 내장 image_gen, Codex CLI 0.144.4 + agent-sprite-forge(MIT) | 적·보스·NPC 원화와 동작, 원경·전경, 화면 일러스트(타이틀·사망·탈출·크레딧·구역·보스 카드), 초상화, 장식·소품, 변이 카드 UI (T01~T49) | (빈칸: 확인 필요) | 도구가 모델명을 돌려주지 않았다(각 `provenance.json`에 "모델명 미제공"). 대화 모델 설정 `gpt-6.1-sol`은 이미지 모델이 아니다 | (빈칸: 확인 필요) | (빈칸) |
| PixelLab(pixellab.ai), MCP 도구 `create_image_pixflux`·`animate_image_pixminimax`·`animate_with_skeleton_v3`·`edit_image_pro_flash` | 주인공 N-09(v6)의 모든 동작 `assets/sprites/unified/hero6_*` | 도구 이름만 안다(위 네 개). 그 뒤의 모델명은 (빈칸: 확인 필요) | `assets/sprites/pixellab/hero_v6_test/GENERATION_LOG.md` | (빈칸: 확인 필요). **체험판(trial) 계정으로 만들었다**: 체험판 생성물의 사용 범위를 따로 확인해야 한다 | (빈칸) |
| Gemini, Antigravity 내장 image-generator | 주인공 v6 디자인 기준 그림(G01 A안, PixelLab에 넣은 기준). G04 주인공 초상화·G05 UI 시안은 아직 게임에 넣지 않았다 | `gemini-3.1-flash-image` (G04·G05). G01은 (빈칸: 확인 필요) | G04·G05 보고서의 429 오류 메시지에 모델명이 나왔다(`docs/gemini/reports/G04.md`, `G05.md`). G01 보고서는 "모델명 미제공" | (빈칸: 확인 필요) | (빈칸) |
| Gemini (2026-10-31 콘셉트) | 1차 발표 콘셉트 그림(`assets/concept/source/`). 지금 게임에는 쓰지 않는다 | (빈칸: 확인 필요) | 기록 없음 | (빈칸: 확인 필요) | (빈칸) |
| OpenAI 내장 이미지 생성 (2026-10-31 발표용·시안) | 1차 발표 그림, 옛 스프라이트 시안. 지금 게임에는 쓰지 않는다 | (빈칸: 확인 필요) | 도구가 모델명을 돌려주지 않았다 | (빈칸: 확인 필요) | (빈칸) |

- AI를 쓰지 않은 그림(타일·이펙트·HUD·아이콘 일부·장치 소품)은 모두 `tools/make_*.py`로 코드로 그렸다(code-drawn). 소리·글꼴의 출처와 라이선스는 위 표(Kenney CC0, OpenGameArt CC0·CC-BY 3.0, Galmuri OFL)에 있다.
- 엔딩 크레딧(`src/credits_mode.py`)의 'AI 도구'에 PixelLab과 Gemini 줄을 더했다(2026-11-25). 빈칸이 채워지면 크레딧의 '이미지 모델명은 도구가 제공하지 않았다' 줄도 함께 고친다.
- 이 정리는 Claude(프로젝트 스레드)가 기록만 옮긴 것이다. 약관은 읽지 않았다.
- 2026-11-25: `assets/presentation_examples/demo3_*.jpg` 10장(3차 발표 자료용 게임 화면): 실제 게임 창을 찍은 것(1280x720, 자체 캡처). `docs/presentation_3rd.pptx`는 `tools/make_presentation_3rd.py`(python-pptx)가 만든다.
- 2026-11-25: `assets/backgrounds/far_cell.png`·`far_foundry.png`·`far_haze.png`(1920x1080), `mid_cell.png`·`mid_foundry.png`·`mid_haze.png`(2880x1080)을 Codex T49 그림(`assets/sprites/forge/backdrops_v6/`, 내장 image_gen, 960x540·1440x540 픽셀 그림, 2026-11-23 줄 참고)으로 교체. `tools/apply_backdrops_v6.py`가 정수 2배로만 키운다. `far_gold`·`far_shop`·`far_boss`와 그 `mid_*`는 같은 판을 테마 색으로 다시 입힌 것(gold <- cell, shop <- foundry, boss <- haze). 예전 원경(Codex backgrounds_v1을 색 입힌 것)과 코드로 그린 중경은 쓰지 않는다(`tools/make_world.py --backdrops-v1`로 다시 만들 수 있다).
- 2026-11-25: `assets/ui/device_crack.png`(슬럼 부서지는 발판의 금 간 표시, 60x12): `tools/make_event_props.py`(code-drawn).

2026-11-25 [Gemini] G05(2차) `assets/sprites/gemini/ui_concepts_v1/ui_C2_hud.png`, `ui_C_cards.png` 2장(1920×1080, `NEAREST` 전용 2× 격자 PNG). Antigravity 내장 image-generator(`gemini-3.1-flash-image`)로 C안 결정형+A안 크기 HUD와 등급별(전설 금색·희귀 청록 선택·보통 흰 선) 증강 카드 시안을 생성하고, UI·카드 바깥 게임 세계 픽셀은 원본 캡처(`01_battle_hud.png`, `03_augment_cards.png`) 그대로 보존. 검토 대기(게임 미적용). docs/gemini/reports/G05.md 6절.

2026-11-25 [Gemini] G02 `assets/sprites/gemini/boss_designs_v1/` 보스 3종 새 디자인 5장(`crasher_side.png`, `ark_side.png`, `heart_core.png`, `heart_hand.png`, `bosses_sheet.png`). Antigravity 내장 image-generator(`gemini-3.1-flash-image`)로 4장 생성 후 PNG 변환, `bosses_sheet.png`는 Pillow로 게임 상대 크기 실루엣 비교 및 보스별 8색 색표 합성. 검토 대기(게임 미적용). docs/gemini/reports/G02.md.

2026-11-25 [Codex] T50 `assets/sprites/forge/gatekeeper_v1/` 구역 1 중간 보스 문지기 마스터 1장과 동작 17장. 프로젝트의 간수·크래셔와 슬럼 원경·타일을 참조한 Codex 내장 image_gen(모델명 미제공), generate2dsprite 및 Agent Sprite Forge Hibit 0.5.0(MIT) 마감. 마스터 165px, 동작 360×284·공용 42색·이진 알파·1배. 출처와 프롬프트 `assets/sprites/forge/gatekeeper_v1/provenance.json`. 검토 대기.

2026-11-25 [Gemini] G06 `assets/sprites/gemini/ui_parts_v1/` UI 부품 시트 4장(`c_frames.png`, `c_bars.png`, `c_icons.png`, `c_cards.png`). Antigravity 내장 image-generator(`gemini-3.1-flash-image`) 생성 모티프(및 `c_cards` 429 소진으로 G05 `ui_C_cards.png` 모서리 결정)를 Pillow/numpy로 G06 13색 팔레트·8×8px 블록·9칸 이음매 정합 마감(금색은 전설 카드에만). 검토 대기(게임 미적용). docs/gemini/reports/G06.md.
- 2026-11-25: Codex T50(내장 image_gen, Hibit 마감) 문지기 동작 17장을 그대로 복사해 게임에 적용: `assets/sprites/unified/boss_gatekeeper_(idle·walk·heavy·bash·call·hurt·death)_*.png`, `skin_gatekeeper.json` (`tools/apply_gatekeeper_t50.py`). 간수 그림을 키워 구운 임시 그림(`tools/make_gatekeeper.py`)을 대신한다.

2026-11-25 [Codex] T51 `assets/sprites/forge/drifter_v1/` 이벤트 방 떠돌이 죄수 마스터 1장, 대기 2장, 거래 2장. 프로젝트 자체 은신처 NPC와 임시 죄수를 참고한 Codex 내장 image_gen(모델명 미제공) 신규 생성, generate2dsprite와 Agent Sprite Forge Hibit 0.5.0(MIT) 마감. 마스터 117px, 동작 128×132·공용 41색·이진 알파·1배. 출처와 프롬프트 `assets/sprites/forge/drifter_v1/provenance.json`. 검토 대기.
- 2026-11-25: 문지기 `assets/sprites/unified/boss_gatekeeper_(idle·walk·heavy·bash·call·hurt·death)_*.png`·`skin_gatekeeper.json`을 PixelLab(Tier 1 구독, MCP) 그림으로 교체. 디자인 `create_image_pro_flash`(128x128, 화풍 기준 = guard_v6 base), 동작 `animate_image_pixminimax`·`animate_with_skeleton_v3`, 적용 `tools/apply_pixellab_char.py gatekeeper`. 기록 `assets/sprites/pixellab/gatekeeper_v6/GENERATION_LOG.md`. 같은 날 위의 Codex T50 적용 줄을 대신한다(T50 그림은 게임에서 뺐고 `assets/sprites/forge/gatekeeper_v1/frames/`에 참고용으로 남긴다).

2026-11-25 [Codex] T52 `assets/sprites/forge/spring_v1/` 헤이즈 샘 물결 2컷·마른 샘 1컷. 이벤트 방 소품 검토용. 프로젝트의 임시 샘·슬럼·공장 타일을 참조한 Codex 내장 image_gen(모델명 미제공) 신규 생성, generate2dsprite 및 Agent Sprite Forge Hibit 0.5.0(MIT), Pillow 13.0.0 마감. 128×112, 공용 35색, 이진 알파. 출처 `assets/sprites/forge/spring_v1/provenance.json`.
- 2026-11-25: UI 부품 `assets/ui/uc_*.png` 95장(판·틀·띠, 게이지·체력·보스 막대, 막대 속 무늬, 아이콘, 증강 카드 테두리): Gemini G06 시트(`assets/sprites/gemini/ui_parts_v1/c_frames.png`·`c_bars.png`·`c_icons.png`·`c_cards.png`, Antigravity 내장 image-generator `gemini-3.1-flash-image` 생성 + Gemini의 Pillow 정합 마감, 위 [Gemini] G06 줄)를 `tools/apply_ui_parts.py`가 1/8 최근접으로 줄이고 마젠타를 투명으로 바꿔 2배로 구운 것. 게이지 몸통·체력 틀·이름표 띠·메뉴 띠·보스 막대 끝·얇은 틀·꺼진 키캡·막대 속 무늬(10색 x 5높이)는 시트의 줄 구성과 색을 따라 같은 도구가 다시 짠 것(code-drawn 가공). 타인의 그림을 입력으로 쓰지 않았다. 이용 조건은 맨 끝 표의 Gemini 칸과 같다.
- 2026-11-26: UI 3차 '교도소 철판' 부품 `assets/ui/up_*.png` 96장(uc_*와 이름·크기가 같은 95장 + 저주 카드 틀 `up_card_curse`): `tools/make_ui_plate.py`가 점을 직접 찍어 그린 것(numpy, code-drawn, 자체 제작). 시안 셋(clean·worn·heavy) 가운데 하나로 굽는다. `config.UI_SKIN`으로 예전 uc_*와 바꿔 낀다.
- 2026-11-26: 증강 갈래 아이콘 `assets/ui/up_mut_*.png` 19장(갈래 18 + 저주): PixelLab `create_image_pro_flash`(구독, 32x32, 회색 4색 팔레트)로 기호만 그리고(원본 `assets/sprites/pixellab/ui_plate_v1/raw/`, 기록 `GENERATION_LOG.md`) `tools/make_ui_plate.py`가 갈래 색 3단으로 바꿔 코드로 그린 철 원판에 얹은 것. 타인의 그림을 입력으로 쓰지 않았다.
- 2026-11-26: 타이틀 배경 `assets/backgrounds/title_plate.png`(게임 속 `far_cell`·`mid_cell`·`tiles/tile_set_cell` 벽 칸을 `tools/make_title_plate.py`가 겹치고 2px 점묘 안개를 얹은 것, 새 그림 없음)과 로고 `assets/ui/up_logo_title.png`(같은 도구가 점을 찍어 그린 스텐실 글자 철판, 한글은 Galmuri14(OFL) 2배, code-drawn).
- 2026-11-26: PixelLab 철판 UI `assets/ui/upx_*.png` 19장 + `upx_logo_title.png`: PixelLab `create_ui_asset`(구독, 512x512 부품 판·448x600 카드 판, 팔레트 고정, 화풍 기준 = 우리 문지기 그림 조각)으로 만든 원본(`assets/sprites/pixellab/ui_plate_v1/kit/`, 기록 `GENERATION_LOG.md`)을 `tools/apply_ui_plate.py`가 잘라 9칸 규칙으로 구운 것. 타인의 그림을 입력으로 쓰지 않았다.
- 2026-11-26: UI 컨셉 시안 그림 `assets/sprites/pixellab/ui_concepts_v2/`(안개 미니멀·감시 단말·수감 기록의 로고·장식·부품): PixelLab `create_image_pro_flash`·`edit_image_pro_flash`·`create_ui_asset`(구독). 로고는 우리가 만든 'HAZE' 글자 모양을 기준 그림으로 넣어 질감만 입혔다. 기록 `GENERATION_LOG.md`. 타이틀(B)·증강 선택(A) 그림은 2026-11-27부터 게임에 쓴다(아래 줄).
- 2026-11-27: UI 'mist' 스킨 `assets/ui/um_*.png` 17장: 증강 카드 테두리 8장(`um_card_<등급>[_hot]`)은 PixelLab `create_image_pro_flash`(구독, 128x176 seed 22, 원본 `assets/sprites/pixellab/ui_mist_v1/raw/`)를 반으로 줄이고 등급 색으로 바꿔 끼운 것, 장식선·안개·로고·커서·표시등·꺾쇠 9장은 `ui_concepts_v2`의 PixelLab 시안 그림을 `tools/make_ui_mist.py`가 옮긴 것. 타이틀 글자 뒤 어둠 `assets/light/title_shade.png`는 같은 도구가 코드로 구웠다(직접 제작). 기록 `assets/sprites/pixellab/ui_mist_v1/GENERATION_LOG.md`.
- 2026-11-27: 타이틀 번개 — 번갯줄기 `assets/ui/um_bolt_1~3.png`은 PixelLab `create_image_pro_flash`(구독, 64x160 seed 31~33, 원본 `assets/sprites/pixellab/ui_mist_v1/raw/bolt_s3*.png`). 발판 없는 배경 `assets/backgrounds/title_mist.png`, 대비 판 `title_flash_1~3.png`, 잔광 판 `title_glow.png`은 `tools/make_ui_mist.py`가 게임 속 배경(`far_cell`·`mid_cell`)에서 코드로 구웠다(직접 제작, 줄기는 PixelLab 그림을 하늘 자리에만 찍음). 등 판 `um_lamps`는 지웠다.
- 2026-11-27 (L1 번갯줄기): 줄기 판 `assets/backgrounds/title_bolt_1~3.png`(1920x1080, 줄기 밖 알파 0)와 대비 판 `title_flash_1~3.png` 다시 굽기, 머리글 어둠을 뺀 `assets/light/title_shade_flash.png` — 모두 `tools/make_ui_mist.py`가 코드로 구웠다(직접 제작). 줄기 모양은 위 PixelLab 줄기 그대로, 색만 바꿨다(새 생성 없음).
- 2026-11-27 (H1 HUD): mist 스킨 HUD 부품 `assets/ui/um_hud_frame_<색>.png` 9장(9칸 테두리 한 줄), `um_fill_<색>_<높이>.png` 45장(막대 속), `um_dash_on/off`·`um_combo_on/off/fin`·`um_dot_off` 6장 — 모두 `tools/make_ui_mist.py --hud`가 코드로 구웠다(직접 제작, 단색과 2px 선). PixelLab 생성 없음.
- 2026-11-27 (M1 메뉴 화면): 글자 뒤 어둠 조각 시트 `assets/light/menu_shade_soft.png`·`menu_shade_wide.png`(빛 층 예외: 부드러운 알파, 한 색), 인광색 테두리 `assets/ui/um_hud_frame_ph.png`·`um_hud_frame_ph_dim.png`, 음량 막대 속 `um_fill_phos_<8|12|16|20|24>.png` 5장 — 모두 `tools/make_ui_mist.py --menu`가 코드로 구웠다(직접 제작). PixelLab 생성 없음.
- 2026-11-27 (H2 HUD 손질 셋): 위험·페이드 맥박이 켜진 프레임의 게이지 테두리 `assets/ui/um_hud_frame_crit.png`·`um_hud_frame_fade.png`(한 줄)·`um_hud_frame_crit_thick.png`·`um_hud_frame_fade_thick.png`(선 2도트 = 화면 4px) 4장 — `tools/make_ui_mist.py --hud`가 코드로 구웠다(직접 제작, 한 색 테두리. 색은 `ui.ZONE_COLOR`의 위험 (250,165,80)·페이드 (240,96,104)). 게임은 굵은 것만 쓰고 한 줄짜리는 같은 색 기준 부품으로 둔다. PixelLab 생성 없음.
- 2026-11-27 (W1 무기·E 패널 시안): `assets/ui/um_wp_a_*`(결정 소켓: 깎은 면 칸·마름모 소켓·헤이즈 결정·결정 조각), `um_wp_b_*`(감시 단말: 주사선 바탕·꺾쇠·둥근 계기·단계 호), `um_wp_c_*`(문장: 방패 칸·마름모 문장·가로선·단계 마름모) 48장 — 모두 `tools/make_ui_mist.py --wp`가 코드로 굽는다(외부 그림·PixelLab 없음, 직접 제작). 도트 1칸 = 화면 2px, 알파 0/255, 64색 이하.
- 2026-11-27 (W2 무기·E 패널 시안 D): `assets/ui/um_wp_d_*` 17장(칸 바탕·무기 칸 테두리 회백/무기 넷 색·E 칸 바탕/테두리/단계 색·동그란 키 배지·단계 배지) — `tools/make_ui_mist.py --wp`가 코드로 굽는다(외부 그림·PixelLab 없음, 직접 제작. 참고 그림은 구성 원리만 보고 저장소에 넣지 않았다). 도트 1칸 = 화면 2px, 알파 0/255, 64색 이하.
- 2026-11-27 (W3 무기·E 패널 확정 da): `assets/ui/um_wp_da_*` 7장(소켓 바탕·소켓 테두리 회백/단계 색 셋·'강화' 글자 꼬리표 바탕·쓸 수 있는 헤이즈 결정) — `tools/make_ui_mist.py --wp`가 코드로 굽는다(외부 그림·PixelLab 없음, 직접 제작). 도트 1칸 = 화면 2px, 알파 0/255, 64색 이하.
- 2026-11-27 (W4 무기·E 패널 한 줄 배치 row): `assets/ui/um_wp_row_*` 13장(든 칸·들지 않은 칸 바탕, 든 칸 테두리 무기 넷·들지 않은 칸 테두리, 소켓 88 바탕·테두리 회백/단계 색 셋, '강화' 꼬리표 바탕) — `tools/make_ui_mist.py --wp`가 코드로 굽는다(외부 그림·PixelLab 없음, 직접 제작). 도트 1칸 = 화면 2px, 알파 0/255, 64색 이하.
- 2026-11-27 (W5 콤보 칸): `assets/ui/um_wp_row_combo_on/off/fin.png` 3장(든 칸 안 무기 표시 5x5 도트) — `tools/make_ui_mist.py --wp`가 코드로 굽는다(직접 제작).
- 2026-11-27 (P1 무기·E 패널 그림 PixelLab 시험): `assets/ui/um_wpx_*` 14장(결정 다섯·소켓 넷·무기 칸 틀 다섯) — PixelLab `create_image_pro_flash`(유료 구독, 2026-11-27 생성 45회)로 뽑은 `assets/sprites/pixellab/ui_wp_v1/raw/`의 결정·소켓·칸 틀 세 장을 `tools/make_ui_mist.py --wp`(`px_parts`)가 정리(속 비우기, 색 바꿔 끼우기, 9칸 줄이기, 1배 -> 2배)했다. 기록 `assets/sprites/pixellab/ui_wp_v1/GENERATION_LOG.md`. `config.HUD_WEAPON_ART = 'px'`일 때만 쓴다(기본은 코드 그림).
- 2026-11-27 (W6 그림 확정 'mix'): 게임 기본 모습이 쓰는 PixelLab 부품은 `um_wpx_crystal_*`(결정 다섯, 원본 `ui_wp_v1/raw/crystal_s52.png`)와 `um_wpx_slot_*`(무기 칸 틀 다섯, 원본 `raw/slot_s64.png`). W6에서 같은 원본을 다시 정리했다(칸 틀 네 변 다시 칠하기, 결정 단계 색 밝기 지키기). 마름모 테두리·키 배지·단계 배지·꼬리표·콤보 칸은 코드 그림(`um_wp_*`). PixelLab 소켓 `um_wpx_socket_*`은 'px' 값에서만 쓴다.
- 2026-11-27 (S1 고르는 화면): 고른 줄 앞 삼각 커서 `assets/ui/um_pick_cursor.png`(밝은 회백)·`um_pick_cursor_off.png`(살 수 없는 줄, 흐린 회색) 2장 — `tools/make_ui_mist.py --pick`가 코드로 구웠다(직접 제작, 한 색 삼각형). PixelLab 생성 없음.
- 2026-11-27 (R1 나머지 손질): 대비 판 `assets/backgrounds/title_flash_1~3.png`·줄기 판 `title_bolt_1~3.png` 다시 굽기(긴 줄기 = PixelLab 줄기 조각 `um_bolt_1~3`을 잘라 위아래로 이어 붙이고 좌우 반전만, 새 생성 없음. 대비 판에 로고 둘레 실루엣), `assets/light/title_shade_flash.png` 다시 굽기(머리글·로고·메뉴 상자를 뺀 어둠) — `tools/make_ui_mist.py --storm`(직접 제작). 증강 카드 진행 칸 `assets/ui/um_step_off.png`·`um_step_on.png`(가는 테두리 + 어두운 속) — `tools/make_ui_mist.py --step`(직접 제작). PixelLab 생성 없음.
- 2026-11-27 (R2 나머지 손질 2): 기본 그림 'mix'의 E 마름모 테두리 `assets/ui/um_wp_row_socket_mix_<well|line|e1|e2|e3>.png` 5장(세로로 긴 마름모, 가운데가 도트 한가운데) — `tools/make_ui_mist.py --socket`(직접 제작, 한 색 선). 타이틀 번개 판 3 `assets/backgrounds/title_bolt_3.png`·`title_flash_3.png` 다시 굽기(줄기 아래 끝 자리만 옮김, 같은 PixelLab 조각, 새 생성 없음) — `tools/make_ui_mist.py --storm`. PixelLab 생성 없음.
- 2026-11-25: 은신처 NPC 셋 `assets/sprites/unified/npc_mechanic_idle_1~2.png`·`npc_keeper_idle_1~2.png`·`npc_archivist_idle_1~2.png`: **PixelLab**(유료 구독 Tier 1, MCP. `create_image_pro_flash` 디자인 + `animate_image_pixminimax` 숨쉬기)으로 새로 생성, 화풍 기준은 우리 그림인 간수 `assets/sprites/pixellab/guard_v6/raw/base.png`. 디자인은 예전 그림(Codex T22)과 대화 초상화의 설정을 글로 옮긴 것이고 그 그림을 입력으로 넣지는 않았다. 원본·프롬프트·seed는 `assets/sprites/pixellab/mechanic_v6/`·`keeper_v6/`·`archivist_v6/`의 GENERATION_LOG.md, 적용은 `tools/apply_pixellab_event.py`. 예전 T22 NPC 그림은 게임에서 빠졌다(원본은 `assets/sprites/forge/hideout_v1/npc_v1/`). 이용 조건은 PixelLab 약관, 맨 끝 표의 PixelLab 칸과 같다.
- 2026-11-23 (11/27 R2에서 빠진 기록을 채움): 일반 적 6종·보스 크래셔 v6 — 슬럼 폐인 `v6_slum_*`, 투척병 `v6_thrower_*`, 간수 `v6_guard_*`, 사냥개 `v6_hound_*`, 결정 기사 `v6_knight_*`, 드론 `v6_drone_*`, 크래셔 `v6_crasher_*`와 각 `skin_<이름>.json` (`assets/sprites/unified/`): **PixelLab**(MCP, 2026-11-23 당시 Tier 1). 디자인: 간수는 주인공 기준 그림(base96)을 화풍 기준으로 `create_image_pro_flash` seed 3 -> `edit_image_pro_flash` seed 5(guard_1b_3, 20색), 크래셔는 `create_image_pixflux` seed 11(색표 고정) -> `edit_image_pixen` seed 17(crasher_1b_2, 20색) -> `rotate_image`로 옆모습 -> 손만 인페인트(Pro Flash seed 17), 나머지 다섯은 간수 base를 화풍 기준(`style_image`, "Art style, detail level and pixel scale only … Do not copy the character.")으로 `create_image_pro_flash` 96x96 seed 3·11 두 안 중 하나(slum_1·thrower_1·hound_1·drone_2·knight_2). 동작: `estimate_skeleton` + `animate_with_skeleton_v3`(사람형), `animate_image_pixminimax`(사냥개·드론, 기사 일부). 적용 `tools/apply_pixellab_char.py`(색 고정, 효과 지우기, 최근접 2배). 커밋 `10fa774`(간수)·`93dbc3a`(크래셔)·`bd95bf7`(나머지 다섯). 원본·고른 프레임·평가는 `assets/sprites/pixellab/<이름>_v6/GENERATION_LOG.md`, 디자인 시안은 `designs_v6/GENERATION_LOG.md`·`hero_v6_test/GENERATION_LOG.md`(6·7차). 타인의 그림을 입력으로 쓰지 않았다. 예전 Codex 그림(T02·T03·T10·T37~T42)은 파일만 남고 게임은 새 그림으로 바꿔 그린다. 이용 조건은 PixelLab 약관, 맨 끝 표의 PixelLab 칸과 같다.
- 2026-11-25: 일반 적 5종 `assets/sprites/unified/v6_shaman_*`·`v6_rat_*`·`v6_eye_*`·`v6_wraith_*`·`v6_cart_*`와 `skin_(shaman|rat|eye|wraith|cart).json`: **PixelLab**(유료 구독 Tier 1, MCP. `create_image_pro_flash` 디자인 1장씩 + `animate_image_pixminimax` 동작)으로 새로 생성, 화풍 기준은 우리 그림인 간수·사냥개 base(`assets/sprites/pixellab/guard_v6`, `hound_v6`)의 조각. 디자인은 예전 그림(Codex T37·T38·T40·T41·T42)의 설정을 글로 옮긴 것이고 그 그림을 입력으로 넣지는 않았다. PixelLab이 피격·사망에 그려 넣은 충격 별·불티는 `tools/apply_pixellab_char.py`가 지운다(code 가공). 원본·프롬프트·고른 번호는 `assets/sprites/pixellab/(shaman|rat|eye|wraith|cart)_v6/GENERATION_LOG.md`. 예전 `enemy_(shaman|rat|eye|wraith|cart)_*` 그림은 파일은 남아 있지만 게임이 새 그림으로 바꿔 그린다. 이용 조건은 PixelLab 약관, 맨 끝 표의 PixelLab 칸과 같다.
- 2026-11-25: 최종 보스 아크 `assets/sprites/unified/v6_ark_*`·`skin_ark.json`: **PixelLab**(유료 구독 Tier 1, MCP. `create_image_pro_flash` 디자인 + `animate_image_pixminimax`·`animate_with_skeleton_v3` 동작)으로 새로 생성. 디자인은 우리 원화 Gemini G02 `ark_side.png`의 설정을 글로 옮긴 것(그림을 입력으로 넣지 않음), 화풍 기준은 간수 base 조각. 탄환·베는 호 같은 효과는 `tools/apply_pixellab_char.py`가 지운다. 원본·프롬프트·고른 번호는 `assets/sprites/pixellab/ark_v6/GENERATION_LOG.md`. 예전 `boss_ark_*`(Codex T20) 파일은 남아 있지만 게임이 새 그림으로 바꿔 그린다. 이용 조건은 PixelLab 약관, 맨 끝 표의 PixelLab 칸과 같다.
- 2026-11-25: 헤이즈 심장 본체·손 `assets/sprites/unified/v6_heart_core*`·`v6_heart_hand_*`·`skin_heart.json`: **PixelLab**(유료 구독 Tier 1, MCP. `create_image_pro_flash` 디자인 + `animate_image_pixminimax` 동작)으로 새로 생성. 디자인은 우리 원화 Gemini G02(`heart_core.png`, `heart_hand.png`)와 옛 그림(Codex T45·T46)의 설정을 글로 옮긴 것(그림을 입력으로 넣지 않음). 본체는 왼쪽 절반만 만들어 `tools/apply_pixellab_heart.py`가 좌우로 뒤집어 붙이고, 방 안쪽 채우기·맞는 순간의 흰 결정·기절한 손의 꺼진 불빛은 같은 도구의 가공(code)이다. 원본·프롬프트·고른 번호는 `assets/sprites/pixellab/heart_core_v6/`·`heart_hand_v6/`의 GENERATION_LOG.md. 예전 `heart_core*`·`heart_hand_*` 파일은 남아 있지만 게임이 새 그림으로 바꿔 그린다. 이용 조건은 PixelLab 약관, 맨 끝 표의 PixelLab 칸과 같다.
- 2026-11-25: 주인공 궁극기 시전 자세 `assets/sprites/unified/hero6_ult_1~2.png`: PixelLab(`animate_image_pixminimax`, 첫 장 = 우리 그림 `hero_v6_test/raw/base_chain.png`)으로 생성. `hero6_punch_1~4.png`는 이미 있던 PixelLab 건틀릿 그림을 다시 쓴 것(새 출처 없음). 기록은 `assets/sprites/pixellab/hero_v6_test/GENERATION_LOG.md` 끝. 이로써 게임이 그리는 캐릭터 그림에 Codex T05·T23(옛 주인공 맨손·궁극기) 그림이 남지 않는다.
- 2026-11-25: 대화 초상화 `assets/portraits/(mechanic|keeper|archivist)_1~2.png`와 `n09_2.png`: **PixelLab**(유료 구독 Tier 1, MCP. `create_image_pro_flash` + `edit_image_pro_flash`)으로 새로 생성. 화풍 기준은 우리 그림인 주인공 초상화 `n09_1.png`(Gemini G04 원화를 줄인 것, 그대로 유지). 표정 2는 `tools/apply_pixellab_portraits.py`가 기본 표정 그림에 편집본의 얼굴 영역만 붙인 것(code 가공). 원본·프롬프트는 `assets/sprites/pixellab/portraits_v6/GENERATION_LOG.md`. Codex T32 초상화는 게임에서 빠졌다(원본은 `assets/sprites/forge/portraits_v1/`). 이용 조건은 PixelLab 약관, 맨 끝 표의 PixelLab 칸과 같다.

2026-11-25 [Gemini] G04(완료) `assets/sprites/gemini/portraits_v1/` 대화 초상화 추가 5장(`mechanic_portrait.png`, `keeper_portrait.png`, `archivist_portrait.png`, `hero_portrait_angry.png`, `hero_portrait_hurt.png`, 각 1024×1024, 기존 `hero_portrait.png` 포함 총 6장). Antigravity 내장 image-generator(`gemini-3.1-flash-image`)로 생성 후 PNG 변환. 검토 대기(게임 미적용). docs/gemini/reports/G04.md.
- 2026-11-26: 이펙트 시트 추가 `assets/effects/`(orb-haze, beam-flame(+base), beam-haze(+base), wave-absorb, wave-overcharge, pollution, crystal-fall, bolt-pillar, steam-jet-haze, dots)와 빛 시트 `assets/light/glow_<이름>.png`: **code-drawn** (`tools/make_fx2.py` + `tools/fxkit.py`, numpy, 이미지 모델 없음, 전부 자체 제작). 실행 중 사각형으로 그리던 적 탄환·광선·파동·오염 장판·낙뢰·결정 조각·예고 점을 대신한다. 광선(beam-*)과 장판(pollution)은 이어 붙이는 타일, dots는 색을 게임이 입히는 둥근 점 네 크기.
- 2026-11-26: 이펙트 시트 추가 `assets/effects/`(bullet, bullet-big, bullet-s, muzzle, muzzle-big)와 빛 시트 `assets/light/glow_<이름>.png`: **code-drawn** (`tools/make_fx2.py` + `tools/fxkit.py`, numpy, 이미지 모델 없음, 전부 자체 제작). 쌍권총 탄환(보통·강화 큰 한 발·파편)과 총구 섬광, 32방향(11.25도 간격)을 미리 구운 것.
- 2026-11-29: 이펙트 시트 `assets/effects/bullet-ki.png·json`와 빛 시트 `assets/light/glow_bullet-ki.png`: **code-drawn** (`tools/make_fx2.py`의 `_ki_draw` + `tools/fxkit.py`, 이미지 모델 없음). 쌍권총 궁극기 '일제 사격'의 에너지 기 탄, 32방향 x 4장 반복 (W-C).
- 2026-11-29: 이펙트 시트 `assets/effects/(bullet-ki-xl|ki-lance|ki-seed|ki-gather).png·json`와 빛 시트 `assets/light/glow_(bullet-ki-xl|ki-lance|ki-seed|ki-gather).png`: **code-drawn** (`tools/make_fx2.py`의 `_ki_draw`·새 `_lance_draw`·`_orb_draw`·`gather_create` + `tools/fxkit.py`, 이미지 모델 없음). 쌍권총 궁극기 '기탄 포격'의 굵은 기 탄·기탄포·씨앗·모으기 (X3).
- 2026-11-29: 이펙트 시트 `assets/effects/ki-beam.png·json`과 빛 시트 `assets/light/glow_ki-beam.png`: **code-drawn** (`tools/make_fx2.py`의 `build_beam`·`_beam_tile` + `tools/fxkit.py`, numpy, 이미지 모델 없음). 쌍권총 궁극기 기탄포의 일자 빛줄기 마디(64방향 x 11장, H5).
- 2026-11-29: 이펙트 시트 `assets/effects/(plunge-pipe|plunge-pistol|plunge-gauntlet|exec-uppercut|seed-pop).png·json`와 빛 시트 `assets/light/glow_<같은 이름>.png` (Y3, 무기마다 다른 찍기·대시 3타): `tools/make_fx_y3.py`(make_fx2.py의 굽는 틀 + `tools/fxkit.py` 입자, code-drawn, 이미지 모델 없음). 철파이프 균열·돌 조각·먼지, 건틀릿 충격파 기둥, 쌍권총 총구 섬광 고리·탄피, 건틀릿 어퍼컷 불기둥, 쌍권총 탄 자국 폭발(seed-pop은 기존 blast_create를 민트·작게).
- 2026-12-09: 이펙트 시트 `assets/effects/(k3-cut-mark|k3-cut-burst|k3-pipe-giant|k3-pipe-slam|k3-pillar|k3-fist|k3-fist-hit|k3-fist-arms|k3-giant-fist|k3-giant-impact|k3-ground-wave|k3-crack).png·json`와 빛 시트 `assets/light/glow_<같은 이름>.png` (K3, 철파이프·건틀릿 궁극기 개편): **code-drawn** (`tools/make_fx_k3.py`, make_fx2.py의 굽는 틀 + `tools/fxkit.py`, numpy, 이미지 모델 없음, 전부 자체 제작). 철파이프의 베인 자국·자국 폭발·거대한 헤이즈 파이프·내려찍기 충격·헤이즈 기둥, 건틀릿의 날아오는 주먹·주먹 꽂힘·주먹 잔상·거대한 주먹·닿는 순간·바닥 충격파, 공용 바닥 균열(k3-crack은 회색조, 색은 게임이 입힌다). 연출 문법은 `docs/reference/K3_ults.md`(X1·X4 조사)에서 옮겼고 그림은 가져오지 않았다.
- 2026-12-10: 이펙트 시트 `assets/effects/(k4-pipe-arc|k4-pipe-erupt|k4-slash|k4-cut-mark|k4-fist|k4-giant-fist|k4-punch).png·json`와 빛 시트 `assets/light/glow_<같은 이름>.png` (K4, 철파이프·건틀릿 궁극기 이펙트 다시와 건틀릿 평타): **code-drawn** (`tools/make_fx_k4.py` + `tools/fxkit.py`, numpy, 이미지 모델 없음, 전부 자체 제작). `k4-punch`는 두 겹 시트(회색 + 흰 심, 색은 게임이 입힌다). 비교용으로 PixelLab `vfx_workbench` heavy_slash 시트 하나를 만들어 보았으나(유료 구독) 게임에 쓰지 않았고 저장소에도 넣지 않았다. 촬영·비교판 도구 `tools/k4_shots.py`(자체 제작). K3의 k3-pipe-giant·k3-pipe-slam·k3-pillar·k3-fist·k3-fist-hit·k3-fist-arms·k3-giant-fist는 더 쓰지 않는다(파일은 남겨 둔다).
- 2026-12-10: 건틀릿 궁극기 거대한 주먹 그림 `assets/sprites/pixellab/k4_fist/base.png`(240x400, 1배 원본)와 후보·버린 그림 `k4_fist/raw/`(pal_0~3·sty_0~3 160x160, big_pro, big_pixflux_300·_180) (K4-fix): **PixelLab** `create_image_pro`·`create_image_pixflux`(유료 구독, MCP). 화풍 기준 간수 `guard_v6/raw/base.png`를 style 이미지로. 문장은 `docs/image_prompts.md` 'K4-fix'. 게임 시트 `assets/effects/k4-giant-fist.png·json`(+ 빛 `assets/light/glow_k4-giant-fist.png`)은 이 그림의 칸을 `tools/make_fx_k4.py` `giant_fist_art_create`가 옮겨(불길 흔들기·세로 스미어·색 줄 옮기기) 잔불·빛(fxkit, code-drawn)을 더해 굽는다. 같은 때 code-drawn으로 `k4-pipe-raise`(쳐든 파이프 예비 4각도)를 새로 굽고 `k4-fist`에 작은 크기 변형을 더했다.
- 2026-12-10: 원형의 검 (W1, 사용자 "최종보스 죽이면 해당 무기 들고 갈 수 있다"): 주인공 크기 검 `assets/sprites/unified/blades_blade_00~15_1.png`(16방향, 80px)·`blades_blade_stuck_1.png`·`skin_blades.json`, 아이콘 `assets/ui/icon_w_blades.png`(48x48), 무기 걸이 그림 `assets/ui/rack_blades.png` — **code-drawn** (`tools/make_blades_art.py`, numpy + Pillow, 이미지 모델 없음, 자체 제작. N-00 검 그림의 색과 생김새를 보고 32도트 글자 지도로 다시 그렸고, 방향은 N-00 검과 같은 rotsprite 방식, 최근접 2배). 이펙트 시트 `assets/effects/blades-(ghost|smear|launch|wake|shard|dock|pierce).png·json`와 빛 시트 `assets/light/glow_blades-*.png` — **code-drawn** (`tools/fx_w1_blades.py` + `tools/make_fx2.py --w1`, O4 N-00 검 이펙트 레시피를 주인공 크기로, 자체 제작). 무기 칸 `assets/ui/um_wp_row_slot_blades.png`·`um_wp_d_slot_blades.png`·`um_wpx_slot_blades.png` — `tools/make_ui_mist.py --wp`(자체 제작). 소리는 새로 만들지 않고 S5의 `origin_*`를 같이 쓴다. 촬영 도구 `tools/shoot_w1.py`(자체 제작).
- 2026-12-09: 움직이는 빛(L2) `assets/light/pool_0~4.png`(주인공 빛 웅덩이 다섯 단계), `flash_400.png`·`flash_550.png`·`flash_700.png`(기술 번쩍임) — `tools/make_dyn_light.py`(numpy, code-drawn, 이미지 모델 없음). 흰색에 부드러운 알파만(빛 층 반투명 예외), 게임이 색을 곱해 더한다. 자체 제작.
- 2026-11-29: 사슬 고리 시트 `assets/effects/chain_link.png·json` (F1 2-1, 그리기 호출 줄이기): `tools/make_chain_link.py`(code-drawn, 이미지 모델 없음). `weapon.draw_chain`이 고리마다 그리던 사각형 4~5개(테두리·쇠·구멍·윗변)와 같은 칸·같은 화면 색을 한 장으로 구웠다.
- 2026-11-29: 사슬 고리 시트에 큰 고리 둘(눕힌 20x14, 세운 12x18)을 더함 (H2, 채찍 평타의 '마디가 보이는 굵기'): 같은 `tools/make_chain_link.py`(code-drawn, 이미지 모델 없음), 같은 색·짜임, 2px 칸. 시트 22x12 -> 54x18, 예전 두 칸은 같은 자리.
- 2026-11-26: 보스 바닥 충격파 `assets/effects/shockwave.png·json`과 빛 시트 `assets/light/glow_shockwave.png`를 다시 구움: **code-drawn** (`tools/make_fx2.py` _shock_draw + `tools/fxkit.py`, numpy, 이미지 모델 없음, 전부 자체 제작). 예전 그림(`tools/make_fx.py` build_shockwave)은 git 기록에 있다.
- 2026-11-26: 실루엣 컷인의 큰 원반 `assets/effects/cutin-disc.png·json`과 빛 시트 `assets/light/glow_cutin-disc.png`(게임은 빛 시트를 쓰지 않는다): **code-drawn** (`tools/make_fx2.py` _cutin_paint·build_cutin_disc + `tools/fxkit.py`, numpy, 이미지 모델 없음, 전부 자체 제작). 회색조로 굽고 게임이 색을 곱한다. 연출 구성은 사용자가 준 Moonwell Games 영상(붉은 원반과 검은 실루엣)을 참고했고 그림은 가져오지 않았다. 컷인의 큰 글자는 기존 Galmuri14 글꼴을 8배로 불러 쓴다.
- 2026-11-26: 빛줄기 `assets/light/shaft_cone.png`·`shaft_straight.png`·`shaft_slant.png`: **code-drawn** (`tools/make_light.py` shaft, numpy, 이미지 모델 없음, 빛 층이라 반투명 예외). 구성은 사용자가 준 Coggly Town의 픽셀 조명 영상을 참고했고 그림은 가져오지 않았다.
- 2026-11-26: 크래셔 착지 등장의 바닥 그림자 `assets/effects/drop-shadow.png·json`(네 크기)과 빈 빛 시트 `assets/light/glow_drop-shadow.png`: **code-drawn** (`tools/make_fx2.py` build_drop_shadow + `tools/fxkit.py`, 이미지 모델 없음, 전부 자체 제작).
- 2026-11-29: 게이지 구슬 `assets/effects/gauge-orb.png·json`(반복)과 흡수 반짝임 `assets/effects/orb-pop.png·json`, 빛 시트 `assets/light/glow_gauge-orb.png`·`glow_orb-pop.png`: **code-drawn** (`tools/make_fx2.py` _gauge_orb_draw·_orb_pop_setup·_orb_pop_draw + `tools/fxkit.py`, numpy, 이미지 모델 없음, 전부 자체 제작, W-E).
- 2026-11-26: 보스 이름 카드 `assets/backgrounds/boss_card_(crasher|ark|gatekeeper|heart).png`(1920x400): 인물은 **PixelLab**(유료 구독 Tier 1, MCP `create_image_pro_flash`) 상반신 `assets/sprites/pixellab/boss_cards_v6/raw_gen/`(고른 것 crasher_2·ark_1·gatekeeper_1), 배경은 기존 `zone_<테마>.png`를 어둡게(code), 심장은 기존 v6 본체·손 그림. 굽기 `tools/apply_pixellab_boss_cards.py`, 기록 `boss_cards_v6/GENERATION_LOG.md`. 예전 카드(Codex T34·T47)는 `assets/concept/boss_cards_old/`로 옮김.
- 2026-11-26 (2차): 보스 카드 인물을 **PixelLab** 가슴 위 클로즈업으로 교체(`boss_cards_v6/raw_gen/crasher_c1·ark_c4·gatekeeper_c1.png`, 기준 그림은 1차 선택 시안, 기록은 같은 GENERATION_LOG.md).
- 2026-11-26: 주인공 대화 초상화 `assets/portraits/n09_1~2.png`: **PixelLab**(유료 구독 Tier 1, MCP. `create_image_pro_flash` + `edit_image_pro_flash`)으로 새로 생성. 기준으로 넣은 그림은 우리 그림인 예전 주인공 초상화(Gemini G04 원화를 줄인 것). 이제 게임의 대화 초상화 8장은 모두 PixelLab 생성물이다. 원본·프롬프트·고른 시안은 `assets/sprites/pixellab/portraits_v6/GENERATION_LOG.md`. 이용 조건은 PixelLab 약관, 맨 끝 표의 PixelLab 칸과 같다.
- 2026-11-27: 효과음 v3 `assets/sfx_v3/*.wav`(117종, 변주 포함 171개 파일, 44.1kHz 16비트 모노): **Kenney**(Kenney Vleugels, kenney.nl) Impact Sounds·Interface Sounds·Sci-fi Sounds·RPG Audio·Digital Audio, **CC0 1.0**(압축 안 License.txt: "You may use these assets in personal and commercial projects. Credit ... would be nice but is not mandatory."). 받은 날짜 2026-11-24(사용자가 kenney.nl에서 받은 압축 다섯, 11-27에 같은 압축에서 더 꺼냄). 쓴 원본 130개만 `assets/sfx_src/kenney/<묶음>/`(11-27에 51개 더함). 가공 `tools/make_sfx_v3.py`(레시피 표), 소리별 원본·수치 `assets/sfx_v3/MANIFEST.json`. 사이트 Free Game Dev Assets(tmhsdigital.github.io/Free-Game-Dev-Assets) 오디오 목록 41개 항목을 훑었고 그 가운데 Kenney 묶음만 썼다: BigSoundBank(CC0)는 robots.txt가 음원 폴더 `/UPLOAD/`를 모든 로봇에 막고, OpenGameArt(발소리 CC0·CC-BY)는 robots.txt가 Claude 에이전트를 막고, kenney.nl은 자동 요청에 403, itch.io 내려받기는 robots.txt가 막아 우회하지 않았다(사용자가 받아 줄 목록은 `docs/opus/TASKS.md` S2-2). 새 외부 출처는 없다(크레딧의 Kenney 줄 그대로).
- 2026-11-28: 효과음 S3 — 메뉴 소리 여섯(`ui_move`·`ui_title_move`·`ui_value`·`ui_select`·`ui_start`·`ui_back`): **Kenney UI Audio**(압축 안 이름 UI SFX Set, Kenney Vleugels, https://kenney.nl/assets/ui-audio), **CC0 1.0**(압축 안 License.txt), 사용자가 2026-11-27에 받은 `kenney_ui-audio.zip`, 쓴 원본 8개 `assets/sfx_src/kenney/ui-audio/`. 발소리 `step`(새 소리, 변주 여섯)과 착지 `land`(셋): **OpenGameArt "Footsteps"**(gboxmikefozzy, https://opengameart.org/content/footsteps-0), 원본 6개 `assets/sfx_src/opengameart_footsteps/`, 사용자가 2026-11-27에 브라우저로 받음. **라이선스는 Free Game Dev Assets 목록의 CC0 표기까지만 확인했다**(원래 페이지는 사이트가 자동 접근을 막아 읽지 못함, 파일 안 출처 표시 없음). 제출 전 사용자가 페이지의 라이선스를 확인한다. S2판 메뉴·착지 소리는 `assets/sfx_v3_s2/`에 그대로 남겼다(`config.SFX_SET = 'v3s2'`). 크레딧에 UI Audio와 발소리 출처 줄.
- 2026-11-29: 효과음 v4 `assets/sfx_v4/*.wav`(121종, 변주 포함 180개 파일, 44.1kHz 16비트 모노): `tools/make_sfx_v4.py`·`tools/sfx_v4/`로 **외부 음원 없이 코드로 합성**(사용자 요청 S4). 녹음·다운로드 파일을 읽지 않고(테스트 `tests/test_sfx_v4.py`가 생성기 코드를 검사), AI 소리 생성 도구도 쓰지 않았다. 기본 묶음 `config.SFX_SET = 'v4'`. Kenney·OpenGameArt 녹음으로 만든 예전 묶음(`assets/sfx`, `assets/sfx_v3`, `assets/sfx_v3_s2`)과 원본(`assets/sfx_src/`)은 효과음 듣기의 V 비교용으로 저장소와 실행 파일에 남는다(**기본 묶음에서는 쓰지 않음**). 크레딧의 소리 줄을 '코드로 직접 합성'으로 바꾸고 예전 묶음 출처는 작은 글로 남겼다.
- 2026-11-29: 효과음 v1 `assets/sfx_v1/*.wav`(S6, 사용자 "효과음 우리 처음 도입 했던 것들을 기본으로 적용 시켜줘 2주차 발표때 사용했던 효과음"): 2차 발표(11/18) 때의 효과음으로 되돌린 기본 묶음 `config.SFX_SET = 'v1'`. 새 외부 출처 없음, **모두 코드 합성**(11/17 `tools/make_sfx.py`, 11/24 01:01 Kenney 이전 `tools/make_sfx.py`, `tools/make_sfx_v4.py`). 11/18·Kenney 이전 파일은 22.05kHz 16비트 모노 그대로. 테스트 `tests/test_sfx_v1.py`가 출처와 바이트를 확인한다. v4·v3·예전 묶음은 V 비교용으로 남는다.

## 배경음악 v3 (2026-11-29, 자체 제작)
| 파일 | 만든 방법 | 비고 |
|---|---|---|
| `assets/music_v3/title.ogg`, `hideout.ogg`, `explore.ogg`, `factory.ogg`, `tower.ogg`, `combat.ogg`, `boss.ogg`, `ark.ogg` (87~128초, 곡당 1.5~2.3MB) | `tools/make_music_v3.py` + `tools/music_v3/` (numpy·scipy로 직접 작곡·합성, 외부 음원·샘플·사운드폰트·AI 생성 없음) | Ogg Vorbis 44.1kHz 스테레오, 빈틈 없는 반복. 곡 설계는 `docs/opus/TASKS.md` S5 절. 저작권 문제 없음 |
- 굽는 도구에만 필요한 패키지: soundfile 0.14(BSD-3-Clause, libsndfile 1.2.2 LGPL-2.1 포함, Vorbis 쓰기). 게임 실행에는 필요 없다(게임은 SDL_mixer로 ogg를 읽는다).
- 기본 묶음(v3)에서는 받은 곡 표기가 필요 없다. `config.MUSIC_SET = 'v2'`를 고르면 CC-BY 3.0 곡 셋(Alexandr Zhelanov, SouljahdeShiva, marcelofg55)의 표기가 필요하고, 크레딧(`credits_mode.MUSIC_CREDITS['v2']`)이 그것을 보여 준다. 영상 설명란도 같다.
- 2026-11-29: 효과음 v5 `assets/sfx_v5/*.wav`(W-F, 162종, 변주 포함 237개 파일, 44.1kHz 16비트 모노): `tools/make_sfx_v5.py`·`tools/sfx_v5/`로 **외부 음원 없이 코드로 합성**. 참고 게임 네 개의 소리 파일은 내려받거나 열지 않았고, 인터뷰·위키·리뷰 같은 글 자료에서 소리 짜임만 참고했다(출처 목록 `docs/sfx_reference.md` 5절). 테스트 `tests/test_sfx_v5.py`가 생성기 코드가 오디오를 읽지 않는지 검사한다. 기본 묶음은 v1 그대로.
- 2026-11-29: 효과음 v5에 K2 새 동작 소리 39종(변주 포함 49개 파일)을 더하고 6종(사슬 1·2·3타·점프 휘두르기, 사슬 궁극기 끌어당김, 건틀릿 궁극기 모으기)을 다시 설계했다(`tools/sfx_v5/k2.py`·`weapons.py`). W-F와 같이 **외부 음원·AI 생성 없이 코드로 합성**, v5 재료를 나눠 쓴다. 201종 286개 파일. 표는 `docs/opus/TASKS.md` 'K2'.
- 2026-11-29: 효과음 v5에 H4 사슬 지상 차징 소리 2종(`chain_spread` 양옆 펼침, `chain_reel_in` 끌어옴)을 더했다(`tools/sfx_v5/k2.py`). K2와 같이 **외부 음원·AI 생성 없이 코드로 합성**. 203종 288개 파일.
- 2026-11-29: H7-2 효과음 v5 `chain_spread`·`chain_reel_in`을 공중 사슬에 맞게 다시 설계했다(`tools/sfx_v5/k2.py`). K2와 같이 **외부 음원·AI 생성 없이 코드로 합성**. 종류·파일 수는 그대로(203종 288개).
- 2026-11-30: H8 효과음 v5에 게이지 구슬이 빨려 드는 '슈웅' `orb_swoop` 1종을 더했다(`tools/sfx_v5/creatures.py`). **외부 음원·AI 생성 없이 코드로 합성**. 204종 289개 파일.
- 2026-11-29: 주인공 무기별 몸 동작 `assets/sprites/unified/hero6_(pistol|gauntlet|chain)_(idle|jump|dash|hurt|death)_*.png`·`hero6_(gauntlet|chain)_run_*.png` (G3): **PixelLab**(유료 구독 Tier 1, MCP. `animate_image_pixminimax` 대기, `estimate_skeleton` + `animate_with_skeleton_v3` 나머지)으로 생성. 첫 장은 우리 그림인 무기 기준 그림(`hero_v6_test/raw/base_*.png`), 뼈대는 우리 철파이프 동작 그림에서 추정해 무기 든 팔만 옮긴 것. 색을 base96 24색으로 잠그고 머리 위 떠 있는 조각을 지우는 것은 `tools/apply_pixellab_hero.py`(code 가공). 원본·프롬프트·버린 것은 `assets/sprites/pixellab/hero_v6_test/GENERATION_LOG.md` 'G3' 절. 이용 조건은 PixelLab 약관, 맨 끝 표의 PixelLab 칸과 같다.
- 2026-11-29: G3 그림의 흠 세 곳 (G4): `hero6_pistol_hurt_1·2.png`는 **PixelLab** `animate_with_skeleton_v3`로 다시 생성(첫 장 우리 그림 `base_pistols.png`, 뼈대는 우리 철파이프 피격에서 두 팔만 옮김). `hero6_gauntlet_jump_2.png`·`hero6_pistol_jump_4.png`는 G3 원본의 떠 있는 조각·흩어진 목도리 조각을 PixelLab `pixelart_workbench`(무료 픽셀 편집, 구독 포함)로 지운 것. 기록 `assets/sprites/pixellab/hero_v6_test/GENERATION_LOG.md` 'G4'. 이용 조건은 위 G3 줄과 같다.
- 2026-11-29: 대시 표식 `assets/ui/mark_(diamond|chevron|ring)_(1|2|3)(_pop).png` 18장과 처형 예고 `assets/ui/mark_warn.png` (H1, X 표식을 바꿈): `tools/make_dash_marks.py`(code-drawn, numpy + Pillow, 논리 크기로 그려 정수 2배, 외곽선은 make_icons의 K. 이미지 모델 없음).
- 2026-11-30: 효과음 v6 `assets/sfx_v6/*.wav`(E2, 사용자 "ElevenLabs api 키 연결했는데 이걸로 효과음들 제작하고 적용해봐"): **ElevenLabs Sound Effects**(elevenlabs.io)로 만든 원본을 다듬은 기본 묶음 `config.SFX_SET = 'v6'`(없는 이름은 v5). 202종 285개 파일, 44.1kHz 16비트 모노. 출처별: 사용자가 웹에서 만든 원본 14종(+발소리 3개), API 원본 172종(+발소리 3개), 음 높이를 바꾼 것 15종(흡수 2~5·연속 처치 2~6·표식 2·박동 2·연쇄 3~5·`swing_enhanced`). 어떤 소리가 어느 원본인지는 `assets/sfx_v6/MANIFEST.json`의 `sources`. **이용 조건: 사용자는 무료 플랜으로 알고 있다(11/29). 무료 플랜 결과물은 비상업 이용만 되고, 공개(유튜브 영상·Git 저장소 포함)할 때 'elevenlabs.io'를 출처로 밝혀야 한다**(`docs/elevenlabs/PROMPTS.md` 2절, 도움말 본문 전체는 읽지 못함). 크레딧 화면 '소리' 절에 "효과음: ElevenLabs Sound Effects (elevenlabs.io) · 일부 코드 합성". 유튜브 설명란 문구는 `docs/PROGRESS.md` 다음 할 일 4. 원본 wav(48kHz 스테레오, API 44MB)는 크기 때문에 커밋하지 않는다(`.gitignore`). 실행 파일 빌드에 `assets/sfx_v5`·`assets/sfx_v6`를 넣는다(v5는 W-F부터 빠져 있었다).
- 2026-11-30: 효과음 v6 다시 만들기 E3(사용자 "권총은 합격, 파이프랑 건틀릿 기본공격은 합격 나머지는 불합격이다"): 합격 57종은 그대로, 111종(파일 152개)을 다시 만들었다. 원본은 **ElevenLabs Sound Effects**(elevenlabs.io, 모델 `eleven_text_to_sound_v3`) API로 만든 417개(`tools/elevenlabs_gen.py --e3`, 프롬프트 `docs/elevenlabs/prompts_e3.csv`, 원본 wav는 커밋 안 함, 설정·크레딧 `assets/sfx_src/elevenlabs_e3/LOG.md`), `tools/make_sfx_e3.py`가 고르고 겹쳐 구움(공용 몸통 층 8종 + numpy 합성 저음 붐·잔향, 음 높이·고역 다듬기). 같은 무료 플랜 조건(비상업, 'elevenlabs.io' 출처 표기). E2판은 비교용으로 `assets/sfx_v6_e2/`(105종 146개, 실행 파일에는 넣지 않음).
- 2026-11-30: 효과음 v6 보완 E4(사용자 "권총 기본 발사 소리 현재 너무 가벼운 느낌 ... 파이프는 기본공격이랑 궁극기 보완필요", 차징·게이지 흡수 추가): 26종 40개 파일(`tools/make_sfx_e4.NAMES`). **새 외부 소리 없음**(ElevenLabs 크레딧 0): 이미 받은 ElevenLabs 원본(사용자 원본·E2·E3 API, 같은 무료 플랜 조건: 비상업, 'elevenlabs.io' 출처 표기)과 E3판 파일 위에 numpy 코드 합성 층(크랙·몸통·붐·쇠막대 울림·굉음·잔향)을 겹쳤고, 차징 `charge_start`·`charge_full`과 게이지 흡수 `orb_absorb`·`orb_swoop`은 코드 합성만(우리 것). 만든 도구 `tools/make_sfx_e4.py`. E3판은 비교용으로 `assets/sfx_v6_e3/`(40개 1.9MB, 실행 파일에는 넣지 않음).
- 2026-12-10: 효과음 N-00 원형 `assets/sfx_v6/origin_*.wav`(S5, 사용자 "최종보스 스킬 효과음 제작하기"): 34종 56개 파일, 44.1kHz 16비트 모노. **모두 코드 합성**(`tools/make_sfx_s5.py`: 유리·칼날 모달 울림, 걸러낸 잡음 바람·휘파람, 사인 쿵, 공용 몸통·잔향은 `tools/sfx_v4`·`make_sfx_e4`의 함수). 외부 소리 없음, ElevenLabs 크레딧 0이라 새 원본 없음(쓴 크레딧 0). 이용 조건 없음(우리 것). 예전에 빌려 쓰던 v6 파일은 바이트 하나 바꾸지 않았다(`tests/s5_keep_sha256.json`).
- 2026-12-14: 효과음 N-00 싸움 다시 만들기 Z2(사용자 "최종 보스전 효과음이랑 배경음악 너무 빈약함"): S5·N1·N2의 코드 합성 소리를 이름 그대로 **lumina-sfx 녹음 재료 + E3 ElevenLabs 공용 층 + 합성 받침**으로 다시 굽고(`tools/make_sfx_z2.py`), 소리가 없던 사건에 `z2_*`를 더했다. ElevenLabs API는 12/14에 0.5초 요청 한 번으로 확인: `quota_exceeded`(남은 크레딧 0), 새 생성 없음. lumina-sfx 이용 조건: 소리는 Lumina Open Game Audio License 1.0(게임에 넣어 배포 가능, 표기 의무 없음, 소리 묶음으로 재배포 금지), 레시피 코드는 MIT, 녹음 원본은 CC0. PixelLab `create_sound_effect`는 쓰지 않았다(구독 2단계 필요). 예전 합성판은 `assets/sfx_v6_s5/`(효과음 듣기 V로 비교, 실행 파일에는 넣지 않는다). 주인공 원형의 검 `b1_*` 9종도 E3 주인공 층과 lumina 칼날 녹음으로 다시 구웠다(origin `z2_mix`). 큰 N-00 순간에는 작은 소리를 잠깐 줄이는 덕킹(`config.SFX_DUCK`·`SFX_DUCKED`)을 더했다.
- 2026-12-10: 원형의 검 증강 (W2): 진화 이펙트 시트 `assets/effects/blades-rain.png·json`(검 비), `blades-prison.png·json`(검 감옥)과 빛 시트 `assets/light/glow_blades-rain.png`·`glow_blades-prison.png` — **code-drawn** (`tools/fx_w2_blades.py` + `tools/make_fx2.py --w2`, haze-fx 절차, 자체 제작). 철판 스킨 갈래 아이콘 `assets/ui/up_mut_blades_stick.png`·`up_mut_blades_return.png`·`up_mut_blades_orbit.png` — PixelLab `create_image_pro_flash`(구독, 32x32, 회색 4색 팔레트, 화풍 기준 chain_link_s11) 기호 + `tools/make_ui_plate.py`의 코드 철 원판 (원본 `assets/sprites/pixellab/ui_plate_v1/raw/blades_*`, 기록 `GENERATION_LOG.md`). AI 생성물 (PixelLab) + 자체 제작. 촬영·점검 도구 `tools/frame_check.py`·`tools/shoot_w2.py`(자체 제작).
- 2026-12-11: N1-fix 새 시트 4종(`n1-qi-slam`, `n1-qi-scar`, `n1-orbit-glow`, `n1-arc`)과 다시 구운 시트(`n1-qi-wave`, `n1-burst-ring`, `n1-fan-warn`, `n1-mark`, `n1-prison-warn`, `n1-burst-warn`): **code-drawn**(`tools/fx_n1.py`, `tools/fx_n1_atk.py`, fxkit). 이용 조건 없음(우리 것).
- 2026-12-11: N1 보스 공격 예고(노랑)와 N-00 공격 연출 시트 `assets/effects/n1-*`(23종)·`assets/light/glow_n1-*`: **code-drawn**(`tools/fx_n1.py`, `tools/fx_n1_atk.py`, fxkit). 효과음 `assets/sfx_v6/n1_*.wav` 5종: **코드 합성**(`tools/make_sfx_n1.py`), 외부 소리 없음, ElevenLabs 쓰지 않음. 이용 조건 없음(우리 것).
- 2026-12-11: N2 원형의 검 세 번째 손질 시트 `assets/effects/n2-*`(22종)·`assets/light/glow_n2-*`: **code-drawn**(`tools/fx_n2.py`, fxkit). 눈 띠 `n2-cutin`은 우리 PixelLab 그림(origin_v6 얼굴 두 장)을 잘라 색 60개로 줄여 구웠다. 효과음 `assets/sfx_v6/n2_*.wav` 4종: **코드 합성**(`tools/make_sfx_n2.py`), 외부 소리 없음, ElevenLabs 쓰지 않음. 이용 조건 없음(우리 것).
- 2026-12-11: B1 원형의 검(주인공 무기) 이펙트 시트 `assets/effects/b1-*.png·json` 12종(slash·lance·pierce·fan·burst·storm·hit·stick·flow·ult-swell·ult-beam·ult-crack)과 빛 시트 `assets/light/glow_b1-*.png`: **code-drawn**(`tools/fx_b1_blades.py` + `tools/fxkit.py`, numpy, 이미지 모델 없음). 궁극기 대검 `assets/sprites/unified/b1_greatblade_1.png`(+`skin_b1.json`)는 우리 N-00 대검 그림(`origin_greatblade`)의 색만 바꿔(장미색 테두리·흰 가운데 줄) 같은 도구가 만든다. 이용 조건 없음(우리 것).
- 2026-12-11 B1-fix: 원형의 검 시트를 더하고 다시 구웠다. 모두 **code-drawn**이다(`tools/fx_b1_blades.py` + `tools/fxkit.py`).
  - 새 시트: `b1-ult-ray`(빛줄기, 기울기 3줄), `b1-ult-mark`(대검 자리 세로 빛), `b1-ult-great`(대검 빛기둥), `b1-shot`(공중 검 쏘기 줄기, 16방향).
  - 다시 그린 시트: `b1-burst`(1단계), `b1-storm`(가운데 흰 덩이 줄임), `b1-ult-crack`(바닥 윗면 좌우 금).
  - 대검 `b1_greatblade_1.png`를 120x534 → 204x908로 늘렸다. 1배 도트 그림을 최근접으로 1.7배 늘린 뒤 2배 했다. 테두리는 늘린 뒤 다시 칠했다.
  - 이용 조건 없음(우리 것).
- 2026-12-11: N2-fix: 눈 띠 그림 `assets/sprites/pixellab/origin_v6/raw_cutin/eyes_1x.png` — **PixelLab** `create_image_pro`(구독, 기준 = 우리 N-00 얼굴 그림, 화풍 = 우리 간수 그림)로 새로 생성, `assets/effects/n2-cutin.png`는 그것의 양옆을 찢어 60색으로 구운 것(`tools/fx_n2.py`). 눈 띠 채움 `n2-cutin-fx`, 닿은 자리에서 번지는 빛 `n2-flare`(+ 빛 시트): **code-drawn**(`tools/fx_n2.py`, fxkit). 화면 가장자리 붉은 기운 `n2-vignette`는 지웠다(주인공 신호와 헷갈려서). 이용 조건은 PixelLab 약관(맨 끝 표의 PixelLab 칸)과 우리 것.

## 최종 보스 N-00 곡 (2026-12-14 Z1)
사용자: "최종 보스전 효과음이랑 배경음악 너무 빈약함."
| 파일 | 만든 법 | 비고 |
|---|---|---|
| `assets/music_v3/origin_p1.ogg`, `origin_p2.ogg`, `origin_p3.ogg` (각 97.5초, 128 BPM 52마디, 길이가 표본까지 같다), `origin_end.ogg` (24.4초, 한 번만) | `tools/make_music_origin.py` + `tools/music_origin/` (`origin_song.py` 악보·믹스, `kit.py` 악기, `materials.py` 재료). 선율·화음·편성은 코드로 새로 썼다(다른 곡에서 따오지 않음). 합성 악기는 `tools/music_v3/instruments.py`를 함께 쓴다 | Ogg Vorbis 44.1kHz 스테레오, 빈틈 없는 반복(끝 곡 빼고) |
| 녹음 재료 13개 (`assets/sfx_src/lumina_music/*.wav`, 커밋하지 않음) | lumina-sfx 스킬(`~/.claude/skills/lumina-sfx`, 버전 1.5.0)의 `remix.mjs`로 wav를 굽는다. 없으면 `make_music_origin.py`가 node로 다시 굽는다 | 원 녹음은 모두 freesound.org **CC0**(작성자·주소는 `tools/music_origin/MATERIALS.md`). Lumina 라이선스: 게임에 넣어 배포·판매 가능, 표기 의무 없음, 렌더한 소리를 묶음으로 재배포 금지(그래서 재료 wav는 저장소에 넣지 않는다) |
- ElevenLabs: 12/14에 작은 요청 하나로 확인했더니 `quota_exceeded`(남은 크레딧 0)라 쓰지 않았다(쓴 크레딧 0). PixelLab `create_music`은 구독 단계가 맞지 않아 시도하지 않았다.
- 3-4 (같은 날): `ark.ogg`·`boss.ogg`도 v3 악보는 그대로 두고 같은 녹음 재료 층(철문 북·갑옷·유리·모루·사슬·거꾸로 폭음, 아크는 바람)을 덧입혀 다시 구웠다(`tools/music_origin/thicken.py`). 합성만 한 예전 판은 `python tools/make_music_v3.py --only ark boss`.
