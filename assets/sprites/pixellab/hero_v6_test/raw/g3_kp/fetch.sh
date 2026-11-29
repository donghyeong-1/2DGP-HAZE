#!/bin/sh
# G3: PixelLab 결과 받기. 사용: sh fetch.sh <job_id> <폴더 이름> <장 수>
cd "$(dirname "$0")/.." && mkdir -p "$2" && i=0
while [ $i -lt "$3" ]; do curl -sS -o "$2/frame_$i.png" "https://api.pixellab.ai/mcp/images/$1/download?index=$i"; i=$((i+1)); done
ls "$2" | wc -l
