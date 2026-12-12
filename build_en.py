#!/usr/bin/env python3
"""cards_en.py + NIDDK snapshots -> docs/en/index.html and docs/en/q/<id>/index.html (English, United States).

Same rules as build.py (Korean):
- quote only whole units: a heading and everything under it ("sec"), or a heading and its text up to its
  first sub-heading ("lead");
- rebuild every page from the source lines after writing it in memory, compare character by character,
  and write nothing if anything differs;
- approval lock in approved_en.json (change -> human check -> --approve);
- emergency number for this edition is 911. The build stops if "119" appears anywhere in the English output."""
import hashlib, html, json, re, sys
from pathlib import Path
from cards_en import SOURCES, CARDS, TOPICS, CHECKED, WHO, HOLD
sys.path.insert(0, str(Path(__file__).parent / "tools"))
from fetch_niddk import extract as niddk_extract

ROOT = Path(__file__).parent
e = html.escape
squash = lambda s: re.sub(r"\s+", "", s)
APPROVE = "--approve" in sys.argv

SITE = "https://tuseok.kr"      # one setting per language; moves when an international domain is chosen
BASE = "/en/"
INDEX = False   # 2026-12-12 코덱스 2차 재검수 NO-GO(응급 검색 회귀·access_care·검사 구멍). 고친 뒤 재검수 통과하면 True
DRAFT = True
EMERGENCY = "911"
LEVEL = {"H2": 1, "H3": 2, "H4": 3}
topic_name = dict(TOPICS)

# ── sources: licence must be checked, file must exist and carry the stated review date ──
src_lines = {}
for k, v in SOURCES.items():
    lic = v.get("license") or {}
    if lic.get("status") != "ok" or not lic.get("url", "").startswith("https://"):
        sys.exit(f"[FAIL] source {k}: licence not checked (status must be 'ok' with a licence page URL)")
    if not v["url"].startswith("https://www.niddk.nih.gov/"):
        sys.exit(f"[FAIL] source {k}: URL is not an NIDDK page")
    raw = (ROOT / v["file"].replace(".txt", ".html")).read_text(encoding="utf-8")
    if f"Last Reviewed {v['reviewed']}" not in re.sub(r"\s+", " ", raw):
        sys.exit(f"[FAIL] source {k}: 'Last Reviewed {v['reviewed']}' not found in the snapshot")
    src_lines[k] = [tuple(l.split("\t", 1)) for l in (ROOT / v["file"]).read_text(encoding="utf-8").splitlines() if l.strip()]
    if [tuple(x) for x in niddk_extract(raw)] != src_lines[k]:
        sys.exit(f"[FAIL] source {k}: text snapshot differs from what the saved NIDDK page gives (re-run tools/fetch_niddk.py)")


def resolve(unit):
    src, mode, head = unit
    L = src_lines[src]
    hits = [i for i, (kind, t) in enumerate(L) if kind in LEVEL and t == head]
    if len(hits) != 1:
        sys.exit(f"[FAIL] {src} heading '{head}' found {len(hits)} times (must be exactly 1)")
    i = hits[0]
    lv = LEVEL[L[i][0]]
    j = i + 1
    if mode == "sec":
        while j < len(L) and not (L[j][0] in LEVEL and LEVEL[L[j][0]] <= lv):
            j += 1
    elif mode == "lead":
        while j < len(L) and L[j][0] not in LEVEL:
            j += 1
    else:
        sys.exit(f"[FAIL] unknown mode {mode}")
    body = L[i + 1:j]
    if not any(k in ("P", "LI", "OL") for k, _ in body):
        sys.exit(f"[FAIL] {src} '{head}': no text under the heading")
    if any(k == "TABLE" for k, _ in body):
        sys.exit(f"[FAIL] {src} '{head}': contains a table that this site cannot show word for word")
    if mode == "lead" and body and body[-1][1].rstrip().endswith(":"):
        sys.exit(f"[FAIL] {src} '{head}': lead ends with ':' — the list it introduces is cut off")
    return L[i:j]


def render(lines):
    out, inlist = [], None
    for kind, t in lines:
        if kind in ("LI", "OL"):
            tag = "ol" if kind == "OL" else "ul"
            if inlist != tag:
                if inlist:
                    out.append(f"</{inlist}>")
                out.append(f"<{tag}>")
                inlist = tag
            out.append(f"<li>{e(t)}</li>")
            continue
        if inlist:
            out.append(f"</{inlist}>")
            inlist = None
        if kind in LEVEL or kind == "RUN":
            out.append(f"<p><b>{e(t)}</b></p>")
        elif kind == "FIG":
            out.append(f'<p class="fig">{e(t)}</p>')
        else:
            out.append(f"<p>{e(t)}</p>")
    if inlist:
        out.append(f"</{inlist}>")
    return "\n".join(out)


def fig_html(s, lines):
    S = SOURCES[s]
    return f"""    <figure class="unit" data-src="{s}">
      <blockquote lang="en">
{render(lines)}
      </blockquote>
      <figcaption class="src">Source: {e(S["org"])}, “<a href="{e(S["url"])}" rel="noopener" target="_blank">{e(S["title"])}</a>”<br>Last reviewed by NIDDK {S["reviewed"]}. We checked it on {CHECKED}.</figcaption>
    </figure>"""


def qpath(c):
    return f"{BASE}q/{c['id']}/"


def answer_html(c):
    figs = [fig_html(s, lines) for s, lines in c["_units"]]
    nlabel = "Our note" + (" (not yet reviewed by a clinician)" if DRAFT else "")
    # Yellow only for "call now" notes; where the note sits (note_first) is decided separately.
    alert = bool(re.search(r"911|right away|\bnow\b|immediately", c.get("note") or ""))
    note = f'\n    <p class="note{"" if alert else " info"}"><span class="notelabel">{nlabel}</span> {e(c["note"])}</p>' if c.get("note") else ""
    first = c.get("note_first")
    asks = "".join(f"<li>{e(a)}</li>" for a in c["ask"])
    return f"""{note if first else ""}
    <p class="voice">Quoted without changes from NIDDK</p>
{chr(10).join(figs)}{"" if first else note}
    <div class="ask">
      <h3>Questions to ask your care team</h3>
      <ul>{asks}</ul>
      <p class="mine">We wrote the question title and these questions. They are not from NIDDK.</p>
    </div>"""


def summary_html(c):
    return f'<summary><span class="qtext">{e(c["q"])}</span><span class="tag"><span class="who">{e(WHO[c["who"]])}</span> {e(topic_name[c["topic"]])}</span></summary>'


ABBR = {"hd": "hd hemo", "hd_fg": "hd hemo", "hd_fg_healed": "hd hemo", "hd_k": "hd hemo", "pd": "pd peritoneal", "all": "hd pd"}
hold_ids = {h["id"] for h in HOLD}
blocks, ids = [], set()
for c in CARDS:
    if c["id"] in ids or c["topic"] not in topic_name or c.get("who") not in WHO or not c["units"] or not c["ask"]:
        sys.exit(f"[FAIL] card {c['id']}: duplicate id, bad topic/audience, or no quoted unit/questions")
    if c["id"] in hold_ids:
        sys.exit(f"[FAIL] card {c['id']} is on the HOLD list")
    ids.add(c["id"])
    c["_raw"] = [resolve(u) for u in c["units"]]
    c["_units"] = [(u[0], r) for u, r in zip(c["units"], c["_raw"])]
    c["_answer"] = answer_html(c)
    alltext = " ".join(t for _, ls in c["_units"] for _, t in ls)
    blocks.append(f"""
<details class="qa" id="{c["id"]}" data-topic="{c["topic"]}" data-key="{e(c["q"] + " " + c["keys"] + " " + WHO[c["who"]] + " " + ABBR.get(c["who"], ""))}" data-search="{e(c["q"] + " " + c["keys"] + " " + alltext)}">
  {summary_html(c)}
  <div class="answer">{c["_answer"]}
    <p class="permalink"><a href="{qpath(c)}">Open this question on its own page</a> <a class="printlink" href="{qpath(c)}?print=1">Print this question</a></p>
  </div>
</details>""")

tabs = '<button type="button" class="tab" aria-pressed="true" data-topic="all">All</button>' + "".join(
    f'<button type="button" class="tab" aria-pressed="false" data-topic="{k}">{e(v)}</button>' for k, v in TOPICS)
srclist = "".join(f'<li><a href="{e(v["url"])}" rel="noopener" target="_blank">{e(v["title"])}</a> (last reviewed by NIDDK {v["reviewed"]})</li>'
                  for v in SOURCES.values())
DESC = ("Text quoted word for word from the National Institute of Diabetes and Digestive and Kidney Diseases (NIDDK). "
        "It does not replace medical care." + (" Draft: not yet reviewed by a doctor or nurse." if DRAFT else ""))
PUB = {"@type": "GovernmentOrganization", "name": "National Institute of Diabetes and Digestive and Kidney Diseases"}


def plain(t):
    return re.sub(r"\s+", " ", t).strip()


def answer_text(c):
    parts = []
    if c.get("note") and c.get("note_first"):
        parts.append("Our note: " + plain(c["note"]))
    for s, lines in c["_units"]:
        S = SOURCES[s]
        parts.append(" ".join(t for _, t in lines) + f" (Source: NIDDK, “{S['title']}”, {S['url']}, last reviewed {S['reviewed']})")
    if c.get("note") and not c.get("note_first"):
        parts.append("Our note: " + plain(c["note"]))
    return " ".join(parts)


faq = [{"@type": "Question", "name": c["q"], "url": SITE + qpath(c), "acceptedAnswer": {"@type": "Answer", "text": answer_text(c)}}
       for c in CARDS]
jsonld = {"@context": "https://schema.org", "@graph": [
    {"@type": "WebSite", "@id": SITE + BASE + "#site", "url": SITE + BASE, "name": "Dialysis Questions", "inLanguage": "en-US"},
    {"@type": "FAQPage", "@id": SITE + BASE + "#faq", "url": SITE + BASE, "inLanguage": "en-US", "isPartOf": {"@id": SITE + BASE + "#site"},
     "name": "Common questions from people on hemodialysis and peritoneal dialysis", "dateModified": CHECKED, "description": DESC,
     "isBasedOn": [{"@type": "WebPage", "name": v["title"], "url": v["url"], "publisher": PUB} for v in SOURCES.values()],
     "mainEntity": faq}]}
dump = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
HREF_HOME = (f'<link rel="alternate" hreflang="ko-KR" href="{SITE}/">\n'
             f'<link rel="alternate" hreflang="en-US" href="{SITE}{BASE}">')

tpl_ko = (ROOT / "template.html").read_text(encoding="utf-8")
STYLE = re.search(r"<style>\n(.*?)</style>", tpl_ko, re.S).group(1)
STYLE = re.sub(r"^\.oq b::before.*\n", "", STYLE, flags=re.M)   # Korean-only label ("원문 질문")
STYLE = re.sub(r"/\*.*?\*/\n?", "", STYLE, flags=re.S)   # CSS comments are written in Korean
ROBOTS = "index, follow" if INDEX else "noindex, nofollow"
tpl = (ROOT / "template_en.html").read_text(encoding="utf-8")
out = (tpl.replace("{{STYLE}}", STYLE).replace("{{TABS}}", tabs).replace("{{CARDS}}", "\n".join(blocks))
          .replace("{{CHECKED}}", CHECKED).replace("{{COUNT}}", str(len(CARDS))).replace("{{SOURCES}}", srclist)
          .replace("{{URL}}", SITE + BASE).replace("{{HREFLANG}}", HREF_HOME).replace("{{ROBOTS}}", ROBOTS)
          .replace("{{JSONLD}}", dump(jsonld)))
if "{{" in out:
    sys.exit("[FAIL] placeholder left in template_en.html")
generated = out

faq_by_id = {c["id"]: f for c, f in zip(CARDS, faq)}


def q_jsonld(c):
    url = SITE + qpath(c)
    used = list(dict.fromkeys(s for s, _ in c["_units"]))
    return {"@context": "https://schema.org", "@graph": [
        {"@type": "MedicalWebPage", "@id": url, "url": url, "name": c["q"], "inLanguage": "en-US",
         "isPartOf": {"@id": SITE + BASE + "#site"}, "dateModified": CHECKED, "description": DESC,
         "isBasedOn": [{"@type": "WebPage", "name": SOURCES[k]["title"], "url": SOURCES[k]["url"], "publisher": PUB} for k in used],
         "mainEntity": {"@type": "Question", "name": c["q"], "acceptedAnswer": faq_by_id[c["id"]]["acceptedAnswer"]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Dialysis Questions", "item": SITE + BASE},
            {"@type": "ListItem", "position": 2, "name": c["q"], "item": url}]}]}


def q_desc(c):
    """Search/share snippet: only our own reviewed words (title, audience, first note), never a cut-off quote."""
    t = f"{c['q']} ({WHO[c['who']]})"
    if c.get("note") and c.get("note_first"):
        t += " " + c["note"]
    return t


qtpl = (ROOT / "template_q_en.html").read_text(encoding="utf-8")


def srcline(c):
    used = list(dict.fromkeys(s_ for s_, _ in c["_units"]))
    return "".join(f'<p class="srcline">Source: NIDDK, \u201c<a href="{e(SOURCES[k]["url"])}" rel="noopener" target="_blank">{e(SOURCES[k]["title"])}</a>\u201d. NIDDK last reviewed it {SOURCES[k]["reviewed"]}. We checked it on {CHECKED}.</p>' for k in used)
qpages = {}
for c in CARDS:
    url = SITE + qpath(c)
    related = "".join(f'<li><a href="{qpath(o)}">{e(o["q"])}</a></li>' for o in CARDS if o["topic"] == c["topic"] and o is not c)
    page = (qtpl.replace("{{STYLE}}", STYLE).replace("{{ROBOTS}}", ROBOTS).replace("{{TITLE}}", e(c["q"])).replace("{{URL}}", url)
            .replace("{{HREFLANG}}", f'<link rel="alternate" hreflang="en-US" href="{url}">').replace("{{DESC}}", e(q_desc(c)))
            .replace("{{JSONLD}}", dump(q_jsonld(c))).replace("{{Q}}", e(c["q"])).replace("{{WHO}}", e(WHO[c["who"]]))
            .replace("{{TOPIC}}", e(topic_name[c["topic"]])).replace("{{ANSWER}}", c["_answer"])
            .replace("{{SRCLINE}}", srcline(c))
            .replace("{{MORE}}", (f'<section class="more" aria-label="More questions on this topic">\n    <h2>More questions on this topic</h2>\n    <ul>{related}</ul>\n  </section>' if related else ""))
            .replace("{{CHECKED}}", CHECKED))
    if "{{" in page:
        sys.exit(f"[FAIL] question page {c['id']}: placeholder left")
    qpages[c["id"]] = page
qgenerated = dict(qpages)

# ── check 1: re-read the finished HTML and compare with the sources ──
fails, nunits = [], 0
found = re.findall(r'<details class="qa" id="([^"]+)"(.*?)</details>', out, re.S)
if [f[0] for f in found] != [c["id"] for c in CARDS]:
    fails.append("card list or order differs from cards_en.py")


def check_figs(where, body, c):
    global nunits
    figs = re.findall(r'    <figure class="unit".*?</figure>', body, re.S)
    if figs != [fig_html(s, lines) for s, lines in c["_units"]] or body.count("<blockquote") != len(c["units"]):
        fails.append(f"{where}: quoted HTML differs from what the source lines produce")
        return
    for fig, (s, lines), raw in zip(figs, c["_units"], c["_raw"]):
        nunits += 1
        L = src_lines[s]
        if not any(L[k:k + len(raw)] == raw for k in range(len(L))):
            fails.append(f"{where}: quoted unit is not a continuous part of {s}")
        q = re.search(r"<blockquote[^>]*>(.*?)</blockquote>", fig, re.S).group(1)
        text = html.unescape(re.sub(r"<[^>]+>", "", q))
        if squash(text) != squash("".join(t for _, t in lines)):
            fails.append(f"{where}: quoted text differs from {s}")


for (cid, body), c in zip(found, CARDS):
    if summary_html(c) not in body:
        fails.append(f"{cid}: question title or labels differ")
    check_figs(cid, body, c)
if out != generated:
    fails.append("index page changed before writing")
for c in CARDS:
    pg = qpages[c["id"]]
    if pg != qgenerated[c["id"]] or pg.count(c["_answer"]) != 1:
        fails.append(f"question page {c['id']}: answer differs from the index page")
    check_figs("question page " + c["id"], pg, c)
    m = re.findall(r'<script type="application/ld\+json">(.*?)</script>', pg, re.S)
    if len(m) != 1 or json.loads(m[0]) != q_jsonld(c):
        fails.append(f"question page {c['id']}: JSON-LD differs")
m = re.findall(r'<script type="application/ld\+json">(.*?)</script>', out, re.S)
if len(m) != 1 or json.loads(m[0]) != jsonld:
    fails.append("index JSON-LD differs")

# ── check 2: the US edition must never show the Korean emergency number, and must show 911 ──
llms = ["# Dialysis Questions", "",
        "> Free answers to common questions from people on hemodialysis and peritoneal dialysis in the United States. "
        "Each answer quotes a complete part of a National Institute of Diabetes and Digestive and Kidney Diseases (NIDDK) page word for word: a heading with everything under it, or a heading with its opening text. "
        "It does not replace medical care. In an emergency, call 911.", "",
        f"- Sources checked: {CHECKED}. NIDDK last reviewed these pages between 2016 and 2018.",
        "- Question titles, audience labels, questions for the care team, and notes marked 'Our note' were written by this site. Everything else is NIDDK text.",
        "- When citing, please link the NIDDK source page.",
        "- Draft: not yet reviewed by a doctor or nurse." if DRAFT else "", "", "## Questions"]
llms += [f"- [{c['q']}]({SITE}{qpath(c)}): {WHO[c['who']]}, {topic_name[c['topic']]}" for c in CARDS]
llms += ["", "## Sources"] + [f"- [{v['title']}]({v['url']}): NIDDK, last reviewed {v['reviewed']}" for v in SOURCES.values()]
LLMS = "\n".join(l for l in llms if l is not None) + "\n"
for name, text in [("index", out), ("llms.txt", LLMS)] + [("question page " + k, v) for k, v in qpages.items()]:
    if re.search(r"(?<!\d)119(?!\d)", text):
        fails.append(f"{name}: contains 119 (US edition must use {EMERGENCY})")
    if name != "llms.txt" and (f"close this site and call {EMERGENCY}." not in text or f'href="tel:{EMERGENCY}"' not in text):
        fails.append(f"{name}: no 'call {EMERGENCY}' line (safety bar and call button must both be there)")
    if name != "llms.txt" and re.search(r"[가-힣]", re.sub(r'<a href="/" hreflang="ko" lang="ko">한국어</a>', "", text)):
        fails.append(f"{name}: Korean text in the English edition")

# ── check 2b: nothing that should be seen can be hidden; robots per page; no stale pages ──
def css_rules(css, media=""):
    """Yield (media, selector, body) for every rule, walking into @media blocks."""
    k = 0
    while k < len(css):
        o = css.find("{", k)
        if o < 0:
            return
        head = css[k:o].strip()
        depth, m = 1, o + 1
        while depth and m < len(css):
            depth += {"{": 1, "}": -1}.get(css[m], 0)
            m += 1
        body = css[o + 1:m - 1]
        if head.startswith("@media"):
            yield from css_rules(body, head)
        else:
            yield media, head, body
        k = m


PROTECT = ("note", "notelabel", "answer", "unit", "voice", "ask", "safety", "src", "urgent", "callbar", "list", "cnow", "qh", "who", "srcline")
for media, sel, body in css_rules(STYLE):
    if "print" in media:
        continue
    if not re.search(r"display:\s*none|visibility:\s*hidden|opacity:\s*0(?![.\d])|font-size:\s*0|clip-path|height:\s*0|max-height:\s*0|left:\s*-\d{3,}", body):
        continue
    for cls in PROTECT:
        if re.search(r"\." + cls + r"(?![\w-])", sel) and not (cls in ("callbar", "cnow") and "min-width" in media):
            fails.append(f"CSS hides .{cls} ({media or 'all screens'}): {sel[:60]}")
for name, text in [("index", out)] + [("question page " + k, v) for k, v in qpages.items()]:
    if re.search(r'<(?:div|p|figure|blockquote|details|summary|section|article)[^>]*\shidden\b', re.sub(r'<p class="(?:urgent|urgent contact|numnote|empty)" id="\w+"(?: role="\w+")? hidden>', "", text)):
        fails.append(f"{name}: a content block has the hidden attribute")
    if re.search(r'\sstyle="', text):
        fails.append(f"{name}: inline style attribute (could hide safety text)")
    if re.search(r"(?<!\d)119(?!\d)", html.unescape(text)) or re.search(r"&#x?[0-9a-fA-F]+;", re.sub(r"&#x27;|&#39;", "", text)):
        fails.append(f"{name}: numeric character reference or hidden 119")
    if text.count(f'<a class="cnow" href="tel:{EMERGENCY}">Emergency: call {EMERGENCY}<small>U.S. emergency number</small></a>') != 1:
        fails.append(f"{name}: 911 call button text differs")
    rb = re.findall(r'<meta name="robots" content="([^"]+)">', text)
    if rb != [ROBOTS]:
        fails.append(f"{name}: robots meta is {rb}, expected [{ROBOTS!r}]")
for c in CARDS:
    pg = qpages[c["id"]]
    if c.get("note") and pg.count(f'</span> {e(c["note"])}</p>') != 1:
        fails.append(f"question page {c['id']}: our note missing")
    if c.get("note") and pg.count(f'<span class="notelabel">Our note') != 1:
        fails.append(f"question page {c['id']}: our note shown more than once")
    art = re.findall(r'<article class="answer">(.*?)</article>', pg, re.S)
    if len(art) != 1 or art[0].strip() != c["_answer"].strip():
        fails.append(f"question page {c['id']}: answer area holds something besides the approved answer")
    if f'<div class="answer">{c["_answer"]}\n    <p class="permalink">' not in out:
        fails.append(f"index {c['id']}: answer area holds something besides the approved answer")
    if f'<h1 class="qh">{e(c["q"])}</h1>' not in pg or f'<span class="who">{e(WHO[c["who"]])}</span>' not in pg:
        fails.append(f"question page {c['id']}: title or audience label differs")
qdir = ROOT / "docs/en/q"
stale = sorted(d.name for d in qdir.iterdir() if d.is_dir() and d.name not in ids) if qdir.exists() else []
if stale:
    fails.append(f"old question pages still in docs/en/q: {', '.join(stale)} — move them to ~/_삭제대기/")

# ── check 3: approval lock ──
def fingerprint(c):
    h = lambda t: hashlib.sha256(t.encode()).hexdigest()[:16]
    rec = {"topic": [c["topic"], topic_name[c["topic"]]], "who": [c["who"], WHO[c["who"]]], "q": c["q"], "keys": c["keys"],
           "note": c.get("note") or "", "note_first": bool(c.get("note_first")), "ask": c["ask"],
           "units": [{"src": u[0], "mode": u[1], "head": u[2], "url": SOURCES[u[0]]["url"], "title": SOURCES[u[0]]["title"],
                      "reviewed": SOURCES[u[0]]["reviewed"], "blocks": h(json.dumps(r, ensure_ascii=False))}
                     for u, r in zip(c["units"], c["_raw"])]}
    return h(json.dumps(rec, ensure_ascii=False, sort_keys=True))


current = {c["id"]: fingerprint(c) for c in CARDS}
# The emergency-detection script is safety logic: any change needs review (run tests/emergency_test_en.py) and --approve.
for name, text in [("_script_index", out), ("_script_question", next(iter(qpages.values())))]:
    scripts = [x for x in re.findall(r"<script>(.*?)</script>", text, re.S)]
    current[name] = hashlib.sha256("\n".join(scripts).encode()).hexdigest()[:16]
if len({hashlib.sha256("".join(re.findall(r"<script>(.*?)</script>", v, re.S)).encode()).hexdigest() for v in qpages.values()}) != 1:
    fails.append("question pages do not all carry the same script")
ap = ROOT / "approved_en.json"
approved = json.loads(ap.read_text(encoding="utf-8")) if ap.exists() else {}
diff = sorted(set(current) ^ set(approved)) + sorted(k for k in set(current) & set(approved) if current[k] != approved[k])
if diff and not APPROVE:
    fails.append(f"{len(diff)} cards differ from approved_en.json: {', '.join(diff)} — check them, then run with --approve")

print(f"cards {len(CARDS)}, quoted units {nunits}, failures {len(fails)}")
for f in fails:
    print("  FAIL:", f)
if fails or nunits == 0:
    sys.exit("Check failed: nothing written to docs/en/")
if APPROVE and diff:
    ap.write_text(json.dumps(current, ensure_ascii=False, indent=1), encoding="utf-8")
    print("approved:", ", ".join(diff))
d = ROOT / "docs/en"
d.mkdir(parents=True, exist_ok=True)
(d / "index.html").write_text(out, encoding="utf-8")
for cid, pg in qpages.items():
    (d / "q" / cid).mkdir(parents=True, exist_ok=True)
    (d / "q" / cid / "index.html").write_text(pg, encoding="utf-8")
(d / "llms.txt").write_text(LLMS, encoding="utf-8")
(d / "sitemap.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{SITE}{BASE}</loc><lastmod>{CHECKED}</lastmod></url>
""" + "".join(f"  <url><loc>{SITE}{qpath(c)}</loc><lastmod>{CHECKED}</lastmod></url>\n" for c in CARDS) + "</urlset>\n", encoding="utf-8")
print("docs/en/ written")
