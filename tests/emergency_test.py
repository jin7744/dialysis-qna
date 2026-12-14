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

# 2026-12-14 코덱스 4차: 놓친 응급 표현, 중간에 말이 끼는 경우, 119 낱말이 투석실 안내를 숨기던 문제.
# "119+c" = 두 안내 모두, "119" = 119 안내(투석실 안내는 상관없음), "contact" = 투석실 안내만, None = 둘 다 없음.
CASES += [
    ("숨 완전히 멎었어요", "119"), ("숨 갑자기 멎었어요 열이 나요", "119+c"), ("숨 전혀 안 쉬어요", "119"), ("호흡이 멈췄어요", "119"),
    ("맥박이 없어요", "119"), ("깨워도 안 일어나요", "119"), ("가슴에 통증이 있어요", "119"), ("가슴을 쥐어짜는 통증", "119"),
    ("가슴아파요", "119"), ("갑자기 말이 어눌하고 한쪽 팔에 힘이 빠져요", "119"), ("갑자기 한쪽 눈이 안 보여요", "119"),
    ("뇌졸중", "119"), ("열이 나요,가슴이 아파요", "119+c"), ("열이 나요, 가슴이 아파요", "119+c"), ("숨 갑자기 멎음", "119"),
    ("피 계속 많이 나요", "119"), ("열이 나요 숨이 안 차요", "119+c"), ("투석액이 뿌옇고 숨이 안 차요", "119+c"),
    ("정신이 많이 흐려요", "119"), ("말이 안 나와요", "119"), ("팔이 안 움직여요", "119"),
    ("피곤해요", None), ("피부가 가려워요", None), ("피검사 결과", None), ("심장에 좋은 음식", None), ("주말에 못 가요", None),
    ("입맛이 없어요", None), ("혈액투석 계속 해야 하나요", None), ("다리에 쥐가 나요", None),
]

# 2026-12-14 코덱스 5차
CASES += [
    ("숨은 안 쉬어요", "119"), ("호흡 정지", "119"), ("호흡정지", "119"), ("호흡이 정지됐어요", "119"), ("심장이 안 뛰어요", "119"),
    ("심장이 안 뛰어요 열이 나요", "119+c"), ("맥박이 뛰지 않아요", "119"), ("반응 없어요", "119"), ("반응 전혀 없어요", "119"),
    ("갑자기 한쪽 눈만 안 보여요", "119"), ("갑자기 한쪽 눈으로 안 보여요", "119"), ("갑자기 말을 할 수가 없어요", "119"),
    ("갑자기 한쪽 팔에 힘이 다 빠져요", "119"), ("갑자기 한쪽 팔에 힘이 쭉 빠져요", "119"), ("배가 너무 아파요", "contact"),
    ("배가 너무 아파요 숨이 안 차요", "119+c"), ("갑자기 머리가 깨질 듯이 아파요", "119"), ("갑자기 걷기가 힘들어요", "119"),
    ("투석액이 오늘 아침부터 좀 뿌옇게 나와요", "contact"), ("열량이 높은 음식", None), ("혈관 관리", None), ("눈이 침침해요", None),
    ("배추 먹어도 되나요", None),
]

# 2026-12-14 코덱스 6차 + 같은 증상의 다른 말투(직접 추가)
CASES += [
    ("아버지가 호흡을 하지 않아요", "119"), ("아버지가 숨은 쉬지 않아요", "119"), ("심장이 뛰질 않아요", "119"), ("맥박이 잡히지 않아요", "119"),
    ("갑자기 왼쪽 팔에 힘이 들어가지 않아요", "119"), ("갑자기 한쪽 눈이 보이질 않아요", "119"), ("갑자기 말이 나오지 않아요", "119"),
    ("갑자기 걸을 수가 없어요", "119"), ("심장이 뛰질 않아요 열이 나요", "119+c"), ("배가 너무 아픕니다", "contact"),
    ("복막투석 후 배가 계속 아픕니다", "contact"), ("배가 너무 아픕니다. 숨이 차요", "119+c"), ("빼낸 투석액이 뿌예요", "contact"),
    ("복막투석 배액이 흐립니다", "contact"),
    ("숨을 쉬지 못해요", "119"), ("숨을 못 쉬겠어요", "119"), ("의식이 없어요", "119"), ("불러도 대답을 안 해요", "119"),
    ("깨어나질 않아요", "119"), ("피가 멈추질 않습니다", "119"), ("피가 그치질 않아요", "119"), ("맥이 안 잡혀요", "119"),
    ("다리에 힘이 하나도 없어요", "119"), ("배가 아파서 죽겠어요", "contact"), ("투석액이 우유 같아요", "contact"),
    ("배가 쑤셔요", "contact"), ("물을 얼마나 마셔도 되나요", None), ("말씀 좀 여쭤볼게요", None), ("걷기 운동 해도 되나요", None),
]

# 2026-12-14 Codex round 7: natural sentences written from scratch (appendix A/B)
CASES += [('눈을 감은 채로 흔들어도 대꾸도 움직임도 없어요.', '119'), ('아까까지 뛰던 맥박이 지금은 사라졌어요.', '119'), ('아빠 맥이 끊겼어요.', '119'), ('팔에서 나는 피로 순식간에 수건 세 장이 다 젖었어요.', '119'), ('갑자기 왼팔을 들어 올릴 수가 없어요.', '119'), ('엄마 얼굴 한쪽이 갑자기 축 처졌어요.', '119'), ('갑자기 단어가 뒤죽박죽 섞여서 나와요.', '119'), ('엄마가 갑자기 혀가 꼬인 것처럼 말해요.', '119'), ('아내가 갑자기 문장을 제대로 못 만들어요.', '119'), ('양쪽 눈이 갑자기 뿌옇게 보여요.', '119'), ('갑자기 물건이 두 개씩 보여요.', '119'), ('한쪽 눈에 갑자기 커튼이 내려온 것 같아요.', '119'), ('눈앞에서 갑자기 시야의 절반이 사라졌어요.', '119'), ('몇 초 만에 머리가 쪼개질 것 같은 두통이 생겼어요.', '119'), ('가슴뼈 안쪽이 몹시 아픕니다.', '119'), ('갑자기 심장을 누가 꽉 움켜쥔 것처럼 아파요.', '119'), ('배에서 빼낸 물이 쌀뜨물 같아요.', 'contact'), ('복막투석 관에서 나온 물이 흐려서 속이 안 보여요.', 'contact'), ('빼낸 투석액에 하얗게 안개가 낀 것 같아요.', 'contact'), ('복막투석 하고부터 배꼽 주변이 욱신거려요.', 'contact'), ('지금 체온이 38.6도예요.', 'contact'), ('복막투석 중인데 체온계에 38도 5부라고 떠요.', 'contact'), ('아빠 몸이 불덩이 같아서 재 보니 39도예요.', 'contact'), ('아침부터 투석하는 팔이 안 떨려요.', 'contact'), ('동정맥루에서 나던 윙윙 소리가 뚝 끊겼어요.', 'contact'), ('밤사이에 투석하는 팔에서 부르르하던 게 없어졌어요.', 'contact'), ('투석관 주변 피부가 빨갛고 뜨거워요.', 'contact'), ('출구 부위가 감염된 것처럼 벌겋고 아파요.', 'contact'), ('가슴에 넣은 투석관 옆으로 초록색 진물이 흘러요.', 'contact'), ('복막투석 줄이 나오는 데가 빨개지고 따가워요.', 'contact'), ('도관 출구에서 냄새가 나고 누런 분비물이 묻어요.', 'contact')]
GENERAL = ['하루에 물을 얼마나 마셔도 되나요?', '투석하면서 여행 가도 되나요?', '카테터 있으면 샤워해도 되나요?', '칼륨 많은 음식이 뭐예요?', '투석하면서 직장 다닐 수 있나요?', '운동은 어떤 게 좋아요?', '혈관 관리는 어떻게 하나요?', '바나나 먹어도 되나요?', '투석 후에 왜 피곤해요?', '커피 마셔도 되나요?', '복막투석이 뭐예요?', '인 많은 음식 알려 주세요']
UNKNOWN = '아빠 상태가 좀 이상한데 어떻게 해야 하나요'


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
            pg.wait_for_timeout(40)
            u, c = pg.locator("#urgent").is_visible(), pg.locator("#contact").is_visible()
            ok = {"119": u, "119+c": u and c, "contact": c and not u, None: not u and not c}[want]
            bad += not ok
            if not ok:
                print(f"[틀림] {q!r}: 기대 {want}, 실제 119={u} 투석실={c}")
        # 문장 중간에 말을 끼워 넣어도 119 안내가 사라지면 안 된다. 쉼표 뒤 공백 없이 이어 붙여도 마찬가지.
        variants = []
        for q, want in CASES:
            if want not in ("119", "119+c") or q == "119":
                continue
            w = q.split()
            for i in range(1, len(w)):
                if (w[i - 1], w[i][:1]) == ("두", "개"):
                    continue   # "두 개" is one unit
                for f in ("갑자기", "완전히", "전혀", "많이", "너무"):
                    variants.append(" ".join(w[:i] + [f] + w[i:]))
            variants += ["열이 나요," + q, q + ",열이 나요", q.replace(" ", ",", 1)]
        lost = pg.evaluate("""vs => { const q = document.getElementById('q'), u = document.getElementById('urgent'), out = [];
            for (const v of vs) { q.value = v; q.dispatchEvent(new Event('input')); if (u.hidden) out.push(v); } return out; }""", variants)
        if lost:
            bad += 1; print(f"[틀림] 중간에 말을 넣은 {len(variants)}개 중 {len(lost)}개에서 119 안내가 사라짐. 예: {lost[:10]}")
        else:
            print(f"중간 삽입 변형 {len(variants)}개 모두 119 유지")
        # the call-your-center box must also survive words added in the middle (Codex round 5)
        cvars = []
        for q, want in CASES:
            if want in ("contact", "119+c"):
                w = q.split()
                cvars += [" ".join(w[:i] + [f] + w[i:]) for i in range(1, len(w)) for f in ("갑자기", "완전히", "전혀", "많이", "너무")]
        clost = pg.evaluate("""vs => { const q = document.getElementById('q'), c = document.getElementById('contact'), out = [];
            for (const v of vs) { q.value = v; q.dispatchEvent(new Event('input')); if (c.hidden) out.push(v); } return out; }""", cvars)
        if clost:
            bad += 1; print(f"[WRONG] {len(clost)} of {len(cvars)} center-box variants lost the box, e.g. {clost[:8]}")
        else:
            print(f"center-box middle-word variants: {len(cvars)}, all kept")
        # full-sentence questions must find something, and the safety list shows whenever nothing matches exactly
        nores = []
        for g in GENERAL:
            pg.fill("#q", g); pg.wait_for_timeout(30)
            if pg.locator(".qa:not([hidden])").count() == 0:
                nores.append(g)
        if nores:
            bad += 1; print(f"[WRONG] full-sentence questions with no result: {nores}")
        else:
            print(f"full-sentence questions: {len(GENERAL)}, all found questions")
        pg.fill("#q", UNKNOWN); pg.wait_for_timeout(30)
        if not pg.locator("#symnote").is_visible():
            bad += 1; print("[WRONG] safety list not shown for an unrecognised sentence")
        pg.fill("#q", CASES[0][0]); pg.wait_for_timeout(30)
        if pg.locator("#symnote").is_visible() and pg.locator("#urgent").is_visible():
            bad += 1; print("[WRONG] safety list shown on top of the alert box")
        pg.fill("#q", ""); pg.wait_for_timeout(30)
        if pg.locator("#symnote").is_visible():
            bad += 1; print("[WRONG] safety list shown with an empty search")
        # invariant (Codex round 8): any typed search shows the 911/119 box or the short safety note, whatever else matched
        allq = [q for q, _ in CASES] + GENERAL + [("열이 나요, " if "119" in str(CASES) else "Fever. ") + q for q, w in CASES if w]
        nosafe = pg.evaluate("""vs => { const q = document.getElementById('q'), u = document.getElementById('urgent'), s = document.getElementById('symnote'), out = [];
            for (const v of vs) { q.value = v; q.dispatchEvent(new Event('input')); if (u.hidden && s.hidden) out.push(v); } return out; }""", allq)
        if nosafe:
            bad += 1; print(f"[WRONG] {len(nosafe)} of {len(allq)} searches showed neither the emergency box nor the safety note: {nosafe[:6]}")
        else:
            print(f"every search shows the emergency box or the safety note: {len(allq)} checked")
        quiet = pg.evaluate("""() => { const q = document.getElementById('q'), u = document.getElementById('urgent'), out = [];
            const texts = [...document.querySelectorAll('.qa summary, .qk, .tab')].map(e => [e.closest('.qa') ? e.closest('.qa').dataset.topic : '', e.textContent.trim()]);
            for (const [t, v] of texts) { q.value = v; q.dispatchEvent(new Event('input')); if (!u.hidden && t !== 'warn') out.push(v); }
            q.value = ''; q.dispatchEvent(new Event('input')); return out; }""")
        if quiet:
            bad += 1; print(f"[틀림] 일반 질문 제목·버튼에 119 안내가 뜸: {quiet}")
        pg.fill("#q", "칼륨"); pg.wait_for_timeout(40)
        if not pg.locator("button.tab >> nth=1").is_visible():
            bad += 1; print("[틀림] 휴대폰에서 검색 중 주제 버튼이 숨겨짐")
        for word in ("투석액이", "칼륨", "물", "혈관"):
            pg.fill("#q", word); pg.wait_for_timeout(40)
            base = set(pg.eval_on_selector_all(".qa:not([hidden])", "es => es.map(e => e.id)"))
            for t in pg.eval_on_selector_all("button.tab", "es => es.map(e => e.dataset.topic)"):
                pg.click(f"button.tab[data-topic='{t}']"); pg.wait_for_timeout(30)
                got = set(pg.eval_on_selector_all(".qa:not([hidden])", "es => es.map(e => e.id)"))
                if not got <= base:
                    bad += 1; print(f"[틀림] 주제 {t}가 검색 {word!r} 결과를 넓힘: {sorted(got - base)}"); break
        pg.fill("#q", ""); pg.click("button.tab >> nth=-1"); pg.click(".qk >> nth=0"); pg.wait_for_timeout(40)
        if pg.locator(".qa:not([hidden])").count() == 0:
            bad += 1; print("[틀림] 자주 찾는 말 버튼이 이전 주제에 갇힘")
        pg.fill("#q", ""); pg.click("a.cwarn"); pg.wait_for_timeout(60); pg.go_back(); pg.wait_for_timeout(120)
        if pg.evaluate("document.getElementById('warn').classList.contains('open')"):
            bad += 1; print("[틀림] 뒤로 가기 후에도 안내판이 열려 있음")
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
