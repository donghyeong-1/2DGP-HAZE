# 효과음 참고 조사: 메이플스토리 · 스컬 · 하데스 · 실크송 (W-F, 2026-11-29)

사용자의 말:
> 메이플스토리, 스컬, 하데스, 실크송의 효과음을 참고하여(비슷한 캐릭터가 존재하면 해당 캐릭터의 효과음, 그리고 몬스터들의 효과음)들을 먼저 확인하고 해당 효과음과 비슷하게 제작해서 다시 효과음들을 가지고 온다.

결과 묶음: `assets/sfx_v5/` (생성기 `tools/make_sfx_v5.py` + `tools/sfx_v5/`). 소리 표는 `docs/opus/TASKS.md`의 'W-F'.

## 1. 어떻게 확인했나 (원칙과 한계)

- **참고 게임의 소리 파일은 받지도, 자르지도, 분석용으로 열지도 않았다.** 저작권 문제가 있고, 사용자가 11/29 S4에서 "받은 효과음을 합성해 만들지 말고 직접 바닥부터" 만들라고 했기 때문이다. 확인은 **글로 된 자료**(개발자 인터뷰, 사운드 디자인 글, 위키의 기술 설명, 리뷰의 소리 묘사)로만 했다.
- **한계: 이 네 게임의 소리를 하나하나 묘사한 글은 거의 없다.** 찾은 글이 확인해 준 것은 소리를 만든 방법과 목적(하데스, 실크송), 소리가 어떻게 나뉘어 있는지(메이플스토리), 리뷰가 칭찬한 점(스컬)이다. 개별 캐릭터·몬스터 소리의 '짜임'(앞소리·몸통·꼬리, 음높이, 길이)은 **출처가 묘사한 동작에서 이끌어 낸 내 해석**이다. 아래 표에서 '출처가 말한 것'과 '해석'을 칸으로 나눴다. 해석 칸은 그 게임의 실제 소리를 들어 잰 값이 아니다.
- 그래서 v5는 '같은 소리'를 흉내 낸 것이 아니라, 확인한 **문법**(소리가 맡는 일, 겹 짜는 법, 재료)을 따르고 동작의 짜임을 이 게임 무기·적에 맞춰 코드로 새로 합성한 것이다.

## 2. 글 자료에서 확인한 소리 문법 (출처가 직접 말한 것)

| # | 문법 | 출처가 말한 것 | v5에서 어떻게 썼나 |
|---|---|---|---|
| 1 | 효과음은 행동의 피드백과 상황 인지를 맡고, 손맛을 더한다 | 하데스 오디오 디렉터 대런 코브: 효과음은 플레이어가 한 일에 대한 피드백과 '상황 인지'를 주고, 칼을 휘둘러 해골을 맞히는 느낌을 키운다("Pavlovian delight") [H1] | 맞음·명중·예고처럼 판단에 쓰이는 소리는 첫 순간이 또렷하게(앞 무음 1ms 안). 적 예고는 적마다 다른 음색, 공격 직전으로 갈수록 커진다 |
| 2 | 라이브러리 소리를 겹치고 다듬어 고유하게 만든다. 없으면 직접 만든다 | 하데스 효과음 대부분은 라이브러리 소리를 "layered, tweaked and processed" 했다 [H1] | 한 소리를 여러 겹(앞소리·몸통·무게·꼬리)으로 짠다. 단, 이 게임은 외부 소리를 쓰지 않으므로 겹마다 코드로 합성 |
| 3 | 효과음은 대사·음악을 가리지 않게 섞는다 | 코브: 효과음이 목소리를 방해하지 않게 균형을 맞춘다 [H1] | 소리 종류별 목표 크기 표(v4와 같은 표), 타격이 휘두르기보다 3dB 이상 크다(테스트) |
| 4 | 적마다·공격 종류마다 다른 소리 | 실크송 음악·사운드 담당 크리스토퍼 라킨: 적마다, 공격 종류마다의 고유한 소리를 많이 생각한다 [S1] | 재질 소리 12종을 앞소리는 같게, 몸통만 다르게. 무기마다 휘두르기·타격을 따로 |
| 5 | 폴리(직접 녹음한 생활 소리)가 거의 전부 | 라킨: 실크송 효과음은 "pretty much all foley" [S1]. 할로우 나이트: 셔츠 옷자락으로 점프·착지, 종이로 벌레 날개, 가죽 소파로 삐걱·울림·충격 [S2] | 녹음 대신 그 질감을 코드로: 옷자락(`cloth`), 종이 날갯짓(`paper`), 가죽 삐걱(`leather`)을 움직임·예고·주먹 소리에 겹쳤다 |
| 6 | 충격 뒤에 거품 같은 질감의 꼬리를 깐다 | 할로우 나이트 휘두르기: 충격 폴리 위에 "bubbly textural tail"을 겹쳤다 [S2] | 큰 타격·강화·처치 뒤에 위로 휘는 아주 짧은 사인 방울(`bubbles`, 헤이즈가 흩어지는 결) |
| 7 | 비슷하되 변주가 있어야 한다 | "The sounds have to sound similar, but they have to have variation" [S2] | 자주 나는 소리는 변주 셋(발소리 여섯), 서로 스펙트럼 거리 0.15 넘게(테스트) |
| 8 | 공격자 소리와 맞는 쪽 소리가 따로 있고, 몬스터마다 맞음·죽음 소리를 둔다 | 메이플스토리 소리 파일 구조: 몬스터 ID마다 Damage(맞음)·Die(죽음)·Attack 소리 (개발 도구 문서, 공식 자료 아님) [M1] | 무기 쪽 타격(`impact_*`) + 적 쪽 재질(`hit_*`)을 겹쳐 낸다(이미 v3부터의 구조). v5는 재질마다 몸통을 다시 설계 |
| 9 | 허공에 휘두를 때보다 맞혔을 때가 만족스러워야 한다 | 메이플 공식 게시판 이용자 글: 히어로 '레이징 블로우'가 허공에서는 괜찮은데 사냥할 때(맞힐 때) 소리와의 차이가 크다는 불만 [M2] (이용자 한 명의 의견) | 휘두르기는 바람만, 맞힐 때 앞소리·몸통이 확실히 붙게. 휘두르기는 짧게(0.14~0.30초) |
| 10 | 맞힐 때마다 끝맺는 분명한 소리 | 스컬 리뷰: 손맛의 중심은 타격음, 맞을 때마다 깔끔하게 끝맺는 소리 [K1]. 이펙트가 화면을 가리지 않는다 [K2] | 무기 타격의 꼭대기를 타격 정지(`config.HIT_STOP` 45ms) 안에 두고, 자주 나는 타격의 꼬리를 줄였다(0.13~0.26초) |
| 11 | 겹 짜기: 앞소리 + 몸통 + 낮은 무게, 같은 순간에 맞춘다. 몸통만 바꾸면 재질 변주. 자주 나는 소리의 긴 잔향은 지친다 | 일반 사운드 디자인 글 [G1][G2] | `crack`(앞소리) + 재질 몸통 + `sub`(무게, 50ms 이하) 같은 0초 정렬. 변주가 있는 소리는 잔향 0.6배 |

## 3. 비슷한 캐릭터·몬스터와 소리 짜임

'동작(출처)'은 글 자료가 말한 것, '소리 짜임(해석)'은 그 동작과 2절의 문법에서 이끌어 낸 설계 방향이다(그 게임 소리를 듣고 잰 것이 아니다).

### 3-1. 무기·주인공

| 참고 | 캐릭터·무기 | 동작 (출처) | 소리 짜임 (해석) | 이 게임의 짝 | v5 소리 |
|---|---|---|---|---|---|
| 메이플스토리 | 카데나 (무기: 체인) | '체인 아츠: 스래시' 사슬을 앞으로 채찍처럼 휘둘렀다 내리친다, '체인 아츠: 퍼슈트' 사슬로 발판·적을 붙잡는다, 5차 '퓨리' 셀 수 없는 사슬이 공간을 감는다 [M3] | 앞소리 짧게 → 사슬이 뻗는 바람 + 고리 짤랑(앞쪽에 몰림) → 다 뻗는 순간 채찍 끝 '짝'(2~11kHz, 3ms) → 쇠 몸통이 떨어진다. 붙잡기는 '철컥' 금속 물림. 궁극은 짤랑이 폭포처럼 + 채찍 짝 여럿 | 사슬 휘두르기 3연타·대시 쓸어 당기기·궁극기 | `chain_swing_1~3`, `chain_swing_air`, `chain_sweep`, `chain_reel`, `chain_latch`, `ult_chain_release/volley/pull` |
| 메이플스토리 | 너클 해적·총 해적 (일반 정보) | 주먹·총으로 싸우는 직업이 있다 (이번에 쪽을 열어 확인하지 못함) | 짧고 밝은 첫소리, 연사가 겹쳐도 뭉치지 않는 짧은 길이 | 건틀릿 잽, 쌍권총 연사 | `punch_1/2`, `shot` |
| 하데스 | 말포의 쌍주먹 (Twin Fists) | 빠른 공격 속도, 특수 공격이 올려치기·날아차기, 강화하면 착지 때 땅 찍기 [H2] | 잽은 아주 짧고 마른 압축 바람(0.14초), 셋째 스트레이트만 무겁게. 땅을 찍으면 둘레가 터지는 폭발 겹 | 건틀릿 평타·돌진·점프 차징 착지 | `punch_1~3`, `gauntlet_rush`, `gauntlet_burst`, `charge_land` |
| 하데스 | 아다만트 레일 (총) | 장전이 있다(기본 탄창 12발), 대시 사격이 있다, 유탄 발사 [H3] | 한 발 = 총구 파열 + 중음 퍽(15ms) + 25ms 뒤 노리쇠 딸깍. 장전은 탄창 빠짐 철컥 → 끼움 착 + 노리쇠 찰칵(다시 쏠 수 있음을 알리는 짧고 확실한 소리) | 쌍권총 사격·장전·탄피 | `shot*`, `pistol_reload`, `pistol_reload_done`, `pistol_shell` |
| 하데스 | 신의 축복이 실린 공격 (일반 정보) | 신마다 다른 기운이 공격에 붙는다 (이번에 쪽을 열어 확인하지 못함) | 무기 소리 위에 그 기운의 음색(헤이즈 음 A3 계열 화음)을 겹친다. 단계가 오를수록 음이 오르고 겹이 두꺼워진다 | E 강화 1·2·3단계 | `swing_enh*`, `impact_enh*`, `enhance_*` |
| 스컬 | 파이터 (전설, 힘) | '뉴클리어 펀치' 건틀릿을 모았다가 훅을 날린다, 바꾸기 기술 '드래곤 킥' 공중제비 차기 [K3] | 모으기 = 가죽 쥐는 삐걱 + 오르는 낮은 기운(남은 시간을 음높이로). 가득 차면 밝은 반짝. 놓으면 기운이 터지며 큰 주먹 | 공통 차징·건틀릿 차징·궁극기 모으기와 강펀치 | `charge_start`, `charge_full`, `charge_gauntlet`, `ult_gauntlet_gather`, `ult_gauntlet_punch` |
| 스컬 | 미노타우로스 (희귀, 힘) | 바꾸기 기술 '황소 어퍼컷': 앞으로 나가며 올려친다 [K3] | 박차는 쿵 + 몸째 날아가는 넓은 바람 | 건틀릿 돌진 | `gauntlet_rush`, `ult_gauntlet_rush` |
| 스컬 | 사무라이 (고유, 속도) | '일섬': 앞으로 나가며 베고 칼집에 넣는다 [K3] | 빠르고 높은 쓸림(꼭대기가 앞쪽 22%) + 실처럼 가는 쉬익 | 철파이프 대시 베기, 쌍권총 관통 일섬 | `swing_dash`, `shot_rail` |
| 스컬 | 전사 (희귀, 힘) | '태클' 돌진, '월롭' 그레이트소드를 들고 뛰어올라 내려친다 [K3] | 들어 올리는 느린 바람(꼭대기 70%) → 내려치는 쾅 + 돌 파편 | 철파이프 지상 차징(들어 올림 → 내려찍기) | `charge_pipe`, `charge_pipe_smash` |
| 실크송 | 호넷 (바늘·실) | 바늘로 물체를 집어 튕긴다 [S3]. 그 밖의 기술은 위키를 열지 못했다(403) | 실이 공기를 가르는 좁은 띠 쓸림(`thread`), 몸을 돌리는 옷자락, 아래로 꽂히는 바람 | 사슬 갈고리, 점프 차징 낙하, 공중 베기 | `chain_throw*`, `charge_dive`, `swing_air` |
| 할로우 나이트·실크송 | 주인공 움직임 | 셔츠 옷자락으로 점프·착지 [S2] | 발 구름 툭 + 옷자락 펄럭임(결이 떨리는 잡음 띠) | 점프·2단 점프·착지·대시·발소리 | `jump`, `double_jump`, `land`, `dash`, `step` |

### 3-2. 몬스터·보스

| 참고 | 적 | 출처가 말한 것 | 소리 짜임 (해석) | 이 게임의 짝 | v5 소리 |
|---|---|---|---|---|---|
| 메이플스토리 | 몬스터 공통 | 몬스터마다 맞음·죽음·공격 소리가 따로 [M1] | 같은 앞소리 + 몸마다 다른 몸통. 작은 몬스터는 높고 짧게 | 죄수·사냥개·쥐·간수·드론·결정 | `hit_flesh`, `hit_beast`, `hit_small`, `hit_armor`, `hit_mech`, `hit_crystal` |
| 할로우 나이트·실크송 | 날벌레형 | 날개 소리는 종이를 마이크 앞에서 흔들어 녹음, 날벌레의 날갯짓 반복음에 같은 종이 한 장 [S1][S2] | 종이 날갯짓 = 짧은 잡음 펄럭임이 초당 30~60번, 공격 직전에 빨라진다 | 드론·감시 눈 예고 | `windup_drone` |
| 할로우 나이트 | 유령형·살덩이 보스 (일반 정보) | (이번에 쪽을 열어 확인하지 못함) | 유령 = 숨결 쓸기 + 낮은 '우' 떨림 + 흩어지는 방울. 살덩이 = 젖고 낮은 퍽 + 끈적한 방울 | 망령·보호막, 심장 | `hit_ethereal`, `hit_organic` |
| 하데스 | 짐승형·방패형 적 (일반 정보) | (이번에 쪽을 열어 확인하지 못함) | 짐승은 덤비기 직전 낮은 으르렁, 맞으면 짧은 깽. 방패·갑옷은 쇠판 쨍 + 갑옷 삐걱 예고 | 사냥개·쥐, 간수·문지기·결정 기사 | `windup_hound`, `hit_beast`, `windup_guard`, `hit_armor` |
| 하데스 | 함정 (일반 정보) | 함정이 적도 다치게 할 수 있다 (이번에 쪽을 열어 확인하지 못함) | 함정마다 제 소리(가시 칙, 증기 쉬익·지글, 레이저 지직·삐)를 맞는 쪽 재질 소리 위에 겹친다 | W-E 적 함정 피해 | `enemy_trap_spike/vent/laser` |
| 하데스 | 보스 (일반 정보) | (이번에 쪽을 열어 확인하지 못함) | 보스는 고유한 음색을 유지(바꾸면 익힌 신호가 흐려진다) | 아크·크래셔 | v4 그대로(`ark_*`, `overload`) |

## 4. 이 게임의 소리 이름과 참고 짝짓기 (요약)

| 계열 | v5 소리 | 주로 따른 참고 | 핵심 |
|---|---|---|---|
| 철파이프 휘두르기·타격 | `swing*`, `impact_pipe*`, `impact_enh*`, `pipe_enh2_blur`, `charge_pipe*` | 하데스 둔기·창의 무게, 메이플의 짧고 밝은 첫소리, 스컬 전사 | 휘두르기 0.20~0.30초 + 옷자락, 타격은 앞소리·퍽·쇠 울림·짧은 쿵 |
| 건틀릿 | `punch_1~3`, `impact_gauntlet`, `gauntlet_*`, `charge_gauntlet`, `ult_gauntlet_*` | 하데스 쌍주먹, 스컬 파이터·미노타우로스 | 잽은 짧고 마름, 모으기는 오르는 음, 강펀치·벽은 크게 |
| 쌍권총 | `shot*`, `shot_rail`, `pistol_reload*`, `pistol_shell`, `charge_pistol`, `charge_land_pistol`, `ult_ki_shot` | 하데스 아다만트 레일, 스컬 사무라이(일섬) | 한 발에 노리쇠 딸깍, 장전은 철컥 → 착·찰칵, 탄피는 아주 작게 |
| 사슬 | `chain_swing_*`, `chain_sweep`, `chain_reel`, `chain_throw*`, `chain_latch*`, `chain_clash`, `charge_chain`, `ult_chain_*` | 메이플 카데나, 실크송 호넷의 실 | 뻗는 바람 → 채찍 짝 → 쇠 몸통, 끌어당김은 좌르륵 |
| 공통 차징 | `charge_start`, `charge_full`, `charge_dive`, `charge_land` | 스컬 파이터, 하데스 | 차오름(0.55초 안에 줄어듦) → 가득 참 두 음 → 낙하 바람 → 착지 쾅 |
| 재질·함정 | `hit_*`, `enemy_hit`, `enemy_trap_*` | 메이플 몬스터별 맞음 소리, 할로우 나이트 폴리 | 앞소리 같게, 몸통만 다르게 |
| 움직임·맞음 | `dash`, `jump`, `double_jump`, `land`, `step`, `hit` | 실크송·할로우 나이트 옷자락 폴리, 하데스 대시 | 옷자락 질감 |
| 적 예고·처치 | `windup_*`, `enemy_die`, `kill_streak_*`, `kill_last` | 하데스(상황 인지), 메이플(처치가 이어질수록 오른다), 실크송 종이 날개 | 적마다 다른 음색, 끝이 가장 크다 |
| 보상·구슬 | `pickup`, `absorb_*`, `orb_absorb`, `enhance*` | 메이플(줍기는 짧고 밝은 두 음), 할로우 나이트(모으는 맑은 소리) | 헤이즈 음계의 짧은 벨 |
| v4 그대로 | 메뉴 6, 환경음 4, 아크 6, 게이지 신호 7, 사망·물약·드론 불길·궁극기 시전·마무리 5종, 투척 5 (모두 37종) | — | 바꿀 까닭이 적거나 익힌 신호라서 (`tools/sfx_v5/flow.py`에 까닭) |

## 5. 출처

쪽을 직접 열어 읽은 것은 '읽음', 검색 결과 요약으로만 본 것은 '검색 요약'으로 적는다.

- [H1] Gameplay.co, "The Sound of Hades" (대런 코브): https://gameplay.co/hades-game-music-sound-design-darren-korb-supergiant-games/ (읽음)
- [H1b] RPG Site, Supergiant Games 인터뷰 (그렉 카사빈: 코브가 효과음을 모두 만든다): https://www.rpgsite.net/interview/20348-supergiant-games-interview-2026-greg-kasavin-darren-korb-hades-2-ending-music-future-coffee (검색 요약)
- [H2] GamesRadar·TechRaptor 등 하데스 쌍주먹 설명: https://techraptor.net/gaming/guides/hades-twin-fists-build-guide , https://www.pcgamer.com/hades-review (검색 요약)
- [H3] Hades Wiki(Fextralife) 아다만트 레일, TechRaptor 레일 빌드: https://hades.wiki.fextralife.com/Exagryph,+the+Adamant+Rail , https://techraptor.net/gaming/guides/hades-adamant-rail-build-guide (검색 요약)
- [S1] Bandcamp Daily, "Christopher Larkin Doesn't Just Score Video Games, He Creates Worlds" (2025-11-10): https://daily.bandcamp.com/features/christopher-larkin-hollow-knight-silksong-interview (읽음)
- [S2] Krotos, "Foley Teacher: Hollow Knight sound effects" : https://www.krotosaudio.com/foley-teacher-hollow-knight-sound-effects-reformer-pro/ (읽음, 플러그인 홍보 글이라 제3자 영상을 옮긴 내용)
- [S2b] Team Cherry 블로그 (오디오 담당이 한 사람): https://www.teamcherry.com.au/blog/composers-sound-designers-hollow-knights-getting-aural (읽음, 효과음 세부 없음)
- [S3] SVG, "The Untold Truth Of Hollow Knight: Silksong's Pharloom" (Edge 기사 인용: 바늘로 물체를 집어 튕긴다): https://svg.com/353971/how-hollow-knight-silksongs-world-differs-from-the-original-game/ (검색 요약). 호넷 기술 위키 https://hollowknight.wiki/w/Playable_Hornet 은 열리지 않았다(403)
- [M1] MapleStory 소리 파일 구조(Sound.wz/Mob.img의 몬스터별 Damage·Die·Attack): https://skillsmp.com/ar/creators/mujykun/mapleclaude/claude-skills-wz-audio-bind (검색 요약, 개발 도구 문서로 공식 자료가 아니고 GMS v95 기준)
- [M2] 메이플스토리 공식 자유게시판, 히어로 레이징 블로우 타격음 글(2024-02): https://maplestory.nexon.com/Community/N23Free/406163 (검색 요약, 이용자 한 명의 의견)
- [M3] MapleStory Wiki 카데나 기술, ayumilove 카데나 가이드: https://maplestorywiki.net/w/Cadena/Skills , https://ayumilove.net/maplestory-cadena-skill-build-guide/ (검색 요약)
- [K1] GameGeeker 스컬 리뷰: https://gamegeeker.com/games/skul-the-hero-slayer/review?market=US (검색 요약)
- [K2] God is a Geek 스컬 리뷰: https://godisageek.com/reviews/skul-the-hero-slayer-review/ , TapTap 리뷰 https://www.taptap.io/post/9190482 (검색 요약)
- [K3] GamePretty, "Skul The Hero Slayer: All Skulls List": https://gamepretty.com/skul-the-hero-slayer-all-skulls-list-how-to-find/ (읽음. 뒷부분은 요약으로 읽어 일부 확인이 약하다, 2021년 글)
- [G1] Violet Recording, "How to Make Impact and Hit Sounds": https://violetrecording.com/how-to-make-impact-sounds/ (검색 요약)
- [G2] SFX Engine, "Impact sound effect": https://sfxengine.com/blog/impact-sound-effect , Splice 무기 소리 설계 https://splice.com/blog/?p=16617 (검색 요약)
