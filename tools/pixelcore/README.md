# pixelcore로 방 그림 굽기 (M2, 2026-12-10)

방 템플릿 격자(`data/rooms/<템플릿>.txt`)에서 방 그림을 pixelcore로 직접 그려 PNG로 굽고, 게임은 그 그림을 타일 대신 그린다.
충돌은 지금 격자 그대로다(그림만 바뀐다). 이 문서만 보고 새 테마(공장 `foundry`, 탑 `haze`, 황금방 `gold` …)를 구울 수 있게 쓴다.

- 도구: `tools/bake_room.py` (조합 세기, 굽기, 검사)
- 장면: 테마마다 하나 `tools/pixelcore/room_<테마>/main.js` + 계획 `DECISIONS.md`. 방마다 복사하지 않는다.
  장면은 `?room=<템플릿>&part=<부분>`으로 방 하나를 그린다. 방 정보는 굽기 도구가 `rooms/<템플릿>.json`으로 넘긴다.
- 게임 파일: `assets/rooms/<템플릿>_<테마>{,_planks,_plug}.png` + `.json`, 테마 배경 `assets/backgrounds/{far,mid}_<테마>_pc.png`
- 켜기: `src/config.py`의 `ROOM_ART = 'baked'`, `ROOM_ART_THEMES = ('cell',)`. 테마를 켜기 전에 그 테마의 조합을 **전부** 굽는다
  (`tests/test_baked_room.py`의 `test_enabled_themes_have_no_missing_room`이 빠진 방을 찾는다). 모든 방을 예전 타일로 되돌리기: `ROOM_ART = 'tiles'`.
- 배경 (M2-fix): `ROOM_ART_BG = 'old_veil'`이 기본이다. 구운 방 뒤에는 **예전 테마 배경**(`backgrounds/far_<테마>.png`, `mid_<테마>.png`,
  Codex 그림)을 그대로 깔고, 그 위에 옅은 남색 안개 한 겹(`ROOM_BG_VEIL`)을 덮은 뒤 방을 그린다. `'old'`는 안개 없이, `'pc'`는 pixelcore로 구운 `_pc` 배경.
  세 가지를 실제 창에서 5방(twin_11·terrace_10·shaft_09·start_hall·causeway_12)씩 견줘 골랐다: 예전 그림이 판자촌 지붕·청록 불빛·전선으로 훨씬 풍부하고,
  안개 한 겹이 구운 벽·발판을 배경에서 떼어 준다. **그래서 2차(다른 테마)는 방 그림만 구우면 된다** (`bake <테마> --no-bg`). `_pc` 배경은 비교용으로 남긴다.
- 이웃 방 미리 읽기 (M2-fix): 방에 들어서면 문 너머 방의 구운 그림을 줄 세워 한 프레임에 한 장씩 읽고, 지금·이웃 방이 아닌 구운 그림은 캐시에서 놓는다
  (`room.plan_preload`, `room.preload_step`). 첫 방(판 시작)만 들어설 때 읽는다.

## 1. 환경

| 필요한 것 | 확인 |
|---|---|
| Node 22 이상 | `node --version` |
| Chrome | `C:\Program Files\Google\Chrome\Application\chrome.exe` (도구가 `CHROME`을 알아서 넣는다. 다른 곳이면 `CHROME=<경로>`) |
| pixelcore 스킬 | `~/.claude/skills/pixelcore` (github.com/xikhar/pixelcore `d6ed15e`, MIT). **엔진은 저장소에 넣지 않는다**. 스킬 폴더 파일은 고치지 않는다 |
| Python 패키지 | 게임과 같다 (numpy, Pillow) |

- GPU: 도구가 `PX_GPU=vulkan`을 기본으로 넣는다. 이 PC의 Chrome 기본(ANGLE D3D11)에서는 합성 셰이더가 링크되지 않아 검은 그림이 나왔다(PC1).
- 서버: localhost만 쓴다. 테마마다 정해진 포트(8600 + crc32(테마) % 300, `cell`은 도구가 계산)로 `serve.mjs --detach`를 띄운다.
  다른 pixelcore 프로젝트가 8080 같은 포트를 잡고 있어도 겹치지 않는다. 바꾸려면 `PX_PORT=<포트>`.
- 작업 폴더: 기본 `%TEMP%/haze_bake/<테마>` (엔진 복사본, 방 json, 찍은 그림 `out/`). 저장소 밖이다.

## 2. 명령

```sh
python tools/bake_room.py combos cell            # 판 생성기가 실제로 만드는 (템플릿, 테마) 조합과 나오는 판의 비율, 구웠는지
python tools/bake_room.py bake cell              # 테마 cell의 조합 전부 + 원경·중경 (23방, 약 4~5분)
python tools/bake_room.py bake cell twin_11      # 방 하나만 (원경·중경도 다시. 빼려면 --no-bg)
python tools/bake_room.py bake cell --bg-only    # 원경·중경만
python tools/bake_room.py bake cell twin_11 --look   # 보기용 합친 그림도: %TEMP%/haze_bake/cell/out/twin_11/all.png
python tools/bake_room.py check cell             # 구운 파일 검사만 (격자와 맞는지, 격자 해시, 2px·알파·색 수)
python tests/test_baked_room.py                  # 같은 검사 + 켠 테마에 빠진 방이 없는지 + 그리기 순서
```

실제 창에서 보기 (모니터 2, 설정·저장은 임시 폴더):

```sh
HAZE_DISPLAY=2 python tools/m2_shots.py rooms shots/m2/now baked            # 구운 방 전부, 싸우는 순간 + 큰 방은 카메라 셋, timing.json
HAZE_DISPLAY=2 python tools/m2_shots.py rooms shots/m2/tiles tiles          # 같은 순간을 예전 타일로
python tools/m2_shots.py sheet shots/m2/now shots/review/M2_rooms_cell      # 여섯 장씩 판
python tools/m2_shots.py pair shots/m2/tiles shots/m2/now twin_11 out.png   # 전·후
```

`--look`의 `all.png`는 pixelcore 화면이다. 원경·중경을 방 크기에 맞춰 그리므로 게임(원경은 화면 고정, 중경은 시차)과 배경 자리가 다르다.
**판단은 실제 창 화면으로 한다.**

## 3. 시간 (이 PC, 2026-12-10)

| 일 | 시간 |
|---|---|
| 방 하나 굽기 (방·발판·문 막이 세 장면을 찍고 PNG로) | 9~16초 |
| 원경·중경 | 5~6초 |
| cell 23방 전부 | 4~5분 |
| 실제 창 촬영 23방 | 약 3분 |
| 장면을 고치고 다시 보는 한 바퀴 (굽기 + 촬영 + 판 보기) | 10분 안팎 |

## 4. 부분과 규칙 (도구가 지킨다)

| 부분 | 무엇 | 어디로 |
|---|---|---|
| `room` | 방 전부 (알파 = depth 보기에서 검은 곳이 투명) | `<템플릿>_<테마>.png` (발판 자리는 뺀다) |
| `plankmask` | 얇은 발판(`=`)만 | `_planks.png`: 게임이 칸마다 잘라 그린다. 무너지는 발판(`devices.Crumble`)이 사라지면 그 칸만 빠진다 |
| `plug` | 문 칸(`L R U D`)을 벽으로 메운 방 | `_plug.png` (문 칸만): 이어진 방이 없는 문을 막는다 |
| `far` | 원경 960x540 | `far_<테마>_pc.png` 1920x1080, 화면에 고정 |
| `mid` | 중경 1440x540 | `mid_<테마>_pc.png` 2880x1080, 가로로 이어 붙고 카메라를 조금 따라간다 |

- 격자 한 칸 = 그림 30px = 게임 60px (도트 2px). 절반 크기로 굽고 최근접 2배로 저장한다. 알파는 0/255, 색은 256개 이하.
- 격자와 맞아야 한다(`check_grid_match`): 벽 칸(`#`)은 75% 이상 불투명(평균 95%), 발판 칸의 윗줄은 꽉, 문 칸은 20% 이하,
  벽·발판에서 두 칸 넘게 떨어진 빈 칸은 15% 이하(평균 4%). 장식은 벽에 붙여 그린다(매단 것도 천장에서 두 칸 안).
- 방 씨앗 = crc32(템플릿 이름) (`ROOM.seed`, 장면의 `RS`). 같은 방은 다시 구워도 같은 그림, 방마다 다른 그림.
- 템플릿을 고치면 `grid_hash`가 바뀌어 테스트가 "다시 구워라"고 알린다.
- 게임 쪽에서 구운 방은: 벽 장식·전구 소품·빛줄기를 끄고(그림 안에 있다), 바닥 소품(더미)·상자·문·잠긴 쇠창살·문 위 보상 판·가시·
  움직이는 장치·전경·비·안개·적·주인공·이펙트·HUD는 그대로 위에 그린다(`src/room.py` `_draw_baked`).
- 등(전구) 자리는 게임의 소품 배치(`props_anim`)에서 읽어 장면에 넘긴다(`room.json`의 `lamps`): 그림 속 등과 게임의 빛이 같은 자리.

## 5. 테마 더하기 (예: foundry)

1. `tools/pixelcore/room_cell/`을 `tools/pixelcore/room_foundry/`로 복사한다 (`main.js`, `DECISIONS.md`).
2. `DECISIONS.md`의 계획(재질·빛·배경)을 그 구역에 맞게 고쳐 쓴다. 참고는 **우리 게임 화면만** (지금 타일 방, 보스, HUD).
3. `main.js`에서 고칠 곳:
   - **재질 색** `const STONE = rampFrom([...])` 줄들 (어두움 → 밝음). 방은 캐릭터보다 채도·명도를 낮게, 그러나 어둡지 않게.
     벽(STONE)은 중경(MID)보다 확실히 밝게: 단단한 벽과 배경이 헷갈리지 않게.
   - **벽 그리기** `masonry()` (돌 쌓기: `stoneLayout()`이 단 높이·돌 폭을 정하고, 돌마다 1px 줄눈·밝은 윗모서리·어두운 아랫모서리·돌 단위 젖은 돌·곰보.
     M2-fix에서 흐린 무늬(`courses` 패턴 + `vary`·`wear`)를 이걸로 바꿨다. 또렷함은 여기서 나온다), `outlines()` (단단한 칸의 옆·아랫면에 짙은 남색 1px), `paintRoom()` (덩어리·바닥 윗면·관·문틀·발판 순서), `walkTops()` (밟는 윗면을 늘 밝게)
   - **방마다 다른 것** `roomFeatures()`가 고르는 함수들 (무너진 구석·관 다발·방수포·매단 우리·벽 구멍). 구역에 맞는 것으로 바꾼다
   - **얇은 발판** `catwalk()`, `scaffold()`
   - **배경** `paintSky()`, `paintFar()`, `paintMid()`: 기본(`old_veil`)에서는 쓰지 않는다. 예전 테마 배경(`backgrounds/far_<테마>.png`)이 없을 때만 고친다
   - **빛** 맨 아래 `ENV`(채움빛 `near`, 달빛 `sun`, 열쇠 빛 `keyLight`)와 `LIGHTS`(등은 게임의 등 자리, 문은 옅은 찬빛)
   - **팔레트** `PAL` (새 재질 램프를 넣고, 등불 아래 섞이는 색은 `mixRamps`에)
4. `python tools/bake_room.py bake foundry --look` → 실제 창(`m2_shots.py rooms`, 구역을 그 테마로 돌리는 부분은 `rooms()`의
   `_test_jump('stage1')`을 `'stage2'`로) → 판을 보고 고치기를 세 번 이상.
5. `python tests/test_baked_room.py`, `python tests/test_pixel_assets.py` 통과.
6. 다 구웠으면 `config.ROOM_ART_THEMES`에 테마를 더한다. 빠진 방이 있으면 테스트가 이름을 알려 준다.
7. `docs/ASSETS.md`(파일·도구·라이선스), `docs/DECISIONS.md`(켠 테마)에 적는다.

테마 이름과 방: `python tools/bake_room.py combos`(테마를 안 적으면 전부). 2026-12-10 기준 70 조합:
cell 23, foundry 22, haze 22(균열방 포함), gold 1, shop 1, boss 1. 황금방·정비방·균열방·고농도 방은 구역 1에 있어도 테마가 달라(gold·shop·haze)
M3a(12-10)부터 cell·foundry·gold·shop·boss를 켰다. haze만 타일.

**M3a에서 배운 것**
- 테마 장면은 `room_foundry`를 복사해 시작해도 된다(gold·shop·boss가 그렇게 만들어졌다: 색 램프·`masonry` 돌 치수·`frameAndPlates` 구획 비율·`roomFeatures` 목록·`near` 채움빛만 바꿈).
- 게임 등 자리(room.json `lamps`)가 없는 테마(공장 등)는 `ownLamps()`로 천장에 직접 매단다. 두 칸보다 길게 매달면 굽기 검사가 '빈 칸이 가려져 있다'로 멈춘다 → 빛 반경을 키운다.
- 예전 배경이 밝은 테마는 방이 묻힌다 → `config.ROOM_BG_VEIL_THEME`에 그 테마의 안개 색·세기.
- 타일 모드의 장식(상자·통·수정, `room.decor`)은 구운 방에서 안 그린다. 테마의 얼굴인 장식(보스방 수정)은 장면이 그린다.
- 테스트(`check_pixels`)가 테마의 `_pc` 배경 파일을 보므로 테마마다 처음 한 번은 `--no-bg` 없이 굽는다.
- 실제 창: `python tools/m3a_shots.py rooms <폴더> <테마> [baked|tiles]`(테마에 맞는 구역으로 뛰어 그 테마로 방을 연다), `devices`, `board`(원래 크기 조각판).
cell·haze를 켠 지금(M3) 황금방·정비방은 타일로, 균열방·고농도 방은 haze 구운 그림으로 그린다.

### haze를 더하며 알게 된 것 (M3, 2026-12-10)
- `--no-bg`만으로는 테스트가 안 끝난다: `check_pixels`가 `backgrounds/far_<테마>_pc.png`·`mid_<테마>_pc.png`가 있기를 요구한다. 처음 한 번은 `bake <테마>`(배경 포함)로 굽고, 고치는 바퀴는 `--no-bg`.
- 실제 창 촬영은 `M2_THEME=<테마> python tools/m2_shots.py rooms …`(구역·템플릿 목록·테마를 그 테마로). `_test_jump`를 손으로 고칠 필요 없다.
- 구운 방에서는 게임이 움직이는 소품(결정·탐조등·사슬)과 벽·천장 장식(decor)을 그리지 않는다. 등 자리는 `.json`의 `lamps`로 넘어오니 장면이 등 몸통(받침·결정·탐조등 집)을 직접 그려야 한다. 안 그리면 빛만 떠 있다.
- 방마다 다른 것의 개수를 `hash2(RS, 1, 작은 수)`로 고르면 방 씨앗끼리 상관이 생겨 여러 방이 같은 값(0개)이 된다. 씨앗을 섞어(`hash2(RS * 3 + 1, 271, 9)`) 쓰고, 최소 1개를 보장한다.
- 구역 장치를 먼저 본다: 구역 3 레이저(빨간 머리·빔)가 천장 밑에 매달리므로 haze 그림에는 빨강을 안 쓰고, 천장 들보 아래가 비어 있게 했다(`shots/review/M3_haze_devices.png`).
- 넓은 평면은 같은 돌 크기가 되풀이되면 단조롭다: 리브로 벽을 나누고 구획마다 돌 크기를 다르게, 넓은 돌면에만 가는 금·2px 곰보.

## 6. 흔한 실패와 고치기

| 증상 | 까닭 | 고치기 |
|---|---|---|
| 스크립트가 아무 말 없이 끝난다 | 스킬 폴더가 연결(junction) 경로라 '직접 실행' 판별이 틀린다 | 도구는 `os.path.realpath`로 실제 경로를 쓴다. 손으로 부를 때도 실제 경로 `C:/Users/<나>/.claude/skills/pixelcore/scripts/...` |
| 검은 그림, 셰이더 링크 오류 | ANGLE D3D11 | `PX_GPU=vulkan` (도구 기본값) |
| `port 8080 serves another folder` | 다른 프로젝트의 서버 | 도구가 테마 포트를 쓴다. 손으로 부를 때 `PX_PORT=<테마 포트>` |
| `찍기 실패` / 한 방에서 shot.mjs가 1로 끝남 | 브라우저가 가끔 첫 그림 전에 끝난다 | 도구가 세 번까지 다시 찍는다. 계속되면 그 방만 `bake <테마> <템플릿>` |
| `벽 칸 (c,r)이 비어 있다` | 장식이 벽을 덮지 않았거나 벽 그림을 빼먹음 | 그 칸의 덩어리 그리기 확인 (`COMPS`, `masonry`) |
| `벽에서 떨어진 빈 칸이 가려져 있다` | 매단 장식이 방 가운데까지 내려옴 | 장식을 벽·천장에서 두 칸 안으로 |
| `발판 그림이 칸마다 그리는 범위를 벗어난다` | 발판 받침이 3칸보다 길다 | 게임은 발판 칸 위 1칸~아래 3칸만 잘라 그린다. 받침을 줄인다 |
| `n색` (256 넘음) | 도구가 256색으로 줄이므로 보통 안 남. 팔레트를 손으로 넘겼을 때 | `PAL`을 줄이거나 `_limit_colors` 확인 |
| `.txt가 구운 그림보다 새롭다` | 템플릿이 바뀜 | `bake <테마> <템플릿>` |
| `굽지 않은 방 [...]` | 켠 테마에 조합이 새로 생김(템플릿·변형 추가) | `bake <테마> <그 템플릿>` |
| `벽에서 떨어진 빈 칸 (c,r)이 가려져 있다` 굴뚝·관이 천장까지 | 바닥 장식이 위로 길게 이어짐 | 천장이 세 칸보다 멀면 짧게 끊는다(공장 용광로 굴뚝) |
| 게임에서 방 옮길 때 끊김 | 큰 PNG를 처음 읽음 (40~140ms, 화면 전환 중) | 지금은 그대로 둔다(전환 페이드 안). 더 줄이려면 이웃 방 미리 읽기 |

## 7. 빛 지도는 뺐다 (PC1 → M2)

PC1은 캐릭터 위에 구운 빛 지도를 곱했다. 효과가 작고, 방마다 파일이 두 배가 되고(`_lm`, `_light`), 큰 방(카메라가 움직이는 방)에서
'배경을 빛 지도만큼 미리 밝힌다'는 가정이 깨졌다. M2에서 파일과 코드를 뺐다. 방의 빛(등 둘레의 밝음)은 구운 그림 안에만 있고,
캐릭터는 게임의 움직이는 빛(`src/light.py`, 주인공 빛 웅덩이·번쩍임)을 받는다. `config.ROOM_LIGHTMAP`은 늘 False.
