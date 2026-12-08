# 최종 보스 '실험체 N-00 원형' 시안 origin_v6 생성 기록 (2026-12-09, Claude Code, O1)

배경: 사용자(2026-12-09) "최종 보스 헤이즈 심장? 이거 없애고 좀 강력한 보스를 구상하자" -> 세 안 가운데 '실험체 N-00 원형'(주인공보다 먼저 만들어진 첫 실험체,
주인공과 같은 크기의 인간형, 1대1 결투형), 무기는 "떠다니는 결정 검"(몸 둘레에 결정 검 여섯 자루, 본체는 맨손으로 지휘), 색은
"N-00 원형의 무기랑 이펙트를 빨간색으로 가자 주인공의 각성 상태를 항상 유지하는 듯한 느낌을 주기 위해".
이번 작업은 생김새 시안까지다. 동작 그림·코드는 사용자가 고른 뒤 다음 작업.

PixelLab 잔액: 시작 492.6 -> 끝 434.6 (**58회 사용**, 상한 60). 모두 연결된 MCP 도구로만, 프롬프트에는 그림 설명만 넣었다.

## 화풍 기준
- 몸: 간수 `guard_v6/raw/base.png`를 64x64로 자른 `ref/guard_style_64.png` (아크 시안과 같은 방식). 다안 2차만 주인공 기준 그림
  `hero_v6_test/raw/still62_whitehair_try1.png`의 알파 영역 `ref/hero_style_crop.png`(65x62).
- 얼굴: 주인공 대화 초상화 `portraits_v6/raw_gen/n09_1.png`(100x100).
- style_options.color_palette = false (기준 그림의 청록·살색이 따라오지 않게), outline·detail·shading true.
- 공통 usage(몸): "Art style, outline (thickness), shading, detail level and pixel scale only. Same world as this guard, same head size, but a different, (taller and) slimmer character. Do not copy the guard's armour, colours or weapon."
- 공통 usage(얼굴): "Portrait art style, head size, framing, shading, outline and pixel scale only. This is the hero's dialogue portrait from the same game; draw a different person in exactly this style. Do not copy his scarf, jacket or teal colour." (다안은 "This is the hero's own dialogue portrait; draw his older, paler counterpart ...")

## 몸 시안 (35회)
`create_image_pro_flash`, no_background. 1차 96x96 seed 3, 2차 88x88 seed 11 (5회씩).

| 파일 | 안 | 평가 |
|---|---|---|
| raw_gen/body_a_s3.png | 가 | 생각은 맞으나 머리 끝이 점점이 흩어지고(디더) 키 90도트(아크 84보다 큼) -> 버림 |
| raw_gen/body_b_s3.png | 나 | 정면을 보고 자잘한 결정 파편이 잡무늬 -> 버림 |
| raw_gen/body_c_s3.png | 다 | 외곽선 없이 흰 덩어리로 번짐 -> 버림 |
| **raw_gen/body_a_s11.png** | 가 | **시안 가**. 깔끔, 키 80, 30색 |
| **raw_gen/body_b_s11.png** | 나 | **시안 나**. 결정 가시 날개·결정 팔다리, 키 82, 72색(잡무늬 많음), 살갗이 분홍빛 |
| raw_gen/body_c_s11.png | 다 | 머리·목도리·팔이 한 덩어리의 흰색 -> 버림 |
| **raw_gen/body_c_hero_s11.png** | 다 | **시안 다**(주인공 그림을 화풍 기준으로). 뻗친 긴 머리, 흰 웃옷·검은 바지, 키 79, 45색 |

2차 설명(영문 그대로, 앞뒤 공통: "Side view profile, facing right, full body, clean game sprite. The First Subject, the oldest survivor of a crystal-drug experiment, hovering a little above the ground with toes pointing down." ... "Solid dark outline around the whole figure, large clean colour shapes, no dithering, no stray pixels. ... deep crimson crystal is the only saturated colour. About 72 pixels tall, fully inside the canvas."):
- 가: A lean young man with very pale grey-white skin, long white hair flowing back behind his shoulders in a few large clean locks, a calm empty face with a glowing crimson eye. He wears the torn remains of an off-white straitjacket with the sleeves ripped off; two broken dark leather restraint straps with small metal buckles hang loose from his chest and waist; ragged charcoal-grey prisoner trousers; bare feet. His near arm, from the shoulder to the fingertips, is deep jewel-crimson crystal with a bright pink-white glowing core, two sharp crystal shards jut from that shoulder. Both hands empty and open, arms relaxed at his sides.
- 나: A gaunt man half turned into crystal: pale grey skin on his face, neck and chest; both forearms, both shins and his back are encased in a few LARGE smooth deep jewel-crimson crystal plates with bright pink-white glowing cores; four tall crimson crystal spikes rise from his shoulder blades like the stumps of wings. Long white hair falling down his back. One eye covered by a small crimson crystal, the other eye glows crimson. A torn grey prisoner smock tied at the waist, ragged charcoal trousers. Human-shaped hands, empty and open, arms hanging at his sides. (no tiny shards)
- 다(주인공 기준): An older, taller, paler counterpart of the young man in the style image, as if he were a faded negative of him: same sharp face and lean build, but very pale grey-white skin, glowing crimson eyes, and white hair grown long, falling in a few large spiky locks down to his shoulder blades. Instead of the black jacket he wears a fitted off-white prisoner jacket with a high collar and two dark buckled straps across the chest, charcoal trousers, bare feet. A thin dark-grey scarf, much shorter than the style image's, with ends that end in a few small crimson crystal shards. Broken iron restraint cuffs on both wrists. Two small deep jewel-crimson crystals with pink-white cores grow from his near shoulder.

## 검 시안 (5회)
`create_image_pixen`(1회씩), side, single color black outline, no_background. pixen은 "손잡이 없음"을 잘 따르지 않았다.

| 파일 | 평가 |
|---|---|
| raw_gen/blade_1_s3.png (64x32, seed 3) | **검 가. 결정 직검**: 날밑·자루까지 모두 진홍 결정, 가운데 흰 심. 60x17도트(게임 120px)로 길다 |
| raw_gen/blade_2_s3.png (64x32, seed 3) | 날은 좋은 결정 파편인데 금빛 손잡이가 붙음 -> 손잡이를 잘라 **검 나. 손잡이 없는 결정 조각**(44x14) |
| raw_gen/blade_3_s3.png (64x32, seed 3) | 넓은 날 + 마름모 구멍, 금빛 손잡이 -> 버림 |
| raw_gen/blade_2_s5.png (48x32, seed 5) | **검 다. 가시 돋친 결정 검** (46x19, 자루까지 진홍) |
| raw_gen/blade_3_s5.png (48x32, seed 5) | 청록 덩어리 배경이 함께 그려짐 -> 버림 |

설명 요지: "a single floating sword made entirely of deep jewel-crimson crystal, lying horizontally with the point to the right ... A bright pink-white glowing core line ... darker crimson edges, dark outline. Simple clean silhouette, no background, no glow halo." 조각·가시 검은 "hiltless ... NO handle, NO crossguard, NO gold".

## 얼굴 시안 (18회)
`create_image_pro_flash`, 100x100(기준 초상화가 100x100이라 96 캔버스는 거절됨, 6회씩), seed 3, 3/4 시점 왼쪽을 봄(주인공 초상화의 맞은편).
- face_a: 가안(구속복 깃·끊어진 띠, 오른 어깨·위팔이 진홍 결정). 좋음
- face_b: 나안(한쪽 눈·관자놀이를 덮은 결정, 어깨의 결정 판, 등 뒤 결정 가시). 가장 보스 카드다움
- face_c: 다안(주인공과 같은 얼굴선·뻗친 머리, 흰 높은 깃 웃옷, 목·뺨의 작은 결정). 뺨·목의 진홍이 상처·피처럼 읽힐 수 있다

## 정리 (`python tools/o1_origin_boards.py`)
알파 0/255, 3칸 미만의 떨어진 점 지우기, 알파 영역으로 자르기 -> `body_<a|b|c>.png`, `blade_<1|2|3>.png`, `face_<a|b|c>.png`(1배).
검 나는 x<20(금빛 손잡이·날밑)을 잘라 내고 남은 금빛 칸을 외곽선 색으로. 색 고정(팔레트 맞추기)은 고른 뒤 다음 작업에서 한다.
견줘 보는 판은 같은 스크립트가 `shots/review/O1_*.png`로 만든다(커밋하지 않음).

## 고른 것
아직 없음. 사용자가 몸 시안(가·나·다)과 검(가·나·다)을 고른다. Claude Code의 추천은 `docs/opus/TASKS.md` 'O1' 절.
