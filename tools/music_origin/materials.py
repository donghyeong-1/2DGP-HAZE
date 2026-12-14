"""N-00 곡의 녹음 재료 (Z1, 2026-12-14). lumina-sfx 스킬(오프라인 녹음 소리, 재료는 CC0 freesound 녹음)에서 굽는다.

- 구운 wav는 assets/sfx_src/lumina_music/<이름>.wav (커밋하지 않는다: Lumina 라이선스는 게임에 넣어 배포는 되지만
  렌더한 소리를 묶음으로 다시 나눠 주는 것은 막는다. 다시 굽는 법은 이 파일이 안다).
- 없으면 node로 lumina-sfx의 remix.mjs를 불러 굽는다 (스킬 위치: ~/.claude/skills/lumina-sfx, Node 22.12 이상).
- 원 녹음의 출처·라이선스는 tools/music_origin/MATERIALS.md (구울 때 다시 쓴다).
"""
import json
import os
import subprocess

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(ROOT, 'assets', 'sfx_src', 'lumina_music')
SKILL = os.path.join(os.path.expanduser('~'), '.claude', 'skills', 'lumina-sfx')
CREDITS_MD = os.path.join(HERE, 'MATERIALS.md')

# 재료 이름 -> (lumina 소리 id, 곡에서 쓰는 자리)
MATERIALS = {
    'door':      ('heavy-metal-door-slam', '철문 북: 감옥 쇠문이 닫히는 소리를 낮춰 큰북 몸통에 겹친다'),
    'catwalk':   ('blast-beneath-a-metal-catwalk', '구간 첫 박의 쇠 울림(48Hz 몸통)'),
    'blastroll': ('distant-blast-roll', '먼 폭음: 거꾸로 돌려 구간 앞의 빨려 드는 소리, 끝 곡의 여운'),
    'thunder':   ('thunder-isolated-rolling-strike', '도입·숨 구간의 천둥'),
    'anvil':     ('blacksmith-anvil-strike', '모루: 2·4박 쇳소리 (음 높이를 조에 맞춘다)'),
    'armor':     ('armor-break-dry-crack-and-scrape', '스네어 위에 겹치는 갑옷 깨지는 소리'),
    'gate':      ('checkpoint-gate-stamped-shut', '16분음표 쇳소리 (하이햇 대신)'),
    'chain':     ('chain-rattle-short', '4마디 끝의 사슬'),
    'chainpull': ('chain-pulled-slowly-through-a-ring', '사슬 끌기 (숨 구간)'),
    'bladewood': ('blade-checks-on-timber', '검날이 나무에 걸리는 소리 (엇박 장식)'),
    'glass':     ('window-glass-shatter', '절정 첫 박의 결정 깨짐'),
    'crystal':   ('crystal-pickup-tick', '결정 튕김: 음 높이를 바꿔 헤이즈 동기 8분음표'),
    'wind':      ('draft-across-an-empty-station-platform-sustained-current-loop', '탑 꼭대기 바람 (곡 전체에 깔린다)'),
}


def _render(name):
    sid = MATERIALS[name][0]
    os.makedirs(CACHE, exist_ok=True)
    if not os.path.isdir(SKILL):
        raise SystemExit(f'lumina-sfx 스킬이 없다: {SKILL}. 재료 {name}.wav를 {CACHE}에 직접 넣거나 스킬을 설치한다 (docs/SKILLS.md).')
    out = subprocess.run(['node', 'scripts/remix.mjs', sid, '--id', 'mat-' + name, '--format', 'wav', '--dest', CACHE],
                         cwd=SKILL, capture_output=True, text=True, encoding='utf-8')
    res = json.loads(out.stdout.strip().splitlines()[-1])
    if not res.get('pass'):
        raise SystemExit(f'재료 {name} 굽기 실패: {res.get("error")}')
    os.replace(os.path.join(CACHE, 'mat-' + name + '.wav'), os.path.join(CACHE, name + '.wav'))
    return res.get('credits', [])


def ensure_all():
    """없는 재료를 굽고, 출처 표를 쓴다 (이미 있으면 표에 있던 출처를 그대로 둔다)."""
    credits = {}
    if os.path.exists(CREDITS_MD + '.json'):
        with open(CREDITS_MD + '.json', encoding='utf-8') as f:
            credits = json.load(f)
    changed = False
    for name in MATERIALS:
        if not os.path.exists(os.path.join(CACHE, name + '.wav')) or name not in credits:
            credits[name] = _render(name)
            changed = True
    if changed or not os.path.exists(CREDITS_MD):
        with open(CREDITS_MD + '.json', 'w', encoding='utf-8') as f:
            json.dump(credits, f, ensure_ascii=False, indent=1)
        lines = ['# N-00 곡 녹음 재료 (Z1, 2026-12-14)', '',
                 'lumina-sfx 스킬(Lumina Open Game Audio License 1.0: 게임에 넣어 배포 가능, 소리 묶음으로 재배포 금지)로 구웠다.',
                 '원 녹음은 모두 freesound의 CC0 녹음이다(스킬이 돌려준 출처). 구운 wav는 `assets/sfx_src/lumina_music/`(커밋하지 않음),',
                 '다시 굽기: `python tools/make_music_origin.py` (없는 재료만 node로 굽는다).', '',
                 '| 재료 | lumina id | 자리 | 원 녹음 (작성자, 라이선스) |', '|---|---|---|---|']
        for name, (sid, use) in MATERIALS.items():
            src = '; '.join(f"[{c['title']}]({c['url']}) {c['author']}, {c['license']}" for c in credits[name]) or '스킬 자체 합성(녹음 출처 없음)'
            lines.append(f'| {name} | `{sid}` | {use} | {src} |')
        with open(CREDITS_MD, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
    return credits


_cache = {}


def load(name):
    """모노 float64, 44.1kHz. 최고값을 1로 맞춘다."""
    if name not in _cache:
        import soundfile as sf
        x, sr = sf.read(os.path.join(CACHE, name + '.wav'), always_2d=True)
        assert sr == 44100, (name, sr)
        x = x.mean(axis=1)
        _cache[name] = x / (np.abs(x).max() + 1e-12)
    return _cache[name]
