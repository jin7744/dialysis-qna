#!/usr/bin/env python3
"""English (US) search-box emergency boxes: 911 box / call-your-center box. Opens docs/en/ in a real browser.
Also checks that the page never shows 119, and that search finds the expected card.
Usage: <python with playwright> tests/emergency_test_en.py [base url]"""
import functools, http.server, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parent.parent / "docs"
CASES = [  # (query, expected box: "911" | "contact" | None)
    ("chest pain", "911"), ("my chest hurts", "911"), ("short of breath", "911"), ("I can't breathe", "911"),
    ("trouble breathing", "911"), ("bleeding won't stop", "911"), ("passed out", "911"), ("fainted", "911"),
    ("seizure", "911"), ("911", "911"), ("Emergency", "911"), ("confused", "911"),
    ("fever", "contact"), ("cloudy fluid", "contact"), ("peritonitis", "contact"), ("belly pain", "contact"),
    ("stomach hurts", "contact"), ("no thrill", "contact"), ("lost the buzz", "contact"), ("chills", "contact"),
    ("pus at exit site", "contact"),
    ("I can’t breathe", "911"), ("bleeding won’t stop", "911"), ("won’t stop bleeding", "911"),
    ("difficulty breathing", "911"), ("can’t catch my breath", "911"), ("unresponsive", "911"),
    ("not responding", "911"), ("chest tightness", "911"), ("I can’t feel the buzz", "contact"),
    ("chestnut", None), ("breathing exercise", None), ("potassium 6.2", None), ("water", None), ("banana", None),
    ("salt substitute", None), ("graft", None), ("weight gain", None), ("feverfew", None),
]
CASES += [  # added after Codex review 2026-12-12
    ("pain in my chest", "911"), ("chest pains", "911"), ("my chest feels tight", "911"), ("gasping for air", "911"),
    ("can't stop bleeding", "911"), ("bleeding that will not stop", "911"), ("my fistula will not stop bleeding", "911"),
    ("severe bleeding", "911"), ("blood spurting from my fistula", "911"), ("slurred speech", "911"), ("my face is drooping", "911"),
    ("weakness on one side", "911"), ("lost consciousness", "911"), ("high potassium irregular heartbeat", "911"), ("9-1-1", "911"),
    ("I can't feel one side of my face and my speech is slurred", "911"), ("fever and gasping for air", "911"),
    ("pain in my chest and fever", "911"), ("chills and chest pains", "911"), ("potassium 6.2 irregular heartbeat", "911"),
    ("my fistula has lost its buzz", "contact"), ("my fistula stopped buzzing", "contact"), ("I can no longer feel the vibration", "contact"),
    ("my graft is not vibrating", "contact"), ("weaker buzz", "contact"), ("my exit site is red", "contact"),
    ("redness around my catheter", "contact"), ("red and swollen fistula", "contact"), ("my catheter dressing is wet", "contact"),
    ("my catheter came out", "contact"), ("cloudiness in used dialysis solution", "contact"), ("pain in the abdomen", "contact"),
    ("my belly is hurting", "contact"),
    ("what is a thrill", None), ("faint buzz in fistula", "contact"), ("emergency dialysis kit", "911"),
    ("I\u2019m confused about my dry weight", "911"), ("stroke prevention", "911"), ("cloudy weather", None), ("2 eggs", None),
    ("3 times a week", None),
]
CASES += [  # Codex round 2 (2026-12-12): regressions and misses
    ("tight chest", "911"), ("tight chest and fever", "911"), ("confusion and fever", "911"), ("I am confused", "911"),
    ("signs of stroke", "911"), ("stroke and fever", "911"), ("I feel confused and have a fever", "911"),
    ("uncontrolled bleeding and chills", "911"), ("fever and I am struggling for breath", "911"),
    ("my left arm is numb and my speech is slurring", "911"), ("potassium 6.2 irregular heartbeats", "911"),
    ("a bulge with severe pain and vomiting", "911"), ("chest tightness and fever", "911"), ("new confusion and fever", "911"),
    ("heavy chest", "911"), ("I think I'm having a stroke", "911"),
    ("how to lower my stroke risk", "911"), ("stroke prevention diet", "911"), ("the diet is confusing", None),
    ("emergency meal plan", "911"), ("a small bulge near my catheter", None), ("faint buzz", "contact"),
]
# 2026-12-13 (Codex round 3): recall first. Harmless questions that mention a warning sign get the
# conditional 911 box ("if you have any of these now"); that trade-off is intended and tested above.
CASES += [
    ("sudden confusion with fever", "911"), ("new confusion on dialysis", "911"), ("sudden confusion, with trouble speaking", "911"),
    ("sudden confusion about where I am", "911"), ("my husband is very confused on dialysis", "911"),
    ("my father is confused by everything and has chills", "911"), ("I feel faint. Pulse is very fast", "911"),
    ("I feel faint, pulse 40", "911"), ("I feel faint. Buzz is gone", "911"), ("I think I'm having a stroke. Risk factors?", "911"),
    ("I am having a heart attack. Risk of death?", "911"), ("medical emergency dialysis patient not waking up", "911"),
    ("sudden confusion", "911"), ("sudden confusion with", "911"),
    ("she suddenly cannot speak", "911"), ("I suddenly can't lift my left arm", "911"), ("sudden left arm weakness", "911"),
    ("sudden numbness in my left hand", "911"), ("my speech is suddenly garbled and I have a fever", "911"),
    ("I am having a hard time breathing", "911"), ("I can't get any air and I have a fever", "911"),
    ("burning pain in the middle of my chest", "911"), ("my fistula is gushing blood", "911"),
    ("I cannot stop my fistula from bleeding", "911"), ("blood won't stop coming out of my fistula and I have chills", "911"),
    ("potassium 6.2 my heartbeat is irregular", "911"), ("my pulse is irregular and potassium is 6.2", "911"),
    ("a bulge near my peritoneal dialysis catheter and I keep vomiting", "911"), ("I have a new bulge and I threw up", "911"),
    ("a new bulge in my belly", "contact"), ("my husband won't wake up", "911"),
    ("can I drink a Slurpee on dialysis", None), ("is it OK to slurp soup on dialysis", None), ("the diet is confusing", None),
    ("a small bulge near my catheter", None), ("faint buzz", "contact"), ("chestnut stuffing", None), ("is a lump normal", None),
]
SEARCH = [("potassium", "potassium"), ("fistula", "access"), ("salt", "salt"), ("hernia", "pd_hernia"),
          ("dry weight", "dryweight"), ("bananas", "potassium"), ("PD potassium", None), ("HD", "water"), ("PD", "exitsite")]


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else None
    if not url:
        h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DOCS))
        h.log_message = lambda *a: None
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{srv.server_address[1]}/"
    bad, total = 0, 0
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = b.new_page(viewport={"width": 390, "height": 800})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url.rstrip("/") + "/en/")
        if "119" in pg.content():
            print("[WRONG] page contains 119"); bad += 1
        for q, want in CASES:
            pg.fill("#q", q); pg.wait_for_timeout(60); total += 1
            got = "911" if pg.locator("#urgent").is_visible() else "contact" if pg.locator("#contact").is_visible() else None
            if got != want:
                bad += 1; print(f"[WRONG] {q!r}: expected {want}, got {got}")
        for q, cid in SEARCH:
            pg.fill("#q", q); pg.wait_for_timeout(60); total += 1
            if cid is None:
                if pg.locator(".qa:visible").count() == 0:
                    bad += 1; print(f"[WRONG] search {q!r} shows nothing")
                continue
            if not pg.locator(f"#{cid}").is_visible():
                bad += 1; print(f"[WRONG] search {q!r} does not show #{cid}")
        for q, want in [("2 eggs", False), ("3 times a week", False), ("potassium 6.2", True), ("my lab result 4.5", True)]:
            pg.fill("#q", q); pg.wait_for_timeout(60); total += 1
            if pg.locator("#numnote").is_visible() != want:
                bad += 1; print(f"[WRONG] number note for {q!r}: expected {want}")
        # 2026-12-13: a topic tab keeps the search words and narrows the results to that topic
        pg.set_viewport_size({"width": 1280, "height": 900})  # on phones the topic list is hidden while searching
        pg.fill("#q", "potassium"); pg.click("button.tab[data-topic='warn']"); pg.wait_for_timeout(60); total += 1
        if pg.input_value("#q") != "potassium" or pg.locator("#potassium").is_visible() or "Call" not in (pg.text_content("#count") or ""):
            bad += 1; print("[WRONG] topic tab should keep the search and narrow it:", pg.text_content("#count"))
        pg.fill("#q", "salt"); pg.wait_for_timeout(60); total += 1
        if not pg.locator("#salt").is_visible():
            bad += 1; print("[WRONG] typing again should search every topic")
        pg.fill("#q", "911"); pg.wait_for_timeout(60); total += 1
        if not pg.locator("#clearall").is_visible():
            bad += 1; print("[WRONG] clear button missing for a number-only search")
        pg.fill("#q", ""); pg.click("a.cwarn") if pg.locator("a.cwarn").is_visible() else pg.evaluate("location.hash='#warn'")
        pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(60)
        pg.evaluate("document.getElementById('warn').classList.add('open')")
        pg.fill("#q", "potassium"); pg.wait_for_timeout(60); total += 1
        if pg.locator("#warn").is_visible():
            bad += 1; print("[WRONG] the warning panel stays open during a new search on a phone")
        b.close()
    print(f"English checks: {total - bad} of {total} right" + (f", page errors {errs}" if errs else ""))
    sys.exit(1 if bad or errs else 0)


if __name__ == "__main__":
    main()
