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
# 2026-12-14 (Codex round 4): real emergencies that were missed, words added in the middle, and the
# call-your-center box that a 911 word used to hide. "911+c" = both boxes; "911" = 911 box (center box either way);
# "contact" = center box only; None = neither box.
CASES += [
    ("my father isn't breathing", "911"), ("my father isn't breathing and has a fever", "911+c"), ("he is not even breathing", "911"),
    ("he is not even breathing and has a fever", "911+c"), ("I can't get him to wake up", "911"), ("I suddenly lost vision in one eye", "911"),
    ("I cannot say a word and my right arm won't move", "911"), ("my left arm suddenly won't move", "911"),
    ("blood is spraying out of my fistula", "911"), ("bleeding nonstop from my fistula", "911"), ("I can't get the bleeding under control", "911"),
    ("my access is bleeding very heavily and I have chills", "911+c"), ("my access is bleeding very heavily", "911"),
    ("chest feels like it's being crushed", "911"), ("I have a racing heartbeat and potassium 6.2", "911"), ("I feel very faint", "911"),
    ("chest on the left side suddenly hurts", "911"),
    ("my fistula is bleeding through the towels I keep wrapping around my arm and won't stop", "911"),
    ("I have cloudy dialysate", "contact"), ("I have cloudy dialysate and need an emergency contact", "911+c"),
    ("my fistula has lost its buzz", "contact"), ("my fistula has lost its buzz emergency contact", "911+c"),
    ("fever", "contact"), ("fever after stroke prevention class", "911+c"), ("he had a seizure", "911"), ("no pulse", "911"),
    ("how much blood is removed during dialysis", None), ("blood pressure medicine", None), ("my blood pressure is high", None),
    ("blood test results", None), ("side effects of dialysis", None), ("can I use numbing cream", None),
    ("breathing exercise", None), ("is a lump normal", None),
]
# 2026-12-14 (Codex round 5)
CASES += [
    ("he is not responding", "911"), ("he is not even responding", "911"), ("my dad is not even responding and has a fever", "911+c"),
    ("no pulse", "911"), ("no detectable pulse", "911"), ("he passed out", "911"), ("he passed right out", "911"),
    ("my access is bleeding a lot", "911"), ("my access is bleeding a whole lot", "911"), ("he isn't responding", "911"),
    ("she has stopped responding", "911"), ("he won't respond", "911"), ("he is barely breathing", "911"),
    ("I am struggling for air", "911"), ("sudden trouble walking", "911"), ("I have a sudden severe headache", "911"),
    ("my dialysate is cloudy", "contact"), ("my dialysate is suddenly very cloudy", "contact"),
    ("my used dialysis fluid is cloudy and I need an emergency contact", "911+c"),
    ("my used dialysis fluid has become very cloudy and I need an emergency contact", "911+c"),
    ("my belly really hurts a lot today", "contact"), ("the bulge near my catheter is getting larger", "contact"),
    ("my catheter has slowly come out", "contact"), ("can I feel the pulse in my fistula", None), ("headache after dialysis", None),
    ("how far can I walk after dialysis", None),
]
# 2026-12-14 (Codex round 6) plus our own variants of the same symptoms
CASES += [
    ("My dad hasn't been breathing for a minute.", "911"), ("My father hasn't taken a breath in a minute.", "911"),
    ("My dad hasn't responded in two minutes.", "911"), ("He hasn't responded for a minute and has a fever.", "911+c"),
    ("His heart isn't beating.", "911"), ("My dad has lost his pulse.", "911"), ("My fistula is bleeding profusely.", "911"),
    ("There's a ton of blood coming out of my fistula.", "911"), ("I'm on PD and I have a bad stomachache.", "contact"),
    ("I have a stomachache and chest pain.", "911+c"), ("My dialysate's cloudy.", "contact"), ("My used dialysis fluid looks hazy.", "contact"),
    ("My used dialysis fluid looks hazy and I have chest pain.", "911+c"),
    ("she's not breathing", "911"), ("he stopped breathing", "911"), ("I can't feel a pulse", "911"), ("his heart stopped", "911"),
    ("there's blood everywhere", "911"), ("my fistula burst", "911"), ("he doesn't respond when I shake him", "911"),
    ("she won't wake up and her lips are blue", "911"), ("he's barely breathing and very pale", "911"),
    ("my belly is killing me", "contact"), ("my PD bag looks milky", "contact"), ("the drain bag is murky", "contact"),
    ("what does a healthy heart need", None), ("is a stomach bug common", None), ("can I lose weight on dialysis", None),
]
# 2026-12-14 Codex round 7: natural sentences written from scratch (appendix A/B)
CASES += [('My husband quit breathing a few seconds ago.', '911'), ("He went limp and doesn't react when I call his name.", '911'), ("His eyes are closed and he won't answer me or move.", '911'), ('His pulse disappeared while I was checking it.', '911'), ('I suddenly lost all strength in my left hand and leg.', '911'), ('Dad started talking gibberish out of nowhere.', '911'), ('My wife suddenly started staggering all over the place.', '911'), ('He keeps falling to the left when he walks and it started out of nowhere.', '911'), ("My head suddenly hurts so bad I can't think.", '911'), ('I just got a splitting headache in a matter of seconds.', '911'), ('Dad says it suddenly feels like his head is going to explode.', '911'), ("I just got a sudden sharp pain in my head that's unbearable.", '911'), ('It feels like an elephant is sitting on my chest.', '911'), ("I've got a bad ache behind my breastbone.", '911'), ("It suddenly feels like someone's squeezing my heart.", '911'), ('The stuff coming out of my belly looks like skim milk today.', 'contact'), ('I can barely see through the liquid in my drain bag anymore.', 'contact'), ('My temperature is 102 degrees Fahrenheit right now.', 'contact'), ('Mom is running a temp of 101.5 after her treatment.', 'contact'), ("My thermometer says 39°C and I'm on PD.", 'contact'), ("I have a high temperature and I'm shivering.", 'contact'), ("Dad's burning up and his temperature is 103.", 'contact'), ("My fistula used to hum but now it's completely quiet.", 'contact'), ('The buzzing in my arm disappeared overnight.', 'contact'), ('The skin around my dialysis tube is red and hot.', 'contact'), ("There's thick green drainage around my chest catheter.", 'contact'), ('The skin where my PD line comes out is red and painful.', 'contact'), ('My catheter exit site smells bad and has yellow discharge.', 'contact')]
GENERAL = ['How much fluid can I drink each day?', 'Can I travel while on dialysis?', 'Is it okay to shower with a catheter?', 'What foods are high in potassium?', 'Can I keep working on dialysis?', 'How long does a dialysis session take?', 'What exercise is safe for me?', 'How do I take care of my fistula?', 'Can I eat bananas?', 'Why do I feel tired after dialysis?', 'Can I drink coffee?', 'What is peritoneal dialysis?']
UNKNOWN = 'my dad just looks really strange right now please help'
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
            pg.fill("#q", q); pg.wait_for_timeout(40); total += 1
            u, c = pg.locator("#urgent").is_visible(), pg.locator("#contact").is_visible()
            ok = {"911": u, "911+c": u and c, "contact": c and not u, None: not u and not c}[want]
            if not ok:
                bad += 1; print(f"[WRONG] {q!r}: expected {want}, got 911={u} center={c}")
        # Words added in the middle must never hide the 911 box (Codex round 4: "not EVEN breathing").
        fixed = {("heart", "attack"), ("cardiac", "arrest"), ("short", "of"), ("of", "breath"), ("out", "of"), ("shortness", "of"),
                 ("one", "side"), ("left", "side"), ("right", "side"), ("threw", "up"), ("throw", "up"), ("thrown", "up"), ("exit", "site")}  # set phrases
        variants = []
        for q, want in CASES:
            if want not in ("911", "911+c"):
                continue
            w = q.split()
            for i in range(1, len(w)):
                if (w[i - 1].lower().strip(".,"), w[i].lower().strip(".,")) in fixed:
                    continue
                for f in ("even", "really", "suddenly", "very"):
                    variants.append(" ".join(w[:i] + [f] + w[i:]))
        lost = pg.evaluate("""vs => { const q = document.getElementById('q'), u = document.getElementById('urgent'), out = [];
            for (const v of vs) { q.value = v; q.dispatchEvent(new Event('input')); if (u.hidden) out.push(v); } return out; }""", variants)
        total += 1
        if lost:
            bad += 1; print(f"[WRONG] {len(lost)} of {len(variants)} middle-word variants lost the 911 box, e.g. {lost[:8]}")
        else:
            print(f"middle-word variants: {len(variants)}, 911 kept in all")
        # Card titles, topic names and quick buttons stay quiet unless the card is itself about a warning sign.
        # the call-your-center box must also survive words added in the middle (Codex round 5)
        cvars = []
        for q, want in CASES:
            if want in ("contact", "911+c"):
                w = q.split()
                cvars += [" ".join(w[:i] + [f] + w[i:]) for i in range(1, len(w)) for f in ("even", "really", "suddenly", "very")
                          if (w[i - 1].lower(), w[i].lower()) not in fixed]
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
        total += 1
        if quiet:
            bad += 1; print(f"[WRONG] ordinary titles/buttons raise the 911 box: {quiet}")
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
        # 2026-12-14: tested on a phone width; topics stay usable while searching
        pg.fill("#q", "potassium"); pg.wait_for_timeout(40); total += 1
        if not pg.locator("button.tab[data-topic='warn']").is_visible():
            bad += 1; print("[WRONG] topic buttons are hidden while searching on a phone")
        pg.click("button.tab[data-topic='warn']"); pg.wait_for_timeout(60); total += 1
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
        for word in ("solution", "dialysis", "fluid", "fistula"):
            total += 1
            pg.fill("#q", word); pg.wait_for_timeout(40)
            base = set(pg.eval_on_selector_all(".qa:not([hidden])", "es => es.map(e => e.id)"))
            for t in pg.eval_on_selector_all("button.tab", "es => es.map(e => e.dataset.topic)"):
                pg.click(f"button.tab[data-topic='{t}']"); pg.wait_for_timeout(30)
                got = set(pg.eval_on_selector_all(".qa:not([hidden])", "es => es.map(e => e.id)"))
                if not got <= base:
                    bad += 1; print(f"[WRONG] topic {t} widened the search {word!r}: {sorted(got - base)}"); break
        total += 1
        pg.fill("#q", ""); pg.click("button.tab[data-topic='warn']"); pg.click(".qk >> nth=0"); pg.wait_for_timeout(40)
        if pg.locator(".qa:not([hidden])").count() == 0 or pg.get_attribute("button.tab[data-topic='all']", "aria-pressed") != "true":
            bad += 1; print("[WRONG] a common-search button should search every topic")
        total += 1
        pg.fill("#q", ""); pg.click("a.cwarn"); pg.wait_for_timeout(60); pg.go_back(); pg.wait_for_timeout(120)
        if pg.evaluate("document.getElementById('warn').classList.contains('open')"):
            bad += 1; print("[WRONG] the back button leaves the warning panel open")
        b.close()
    print(f"English checks: {total - bad} of {total} right" + (f", page errors {errs}" if errs else ""))
    sys.exit(1 if bad or errs else 0)


if __name__ == "__main__":
    main()
