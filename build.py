#!/usr/bin/env python3
"""cards.py + 원문 스냅숏 -> site/index.html. 원문은 줄 단위로 그대로 가져오며, 끝에 문자열 대조로 검증한다."""
import html, json, re, sys
from pathlib import Path
from cards import SOURCES, CARDS, TOPICS, CHECKED

ROOT = Path(__file__).parent
norm = lambda s: re.sub(r"\s+", " ", s).strip()

src_lines = {k: [norm(l) for l in (ROOT / v["file"]).read_text(encoding="utf-8").splitlines() if l.strip()]
             for k, v in SOURCES.items()}


def resolve(item):
    src, mode, start = item[0], item[1], item[2]
    hits = [l for l in src_lines[src] if l.startswith(norm(start))] if mode == "line" else \
           [l for l in src_lines[src] if norm(start) in l]
    if len(hits) != 1:
        sys.exit(f"[실패] {src} '{start}' 일치 {len(hits)}줄 (정확히 1줄이어야 함)")
    line = hits[0]
    if mode == "sent":
        i = line.index(norm(start)); j = line.index(norm(item[3]), i) + len(norm(item[3]))
        return line[i:j]
    return line


HEAD1 = re.compile(r"^\d+\)")   # 1) 2) ...
HEAD0 = re.compile(r"^\d+\. ")   # 1. 2. ...


STOP = {"Q.", "A.", "자주하는 질문", "개요", "치료의 적응증", "치료 방법", "치료 후 관리",
        "건강에 미치는 영향", "평가 및 검사", "실천 방법-맞춤형 실천 방법", "참고문헌"}


def parent_of(src, line):
    """원문에서 이 줄이 속한 바로 위 제목 줄. 큰 구역 경계(Q./A./자주하는 질문 등)를 넘으면 없음."""
    lines = src_lines[src]
    i = lines.index(line) if line in lines else next(k for k, l in enumerate(lines) if line in l)
    want = (HEAD0,) if HEAD1.match(line) else () if HEAD0.match(line) else (HEAD1,) if line.startswith("°") else (HEAD1, HEAD0)
    if not want:
        return None
    for j in range(i - 1, -1, -1):
        if lines[j] in STOP:
            return None
        if any(p.match(lines[j]) for p in want):
            return lines[j]
    return None


e = html.escape
topic_name = dict(TOPICS)
blocks, index, CTX_FAIL = [], [], []
for c in CARDS:
    quotes = [(q[0], resolve(q)) for q in c["quote"]]
    c["_quotes"] = quotes
    texts = [t for _, t in quotes]
    for k, (src, t) in enumerate(quotes):
        par = parent_of(src, t)
        if par and par not in texts[:k]:
            CTX_FAIL.append(f"[실패] 카드 {c['id']}: '{t[:30]}' 의 상위 제목 '{par[:40]}' 이 앞에 없음")
    used = sorted({s for s, _ in quotes})
    paras = "\n".join(f'<p><b>{e(t)}</b></p>' if (HEAD0.match(t) or HEAD1.match(t)) else f'<p>{e(t)}</p>' for _, t in quotes)
    src_html = "".join(
        f'<p class="src">출처: {e(SOURCES[s]["org"])} 「<a href="{e(SOURCES[s]["url"])}" rel="noopener" target="_blank">{e(SOURCES[s]["title"])}</a>」<br>'
        f'원문 수정일 {SOURCES[s]["updated"]}, 저희가 확인한 날 {CHECKED}</p>' for s in used)
    asks = "".join(f"<li>{e(a)}</li>" for a in c["ask"])
    blocks.append(f'''
<details class="qa" id="{c["id"]}" data-topic="{c["topic"]}" data-key="{e(c["q"] + " " + c["keys"])}" data-search="{e(c["q"] + " " + c["keys"] + " " + " ".join(t for _, t in quotes))}">
  <summary><span class="qtext">{e(c["q"])}</span><span class="tag">{e(topic_name[c["topic"]])}</span></summary>
  <div class="answer">
    <p class="voice">원문에서 그대로 옮긴 부분</p>
    <blockquote lang="ko">
{paras}
    </blockquote>
    {src_html}
    <div class="ask">
      <h3>진료실에서 이렇게 물어보세요</h3>
      <ul>{asks}</ul>
      <p class="mine">이 질문들은 저희가 만들었습니다. 원문이 아닙니다.</p>
    </div>
  </div>
</details>''')

if CTX_FAIL:
    print("\n".join(CTX_FAIL)); sys.exit("제목 없이 인용된 줄이 있어 중단")

tabs = '<button type="button" class="tab" aria-pressed="true" data-topic="all">전체</button>' + "".join(
    f'<button type="button" class="tab" aria-pressed="false" data-topic="{k}">{e(v)}</button>' for k, v in TOPICS)

tpl = (ROOT / "template.html").read_text(encoding="utf-8")
out = tpl.replace("{{TABS}}", tabs).replace("{{CARDS}}", "\n".join(blocks)).replace("{{CHECKED}}", CHECKED)
out = out.replace("{{COUNT}}", str(len(CARDS)))
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/index.html").write_text(out, encoding="utf-8")

# 검증: 완성된 HTML에서 인용문을 다시 꺼내 원문과 문자열 대조
built = (ROOT / "docs/index.html").read_text(encoding="utf-8")
got = [html.unescape(re.sub(r"<[^>]+>", "", m)) for bq in re.findall(r"<blockquote[^>]*>(.*?)</blockquote>", built, re.S)
       for m in re.findall(r"<p>(.*?)</p>", bq, re.S)]
full = {k: " ".join(v) for k, v in src_lines.items()}
bad = [g for g in got if not any(norm(g) in f for f in full.values())]
print(f"카드 {len(CARDS)}개, 인용 단락 {len(got)}개, 원문 불일치 {len(bad)}개")
for b in bad: print("  불일치:", b[:60])
json.dump({"cards": len(CARDS), "quotes": len(got), "mismatch": len(bad)},
          open(ROOT / "verify.json", "w"), ensure_ascii=False)
sys.exit(1 if bad else 0)
