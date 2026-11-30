"""3차(최종) 발표 자료: PPT 3쪽(게임 소개, Git 개발 통계, 시연 영상)과 녹화 대본(docs/script_3rd.md)을 만든다.

형식은 교수님의 '3차 프로젝트 발표 가이드'(2026-11-30 사용자 전달)를 따른다:
  - 영상 1분 30초 = 게임 소개 + Git 개발 통계 + 게임 시연. 글자와 통계 수치가 뚜렷해야 하고 음성이 명확해야 한다.
  - PPT: 게임 소개 1쪽(제목·장르·핵심 규칙·조작법), Git 개발 통계 1쪽(시작일·개발 기간·총 커밋·일별 그래프), 시연 영상 1개.
  - 제출: YouTube 링크와 GitHub 주소를 e-class에, 통계 보고서 html과 발표 자료를 저장소에. 마감은 발표 당일(12/2) 오전 11시 59분.

통계 수치는 실행할 때 git log에서 센다(교수님의 audit.py 보고서와 같은 항목). audit.py로 만든 git-audit-report.html이
저장소 루트에 있으면 출처 줄이 그 보고서를 가리킨다. 시연 영상은 tools/record_demo.py가 만든 것을 넣는다(없으면 그림만).

사용: python tools/make_presentation_3rd.py          (--base: 1·2쪽 그림 + 시연 영상을 이어 붙인 90초 바탕 영상도 만든다. PowerPoint 필요)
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
VIDEO = ROOT / "docs" / "demo_3rd.mp4"                 # PPT에 넣는 시연 영상 (tools/record_demo.py 결과를 줄인 것)
TIMELINE = ROOT / "docs" / "demo_3rd_timeline.json"    # 장면 시작 시각 (record_demo.py의 timeline.json)
FOOTER = "Haze | 2D 게임 프로그래밍 3차 발표 | 김동형"
TOTAL = 3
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
        d.text((L - 16, y), str(g), font=font(38, True), fill=(215, 225, 240), anchor="rm")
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
        if i % 4 == 0 or i == n - 1:
            d.text((x + bw / 2, H - B + 12), f"{day.month}/{day.day}", font=font(38, True), fill=(215, 225, 240), anchor="mt")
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
EX.mkdir(parents=True, exist_ok=True)
draw_daily(st, EX / "git_daily_3rd.png")
busy = datetime.date.fromisoformat(st["busiest"])

# ----- 영상에서 읽는 글 -----
NARR_INTRO = ("헤이즈는 게이지가 0퍼센트면 죽고 100퍼센트면 터지는 횡스크롤 액션 로그라이트입니다. "
              "마우스로 조준해 싸우면서 게이지를 그 사이에 지킵니다.")
NARR_GIT = (f"개발은 {st['first'].month}월 {st['first'].day}일에 시작해 {st['span']}일 동안 커밋 {st['total']}회를 올렸습니다. "
            f"가장 많이 작업한 날은 {busy.month}월 {busy.day}일로 {st['days'][st['busiest']]}회입니다.")
# (장면 묶음, 읽는 글). 장면 이름은 tools/demo_scenes.py의 ORDER
NARR_DEMO = [
    (("title", "hideout"), "판은 은신처에서 시작합니다."),
    (("fight",), "때리면 구슬이 날아와 게이지가 오르고, 각성하면 강해집니다."),
    (("overload",), "100퍼센트에 닿으면 오버로드로 터집니다."),
    (("fade",), "바닥나면 페이드, 0이면 죽습니다."),
    (("augment",), "방을 깨면 증강 셋 중 하나를 고릅니다."),
    (("pistol", "chain", "gauntlet"), "무기는 넷 중 둘을 듭니다. E로 게이지를 세 번 쓰면 궁극기가 나갑니다. "
                                      "쌍권총, 사슬, 건틀릿마다 다릅니다."),
    (("boss",), "구역 끝에는 보스가 기다립니다. 공장의 크래셔입니다."),
    (("final",), "마지막 헤이즈 심장을 부수면 탈출 성공입니다. 감사합니다."),
]

prs = new_deck()
n = 0


def slide(title, notes="", tag=None, size=30):
    global n
    n += 1
    return new_slide(prs, title, FOOTER, n, TOTAL, notes, title_size=size, tag=tag)


# ----- 1. 게임 소개 ----- (11/30 사용자 "글씨 잘 보이게": 본문 18~19pt 이상)
s = slide("헤이즈 (Haze)", NARR_INTRO, size=36)
tag(s, "게임 소개")
text(s, 0.6, 1.38, 6.4, 0.52, "횡스크롤 액션 로그라이트 (마우스 조준)", size=25, bold=True)
text(s, 0.6, 1.9, 6.4, 0.42, "Python + pico2d · 1인 개발 + AI 활용", size=19, color=LABEL)
text(s, 0.6, 2.38, 6.4, 0.45, "핵심 규칙: 헤이즈 게이지", size=23, bold=True, color=ACCENT)
end = table(s, 0.6, 2.88, [1.5, 1.3, 3.6], [
    ["구간", "게이지", "효과"],
    [("페이드", WARN), "1~19%", "약해진다. 0%면 사망"],
    ["노멀", "20~49%", "기본"],
    [("각성", GREEN), "50~89%", "공격력 ×1.5, 속도 +25%"],
    [("위험", WARN), "90~99%", "공격력 ×1.8, 속도 +35%"],
    [("오버로드", WARN), "100%", "폭발하고 기절"],
], size=19, row_h=0.47)
text(s, 0.6, end + 0.06, 6.4, 0.72, ["때리면 오르고, 맞거나 시간이 지나면 줄어든다.",
                                     "죽으면 은신처에서 다시, 영구 강화만 남는다."], size=18, spacing=1.12)
text(s, 0.6, end + 0.8, 6.4, 0.4, "한 판: 은신처 → 슬럼 → 공장 → 탑 → 탈출", size=18, color=LABEL)
picture_slot(s, EX / "demo3_final_fight.jpg", 7.15, 1.4, 5.8, 3.27)
text(s, 7.15, 4.76, 5.8, 0.45, "조작법", size=23, bold=True, color=ACCENT)
table(s, 7.15, 5.25, [1.25, 1.65, 1.45, 1.45], [
    ["키", "동작", "키", "동작"],
    ["A / D", "이동", "Space", "점프"],
    ["좌클릭", "공격", "우클릭", "대시"],
    ["E", "강화·궁극기", "Tab", "무기 교체"],
], size=19, row_h=0.43)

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
tag(s, "핵심 플레이 → 탈출")
vx, vy, vw, vh = 1.72, 1.38, 9.9, 5.57
poster = EX / "demo3_final_poster.jpg"
if VIDEO.exists():
    s.shapes.add_movie(str(VIDEO), Inches(vx), Inches(vy), Inches(vw), Inches(vh),
                       poster_frame_image=str(poster) if poster.exists() else None, mime_type="video/mp4")
else:
    picture_slot(s, poster, vx, vy, vw, vh)
    text(s, vx, vy + vh - 0.5, vw, 0.4, "시연 영상: docs/demo_3rd.mp4 (python tools/record_demo.py로 만든다)", size=14, color=MUTED,
         align=PP_ALIGN.CENTER)

assert n == TOTAL, n
prs.save(str(OUT))
print("saved", OUT.relative_to(ROOT), f"({OUT.stat().st_size / 1e6:.1f}MB)")

# ----- 녹화 대본 -----
CPS = 320 / 60                                     # 1초에 읽는 글자 수 (분당 320자)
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
     "## 구성과 시간", "",
     "| 시간 | 화면 | 내용 |", "|---|---|---|",
     f"| 0:00~{mmss(INTRO_T)} | PPT 1쪽 | 게임 소개 (제목·장르·핵심 규칙·조작법) |",
     f"| {mmss(INTRO_T)}~{mmss(t0)} | PPT 2쪽 | Git 개발 통계 (시작일·개발 기간·총 커밋·일별 그래프) |",
     f"| {mmss(t0)}~{mmss(t0 + demo_len)} | PPT 3쪽 | 게임 시연 영상 ({demo_len:.1f}초, 영상 안의 게임 소리는 그대로 둔다) |", "",
     f"합계 {t0 + demo_len:.1f}초. 90초를 넘기지 않게 1·2쪽은 정해진 시간 안에 읽고 넘긴다.", "",
     "## 읽는 글", "",
     f"**1쪽 (0:00~{mmss(INTRO_T)}, {len(NARR_INTRO)}자)**", "", f"> {NARR_INTRO}", "",
     f"**2쪽 ({mmss(INTRO_T)}~{mmss(t0)}, {len(NARR_GIT)}자)**", "", f"> {NARR_GIT}", "",
     "**3쪽: 시연 영상에 맞춰 읽는다** (시각은 녹화 영상 기준. 장면이 바뀌는 순간에 다음 문장을 시작한다)", "",
     "| 영상 시각 | 장면 | 읽는 글 | 글자 |", "|---|---|---|---|"]
NAMES = {"title": "타이틀", "hideout": "은신처", "fight": "구역 1 전투", "overload": "오버로드", "fade": "페이드", "augment": "증강 선택",
         "pistol": "쌍권총", "chain": "사슬", "gauntlet": "건틀릿", "boss": "보스 크래셔", "final": "헤이즈 심장 → 탈출"}
total = len(NARR_INTRO) + len(NARR_GIT)
tight = []
for group, line in NARR_DEMO:
    total += len(line)
    a = scenes.get(group[0], (0, 0))[0]
    b = scenes.get(group[-1], (0, 0))[1]
    when = f"{mmss(t0 + a)}~{mmss(t0 + b)}" if scenes else "-"
    L.append(f"| {when} | {' · '.join(NAMES[g] for g in group)} | {line} | {len(line)} |")
    if scenes and len(line) / CPS > (b - a):
        tight.append((NAMES[group[0]], len(line) / CPS, b - a))
L += ["", f"읽는 글 합계 {total}자. 분당 320자로 약 {total / CPS:.0f}초(나머지는 숨 쉬는 틈)."]
if tight:
    L += ["", "빠듯한 곳(읽는 시간이 장면보다 길다): " + ", ".join(f"{n_} {r:.1f}초/{d:.1f}초" for n_, r, d in tight)]
L += ["", "## 녹화하는 법", "",
      "1. `docs/presentation_3rd.pptx`를 PowerPoint로 열고 슬라이드 쇼를 시작한다(F5). 3쪽의 영상은 클릭하면 재생된다.",
      "2. 화면 녹화 프로그램(Windows `Win + Alt + R` 게임 바, OBS, PowerPoint의 '슬라이드 쇼 녹화' 중 하나)으로 화면 + 마이크 + 컴퓨터 소리를 함께 녹화한다.",
      "3. 1쪽을 읽고(13초) → 2쪽을 읽고(12초) → 3쪽에서 영상을 재생하며 위 표대로 읽는다.",
      "4. 다른 방법: `python tools/make_presentation_3rd.py --base`가 만드는 `shots/demo3/presentation_base.mp4`(1·2쪽 그림 + 시연 영상을 이미 이어 붙인 것)를 틀어 놓고 목소리만 얹어 녹화한다.",
      "5. 녹화한 영상을 직접 재생해 글자·수치가 읽히는지, 목소리가 게임 소리에 묻히지 않는지 확인한다.", "",
      "## 시연 영상 다시 만들기", "",
      "```", "pip install imageio-ffmpeg soundfile",
      "python tools/record_demo.py --out shots/demo3          # 장면은 tools/demo_scenes.py",
      "python tools/make_presentation_3rd.py                  # PPT·대본을 다시 만든다", "```",
      "게임을 프레임마다 돌려 찍으므로 끊김이 없고, 게임이 낸 효과음·음악을 그 프레임 자리에 합쳐 넣는다. 조작은 밸런스 봇과 정해 둔 입력이 한다.", "",
      "## 제출 체크리스트 (마감 12/2 오전 11시 59분)", "",
      "- [ ] **Git 통계 보고서**: 교수님의 `audit.py`를 저장소 루트에 복사 → `python audit.py` → 생긴 `git-audit-report.html`을 커밋·푸시. "
      "PPT 2쪽의 수치(첫 커밋, 개발 기간, 전체 커밋)가 보고서와 같은지 보고, 다르면 `python tools/make_presentation_3rd.py`를 다시 돌린다.",
      "- [ ] 영상 녹화(1분 30초) → 직접 재생해 확인",
      "- [ ] YouTube 업로드(공개 또는 일부 공개) → 시크릿 창에서 링크가 열리는지 확인 → 링크를 e-class에 제출",
      f"- [ ] GitHub 저장소 링크를 e-class에 제출: {GIT}",
      "- [ ] 저장소에 들어 있는지: `docs/presentation_3rd.pptx`(발표 자료), `git-audit-report.html`(통계 보고서)",
      "- [ ] 배경음악·효과음은 모두 코드로 만든 것이라 영상 설명란에 표기할 곡이 없다(`docs/ASSETS.md`)"]
SCRIPT_OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
print("saved", SCRIPT_OUT.relative_to(ROOT), f"({total}자)")


# ----- 녹화 바탕 영상 (--base): 1쪽 INTRO_T초 + 2쪽 GIT_T초 + 시연 영상 -----
def make_base():
    import shutil
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    demo = ROOT / "shots" / "demo3" / "demo.mp4"          # 원본 화질 (없으면 PPT에 넣은 줄인 영상)
    demo = demo if demo.exists() else VIDEO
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
