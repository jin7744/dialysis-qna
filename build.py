#!/usr/bin/env python3
"""cards.py + 원문 스냅숏 -> docs/index.html (v2).

원문은 완결된 덩어리(자주하는 질문 하나, 또는 제목에서 다음 제목 앞까지)로만 가져온다.
빌드 끝에 완성된 HTML을 카드·덩어리 단위로 다시 읽어 원문과 대조하고,
하나라도 틀리면 docs/index.html 을 쓰지 않고 멈춘다."""
import html, json, re, sys
from pathlib import Path
from cards import SOURCES, CARDS, TOPICS, CHECKED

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


def resolve(unit):
    """덩어리 하나를 원문 줄 목록으로. 완결성 규칙을 어기면 멈춘다."""
    src, mode = unit[0], unit[1]
    L = src_lines[src]
    if mode == "faq":
        i = find_one(src, unit[2])
        if L[i - 1] != "Q." or L[i + 1] != "A.":
            sys.exit(f"[실패] {src} '{unit[2]}' 는 자주하는 질문의 질문 줄이 아님")
        j = i + 2
        while j < len(L) and not (L[j] == "Q." or L[j] == "참고문헌" or L[j].startswith("본 공공저작물")):
            j += 1
        return [("q", L[i])] + [("p", l) for l in L[i + 2:j]], L[i:j]
    if mode == "span":
        i, j = find_one(src, unit[2]), find_one(src, unit[3])
        if j < i:
            sys.exit(f"[실패] {src} '{unit[2]}' 구간의 끝이 시작보다 앞")
        if not (is_boundary(L[i]) or is_boundary(L[i - 1])):
            sys.exit(f"[실패] {src} '{unit[2][:20]}' 는 제목이나 구역 경계에서 시작하지 않음")
        if not is_boundary(L[j + 1]):
            sys.exit(f"[실패] {src} '{unit[3][:20]}' 다음 줄 '{L[j+1][:30]}' 이 제목이 아님 — 덩어리를 중간에서 자름")
        if any(x in ("Q.", "A.", "자주하는 질문", "참고문헌") for x in L[i + 1:j + 1]):
            sys.exit(f"[실패] {src} '{unit[2][:20]}' 구간이 큰 구역 경계를 넘음")
        return [("h" if (is_heading(l) or l in SECTION) else "p", l) for l in L[i:j + 1]], L[i:j + 1]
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
blocks, ids = [], set()
for c in CARDS:
    if c["id"] in ids or c["topic"] not in topic_name or c.get("who") not in WHO:
        sys.exit(f"[실패] 카드 {c['id']}: id 중복이거나 주제·대상 표시가 잘못됨")
    ids.add(c["id"])
    res = [resolve(u) for u in c["units"]]
    c["_units"] = [(u[0], r[0]) for u, r in zip(c["units"], res)]
    c["_raw"] = [r[1] for r in res]
    figs = []
    for s, lines in c["_units"]:
        S = SOURCES[s]
        figs.append(f'''    <figure class="unit" data-src="{s}">
      <blockquote lang="ko">
{render_lines(lines)}
      </blockquote>
      <figcaption class="src">출처: {e(S["org"])} 「<a href="{e(S["url"])}" rel="noopener" target="_blank">{e(S["title"])}</a>」에서 발췌<br>원문 수정일 {S["updated"]}, 저희가 확인한 날 {CHECKED}</figcaption>
    </figure>''')
    note = f'\n    <p class="note"><span class="notelabel">저희가 적은 안내</span> {c["note"]}</p>' if c.get("note") else ""
    asks = "".join(f"<li>{e(a)}</li>" for a in c["ask"])
    alltext = " ".join(t for _, ls in c["_units"] for _, t in ls)
    blocks.append(f'''
<details class="qa" id="{c["id"]}" data-topic="{c["topic"]}" data-key="{e(c["q"] + " " + c["keys"] + " " + c["who"])}" data-search="{e(c["q"] + " " + c["keys"] + " " + alltext)}">
  <summary><span class="qtext">{e(c["q"])}</span><span class="tag"><span class="who">{e(c["who"])}</span> {e(topic_name[c["topic"]])}</span></summary>
  <div class="answer">
    <p class="voice">질병관리청 글에서 그대로 옮긴 부분</p>
{note if c.get("note_first") else ""}
{chr(10).join(figs)}{"" if c.get("note_first") else note}
    <div class="ask">
      <h3>진료실에서 이렇게 물어보세요</h3>
      <ul>{asks}</ul>
      <p class="mine">질문 제목과 이 질문들은 저희가 적었습니다. 원문이 아닙니다.</p>
    </div>
  </div>
</details>''')

tabs = '<button type="button" class="tab" aria-pressed="true" data-topic="all">전체</button>' + "".join(
    f'<button type="button" class="tab" aria-pressed="false" data-topic="{k}">{e(v)}</button>' for k, v in TOPICS)
srclist = "".join(f'<li><a href="{e(v["url"])}" rel="noopener" target="_blank">{e(v["title"])}</a> (원문 수정일 {v["updated"]})</li>'
                  for v in SOURCES.values())

tpl = (ROOT / "template.html").read_text(encoding="utf-8")
out = (tpl.replace("{{TABS}}", tabs).replace("{{CARDS}}", "\n".join(blocks)).replace("{{CHECKED}}", CHECKED)
          .replace("{{COUNT}}", str(len(CARDS))).replace("{{SOURCES}}", srclist))
if "{{" in out:
    sys.exit("[실패] 템플릿 자리표시가 남아 있음")

# ── 검증: 완성된 HTML 을 카드 → 덩어리 단위로 다시 읽어 원문과 대조 ──
url2src = {v["url"]: k for k, v in SOURCES.items()}
fails, nunits = [], 0
found = re.findall(r'<details class="qa" id="([^"]+)"(.*?)</details>', out, re.S)
if [f[0] for f in found] != [c["id"] for c in CARDS]:
    fails.append("카드 목록·순서가 정의와 다름")
for (cid, body), c in zip(found, CARDS):
    figs = re.findall(r'<figure class="unit" data-src="([^"]+)">(.*?)</figure>', body, re.S)
    if len(figs) != len(c["units"]) or not figs:
        fails.append(f"{cid}: 원문 덩어리 {len(figs)}개, 정의 {len(c['units'])}개"); continue
    for (s, fig), (s2, lines), raw in zip(figs, c["_units"], c["_raw"]):
        nunits += 1
        paras = [html.unescape(re.sub(r"<[^>]+>", "", m)) for m in re.findall(r"<p[^>]*>(.*?)</p>", fig, re.S)]
        link = re.search(r'<figcaption class="src">.*?href="([^"]+)"', fig, re.S)
        if s != s2 or not link or url2src.get(html.unescape(link.group(1))) != s:
            fails.append(f"{cid}: 출처 표시가 원문({s2})과 다름")
        if squash("".join(paras)) != squash("".join(t for _, t in lines)):
            fails.append(f"{cid}: 덩어리 글이 원문({s2})과 다름: {''.join(paras)[:40]}")
        # 덩어리가 원문에서 실제로 이어진 줄인지 (원문 전체 글에 그대로 들어 있는지)
        if [t for _, t in lines] != [x for x in raw if x != "A."] or \
                not any(src_lines[s2][k:k + len(raw)] == raw for k in range(len(src_lines[s2]))):
            fails.append(f"{cid}: 덩어리가 원문에서 이어진 구간이 아님")

print(f"카드 {len(CARDS)}개, 원문 덩어리 {nunits}개, 검증 실패 {len(fails)}개")
for f in fails:
    print("  실패:", f)
json.dump({"cards": len(CARDS), "units": nunits, "fail": len(fails)},
          open(ROOT / "verify.json", "w"), ensure_ascii=False)
if fails or nunits == 0:
    sys.exit("검증 실패: docs/index.html 을 쓰지 않았습니다")
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/index.html").write_text(out, encoding="utf-8")
print("docs/index.html 기록함")
