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
SEARCH = [("potassium", "potassium"), ("fistula", "access"), ("salt", "salt"), ("hernia", "pd_hernia"),
          ("dry weight", "dryweight"), ("cramps", "hd_problems"), ("bananas", "potassium")]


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
            if not pg.locator(f"#{cid}").is_visible():
                bad += 1; print(f"[WRONG] search {q!r} does not show #{cid}")
        b.close()
    print(f"English checks: {total - bad} of {total} right" + (f", page errors {errs}" if errs else ""))
    sys.exit(1 if bad or errs else 0)


if __name__ == "__main__":
    main()
