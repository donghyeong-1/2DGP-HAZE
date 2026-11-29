# X3 쌍권총 참고 조사 (2026-11-29, Orca 작업 에이전트 Claude Code)

사용자 (11/29 두 번째):
> 5. 권총 궁극기도 제대로 반영안됨. 아직도 파이프 궁극기를 가져다 쓴 수준
> 추가로 궁극기 4무기 모두 메이플스토리 모든 캐릭터의 하이퍼스킬, 5차스킬을 참고하여 제작하길 바람.
> 참고하라는 것들 진짜로 검색해서 참고해서 제작할 것.

처음 요청(11/29 첫 번째)의 "다른 총 발사하는 2d게임을 분석하여 적용바람. 타격감 있게"도 이 문서에서 다룬다.

**읽는 법**: 아래 자료는 웹 검색으로 찾고 페이지를 실제로 열어 읽었다. 가져온 것은 **동작과 연출의 문법**(몇 단계인지, 어디서 멈추고 번쩍이는지, 무엇이 어디로 퍼지는지)뿐이다.
메이플스토리의 그림·소리·이름·문구는 가져오지 않았다. 우리 기술 이름 '기탄 포격'과 모든 그림(`tools/make_fx2.py`의 코드 그림)은 새로 만들었다.
나무위키·maplestorywiki 문서는 매우 길어서 페이지를 읽는 도구가 앞부분만 그대로 주고 뒷부분(하이퍼·5차 절)은 요약으로 주었다. 아래 '페이지가 말하는 것'은 그 요약을 포함하므로 수치를 인용할 때는 원문을 다시 확인할 것.

## 1. 메이플스토리 총 계열 하이퍼·5차(·6차) 스킬

총·포를 쓰는 해적 계열 다섯 직업(캡틴·메카닉·엔젤릭버스터·블래스터·캐논슈터)을 골랐다. 실제로 읽은 페이지:

| # | 자료 (링크) | 읽은 기술 | 페이지가 말하는 연출 (요지) |
|---|---|---|---|
| M1 | [나무위키 캡틴(메이플스토리)/스킬](https://namu.wiki/w/%EC%BA%A1%ED%8B%B4(%EB%A9%94%EC%9D%B4%ED%94%8C%EC%8A%A4%ED%86%A0%EB%A6%AC)/%EC%8A%A4%ED%82%AC) | 불릿 파티(5차) | 키다운으로 시작하는 지속 난사. 밀려나지 않고 받는 피해가 줄어든다. 마무리 타격 없음 |
| | | 데드아이(5차) | **조준한 뒤 사격**. 시전 중 2초 무적. 조준 정확도에 따라 피해가 커진다 |
| | | 노틸러스 어썰트(5차) | **2단계**: 선체 돌진으로 약점을 만든 뒤 일제 사격. 시전 중 무적 |
| | | 데스 트리거(5차) | 탄환 7발이 적 사이를 튕긴다 |
| M2 | [maplestorywiki.net Corsair/Skills](https://maplestorywiki.net/w/Corsair/Skills) | Target Lock | "Locks onto your targets, then draws your gun and fires upon them in rapid succession." 15타, 시전 중 무적 |
| | | Death Trigger | "Fire a volley of penetrating, pinpoint-accurate shots." 관통하는 정밀 사격 |
| | | Bullet Barrage | "Wildly fire your gun in all directions." 넉백 면역 |
| | | Rapid Fire(4차) | "Hold down the skill key to keep shooting." 키다운 사격의 기본형 |
| M3 | [나무위키 메카닉(메이플스토리)/스킬](https://namu.wiki/w/%EB%A9%94%EC%B9%B4%EB%8B%89(%EB%A9%94%EC%9D%B4%ED%94%8C%EC%8A%A4%ED%86%A0%EB%A6%AC)/%EC%8A%A4%ED%82%AC) | 메탈아머 전탄발사(5차) | 전방 요새, 최대 15명 13회 |
| | | 그라운드 제로(6차) | 2단계: 컷신 공격(지진 → 폭발) 뒤 대규모 폭격. 시전 중 무적 |
| M4 | [maplestorywiki.net Mechanic/Skills](https://maplestorywiki.net/w/Mechanic/Skills) | Full Metal Barrage | "fire every single one of your bullets at once." 키다운 최대 8초, **"Invincible while casting, but cannot move or change direction."** |
| | | Giant Robot SG-88(4차) | 평타 키로 피해를 모아(최대 2배) 증폭, 시전 중 무적 |
| M5 | [나무위키 엔젤릭버스터/스킬](https://namu.wiki/w/%EC%97%94%EC%A0%A4%EB%A6%AD%EB%B2%84%EC%8A%A4%ED%84%B0/%EC%8A%A4%ED%82%AC) | 마스코트 패밀리어(5차) | 키다운 최대 1.8초 전방 브레스, **키다운이 끝나면 폭발 7회가 마무리** |
| | | 그랜드 피날레(6차) | 2단계(음파 → 축포), 시전 중 무적 |
| | | 에너지 버스트(5차) | 화면 광범위 폭발 15회 |
| M6 | [maplestorywiki.net Angelic_Buster/Skills](https://maplestorywiki.net/w/Angelic_Buster/Skills) | Sparkle Burst | "Gathers the love of all ..., **amplifying the energy of the relic and detonating it**." 모으기 → 증폭 → 폭발 |
| | | Soul Resonance(4차) | "Hold down the key to continuously attack ... Hold for at least 8 sec to make a final blow" 누르는 동안 연타 → 마지막 한 방 |
| | | Supreme Supernova(하이퍼) | "energy orb that emits the power ... in all directions" |
| M7 | [나무위키 블래스터(메이플스토리)/스킬](https://namu.wiki/w/%EB%B8%94%EB%9E%98%EC%8A%A4%ED%84%B0(%EB%A9%94%EC%9D%B4%ED%94%8C%EC%8A%A4%ED%86%A0%EB%A6%AC)/%EC%8A%A4%ED%82%AC) | 버닝 브레이커(5차) | **3단계: 준비 → 돌진 → 폭발**. 준비·돌진 중 무적, 키다운이 끝나면 폭발이 마무리 |
| | | 하이퍼 매그넘 펀치(하이퍼) | 차지 3단계(최대 4초) → 전방 돌진 → 충격파가 마무리 |
| M8 | [maplestorywiki.net Blaster/Skills](https://maplestorywiki.net/w/Blaster/Skills) | Hyper Magnum Punch | "Rush forward with a powerful punch to cause a colossal explosion." "Hold down the skill key to charge." |
| M9 | [나무위키 캐논슈터/스킬](https://namu.wiki/w/%EC%BA%90%EB%85%BC%EC%8A%88%ED%84%B0/%EC%8A%A4%ED%82%AC) | ICBM(5차) | **준비 → 곡사 발사 → 타격 → 폭발 → 오염 지대** |
| | | 빅 휴즈 기간틱 캐논볼(5차) | "매우 거대한 포탄을 발사한다." 저장한 포탄 일괄 발사 |
| M10 | [maplestorywiki.net Cannoneer/Skills](https://maplestorywiki.net/w/Cannoneer/Skills) | Anchors Aweigh(4차) | 적을 끌어당기는 닻이 **끝날 때 터진다**(지연 폭발 마무리) |
| | | Rolling Rainbow(하이퍼) | 캐논 셋을 세워 전방에 집중 포화 |
| (참고 낮음) | [인벤 캡틴 딜 사이클 글](https://www.inven.co.kr/board/maple/2298/222545) | 데스 트리거·헤드 샷 | 연출 설명 없음 (쓰는 순서만) |

### 연출 문법으로 뽑은 것
1. **조준을 먼저 보여 주고 쏜다** (데드아이, Target Lock): 고정 → 사격.
2. **제자리 키다운 난사, 움직이지 않고 무적** (Full Metal Barrage "cannot move", 불릿 파티 "밀려나지 않음", Rapid Fire).
3. **연타가 끝나면 마지막 큰 한 방** (Soul Resonance final blow, 마스코트 패밀리어 키다운 끝 폭발, 버닝 브레이커 폭발).
4. **모았다가 증폭해 쏜다** (Sparkle Burst 'amplify and detonate', Giant Robot 피해 모으기, 빅 휴즈 기간틱 캐논볼 '거대한 포탄').
5. **먼저 표시하고 나중에 터뜨린다** (노틸러스 어썰트 '약점을 만든 뒤 일제 사격', Anchors Aweigh 끝날 때 폭발).
6. **꿰뚫는 정밀 사격** (Death Trigger 'penetrating, pinpoint-accurate').
7. 큰 기술은 **2~3단계 이상**으로 나뉘고 단계마다 화면이 바뀐다 (노틸러스 어썰트·그랜드 피날레·그라운드 제로·버닝 브레이커·ICBM).

### 우리 궁극기 '기탄 포격'의 단계로 옮긴 것
| 우리 단계 (시각) | 무엇이 보이나 | 가져온 문법 | 자료 |
|---|---|---|---|
| 1. 조준 고정 (0~0.3초) | 제자리에서 두 총을 들고 마우스 쪽으로 민트 점선 조준선이 벽까지 흐른다. 배경이 어두운 청록으로 깔린다. 아직 쏘지 않는다 | 조준을 먼저 보여 준다 | M1 데드아이, M2 Target Lock |
| 2. 난사 (0.3~1.25초) | 두 총을 번갈아 16발, 간격이 0.085 → 0.042초로 **점점 빨라진다**. 굵은 기 탄(bullet-ki-xl)과 짧은 빛줄기, 쏠 때마다 총구 블러, 빨라질수록 킥·흔들림이 커진다. 마우스를 돌리면 따라간다. 제자리·무적 | 제자리 키다운 난사 (처음 요청의 "제자리에서 마우스 방향으로 난사, 쏠 때마다 총구 블러, 에너지 기")| M4 Full Metal Barrage, M1 불릿 파티, M2 Rapid Fire |
| 2'. 씨앗 박기 | 맞은 적 둘레에 민트 기운 덩이(ki-seed)가 맞은 수만큼(최대 4) 돈다 | 먼저 표시하고 나중에 터뜨린다 | M1 노틸러스 어썰트, M10 Anchors Aweigh |
| 3. 모으기 (0.22초) | 두 총구로 기운이 빨려 들고(ki-gather) 조준선이 굵고 하얘진다 | 모았다가 증폭 | M6 Sparkle Burst, M4 Giant Robot |
| 4. 기탄포 | 두 총을 모은 큰 기 탄(ki-lance: 앞머리 충격파 + 꼬리를 따라 흐르는 고리)이 **화면을 가로질러** 날아가고 굵은 빛줄기가 남는다. 큰 총구 블러·굴절·킥 22px, 잠깐 느려진다(0.28초, x0.4). 닿은 적 모두 꿰뚫어 씨앗을 박는다 | 거대한 한 발, 꿰뚫는 정밀 사격 | M9 빅 휴즈 기간틱 캐논볼, M2 Death Trigger |
| 5. 연쇄 폭발 | 기탄포가 벽에서 터진 뒤, 씨앗이 박힌 적이 **가까운 순서로 0.07초마다 하나씩** 터진다(헤이즈 폭발·방사선·굴절). 마지막에 광역 폭발 | 연타가 끝나면 마지막 큰 한 방, 표시한 것을 터뜨린다 | M5 마스코트 패밀리어, M7 버닝 브레이커, M1 노틸러스 어썰트 |

**철파이프 궁극기와 다른 점**: 철파이프 '안개 난무'는 적 사이를 순간이동하며 베고 끝에 공통 마무리 `FinisherCut`(화면을 가로로 가르는 흰 빛줄기·검은 띠·주인공 흰 실루엣·적 검은 실루엣·진한 원반)이 나온다.
'기탄 포격'은 FinisherCut을 부르지 않고(테스트 `test_pistol_ultimate_has_its_own_finale_not_the_pipe_finisher`), 시전 순간의 공통 연출(주인공 둘레 블러·푸른 어둠·시전 고리)도 쓰지 않는다.
마무리는 '조준선 방향으로 화면을 가로지르는 기탄포'와 '적마다 차례로 터지는 씨앗'이다. 나란히 본 비교판: `shots/review/X3_pistols_vs_pipe.png`.

## 2. 총을 쓰는 2D 게임의 사격 손맛 ("다른 총 발사하는 2d게임을 분석하여 적용")

| # | 자료 (링크) | 읽은 것 |
|---|---|---|
| G1 | Tom Armitage, ["Making Game 'Feel'" (infovore.org, 2013)](https://infovore.org/tag/feel/) | Vlambeer Jan Willem Nijman이 말한 **Nuclear Throne 권총의 수치**: 320x240·30fps에서 탄 속도 16px/프레임, 흩어짐 0~4도, 조준 반대로 카메라 6px 킥 + 흔들림 4(빨리 줄어듦), 총 그림이 뒤로 2 밀렸다 빠르게 돌아옴, 탄피 2~4px/프레임(조준 방향 +100~150도), 탄의 첫 프레임은 원(값싼 총구 섬광), 명중: 적 3px/프레임 밀림·흰 1프레임 + 아픈 자세 2프레임, 명중마다 10~20ms 멈춤 |
| G2 | Alex Wawro, ["Vlambeer co-founder shares advice on building better action games" (Game Developer, 2014)](https://gamedeveloper.com/design/vlambeer-co-founder-shares-advice-on-building-better-action-games) | 'The Art of Screenshake' 요약: 밋밋한 횡스크롤 슈터에 작은 손질 30가지. 쏜 반대쪽으로 화면을 살짝 민다 |
| G3 | Shamus Young, ["Project Good Robot 12: Feedback Channels" (2013)](https://www.shamusyoung.com/twentysidedtale/?p=21026) | 한 발에 '느낌 통로'를 최대한 많이: 총소리, 위로 화면 킥, 총이 뒤로 튐, 장치 움직임, 탄피, 총구 섬광, **탄흔**, 맞은 면의 입자, 물체 밀림, 적 움찔, 명중음, 충돌음(약 12개). "총이 약하다"는 말은 대개 이 통로가 비었다는 뜻 |
| G4 | Dave Strachan, ["Analysis of Screenshake Types" (davetech.co.uk)](https://www.davetech.co.uk/gamedevscreenshake) | 흔들림은 공격 방향에서 시작(힘이 카메라로 옮겨 간 듯), 밀었다 탄성 있게 돌아오기(가장 많이 씀), 자주 나는 흔들림은 짧게 끊어서, 쏠 때 짧은 줌아웃, 화면 멈춤 약 100ms(입력은 모아 둔다), HUD는 흔들지 않는다 |
| G5 | Adrian Chmielarz, ["Making a Gun Come to Life" (The Astronauts, 2019)](https://www.theastronauts.com/2019/03/making-gun-come-to-life/) | 3D지만 반동의 문법: 쏠 때 작은 흔들림 + 위로 킥, 연사에서는 가로 반동이 먼저 돌아온다, 총구 연기·명중 연기를 구별되게 |
| G6 | sparepartsstudio, ["Game feel effects that stack ..." (Godot Forum, 2026)](https://forum.godotengine.org/t/game-feel-effects-that-stack-without-fighting-your-code-trauma-shake-real-time-hit-stop-and-apply-the-difference/146379) | 트라우마 흔들림(trauma² x 최대치, 작은 타격은 작게), 멈춤은 실제 시간으로, 겹친 멈춤은 가장 느린 것, 한 프레임에 시작하는 흔들림·멈춤 수를 제한 |
| (실패) | dkliao.itch.io 'The Art of Screenshake' 재현 개발 글(404), gamejuice.pages.dev(빈 페이지), gamedev.stackexchange(읽기 차단), YouTube 강연 페이지(자막·설명 없음) | 참고로 치지 않는다 |

### 지금 게임과 비교 (W-C 뒤 → X3)
| 기법 | 자료 | W-C 뒤 (main 6a1e8de) | X3 |
|---|---|---|---|
| 조준 반대쪽 카메라 킥 | G1(6px @240p), G2, G4 | 매 발 3px (1080p에서 거의 안 보인다: 화면 높이의 0.3%, Nuclear Throne은 2.5%) | **7px** (`PISTOL_KICK`). 자주 쏘는 무기라 그 이상은 두지 않았다. 궁극기 난사는 7 → 11px로 커진다 |
| 작은 흔들림, 빨리 줄어듦 | G1, G4, G6 | 매 발 trauma 0.04 (트라우마 제곱) | 그대로 |
| 총·몸이 뒤로 튐 | G1(2), G3 | 몸 그림 2px 0.05초 | 그대로 |
| 탄피 | G1, G3 | 매 발 | 그대로 |
| 총구 섬광(첫 프레임) | G1, G3 | 32방향 구운 섬광 | 그대로 |
| 명중 멈춤 10~20ms | G1, G4 | HIT_STOP 0.045 x 0.25 x 무기 배율 ≈ 11ms | 그대로 (맞다) |
| 적 밀림·흰 번쩍·움찔 | G1, G3 | 있음(`_hit`) | 그대로 |
| **탄흔·맞은 면의 불꽃 (영속성)** | G3, G2('permanence') | 벽에 맞으면 작은 빛만 | **벽에 맞은 자리에 작은 불꽃(hit-fade) + 3초 남는 탄흔**(`BulletHole`, 갓 맞은 0.35초는 빨갛게 식는다, 한 번에 40개) |
| 흩어짐 0~4도 | G1 | 노멀 0도 | 그대로 둠: 사용자 요청 "마우스 방향으로 총알이 제대로 발사"가 먼저. 각성·위험 구간은 이미 부채꼴 |
| 쏠 때 줌아웃 | G4 | 없음 | 넣지 않음 (pico2d 확대는 픽셀 규칙 '확대 금지'와 맞지 않는다) |
| HUD는 흔들지 않는다 | G4 | 확인 못 함 | 이번 범위 밖 |
| 소리 겹치기 | G3 | W-F v5에서 | 그대로 |

## 3. 처음 요청 다섯 줄 확인 (지금 main, 실제 창)
| 처음 요청 줄 | 지금 화면에서 보이나 | 증거 그림 | 이번에 한 것 |
|---|---|---|---|
| 2차 강화: 총구 블러 + 매우 빠르게 끝까지 + 흔들림 | 보인다: 금색 총구 블러·굴절, 탄이 한두 프레임 만에 화면 끝, 빛줄기, 임팩트 프레임 | `shots/review/X3_pistols_rail_seq.png` | 그대로 |
| 다른 2D 총 게임 분석, 타격감 | 섬광·탄피·몸 반동·명중 멈춤은 있었다. 카메라 킥이 1080 화면에서 3px라 약했고, 벽에 맞은 자리에 남는 것이 없었다 | `shots/review/X3_pistols_shot_seq.png` | 위 2절: 킥 7px, 탄흔·벽 불꽃 |
| 궁극기: 제자리 마우스 방향 난사, 쏠 때마다 총구 블러, 에너지 기 | W-C의 난사는 있었으나 마무리·시전이 철파이프와 같은 공통 연출 | `X3_pistols_ult_seq.png`, `X3_pistols_vs_pipe.png`, `X3_pistols_ult_up.png` | 1절: '기탄 포격' 다섯 단계로 다시 |
| 장전 14발·장전 키·대시로 장전 생략 | 보인다: 14발 뒤 HUD '장전' 막대, 저스트 대시 장전 순간 머리 위 '장전' | `X3_pistols_reload.png` | 그대로 (테스트 `test_pistol_wc.py`) |
| 마우스 방향으로 총알이 제대로 안 나감 | 평타는 여덟 방향 모두 총구 → 조준점. **차징 한 발(W-A)은 아직 몸 기준 방향**이라 옆 겨눔이면 조준점보다 위로 지나갔다 | `X3_pistols_aim.png` | 차징 한 발도 총구 → 조준점(`Pistols.charge_attack`, 테스트) |
