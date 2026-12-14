#!/usr/bin/env python3
"""US dialysis facility lists by state  ->  docs/en/facilities/

Source: CMS "Dialysis Facility - Listing by Facility" (dataset 23ew-n7w9), already reduced to a
19-key whitelist by tools/cms_state_json.py and saved in sources/en/cms/<CMS modified date>/.
No star ratings or quality measures: they are never read, never written.

Rules (2026-12-12):
  - plain list, sorted by city then name; no ranking, no recommendation, no ratings
  - "Shifts starting at 5 p.m. or later" (CMS Late Shift definition; never "nocturnal"); stations blank when 0
  - 2026-12-14 (Codex round 4): one case-insensitive key for city sort and grouping; every facility phone link must
    match its own 10-digit CMS number; the CMS date and source address are checked
  - "call before visiting", "not endorsed by CMS or Medicare", no logos
  - every page passes the same safety checks as the question pages (911 line and button, robots,
    no inline style, no Korean, no numeric character references, no 119 outside facility data)
"""
import html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "sources/en/cms/2026-10-22"
CHECKED = "2026-12-12"            # the day we downloaded the CMS file
SITE, BASE = "https://tuseok.kr", "/en/facilities/"
EMERGENCY = "911"
KEYS = {"ccn", "name", "address1", "address2", "city", "state", "zip", "county", "phone", "ownership_type", "chain",
        "stations", "in_center_hd", "pd", "home_hd_training", "shift_after_5pm", "certification_date", "phone_e164",
        "care_compare_url"}
STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan",
    "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
    "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
    "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming", "PR": "Puerto Rico", "GU": "Guam", "VI": "U.S. Virgin Islands",
    "AS": "American Samoa", "MP": "Northern Mariana Islands"}

# 2026-12-14 (Codex round 5): its own switch, so turning on the English Q&A does not open these pages by itself.
INDEX = True    # owner decision 2026-12-14 (Telegram 13205): open to search; passed Codex rounds 5-8
ROBOTS = "index, follow" if INDEX else "noindex, nofollow"
tpl_ko = (ROOT / "template.html").read_text(encoding="utf-8")
STYLE = re.search(r"<style>\n(.*?)</style>", tpl_ko, re.S).group(1)
STYLE = re.sub(r"^\.oq b::before.*\n", "", STYLE, flags=re.M)
STYLE = re.sub(r"/\*.*?\*/\n?", "", STYLE, flags=re.S)
TPL = (ROOT / "template_fac_en.html").read_text(encoding="utf-8")
e = lambda t: html.escape(str(t), quote=True)

fails = []
idx = json.loads((DATA / "_index.json").read_text(encoding="utf-8"))
src = idx["source"]
if src.get("dataset_id") != "23ew-n7w9":
    sys.exit("[FAIL] unexpected dataset")
MOD = src["modified"]
if not re.fullmatch(r"20\d\d-\d\d-\d\d", str(MOD)) or src.get("landing_page") != "https://data.cms.gov/provider-data/dataset/23ew-n7w9":
    sys.exit("[FAIL] CMS modified date or source address is not what we expect")
SOURCE = (f'Centers for Medicare &amp; Medicaid Services (CMS), '
          f'<a href="{e(src["landing_page"])}" rel="noopener" target="_blank">Dialysis Facility - Listing by Facility</a> '
          f'(dataset {e(src["dataset_id"])}). CMS last updated it {e(MOD)}; we downloaded it {CHECKED}. '
          f'CMS updates this list about every three months. Medicare-certified facilities only.')

data = {}
for st in sorted(idx["states"]):
    d = json.loads((DATA / f"{st}.json").read_text(encoding="utf-8"))
    if st not in STATES:
        fails.append(f"{st}: unknown state code")
    if d["count"] != len(d["facilities"]) or d["count"] != idx["states"][st]:
        fails.append(f"{st}: count does not match")
    for f in d["facilities"]:
        if set(f) != KEYS:
            fails.append(f"{st} {f.get('ccn')}: keys differ from whitelist: {sorted(set(f) ^ KEYS)}")
        if f["state"] != st or not re.fullmatch(r"\d{6}", f["ccn"]):
            fails.append(f"{st} {f['ccn']}: bad state or CCN")
        if f["care_compare_url"] != f"https://www.medicare.gov/care-compare/details/dialysis-facility/{f['ccn']}":
            fails.append(f"{st} {f['ccn']}: unexpected Medicare link")
        digits = re.sub(r"\D", "", f["phone"] or "")
        if f["phone"] and not (re.fullmatch(r"[2-9]\d{2}[2-9]\d{6}", digits) and f["phone_e164"] == "+1" + digits):
            fails.append(f"{st} {f['ccn']}: phone {f['phone']!r} and link {f['phone_e164']!r} do not match a 10-digit U.S. number")
    data[st] = d["facilities"]
total = sum(len(v) for v in data.values())
ccns = [f["ccn"] for v in data.values() for f in v]
if len(set(ccns)) != total:
    fails.append("duplicate CCN")
rows_csv = ROOT / "cms_raw/DFC_FACILITY_2.csv"
if rows_csv.exists():
    import csv
    with rows_csv.open(encoding="utf-8-sig", newline="") as fh:
        n = sum(1 for _ in csv.DictReader(fh))
    if n != total:
        fails.append(f"facility total {total} differs from CMS file rows {n}")


def slug(st):
    return st.lower()


def services(f):
    s = [n for k, n in (("in_center_hd", "In-center hemodialysis"), ("pd", "Peritoneal dialysis"),
                        ("home_hd_training", "Home hemodialysis training")) if f[k]]
    if f["shift_after_5pm"]:
        s.append("Shifts starting at 5 p.m. or later")
    return s


def fac_html(f):
    addr = ", ".join(x for x in (f["address1"], f["address2"]) if x)
    line2 = f'{f["city"]}, {f["state"]} {f["zip"]}'
    k = " ".join(x for x in (f["name"], f["address1"], f["address2"] or "", f["city"], f["zip"], f["county"] or "") if x).lower()
    k = re.sub(r"\s+", " ", k)
    parts = [f'<li data-k="{e(k)}">', f'<h3>{e(f["name"])}</h3>', f'<p>{e(addr)}<br>{e(line2)}</p>']
    if f["phone"]:
        parts.append(f'<p><a class="tel" href="tel:{e(f["phone_e164"])}">{e(f["phone"])}</a></p>')
    sv = services(f)
    if f["stations"]:
        sv.append(f'{f["stations"]} hemodialysis stations')
    if sv:
        parts.append(f'<p class="svc">{e("; ".join(sv))}</p>')
    parts.append(f'<p><a href="{e(f["care_compare_url"])}" rel="noopener" target="_blank" aria-label="Medicare.gov page for {e(f["name"])} (also shows ratings)">Medicare.gov page for this facility (also shows ratings)</a></p></li>')
    return "".join(parts)


NOTE = ('<div class="fnote"><p><strong>Call before you visit.</strong> This list is from CMS data last updated '
        f'{e(MOD)} and downloaded {CHECKED}. Details may have changed since then: a facility may have closed, moved, '
        'or stopped taking new patients.</p></div>')


def page(url, title, h1, crumb, body, desc):
    out = TPL
    for k, v in (("{{ROBOTS}}", ROBOTS), ("{{TITLE}}", e(title)), ("{{URL}}", e(url)), ("{{DESC}}", e(desc)),
                 ("{{STYLE}}", STYLE), ("{{CRUMB}}", crumb), ("{{H1}}", e(h1)), ("{{BODY}}", body), ("{{SOURCE}}", SOURCE)):
        out = out.replace(k, v)
    return out


pages = {}
lis = "".join(f'<li><a href="{BASE}{slug(st)}/">{e(STATES[st])}<small>{len(data[st])}</small></a></li>'
              for st in sorted(data, key=lambda s: STATES[s]))
pages[""] = page(SITE + BASE, "Dialysis facilities by state", "Find a dialysis facility in the U.S.",
                 '<a href="/en/">Dialysis Questions</a> › Facilities',
                 f'  <p class="fhead">Pick a state to see every Medicare-certified dialysis facility there: address, phone, and the kinds of dialysis offered. '
                 f'{total:,} facilities in all.</p>\n  {NOTE}\n  <ul class="states">{lis}</ul>',
                 "Medicare-certified dialysis facilities in every U.S. state, from CMS data. A plain list, not a ranking.")
for st, facs in data.items():
    ckey = lambda c: re.sub(r"\s+", " ", c).strip().casefold()
    facs = sorted(facs, key=lambda f: (ckey(f["city"]), f["name"].casefold(), f["ccn"]))
    groups, body = {}, []
    for f in facs:
        groups.setdefault(ckey(f["city"]), []).append(f)
    def shown_city(fs):
        # among CMS spellings: no ALL CAPS and no typo like "MIddletown"; then the most capitals
        # (McAllen, LaGrange, SeaTac are the towns' own spellings); then the most used
        spell = [re.sub(r"\s+", " ", f["city"]).strip() for f in fs]
        best = max(set(spell), key=lambda c: (not re.search(r"[A-Z]{2}", c), not c.isupper() and not c.islower(),
                                              sum(ch.isupper() for ch in c), spell.count(c), c))
        return best.title() if best.isupper() or best.islower() or re.search(r"[A-Z]{2}", best) else best
    jump = []
    for i, (ck, fs) in enumerate(groups.items()):
        city = shown_city(fs)
        cid = "city-" + re.sub(r"[^a-z0-9]+", "-", ck).strip("-")
        jump.append(f'<a href="#{cid}">{e(city)}</a>')
        body.append(f'  <h2 class="city" id="{cid}">{e(city)}</h2>\n  <ul class="fac">{"".join(fac_html(f) for f in fs)}</ul>')
    if len(groups) != len({ckey(f["city"]) for f in facs}) or len({re.sub(r"<[^>]+>", "", b.split("</h2>")[0]).casefold() for b in body}) != len(body):
        fails.append(f"{st}: a city is listed under two headings")
    body.insert(0, f'  <details class="cityjump"><summary>Jump to a city ({len(groups)})</summary><p>{" ".join(jump)}</p></details>')
    name = STATES[st]
    pages[slug(st)] = page(
        f"{SITE}{BASE}{slug(st)}/", f"Dialysis facilities in {name}", f"Dialysis facilities in {name}",
        f'<a href="/en/">Dialysis Questions</a> › <a href="{BASE}">Facilities</a> › {e(name)}',
        f'  <p class="fhead">{len(facs)} Medicare-certified {"facility" if len(facs) == 1 else "facilities"}, listed by city.</p>\n  {NOTE}\n'
        f'  <div class="ffind"><label for="ffind">Find by city, county, ZIP code, or facility name</label>'
        f'<input id="ffind" type="search" autocomplete="off" enterkeyhint="search"></div>\n'
        f'  <p class="fcount" id="fcount" role="status"></p>\n' + "\n".join(body),
        f"{len(facs)} Medicare-certified dialysis facilities in {name}, from CMS data. A plain list, not a ranking.")

# ── safety checks: the same rules as the question pages ──
for name, text in pages.items():
    w = f"facility page {name or 'index'}"
    ui = re.sub(r'<ul class="fac">.*?</ul>', "", text, flags=re.S)       # facility data (street numbers) left out of the 119 check
    if re.search(r"(?<!\d)119(?!\d)", html.unescape(ui)):
        fails.append(f"{w}: contains 119")
    if f"close this site and call {EMERGENCY}." not in text:
        fails.append(f"{w}: no 'call {EMERGENCY}' line")
    if text.count(f'<a class="cnow" href="tel:{EMERGENCY}">Emergency: call {EMERGENCY}<small>U.S. emergency number</small></a>') != 1:
        fails.append(f"{w}: 911 call button text differs")
    # every phone link: the 911 button once, otherwise a facility's own 10-digit number shown right next to it
    tels = re.findall(r'(?i)href\s*=\s*["\']?\s*tel:([^"\'\s>]*)', text)
    if tels.count(EMERGENCY) != 1 or any(t != EMERGENCY and not re.fullmatch(r"\+1[2-9]\d{2}[2-9]\d{6}", t) for t in tels):
        fails.append(f"{w}: a phone link that is neither 911 nor a 10-digit U.S. number")
    for t, shown in re.findall(r'<a class="tel" href="tel:([^"]+)">([^<]+)</a>', text):
        if "+1" + re.sub(r"\D", "", html.unescape(shown)) != t:
            fails.append(f"{w}: phone link {t} does not match the number shown ({shown})")
    if re.search(r"[가-힣]", text):
        fails.append(f"{w}: Korean text")
    if re.search(r'\sstyle="', text):
        fails.append(f"{w}: inline style attribute")
    if re.search(r"&#x?[0-9a-fA-F]+;", re.sub(r"&#x27;|&#39;", "", text)):
        fails.append(f"{w}: numeric character reference")
    if re.findall(r'<meta name="robots" content="([^"]+)">', text) != [ROBOTS]:
        fails.append(f"{w}: robots meta")
    if re.search(r'<(?:div|p|section|article|ul|h1|h2)[^>]*\shidden\b', text):
        fails.append(f"{w}: hidden attribute on content")
    if re.search(r"(?i)\b(star rating|rated|best|top \d+|recommended)\b", re.sub(r"also shows ratings", "", ui)):
        fails.append(f"{w}: ranking or rating words (outside facility names)")
    if "Call before you visit." not in text or "not run, reviewed, or endorsed by CMS, Medicare" not in text:
        fails.append(f"{w}: required notice missing")
for st, facs in data.items():
    pg = pages[slug(st)]
    if pg.count('<li data-k="') != len(facs) or pg.count("care-compare/details/dialysis-facility/") != len(facs):
        fails.append(f"{st}: page does not show every facility")
    if re.search(r"(?i)nocturnal|overnight", re.sub(r"<h3>.*?</h3>|data-k=\"[^\"]*\"|aria-label=\"[^\"]*\"", "", pg)):   # facility names may contain the word
        fails.append(f"{st}: 'nocturnal' wording")

print(f"facilities {total}, states {len(data)}, pages {len(pages)}, failures {len(fails)}")
for f in fails[:40]:
    print("  FAIL:", f)
if fails:
    sys.exit("Check failed: nothing written to docs/en/facilities/")
out = ROOT / "docs/en/facilities"
for name, text in pages.items():
    d = out / name if name else out
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(text, encoding="utf-8")
stale = sorted(p.name for p in out.iterdir() if p.is_dir() and p.name not in pages)
if stale:
    sys.exit(f"old state folders in docs/en/facilities: {', '.join(stale)} — move them to ~/_삭제대기/")
# sitemap: the English Q&A pages are noindex, so search engines only find these pages through this list
import datetime as _dt
_day = _dt.date.today().isoformat()
_urls = "".join(f"  <url><loc>{SITE}{BASE}{n + '/' if n else ''}</loc><lastmod>{_day}</lastmod></url>\n" for n in pages) if INDEX else ""
(out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + _urls + "</urlset>\n", encoding="utf-8")
print("docs/en/facilities/ written")
