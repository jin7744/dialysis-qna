#!/usr/bin/env python3
"""검색창 응급 안내(119 상자 / 바로 투석실 연락 상자) 회귀 시험. 실제 브라우저로 docs/index.html 을 연다.
사용: <playwright 가 있는 python> tests/emergency_test.py [주소]   (주소 없으면 docs/ 를 로컬 서버로 띄움)"""
import functools, http.server, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parent.parent / "docs"
# (검색어, 기대: "119" | "contact" | None)
CASES = [
    ("숨이 차요", "119"), ("가슴이 아파요", "119"), ("가슴이 답답해요", "119"), ("피가 안 멈춰요", "119"),
    ("지혈이 안돼요", "119"), ("심정지", "119"), ("심장정지", "119"), ("반응이 없어요", "119"),
    ("정신이 흐려요", "119"), ("쓰러졌어요", "119"), ("경련", "119"), ("119", "119"),
    ("떨림이 없어요", "contact"), ("떨림 소실", "contact"), ("혈관 소리가 안 나요", "contact"),
    ("투석액이 탁해요", "contact"), ("투석액이 뿌옇게", "contact"), ("복막염", "contact"),
    ("복통", "contact"), ("배가 아파요", "contact"), ("발열", "contact"), ("열이 나요", "contact"),
    ("커피", None), ("닭가슴살", None), ("숨기다", None), ("119kg", None), ("물", None), ("칼륨 7.0", None),
    ("산정특례", None), ("샤워", None),
    ("피 안 멈춰요", "119"), ("출혈이 멈추지 않아요", "119"), ("설사가 안 멈춰요", None),
    # 2026-12-13 코덱스 3차: 숨 관련 부정 표현도 조건부 119 안내를 띄운다(놓치지 않는 쪽).
    ("숨이 안 차다가 갑자기 차요", "119"), ("숨이 안 차는 게 아니라 너무 차요", "119"), ("숨이 편해지지 않아요", "119"),
    ("숨이 편해지지 않고 열이 나요", "119"), ("커피 마시고 설사가 안 멎어요", None), ("피 멎질 않아요", "119"),
    ("피 멎지를 않아요", "119"), ("피 멎질 않아 열이 나요", "119"), ("숨 안 쉬어져요", "119"), ("숨 멎었어요", "119"),
    ("숨 멎음", "119"), ("피가 철철 나요", "119"), ("커피", None), ("닭가슴살", None),
    ("피 안 멎어요", "119"), ("피가 멎지 않아요", "119"), ("숨이 안 차요", "119"), ("숨은 괜찮아요", None), ("숨이 차요", "119"),
]


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else None
    if not url:
        h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DOCS))
        h.log_message = lambda *a: None
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{srv.server_address[1]}/"
    bad = 0
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = b.new_page(viewport={"width": 390, "height": 800})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url)
        for q, want in CASES:
            pg.fill("#q", q)
            pg.wait_for_timeout(60)
            got = "119" if pg.locator("#urgent").is_visible() else "contact" if pg.locator("#contact").is_visible() else None
            ok = got == want
            bad += not ok
            if not ok:
                print(f"[틀림] {q!r}: 기대 {want}, 실제 {got}")
        for q_, cid in [("칼륨?", "potassium"), ("칼륨이 높아요!", "hyperk")]:
            pg.fill("#q", q_); pg.wait_for_timeout(60)
            if not pg.locator(f"#{cid}").is_visible():
                bad += 1; print(f"[틀림] 검색 {q_!r}: #{cid} 안 보임")
        pg.fill("#q", "칼륨"); pg.wait_for_timeout(60)
        if "검색 결과" not in (pg.text_content("#count") or ""):
            bad += 1; print("[틀림] 결과 개수 표시 없음")
        b.close()
    print(f"응급 안내 {len(CASES)}개 중 맞음 {len(CASES) - bad}개" + (f", 페이지 오류 {errs}" if errs else ""))
    sys.exit(1 if bad or errs else 0)


if __name__ == "__main__":
    main()
