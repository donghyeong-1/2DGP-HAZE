"""3차(최종) 발표 자료: PPT 3쪽(게임 소개, Git 개발 통계, 시연 영상) + 부록 2쪽과 녹화 대본(docs/script_3rd.md)을 만든다.

형식은 교수님의 '3차 프로젝트 발표 가이드'(2026-11-30 사용자 전달)를 따른다:
  - 영상 1분 30초 = 게임 소개 + Git 개발 통계 + 게임 시연. 글자와 통계 수치가 뚜렷해야 하고 음성이 명확해야 한다.
  - PPT: 게임 소개 1쪽(제목·장르·핵심 규칙·조작법), Git 개발 통계 1쪽(시작일·개발 기간·총 커밋·일별 그래프), 시연 영상 1개.
  - 제출: YouTube 링크와 GitHub 주소를 e-class에, 통계 보고서 html과 발표 자료를 저장소에. 마감은 발표 당일(12/2) 오전 11시 59분.

통계 수치는 실행할 때 git log에서 센다(교수님의 audit.py 보고서와 같은 항목). audit.py로 만든 git-audit-report.html이
저장소 루트에 있으면 출처 줄이 그 보고서를 가리킨다.
시연 영상(docs/demo_3rd.mp4)은 2026-12-01 P1부터 사용자가 직접 플레이한 녹화를 대본 시간에 맞춰 자른 편집본 A다
(tools/edit_user_demo.py shots/demo3_user/cuts_A.json, 장면 시각 docs/demo_3rd_timeline.json). 없으면 그림만 넣는다.
4·5쪽은 영상에 나오지 않는 부록(처음 기획 대비 바뀐 것, AI 도구와 에셋 출처): 발표 자리에서 질문이 나오면 이 쪽으로 답한다.

사용: python tools/make_presentation_3rd.py          (--base: 1·2쪽 그림 + 시연 영상을 이어 붙인 90초 바탕 영상도 만든다. PowerPoint 필요)
      --no-appendix: 부록 없이 가이드의 3쪽만
결과: docs/presentation_3rd.pptx, docs/script_3rd.md, assets/presentation_examples/git_daily_3rd.png
"""
import collections
import datetime
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deckkit import (ACCENT, GREEN, MUTED, PANEL, ROOT, TEXT, WARN, new_deck, new_slide, picture_slot, rect,  # noqa: E402
                     table, text)
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Inches  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = Path(ARGS[0]) if ARGS else ROOT / "docs" / "presentation_3rd.pptx"
SCRIPT_OUT = ROOT / "docs" / "script_3rd.md"
EX = ROOT / "assets" / "presentation_examples"
VIDEO = ROOT / "docs" / "demo_3rd.mp4"                 # PPT에 넣는 시연 영상 (사용자 녹화 편집본 A, 1920x1080 60fps 64.58초)
TIMELINE = ROOT / "docs" / "demo_3rd_timeline.json"    # 장면 시작 시각 (편집본 A의 timeline, 형식은 record_demo.py와 같다)
FOOTER = "Haze | 2D 게임 프로그래밍 3차 발표 | 김동형"
APPENDIX = "--no-appendix" not in sys.argv
TOTAL = 3                                              # 영상에 나오는 쪽 (부록은 '부록 1 / 2'로 따로 센다)
GIT = "https://github.com/donghyeong-1/2DGP-HAZE"
AUDIT = ROOT / "git-audit-report.html"


# ----- Git 통계 (audit.py 보고서와 같은 항목) -----
def git_stats():
    out = subprocess.run(["git", "log", "--format=%ad", "--date=short"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    days = collections.Counter(out.split())
    first = datetime.date.fromisoformat(min(days))
    today = datetime.date.today()
    span = (today - first).days + 1
    busiest = max(days, key=lambda d: (days[d], d))
    total = sum(days.values())
    return dict(first=first, today=today, span=span, total=total, days=days, active=len(days), busiest=busiest,
                per_day=total / span, per_active=total / len(days))


def draw_daily(st, path):
    """일별 커밋 막대 그래프 (0회인 날 포함). 영상에서 읽히게 크고 굵게 (2026-11-30 사용자 "글씨 잘 보이게")."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1560, 760
    im = Image.new("RGB", (W, H), (26, 36, 54))
    d = ImageDraw.Draw(im)

    def font(size, bold=False):
        for name in (("malgunbd.ttf" if bold else "malgun.ttf"), "malgun.ttf"):
            try:
                return ImageFont.truetype("C:/Windows/Fonts/" + name, size)
            except OSError:
                pass
        return ImageFont.load_default()
    L, R, T, B = 120, 50, 110, 105
    d.text((30, 18), "일별 커밋 수", font=font(52, True), fill=(240, 245, 252))
    n = st["span"]
    top = max(st["days"].values())
    grid = max(10, -(-top // 20) * 20)
    for g in range(0, grid + 1, grid // 4):
        y = H - B - (H - T - B) * g / grid
        d.line([(L, y), (W - R, y)], fill=(58, 74, 100), width=2)
        d.text((L - 22, y), str(g), font=font(38, True), fill=(215, 225, 240), anchor="rm")
    step = (W - L - R) / n
    bw = max(8, step * 0.66)
    for i in range(n):
        day = st["first"] + datetime.timedelta(days=i)
        c = st["days"].get(day.isoformat(), 0)
        x = L + step * i + (step - bw) / 2
        if c:
            y = H - B - (H - T - B) * c / grid
            hot = day.isoformat() == st["busiest"]
            d.rectangle([x, y, x + bw, H - B], fill=(255, 138, 101) if hot else (79, 195, 247))
            if hot or c >= grid * 0.6:
                d.text((x + bw / 2, y - 6), str(c), font=font(44, True), fill=(255, 255, 255), anchor="mb")
        # R2-5(12/1): 마지막 날 바로 앞(3칸 안)의 4일 눈금은 건너뛴다 (12/2에 만들면 12/1·12/2 글자가 겹쳤다)
        if (i % 4 == 0 and n - 1 - i >= 3) or i == n - 1:
            d.text((x + bw / 2, H - B + 18), f"{day.month}/{day.day}", font=font(38, True), fill=(215, 225, 240), anchor="mt")
    d.line([(L, H - B), (W - R, H - B)], fill=(215, 225, 240), width=3)
    im.save(path)


LABEL = RGBColor(0xD2, 0xDC, 0xEC)                 # 작은 제목 글자: MUTED보다 밝게 (영상에서 읽히게)


def tag(s, words):
    """오른쪽 위 꼬리표 (deckkit의 14pt보다 크게)."""
    text(s, 8.3, 0.42, 4.7, 0.6, words, size=20, color=ACCENT, bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)


def stat_card(s, x, y, w, h, label, value, unit="", color=TEXT, size=36):
    rect(s, x, y, w, h, PANEL)
    rect(s, x, y, 0.07, h, ACCENT)
    text(s, x + 0.22, y + 0.08, w - 0.3, 0.45, label, size=21, color=LABEL, bold=True)
    text(s, x + 0.22, y + 0.52, w - 0.3, h - 0.56, [(value + (" " + unit if unit else ""), {"size": size, "bold": True, "color": color})],
         anchor=MSO_ANCHOR.MIDDLE)


def fmt(day):
    return f"{day.year}.{day.month:02d}.{day.day:02d}"


st = git_stats()
TESTS = 1342      # 자동 테스트 수: PYTHONUTF8=1 python tests/run_all.py (12/1 P1에 셈)
EX.mkdir(parents=True, exist_ok=True)
draw_daily(st, EX / "git_daily_3rd.png")
busy = datetime.date.fromisoformat(st["busiest"])

# ----- 영상에서 읽는 글 -----
NARR_INTRO = ("헤이즈는 게이지가 0퍼센트면 죽고 100퍼센트면 터지는 횡스크롤 액션 로그라이트입니다. "
              "마우스로 적을 조준해 싸우며 게이지를 유지합니다.")   # 12/1 R2 검사 '제안 1'을 사용자가 골랐다
NARR_GIT = (f"개발은 {st['first'].month}월 {st['first'].day}일에 시작해 {st['span']}일 동안 커밋 {st['total']}회를 올렸습니다. "
            f"가장 많이 작업한 날은 {busy.month}월 {busy.day}일로 {st['days'][st['busiest']]}회입니다.")
# (장면 묶음, 읽는 글). 장면 이름은 docs/demo_3rd_timeline.json의 scene (편집본 A: 화면 왼쪽 아래 자막과 같은 장면)
# 12/1 P1: 대시 공격·철파이프 장면이 생겨 묶음을 나눴다. 궁극기 이름은 영상 자막에 나오므로 읽지 않는다.
NARR_DEMO = [
    (("title", "hideout"), "한 판은 은신처에서 시작합니다."),          # R2-11: 타이틀(1.2초)이 지나고 은신처가 보일 때 읽는다
    (("fight",), "적을 때리면 구슬이 날아와 게이지가 오릅니다."),
    (("dash",), "대시 공격 세 번이면 처형됩니다."),        # 12/2 V3: 장면이 대시 3타 처형(표식 1·2·3 -> 긴 빛줄기)으로 바뀜
    (("overload",), "100퍼센트에 닿으면 오버로드로 터집니다."),
    (("fade",), "모자라면 약해지는 페이드, 0이면 죽습니다."),
    (("augment",), "방을 깨면 증강 셋 중 하나를 고릅니다."),
    (("pipe", "pistol"), "무기는 넷 중 둘을 들고, E 강화를 세 번 쌓으면 궁극기가 나갑니다."),
    (("chain", "gauntlet"), "철파이프, 쌍권총, 사슬, 건틀릿마다 궁극기가 다릅니다."),
    (("boss",), "구역 끝에는 보스가 기다립니다. 공장 보스 크래셔에게 건틀릿으로 돌진합니다."),
    (("final",), "마지막 헤이즈 심장을 부수면 탈출 성공입니다. 감사합니다."),
]

prs = new_deck()
n = 0


def slide(title, notes="", tag=None, size=30):
    global n
    n += 1
    if n > TOTAL:                                      # 부록: 쪽 번호를 '부록 1 / 2'로
        return new_slide(prs, title, FOOTER, f"부록 {n - TOTAL}", 2, notes, title_size=size, tag=tag)
    return new_slide(prs, title, FOOTER, n, TOTAL, notes, title_size=size, tag=tag)


# ----- 1. 게임 소개 ----- (11/30 사용자 "글씨 잘 보이게": 본문 18~19pt 이상)
s = slide("헤이즈 (Haze)", NARR_INTRO, size=36)
tag(s, "게임 소개")
text(s, 0.6, 1.38, 6.4, 0.52, "횡스크롤 액션 로그라이트 (마우스 조준)", size=25, bold=True)
text(s, 0.6, 1.9, 6.4, 0.42, "Python + pico2d · 1인 개발 + AI 활용", size=19, color=LABEL)
text(s, 0.6, 2.38, 6.4, 0.45, "핵심 규칙: 헤이즈 게이지", size=23, bold=True, color=ACCENT)
end = table(s, 0.6, 2.88, [1.4, 1.25, 3.75], [
    ["구간", "게이지", "효과"],
    [("페이드", WARN), "1~19%", "공격·속도 약화, 0%면 사망"],
    ["노멀", "20~49%", "기본"],
    [("각성", GREEN), "50~89%", "공격력 ×1.5, 속도 +25%"],
    [("위험", WARN), "90~99%", "공격력 ×1.8, 속도 +35%"],
    [("오버로드", WARN), "100%", "폭발·기절"],
], size=19, row_h=0.41)
# 12/1 P1: 게이지 구슬(W-E·H8), 네 무기 공통 차징(W-A)·궁극기·대시 표식 처형(H1)을 한 줄로
# R2-8·12: 자연 감소·E 소모를 넣고 화면 글은 명사형으로
text(s, 0.6, end + 0.04, 6.4, 0.7, ["상승: 적을 때리면 날아오는 구슬 · 감소: 시간·피격·E 강화",
                                    "죽으면 은신처에서 다시 시작, 영구 강화만 유지"], size=17, spacing=1.1)
text(s, 0.6, end + 0.72, 6.4, 0.36, "한 판: 은신처 → 슬럼 → 공장 → 탑 → 탈출", size=17, color=LABEL)
text(s, 0.6, end + 1.06, 6.4, 0.36, "무기 넷 중 둘 · 차징 · 궁극기 · 대시 표식 처형", size=17, color=GREEN, bold=True)
picture_slot(s, EX / "demo3_user_gauntlet.jpg", 7.55, 1.4, 5.0, 2.81)       # 편집본 A 41.2초 (건틀릿 궁극기)
text(s, 7.15, 4.3, 5.8, 0.45, "조작법", size=23, bold=True, color=ACCENT)
table(s, 7.15, 4.78, [1.2, 1.35, 1.6, 1.65], [
    ["키", "동작", "키", "동작"],
    ["A / D", "이동", "Space", "점프 (2단)"],
    ["좌클릭", "공격", "좌클릭 유지", "차징 공격"],
    ["우클릭", "대시", "E", "강화·궁극기"],
    ["Tab·1·2", "무기 교체", "R", "장전"],
], size=18, row_h=0.42)

# ----- 2. Git 개발 통계 -----
src = "audit.py 보고서" if AUDIT.exists() else "git log (main)"
s = slide("Git 개발 통계", NARR_GIT, size=36)
tag(s, f"출처: {src}")
cw, gap, x0, y0 = 2.95, 0.12, 0.6, 1.42
cards = [("첫 커밋", fmt(st["first"]), "", TEXT, 34), ("보고서 기준일", fmt(st["today"]), "", TEXT, 34),
         ("개발 기간", str(st["span"]), "일", ACCENT, 44), ("전체 커밋", str(st["total"]), "회", ACCENT, 44)]
for i, (label, value, unit, color, size) in enumerate(cards):
    stat_card(s, x0 + i * (cw + gap), y0, cw, 1.32, label, value, unit, color, size)
picture_slot(s, EX / "git_daily_3rd.png", 0.6, 2.88, 8.3, 4.04)
rect(s, 9.05, 2.88, 3.9, 4.04, PANEL)
text(s, 9.25, 2.98, 3.5, 0.5, "활동 요약", size=24, bold=True, color=ACCENT)
text(s, 9.25, 3.5, 3.6, 3.35, [
    ("가장 활발한 날", {"size": 19, "color": LABEL, "bold": True}),
    (f"{st['busiest'][5:].replace('-', '/')} · {st['days'][st['busiest']]}회", {"size": 28, "bold": True}),
    ("활동일", {"size": 19, "color": LABEL, "bold": True}),
    (f"{st['active']}일 ({st['active'] / st['span'] * 100:.0f}%)", {"size": 28, "bold": True}),
    ("하루 평균 / 활동일 평균", {"size": 19, "color": LABEL, "bold": True}),
    (f"{st['per_day']:.1f} / {st['per_active']:.1f}회", {"size": 28, "bold": True}),
], spacing=1.2)

# ----- 3. 게임 시연 영상 -----
s = slide("게임 시연", "\n".join(t for _sc, t in NARR_DEMO), size=36)
tag(s, "직접 플레이한 녹화 편집")
vx, vy, vw, vh = 1.72, 1.38, 9.9, 5.57
poster = EX / "demo3_user_poster.jpg"                 # 편집본 A 0.8초 (타이틀)
if VIDEO.exists():
    s.shapes.add_movie(str(VIDEO), Inches(vx), Inches(vy), Inches(vw), Inches(vh),
                       poster_frame_image=str(poster) if poster.exists() else None, mime_type="video/mp4")
else:
    picture_slot(s, poster, vx, vy, vw, vh)
    text(s, vx, vy + vh - 0.5, vw, 0.4, "시연 영상: docs/demo_3rd.mp4", size=14, color=MUTED,
         align=PP_ALIGN.CENTER)

# ----- 부록 (영상에 나오지 않는다. 발표 자리의 질문용, docs/changes_from_plan.md·docs/ASSETS.md 요약) -----
APPX_A = [
    ["영역", "처음 기획 (11/04)", "지금 (12/01)"],
    ["장르", "로그라이크 (영구 성장 없음)", "로그라이트: 은신처 영구 강화·보관인, 직전 판에 따라 말이 바뀌는 NPC"],
    ["맵", "손으로 짠 방, 스테이지당 4~5개", "판마다 새로 만드는 구역: 갈림길·큰 방·물결 전투·이벤트 방·장치"],
    ["무기", "철파이프 고정 + 하나", "넷 중 아무 둘, 각인 → 격발·교체기, 네 무기 공통 차징, 쌍권총 장전"],
    ["E 강화", "8초 동안 무기 강화", "한 번 강화 일격, 세 번 쌓으면 무기마다 다른 궁극기"],
    ["공격", "무기별 기본 공격", "대시 공격 + 표식 3칸 처형, 공중 찍기, 띄우기, 완벽 회피"],
    ["게이지", "때리면 바로 상승", "적에게서 구슬이 날아와 닿을 때 상승 (상승량 동일)"],
    ["성장", "고정 업그레이드 7종", "방마다 증강 셋 중 하나 (기본 → 진화 → 합성), 저주 증강"],
    ["적·보스", "일반 적 4종, 보스 2종", "일반 적 11종(구역별), 보스 4종 + 등장씬·페이즈 컷인"],
    ["그림·소리", "AI 원화를 줄인 그림, 무료 음원", "PixelLab 도트(2px), 효과음 ElevenLabs(+코드 합성), 배경음악 코드 작곡"],
    [("그대로", GREEN), "(유지)", "게이지 규칙(0% 사망·100% 오버로드), 세계관, 마우스 조준 횡스크롤"],
]
APPX_B = [
    ["도구", "만든 것", "조건"],
    ["Claude Code (Anthropic)", "게임 코드·테스트, 타일·이펙트·HUD, 배경음악 8곡·일부 효과음", "자체 코드 제작"],
    ["PixelLab (pixellab.ai)", "주인공(무기별)·적·보스·NPC 동작, 대화 초상화, 소품·아이콘·UI", ("유료 구독 (주인공 첫 동작은 체험판), 약관 확인", WARN)],
    ["Codex (OpenAI)", "배경판, 방 장식·소품, 구역 카드, 장면 배경", ("내장 이미지 생성 (모델명 미제공), 약관 확인", WARN)],
    ["Gemini (Google)", "주인공 디자인 시안·초상화 원화·장면 일러스트 인물, 코드 검토", ("gemini-3.1-flash-image 등, 약관 확인", WARN)],
    ["ElevenLabs", "효과음 원본 (Sound Effects), 일부 코드 합성으로 보완", ("무료 플랜: 비상업, 출처 elevenlabs.io", WARN)],
    ["Galmuri (Lee Minseo)", "게임 안 한글 글꼴 (v2.40.4)", "SIL OFL 1.1"],
]
if APPENDIX:
    s = slide("부록: 처음 기획 대비 바뀐 것", "발표 영상에는 나오지 않는다. 질문이 나오면 docs/changes_from_plan.md로 답한다.", size=32)
    tag(s, "docs/changes_from_plan.md")
    table(s, 0.6, 1.42, [1.55, 3.55, 7.25], APPX_A, size=15, row_h=0.5)
    s = slide("부록: AI 도구와 에셋 출처", "발표 영상에는 나오지 않는다. 엔딩 크레딧·docs/ASSETS.md와 같은 내용.", size=32)
    tag(s, "docs/ASSETS.md · 엔딩 크레딧")
    end = table(s, 0.6, 1.42, [2.65, 6.4, 3.3], APPX_B, size=15, row_h=0.62)
    text(s, 0.6, end + 0.15, 12.1, 1.2, [
        "AI 생성 그림은 색 고정·효과 지우기·최근접 2배로 다듬어 사용 (도트 규칙은 자동 테스트로 검사).",
        f"검증: 자동 테스트 {TESTS}개 · 밸런스 봇 · 무작위 입력 봇. "
        "개발 라이브러리(pico2d·transitions MIT·agent-sprite-forge MIT 등)와 전체 기록은 docs/ASSETS.md.",
    ], size=16, color=LABEL, spacing=1.15)

assert n == TOTAL + (2 if APPENDIX else 0), n
prs.save(str(OUT))
print("saved", OUT.relative_to(ROOT), f"({OUT.stat().st_size / 1e6:.1f}MB)")

# ----- 녹화 대본 -----
CPS = 320 / 60                                     # 1초에 읽는 글자 수 (분당 320자, 합계 어림에만)
MAX_CPS = 6.0                                      # 구간마다 이보다 빠르면 '빠듯' (R2 검사: 초당 5~6자, 공백 포함 글자 수)
INTRO_T, GIT_T = 13.0, 12.0
scenes, demo_len = {}, 0.0
if TIMELINE.exists():
    tl = json.loads(TIMELINE.read_text(encoding="utf-8"))
    demo_len = tl["seconds"]
    order = tl["scenes"]
    for a, b in zip(order, order[1:] + [{"start": demo_len}]):
        scenes[a["scene"]] = (a["start"], b["start"])


def mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


t0 = INTRO_T + GIT_T
L = ["# 3차(최종) 발표 녹화 대본", "",
     "발표일 **2026-12-02(수)**, 제출 마감 **12/2 오전 11시 59분**(교수님 가이드, 2026-11-30 확인).",
     "영상 1분 30초 = 게임 소개 + Git 개발 통계 + 게임 시연. **글자와 통계 수치가 뚜렷하게 보이고 음성이 명확해야 한다.**",
     "이 문서와 PPT는 `python tools/make_presentation_3rd.py`가 만든다(통계 수치는 그때의 git 기록).", "",
     "## 바뀐 점 요약 (2026-12-01 P1, 11/30판 대비)", "",
     "- **R2 검사 반영 (12/1, `docs/project/presentation_review_1201.md` 14건)**: 1쪽 글은 사용자가 고른 '제안 1'(75자). "
     "3쪽 다섯 줄(한 판은 / 적을 때리면 / 모자라면 약해지는 페이드 / E 강화를 세 번 쌓으면 / 공장 보스 크래셔). "
     "PPT 1쪽 게이지 감소(시간·피격·E 강화)·명사형·여백·'Tab / 1·2', 2쪽 그래프 날짜 겹침, 부록 표 오른쪽 맞춤·표기 통일, "
     "부록 2 출처표(확인 안 된 약관은 '약관 확인', Galmuri 제작자, 라이브러리 줄). 녹화는 바탕 영상(방법 1)을 권장. 구간별 읽는 속도 표를 더했다.",
     "- **시연 영상 교체**: Codex 자동 촬영본 → 사용자가 직접 플레이한 녹화 두 편을 대본 시간에 맞춰 자른 **편집본 A**(64.58초, 1920x1080 60fps). "
     "장면 이름·시작 시각은 11/30판과 같고 은신처 시작 시각만 2.7초 → 1.2초(타이틀과 은신처를 한 문장으로 읽어 읽는 때는 같다). "
     "페이드 장면만 Codex 촬영본(녹화가 무적 테스트 모드라 쓰러지는 장면이 없다). 화면 왼쪽 아래에 장면 자막이 있다.",
     "- **읽는 글**: 대시 공격·철파이프 장면에 맞춰 줄을 나눴다(전투 → 대시 공격, 무기 소개에 철파이프 추가 = Codex V1 제안). "
     "보스 장면에 건틀릿 돌진 한마디(건틀릿·보스 장면 모두 유성 돌진). 1쪽 글은 그대로, 2쪽 수치는 다시 셌다.",
     "- **PPT**: 1쪽 그림을 새 영상의 건틀릿 궁극기 장면으로, 조작법에 차징(좌클릭 유지)·장전(R)·2단 점프, "
     "새 기능 한 줄(무기 넷 중 둘·차징·궁극기·대시 표식 처형), 게이지 구슬. 3쪽 영상과 첫 화면 교체. "
     "**영상에 나오지 않는 부록 2쪽**(4쪽 처음 기획 대비 바뀐 것, 5쪽 AI 도구와 에셋 출처)을 더했다. 가이드대로 3쪽만 두려면 `--no-appendix`.",
     "- **제출 체크리스트**: 유튜브 설명란에 ElevenLabs 출처 문구. 배경음악은 코드로 작곡해 표기할 곡이 없다(CC-BY 곡은 쓰지 않는다).", "",
     "## 구성과 시간", "",
     "| 시간 | 화면 | 내용 |", "|---|---|---|",
     f"| 0:00~{mmss(INTRO_T)} | PPT 1쪽 | 게임 소개 (제목·장르·핵심 규칙·조작법) |",
     f"| {mmss(INTRO_T)}~{mmss(t0)} | PPT 2쪽 | Git 개발 통계 (시작일·개발 기간·총 커밋·일별 그래프) |",
     f"| {mmss(t0)}~{mmss(t0 + demo_len)} | PPT 3쪽 | 게임 시연 영상 ({demo_len:.1f}초, 영상 안의 게임 소리는 그대로 둔다) |", "",
     f"합계 {t0 + demo_len:.1f}초. 90초를 넘기지 않게 1·2쪽은 정해진 시간 안에 읽고 넘긴다.", "",
     "## 읽는 글", "",
     f"**1쪽 (0:00~{mmss(INTRO_T)}, {len(NARR_INTRO)}자)**", "", f"> {NARR_INTRO}", "",
     f"**2쪽 ({mmss(INTRO_T)}~{mmss(t0)}, {len(NARR_GIT)}자)**", "", f"> {NARR_GIT}", "",
     "**3쪽: 시연 영상에 맞춰 읽는다** (시각은 녹화 영상 기준. 장면이 바뀌는 순간에 다음 문장을 시작한다. "
     "첫 줄만 타이틀(1.2초)이 지나 은신처가 보일 때 시작)", "",
     "| 영상 시각 | 장면 | 읽는 글 | 글자 |", "|---|---|---|---|"]
NAMES = {"title": "타이틀", "hideout": "은신처", "fight": "구역 1 전투", "dash": "대시 3타 처형", "overload": "오버로드", "fade": "페이드",
         "augment": "증강 선택", "pipe": "철파이프 안개 난무", "pistol": "쌍권총 기탄 포격", "chain": "사슬 감옥",
         "gauntlet": "건틀릿 유성 돌진", "boss": "보스 크래셔 (유성 돌진)", "final": "헤이즈 심장 → 탈출"}
total = len(NARR_INTRO) + len(NARR_GIT)
tight = []
for group, line in NARR_DEMO:
    total += len(line)
    a = scenes.get(group[0], (0, 0))[0]
    b = scenes.get(group[-1], (0, 0))[1]
    when = f"{mmss(t0 + a)}~{mmss(t0 + b)}" if scenes else "-"
    L.append(f"| {when} | {' · '.join(NAMES[g] for g in group)} | {line} | {len(line)} |")
L += ["", f"읽는 글 합계 {total}자. 분당 320자로 약 {total / CPS:.0f}초(나머지는 숨 쉬는 틈)."]
# R2-2·9: 1·2쪽까지 구간마다 초당 글자 수를 표로 (공백 포함 글자 수 / 구간 길이, 초당 {MAX_CPS:.0f}자 넘으면 빠듯)
rows = [("PPT 1쪽 게임 소개", 0.0, INTRO_T, NARR_INTRO), ("PPT 2쪽 Git 통계", INTRO_T, t0, NARR_GIT)]
for group, line in NARR_DEMO:
    if scenes:
        rows.append((" · ".join(NAMES[g] for g in group), t0 + scenes[group[0]][0], t0 + scenes[group[-1]][1], line))
L += ["", f"**구간별 읽는 속도** (공백 포함 글자 수 ÷ 구간 길이. 초당 {MAX_CPS:.0f}자를 넘으면 빠듯)", "",
      "| 구간 | 시각 | 길이(초) | 글자 | 초당 글자 | 판정 |", "|---|---|---:|---:|---:|---|"]
for name_, a, b, line in rows:
    r = len(line) / (b - a)
    if r > MAX_CPS:
        tight.append((name_, r))
    L.append(f"| {name_} | {mmss(a)}~{mmss(b)} | {b - a:.1f} | {len(line)} | {r:.1f} | {'빠듯' if r > MAX_CPS else '여유' if r < 4.0 else '적당'} |")
if tight:
    L += ["", "빠듯한 곳: " + ", ".join(f"{n_} 초당 {r:.1f}자" for n_, r in tight)]
L += ["", "## 녹화하는 법", "",
      "1. **권장**: `python tools/make_presentation_3rd.py --base`로 `shots/demo3/presentation_base.mp4`를 만든다"
      f"(1쪽 {INTRO_T:.0f}초 + 2쪽 {GIT_T:.0f}초 + 시연 영상이 1920x1080 전체 화면으로 이어 붙은 {t0 + demo_len:.1f}초, PowerPoint 필요). "
      "이 영상을 전체 화면으로 틀어 놓고 화면 녹화 프로그램(Windows `Win + Alt + R` 게임 바 또는 OBS)으로 화면 + 마이크 + 컴퓨터 소리를 함께 녹화하며 위 표대로 읽는다. "
      "쪽 넘김·클릭이 없어 90초를 넘지 않고, 시연 영상이 화면 전체라 자막·HUD가 크게 보인다.",
      "2. 다른 방법: `docs/presentation_3rd.pptx`를 PowerPoint 슬라이드 쇼(F5)로 직접 넘기며 녹화한다. 3쪽 영상은 클릭하면 재생되고 화면의 약 74% 크기다"
      "(재생 옵션에서 '전체 화면으로 재생'을 켜면 크게 나온다). 여유가 0.4초뿐이라 1·2쪽을 정해진 시간 안에 넘긴다. "
      "4·5쪽 부록은 녹화하지 않는다(3쪽 영상이 끝나면 녹화를 멈춘다).",
      "3. 녹화한 영상을 직접 재생해 글자·수치가 읽히는지, 목소리가 게임 소리에 묻히지 않는지, 길이가 1분 30초 안인지 확인한다.", "",
      "## 시연 영상 다시 만들기", "",
      "지금 영상은 사용자가 직접 플레이한 녹화 두 편(쌍권총·사슬 / 철파이프·건틀릿, 바탕 화면 `2D 게임 프로그래밍` 폴더)에서 고른 구간이다. "
      "구간 목록 `shots/demo3_user/cuts_A.json`, 장면 출처 `shots/demo3_user/catalog.md`.", "",
      "```", "pip install imageio-ffmpeg",
      "python tools/edit_user_demo.py shots/demo3_user/cuts_A.json   # -> shots/demo3_user/demo_user_A.mp4 + 시간표",
      "# 결과를 docs/demo_3rd.mp4, 시간표를 docs/demo_3rd_timeline.json으로 복사한 뒤",
      "python tools/make_presentation_3rd.py                         # PPT·대본을 다시 만든다", "```",
      "페이드 장면은 11/30 Codex 촬영본(`shots/demo3_old/demo_3rd_codex.mp4`, 커밋하지 않음)에서 가져온다. "
      "Codex 촬영본을 처음부터 다시 찍으려면 `python tools/record_demo.py --out shots/demo3`(장면은 `tools/demo_scenes.py`).", "",
      "## 제출 체크리스트 (마감 12/2 오전 11시 59분)", "",
      "- [ ] **Git 통계 보고서**: 교수님의 `audit.py`를 저장소 루트에 복사 → `python audit.py` → 생긴 `git-audit-report.html`을 커밋·푸시. "
      "PPT 2쪽의 수치(첫 커밋, 개발 기간, 전체 커밋)가 보고서와 같은지 보고, 다르면 `python tools/make_presentation_3rd.py`를 다시 돌린다.",
      "- [ ] 영상 녹화(1분 30초) → 직접 재생해 확인",
      "- [ ] YouTube 업로드(공개 또는 일부 공개) → 시크릿 창에서 링크가 열리는지 확인 → 링크를 e-class에 제출",
      f"- [ ] GitHub 저장소 링크를 e-class에 제출: {GIT}",
      "- [ ] 저장소에 들어 있는지: `docs/presentation_3rd.pptx`(발표 자료), `git-audit-report.html`(통계 보고서)",
      "- [ ] **YouTube 설명란**에 아래 문구를 넣는다(효과음 ElevenLabs 무료 플랜의 출처 표기 조건, `docs/ASSETS.md`). "
      "배경음악은 코드로 작곡·합성한 곡이라 표기할 곡이 없다(예전 OpenGameArt CC-BY 곡은 쓰지 않는다).",
      "", "  ```", "  헤이즈 (Haze) - 2D 게임 프로그래밍 3차 발표",
      f"  GitHub: {GIT}",
      "  일부 효과음은 ElevenLabs(elevenlabs.io) Sound Effects로 만들었습니다 (무료 플랜, 비상업).", "  ```"]
SCRIPT_OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
print("saved", SCRIPT_OUT.relative_to(ROOT), f"({total}자)")


# ----- 녹화 바탕 영상 (--base): 1쪽 INTRO_T초 + 2쪽 GIT_T초 + 시연 영상 -----
def make_base():
    import shutil
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    demo = VIDEO                                          # 12/1 P1: 편집본 A가 원본 화질 그대로 (예전 shots/demo3/demo.mp4는 Codex판이라 쓰지 않는다)
    slides = ROOT / "shots" / "demo3" / "slides"
    shutil.rmtree(slides, ignore_errors=True)
    slides.mkdir(parents=True)
    ps = ("$ppt = New-Object -ComObject PowerPoint.Application; "
          f"$p = $ppt.Presentations.Open('{OUT.resolve()}', $true, $true, $false); "
          f"$p.Export('{slides.resolve()}', 'PNG', 1920, 1080); $p.Close(); $ppt.Quit()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    pngs = sorted(slides.glob("*.PNG"), key=lambda q: int("".join(c for c in q.stem if c.isdigit())))
    out = ROOT / "shots" / "demo3" / "presentation_base.mp4"
    cmd = [ff, "-y", "-loglevel", "error",
           "-loop", "1", "-framerate", "60", "-t", str(INTRO_T), "-i", str(pngs[0]),
           "-loop", "1", "-framerate", "60", "-t", str(GIT_T), "-i", str(pngs[1]),
           "-i", str(demo),
           "-f", "lavfi", "-t", str(INTRO_T + GIT_T), "-i", "anullsrc=r=48000:cl=stereo",
           "-filter_complex",
           "[0:v]scale=1920:1080,setsar=1,format=yuv420p[a];[1:v]scale=1920:1080,setsar=1,format=yuv420p[b];"
           "[2:v]format=yuv420p,setsar=1[c];[a][b][c]concat=n=3:v=1:a=0[v];[3:a][2:a]concat=n=2:v=0:a=1[au]",
           "-map", "[v]", "-map", "[au]", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    print("saved", out.relative_to(ROOT))


if "--base" in sys.argv:
    make_base()
