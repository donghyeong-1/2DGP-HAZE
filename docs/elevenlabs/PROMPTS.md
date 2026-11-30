# ElevenLabs Sound Effects 프롬프트 모음 (E1, 시험용)

2026-11-29 Claude Code가 작성. 사용자가 ElevenLabs 웹 화면(Sound Effects)에 직접 붙여 넣어 효과음을 만들어 볼 수 있게 정리했다.
이 문서는 **시험용**이다. 게임에 바로 넣지 않는다. 결과를 듣고 쓸지 말지는 사용자가 정한다. 같은 시간에 코드 합성 효과음 v4(S4)도 따로 만들고 있다.

- 소리 이름 **121개**(게임 파일은 변주 포함 180개)를 모두 모았다. 지금 코드가 부르지 않는 7개는 맨 끝 「만들지 않아도 되는 소리」에 적었고, 나머지는 **프롬프트 105개**로 묶었다(변주 `_v2`·`_v3`, 발소리 여섯, 흡수 다섯 단계, 연속 처치 여섯 단계는 프롬프트 하나).
- **2026-11-30 E2**: 이 표(와 그 뒤 생긴 소리의 [`prompts_e2.csv`](prompts_e2.csv))로 API에서 원본을 만들어 기본 효과음 v6에 넣었다(`tools/elevenlabs_gen.py`, `tools/make_sfx_v6.py`, 기록 `assets/sfx_src/elevenlabs_api/LOG.md`). 실측 크레딧은 1초에 10(이 문서의 추정 40보다 싸다).
- 같은 내용의 표: [`prompts.csv`](prompts.csv) (우선순위, 이름, 상황, 영어 프롬프트, 길이, 영향). 엑셀이나 구글 시트에서 열고 프롬프트 칸을 하나씩 복사하면 된다.
- 모은 곳: `assets/sfx_v3/MANIFEST.json`(소리 목록과 게임 길이), `assets/sfx_v3_s2/`, `assets/sfx/`, `src/config.py`의 `SFX_VARIANTS`·`SFX_FALLBACK`·`HIT_MATERIAL`·`ENEMY_WINDUP_SOUND`, 코드의 `play_sound(` 호출, `src/ambience.py`.

---

## 1. 먼저 해 볼 20개 (무료 크레딧 안에서)

자주 들리고 손맛을 정하는 소리부터 골랐다. 휘두르기 → 타격 → 맞기 → 움직임 → 총·건틀릿·사슬 → 처치 → 오버로드 → 메뉴 순서다.

### 우선순위 표 (이 순서로 만든다)

| # | 파일 이름 | 상황 | 길이 | 영향 | 클릭당 크레딧(추정) |
|---|---|---|---|---|---|
| 1 | `swing_1` | 철파이프 콤보 1타 | 0.5초 | 0.5 | 20 |
| 2 | `impact_pipe` | 철파이프가 적에게 맞는 소리(적 맞는 소리 위에 겹친다) | 0.5초 | 0.6 | 20 |
| 3 | `swing_3` | 철파이프 콤보 마무리 3타 | 0.5초 | 0.5 | 20 |
| 4 | `impact_pipe_heavy` | 콤보 마무리 3타가 맞는 소리 | 0.6초 | 0.6 | 24 |
| 5 | `hit_flesh` | 사람 적(슬럼 폭도·투척병·주술사)이 맞는 소리 | 0.5초 | 0.6 | 20 |
| 6 | `hit_armor` | 간수·문지기(갑옷)가 맞는 소리 | 0.5초 | 0.6 | 20 |
| 7 | `hit` | 주인공이 맞는 소리 | 0.5초 | 0.6 | 20 |
| 8 | `dash` | 대시(마우스 방향 순간 돌진, 무적) | 0.5초 | 0.6 | 20 |
| 9 | `jump` | 점프 | 0.5초 | 0.6 | 20 |
| 10 | `land` | 착지 | 0.5초 | 0.6 | 20 |
| 11 | `step` | 주인공 발소리 | 0.5초 | 0.6 | 20 |
| 12 | `shot` | 쌍권총 한 발(노멀) | 0.5초 | 0.6 | 20 |
| 13 | `impact_pistol` | 총알이 적에게 맞는 소리 | 0.5초 | 0.6 | 20 |
| 14 | `impact_gauntlet` | 건틀릿(쇠 장갑 주먹)이 맞는 소리 | 0.5초 | 0.6 | 20 |
| 15 | `chain_throw` | 사슬 던지기(노멀) | 0.5초 | 0.5 | 20 |
| 16 | `enemy_die` | 일반 적이 쓰러질 때 | 0.5초 | 0.6 | 20 |
| 17 | `overload` | 게이지 100% 오버로드 폭발 | 1.0초 | 0.6 | 40 |
| 18 | `ui_move` | 메뉴 커서 이동(가장 자주 쓰는 메뉴 소리) | 0.5초 | 0.7 | 20 |
| 19 | `ui_select` | 메뉴 선택(확인) | 0.5초 | 0.7 | 20 |
| 20 | `ui_back` | 메뉴 뒤로·닫기 | 0.5초 | 0.7 | 20 |

합계: 한 번씩 누르면 약 **424 크레딧**.

크레딧 계산(공식 값 기준, 2절): 길이를 직접 정하면 **1초에 40 크레딧**이다. 위 20개를 한 번씩 누르면 약 424, 마음에 안 들어 두 번씩 더 눌러도 약 1,300 크레딧이다. 무료 플랜은 한 달에 10,000 크레딧이다.
- **확인 못 한 점**: 한 번 누르면 결과가 4개 나온다. 이 4개 값을 한 번만 받는지, 4개 몫을 받는지는 공식 문서에 없다. 4개 몫이라면 위 값의 4배(20개 한 번씩 약 1,700, 세 번씩 약 5,100)다. 그래도 10,000 안에 든다. **첫 번째 소리를 만든 뒤 화면 오른쪽 위 남은 크레딧이 얼마나 줄었는지 꼭 확인**하고, 그 값으로 다음 계획을 세우면 된다.
- 길이를 **자동(Auto)으로 두면 한 번에 200 크레딧**이다. 1초 소리보다 5배 비싸니 길이는 꼭 직접 정한다.

---

## 2. ElevenLabs Sound Effects에서 확인한 것 (2026-11-29 공식 문서)

| 항목 | 내용 | 출처 |
|---|---|---|
| 길이 (Duration) | 직접 정하거나 자동. 최대 **30초**. 최소는 문서마다 다르다: 기능 소개는 0.1초, API 설명은 **0.5초**. 이 문서는 0.5초로 맞췄다 | [Sound effects 소개](https://elevenlabs.io/docs/capabilities/sound-effects), [API](https://elevenlabs.io/docs/api-reference/text-to-sound-effects/convert) |
| 자동 길이 | 프롬프트를 보고 알맞은 길이를 고른다 | 같은 곳 |
| 프롬프트 영향 (Prompt influence) | 기본 **30%**. API 범위는 0~1 (0.3 = 30%). 높일수록 프롬프트를 글자 그대로 따르고 결과가 덜 다양해진다 | [웹 사용법](https://elevenlabs.io/docs/product-guides/playground/sound-effects), [API](https://elevenlabs.io/docs/api-reference/text-to-sound-effects/convert) |
| 반복 (Looping) | 켜면 끝이 처음과 이어진다. **이 게임 효과음은 전부 끈다**(반복은 게임이 한다) | [웹 사용법](https://elevenlabs.io/docs/product-guides/playground/sound-effects) |
| 한 번에 나오는 수 | 한 번 누르면 **4개** | 같은 곳 |
| 프롬프트 길이 | 최대 **450자** (이 문서의 프롬프트는 모두 그보다 짧다) | 같은 곳 |
| 받기 형식 | **MP3 (44.1kHz)** 또는 **WAV (48kHz)**. **WAV로 받는다** | 같은 곳 |
| 크레딧 | 자동 길이는 한 번에 200, 길이를 정하면 1초에 40. 받을 때가 아니라 만들 때 든다 | [가격 FAQ](https://elevenlabs.io/pricing), [Sound effects 소개](https://elevenlabs.io/docs/capabilities/sound-effects) |
| 무료 플랜 | 한 달에 **10,000 크레딧**, Sound Effects 포함 | [가격](https://elevenlabs.io/pricing) |
| 모델 | `eleven_text_to_sound_v2`(지금 기본, 2027-03-01에 없어진다)와 `eleven_text_to_sound_v3`(SFX v3, 여러 조건이 든 프롬프트를 더 잘 따른다). 웹 화면에서 고를 수 있으면 **v3**를 고른다 | [Sound effects 소개](https://elevenlabs.io/docs/capabilities/sound-effects) |
| 무료 플랜 이용 조건 | 무료 플랜 결과물은 **상업적으로 쓸 수 없다**. 공개할 때는 **"elevenlabs.io"(또는 "11.ai")를 출처로 밝혀야 한다** | [도움말: 만든 것을 공개해도 되나요?](https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform) (검색 결과 요약으로 확인, 본문 전체는 못 읽음), [Sound effects 약관](https://elevenlabs.io/sound-effects-terms) |

공식 문서의 프롬프트 요령:
- 넓은 종류 대신 **동작·장소·분위기·연기(어떻게 나는지)**를 적는다. 예: "Footsteps on gravel approaching slowly".
- 용어: Impact(충격), Whoosh(휙), Ambience(공간 소리), One-shot(한 번 나는 소리), Loop, Stem(따로 떼어 낸 소리), Braam, Glitch, Drone.
- "4번 친다" 같은 **횟수 지시는 잘 안 지켜진다**. 복잡한 소리는 하나씩 만들어 편집기에서 합치라고 권한다.
- "high-quality, professionally recorded ... sound effects foley"처럼 품질을 적으면 도움이 된다는 예가 있다.

**확인하지 못한 것**
- 최소 길이가 0.1초인지 0.5초인지 (문서 두 곳이 다르다). 웹 화면에서 0.5보다 짧게 정해지면 그래도 된다. 다만 앞부분이 잘린 소리가 나올 수 있다.
- 한 번에 나오는 4개의 크레딧 계산 (1절).
- 웹 화면의 프롬프트 영향 범위(0~100%로 보인다는 것은 API에서 짐작한 것), 웹 화면에 모델 선택이 있는지.
- 영어만 되는지. 공식 언어 목록을 찾지 못했다. 모델이 영어 설명에 맞춰져 있다고 보고 프롬프트는 영어로 썼다.
- 무료 플랜 출처 표기의 정확한 문구와 예외 (도움말 페이지를 직접 열지 못했다. 사용자가 [이 페이지](https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform)를 한 번 읽어 보기를 권한다).

---

## 3. 이 게임에 맞춘 프롬프트 규칙

- **분위기**: 감옥·슬럼·공장·탑의 **거친 금속과 콘크리트**, 무겁고 둔한 타격. 8비트·레트로 전자음이 아니다. 헤이즈(푸른 안개 결정)의 힘이 섞인 소리에는 *glassy crystalline shimmer*(유리 결정 반짝임), *humming energy field*(웅웅거리는 에너지장)를 쓴다. 위험 구간·오버로드는 *electric crackle / zap*(전기 지직).
- **모든 프롬프트 끝**에 `Isolated one-shot, dry close-mic, no music, no voice.`를 붙였다. 배경음악·목소리·공간 울림이 섞이지 않게 한다(울림은 게임이 따로 넣지 않으므로 마른 소리가 낫다).
- 휘두르기는 끝에 `no impact`를 넣어 맞는 소리가 붙지 않게 했다. 타격은 `single hit`으로 한 번만 나게 했다.
- 실존 게임·상표·인물 이름은 넣지 않았다.
- **길이**: 게임 소리는 0.06~0.98초다. 그래서 대부분 **0.5초로 만들고 자른다**. 0.5초보다 긴 소리(강화·폭발·보스)만 길이를 늘렸다.
- **프롬프트 영향**: 짧고 정확해야 하는 타격·메뉴는 0.6~0.7로 높였다. 분위기 소리·휘두르기는 다양하게 나오도록 0.4~0.5로 두었다. 결과가 엉뚱하면 0.1씩 올리고, 4개가 다 똑같으면 0.1씩 내린다.
- **변주**: 이름 옆에 "변주 3개"라고 적힌 소리는 **같은 프롬프트로 만든 4개 중 서로 다른 것을 골라** `_v2`·`_v3`로 쓴다. 발소리 `step`은 6개가 필요하니 두 번 누른다.

---

## 4. 만든 파일을 두는 곳 (아직 게임에 넣지 않는다)

1. ElevenLabs에서 **WAV**로 받는다.
2. 저장소의 **`assets/sfx_src/elevenlabs/`** 폴더(없으면 만든다)에 이름을 이렇게 붙여 둔다: `<게임 파일 이름>__<번호>.wav`
   - 예: `swing_1__1.wav`, `swing_1__2.wav`, `impact_pipe__3.wav`, `step__1.wav` ... `step__8.wav`
   - 마음에 드는 것만 두어도 되고, 4개를 다 두어도 된다. 고르기는 Claude Code와 같이 해도 된다.
3. 쓴 프롬프트를 바꿨다면 같은 폴더의 `NOTES.txt`에 한 줄씩 적어 둔다(이름, 바꾼 프롬프트, 길이, 영향, 만든 날).
4. Claude Code에게 "elevenlabs 원본을 다듬어 넣어 줘"라고 말하면 Claude Code가 다음을 한다. 사용자가 할 일은 없다.
   - 48kHz 스테레오 → **44.1kHz 모노 16비트**(지금 게임 파일 형식)
   - 앞의 무음을 잘라 소리가 바로 시작하게 하기(지금 묶음은 앞 공백 약 0.5ms)
   - 각 소리의 게임 길이(위 표의 "게임에서 쓰는 길이")로 자르고 꼬리를 짧게 페이드
   - 크기 맞추기. 테스트(`tests/test_sfx.py`) 규칙: **0.05초보다 길고 1.0초보다 짧게**, 모노 16비트, 최대값 3000~32000(무음도 클리핑도 아니게)
   - 흡수 `absorb_2~5`, 연속 처치 `kill_streak_2~6`처럼 단계가 있는 소리는 한 원본의 음높이·길이를 바꿔 만든다
   - 예전 묶음으로 되돌릴 수 있게 새 묶음 폴더로 만든다 (지금 `SFX_SET`으로 v2·v3를 고르는 방식)

### 출처 표기 문구 초안 (넣는다고 정하면 지휘 쪽이 `docs/ASSETS.md`와 크레딧 화면에 적는다)

이 과목 과제는 비상업이라 무료 플랜으로 쓸 수 있다고 본다. 다만 유튜브 발표 영상과 Git 공개도 "공개"이므로 출처 표기는 꼭 한다. 나중에 판매·상업 배포를 하려면 유료 플랜에서 다시 만들어야 한다.

`docs/ASSETS.md` 한 줄 초안:
```text
| 효과음 (ElevenLabs) | assets/sfx_src/elevenlabs/ → assets/sfx_v?/ | ElevenLabs Sound Effects로 생성 (https://elevenlabs.io), 무료 플랜, 2026-11-?? 사용자가 웹에서 생성, Claude Code가 길이·크기만 다듬음 | 비상업 이용, 출처 표기 필요 (elevenlabs.io) | 프롬프트: docs/elevenlabs/PROMPTS.md |
```

게임 크레딧 화면 초안:
```text
효과음 일부: ElevenLabs Sound Effects (elevenlabs.io)
```

유튜브 영상 설명 초안:
```text
일부 효과음은 ElevenLabs(elevenlabs.io) Sound Effects로 만들었습니다 (무료 플랜, 비상업).
```

---

## 5. 소리별 프롬프트 (전체)

형식: 파일 이름 · 상황(한국어) · 설정 · 다듬을 점 · 붙여 넣을 영어 프롬프트. ⭐는 1절 우선순위 번호.

### ① 주인공 공격: 휘두르기

#### `swing_1` · 변주 3개 (`swing_1`, `swing_1_v2`, `swing_1_v3`) · ⭐ 우선 1
- 상황: 철파이프 콤보 1타. 주인공이 무거운 녹슨 쇠파이프를 옆으로 짧게 휘두른다. 공격 버튼마다(초당 2~3번) 들린다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.24초
- 다듬기: 앞 공백을 0으로, 0.24초에서 꼬리 페이드.

```text
Fast short whoosh of a heavy rusty iron pipe swung through the air, tight airy swish with a slight cloth rustle, quick attack, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing_2` · 변주 3개 (`swing_2`, `swing_2_v2`, `swing_2_v3`)
- 상황: 철파이프 콤보 2타. 1타와 반대 방향, 조금 더 길고 힘이 실린 휘두르기.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.27초
- 다듬기: 0.27초에서 페이드.

```text
Medium whoosh of a heavy iron pipe swung backhand, slightly longer and stronger swish than a light swing, cloth rustle, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing_3` · 변주 3개 (`swing_3`, `swing_3_v2`, `swing_3_v3`) · ⭐ 우선 3
- 상황: 철파이프 콤보 마무리 3타. 크게 내리치는 휘두르기, 낮은 바람 소리가 섞인다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.34초
- 다듬기: 0.34초에서 페이드.

```text
Big heavy downward whoosh of a thick iron pipe, deep low air rush with a powerful swish, finishing attack, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing` · 변주 3개 (`swing`, `swing_v2`, `swing_v3`)
- 상황: 기본 휘두르기(쌍권총 근접·건틀릿 등 공통, 노멀 구간). swing_1과 같은 결로 조금 가볍게.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.24초
- 다듬기: 0.24초에서 페이드.

```text
Quick light whoosh of a short melee swing through air, crisp swish, cloth rustle, video game attack, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing_air` · 변주 3개 (`swing_air`, `swing_air_v2`, `swing_air_v3`)
- 상황: 공중에서 휘두르기. 몸이 뜬 채로 가볍고 둥글게 도는 바람 소리.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.26초
- 다듬기: 0.26초에서 페이드.

```text
Airy spinning whoosh of a metal pipe swung while jumping in midair, light rising swish, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing_dash` · 변주 3개 (`swing_dash`, `swing_dash_v2`, `swing_dash_v3`)
- 상황: 대시하며 찌르듯 휘두르기. 짧고 날카롭게 앞으로 쏘는 바람 소리.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.22초
- 다듬기: 0.22초에서 페이드.

```text
Sharp fast forward whoosh, a lunging thrust of a metal pipe, short swish with a quick cloth snap, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing_plunge`
- 상황: 공중에서 아래로 내리찍기 직전. 위에서 아래로 떨어지며 커지는 바람 소리와 낮은 울림.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.34초
- 다듬기: 0.34초에서 페이드. 끝에 타격이 붙어 나오면 그 앞에서 자른다.

```text
Descending whoosh of a heavy iron pipe plunging downward from above, air rush growing louder with a low rumble, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing_fade` · 변주 3개 (`swing_fade`, `swing_fade_v2`, `swing_fade_v3`)
- 상황: 게이지 페이드 구간(1~19%)의 휘두르기. 힘이 빠져 흐릿하고 느린 바람 소리. 타이틀 메뉴 이동 소리(ui_title_move)의 예비로도 쓰인다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.4** · Loop 끔 · 게임에서 쓰는 길이 약 0.22초
- 다듬기: 0.22초에서 페이드. 너무 작으면 Claude Code가 크기를 맞춘다.

```text
Weak tired soft whoosh, a sluggish limp swing of a metal pipe, muffled and dull swish, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing_awake` · 변주 3개 (`swing_awake`, `swing_awake_v2`, `swing_awake_v3`)
- 상황: 각성 구간(50~89%) 휘두르기. 기본 휘두르기에 맑은 유리·결정 울림이 살짝 섞인다(헤이즈 = 푸른 안개 결정).
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.28초
- 다듬기: 0.28초에서 페이드.

```text
Fast whoosh of a metal pipe with a faint glassy crystalline shimmer trailing behind, energized swish, eerie mist sparkle, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing_critical` · 변주 3개 (`swing_critical`, `swing_critical_v2`, `swing_critical_v3`)
- 상황: 위험 구간(90~99%) 휘두르기. 거칠고 찢어지는 바람 소리에 지직거리는 전기.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.3초
- 다듬기: 0.30초에서 페이드.

```text
Aggressive tearing whoosh of a metal pipe with crackling electric static, harsh unstable energy swish, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `accent_awake`
- 상황: 각성 구간에서 휘두를 때 위에 겹치는 짧은 색 소리. 맑게 올라가는 결정 반짝임.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.28초
- 다듬기: 0.28초. 위에 겹치는 소리라 앞이 바로 시작해야 한다.

```text
Short bright rising glassy shimmer, a crystalline sparkle chime with a faint energy swell, magical mist accent. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `accent_critical`
- 상황: 위험 구간에서 휘두를 때 겹치는 소리. 짧은 전기 지직 + 거친 크런치.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.28초
- 다듬기: 0.28초.

```text
Short harsh electric zap with a gritty crunch, unstable crackling discharge, quick sharp accent. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing_enh1`
- 상황: E 무기 강화 1단계 휘두르기. 휘두르는 바람 + 낮게 웅웅거리는 에너지장.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.42초
- 다듬기: 0.42초.

```text
Powerful whoosh of a metal pipe wrapped in a humming energy field, deep resonant swish with a glowing hum tail, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing_enh2`
- 상황: 강화 2단계 휘두르기. 1단계보다 크고 길게.
- 설정: 길이 **0.6초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.5초
- 다듬기: 0.50초.

```text
Heavier, longer whoosh of a metal pipe charged with a strong humming force field, rising energy surge and swish, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `swing_enh3`
- 상황: 강화 3단계 휘두르기. 가장 무겁고 저음이 깔린다.
- 설정: 길이 **0.7초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.58초
- 다듬기: 0.58초.

```text
Massive heavy whoosh of a metal pipe overcharged with a roaring force field, deep sub bass swell and powerful swish, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

### ② 주인공 공격: 타격·총·사슬

#### `impact_pipe` · 변주 3개 (`impact_pipe`, `impact_pipe_v2`, `impact_pipe_v3`) · ⭐ 우선 2
- 상황: 철파이프가 적에게 맞는 소리(적 맞는 소리 위에 겹친다). 무거운 쇠가 둔하게 부딪는 짧은 쾅.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.3초
- 다듬기: 0.30초. 쇳소리 꼬리가 길면 자른다.

```text
Heavy iron pipe striking a body, punchy blunt metallic thud with a short metal ring, gritty video game melee impact, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `impact_pipe_heavy` · ⭐ 우선 4
- 상황: 콤보 마무리 3타가 맞는 소리. 더 크고 저음, 쇠판이 울린다.
- 설정: 길이 **0.6초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.5초
- 다듬기: 0.50초.

```text
Massive heavy iron pipe smash, deep crunchy metallic impact with sub bass boom and a ringing steel plate tail, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `impact_pipe_dash` · 변주 3개 (`impact_pipe_dash`, `impact_pipe_dash_v2`, `impact_pipe_dash_v3`)
- 상황: 대시 휘두르기가 맞는 소리. 기본 타격보다 날카롭고 짧다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.3초
- 다듬기: 0.30초.

```text
Sharp fast iron pipe hit, quick punchy metallic thwack with a bright clang, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `impact_pipe_air` · 변주 3개 (`impact_pipe_air`, `impact_pipe_air_v2`, `impact_pipe_air_v3`)
- 상황: 공중 휘두르기가 맞는 소리. 중간 무게의 쇳소리.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.28초
- 다듬기: 0.28초.

```text
Medium metal pipe impact, crisp metallic clank on a body, lighter than a heavy hit, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `impact_pipe_plunge`
- 상황: 공중에서 내리찍어 바닥과 적을 함께 때리는 소리. 땅이 울리는 쾅.
- 설정: 길이 **0.6초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.55초
- 다듬기: 0.55초.

```text
Heavy iron pipe slammed down into the ground, crunchy metal and concrete impact with a deep thump and debris, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `impact_enh1`
- 상황: 강화 1단계 무기가 맞는 소리. 쇠 타격 + 에너지장 웅.
- 설정: 길이 **0.6초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.6초
- 다듬기: 0.60초.

```text
Heavy metallic impact with an energy force field burst, punchy thud and humming energy pulse tail, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `impact_enh2`
- 상황: 강화 2단계 타격. 더 크고 길게 울린다.
- 설정: 길이 **0.7초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.72초
- 다듬기: 0.72초.

```text
Powerful heavy metal impact with a strong energy blast, punchy boom and resonant humming force field tail, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `impact_enh3`
- 상황: 강화 3단계 타격. 종처럼 울리는 쇳소리와 큰 저음.
- 설정: 길이 **0.9초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.88초
- 다듬기: 0.88초. 1.0초 안으로 꼬리를 자른다.

```text
Massive overcharged metal impact, huge punch with a deep bell-like steel ring and roaring energy burst, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `impact_gauntlet` · 변주 3개 (`impact_gauntlet`, `impact_gauntlet_v2`, `impact_gauntlet_v3`) · ⭐ 우선 14
- 상황: 건틀릿(쇠 장갑 주먹)이 맞는 소리. 쇠판 주먹이 퍽 + 낮은 저음.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.32초
- 다듬기: 0.32초.

```text
Armored steel gauntlet punch hitting a body, heavy metal plate knuckle impact with a deep punchy thump, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `shot` · 변주 3개 (`shot`, `shot_v2`, `shot_v3`) · ⭐ 우선 12
- 상황: 쌍권총 한 발(노멀). 연사로 자주 들린다. 화약 팡 + 작은 쇳소리.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.2초
- 다듬기: 0.20초. 반향 꼬리를 짧게 자른다.

```text
Single compact pistol gunshot, sharp punchy crack with a small metallic click, short tail, gritty indoor, single shot. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `shot_fade`
- 상황: 페이드 구간의 총성. 힘 빠지고 먹먹하다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.2초
- 다듬기: 0.20초.

```text
Weak muffled pistol shot, dull thin pop with a dry click, underpowered gunshot, single shot. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `shot_awake`
- 상황: 각성 구간의 총성. 총성에 맑은 결정·에너지 반짝임.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.2초
- 다듬기: 0.20초.

```text
Sharp pistol gunshot with a bright glassy energy zing layered on top, charged crystalline shot, single shot. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `shot_critical`
- 상황: 위험 구간의 총성. 거칠고 지직거리는 큰 총성.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.2초
- 다듬기: 0.20초.

```text
Harsh loud pistol gunshot with crunchy distortion and an electric crackle, unstable aggressive shot, single shot. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `shot_big`
- 상황: 강화·장전된 큰 한 발. 대포처럼 묵직하고 저음이 길다.
- 설정: 길이 **0.6초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.6초
- 다듬기: 0.60초.

```text
Huge heavy hand cannon blast, deep booming gunshot with crunchy explosion and low rumble tail, single shot. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `impact_pistol` · 변주 3개 (`impact_pistol`, `impact_pistol_v2`, `impact_pistol_v3`) · ⭐ 우선 13
- 상황: 총알이 적에게 맞는 소리. 작고 단단한 쇳소리 틱.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.16초
- 다듬기: 0.16초. 앞 공격음만 남기고 자른다.

```text
Small bullet impact on a body, quick tight metallic tick with a soft thud, short, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `chain_throw` · ⭐ 우선 15
- 상황: 사슬 던지기(노멀). 쇠사슬이 철렁철렁 풀리며 날아간다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.34초
- 다듬기: 0.34초.

```text
Heavy iron chain thrown forward, rattling metal links unspooling with a fast whoosh, clinking chain, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `chain_throw_fade`
- 상황: 페이드 구간 사슬 던지기. 느슨하고 힘없는 철렁.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.34초
- 다듬기: 0.34초.

```text
Weak loose iron chain toss, slow lazy rattle of metal links, soft whoosh, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `chain_throw_awake`
- 상황: 각성 구간 사슬 던지기. 철렁 + 결정 반짝임.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.34초
- 다듬기: 0.34초.

```text
Iron chain thrown forward, rattling metal links with a glassy crystalline shimmer trail, energized whoosh, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `chain_throw_critical`
- 상황: 위험 구간 사슬 던지기. 거칠고 빠르다, 전기 지직.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.34초
- 다듬기: 0.34초.

```text
Violent fast iron chain lash, harsh rattling links with crackling electric static, aggressive whoosh, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `chain_throw_enhanced`
- 상황: E 강화 중 사슬 던지기. 철렁 + 웅웅거리는 에너지장.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.34초
- 다듬기: 0.34초.

```text
Heavy iron chain thrown forward wrapped in a humming energy field, rattling links and resonant hum, no impact. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `chain_latch`
- 상황: 사슬 끝 갈고리가 적에게 걸리는 소리. 짧은 쇳소리 철컥.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.25초
- 다듬기: 0.25초.

```text
Metal chain hook latching onto a target, sharp clack with a short rattle of links, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `chain_latch_heavy`
- 상황: 강화·위험 구간에 갈고리가 걸리는 소리. 묵직한 쾅 + 철렁.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.35초
- 다듬기: 0.35초.

```text
Heavy iron chain hook slamming onto a target, deep punchy metal clunk with rattling links, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `chain_clash`
- 상황: 쇠와 쇠가 크게 부딪는 소리. 헤이즈 심장의 닫힌 껍데기를 때릴 때, 문지기 방패, 보스방 지형 쇠사슬.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.4초
- 다듬기: 0.40초.

```text
Big metal on metal clash, heavy steel plate struck by iron, loud clang with chain rattle and short ring, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

### ③ 적이 맞는 소리 (재질별)

#### `hit_flesh` · 변주 3개 (`hit_flesh`, `hit_flesh_v2`, `hit_flesh_v3`) · ⭐ 우선 5
- 상황: 사람 적(슬럼 폭도·투척병·주술사)이 맞는 소리. 옷 입은 몸에 둔한 퍽.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.26초
- 다듬기: 0.26초.

```text
Punchy body hit on a human in rough clothing, dull meaty thud, gritty fight impact, no voice, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `enemy_hit` · 변주 3개 (`enemy_hit`, `enemy_hit_v2`, `enemy_hit_v3`)
- 상황: 재질이 없는 적의 기본 맞는 소리. hit_flesh와 같은 결로 조금 가볍게.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.26초
- 다듬기: 0.26초.

```text
Medium punchy body impact, short dull thud, generic melee hit, no voice, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `hit_beast` · 변주 3개 (`hit_beast`, `hit_beast_v2`, `hit_beast_v3`)
- 상황: 사냥개가 맞는 소리. 털·근육이 있는 짐승 몸에 퍽.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.26초
- 다듬기: 0.26초. 짖는 소리가 섞이면 버린다.

```text
Punchy hit on a large muscular dog body, dense fleshy thump with a fur rustle, no growl, no voice, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `hit_small` · 변주 3개 (`hit_small`, `hit_small_v2`, `hit_small_v3`)
- 상황: 쥐(작은 적)가 맞는 소리. 작고 가벼운 톡.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.2초
- 다듬기: 0.20초.

```text
Small light hit on a tiny creature, quick soft tap thud, short, no squeak, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `hit_armor` · 변주 3개 (`hit_armor`, `hit_armor_v2`, `hit_armor_v3`) · ⭐ 우선 6
- 상황: 간수·문지기(갑옷)가 맞는 소리. 쇠 갑옷에 쨍한 쇳소리.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.26초
- 다듬기: 0.26초.

```text
Hit on a guard in steel armor, metallic clank on a breastplate with a short ring, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `hit_armor_crystal`
- 상황: 기사(결정이 박힌 갑옷)가 맞는 소리. 쇠판 + 유리 결정이 갈라지는 쨍.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.26초
- 다듬기: 0.26초.

```text
Hit on armor encrusted with crystals, metal plate clank mixed with a sharp glassy crack, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `hit_mech` · 변주 3개 (`hit_mech`, `hit_mech_v2`, `hit_mech_v3`)
- 상황: 드론·수레(기계)가 맞는 소리. 얇은 쇠 껍데기가 텅 울리고 작은 부품이 덜그럭.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.26초
- 다듬기: 0.26초.

```text
Hit on a small machine, hollow sheet metal bonk with rattling loose parts and a tiny electric fizz, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `hit_crystal`
- 상황: 감시 눈(결정 몸)이 맞는 소리. 맑은 유리가 깨질 듯 쨍.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.26초
- 다듬기: 0.26초.

```text
Hit on a crystal body, bright glassy clink and crack, hard resonant crystal impact, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `hit_ethereal`
- 상황: 망령(안개 몸)이 맞는 소리. 몸이 없는 듯 흩어지는 유리 반짝임과 바람.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.32초
- 다듬기: 0.32초.

```text
Hit on a ghostly mist creature, soft airy dispersing swoosh with a faint glassy shimmer, ethereal impact, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `hit_boss_metal`
- 상황: 보스 크래셔(거대한 고철 기계)가 맞는 소리. 크고 무거운 쇠 덩어리를 때리는 쿵.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.34초
- 다듬기: 0.34초.

```text
Hit on a giant scrap metal machine, huge heavy iron impact with a deep hollow boom and grinding metal, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `hit_boss_crystal`
- 상황: 보스 아크(헤이즈 결정을 두른 총감시관)가 맞는 소리. 무거운 결정 + 쇠판.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.34초
- 다듬기: 0.34초.

```text
Hit on a heavy crystal-armored boss, thick glass crack with a deep armor plate thud, resonant, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `hit_organic`
- 상황: 보스 헤이즈 심장(살덩이)이 열린 동안 맞는 소리. 질척하고 둔한 퍽.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.3초
- 다듬기: 0.30초.

```text
Hit on a huge pulsing organic heart, wet squelchy fleshy thump with a slimy tail, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

### ④ 주인공 움직임

#### `step` · 변주 6개 (`step`, `step_v2`, `step_v3`, `step_v4`, `step_v5`, `step_v6`) · ⭐ 우선 11
- 상황: 주인공 발소리. 달리는 동안 발이 땅에 닿을 때마다(초당 약 4번). 콘크리트 바닥, 가벼운 신발. 가장 자주 들려 작고 짧아야 한다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.18초
- 다듬기: 0.18초. 4장 생성 중 서로 다른 것 6개를 골라 step~step_v6으로. 두 발이 들리면 한 발만 남긴다.

```text
Single footstep of a light boot on a dry concrete floor, soft short heel tap, running pace, one step only. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `jump` · 변주 3개 (`jump`, `jump_v2`, `jump_v3`) · ⭐ 우선 9
- 상황: 점프. 땅을 박차는 짧은 숨 없는 옷자락 휙.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.18초
- 다듬기: 0.18초.

```text
Quick jump takeoff, short cloth whoosh with a light shoe scuff on concrete, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `double_jump`
- 상황: 공중 2단 점프. 바람 휙 + 작은 유리 반짝임(헤이즈 힘으로 뛰는 느낌).
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.28초
- 다듬기: 0.28초.

```text
Midair double jump, airy upward whoosh with a small glassy sparkle pop, light and quick, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `land` · 변주 3개 (`land`, `land_v2`, `land_v3`) · ⭐ 우선 10
- 상황: 착지. 콘크리트 바닥에 두 발로 툭.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.2초
- 다듬기: 0.20초.

```text
Landing on a concrete floor after a jump, short solid double-foot thud with a light scuff, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `dash` · 변주 3개 (`dash`, `dash_v2`, `dash_v3`) · ⭐ 우선 8
- 상황: 대시(마우스 방향 순간 돌진, 무적). 짧고 빠른 바람 슉. 자주 들린다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.24초
- 다듬기: 0.24초.

```text
Very fast short dash whoosh, a quick air burst swoosh with a cloth snap, character dodging, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `hit` · 변주 3개 (`hit`, `hit_v2`, `hit_v3`) · ⭐ 우선 7
- 상황: 주인공이 맞는 소리. 몸에 묵직한 퍽, 적 맞는 소리보다 크고 둔하다. 사람 목소리 없음.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.3초
- 다듬기: 0.30초. 신음이 섞이면 버린다.

```text
Heavy punch hitting the player character's body, deep dull meaty thud with a short low impact, painful hit, no voice, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `death`
- 상황: 주인공 사망. 몸이 쓰러지며 바닥에 무너진다.
- 설정: 길이 **1.0초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.98초
- 다듬기: 0.98초. 1.0초 안으로 자른다.

```text
Body collapsing onto a concrete floor, heavy fall thump with a final dull thud and cloth rustle, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `potion`
- 상황: 물약을 마신다(체력 회복). 유리병 + 꿀꺽 대신 차오르는 에너지 웅.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.45초
- 다듬기: 0.45초.

```text
Small glass vial uncorked and drunk, glass clink with a soft liquid slosh and a gentle rising healing shimmer, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

### ⑤ 적 행동

#### `enemy_die` · ⭐ 우선 16
- 상황: 일반 적이 쓰러질 때. 몸이 털썩 + 헤이즈가 퍽 흩어진다. 자주 들린다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.42초
- 다듬기: 0.42초.

```text
Enemy defeated, body drop thud on concrete with a small crunchy burst of dispersing mist, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `throw` · 변주 3개 (`throw`, `throw_v2`, `throw_v3`)
- 상황: 적 투척병이 고철·병을 포물선으로 던질 때. 팔을 휘두르는 짧은 휙.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.2초
- 다듬기: 0.20초.

```text
Quick arm throw whoosh, short cloth swish of tossing a piece of scrap, no impact, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `windup_slum`
- 상황: 슬럼 폭도가 공격하기 직전 예고음(망령도 같은 소리). 가죽 끈·칼을 쥐는 스윽.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.29초
- 다듬기: 0.29초.

```text
Short warning windup, leather strap creak and a blade being gripped, quick tense scrape, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `windup_thrower`
- 상황: 투척병이 던지기 직전 예고음. 옷자락 + 작은 쇠 딸깍.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.26초
- 다듬기: 0.26초.

```text
Short windup before a throw, cloth rustle and a small metal click, quick, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `windup_hound`
- 상황: 사냥개(쥐도 같은 소리)가 덤비기 직전 예고음. 사람 목소리·짖음 없이 근육이 웅크리는 스윽 + 삐걱.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.36초
- 다듬기: 0.36초. 짖음·으르렁이 섞이면 버린다.

```text
Short tense windup of a beast crouching to pounce, claws scraping concrete and a creak, no growl, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `windup_guard`
- 상황: 간수·기사·문지기가 크게 휘두르기 직전 예고음. 쇠판 덜컹 + 무기를 들어 올리는 쇳소리.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.4초
- 다듬기: 0.40초.

```text
Armored guard raising a heavy weapon, armor plates clanking and a metal scrape, short warning windup, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `windup_drone`
- 상황: 드론·감시 눈이 쏘기 직전 예고음. 딸깍 + 전자 충전 지잉.
- 설정: 길이 **0.6초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.5초
- 다듬기: 0.50초.

```text
Small security drone charging up to fire, mechanical click then a rising electronic whine, short, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `windup_cart`
- 상황: 고철 수레가 돌진하기 직전 예고음. 녹슨 바퀴가 삐걱대며 굴러가기 시작.
- 설정: 길이 **0.8초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.8초
- 다듬기: 0.80초.

```text
Rusty heavy scrap cart starting to roll, creaking wheels and rattling metal pots, building up speed, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `drone_torch`
- 상황: 드론의 화염 분사·공장 장치의 불꽃. 짧은 화르륵.
- 설정: 길이 **0.6초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.6초
- 다듬기: 0.60초.

```text
Short burst of a gas torch flame jet, roaring hiss of fire with a humming energy edge. Isolated one-shot, dry close-mic, no music, no voice.
```

### ⑥ 게이지·상태 (게임 규칙 소리)

#### `overload` · ⭐ 우선 17
- 상황: 게이지 100% 오버로드 폭발. 주인공 몸에서 헤이즈가 터지며 체력 20% 피해, 1.5초 기절. 가장 큰 소리 중 하나.
- 설정: 길이 **1.0초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.98초
- 다듬기: 0.98초. 1.0초 안으로 꼬리를 자른다.

```text
Violent overload explosion, sharp electric zap into a crunchy blast with deep sub bass boom and crackling discharge tail. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `overload_zap`
- 상황: 오버로드 기절 중·전기 장치에 닿을 때 짧은 감전 지직.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.4초
- 다듬기: 0.40초.

```text
Short electric shock zap, harsh crackling spark burst with a small crunch. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `stun_end`
- 상황: 기절에서 깨어나는 순간. 짧게 올라가는 소리 + 옷자락.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.25초
- 다듬기: 0.25초.

```text
Short rising recovery tone with a cloth rustle, character snapping back to alert. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `zone_awake`
- 상황: 게이지가 각성 구간(50%)에 들어설 때. 올라가는 에너지 + 결정 반짝임.
- 설정: 길이 **0.6초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.55초
- 다듬기: 0.55초.

```text
Rising power-up whoosh with a glassy crystalline shimmer and a humming energy swell, awakening surge. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `warn_low`
- 상황: 게이지가 바닥나 간다는 경고(0%면 죽는다). 낮고 둔한 경고 종.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.5초
- 다듬기: 0.50초.

```text
Low dull warning bong, a single deep muffled alarm tone, ominous, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `warn_high`
- 상황: 적의 강한 공격 예고('!'), 문지기 경고. 짧고 날카로운 경고음 두 번.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.36초
- 다듬기: 0.36초. 두 번이 안 되면 한 번짜리를 Claude Code가 두 번 잇는다.

```text
Short sharp double warning beep, harsh alert buzz, danger signal, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `heartbeat`
- 상황: 페이드 구간·체력이 낮을 때 반복되는 심장 소리. 한 번 뛰는 '두근'(두 박).
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.42초
- 다듬기: 0.42초. 반복은 게임이 한다(Loop 끄기).

```text
Single heartbeat, two deep muffled thumps, lub-dub, close and tense, no music. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `enhance`
- 상황: E 무기 강화 기본(보스가 힘을 받을 때도). 파워업 + 쇠판 + 에너지장.
- 설정: 길이 **0.6초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.6초
- 다듬기: 0.60초.

```text
Weapon power-up activation, rising energy surge with a metal plate clank and a humming force field. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `enhance_1`
- 상황: 강화 1단계 시작.
- 설정: 길이 **0.7초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.7초
- 다듬기: 0.70초.

```text
Weapon power-up, rising energy surge with a light metal clank and a humming force field swell. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `enhance_2`
- 상황: 강화 2단계 시작. 1단계보다 크고 무겁게.
- 설정: 길이 **0.9초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.85초
- 다듬기: 0.85초.

```text
Strong weapon power-up, bigger rising energy surge with a heavy metal clank and a resonant humming force field. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `enhance_3`
- 상황: 강화 3단계 시작. 종처럼 울리는 쇳소리까지.
- 설정: 길이 **1.0초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.95초
- 다듬기: 0.95초. 1.0초 안으로.

```text
Massive weapon power-up, huge rising energy surge with a deep bell-like steel ring and roaring force field. Isolated one-shot, dry close-mic, no music, no voice.
```

### ⑦ 줍기·처치 보상

#### `pickup`
- 상황: 헤이즈 조각·아이템 줍기. 작은 유리 + 동전 짤랑. 메뉴 값 바꾸기·시작의 예비로도 쓰인다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.35초
- 다듬기: 0.35초.

```text
Picking up a small glowing crystal shard, light glass clink with a coin jingle, short pleasant pickup. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `absorb_1` · `absorb_1`~`absorb_5` 다섯 개를 이 하나로
- 상황: 적이 흩뿌린 헤이즈 방울이 주인공에게 빨려 들어올 때마다 톡(처음 1~2개). 다섯 단계로 점점 높아진다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.7** · Loop 끔 · 게임에서 쓰는 길이 약 0.16초
- 다듬기: 0.16초. 한 프롬프트로 만들고 absorb_2~5는 Claude Code가 음높이를 올려 만든다.

```text
Tiny water drop plink with a small glass tink, very short, single droplet. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `absorb_done`
- 상황: 헤이즈를 다 흡수했을 때. 짧은 확인음 + 결정 반짝임.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.5초
- 다듬기: 0.50초.

```text
Short satisfying confirmation chime with a glassy crystal sparkle and a soft energy hum, absorption complete. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `kill_streak_1` · `kill_streak_1`~`kill_streak_6` 여섯 개를 이 하나로
- 상황: 연속 처치마다 커지는 소리(1~6). 쇠종 땡 + 묵직한 퍽 + 유리.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.36초
- 다듬기: 0.36초. kill_streak_2~6은 Claude Code가 길이·음높이를 단계적으로 바꿔 만든다(0.40~0.56초).

```text
Heavy metal bell strike with a punchy thud and a glass shimmer, satisfying kill confirm, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `kill_last`
- 상황: 방의 마지막 적을 쓰러뜨릴 때(잠깐 멈춤과 함께). 깊은 일격 + 크게 울리는 종.
- 설정: 길이 **1.0초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.95초
- 다듬기: 0.95초. 1.0초 안으로.

```text
Final decisive blow, deep heavy punch with a big resonant steel bell toll and low boom, dramatic single hit, no music. Isolated one-shot, dry close-mic, no music, no voice.
```

### ⑧ 메뉴

#### `ui_move` · ⭐ 우선 18
- 상황: 메뉴 커서 이동(가장 자주 쓰는 메뉴 소리). 아주 짧은 딸깍.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.7** · Loop 끔 · 게임에서 쓰는 길이 약 0.07초
- 다듬기: 0.07초. 앞의 딸깍만 남기고 나머지는 자른다.

```text
Tiny short UI click, crisp dry mechanical tick of a metal switch, menu cursor move, very short. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ui_title_move`
- 상황: 타이틀 화면 메뉴 이동. ui_move보다 부드러운 스윽.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.7** · Loop 끔 · 게임에서 쓰는 길이 약 0.09초
- 다듬기: 0.09초.

```text
Soft short UI rollover swish, gentle airy tick, menu hover, very short. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ui_value`
- 상황: 설정에서 값(음량 등)을 바꿀 때. 아주 작은 톡.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.7** · Loop 끔 · 게임에서 쓰는 길이 약 0.06초
- 다듬기: 0.06초.

```text
Very small soft UI tick, a light plastic click, slider step, very short. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ui_select` · ⭐ 우선 19
- 상황: 메뉴 선택(확인). 딸깍 + 쇠 스위치가 걸리는 소리.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.7** · Loop 끔 · 게임에서 쓰는 길이 약 0.13초
- 다듬기: 0.13초.

```text
UI confirm select, firm mechanical switch click with a short metallic latch, menu accept. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ui_start`
- 상황: 새 판 시작·게임 시작. 선택보다 조금 크고 올라가는 느낌.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.7** · Loop 끔 · 게임에서 쓰는 길이 약 0.15초
- 다듬기: 0.15초.

```text
UI start confirm, solid switch click followed by a short rising tone, menu start game. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ui_back` · ⭐ 우선 20
- 상황: 메뉴 뒤로·닫기. 내려가는 짧은 스윽 + 딸깍.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.7** · Loop 끔 · 게임에서 쓰는 길이 약 0.1초
- 다듬기: 0.10초.

```text
UI cancel back, short descending soft swish with a small switch click, menu close. Isolated one-shot, dry close-mic, no music, no voice.
```

### ⑨ 보스·궁극기

#### `ark_bullet`
- 상황: 보스 아크의 헤이즈 탄막 한 발. 자주 쏟아진다. 작고 날카로운 에너지 퓽.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.25초
- 다듬기: 0.25초.

```text
Small energy bullet fired, short sharp sci-fi pew with a glassy crystalline edge, single shot. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ark_teleport`
- 상황: 아크가 순간이동. 공간이 빨려 들었다 튀어나온다.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.49초
- 다듬기: 0.49초.

```text
Teleport, quick reverse suction whoosh into a phase pop with a shimmering energy field. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ark_roar`
- 상황: 보스 아크·헤이즈 심장이 포효(패턴 전환). 목소리 대신 거대한 기계·공간이 울리는 저음 굉음.
- 설정: 길이 **1.0초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.9초
- 다듬기: 0.90초. 사람·짐승 목소리처럼 들리면 버린다.

```text
Huge ominous mechanical roar, deep rumbling low boom with groaning metal creak and engine drone, no voice. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ark_absorb`
- 상황: 아크·헤이즈 심장의 흡수 파동(게이지 -25%). 전자음이 빨아들이는 웅.
- 설정: 길이 **0.8초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.8초
- 다듬기: 0.80초.

```text
Energy absorption pulse, a deep humming force field sucking inward with electronic static, ominous. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ark_burst`
- 상황: 아크 과충전 파동·헤이즈 심장 폭발 공격. 전기 지직 → 터짐 + 저음.
- 설정: 길이 **0.7초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.7초
- 다듬기: 0.70초.

```text
Overcharged energy burst, electric zap into a crunchy explosion with a deep low boom. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ark_field`
- 상황: 오염 장판이 깔릴 때. 끈적한 에너지장이 퍼진다.
- 설정: 길이 **0.8초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.8초
- 다듬기: 0.80초. Loop는 켜지 않는다(한 번 울리는 소리).

```text
Toxic energy field spreading on the floor, humming force field with a wet slimy bubbling, ominous. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ult_cast`
- 상황: 궁극기 발동. 파워업 + 종 + 에너지장, 크고 화려하게.
- 설정: 길이 **0.9초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.9초
- 다듬기: 0.90초.

```text
Ultimate ability activation, big rising power surge with a resonant steel bell hit and roaring force field. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ult_hit`
- 상황: 궁극기 연타 한 대마다. 쇠 타격 + 에너지.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.45초
- 다듬기: 0.45초.

```text
Heavy metal impact with a punchy thump and an energy burst, rapid combo hit, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ult_final_pipe`
- 상황: 궁극기 마무리(철파이프). 종처럼 울리는 거대한 쇠 일격 + 폭발.
- 설정: 길이 **1.0초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.95초
- 다듬기: 0.95초.

```text
Final massive iron pipe smash, huge steel bell-like ring with crunchy explosion and deep sub boom, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ult_final_pistol`
- 상황: 궁극기 마무리(쌍권총). 연속 총성이 하나의 큰 폭발로.
- 설정: 길이 **1.0초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.95초
- 다듬기: 0.95초.

```text
Final barrage of gunshots merging into one big crunchy explosion with a deep sub boom. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ult_final_gauntlet`
- 상황: 궁극기 마무리(건틀릿). 쇠 주먹 한 방 + 땅이 터지는 폭발.
- 설정: 길이 **1.0초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.95초
- 다듬기: 0.95초.

```text
Final massive armored gauntlet punch, heavy steel plate impact into a crunchy explosion with deep sub boom, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `ult_final_chain`
- 상황: 궁극기 마무리(사슬). 사슬이 조이며 쇠판이 부서진다.
- 설정: 길이 **1.0초** · 프롬프트 영향 **0.6** · Loop 끔 · 게임에서 쓰는 길이 약 0.95초
- 다듬기: 0.95초.

```text
Final heavy iron chain slam, metal plates crushed with a loud clang, rattling links and a deep sub boom, single hit. Isolated one-shot, dry close-mic, no music, no voice.
```

### ⑩ 환경음 (구역마다 3~8초 간격으로 가끔)

#### `amb_drip`
- 상황: 슬럼 구역. 물방울이 웅덩이에 똑, 축축한 지하.
- 설정: 길이 **0.5초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.5초
- 다듬기: 0.50초. 울림 꼬리는 남기되 1.0초 안으로.

```text
Single water drip falling into a small puddle in a damp underground tunnel, soft echo, quiet. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `amb_steam`
- 상황: 공장 구역. 파이프에서 증기가 쉬익 새어 나온다.
- 설정: 길이 **0.8초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.8초
- 다듬기: 0.80초.

```text
Short burst of steam hissing from an industrial pipe valve in a large factory hall. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `amb_wind`
- 상황: 탑 구역. 높은 곳의 바람이 틈새로 휘잉.
- 설정: 길이 **1.0초** · 프롬프트 영향 **0.4** · Loop 끔 · 게임에서 쓰는 길이 약 0.95초
- 다듬기: 0.95초. Loop 끄기.

```text
Gust of cold wind whistling through a gap at the top of a tall stone tower, hollow and lonely. Isolated one-shot, dry close-mic, no music, no voice.
```

#### `amb_forge`
- 상황: 은신처. 화로 옆에서 쇠 냄비가 덜그럭, 불이 탁 튄다.
- 설정: 길이 **0.6초** · 프롬프트 영향 **0.5** · Loop 끔 · 게임에서 쓰는 길이 약 0.6초
- 다듬기: 0.60초.

```text
Small hideout forge, a metal pot clank and a crackling ember pop by a warm fire, quiet room. Isolated one-shot, dry close-mic, no music, no voice.
```

---

## 6. 만들지 않아도 되는 소리 (지금 코드가 부르지 않음)

| 이름 | 이유 |
|---|---|
| `impact_knife` | 예전 무기 식칼의 타격음. 2026-11-24 식칼이 쌍권총으로 바뀐 뒤 코드가 부르지 않는다(`config.SFX_VARIANTS`에만 남아 있다) |
| `ult_final_knife` | 식칼 궁극기 마무리. 같은 이유 |
| `swing_enhanced` | 강화 휘두르기의 예전 이름. 지금은 `swing_enh1~3`을 부른다 |
| `throw_fade` · `throw_awake` · `throw_critical` · `throw_enhanced` | `src/drama.py`의 `NEW_SOUNDS` 목록에만 있고 `play_sound`로 부르는 곳이 없다 |

예비 소리(`config.SFX_FALLBACK`): `potion`이 없으면 `enhance`, `ui_value`·`ui_start`가 없으면 `pickup`, `ui_title_move`가 없으면 `swing_fade`가 대신 난다. 그래서 이 넷은 늦게 만들어도 게임이 조용해지지 않는다.

---

## 7. ElevenLabs가 어려워할 것 같은 소리

| 소리 | 왜 어려운가 | 대처 |
|---|---|---|
| 메뉴 `ui_move`·`ui_value`·`ui_title_move` (0.06~0.09초) | 최소 길이 0.5초보다 훨씬 짧다. 0.5초를 채우려고 여러 번 딸깍대거나 긴 꼬리가 붙기 쉽다 | 4개 중 **맨 앞 딸깍이 깨끗한 것**을 고르고 Claude Code가 앞 0.07초만 잘라 쓴다. 안 되면 메뉴 소리는 지금 Kenney 소리를 그대로 둔다 |
| 발소리 `step` | 한 발만 달라고 해도 두세 발이 나오기 쉽다(횟수 지시가 잘 안 지켜진다고 문서에 있다) | 여러 발이 나오면 Claude Code가 한 발씩 잘라 여섯 개를 만든다. 오히려 편할 수 있다 |
| 경고음 `warn_high` (두 번 삑) | 횟수 지시라 두 번이 안 나올 수 있다 | 한 번짜리를 골라 두면 Claude Code가 이어 붙인다 |
| `heartbeat` (두근 두 박) | 같은 이유. 음악 박자처럼 나올 수도 있다 | `no music`을 유지하고, 박이 많으면 한 번(두 박)만 자른다 |
| 사람·짐승 몸 타격 `hit`·`hit_flesh`·`hit_beast`, 예고음 `windup_hound`, 보스 `ark_roar` | 몸·짐승·포효를 말하면 **신음·짖음·목소리**가 섞이기 쉽다 | 프롬프트에 `no voice`, `no growl`을 넣었다. 섞인 결과는 버린다 |
| 게이지 구간 소리 (`swing_awake`·`swing_critical`·`accent_*`·`shot_awake` 등) | "헤이즈 결정 반짝임"은 이 게임만의 소리라 모델이 무엇을 낼지 모른다. 너무 마법·SF처럼 나올 수 있다 | 기본 소리(`swing`·`shot`)를 먼저 만들어 듣고, 구간 소리는 뒤로 미룬다. 지금 게임처럼 기본 소리 위에 `accent_*`를 겹치는 방식이라 `accent_awake`·`accent_critical` 둘만 새로 만들어도 된다 |
| 흡수 단계 `absorb_1~5`, 연속 처치 `kill_streak_1~6` | 음높이가 단계적으로 올라가야 한다. 따로 만들면 결이 달라진다 | 하나만 만들고 Claude Code가 음높이·길이를 바꿔 단계를 만든다 |
| 강화 단계 `enhance_1~3`·`swing_enh1~3`·`impact_enh1~3` | 단계마다 같은 결이면서 점점 커야 하는데 따로 만들면 결이 달라질 수 있다 | 3단계를 먼저 만들고, 마음에 들면 Claude Code가 그것을 줄여 1·2단계를 만드는 방법도 있다 |
| 궁극기 마무리 `ult_final_*`, `overload` (0.95~0.98초) | 폭발 꼬리가 길어 1.0초 안에 자르면 끝이 뚝 끊길 수 있다 | 길이를 1.0초로 정하고 만든다. Claude Code가 0.9초부터 짧게 페이드한다 |
| 환경음 `amb_*` | 소리 자체는 쉽다. 하지만 게임은 1초 안의 짧은 소리를 가끔 흩뿌리는 방식이라, 길게 만든 좋은 소리를 다 쓰지 못한다 | 1.0초 안의 한 번짜리로 만든다. 길게 깔리는 환경음으로 바꾸는 것은 게임 규칙을 바꾸는 일이라 이번 범위가 아니다 |
