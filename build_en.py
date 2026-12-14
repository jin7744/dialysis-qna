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
         "isPartOf": {"@id": SITE + BASE + "#site"}, "dateModified": CHECKED, "description": q_desc(c),
         "audience": {"@type": "PeopleAudience", "audienceType": WHO[c["who"]]},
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
# 2026-12-13 (Codex round 3): every <style> on every finished page, every @-block, normalised values.
def css_rules(css, at=""):
    """Yield (at-rule chain, selector, body) for every rule, walking into @media / @supports / any @-block."""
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
        if head.startswith("@"):
            yield from css_rules(body, (at + " " + head).strip())
        else:
            yield at, head, body
        k = m


def hides(body):
    """True if the declarations can make text invisible. The last declaration of a property wins (as in the browser);
    values are normalised first (spaces, case, !important, calc())."""
    final = {}
    for decl in body.split(";"):
        if ":" in decl:
            prop, val = (x.strip().lower() for x in decl.split(":", 1))
            final[prop] = re.sub(r"\s+", "", re.sub(r"\s*!\s*important", "", val))
    for prop, val in final.items():
        val = re.sub(r"^calc\((.*)\)$", r"\1", val)
        num = re.fullmatch(r"(-?[\d.]+)(px|rem|em|%|vh|vw|pt)?", val)
        zero = bool(num) and float(num.group(1) or 0) == 0
        if prop == "color" and re.fullmatch(r"(rgba|hsla)\(.*,0(\.0*)?\)|#[0-9a-f]{6}00|#[0-9a-f]{3}0", val):
            return True
        if prop == "transform" and re.search(r"translate[xy3d]*\(\s*-?(\d{3,}|[1-9]\d*vw|[1-9]\d*vh)", val):
            return True
        if prop == "clip-path" and val in ("none", "inset(0)", "inset(0px)", "inset(0%)"):
            continue
        if (prop == "display" and val == "none") or (prop == "visibility" and val in ("hidden", "collapse")) \
                or (prop in ("opacity", "font-size", "height", "max-height", "width", "max-width") and zero) \
                or (prop == "color" and val == "transparent") or (prop == "clip-path") \
                or (prop == "clip" and val != "auto") or (prop == "content-visibility" and val == "hidden") \
                or (prop in ("left", "top", "text-indent", "margin-left", "margin-top") and num and float(num.group(1)) <= -100) \
                or (prop == "transform" and re.search(r"scale\w*\(\s*0(\.0*)?\s*[,)]", val)):
            return True
    return False


PROTECT_CLS = ("note", "notelabel", "answer", "unit", "voice", "ask", "safety", "src", "urgent", "callbar", "list", "cnow", "qh",
               "who", "srcline", "draftbar", "contact", "numnote", "tag", "qa", "wnow", "wunit", "hero", "heromain", "herogrid",
               "searchbox", "browse", "wrap", "countline", "qpage", "back", "symnote")
PROTECT_ID = ("urgent", "contact", "numnote", "q", "count", "warn", "empty", "symnote")
DESKTOP = "@media (min-width:1000px)"       # the only place the phone call bar may be hidden (desktop shows the panel instead)
for name, text in [("index", out)] + [("question page " + k, v) for k, v in qpages.items()]:
    for css in re.findall(r"<style\b[^>]*>(.*?)</style>", text, re.S | re.I):
        for at, sel, body in css_rules(re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
            if at.replace(" ", "") == "@mediaprint" or not hides(body):
                continue
            if all(re.search(r"::(-webkit-details-marker|marker|before|after)\s*$", x) for x in sel.split(",")):
                continue   # decorations only (disclosure triangle, drawn arrows), never text
            for part in sel.split(","):
                part = part.strip()
                if re.search(r"::(-webkit-details-marker|marker|before|after)\s*$", part):
                    continue
                last = re.split(r"\s*[\s>+~]\s*", part)[-1]
                for cls in PROTECT_CLS:
                    if re.search(r"\." + cls + r"(?![\w-])", last) and not (cls in ("callbar", "cnow") and at == DESKTOP):
                        fails.append(f"{name}: CSS hides .{cls} ({at or 'all screens'}): {part[:60]}")
                for id_ in PROTECT_ID:
                    if re.search(r"#" + id_ + r"(?![\w-])", last):
                        fails.append(f"{name}: CSS hides #{id_} ({at or 'all screens'}): {part[:60]}")
                if not re.search(r"[.#]", last) and last != "[hidden]":
                    fails.append(f"{name}: CSS hides a bare element or attribute selector ({at or 'all screens'}): {part[:60]}")
    # attributes in any spelling
    if re.search(r"<[a-zA-Z][^>]*\sstyle\s*=", text, re.I):
        fails.append(f"{name}: inline style attribute (could hide safety text)")
    for m in re.finditer(r"<([a-zA-Z]+)\b([^>]*)>", text):
        attrs = m.group(2)
        if re.search(r"(?i)(^|\s)(hidden|inert)(\s*=|\s|$)|aria-hidden\s*=\s*[\"']?true", attrs):
            ident = re.search(r'\sid="([^"]+)"', attrs)
            if not (ident and ident.group(1) in ("urgent", "contact", "numnote", "empty", "clearall", "symnote")):
                fails.append(f"{name}: <{m.group(1)}> carries hidden/inert/aria-hidden")
    visible = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<(script|style)\b.*?</\1>", "", text, flags=re.S | re.I)))
    if re.search(r"(?<!\d)119(?!\d)", visible) or re.search(r"(?<!\d)119(?!\d)", html.unescape(text)):
        fails.append(f"{name}: contains 119")
    if any(html.unescape(r_).isdigit() for r_ in re.findall(r"&#[xX]?[0-9a-fA-F]+;", text)):
        fails.append(f"{name}: numeric character reference that spells a digit (hidden 119)")
    hrefs = [html.unescape(v).strip().lower() for v in re.findall(r'(?i)\shref\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))', text) for v in v if v]
    if {h_.replace(" ", "") for h_ in hrefs if "tel:" in h_.replace(" ", "")} != {f"tel:{EMERGENCY}"} or any(h_.startswith(("javascript:", "data:")) and h_ != "data:," for h_ in hrefs):
        fails.append(f"{name}: a phone link other than tel:{EMERGENCY}, or a script link")
    cb = re.findall(r'<a\b[^>]*class="cnow"[^>]*>(.*?)</a>', text, re.S)
    if len(cb) != 1 or re.sub(r"<[^>]+>", " ", cb[0]).split() != f"Emergency: call {EMERGENCY} U.S. emergency number".split():
        fails.append(f"{name}: 911 call button text differs")
    idl = re.findall(r'\sid\s*=\s*["\']?([^"\'\s>]+)', text)
    if len(idl) != len(set(idl)):
        fails.append(f"{name}: an id is used twice: {sorted({i for i in idl if idl.count(i) > 1})}")
    if name == "index":
        for must in ("q", "urgent", "contact", "numnote", "count", "empty", "clearall", "warn", "symnote"):
            if idl.count(must) != 1:
                fails.append(f"index: element #{must} missing")
        if not re.search(r'<input id="q" type="search"', text) or not re.search(r'<p class="urgent" id="urgent" role="alert" hidden>', text) \
                or not re.search(r'<p class="urgent contact" id="contact" role="alert" hidden>', text) \
                or not re.search(r'<p class="symnote" id="symnote" role="status" hidden>', text):
            fails.append("index: search box or alert boxes changed (id, type or role)")
    rb = re.findall(r'<meta name="robots" content="([^"]+)">', text)
    if rb != [ROBOTS]:
        fails.append(f"{name}: robots meta is {rb}, expected [{ROBOTS!r}]")
    if text.count('<div class="safety">') != 1 or (name == "index" and 'id="urgent"' not in text):
        fails.append(f"{name}: safety bar or search alert missing")
for c in CARDS:
    pg = qpages[c["id"]]
    if c.get("note") and pg.count(f'</span> {e(c["note"])}</p>') != 1:
        fails.append(f"question page {c['id']}: our note missing")
    if c.get("note") and pg.count(f'<span class="notelabel">Our note') != 1:
        fails.append(f"question page {c['id']}: our note shown more than once")
    art = re.findall(r'<article class="answer">(.*?)</article>', pg, re.S)
    if len(art) != 1 or art[0].strip() != c["_answer"].strip():
        fails.append(f"question page {c['id']}: answer area holds something besides the approved answer")
    blk = re.search(r'<details class="qa" id="' + c["id"] + r'"[^>]*>\s*<summary>.*?</summary>\s*<div class="answer">(.*?)</div>\s*</details>', out, re.S)
    want = c["_answer"].strip() + f' <p class="permalink"><a href="{qpath(c)}">Open this question on its own page</a> <a class="printlink" href="{qpath(c)}?print=1">Print this question</a></p>'
    if not blk or re.sub(r"\s+", " ", blk.group(1)).strip() != re.sub(r"\s+", " ", want):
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
# Safety logic and page frame: any change needs review (run tests/emergency_test_en.py) and --approve.
H16 = lambda t: hashlib.sha256(t.encode()).hexdigest()[:16]
SCRIPT_RE = re.compile(r"""<script\b(?![^>]*(?<![\w-])type\s*=\s*["']application/ld\+json["'])[^>]*>.*?</script>""", re.S | re.I)
for page_ in [out] + list(qpages.values()):
    for js_ in re.findall(r"""<script\b[^>]*(?<![\w-])type\s*=\s*["']application/ld\+json["'][^>]*>(.*?)</script>""", page_, re.S | re.I):
        try:
            json.loads(js_)
        except ValueError:
            fails.append("a JSON-LD block is not plain JSON")
SAFE_RE = [r'<div class="safety">.*?</div></div>', r'<nav class="callbar".*?</nav>', r'<p class="urgent"[^>]*>.*?</p>',
           r'<p class="urgent contact"[^>]*>.*?</p>', r'<p class="numnote"[^>]*>.*?</p>', r'<aside class="waitnot".*?</aside>']
for name, text in [("index", out)] + [("question_" + k, v) for k, v in sorted(qpages.items())]:
    current["_script_" + name] = H16("\n".join(SCRIPT_RE.findall(text)))
    current["_safety_" + name] = H16("\n".join(m for r_ in SAFE_RE for m in re.findall(r_, text, re.S)))
if len({H16("\n".join(SCRIPT_RE.findall(v))) for v in qpages.values()}) != 1:
    fails.append("question pages do not all carry the same script")
# The Korean template only lends its CSS to this edition: lock the CSS, not the Korean text.
current["_css_template.html"] = H16("".join(re.findall(r"<style\b[^>]*>.*?</style>", (ROOT / "template.html").read_text(encoding="utf-8"), re.S)))
for t_ in ("template_en.html", "template_q_en.html", "build_en.py"):
    current["_file_" + t_] = H16((ROOT / t_).read_text(encoding="utf-8"))
# Publishing switches are approval items of their own (Codex round 4).
current["_publish"] = f"INDEX={INDEX} DRAFT={DRAFT}"
# Every finished page, byte for byte: nothing added at build time can slip past a human check.
current["_page_index"] = H16(out)
current["_page_llms.txt"] = H16(LLMS)
for k_, v_ in sorted(qpages.items()):
    current["_page_q_" + k_] = H16(v_)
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
# no URLs in the sitemap while the English edition is kept out of search (INDEX = False)
(d / "sitemap.xml").write_text("""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
""" + ("".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{CHECKED}</lastmod></url>\n" for u in [BASE] + [qpath(c) for c in CARDS]) if INDEX else "") + "</urlset>\n", encoding="utf-8")
print("docs/en/ written")
