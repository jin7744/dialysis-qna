#!/usr/bin/env python3
"""Negative tests for build_en.py: every broken input must stop the build and write nothing.
Usage: python3 tests/neg_test_en.py   (runs on temporary copies; the project is not touched)"""
import shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
FILES = ["build_en.py", "cards_en.py", "template.html", "template_en.html", "template_q_en.html", "approved_en.json"]  # + sources/, tools/fetch_niddk.py
HOOK = "# ── check 1"

CASES = [  # (name, file, old, new[, text the failure message must contain])
    ("section containing a table", "cards_en.py", '("hd", "sec", "Take care of your access")',
     '("hd", "sec", "Dialysis center and home hemodialysis comparison")'),
    ("heading text not exact", "cards_en.py", '("pd", "sec", "Infection")', '("pd", "sec", "Infect")'),
    ("heading appears twice", "cards_en.py", '("hdfood", "lead", "What do I need to know about phosphorus?")',
     '("hdfood", "sec", "Talk with Your Renal Dietitian")'),
    ("heading with no text of its own (lead)", "cards_en.py", '("pd", "sec", "Daily routine")',
     '("pd", "lead", "What changes will I have to make when I start peritoneal dialysis?")'),
    ("licence not checked", "cards_en.py", '"status": "ok",', '"status": "unknown",'),
    ("review date not in snapshot", "cards_en.py", '"Hemodialysis", "url": NIDDK_BASE + "hemodialysis",\n               "reviewed": "January 2018"',
     '"Hemodialysis", "url": NIDDK_BASE + "hemodialysis",\n               "reviewed": "January 2020"', "Last Reviewed January 2020"),
    ("source URL not NIDDK", "cards_en.py", 'NIDDK_BASE = "https://www.niddk.nih.gov/', 'NIDDK_BASE = "https://example.com/'),
    ("Korean emergency number in the question-page footer", "template_q_en.html", "No ads and no sign-up.",
     "No ads and no sign-up. Emergency: 119.", "contains 119"),
    ("Korean text on the index page", "template_en.html", "No ads and no sign-up.", "No ads and no sign-up. 광고 없음.",
     "Korean text in the English edition"),
    ("911 line removed from question pages", "template_q_en.html", "close this site and call 911.", "close this site.", "no 'call 911' line"),
    ("question title changed without approval", "cards_en.py", '"q": "Why do I have to watch phosphorus?"', '"q": "Why watch phosphorus?"', "approved_en.json"),
    ("audience label text changed (who display)", "cards_en.py", '"pd": "Peritoneal dialysis",', '"pd": "Hemodialysis",', "approved_en.json"),
    ("topic changed without approval", "cards_en.py", '"id": "salt", "topic": "food"', '"id": "salt", "topic": "life"', "approved_en.json"),
    ("search keys changed without approval", "cards_en.py", '"keys": "hernia bulge', '"keys": "bulge', "approved_en.json"),
    ("held card put back", "cards_en.py", '    # ── Food and fluids ──', '    {"id": "hd_problems", "topic": "life", "who": "hd", "q": "x", "keys": "x", "ask": ["x"], "units": [("hd", "sec", "What are possible problems from hemodialysis?")]},\n    # ── Food and fluids ──', "HOLD"),
    ("911 call button number changed", "template_q_en.html", 'href="tel:911"', 'href="tel:119x"', "safety bar and call button"),
    ("CSS hides our notes", "template.html", ".note{background:var(--amber-soft);", ".note{display:none;background:var(--amber-soft);", "CSS hides .note"),
    ("answer hidden with attribute", "build_en.py", HOOK, 'qpages["potassium"] = qpages["potassium"].replace(\'<article class="answer">\', \'<article class="answer" hidden>\', 1)\nqgenerated["potassium"] = qpages["potassium"]\n' + HOOK, "hidden"),
    ("question page robots changed alone", "build_en.py", HOOK, 'qpages["salt"] = qpages["salt"].replace(ROBOTS, "index, nofollow", 1)\nqgenerated["salt"] = qpages["salt"]\n' + HOOK, "robots meta"),
    ("phone-only CSS hides our notes", "template.html", "@media (prefers-reduced-motion:no-preference){", "@media (max-width:600px){.note{display:none}}\n@media (prefers-reduced-motion:no-preference){", "CSS hides .note"),
    ("inline style hides the safety bar", "template_en.html", '<div class="safety"', '<div style="display:none" class="safety"', "inline style"),
    ("call button shows 119 as character codes", "template_en.html", 'Emergency: call 911<small>', 'Emergency: call &#49;&#49;&#57;<small>', "hidden 119"),
    ("911 detection switched off in search", "template_en.html", "urgent.hidden=!any(U_RE,q.value);", "urgent.hidden=true;", "_script_index"),
    ("own paragraph put in front of an answer", "build_en.py", HOOK, 'qpages["water"] = qpages["water"].replace(\'<article class="answer">\', \'<article class="answer"><p>Drink as much as you like.</p>\', 1)\nqgenerated["water"] = qpages["water"]\n' + HOOK, "besides the approved answer"),
    # Codex round 3 bypasses (2026-12-13)
    ("phone CSS hides notes, spaced colon", "template.html", "@media (prefers-reduced-motion:no-preference){", "@media(max-width:600px){.note{display : none}}\n@media (prefers-reduced-motion:no-preference){", "CSS hides .note"),
    ("screen+print media hides notes", "template.html", "@media (prefers-reduced-motion:no-preference){", "@media screen,print{.note{display:none}}\n@media (prefers-reduced-motion:no-preference){", "CSS hides .note"),
    ("call bar hidden on phones via min-width", "template.html", "@media (prefers-reduced-motion:no-preference){", "@media(min-width:320px){.callbar{display:none}}\n@media (prefers-reduced-motion:no-preference){", "CSS hides .callbar"),
    ("@supports hides safety bar", "template.html", "@media (prefers-reduced-motion:no-preference){", "@supports(display:grid){.safety{display:none}}\n@media (prefers-reduced-motion:no-preference){", "CSS hides .safety"),
    ("id rule hides the 911 alert", "template.html", "@media (prefers-reduced-motion:no-preference){", "#urgent{display:none!important}\n@media (prefers-reduced-motion:no-preference){", "CSS hides #urgent"),
    ("note opacity 0.0", "template.html", "@media (prefers-reduced-motion:no-preference){", ".note{opacity:0.0}\n@media (prefers-reduced-motion:no-preference){", "CSS hides .note"),
    ("transparent safety text", "template.html", "@media (prefers-reduced-motion:no-preference){", ".safety{color:transparent}\n@media (prefers-reduced-motion:no-preference){", "CSS hides .safety"),
    ("extra <style> in English template", "template_en.html", "</head>", "<style>.safety{display:none}</style>\n</head>", "CSS hides .safety"),
    ("single-quoted inline style", "template_en.html", '<div class="safety"', "<div style='display:none' class=\"safety\"", "inline style"),
    ("upper-case STYLE attribute", "template_en.html", '<div class="safety"', '<div STYLE="display:none" class="safety"', "inline style"),
    ("hidden strong in safety bar", "template_en.html", "<strong>In an emergency", "<strong hidden>In an emergency", "hidden/inert"),
    ("hidden call bar", "template_en.html", '<nav class="callbar"', '<nav hidden class="callbar"', "hidden/inert"),
    ("119 split by a span", "template_en.html", "This site does not replace medical care.</p>", "Call 1<span>1</span>9.</p>", "contains 119"),
    ("second phone link", "template_en.html", "This site does not replace medical care.</p>", 'This site does not replace medical care. <a href="tel:112">112</a></p>', "phone link other"),
    ("module script added", "template_en.html", "</body>", '<script type="module">document.getElementById("urgent").remove()</script>\n</body>', "_script_index"),
    ("alert text loses 911", "template_en.html", "stop reading and call 911:", "stop reading:", "_safety_index"),
    ("paragraph before the answer article", "template_q_en.html", '<article class="answer">', '<p>Drink as much as you like.</p>\n  <article class="answer">', "_file_template_q_en.html"),
    ("paragraph after an index permalink", "build_en.py", 'Print this question</a></p>\n  </div>', 'Print this question</a></p><p>Skip dialysis if tired.</p>\n  </div>', "besides the approved answer"),
    ("answer_html adds our own paragraph", "build_en.py", "def answer_html(c):\n", "def answer_html(c):\n    c = dict(c, note=(c.get('note') or '') + ' Extra advice.')\n", "_code_render"),
    ("saved NIDDK page edited, text snapshot not", "sources/en/niddk_pd.html", "One of the most serious problems related to peritoneal dialysis is infection.", "Infection is rare.", "text snapshot differs"),
    ("ask list changed without approval", "cards_en.py", '"ask": ["Who do I call, day or night', '"ask": ["Do I need to call anyone', "approved_en.json"),
    ("words inserted into a quote", "build_en.py", HOOK,
     'out = out.replace("</blockquote>", "<p>This is fine.</p></blockquote>", 1)\n' + HOOK),
    ("quoted paragraph hidden", "build_en.py", HOOK,
     'out = out.replace("<li>fever</li>", "<li hidden>fever</li>", 1)\n' + HOOK),
    ("quoted list item removed on question page", "build_en.py", HOOK,
     'qpages["peritonitis"] = qpages["peritonitis"].replace("<li>fever</li>", "", 1)\n' + HOOK),
    ("question page JSON-LD changed", "build_en.py", HOOK,
     'qpages["potassium"] = qpages["potassium"].replace("MedicalWebPage", "WebPage", 1)\n' + HOOK),
    ("source attribution swapped", "build_en.py", HOOK,
     'out = out.replace("Eating &amp; Nutrition for Hemodialysis</a>", "Hemodialysis</a>", 1)\n' + HOOK),
]


def run(tmp):
    r = subprocess.run([sys.executable, "-B", "build_en.py"], cwd=tmp, capture_output=True, text=True)
    global out
    out = r.stdout + r.stderr
    fl = [l for l in out.splitlines() if "FAIL" in l] or out.strip().splitlines()[-1:] or [""]
    return r.returncode, fl, (tmp / "docs/en/index.html").exists()


bad = 0
with tempfile.TemporaryDirectory() as d:
    base = Path(d) / "base"
    base.mkdir()
    for f in FILES:
        shutil.copy(ROOT / f, base / f)
    shutil.copytree(ROOT / "sources", base / "sources")
    (base / "tools").mkdir()
    shutil.copy(ROOT / "tools/fetch_niddk.py", base / "tools/fetch_niddk.py")
    code, last, wrote = run(base)
    print(f"[base] unchanged copy: exit {code}, wrote {wrote}")
    if code != 0 or not wrote:
        print("base copy failed — stopping"); sys.exit(2)
    for i, case in enumerate(CASES):
        name, f, a, b = case[:4]
        why = case[4] if len(case) > 4 else None
        t = Path(d) / f"c{i}"
        shutil.copytree(base, t, ignore=shutil.ignore_patterns("docs", "__pycache__"))
        src = (t / f).read_text(encoding="utf-8")
        if src.count(a) != 1:
            print(f"[SETUP FAIL] {name}: text to change found {src.count(a)} times"); bad += 1; continue
        (t / f).write_text(src.replace(a, b, 1), encoding="utf-8")
        code, last, wrote = run(t)
        ok = code != 0 and not wrote and (why is None or why in out)
        bad += not ok
        print(f"[{'blocked' if ok else 'PASSED THROUGH OR WRONG REASON!'}] {name} — {last[0].strip()[:100]}")
print(f"\n{len(CASES) - bad} of {len(CASES)} blocked")
sys.exit(1 if bad else 0)
