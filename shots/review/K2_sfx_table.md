# K2 새 동작 효과음 수치 (tools/review_sfx_k2.py)

재생 크기 = 가장 큰 50ms RMS(dBFS) + 묶음 배율(SFX_V5_LEVEL). 앞 = 최대값의 3%를 처음 넘는 시각(ms).
밝기 = 스펙트럼 중심(Hz), 저음 = 200Hz 아래 에너지 비율. 아무도 귀로 듣지 않았다.

| 이름 | 종류 | 변주 | 길이 | 재생 크기 | 앞(ms) | 밝기 | 저음 | v1 그 자리 | W-F v5 그 자리 |
|---|---|---|---|---|---|---|---|---|---|
| **사슬 평타: 채찍 1·2타·점프, 땅에 튕김, 3타 회오리와 조임** | | | | | | | | | |
| chain_swing_1 | chain | 3 | 0.26 | -13.1 | 0.02 | 3287 | 0.00 | chain_throw | K2 전 파일 |
| chain_crack | chain | 3 | 0.12 | -10.2 | 0.02 | 2423 | 0.00 | 조용 | 조용 |
| chain_swing_2 | chain | 3 | 0.26 | -13.1 | 0.07 | 3377 | 0.00 | chain_throw | K2 전 파일 |
| chain_swing_air | chain | 1 | 0.28 | -13.1 | 0.18 | 2991 | 0.00 | chain_throw | K2 전 파일 |
| chain_crack_ground | chain | 1 | 0.30 | -9.1 | 0.02 | 1092 | 0.62 | 조용 | 조용 |
| chain_swing_3 | chain | 1 | 0.44 | -11.6 | 0.16 | 1175 | 0.52 | chain_throw | K2 전 파일 |
| chain_cinch | chain | 1 | 0.34 | -8.1 | 0.02 | 533 | 0.40 | chain_latch | chain_latch |
| **사슬 차징 serpent·찍기 균열 사슬·처형·궁극기 새 단계** | | | | | | | | | |
| chain_serpent | chain | 1 | 0.62 | -9.1 | 0.09 | 2124 | 0.09 | chain_throw_enhanced | charge_chain |
| chain_bite | chain | 1 | 0.24 | -8.1 | 0.05 | 1472 | 0.26 | chain_clash | chain_clash |
| chain_squeeze | chain | 1 | 0.40 | -7.6 | 0.09 | 610 | 0.28 | chain_latch | chain_latch |
| chain_quake | chain | 1 | 0.60 | -7.1 | 0.14 | 1236 | 0.53 | chain_clash | chain_clash |
| exec_chain_wrap | chain | 1 | 0.30 | -10.1 | 0.32 | 3189 | 0.00 | swing_critical | swing_critical |
| exec_chain_cinch | chain | 1 | 0.46 | -6.6 | 0.02 | 573 | 0.14 | chain_clash | chain_clash |
| ult_chain_unbind | chain | 1 | 0.26 | -10.1 | 0.23 | 1757 | 0.00 | 조용 | 조용 |
| ult_chain_pull | boss | 1 | 0.44 | -6.6 | 0.09 | 2566 | 0.06 | chain_clash | K2 전 파일 |
| ult_chain_gather | boss | 1 | 0.56 | -6.1 | 0.02 | 496 | 0.50 | chain_clash | chain_clash |
| **대시 표식 1·2·3과 무기별 처형(대시 3타)** | | | | | | | | | |
| mark_1 | accent | 1 | 0.26 | -16.1 | 0.05 | 1669 | 0.00 | 조용 | 조용 |
| mark_2 | accent | 1 | 0.26 | -15.1 | 0.05 | 2134 | 0.00 | 조용 | 조용 |
| mark_3 | accent | 1 | 0.34 | -13.1 | 0.07 | 2525 | 0.16 | 조용 | 조용 |
| exec_start | accent | 1 | 0.30 | -11.1 | 0.09 | 4112 | 0.00 | swing_critical | swing_critical |
| exec_pipe_clang | impact | 1 | 0.56 | -5.1 | 0.02 | 1026 | 0.08 | impact_pipe_heavy | impact_pipe_heavy |
| exec_pistol_seeds | shot | 1 | 0.30 | -11.1 | 0.14 | 2258 | 0.01 | swing_critical | swing_critical |
| exec_pistol_pop | impact | 1 | 0.70 | -5.6 | 0.07 | 219 | 0.91 | 조용 | 조용 |
| exec_gauntlet_pulse | gauge | 1 | 0.30 | -10.1 | 0.25 | 300 | 0.91 | swing_critical | swing_critical |
| exec_gauntlet_uppercut | impact | 1 | 0.66 | -5.1 | 0.05 | 1127 | 0.45 | 조용 | 조용 |
| **철파이프 찍기 균열·궁극기 경로 빛줄기** | | | | | | | | | |
| charge_land_pipe | impact | 1 | 0.55 | -8.1 | 0.07 | 2051 | 0.15 | 조용 | 조용 |
| pipe_ult_blink | boss | 3 | 0.30 | -8.6 | 0.05 | 1668 | 0.69 | ult_hit | ult_hit |
| pipe_ult_surge | boss | 1 | 0.50 | -9.1 | 0.07 | 3871 | 0.00 | 조용 | 조용 |
| **쌍권총 찍기 낙하 난사·궁극기 기탄 포격** | | | | | | | | | |
| pistol_dive_volley | shot | 1 | 0.26 | -9.1 | 0.07 | 2438 | 0.06 | 조용 | 조용 |
| pistol_dive_shot | shot | 3 | 0.12 | -14.1 | 0.05 | 2183 | 0.11 | 조용 | 조용 |
| ult_ki_sight | gauge | 1 | 0.34 | -14.1 | 0.05 | 1259 | 0.00 | 조용 | 조용 |
| ult_ki_seed | impact | 3 | 0.18 | -10.1 | 0.07 | 629 | 0.16 | ult_hit | ult_hit |
| ult_ki_gather | gauge | 1 | 0.30 | -8.6 | 0.11 | 745 | 0.00 | ult_cast | ult_cast |
| ult_ki_lance | shot | 1 | 0.80 | -5.6 | 0.11 | 253 | 0.86 | shot_critical | shot_rail |
| ult_ki_burst | impact | 3 | 0.36 | -7.1 | 0.07 | 319 | 0.87 | ult_hit | ult_hit |
| **건틀릿 찍기 충격파 기둥·궁극기 3단 박동·N 연쇄·벽 붕괴** | | | | | | | | | |
| charge_land_gauntlet | impact | 1 | 0.66 | -5.1 | 0.09 | 397 | 0.68 | 조용 | charge_land |
| ult_gauntlet_gather | gauge | 1 | 0.56 | -8.1 | 0.07 | 843 | 0.08 | enhance_3 | K2 전 파일 |
| ult_gauntlet_pulse_1 | gauge | 1 | 0.22 | -11.1 | 0.11 | 152 | 0.92 | 조용 | 조용 |
| ult_gauntlet_pulse_2 | gauge | 1 | 0.24 | -9.6 | 0.09 | 149 | 0.90 | 조용 | 조용 |
| ult_gauntlet_pulse_3 | gauge | 1 | 0.42 | -7.6 | 0.23 | 151 | 0.92 | 조용 | charge_full |
| ult_gauntlet_combo_2 | accent | 1 | 0.30 | -14.1 | 0.09 | 1409 | 0.00 | 조용 | 조용 |
| ult_gauntlet_combo_5 | accent | 1 | 0.30 | -12.6 | 0.11 | 2427 | 0.00 | 조용 | 조용 |
| ult_gauntlet_collapse | impact | 1 | 0.70 | -5.6 | 0.14 | 230 | 0.89 | 조용 | 조용 |
