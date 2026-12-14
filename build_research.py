#!/usr/bin/env python3
"""Recent dialysis research list (titles and citation data only)  ->  docs/ko/research/, docs/en/research/

Data: sources/research/pubmed_<date>.json, made by tools/fetch_pubmed.py (NCBI E-utilities, no abstracts).
Rules (2026-12-12):
  - metadata only: title, journal, date, PubMed article type, PubMed and DOI links. No abstracts, no summaries,
    no translation of titles (translating would be writing medical sentences ourselves)
  - no "best", "recommended", "high quality"; article types come from PubMed records, not quality grades
  - 2026-12-14 (Codex round 4): source, download date and disclaimer link at the top; topic filters drop
    peritoneal catheters from vascular access and drug or dialysate studies from diet; every shown record must
    carry one of the listed article types, and its DOI link must be built from its own DOI
  - "Courtesy of the U.S. National Library of Medicine", NCBI disclaimer link, no NLM logo
  - same safety checks as the question pages (119 on Korean pages, 911 on English pages)
"""
import html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = sorted((ROOT / "sources/research").glob("pubmed_*.json"))[-1]
SITE = "https://tuseok.kr"
ROBOTS = "noindex, nofollow"     # new pages stay out of search until reviewed
SHOW_TYPES = ["Randomized Controlled Trial", "Systematic Review", "Meta-Analysis", "Practice Guideline", "Guideline"]
e = lambda t: html.escape(str(t), quote=True)

d = json.loads(DATA.read_text(encoding="utf-8"))
REC, TOPICS = d["records"], d["topics"]
UPDATED = d["generated_at"][:10]
fails = []
for pmid, r in REC.items():
    if set(r) - {"doi", "doi_url", "epub_date", "journal", "journal_abbr", "lang", "pmid", "pub_date", "pubmed_url",
                 "sort_date", "title", "types"}:
        fails.append(f"{pmid}: unexpected field (abstracts must never be stored)")
    if r["pubmed_url"] != f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/":
        fails.append(f"{pmid}: unexpected PubMed link")
    if (r.get("doi_url") or None) != (f"https://doi.org/{r['doi']}" if r.get("doi") else None):
        fails.append(f"{pmid}: DOI link is not built from the record's own DOI")
    if not any(t in r["types"] for t in SHOW_TYPES):
        fails.append(f"{pmid}: none of the listed article types ({', '.join(SHOW_TYPES)})")
    if any(t in r["types"] for t in ("Retracted Publication", "Retraction of Publication", "Expression of Concern", "Preprint")):
        fails.append(f"{pmid}: retracted, concern or preprint")

# Topic filters on the title (2026-12-14, Codex round 4: PMID 42888640 peritoneal catheter fixation was under
# vascular access; 42374864 colistimethate sodium and 42240452 dialysate sodium removal were under diet).
# 2026-12-14 (Codex round 5): potassium or phosphate in the title is not enough (binder and drug trials got in).
# A diet entry needs a food or nutrition word, and drug-treatment titles are left out.
DIET_RE = re.compile(r"(?i)\b(diet\w*|nutrition\w*|nutrient\w*|foods?|eating|meals?|salt|malnourish\w*|malnutrition|"
                     r"protein|wasting|supplement\w*|vitamin|intake|dietitian\w*)\b")
DRUG_RE = re.compile(r"(?i)\b(pharmacokinetic\w*|binder\w*|zirconium|cyclosilicate|patiromer|ferric|sevelamer|lanthanum|"
                     r"tenapanor|sucroferric|calcimimetic\w*|cinacalcet|etelcalcetide|tablets?|dose|doses|dosing|titration|inhibit\w*|medicine)\b")
KEEP = {"vascular_access": lambda r: not re.search(r"(?i)peritoneal", r["title"]),
        # "nutritional status" as an outcome of a dialysis setting or rehab programme does not make it a diet study
        "diet_potassium_phosphorus": lambda r: bool(DIET_RE.search(re.sub(r"(?i)nutritional status", "", r["title"])))
                                               and not DRUG_RE.search(r["title"])}
dropped = {}
for k, v in TOPICS.items():
    keep = [p_ for p_ in v["pmids"] if KEEP.get(k, lambda r: True)(REC[p_])]
    dropped[k] = sorted(set(v["pmids"]) - set(keep))
    v["pmids"] = keep
print("dropped by topic filter:", {k: v for k, v in dropped.items() if v})
for must_go, k in (("42888640", "vascular_access"), ("42374864", "diet_potassium_phosphorus"), ("42240452", "diet_potassium_phosphorus"),
                   ("42875751", "diet_potassium_phosphorus"), ("42675918", "diet_potassium_phosphorus"), ("42664364", "diet_potassium_phosphorus")):
    if must_go in TOPICS[k]["pmids"]:
        fails.append(f"{must_go} is still under {k}")

L = {
    "ko": {"tpl": "template_q.html", "path": "/ko/research/", "other": "/en/research/", "home": "/",
           "title": "최근 투석 연구 목록", "brand": "투석 질문집",
           "lede": "PubMed(미국 국립의학도서관)에 최근 1년 안에 새로 올라온 투석 연구 가운데 무작위 대조시험, 체계적 문헌고찰, 메타분석, 진료지침만 모았습니다. 논문 제목은 원문(영어) 그대로 둡니다.",
           "notice": "이 목록은 연구의 제목과 서지 정보일 뿐이며 치료 지침이나 의학적 조언이 아닙니다. 논문 유형은 PubMed 기록에 실린 분류(출판사가 넣거나 색인 과정에서 붙임)이며, 연구의 질이나 나에게 맞는지를 뜻하지 않습니다. 치료나 식사를 바꾸기 전에 반드시 담당 의료진과 상의하세요.",
           "topics": {"all_dialysis": "투석 전체", "hemodialysis": "혈액투석", "peritoneal_dialysis": "복막투석",
                      "vascular_access": "혈관 통로(동정맥루·인조혈관·카테터)", "diet_potassium_phosphorus": "식사(칼륨·인)",
                      "home_dialysis": "집에서 하는 투석"},
           "n": lambda n: f"최근 {n}건", "pub": "발행", "pm": "PubMed에서 보기(영어)", "doi": "학술지 원문(DOI)",
           "src": "자료: Courtesy of the U.S. National Library of Medicine (PubMed). 미국 국립의학도서관이 운영하거나 감수한 곳이 아닙니다.",
           "disc": "NCBI 면책·저작권 안내(영어)", "upd": f"목록을 받은 날: {UPDATED}. 그 뒤 PubMed 기록이 바뀌었을 수 있으니 최신 내용은 PubMed에서 확인하세요. 주제마다 최근 등록된 순서로 최대 20건만 보여 줍니다.",
           "back": "투석 질문 전체 보기", "lang": "English", "other_lang": "en-US"},
    "en": {"tpl": "template_q_en.html", "path": "/en/research/", "other": "/ko/research/", "home": "/en/",
           "title": "Recent dialysis research", "brand": "Dialysis Questions",
           "lede": "Research on dialysis added to PubMed (U.S. National Library of Medicine) in the past year, limited to randomized controlled trials, systematic reviews, meta-analyses, and practice guidelines.",
           "notice": "This is a list of research titles and citation details, not medical advice or treatment guidance. Article types are taken from PubMed records (supplied by publishers or added during indexing) and do not indicate quality or whether a study applies to you. Talk to your care team before changing any treatment or diet.",
           "topics": {"all_dialysis": "All dialysis", "hemodialysis": "Hemodialysis", "peritoneal_dialysis": "Peritoneal dialysis",
                      "vascular_access": "Vascular access (fistula, graft, catheter)", "diet_potassium_phosphorus": "Diet (potassium, phosphorus)",
                      "home_dialysis": "Home dialysis"},
           "n": lambda n: f"{n} most recent", "pub": "Published", "pm": "View on PubMed", "doi": "Journal article (DOI)",
           "src": "Courtesy of the U.S. National Library of Medicine (PubMed). This site is not run, reviewed, or endorsed by the National Library of Medicine.",
           "disc": "NCBI disclaimer and copyright notice", "upd": f"List downloaded {UPDATED}. PubMed records may have changed since then; check PubMed for the current record. Each topic shows up to 20 entries, newest first by PubMed entry date.",
           "back": "See and search all dialysis questions", "lang": "한국어", "other_lang": "ko"},
}

pages = {}
for lang, t in L.items():
    tpl = (ROOT / t["tpl"]).read_text(encoding="utf-8")
    head = tpl[:tpl.index("<main")]
    callbar = re.search(r'<nav class="callbar".*?</nav>', tpl, re.S).group(0)
    script = tpl[tpl.rindex("<script>"):]
    style = re.search(r"<style>\n(.*?)</style>", (ROOT / "template.html").read_text(encoding="utf-8"), re.S).group(1)
    style = re.sub(r"/\*.*?\*/\n?", "", style, flags=re.S)
    if lang == "en":
        style = re.sub(r"^\.oq b::before.*\n", "", style, flags=re.M)
    style += ("\n.rlist{list-style:none;padding:0;margin:0}.rlist li{padding:.8rem 0;border-bottom:1px solid var(--line)}"
              ".rlist p{margin:.15rem 0}.rlist .rt{font-weight:600}.rlist .rm{color:var(--muted)}"
              ".rlist .rl{display:flex;flex-wrap:wrap;gap:.2rem 1.2rem}.rtoc{padding-left:1.2rem}.rtoc li{margin:.3rem 0}"
              ".rnote{background:var(--tint);padding:.8rem 1rem;margin:1rem 0;border-radius:6px}")
    url = SITE + t["path"]
    hreflang = (f'<link rel="alternate" hreflang="{"ko" if lang == "ko" else "en-US"}" href="{url}">\n'
                f'<link rel="alternate" hreflang="{t["other_lang"]}" href="{SITE}{t["other"]}">')
    head = re.sub(r'<script type="application/ld\+json">\{\{JSONLD\}\}</script>\n', "", head)
    for k, v in (("{{ROBOTS}}", ROBOTS), ("{{TITLE}}", e(t["title"])), ("{{URL}}", e(url)), ("{{HREFLANG}}", hreflang),
                 ("{{DESC}}", e(t["notice"][:150])), ("{{STYLE}}", style)):
        head = head.replace(k, v)
    head = head.replace('<div class="tools">', f'<div class="tools"><a href="{t["other"]}" hreflang="{t["other_lang"]}" lang="{t["other_lang"]}">{t["lang"]}</a>', 1)
    toc = "".join(f'<li><a href="#{k}">{e(v)}</a> ({t["n"](len(TOPICS[k]["pmids"]))})</li>' for k, v in t["topics"].items())
    secs = []
    for k, name in t["topics"].items():
        items = []
        for pmid in TOPICS[k]["pmids"]:
            r = REC[pmid]
            types = [x for x in SHOW_TYPES if x in r["types"]]
            links = f'<a href="{e(r["pubmed_url"])}" rel="noopener" target="_blank">{t["pm"]}</a>'
            if r.get("doi_url"):
                links += f' <a href="{e(r["doi_url"])}" rel="noopener" target="_blank">{t["doi"]}</a>'
            items.append(f'<li lang="en"><p class="rt">{e(r["title"])}</p><p class="rm">{e(r["journal"])}, {e(r["pub_date"])}'
                         f'{". " + e(", ".join(types)) if types else ""}</p><p class="rl" lang="{lang}">{links}</p></li>')
        secs.append(f'  <h2 id="{k}">{e(name)}</h2>\n  <ul class="rlist">{"".join(items)}</ul>')
    body = (f'<main class="wrap single">\n  <nav class="crumb"><a href="{t["home"]}">{t["brand"]}</a> › {e(t["title"])}</nav>\n'
            f'  <h1 class="qh">{e(t["title"])}</h1>\n  <p>{e(t["lede"])}</p>\n'
            f'  <div class="rnote"><p><strong>{e(t["notice"])}</strong></p>\n  <p>{e(t["src"])} {e(t["upd"])} '
            f'<a href="https://www.ncbi.nlm.nih.gov/About/disclaimer.html" rel="noopener" target="_blank">{t["disc"]}</a></p></div>\n  <ul class="rtoc">{toc}</ul>\n'
            + "\n".join(secs) + f'\n  <p class="back"><a href="{t["home"]}">{t["back"]}</a></p>\n</main>\n')
    foot = (f'<footer>\n  <div class="wrap">\n    <p>{e(t["src"])}</p>\n'
            f'    <p><a href="https://www.ncbi.nlm.nih.gov/About/disclaimer.html" rel="noopener" target="_blank">{t["disc"]}</a></p>\n'
            f'    <p>{e(t["upd"])}</p>\n  </div>\n</footer>\n')
    pages[lang] = head + body + callbar + "\n" + foot + script

# ── safety checks ──
for lang, text in pages.items():
    w = f"research page {lang}"
    ui = re.sub(r'<ul class="rlist">.*?</ul>', "", text, flags=re.S)
    num, other = ("119", "911") if lang == "ko" else ("911", "119")
    line = "응급이면 이 사이트를 닫고 119에 전화하세요." if lang == "ko" else "close this site and call 911."
    btn = ('<a class="cnow" href="tel:119">응급이면 119 전화<small>한국 응급전화</small></a>' if lang == "ko"
           else '<a class="cnow" href="tel:911">Emergency: call 911<small>U.S. emergency number</small></a>')
    if line not in text or text.count(btn) != 1:
        fails.append(f"{w}: emergency line or call button differs")
    if re.search(rf"(?<!\d){other}(?!\d)", html.unescape(ui)):
        fails.append(f"{w}: shows the other country's emergency number")
    if re.search(r'\sstyle="', text) or re.search(r"&#x?[0-9a-fA-F]+;", re.sub(r"&#x27;|&#39;", "", text)):
        fails.append(f"{w}: inline style or numeric character reference")
    if re.findall(r'<meta name="robots" content="([^"]+)">', text) != [ROBOTS]:
        fails.append(f"{w}: robots meta")
    if re.search(r"(?i)\b(best|recommended|high[- ]quality|top \d+)\b|추천|우수|최고", ui):
        fails.append(f"{w}: rating words")
    if re.search(r"(?i)abstract|초록", ui):
        fails.append(f"{w}: mentions abstracts")
    if lang == "en" and re.search(r"[가-힣]", text.replace('lang="ko">한국어</a>', "")):
        fails.append(f"{w}: Korean text")
    if "{{" in text:
        fails.append(f"{w}: unfilled placeholder")
    if text.count('<li lang="en"><p class="rt">') != sum(len(v["pmids"]) for v in TOPICS.values()):
        fails.append(f"{w}: not every entry shown")

print(f"records {len(REC)}, data {DATA.name}, failures {len(fails)}")
for f in fails:
    print("  FAIL:", f)
if fails:
    sys.exit("Check failed: nothing written")
for lang, t in L.items():
    p = ROOT / "docs" / t["path"].strip("/")
    p.mkdir(parents=True, exist_ok=True)
    (p / "index.html").write_text(pages[lang], encoding="utf-8")
print("docs/ko/research/ and docs/en/research/ written")
