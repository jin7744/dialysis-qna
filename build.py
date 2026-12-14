#!/usr/bin/env python3
"""cards.py + 원문 스냅숏 -> docs/index.html (v2).

원문은 완결된 덩어리(자주하는 질문 하나, 또는 제목에서 다음 제목 앞까지)로만 가져온다.
빌드 끝에 완성된 HTML을 카드·덩어리 단위로 다시 읽어 원문과 대조하고,
하나라도 틀리면 docs/index.html 을 쓰지 않고 멈춘다."""
import hashlib, html, json, re, sys
from pathlib import Path
from cards import SOURCES, CARDS, TOPICS, CHECKED, KDCA

ROOT = Path(__file__).parent
norm = lambda s: re.sub(r"\s+", " ", s).strip()
squash = lambda s: re.sub(r"\s+", "", s)

src_lines = {k: [norm(l) for l in (ROOT / v["file"]).read_text(encoding="utf-8").splitlines() if l.strip()]
             for k, v in SOURCES.items()}

HEAD0 = re.compile(r"^\d+\. ")      # 1. 2. ...
HEAD1 = re.compile(r"^\d+\) ?")     # 1) 2) ...
# 원문 본문의 큰 구역 제목 (질병관리청 국가건강정보포털 공통 틀)
SECTION = {"개요", "개요-정의", "개요-원인", "개요-종류", "개요-경과 및 예후", "증상", "진단 및 검사", "치료",
           "위험요인 및 예방", "치료의 적응증", "치료 방법", "치료 관련 주의사항", "치료 관련 합병증 및 부작용",
           "치료 후 관리", "치료 관련 검사", "자주하는 질문", "참고문헌", "지원체계", "Q.", "A.",
           "건강에 미치는 영향", "평가 및 검사", "실천 방법-맞춤형 실천 방법"}
BODY_START = 246   # 원문 txt 에서 이 줄 이전은 메뉴·목차·요약 상자


def is_heading(l):
    return bool(HEAD0.match(l) or HEAD1.match(l))


def is_boundary(l):
    return is_heading(l) or l in SECTION or l.startswith("본 공공저작물")


def find_one(src, prefix, start=BODY_START):
    p = norm(prefix)
    hits = [i for i, l in enumerate(src_lines[src]) if i >= start and (l == p if p in SECTION else l.startswith(p))]
    if p in SECTION and len(hits) == 2:   # 첫째는 글머리 목차, 둘째가 본문 제목
        hits = hits[1:]
    if len(hits) != 1:
        sys.exit(f"[실패] {src} '{prefix}' 으로 시작하는 본문 줄이 {len(hits)}개 (정확히 1개여야 함)")
    return hits[0]


def level(l):
    """제목 단계: 큰 구역 0, '1.' 1, '1)' 2. 제목이 아니면 None."""
    if l in SECTION or l.startswith("본 공공저작물"):
        return 0
    if HEAD0.match(l):
        return 1
    if HEAD1.match(l):
        return 2
    return None


def faq_zone(src):
    L = src_lines[src]
    z = [i for i, l in enumerate(L) if i >= BODY_START and l == "자주하는 질문"]
    return z[-1] if z else len(L)


def resolve(unit):
    """덩어리 하나를 원문 줄 목록으로. 완결성 규칙을 어기면 멈춘다."""
    src, mode = unit[0], unit[1]
    L = src_lines[src]
    if mode == "faq":
        i = find_one(src, unit[2])
        if L[i - 1] != "Q." or L[i + 1] != "A." or i < faq_zone(src):
            sys.exit(f"[실패] {src} '{unit[2]}' 는 자주하는 질문의 질문 줄이 아님")
        j = i + 2
        while j < len(L) and not (L[j] == "Q." or L[j] == "참고문헌" or L[j].startswith("본 공공저작물")):
            j += 1
        if j == i + 2:
            sys.exit(f"[실패] {src} '{unit[2]}' 의 답이 비어 있음")
        return [("q", L[i])] + [("p", l) for l in L[i + 2:j]], L[i:j]
    if mode == "span":
        i, j = find_one(src, unit[2]), find_one(src, unit[3])
        if j < i:
            sys.exit(f"[실패] {src} '{unit[2]}' 구간의 끝이 시작보다 앞")
        if i >= faq_zone(src):
            sys.exit(f"[실패] {src} '{unit[2][:20]}' 자주하는 질문은 span 이 아니라 faq 로만 가져온다")
        # 시작: 제목 줄이거나, 큰 구역 제목 바로 다음 줄
        start_lv = level(L[i])
        if start_lv is None:
            if L[i - 1] in SECTION and L[i - 1] not in ("Q.", "A."):
                start_lv = 0
            else:
                sys.exit(f"[실패] {src} '{unit[2][:20]}' 는 제목에서 시작하지 않음")
        # 끝: 다음 줄이 시작과 같거나 더 큰 단계의 제목이어야 한다 (덩어리를 중간에서 끊지 않음)
        nxt = level(L[j + 1]) if j + 1 < len(L) else 0
        if nxt is None or nxt > start_lv:
            sys.exit(f"[실패] {src} '{unit[3][:20]}' 다음 줄 '{L[j+1][:30]}' 이 같은 단계 제목이 아님 — 덩어리를 중간에서 자름")
        if start_lv > 1:
            sys.exit(f"[실패] {src} '{unit[2][:20]}' 는 '1)' 같은 작은 항목에서 시작함 — 위 '1.' 제목과 앞 설명(적용 조건)부터 가져와야 함")
        if all(level(x) is not None for x in L[i:j + 1]):
            sys.exit(f"[실패] {src} '{unit[2][:20]}' 구간에 제목만 있고 내용이 없음(그림만 있는 항목일 수 있음)")
        if any(level(x) is not None and level(x) <= start_lv for x in L[i + 1:j + 1]):
            sys.exit(f"[실패] {src} '{unit[2][:20]}' 구간이 같은 단계의 다음 제목을 넘음 — 한 덩어리는 제목 하나 아래만")
        if any(x in ("Q.", "A.", "자주하는 질문", "참고문헌") for x in L[i + 1:j + 1]):
            sys.exit(f"[실패] {src} '{unit[2][:20]}' 구간이 큰 구역 경계를 넘음")
        return [("h" if level(l) is not None else "p", l) for l in L[i:j + 1]], L[i:j + 1]
    sys.exit(f"[실패] 알 수 없는 방식 {mode}")


def render_lines(lines):
    """원문 줄을 문단으로. ':' 한 글자 줄은 앞 줄에 붙인다(원문 화면 표시와 같게)."""
    out = []
    for kind, t in lines:
        if t == ":" and out:
            out[-1] = (out[-1][0], out[-1][1] + ":")
        else:
            out.append((kind, t))
    return "\n".join(f'<p class="oq"><b>{e(t)}</b></p>' if k == "q" else
                     f'<p><b>{e(t)}</b></p>' if k == "h" else f'<p>{e(t)}</p>' for k, t in out)


e = html.escape
topic_name = dict(TOPICS)
WHO = {"공통", "혈액투석", "복막투석"}
APPROVE = "--approve" in sys.argv
SITE = "https://tuseok.kr"
INDEX = True    # 검색 노출. 2026-12-12 사장 결정(텔레 13034). False 면 noindex.
DRAFT = True    # 의료진 검토 전. 화면·JSON-LD·llms.txt 모두에 미감수 표시를 남긴다(INDEX 와 별개).

# 출처 메타데이터 점검: 파일 번호와 주소 번호가 같아야 한다
for k, v in SOURCES.items():
    n = re.search(r"kd_(\d+)\.txt$", v["file"])
    if not n or v["url"] != KDCA + n.group(1) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v["updated"]):
        sys.exit(f"[실패] 출처 {k}: 파일·주소·수정일 표기가 맞지 않음")
    if ("업데이트 :" + v["updated"]) not in src_lines[k]:
        sys.exit(f"[실패] 출처 {k}: 수정일 {v['updated']} 이 원문 스냅숏의 '업데이트' 날짜와 다름")


def fig_html(s, lines):
    S = SOURCES[s]
    return f"""    <figure class="unit" data-src="{s}">
      <blockquote lang="ko">
{render_lines(lines)}
      </blockquote>
      <figcaption class="src">출처: {e(S["org"])} 「<a href="{e(S["url"])}" rel="noopener" target="_blank">{e(S["title"])}</a>」에서 발췌<br>원문 수정일 {S["updated"]}, 저희가 확인한 날 {CHECKED}</figcaption>
    </figure>"""


def answer_html(c):
    """카드 답 부분(안내·원문 덩어리·진료실 질문). 목록 페이지와 질문별 페이지가 같은 글을 쓴다."""
    figs = [fig_html(s, lines) for s, lines in c["_units"]]
    first_ = c.get("note_first") or c.get("note_only")
    nlabel = "투석 질문집이 적은 안내" + (" · 의료진 검토 전" if DRAFT else "")
    # 노란색 = 바로 연락하라는 안내만. 놓이는 순서(note_first)와 따로 정한다(코덱스 2차 3-5).
    alert = bool(re.search(r"119|바로|즉시|당장", c.get("note") or ""))
    note = f'\n    <p class="note{"" if alert else " info"}"><span class="notelabel">{nlabel}</span> {c["note"]}</p>' if c.get("note") else ""
    first = c.get("note_first") or c.get("note_only")
    voice = "" if c.get("note_only") else '\n    <p class="voice">원문 그대로 · 질병관리청 국가건강정보포털</p>'
    asks = "".join(f"<li>{e(a)}</li>" for a in c["ask"])
    return f"""{note if first else ""}{voice}
{chr(10).join(figs)}{"" if first else note}
    <div class="ask">
      <h3>진료실에서 이렇게 물어보세요</h3>
      <ul>{asks}</ul>
      <p class="mine">질문 제목과 이 질문들은 저희가 적었습니다. 원문이 아닙니다.</p>
    </div>"""


def qpath(c):
    return f"/ko/q/{c['id']}/"


def summary_html(c):
    return f'<summary><span class="qtext">{e(c["q"])}</span><span class="tag"><span class="who">{e(c["who"])}</span> {e(topic_name[c["topic"]])}</span></summary>'


blocks, ids = [], set()
for c in CARDS:
    if c["id"] in ids or c["topic"] not in topic_name or c.get("who") not in WHO:
        sys.exit(f"[실패] 카드 {c['id']}: id 중복이거나 주제·대상 표시가 잘못됨")
    if not c["units"] and not (c.get("note_only") and c.get("note")):
        sys.exit(f"[실패] 카드 {c['id']}: 원문 덩어리가 없음 (안내만 있는 카드는 note_only 로 표시)")
    if c.get("note_only") and c["units"]:
        sys.exit(f"[실패] 카드 {c['id']}: note_only 카드에 원문 덩어리가 있음")
    ids.add(c["id"])
    res = [resolve(u) for u in c["units"]]
    c["_units"] = [(u[0], r[0]) for u, r in zip(c["units"], res)]
    c["_raw"] = [r[1] for r in res]
    c["_answer"] = answer_html(c)
    alltext = " ".join(t for _, ls in c["_units"] for _, t in ls)
    blocks.append(f"""
<details class="qa" id="{c["id"]}" data-topic="{c["topic"]}" data-key="{e(c["q"] + " " + c["keys"] + " " + c["who"])}" data-search="{e(c["q"] + " " + c["keys"] + " " + alltext)}">
  {summary_html(c)}
  <div class="answer">{c["_answer"]}
    <p class="permalink"><a href="{qpath(c)}">이 질문만 따로 열기</a> <a class="printlink" href="{qpath(c)}?print=1">이 질문 인쇄하기</a></p>
  </div>
</details>""")

tabs = '<button type="button" class="tab" aria-pressed="true" data-topic="all">전체</button>' + "".join(
    f'<button type="button" class="tab" aria-pressed="false" data-topic="{k}">{e(v)}</button>' for k, v in TOPICS)
srclist = "".join(f'<li><a href="{e(v["url"])}" rel="noopener" target="_blank">{e(v["title"])}</a> (원문 수정일 {v["updated"]})</li>'
                  for v in SOURCES.values())

# ── 검색·AI 검색용 정보 (화면에 보이는 글과 같은 내용만 넣는다) ──


def plain(h):
    return squash_space(html.unescape(re.sub(r"<[^>]+>", " ", h)))


def squash_space(t):
    return re.sub(r"\s+", " ", t).strip()


faq = []
for c in CARDS:
    parts = []
    if c.get("note") and (c.get("note_first") or c.get("note_only")):
        parts.append("투석 질문집이 적은 안내: " + plain(c["note"]))
    for s, lines in c["_units"]:
        S = SOURCES[s]
        parts.append(" ".join(t for _, t in lines) + f" (출처: {S['org']} 「{S['title']}」, {S['url']}, 원문 수정일 {S['updated']})")
    if c.get("note") and not (c.get("note_first") or c.get("note_only")):
        parts.append("투석 질문집이 적은 안내: " + plain(c["note"]))
    faq.append({"@type": "Question", "name": c["q"], "url": f"{SITE}/#{c['id']}",
                "acceptedAnswer": {"@type": "Answer", "text": " ".join(parts)}})
jsonld = {"@context": "https://schema.org", "@graph": [
    {"@type": "WebSite", "@id": SITE + "/#site", "url": SITE + "/", "name": "투석 질문집", "inLanguage": "ko-KR"},
    {"@type": "FAQPage", "@id": SITE + "/#faq", "url": SITE + "/", "inLanguage": "ko-KR", "isPartOf": {"@id": SITE + "/#site"},
     "name": "혈액투석·복막투석 환자가 자주 묻는 질문", "dateModified": CHECKED,
     "description": "질병관리청 국가건강정보포털 글을 글자 그대로 옮긴 안내입니다. 진료를 대신하지 않습니다."
                    + (" 아직 의료진 검토를 받지 않은 시안입니다." if DRAFT else ""),
     "isBasedOn": [{"@type": "WebPage", "name": v["title"], "url": v["url"], "publisher": {"@type": "GovernmentOrganization", "name": "질병관리청"}} for v in SOURCES.values()],
     "mainEntity": faq}]}
JSONLD = json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/")

tpl = (ROOT / "template.html").read_text(encoding="utf-8")
out = (tpl.replace("{{TABS}}", tabs).replace("{{CARDS}}", "\n".join(blocks)).replace("{{CHECKED}}", CHECKED)
          .replace("{{COUNT}}", str(len(CARDS))).replace("{{SOURCES}}", srclist)
          .replace("{{SITE}}", SITE).replace("{{ROBOTS}}", "index, follow" if INDEX else "noindex, nofollow")
          .replace("{{JSONLD}}", JSONLD))
if "{{" in out:
    sys.exit("[실패] 템플릿 자리표시가 남아 있음")
generated = out

# ── 질문별 페이지 /ko/q/<id>/ ──
faq_by_id = {c["id"]: f for c, f in zip(CARDS, faq)}
STYLE = re.search(r"<style>\n(.*?)</style>", tpl, re.S).group(1)
qtpl = (ROOT / "template_q.html").read_text(encoding="utf-8")


def q_jsonld(c):
    url = SITE + qpath(c)
    used = []
    for s_, _ in c["_units"]:
        if s_ not in used:
            used.append(s_)
    return {"@context": "https://schema.org", "@graph": [
        {"@type": "MedicalWebPage", "@id": url, "url": url, "name": c["q"], "inLanguage": "ko-KR",
         "isPartOf": {"@id": SITE + "/#site"}, "dateModified": CHECKED,
         "description": "질병관리청 국가건강정보포털 글을 글자 그대로 옮긴 안내입니다. 진료를 대신하지 않습니다."
                        + (" 아직 의료진 검토를 받지 않은 시안입니다." if DRAFT else ""),
         "isBasedOn": [{"@type": "WebPage", "name": SOURCES[k]["title"], "url": SOURCES[k]["url"],
                        "publisher": {"@type": "GovernmentOrganization", "name": "질병관리청"}} for k in used],
         "mainEntity": {"@type": "Question", "name": c["q"], "acceptedAnswer": faq_by_id[c["id"]]["acceptedAnswer"]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "투석 질문집", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": c["q"], "item": url}]}]}


def q_desc(c):
    t = " ".join(t for _, ls in c["_units"] for _, t in ls) or plain(c.get("note", ""))
    return (t[:110] + "…") if len(t) > 110 else t


def srcline(c):
    used = list(dict.fromkeys(s_ for s_, _ in c["_units"]))
    if not used:
        return '<p class="srcline">원문 인용 없이 저희가 적은 안내입니다. 아래 안내의 근거 주소를 확인하세요.</p>'
    return "".join(f'<p class="srcline">원문: 질병관리청 「<a href="{e(SOURCES[k]["url"])}" rel="noopener" target="_blank">{e(SOURCES[k]["title"])}</a>」 · 원문 수정일 {SOURCES[k]["updated"]} · 저희가 확인한 날 {CHECKED}</p>' for k in used)


qpages = {}
for c in CARDS:
    url = SITE + qpath(c)
    related = "".join(f'<li><a href="{qpath(o)}">{e(o["q"])}</a></li>' for o in CARDS if o["topic"] == c["topic"] and o is not c)
    page = (qtpl.replace("{{STYLE}}", STYLE).replace("{{ROBOTS}}", "index, follow" if INDEX else "noindex, nofollow")
            .replace("{{TITLE}}", e(c["q"])).replace("{{URL}}", url)
            .replace("{{HREFLANG}}", f'<link rel="alternate" hreflang="ko-KR" href="{url}">')
            .replace("{{DESC}}", e(q_desc(c)))
            .replace("{{JSONLD}}", json.dumps(q_jsonld(c), ensure_ascii=False).replace("</", "<\\/"))
            .replace("{{Q}}", e(c["q"])).replace("{{WHO}}", e(c["who"])).replace("{{TOPIC}}", e(topic_name[c["topic"]]))
            .replace("{{SRCLINE}}", srcline(c))
            .replace("{{ANSWER}}", c["_answer"]).replace("{{MORE}}", (f'<section class="more" aria-label="같은 주제의 다른 질문">\n    <h2>{e(topic_name[c["topic"]])}: 다른 질문</h2>\n    <ul>{related}</ul>\n  </section>' if related else ""))
            .replace("{{CHECKED}}", CHECKED))
    if "{{" in page:
        sys.exit(f"[실패] 질문 페이지 {c['id']}: 템플릿 자리표시가 남아 있음")
    qpages[c["id"]] = page
qgenerated = dict(qpages)

# ── 검증 1: 완성된 HTML 을 카드 → 덩어리 단위로 다시 읽어 원문과 대조 ──
fails, nunits = [], 0
found = re.findall(r'<details class="qa" id="([^"]+)"(.*?)</details>', out, re.S)
if [f[0] for f in found] != [c["id"] for c in CARDS]:
    fails.append("카드 목록·순서가 정의와 다름")
for (cid, body), c in zip(found, CARDS):
    if summary_html(c) not in body:
        fails.append(f"{cid}: 질문 제목·대상 표시가 정의와 다름")
    figs = re.findall(r'    <figure class="unit".*?</figure>', body, re.S)
    if len(figs) != len(c["units"]) or body.count("<blockquote") != len(c["units"]):
        fails.append(f"{cid}: 원문 덩어리 {len(figs)}개, 정의 {len(c['units'])}개"); continue
    for fig, (s2, lines), raw in zip(figs, c["_units"], c["_raw"]):
        nunits += 1
        # 원문 줄에서 새로 만든 HTML 과 한 글자도 다르지 않아야 한다 (숨김 속성·끼워 넣기·출처 바꿔치기 모두 걸림)
        if fig != fig_html(s2, lines):
            fails.append(f"{cid}: 덩어리 HTML 이 원문({s2})에서 만든 것과 다름")
        if [t for _, t in lines] != [x for x in raw if x != "A."] or \
                not any(src_lines[s2][k:k + len(raw)] == raw for k in range(len(src_lines[s2]))):
            fails.append(f"{cid}: 덩어리가 원문에서 이어진 구간이 아님")
        paras = [html.unescape(re.sub(r"<[^>]+>", "", m)) for m in re.findall(r"<p[^>]*>(.*?)</p>", fig, re.S)]
        if squash("".join(paras)) != squash("".join(t for _, t in lines)):
            fails.append(f"{cid}: 덩어리 글이 원문({s2})과 다름")

if out != generated:
    fails.append("만든 페이지가 기록 직전에 바뀜")
# 질문별 페이지: 답 부분이 목록과 같은 글 하나뿐이고, 원문 덩어리가 원문에서 만든 것과 같아야 한다
for c in CARDS:
    pg = qpages.get(c["id"], "")
    if pg != qgenerated[c["id"]]:
        fails.append(f"질문 페이지 {c['id']}: 기록 직전에 바뀜")
    if pg.count(c["_answer"]) != 1 or pg.count("<blockquote") != len(c["units"]):
        fails.append(f"질문 페이지 {c['id']}: 답 부분이 목록 페이지와 다름")
    qfigs = re.findall(r'    <figure class="unit".*?</figure>', pg, re.S)
    if qfigs != [fig_html(s_, lines) for s_, lines in c["_units"]]:
        fails.append(f"질문 페이지 {c['id']}: 원문 덩어리가 원문에서 만든 것과 다름")
    m = re.findall(r'<script type="application/ld\+json">(.*?)</script>', pg, re.S)
    if len(m) != 1 or json.loads(m[0]) != q_jsonld(c):
        fails.append(f"질문 페이지 {c['id']}: 검색용 정보(JSON-LD)가 다름")
# 검색용 정보(JSON-LD)도 정의에서 만든 것과 같아야 한다
m = re.findall(r'<script type="application/ld\+json">(.*?)</script>', out, re.S)
if len(m) != 1 or json.loads(m[0]) != jsonld:
    fails.append("검색용 정보(JSON-LD)가 정의에서 만든 것과 다름")

# ── 검증 2: 승인 잠금. 카드·대상·원문 덩어리가 승인본(approved.json)과 같아야 한다 ──
def fingerprint(c):
    return {"who": c["who"], "q": c["q"], "note": hashlib.sha256((c.get("note") or "").encode()).hexdigest()[:16],
            "ask": hashlib.sha256("\n".join(c["ask"]).encode()).hexdigest()[:16],
            "flags": [bool(c.get("note_first")), bool(c.get("note_only"))],
            "units": [hashlib.sha256("\n".join(r).encode()).hexdigest()[:16] for r in c["_raw"]]}
current = {c["id"]: fingerprint(c) for c in CARDS}
approved_path = ROOT / "approved.json"
approved = json.loads(approved_path.read_text(encoding="utf-8")) if approved_path.exists() else {}
diff = sorted(set(current) ^ set(approved)) + sorted(k for k in set(current) & set(approved) if current[k] != approved[k])
if diff and not APPROVE:
    fails.append(f"승인본과 다른 카드 {len(diff)}개: {', '.join(diff)} — 내용을 사람이 확인한 뒤 --approve 로 승인")

print(f"카드 {len(CARDS)}개, 원문 덩어리 {nunits}개, 검증 실패 {len(fails)}개")
for f in fails:
    print("  실패:", f)
json.dump({"cards": len(CARDS), "units": nunits, "fail": len(fails)},
          open(ROOT / "verify.json", "w"), ensure_ascii=False)
if fails or nunits == 0:
    sys.exit("검증 실패: docs/index.html 을 쓰지 않았습니다")
if APPROVE and diff:
    approved_path.write_text(json.dumps(current, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"승인본 갱신: {', '.join(diff)}")
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/index.html").write_text(out, encoding="utf-8")
for cid, pg in qpages.items():
    d = ROOT / "docs/ko/q" / cid
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(pg, encoding="utf-8")
(ROOT / "docs/robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\nSitemap: {SITE}/en/sitemap.xml\nSitemap: {SITE}/en/facilities/sitemap.xml\n", encoding="utf-8")
(ROOT / "docs/sitemap.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{SITE}/</loc><lastmod>{CHECKED}</lastmod></url>
""" + "".join(f"  <url><loc>{SITE}{qpath(c)}</loc><lastmod>{CHECKED}</lastmod></url>\n" for c in CARDS) + """</urlset>
""", encoding="utf-8")
llms = [f"# 투석 질문집", "",
        "> 혈액투석·복막투석 환자가 자주 묻는 질문에, 질병관리청 국가건강정보포털 글을 한 덩어리씩 글자 그대로 옮겨 둔 무료 안내입니다. "
        "진료를 대신하지 않으며, 응급 상황에서는 다니는 투석실이나 119에 연락해야 합니다.", "",
        f"- 원문 확인일: {CHECKED}",
        "- 인용 조건: 공공누리 제4유형(출처표시, 상업적 이용금지, 변경금지). 인용할 때 원문 주소를 함께 밝혀 주세요.",
        "- 질문 제목, 대상 표시, 진료실 질문, '투석 질문집이 적은 안내'는 이 사이트가 적은 글이고 나머지는 원문입니다.",
        "- 지금은 시안이며 아직 의료진 검토를 받지 않았습니다." if DRAFT else "",
        f"- 영어(미국) 판: {SITE}/en/ (미국 NIDDK 원문을 옮긴 별도 내용이며 이 한국어 글의 번역이 아닙니다. 안내: {SITE}/en/llms.txt)",
        "", "## 질문"]
llms += [f"- [{c['q']}]({SITE}{qpath(c)}): {c['who']}, {topic_name[c['topic']]}" for c in CARDS]
llms += ["", "## 원문 출처"] + [f"- [{v['title']}]({v['url']}): 질병관리청, 원문 수정일 {v['updated']}" for v in SOURCES.values()]
(ROOT / "docs/llms.txt").write_text("\n".join(l for l in llms if l is not None) + "\n", encoding="utf-8")
print("docs/index.html 기록함")
