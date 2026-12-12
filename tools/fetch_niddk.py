#!/usr/bin/env python3
"""NIDDK(미국 국립당뇨·소화기·신장질환연구소) 환자용 페이지를 받아 원문 스냅숏으로 저장한다.

사용: python3 tools/fetch_niddk.py <key> <url>
결과: sources/en/niddk_<key>.html (받은 그대로), sources/en/niddk_<key>.txt (본문 블록, 한 줄 = "종류\t글")
종류: H2 H3 H4 RUN(문단 앞 굵은 머리말) P LI(점 목록) OL(번호 목록) FIG(그림 설명) TABLE(표가 있던 자리)
본문 = article.dk-content 안의 div.health-detail-content. 머리말의 '이 페이지에서 다루는 질문' 목록은 첫 H2 앞이라 버린다."""
import html, re, sys, urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOCK = {"h2": "H2", "h3": "H3", "h4": "H4", "p": "P", "li": "LI"}


class Body(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0          # health-detail-content 안의 div 깊이
        self.inside = False
        self.stack = []         # 열린 블록: [kind, [text...]]
        self.out = []
        self.skip = 0           # script/style
        self.fig = None
        self.table = 0
        self.lists = []         # 열린 목록 종류 ul/ol

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if not self.inside:
            if tag == "div" and "health-detail-content" in (a.get("class") or ""):
                self.inside, self.depth = True, 1
            return
        if tag == "div":
            self.depth += 1
        if tag in ("script", "style"):
            self.skip += 1
        if tag == "table":
            self.table += 1
            if self.table == 1:
                self.out.append(("TABLE", "(표)"))
        if self.table:
            return
        if tag in ("ul", "ol"):
            self.lists.append(tag)
        if tag == "figure":
            self.fig = []
        if tag == "img" and self.fig is not None and a.get("alt"):
            pass
        if tag in BLOCK:
            # li 안의 p 는 li 글에 합친다
            if tag == "p" and self.stack and self.stack[-1][0] in ("LI", "OL"):
                return
            if self.stack:   # 안쪽 블록이 열리면 바깥 블록의 지금까지 글을 먼저 내보낸다(순서 유지)
                k0, parts0 = self.stack[-1]
                t0 = re.sub(r"\s+", " ", "".join(parts0)).strip()
                if t0:
                    self.out.append((k0, t0))
                self.stack[-1][1] = []
            kind = "OL" if tag == "li" and self.lists and self.lists[-1] == "ol" else BLOCK[tag]
            self.stack.append([kind, []])
        if tag == "strong" and self.stack:
            self.strong_at = len(self.stack[-1][1])
        if tag == "br" and self.stack:
            # <p><strong>Run-in head</strong><br>text : 굵은 머리말만 있던 자리면 따로 한 줄(RUN)로 낸다
            k0, parts0 = self.stack[-1]
            t0 = re.sub(r"\s+", " ", "".join(parts0)).strip()
            if k0 == "P" and t0 and getattr(self, "strong_at", None) == 0 and getattr(self, "strong_done", False):
                self.out.append(("RUN", t0))
                self.stack[-1][1] = []
            else:
                self.stack[-1][1].append(" ")
            self.strong_at, self.strong_done = None, False

    def handle_endtag(self, tag):
        if not self.inside:
            return
        if tag == "strong":
            self.strong_done = self.strong_at == 0
        if tag == "div":
            self.depth -= 1
            if self.depth == 0:
                self.inside = False
            return
        if tag in ("script", "style"):
            self.skip -= 1
        if tag in ("ul", "ol") and self.lists:
            self.lists.pop()
        if tag == "table":
            self.table -= 1
            return
        if self.table:
            return
        if tag == "figcaption" or (tag == "figure" and self.fig is not None):
            if tag == "figure":
                cap = re.sub(r"\s+", " ", "".join(self.fig)).strip()
                self.out.append(("FIG", cap or "(그림)"))
                self.fig = None
            return
        if tag in BLOCK:
            if tag == "p" and self.stack and self.stack[-1][0] in ("LI", "OL"):
                return
            if self.stack and (self.stack[-1][0] == BLOCK[tag] or (tag == "li" and self.stack[-1][0] == "OL")):
                kind, parts = self.stack.pop()
                t = re.sub(r"\s+", " ", "".join(parts)).strip()
                if t:
                    self.out.append((kind, t))

    def handle_data(self, d):
        if not self.inside or self.skip or self.table:
            return
        if self.fig is not None and not self.stack:
            self.fig.append(d)
            return
        if self.stack:
            # 바깥 li 안에 안쪽 li 가 열리면 안쪽 글은 안쪽 li 로만 간다
            self.stack[-1][1].append(d)


def extract(raw):
    p = Body()
    p.feed(raw)
    lines = p.out
    first = next((i for i, (k, _) in enumerate(lines) if k == "H2"), 0)
    lines = lines[first:]
    stop = next((i for i, (k, t) in enumerate(lines) if k == "H2" and t in ("References", "Clinical Trials")), len(lines))
    return lines[:stop]


def main():
    key, url = sys.argv[1], sys.argv[2]
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (dialysis-qna source snapshot)"})
    raw = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    d = ROOT / "sources/en"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"niddk_{key}.html").write_text(raw, encoding="utf-8")
    lines = extract(raw)
    (d / f"niddk_{key}.txt").write_text("".join(f"{k}\t{t}\n" for k, t in lines), encoding="utf-8")
    lr = re.search(r"Last Reviewed\s+([A-Za-z]+ \d{4})", raw)
    print(key, len(lines), "blocks", "| Last Reviewed:", lr.group(1) if lr else "?")


if __name__ == "__main__":
    main()
