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

---

# O2 (2026-12-09) 몸 가 + 검 가로 확정한 뒤의 동작 그림

사용자 결정: 몸은 가안이고, 페이즈가 오를수록 결정이 늘어 나안처럼 된다. 검은 가안이고, 높은 페이즈에서는 결정 덩어리도 공격에 쓴다. 칼날과 결정은 붉은색이다. 특정 페이즈에는 보스를 닮은 실험체 3~4명이 성별을 섞어 함께 싸운다.
잔액은 434.6에서 279.6이 되어 **155회**를 썼다(상한 220, 멈춤선 150).
원본은 `raw_o2/`, 정리 도구는 `tools/apply_pixellab_origin.py`, 비교판은 `tools/o2_origin_boards.py`(`shots/review/O2_*.png`, 커밋하지 않음)다.

## 들인 횟수 (대략)
| 항목 | 회 | 비고 |
|---|---|---|
| P1 기준 그림 | 약 16 | `create_image_pro_flash`. 화풍 기준은 O1 몸 가안(`style_p1_crop`). seed 5·17은 88 캔버스, 128 캔버스 다시 그림이 `p1_base128`. 떨어진 점과 바깥 칸을 정리한 사본 `p1_base128_rep`을 모든 동작의 첫 장으로 쓴다 |
| P2·P3 모습 | 약 24 | `edit_image_pro_flash` 4회(edit·edit2·text·ref, 128 캔버스라 장당 6회꼴). 쓴 것은 P2 `p2_base_edit2`, P3 `p3_base_text`. `p2_base_edit`은 결정이 너무 적어 P1과 구별되지 않았고, `p3_base_ref`는 날개가 캔버스를 넘었다 |
| P1 동작 12 + 다시 2 | 14 | `animate_image_pixminimax`(장 수 ≤8, 128 캔버스라 1회) |
| P2 동작 13 / P3 동작 12 | 25 | P3에는 phase가 없다(마지막 페이즈) |
| sweep 다시 그리기 | 3 | 세 페이즈 모두. 첫 sweep의 끝 자세가 point와 실루엣이 같았다 |
| 검 | 2 | `create_image_pixen` 48x32 seed 3·11. 쓴 것 seed 3 |
| 덩어리·기둥·운석·대검 | 7 | pixen 4회 + 기둥 부서짐 pixminimax 2회 + 덩어리 seed 3(버림) |
| 동료 실험체 | 45 | 96 캔버스 기준 그림 3장(15회)은 72~90칸이라 주인공보다 크고 C는 보스보다 커서 버렸다. 64 캔버스로 다시 4장(20회). 동작 4명 x 5개 = 20회 |
| 대화 초상화 | 12 | 기본 1장 + 표정만 바꾼 edit 1장. 화풍 기준은 `n09_1` |
| 보스 카드 흉상 | 6 | 208x200 |
| 잘못 보낸 edit | 0(추정) | description "placeholder"로 보낸 edit(`dd3500d5`)을 곧바로 취소했다. 잔액 변화로 보아 차감되지 않은 것 같다 |

## 페이즈 방식 (결정이 자라는 법)
1. P1 기준 그림(가안: 구속복 잔해 + 결정 팔 하나)을 만든다.
2. 같은 그림을 `edit_image_pro_flash`로 고쳐 P2(등 가시 다섯, 머리의 결정 관 셋, 가슴판이 두꺼워짐)와 P3(몸 대부분 결정, 한쪽 눈 덮임, 결정 칼날 날개 둘, 흰 웃옷은 허리 넝마만 남음)를 만든다. 자세, 크기, 위치는 그대로 둔다.
3. **동작은 페이즈마다 따로** pixminimax로 그린다. 첫 장이 그 페이즈의 기준 그림이므로 결정이 모든 동작에서 보인다. P1 동작에 결정을 덧칠하는 방식은 동작마다 어긋날 위험이 있어서 쓰지 않았다.
4. 세 페이즈의 바탕 그림 픽셀을 모아 44색 "원형 팔레트"를 만들고, 모든 장을 이 팔레트로 고정한다. 동료와 소품도 같은 팔레트를 쓴다.

## 보스 동작 프롬프트 (pixminimax, view side, seed 5)
- idle(4): "Hovering in place off the ground, breathing slowly: chest rises and falls, long hair and loose straps sway gently. Feet stay off the ground. No effects, no glow."
- move(8): "Gliding forward through the air without walking, body leaning forward, legs trailing behind, long hair and straps streaming back, then settling back upright. Stays off the ground. No effects, no glow."
- point: "Raises one arm straight forward at shoulder height and points two fingers at an enemy in front of him, commanding, and holds the pointing pose. Stays hovering. No effects, no projectiles, no glow."
- raise: "Lifts both arms high above his head, palms open to the sky, summoning, and holds the pose with arms up. ..."
- sweep(다시): "Swings one arm in a wide fast flat arc from far behind his back, all the way across in front of him, and follows through so the arm ends swung down low across his body toward the opposite hip, torso twisted and leaning forward, and holds that follow-through pose. Stays hovering. No effects, no slash trail, no glow."
- cross: "Crosses both forearms in front of his chest in a tight X, hunching forward slightly with knees drawn up, gathering power, and holds the crossed pose. ..."
- clench(P1은 다시 그림, P2·P3는 처음부터 이 문장): "Raises one hand up high beside his head with the fingers curled like claws, then drags it down hard and squeezes it into a tight fist held low in front of his belly, trembling with strain, and holds the fist. ..." (첫 문장 "Reaches one hand forward ... closes it into a tight fist"는 point와 실루엣이 같아서 버렸다)
- spread: "Throws both arms wide open to the sides and back, chest pushed forward, head tilted back, and holds the wide open pose. ..."
- hurt(4): "Recoils backward from a hit: head and shoulders snap back, body jolts, then he recovers to the hovering pose. No effects, no impact stars, no slash marks, no blood."
- phase(P1·P2): "Curls up in mid-air into a tight ball hugging himself with knees to chest, trembling, then bursts open with arms and legs flung wide and head thrown back. ... no explosion."
- kneel: "Exhausted, he drops down out of the air and lands kneeling on one knee on the ground, head hanging low, one hand pressed on the ground, shoulders heaving as he pants. ..."
- death: "He sinks down and stiffens as his whole body turns into dark crimson crystal, then the crystal statue cracks and shatters, collapsing into a heap of crystal shards on the ground. No glow, no explosion light."
- P3에는 문장마다 날개를 넣었다("the crystal wings flex slightly", "wings swept back", "wings rising higher", "wings folding forward around him", "wings drooping" 등).

## P2·P3 모습 edit 프롬프트 (seed 5)
- P2(edit2, 쓴 것): "Same character, same pose, same position and size. Make the crystal growth clearly bigger: five sharp deep jewel-crimson crystal spikes with bright pink-white cores grow out of his upper back and the back of the crystal shoulder, pointing up and back (the tallest reaching above his head); a jagged crystal crown of three small shards on the crystal side of his head; the crystal on his chest grows into thicker plates. Hair, straitjacket, trousers, other arm and feet stay exactly the same. Clean dark outline, no glow, no aura, no effects."
- P3(text, 쓴 것): "Same character, same pose, same position and same height. He is now mostly turned into crystal: both arms, both shins, his back and one side of his chest and face are encased in large smooth deep jewel-crimson crystal plates with bright pink-white glowing cores; one eye is covered by crystal. Two large crimson crystal wings made of long jagged crystal blades grow out of his shoulder blades and spread up and back behind him. ... Clean dark outline, no glow, no aura, no effects."

## 소품 (pixen, no_background, side)
- 검(blade0_s3, 48x32): "a single floating sword made entirely of deep jewel-crimson crystal, lying perfectly horizontal with the point to the right. Slender straight faceted blade ... small jagged crystal crossguard, short crystal grip ending in a small diamond pommel ... Total length about 42 pixels." 16방향은 직접 만든 회전으로 냈다: 22.5°·45°는 rotsprite(scale2x 세 번, 최근접 회전, 8칸마다 하나 고르기), 67.5°는 반대각 뒤집기, 나머지는 90° 회전. 외곽선은 벗겼다가 가장 어두운 팔레트 색으로 4방향 다시 두른다. 박힌 검(stuck)은 12번 방향(아래)의 62% 지점에서 자른 것이다.
- 덩어리(chunks_s5, 96x32): "three separate small throwable crystal shards in a row ... Hard angular gem fragments only, no round shapes, no stars". seed 3은 둥근 별 모양이 섞여 버렸다.
- 기둥(pillars_s3, 96x112): 낮고 넓은 기둥 하나와 높고 좁은 기둥 하나. 바닥 줄을 지우고 x=42에서 나눈다. 솟아오름은 같은 그림의 아래쪽 30·60·85%만 남긴 것이다. 부서짐은 pixminimax "The (tall) crystal pillar cracks all over, then shatters ... crumble into a small low pile of crystal rubble on the ground"에서 2·4·6·8번째 장을 쓴다.
- 운석(meteor_s5, 64x96): "one huge falling crystal, a tight cluster of long jagged ... spikes all pointing straight down".
- 대검(greatblade_s5, 64x272): "one gigantic greatsword made entirely of deep jewel-crimson crystal, standing perfectly vertical with the point straight down".

## 동료 실험체 (기준 그림 pro_flash 64x64 seed 7, 화풍 기준은 P1을 자른 `style_ally_a_crop`)
공통 앞뒤 문장: "Full-body side-view pixel art game sprite of ... pale grey skin ... red eyes, torn white straitjacket, ragged charcoal trousers, bare feet ... facing right. The figure fills the canvas height, feet at the bottom edge. Same dark outline, colours and shading as the reference. No background, no glow, no effects."
- A 남, 마른 청년: 오른 아래팔이 긴 결정 칼날. 웅크린 자세. 공격은 "Lunges forward with a big step and slashes the crystal blade arm upward in a wide arc ..."
- B 여, 단발: 어깨 뒤에 작은 결정 조각 둘이 떠 있다. 공격은 "Draws her hand back to her shoulder, then thrusts her open palm sharply forward at arm's length as if hurling something ..."
- C 남, 덩치 큼: 가슴과 두 아래팔이 결정 갑옷이고 앞 팔은 방패처럼 넓다. 공격은 "Crouches low behind his crystal shield forearm, then charges forward ... shoves the shield forearm hard forward ..."
- D 여, 키 크고 낮은 포니테일: 손에서 자란 결정 등불을 든다. 공격은 "Raises the crystal lantern high above her head with one arm fully stretched up ..."
- 동작마다 idle 4, move 8(달리기·걷기 한 주기), hurt 4, death 8("stiffens as ... body turns into dark crimson crystal, then ... shatters, collapsing into a small heap of crystal shards")로 맞췄다.
- 버린 장: 공격 중 하얀 별·먼지가 붙은 장, 피격 중 충격 별이 붙은 장은 고르지 않았다. 남은 하얀 점은 상자 안의 흰 칸만 지웠다(`ERASE_WHITE`).

## 대화 초상화·보스 카드 (pro_flash, 화풍 기준 n09_1, seed 7)
- origin_1(100x100): "Dialogue portrait, head and shoulders, three-quarter view facing left: a gaunt pale man with grey-white skin and long straight white hair ..., cold red eyes with a faint calm smile, a few small jagged deep jewel-crimson crystal growths ... on one cheekbone and the side of his neck, torn white straitjacket collar with a loose strap, one shoulder covered by crimson crystal. Same framing, pixel scale, outline and shading style as the reference portrait."
- origin_2(edit): "Same portrait ... Change only the facial expression: eyes opened wide with a cold intense stare, brows pulled down, mouth open in a thin cruel grin showing teeth."
- card_bust(208x200): "Close-up bust of this exact character for a boss title card: from the chest up, three-quarter view facing left, filling the canvas ..." 카드 배경은 기존 `zone_haze`를 어둡게 쓰고 붉은 빛을 더했다. 흉상 둘레에는 칼날 여섯 자루를 부채꼴로 놓았다(`card()`).

---

# O2-fix (2026-12-09) 지휘 검토가 찾은 흠 손질

잔액은 279.6에서 268.6이 되어 **11회**를 썼다(상한 25). 모두 `animate_image_pixminimax` 128 캔버스 8장 이하라 1회씩이고, view side, direction east를 함께 넣었다. 원본은 `raw_o2/`에 있다.

| 원본 폴더 | 첫 장 (끝 장) | 문장 요지 | 쓴 장 |
|---|---|---|---|
| p1_hurt2 / p2_hurt2 / p3_hurt2 (seed 5, 4장) | 각 페이즈 기준 그림 | "Jerks backward in mid-air: head and shoulders snap back, chest arches, long hair flies forward, arms fling loosely back, then he slowly straightens back ... Only his body moves. Nothing else is drawn: no stars, no sparks, no lines, no marks, no glow." ('hit'·'recoil'이라는 말을 빼자 몸에 붙은 별이 사라졌다. 떨어진 노란 선은 조각 지우기로 없어진다) | P1·P2 2·3번, P3 1·2번(3번은 머리 위 흰 반짝이가 커서 뺐다. 2번의 작은 반짝이 두 곳은 상자 안의 밝은 칸 지우기) |
| p1_phase8 (seed 5, 8장) | P1 변신 7번(웅크림) -> P2 기준 그림 | "Curled up in mid-air, he slowly uncurls and straightens his body while sharp crimson crystal spikes push out of his back and shoulder, his long white hair falling back down his back, ending hovering upright. Same long hair the whole time." | 4·5·6번 -> 변신 6·7·8장 |
| p2_phase8 (seed 5, 8장) | P2 변신 7번 -> P3 기준 그림 | 같은 문장에 "crimson crystal spreads over him and two large crystal wings unfold from his back" | 3·4·5번 -> 변신 6·7·8장 |
| p1_sweep3 (seed 5) | P1 기준 그림 | "Staying in side profile facing right the whole time, he draws his crystal arm far back ... swings it forward in one wide flat arc ..." | 버림: 가운데 장이 또 정면으로 돌았다 |
| p1_sweep4 (seed 5) | P1 기준 그림 (sweep3의 끝 장 고정) | "Seen strictly from the side, facing right: he leans forward and whips his crystal arm from low behind his hip up and forward in a fast flat arc in front of his chest, ending with the arm reaching forward and down. His chest, face and hips stay pointing right the whole time ..." | **1·2·5·6·8번 = 휘두르기 5장**(3·4번은 궤적이 그려져 뺐다) |
| p1_sweep5 (seed 11) | 같은 첫 장·끝 장 | "Side view, body always in right-facing profile: the crystal arm swings back, then cuts forward ..." | 버림: 팔을 뒤로 당기는 데만 7장을 쓰고 끝 장에 궤적 |
| p3_point2 (seed 5) | P3 기준 그림 | "Folds both crystal wings tightly down and back against his back, leans forward and thrusts one arm straight out far in front at shoulder height, pointing two fingers ..." | 1·2·3·4·6·8번 |
| p3_raise2 (seed 5) | P3 기준 그림 | "Raises both crystal wings straight up high above him, tall and vertical like two raised blades, while lifting both arms high above his head ..." | 1·2·3·4·6·8번 |
| p3_clench2 (seed 5) | P3 기준 그림 | "Wraps both crystal wings forward and down close around his body like a closing cage, hunches over, and squeezes one hand into a tight fist low in front of his belly ..." | 1·2·3·4·6·8번 |

## 픽셀만 고친 것 (생성 없음, `tools/apply_pixellab_origin.py`)
- `BOSS_CUT`: P2 휘두르기 2장(`p2_sweep2` 3번) 손끝에서 뻗은 붉은 궤적 선을 지웠다.
- `BOSS_ERASE`: P3 피격 2장 머리 옆과 날개 끝의 흰 반짝이를 지웠다.
- `ERASE_WHITE` 넓힘:
  - B 피격 손끝에 남던 별 끝
  - C 대기 2·3장 방패 옆 반짝이
  - C 공격 3·4장 발밑 먼지(발은 남김)
- `REPAINT`: C 피격 1장의 팔을 가로지른 흰 별 테두리. 지우면 팔에 구멍이 나서, 같은 열의 가장 가까운 몸 색으로 메웠다.

## N2-fix (2026-12-11) 궁극기 눈 띠용 눈 가까이 그림
- 도구: PixelLab `create_image_pro` (구독, 10 generations, 후보 1장), 396x112, 색 48개 이하, 배경 있음.
- 기준: 캐릭터 = `face_a.png`(N-00 얼굴, "the character's face, white hair, pale skin and crimson eyes"), 화풍 = 간수 `guard_v6/raw/base.png`(outline·detail·shading만, 색은 안 가져옴).
- 문장: "Extreme close-up of a pale white-haired young man's eyes, cinematic letterbox crop showing only the eye band of the face: both eyes wide open with glowing crimson irises and thin dark slit pupils, faint crimson light bleeding from the eyes, pale grey-white skin, strands of long messy white hair falling across the forehead and over the eyes, sharp narrow eyebrows, cold menacing stare looking straight at the viewer. Very dark near-black crimson background at the left and right edges. Pixel art, limited palette of greys, white and crimson, dark outlines."
- 결과: `raw_cutin/eyes_1x.png` (38색). 한 번에 썼다. 게임에는 `tools/fx_n2.py build_cutin`이 양옆 끝을 찢어 지우고 60색 안으로 줄여 `assets/effects/n2-cutin.png`로 굽고, 게임이 2배(점 2px)로 놓는다.
- 왜: 예전 눈 띠(N2)는 100px 얼굴 초상의 눈 둘레(눈이 2~3칸)를 4~5배로 키워 뭉개졌다.
