#!/usr/bin/env python3
"""잘못된 입력을 넣었을 때 build.py 가 반드시 멈추는지 확인하는 회귀 시험.
사용: python3 tests/neg_test.py   (프로젝트를 임시 폴더에 복사해 시험하므로 원본은 건드리지 않음)"""
import shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
FILES = ["build.py", "cards.py", "template.html", "template_q.html", "approved.json"]

# (이름, 고칠 파일, 바꿀 글, 새 글)
CASES = [
    ("혈액투석 1L 한 줄만 + 복막투석 표시", "cards.py",
     '"units": [("diet", "faq", "투석 환자는 물을 많이 마시면")],',
     '"units": [("diet", "span", "수분은 하루에 1 L 정도로", "수분은 하루에 1 L 정도로")],'),
    ("인 조건 줄 빼고 1) 항목만", "cards.py",
     '"units": [("diet", "faq", "건강에 좋다고 알려진 잡곡밥이나")],',
     '"units": [("diet", "span", "1) 1단계: 잡곡, 감자", "° 밥은 잡곡밥 대신")],'),
    ("자주하는 질문을 span 으로", "cards.py",
     '"units": [("hd", "faq", "건체중이란 무엇인가요?")],',
     '"units": [("hd", "span", "건체중이란 무엇인가요?", "건체중이란 무엇인가요?")],'),
    ("반영구도관 직전에서 끊기", "cards.py",
     '("hd", "span", "1. 혈관 접근로", "그러나 항상 몸 밖으로 관이")',
     '("hd", "span", "1. 혈관 접근로", "혈관이 너무 가늘거나 좁아져")'),
    ("염분 절 중간(3번)에서 끊기", "cards.py",
     '"염분량▶▶▶▶▶▶(6개) 이상으로"', '"° 염장식품(장아찌, 젓갈"'),
    ("문단 중간에서 시작", "cards.py",
     '("pd", "span", "1. 복막염(배 안에", "✔ 복막염을 예방하려면")',
     '("pd", "span", "배가 아프거나, 열이 나고", "✔ 복막염을 예방하려면")'),
    ("faq 자리에 일반 문장", "cards.py",
     '("diet", "faq", "투석 환자는 물을 많이 마시면")', '("diet", "faq", "수분은 하루에 1 L")'),
    ("출처 주소 잘못 입력", "cards.py",
     '"url": KDCA + "6707"', '"url": KDCA + "6465"'),
    ("원문 수정일 잘못 입력", "cards.py",
     '"updated": "2026-04-06"', '"updated": "2026-12-01"'),
    ("카드 대상 표시 바꾸기(승인 없이)", "cards.py",
     '"id": "water", "topic": "food", "who": "공통"', '"id": "water", "topic": "food", "who": "혈액투석"'),
    ("카드 하나 빼기(승인 없이)", "cards.py",
     '"id": "pd_exercise"', '"id": "pd_exercise_x"'),
    ("출력 HTML 에 숨김 속성 넣기", "build.py",
     "# ── 검증 1", 'out = out.replace("<p>→ 이런 증상이 나타나면 바로", "<p hidden>→ 이런 증상이 나타나면 바로", 1)\n# ── 검증 1'),
    ("출력 HTML 인용에 글 끼워 넣기", "build.py",
     "# ── 검증 1", 'out = out.replace("<p>복막염은 복막투석에서", "<p><span>괜찮습니다.</span></p><p>복막염은 복막투석에서", 1)\n# ── 검증 1'),
    ("출력 검색용 정보 출처 바꿔치기", "build.py",
     "# ── 검증 1", 'out = out.replace(SOURCES["pd"]["url"].replace("&", "&amp;"), SOURCES["hd"]["url"].replace("&", "&amp;"), 1)\n# ── 검증 1'),
    ("출력 HTML 대상 표시 바꾸기", "build.py",
     "# ── 검증 1", 'out = out.replace(\'<span class="who">복막투석</span>\', \'<span class="who">공통</span>\', 1)\n# ── 검증 1'),
    ("출력 HTML 인용 출처 바꿔치기", "build.py",
     "# ── 검증 1", 'i = out.index("<figcaption"); out = out[:i] + out[i:].replace(SOURCES["pd"]["url"].replace("&", "&amp;"), SOURCES["hd"]["url"].replace("&", "&amp;"), 1)\n# ── 검증 1'),
    ("출력 HTML 인용 수정일 바꾸기", "build.py",
     "# ── 검증 1", 'i = out.index("<figcaption"); out = out[:i] + out[i:].replace("원문 수정일 2026-04-06", "원문 수정일 2026-12-12", 1)\n# ── 검증 1'),
    ("출력 검색용 정보 수정일 바꾸기", "build.py",
     "# ── 검증 1", 'out = out.replace("원문 수정일 2026-04-06", "원문 수정일 2026-12-12", 1)\n# ── 검증 1'),
    ("출처 주소를 다른 사이트로(번호만 같게)", "cards.py",
     '"url": KDCA + "6707"', '"url": "https://example.org/?cntnts_sn=6707"'),
    ("출력 HTML 답 전체 숨기기", "build.py",
     "# ── 검증 1", 'out = out.replace(\'<div class="answer">\', \'<div class="answer" hidden>\', 1)\n# ── 검증 1'),
    ("출력 HTML 안내 숫자 바꾸기(7%→70%)", "build.py",
     "# ── 검증 1", 'out = out.replace("10%에서 7%로", "10%에서 70%로", 1)\n# ── 검증 1'),
    ("진료실 질문 바꾸기(승인 없이)", "cards.py",
     '"이상이 보이면 낮이나 밤에 어디로 연락하면 되나요?"', '"TEST"'),
    ("혈관 접근로 span 이 중간 제목을 넘어 끝나기", "cards.py",
     '("hd", "span", "1. 혈관 접근로", "그러나 항상 몸 밖으로 관이")',
     '("hd", "span", "1. 혈관 접근로", "혈액투석은 전문적인 치료이기")'),
    ("질문 페이지 원문 문단 숨기기", "build.py",
     "# ── 검증 1", 'qpages["peritonitis"] = qpages["peritonitis"].replace("<p>→ 이런 증상", "<p hidden>→ 이런 증상", 1)\n# ── 검증 1'),
    ("질문 페이지 원문에 글 끼워 넣기", "build.py",
     "# ── 검증 1", 'qpages["water"] = qpages["water"].replace("</blockquote>", "<p>괜찮습니다.</p></blockquote>", 1)\n# ── 검증 1'),
    ("질문 페이지 검색용 정보 바꾸기", "build.py",
     "# ── 검증 1", 'qpages["hyperk"] = qpages["hyperk"].replace("MedicalWebPage", "WebPage", 1)\n# ── 검증 1'),
]


def run(tmp):
    r = subprocess.run([sys.executable, "-B", "build.py"], cwd=tmp, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:] or [""], (tmp / "docs/index.html").exists()


bad = 0
with tempfile.TemporaryDirectory() as d:
    base = Path(d) / "base"
    base.mkdir()
    for f in FILES:
        shutil.copy(ROOT / f, base / f)
    shutil.copytree(ROOT / "sources", base / "sources")
    code, last, wrote = run(base)
    print(f"[기준] 고치지 않은 판: 종료코드 {code}, 페이지 씀 {wrote}")
    if code != 0 or not wrote:
        print("기준 판이 실패함 — 시험 중단"); sys.exit(2)
    for i, (name, f, a, b) in enumerate(CASES):
        t = Path(d) / f"c{i}"
        shutil.copytree(base, t, ignore=shutil.ignore_patterns("docs", "__pycache__"))
        src = (t / f).read_text(encoding="utf-8")
        if src.count(a) < 1:
            print(f"[준비 실패] {name}: 바꿀 글을 못 찾음"); bad += 1; continue
        (t / f).write_text(src.replace(a, b, 1), encoding="utf-8")
        code, last, wrote = run(t)
        ok = code != 0 and not wrote
        bad += not ok
        print(f"[{'막음' if ok else '통과됨!'}] {name} — {last[0][:90]}")
print(f"\n{len(CASES)}개 중 막음 {len(CASES) - bad}개")
sys.exit(1 if bad else 0)
