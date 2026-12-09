"""ElevenLabs Sound Effects API로 효과음 원본을 만든다 (E2, 2026-11-30). 사용자: "ElevenLabs api 키 연결했는데 이걸로 효과음들 제작하고 적용해봐"

- 키는 환경 변수 ELEVENLABS_API_KEY(없으면 Windows 사용자 환경 변수 HKCU\\Environment)에서 읽어 요청 머리글에만 넣는다.
  키를 화면·로그·파일에 쓰지 않는다.
- 소리 목록은 assets/sfx_v5/MANIFEST.json(게임이 부르는 이름 204개)을 따른다. 프롬프트는 E1 표 docs/elevenlabs/prompts.csv,
  그 뒤 생긴 소리는 docs/elevenlabs/prompts_e2.csv.
- 사용자가 웹에서 만든 15종(assets/sfx_src/elevenlabs/, 각 4개)은 API로 다시 만들지 않는다(크레딧 절약). 발소리는 여섯이 필요해 3개만 더.
- 음계 사다리 소리(흡수 2~5, 연속 처치 2~6, 표식 2, 박동 2, 연쇄 3~5)와 예전 이름 swing_enhanced는 make_sfx_v6.py가 한 원본에서 만든다.
  예전 식칼 소리(impact_knife, ult_final_knife)는 v5 합성 그대로.
- 원본은 assets/sfx_src/elevenlabs_api/<이름>__<n>.wav (48kHz 16비트 스테레오, 커밋하지 않음), 요청 기록은 같은 폴더 log.jsonl.
- 비용은 응답 머리글 character-cost(2026-11-30 실측: 1초에 10 크레딧)로 센다. --budget을 넘기 전에 멈춘다.

사용:
  python tools/elevenlabs_gen.py --plan               (만들 목록과 예상 크레딧만)
  python tools/elevenlabs_gen.py --budget 3500        (아직 없는 원본을 우선순위대로 만든다)
  python tools/elevenlabs_gen.py --only step --takes 3
  python tools/elevenlabs_gen.py --only swing dash --takes 3 --bright --budget 100   (2차: 저음 쏠림을 밝게 다시)

E3 (2026-11-30, 사용자 "권총은 합격, 파이프랑 건틀릿 기본공격은 합격 나머지는 불합격이다 ... 다시 제작바람"):
  python tools/elevenlabs_gen.py --e3 --plan                      (E3 표 docs/elevenlabs/prompts_e3.csv, 우선순위 1->4 순)
  python tools/elevenlabs_gen.py --e3 --priority 1 --budget 1200  (1 사슬 평타 / 2 대시 공격 / 3 궁극기 / 4 나머지 / 5 덜 중요한 것)
  python tools/elevenlabs_gen.py --e3 --only chain_crack --more 2 --extra " Very deep and heavy." --budget 40   (가벼우면 문장을 더해 더)
  원본은 assets/sfx_src/elevenlabs_e3/<이름>__<겹>__<n>.wav (커밋하지 않음), 기록은 같은 폴더 log.jsonl·LOG.md.
  지킬 소리(make_sfx_e3.KEEP)는 표에 없어 만들지 않는다.

S5 (2026-12-10, 사용자 "최종보스 스킬 효과음 제작하기"): N-00 원형 전용 소리 (origin_*)
  python tools/elevenlabs_gen.py --s5 --plan                      (표 docs/elevenlabs/prompts_s5.csv, 이름마다 takes개)
  python tools/elevenlabs_gen.py --s5 --budget 1000
  python tools/elevenlabs_gen.py --s5 --only origin_fan --more 2 --extra " Heavier." --budget 20
  원본은 assets/sfx_src/elevenlabs_s5/<이름>__<겹>__<n>.wav (커밋하지 않음), 기록은 같은 폴더 log.jsonl·LOG.md.
  다듬고 겹쳐 굽는 것은 tools/make_sfx_s5.py.
"""
import argparse
import csv
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'assets', 'sfx_src', 'elevenlabs_api')
USER_RAW = os.path.join(ROOT, 'assets', 'sfx_src', 'elevenlabs')
LOG = os.path.join(RAW, 'log.jsonl')
URL = 'https://api.elevenlabs.io/v1/sound-generation?output_format=wav_48000'
MODEL = 'eleven_text_to_sound_v3'
TAIL = ' Isolated one-shot, dry close-mic, no music, no voice.'
RAW_E3 = os.path.join(ROOT, 'assets', 'sfx_src', 'elevenlabs_e3')
LOG_E3 = os.path.join(RAW_E3, 'log.jsonl')
TAIL_E3 = ' High quality professionally recorded game sound effect, no music, no voice.'      # E3: 마른 소리 강요(dry close-mic)를 뺐다
RAW_S5 = os.path.join(ROOT, 'assets', 'sfx_src', 'elevenlabs_s5')
LOG_S5 = os.path.join(RAW_S5, 'log.jsonl')
TAIL_S5_VOICE = ' High quality professionally recorded game sound effect, no music.'     # S5 외침: 목소리가 필요하다
CREDITS_PER_SEC = 10            # 2026-11-30 실측 (0.5초 5, 1.0초 10, v2·v3 같다)

# 사용자가 웹에서 만든 원본(각 4개)이 있는 소리
USER_MADE = ('hit_armor', 'hit', 'dash', 'jump', 'land', 'step', 'shot', 'impact_pistol', 'impact_gauntlet', 'overload',
             'swing_1', 'impact_pipe', 'swing_3', 'impact_pipe_heavy', 'hit_flesh')
# 한 원본에서 음 높이·길이를 바꿔 만드는 소리 (make_sfx_v6.LADDER와 같은 표)
DERIVED = {**{f'absorb_{k}': 'absorb_1' for k in range(2, 6)},
           **{f'kill_streak_{k}': 'kill_streak_1' for k in range(2, 7)},
           'mark_2': 'mark_1', 'ult_gauntlet_pulse_2': 'ult_gauntlet_pulse_1',
           **{f'ult_gauntlet_combo_{k}': 'ult_gauntlet_combo_2' for k in range(3, 6)},
           'swing_enhanced': 'swing_enh1'}
KEEP_V5 = ('impact_knife', 'ult_final_knife')        # 예전 식칼(지금 무기에 없다): v5 합성 그대로
# 우선순위 (사용자 지시: 자주 들리고 손맛에 중요한 것 -> 궁극기·보스 -> 환경음·나머지)
GROUP_ORDER = ('swing', 'impact', 'material', 'hurt', 'move', 'shot', 'chain', 'enemy', 'ui', 'mech', 'charge', 'accent',
               'reward', 'windup', 'gauge', 'big', 'boss', 'amb')


def manifest():
    with open(os.path.join(ROOT, 'assets', 'sfx_v5', 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)['sounds']


def prompts():
    """이름 -> (영어 프롬프트, 길이(초), 프롬프트 영향, 출처 표)."""
    out = {}
    with open(os.path.join(ROOT, 'docs', 'elevenlabs', 'prompts.csv'), encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            out[r['name']] = (r['prompt_en'], float(r['duration_sec']), float(r['prompt_influence']), 'E1')
    man = manifest()
    with open(os.path.join(ROOT, 'docs', 'elevenlabs', 'prompts_e2.csv'), encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            length = man[r['name']]['length']
            dur = max(0.5, round(length + 0.2, 1))
            out[r['name']] = (r['prompt_en'] + TAIL, dur, float(r['prompt_influence']), 'E2')
    return out


BRIGHT = ' Crisp and bright with clear mid and high frequencies, not muffled, no sub bass rumble.'


def jobs(only=None, takes=None, bright=False):
    """[(이름, 번호, 프롬프트, 길이, 영향, 표)] 우선순위 순. 번호는 1부터, 이미 있는 원본 수 뒤로 이어 붙인다."""
    man, pr = manifest(), prompts()
    names = [n for n in man if n not in DERIVED and n not in KEEP_V5]
    names.sort(key=lambda n: (GROUP_ORDER.index(man[n]['group']) if man[n]['group'] in GROUP_ORDER else 99,
                              list(man).index(n)))
    out = []
    for n in names:
        if only and n not in only:
            continue
        if n in USER_MADE and n != 'step' and not only:
            continue
        k = man[n]['variants']
        want = takes or (3 if n == 'step' else (k + 1 if k > 1 else 2))
        text, dur, infl, src = pr[n]
        first = 1
        if bright:                                        # 2차: 저음에 쏠린 소리를 밝게 다시 (번호는 있는 원본 뒤로)
            text, src = text + BRIGHT, src + '+bright'
            while os.path.exists(raw_path(n, first)):
                first += 1
        for i in range(first, first + want):
            out.append((n, i, text, dur, infl, src))
    return out


def api_key():
    k = os.environ.get('ELEVENLABS_API_KEY')
    if not k and sys.platform == 'win32':
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as h:
            k = winreg.QueryValueEx(h, 'ELEVENLABS_API_KEY')[0]
    if not k:
        raise SystemExit('ELEVENLABS_API_KEY가 없다')
    return k


_lock = threading.Lock()
_spent = [0]
_stop = [None]


def raw_path(name, i):
    return os.path.join(RAW, f'{name}__{i}.wav')


def one(key, job, budget):
    name, i, text, dur, infl, src = job[:6]
    path = job[6] if len(job) > 6 else raw_path(name, i)
    log = job[7] if len(job) > 7 else LOG
    if os.path.exists(path):
        return 'have'
    with _lock:
        if _stop[0] or _spent[0] + dur * CREDITS_PER_SEC > budget:
            _stop[0] = _stop[0] or 'budget'
            return 'skip'
    body = json.dumps({'text': text, 'duration_seconds': dur, 'prompt_influence': infl, 'loop': False,
                       'model_id': MODEL}).encode()
    for attempt in range(5):
        req = urllib.request.Request(URL, data=body, headers={'xi-api-key': key, 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = r.read()
                cost = int(r.headers.get('character-cost') or round(dur * CREDITS_PER_SEC))
            break
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode('utf-8', 'replace')
            if e.code == 429 or e.code >= 500:
                time.sleep(3 + attempt * 4)
                continue
            with _lock:
                _stop[0] = f'HTTP {e.code}: {msg}'
            return 'error'
        except (urllib.error.URLError, TimeoutError):
            time.sleep(3 + attempt * 4)
    else:
        return 'error'
    with open(path, 'wb') as f:
        f.write(data)
    rec = dict(name=name, take=i, model=MODEL, duration=dur, influence=infl, prompt=text, table=src, cost=cost,
               time=time.strftime('%Y-%m-%d %H:%M:%S'))
    if len(job) > 8:
        rec['layer'] = job[8]
    with _lock:
        _spent[0] += cost
        with open(log, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        print(f'{os.path.basename(path)[:-4]} {dur}s cost {cost} (누계 {_spent[0]})', flush=True)
    return 'made'


PROBE_COST = 20     # 2026-11-30 비용을 재려고 먼저 보낸 시험 요청 셋(0.5초 v2·v3, 1.0초 v2), 원본은 남기지 않았다


def write_log_md():
    """log.jsonl -> LOG.md (사람이 읽는 표: 소리마다 프롬프트·설정·원본 수·크레딧, 맨 위 합계). 키는 어디에도 없다."""
    with open(LOG, encoding='utf-8') as f:
        recs = [json.loads(line) for line in f if line.strip()]
    by = {}
    for r in recs:
        by.setdefault((r['name'], r['prompt'], r['duration'], r['influence']), []).append(r)
    total = sum(r['cost'] for r in recs)
    lines = ['# ElevenLabs API 원본 기록 (E2, 2026-11-30)', '',
             '`tools/elevenlabs_gen.py`가 `log.jsonl`에서 만든다. 원본 wav(48kHz 16비트 스테레오)는 크기가 커서 커밋하지 않는다',
             '(이 컴퓨터의 `assets/sfx_src/elevenlabs_api/`에만 있다). 게임 파일은 `tools/make_sfx_v6.py`가 다듬은 `assets/sfx_v6/`.', '',
             f'- 엔드포인트 `POST /v1/sound-generation`, 모델 `{MODEL}`, 받은 형식 `wav_48000`, 반복(loop) 끔, 길이 직접 지정',
             f'- 요청 {len(recs)}개, 크레딧 {total} (응답 머리글 character-cost 합), 그 전에 비용을 재는 시험 요청 3개 {PROBE_COST}',
             f'- 합계 {total + PROBE_COST} 크레딧. 1초에 10 크레딧(0.5초 5)이었다(v2·v3 같다).',
             '- 잔액: 키에 user_read 권한이 없어 API로 읽지 못했다(401 missing_permissions). 무료 플랜 한 달 10,000 기준으로 계획했다.',
             '- 프롬프트 표: E1 `docs/elevenlabs/prompts.csv`, E2 `docs/elevenlabs/prompts_e2.csv`(끝에 공통 꼬리를 붙임).',
             '  `+bright` = 2차(저음에 쏠린 29종)에서 끝에 밝게 하라는 문장을 더 붙인 것.', '',
             '| 이름 | 원본 번호 | 길이(초) | 영향 | 표 | 크레딧 | 프롬프트 |', '|---|---|---|---|---|---|---|']
    for (name, prompt, dur, infl), rs in by.items():
        takes = ','.join(str(r['take']) for r in sorted(rs, key=lambda r: r['take']))
        lines.append(f"| {name} | {takes} | {dur} | {infl} | {rs[0]['table']} | {sum(r['cost'] for r in rs)} | {prompt} |")
    with open(os.path.join(RAW, 'LOG.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    return total


def e3_path(name, layer, i):
    return os.path.join(RAW_E3, f'{name}__{layer}__{i}.wav')


def jobs_e3(only=None, takes=None, more=0, extra='', prio=None):
    """E3 요청 [(이름, 번호, 프롬프트, 길이, 영향, 표, 경로, 기록, 겹)] 우선순위 순.
    겹 a: 변주가 여럿이면 변주 수 + 2 (발소리 8), 하나면 3. 겹 b: 2. more = 이미 있는 원본 뒤로 더 만들 수."""
    import make_sfx_e3 as E3
    out = []
    rows = E3.prompt_rows()
    rows.sort(key=lambda r: E3.priority(r[0]))
    for name, layer, dur, infl, text in rows:
        if only and name not in only:
            continue
        if prio and E3.priority(name)[0] not in prio:
            continue
        k = E3.spec_of(name)['variants']
        want = takes or (2 if layer != 'a' else (8 if name == 'step' else (k + 2 if k > 1 else 3)))
        first = 1
        if more:
            while os.path.exists(e3_path(name, layer, first)):
                first += 1
            want = more
        full = text + (extra or '') + TAIL_E3
        for i in range(first, first + want):
            out.append((name, i, full, dur, infl, 'E3' + ('+extra' if extra else ''), e3_path(name, layer, i), LOG_E3, layer))
    return out


def write_log_md_e3():
    with open(LOG_E3, encoding='utf-8') as f:
        recs = [json.loads(line) for line in f if line.strip()]
    by = {}
    for r in recs:
        by.setdefault((r['name'], r.get('layer', 'a'), r['prompt'], r['duration'], r['influence']), []).append(r)
    total = sum(r['cost'] for r in recs)
    lines = ['# ElevenLabs API 원본 기록 (E3, 2026-11-30)', '',
             '`tools/elevenlabs_gen.py --e3`가 `log.jsonl`에서 만든다. 원본 wav(48kHz 16비트 스테레오)는 커밋하지 않는다',
             '(이 컴퓨터의 `assets/sfx_src/elevenlabs_e3/`에만 있다). 게임 파일은 `tools/make_sfx_e3.py`가 고르고 겹쳐 구운 `assets/sfx_v6/`.', '',
             f'- 엔드포인트 `POST /v1/sound-generation`, 모델 `{MODEL}`, 받은 형식 `wav_48000`, 반복(loop) 끔, 길이 직접 지정',
             f'- 요청 {len(recs)}개, 크레딧 {total} (응답 머리글 character-cost 합)',
             '- 프롬프트 표 `docs/elevenlabs/prompts_e3.csv` + 끝에 공통 꼬리. `+extra` = 무게가 모자라 문장을 더 붙여 다시 만든 것.', '',
             '| 이름 | 겹 | 원본 번호 | 길이(초) | 영향 | 표 | 크레딧 | 프롬프트 |', '|---|---|---|---|---|---|---|---|']
    for (name, layer, prompt, dur, infl), rs in by.items():
        takes = ','.join(str(r['take']) for r in sorted(rs, key=lambda r: r['take']))
        lines.append(f"| {name} | {layer} | {takes} | {dur} | {infl} | {rs[0]['table']} | {sum(r['cost'] for r in rs)} | {prompt} |")
    with open(os.path.join(RAW_E3, 'LOG.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    return total


def s5_path(name, layer, i):
    return os.path.join(RAW_S5, f'{name}__{layer}__{i}.wav')


def s5_rows():
    """docs/elevenlabs/prompts_s5.csv -> [(이름, 겹, 길이, 영향, 원본 수, 프롬프트)]."""
    with open(os.path.join(ROOT, 'docs', 'elevenlabs', 'prompts_s5.csv'), encoding='utf-8-sig') as f:
        return [(r['name'], r['layer'], float(r['duration']), float(r['influence']), int(r['takes']), r['prompt_en'])
                for r in csv.DictReader(f)]


def jobs_s5(only=None, more=0, extra=''):
    """S5 요청 [(이름, 번호, 프롬프트, 길이, 영향, 표, 경로, 기록, 겹)]. more = 이미 있는 원본 뒤로 더 만들 수."""
    out = []
    for name, layer, dur, infl, takes, text in s5_rows():
        if only and name not in only:
            continue
        first, want = 1, takes
        if more:
            while os.path.exists(s5_path(name, layer, first)):
                first += 1
            want = more
        tail = TAIL_S5_VOICE if name == 'origin_roar' else TAIL_E3
        full = text + (extra or '') + tail
        for i in range(first, first + want):
            out.append((name, i, full, dur, infl, 'S5' + ('+extra' if extra else ''), s5_path(name, layer, i), LOG_S5, layer))
    return out


def write_log_md_s5():
    if not os.path.exists(LOG_S5):
        return 0
    with open(LOG_S5, encoding='utf-8') as f:
        recs = [json.loads(line) for line in f if line.strip()]
    by = {}
    for r in recs:
        by.setdefault((r['name'], r.get('layer', 'a'), r['prompt'], r['duration'], r['influence']), []).append(r)
    total = sum(r['cost'] for r in recs)
    lines = ['# ElevenLabs API 원본 기록 (S5 N-00 원형 효과음, 2026-12-10)', '',
             '`tools/elevenlabs_gen.py --s5`가 `log.jsonl`에서 만든다. 원본 wav(48kHz 16비트 스테레오)는 커밋하지 않는다',
             '(이 컴퓨터의 `assets/sfx_src/elevenlabs_s5/`에만 있다). 게임 파일은 `tools/make_sfx_s5.py`가 고르고 겹쳐 구운 `assets/sfx_v6/origin_*`.', '',
             f'- 엔드포인트 `POST /v1/sound-generation`, 모델 `{MODEL}`, 받은 형식 `wav_48000`, 반복(loop) 끔, 길이 직접 지정',
             f'- 요청 {len(recs)}개, 크레딧 {total} (응답 머리글 character-cost 합)',
             '- 프롬프트 표 `docs/elevenlabs/prompts_s5.csv` + 끝에 공통 꼬리(외침만 no voice를 뺌). `+extra` = 문장을 더 붙여 다시 만든 것.', '',
             '| 이름 | 겹 | 원본 번호 | 길이(초) | 영향 | 표 | 크레딧 | 프롬프트 |', '|---|---|---|---|---|---|---|---|']
    for (name, layer, prompt, dur, infl), rs in by.items():
        takes = ','.join(str(r['take']) for r in sorted(rs, key=lambda r: r['take']))
        lines.append(f"| {name} | {layer} | {takes} | {dur} | {infl} | {rs[0]['table']} | {sum(r['cost'] for r in rs)} | {prompt} |")
    with open(os.path.join(RAW_S5, 'LOG.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--s5', action='store_true', help='S5 N-00 표로 만든다 (assets/sfx_src/elevenlabs_s5)')
    ap.add_argument('--e3', action='store_true', help='E3 표로 만든다 (assets/sfx_src/elevenlabs_e3)')
    ap.add_argument('--priority', type=int, nargs='*', help='E3: 이 우선순위만 (1 사슬, 2 대시, 3 궁극기, 4 나머지, 5 덜 중요)')
    ap.add_argument('--more', type=int, default=0, help='E3: 있는 원본 뒤로 이만큼 더')
    ap.add_argument('--extra', default='', help='E3: 프롬프트 끝(공통 꼬리 앞)에 더 붙일 문장')
    ap.add_argument('--plan', action='store_true')
    ap.add_argument('--budget', type=int, default=0, help='이번 실행에서 쓸 최대 크레딧')
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--takes', type=int)
    ap.add_argument('--threads', type=int, default=3)
    ap.add_argument('--bright', action='store_true', help='프롬프트 끝에 BRIGHT를 붙여 새 번호로 더 만든다 (--only와 같이)')
    ap.add_argument('--log-md', action='store_true', help='log.jsonl로 LOG.md만 다시 쓴다')
    a = ap.parse_args()
    if a.log_md and not a.e3:
        print('LOG.md, 크레딧', write_log_md())
        return
    if a.s5:
        js = jobs_s5(set(a.only) if a.only else None, a.more, a.extra)
        if a.log_md:
            print('S5 LOG.md, 크레딧', write_log_md_s5())
            return
    elif a.e3:
        js = jobs_e3(set(a.only) if a.only else None, a.takes, a.more, a.extra, set(a.priority) if a.priority else None)
        if a.log_md:
            print('E3 LOG.md, 크레딧', write_log_md_e3())
            return
    else:
        js = jobs(set(a.only) if a.only else None, a.takes, a.bright)
    todo = [j for j in js if not os.path.exists(j[6] if len(j) > 6 else raw_path(j[0], j[1]))]
    est = sum(j[3] * CREDITS_PER_SEC for j in todo)
    print(f'요청 {len(js)}개 (남은 것 {len(todo)}개), 예상 {est:.0f} 크레딧, 소리 이름 {len({j[0] for j in js})}개')
    if a.plan or not todo:
        return
    if a.budget <= 0:
        raise SystemExit('--budget을 정한다')
    os.makedirs(RAW_S5 if a.s5 else (RAW_E3 if a.e3 else RAW), exist_ok=True)
    key = api_key()
    with ThreadPoolExecutor(a.threads) as ex:
        res = list(ex.map(lambda j: one(key, j, a.budget), todo))
    print('만듦', res.count('made'), '건너뜀', res.count('skip'), '오류', res.count('error'), '쓴 크레딧', _spent[0])
    if _stop[0]:
        print('멈춘 까닭:', _stop[0])
    print('기록 크레딧 합', write_log_md_s5() if a.s5 else (write_log_md_e3() if a.e3 else write_log_md()))


if __name__ == '__main__':
    main()
