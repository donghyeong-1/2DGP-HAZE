#!/bin/sh
# W3 4.7 실제 판 흐름 봇 판 네 번 (원형의 검 셋 + 번갈아 쥐기 하나). 두 번째 모니터.
cd "$(dirname "$0")/../../../.."
for s in 1 2 3; do
  HAZE_DISPLAY=2 PYTHONUTF8=1 python tools/flow_bot.py --weapons blades --policy blades --seed $s --frames 110000 --draw-every 3 \
    --shots shots/review/W3/flow --json shots/review/W3/flow/blades_$s.json 2>&1 | grep -v "pysdl2\|UserWarning\|Pico2d"
done
HAZE_DISPLAY=2 PYTHONUTF8=1 python tools/flow_bot.py --weapons blades chain --policy swap --swap 5 --seed 4 --frames 110000 --draw-every 3 \
  --shots shots/review/W3/flow --json shots/review/W3/flow/swap_4.json 2>&1 | grep -v "pysdl2\|UserWarning\|Pico2d"
