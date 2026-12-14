#!/usr/bin/env python3
"""PubMed 최근 투석 연구 '메타데이터 목록' 수집기 (표준 라이브러리만 사용).

- 제목·학술지·날짜·논문 유형·PMID·DOI·링크만 저장한다. 초록·요약은 받지도 저장하지도 않는다.
- NCBI E-utilities 정책: API 키 없이 초당 3회 이하 → 호출 사이 0.4초 대기.
  tool=dialysis-qna 만 보내고 email 은 보내지 않는다(개인정보 전송 금지 방침).
- 철회 논문 처리: 검색식에서 제외 + 받아온 pubtype 재확인 + --prev 로 직전 결과를 넘기면
  이미 게시한 PMID 를 다시 조회해 그 사이 철회된 논문을 빼고 removed 목록에 남긴다.

사용:
  python3 fetch_pubmed.py --out recent.json [--days 365] [--max 20] [--prev recent_old.json]
  python3 fetch_pubmed.py --counts            # 주제별 건수만 (pdat/edat 비교)
"""
import argparse
import datetime as dt
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TOOL = "dialysis-qna"          # email 은 의도적으로 보내지 않음
DELAY = 0.4                    # 키 없이 초당 3회 제한 → 여유 있게 0.4초

# 공통 필터 ---------------------------------------------------------------
PUBTYPES = ('("Randomized Controlled Trial"[pt] OR "Systematic Review"[pt] OR '
            '"Meta-Analysis"[pt] OR "Practice Guideline"[pt] OR "Guideline"[pt])')
EXCLUDE = ('NOT ("Retracted Publication"[pt] OR "Retraction of Publication"[pt] OR '
           '"Expression of Concern"[pt] OR "Preprint"[pt] OR "Case Reports"[pt]) '
           'NOT (animals[mh] NOT humans[mh])')   # humans[mh] 는 색인 전 최신 논문을 빠뜨림
COMMON = f'AND {PUBTYPES} AND english[la] {EXCLUDE}'

# 주제별 검색식 -------------------------------------------------------------
# 제목[ti] + MeSH 주요주제[majr] 기준. [tiab](초록 포함)로 하면 "일부 환자는 투석이 필요했다" 식으로
# 초록에만 투석이 언급된 이식·중환자·심장수술 논문이 20건 중 7건 섞였다(2026-12-12 실측).
DIAL = ('(hemodialysis[ti] OR haemodialysis[ti] OR dialysis[ti] OR dialysed[ti] OR dialyzed[ti] OR '
        'hemodiafiltration[ti] OR haemodiafiltration[ti] OR "Renal Dialysis"[majr]) '
        'NOT (non-dialysis[ti] OR nondialysis[ti])')
QUERIES = {
    # 통합(사이트 기본 목록용)
    "all_dialysis": DIAL,
    "hemodialysis": ('(hemodialysis[ti] OR haemodialysis[ti] OR hemodiafiltration[ti] OR '
                     'haemodiafiltration[ti] OR "Renal Dialysis"[majr]) NOT "peritoneal dialysis"[ti]'),
    "peritoneal_dialysis": '("peritoneal dialysis"[ti] OR "Peritoneal Dialysis"[majr])',
    "vascular_access": (f'({DIAL}) AND (fistula[ti] OR fistulas[ti] OR fistulae[ti] OR graft[ti] OR '
                        'grafts[ti] OR "vascular access"[ti] OR "arteriovenous access"[ti] OR catheter[ti] OR '
                        'catheters[ti] OR cannulation[ti] OR "Arteriovenous Shunt, Surgical"[majr] OR '
                        '"Vascular Access Devices"[majr]) NOT peritoneal[ti]'),   # 2026-12-14: PD catheters are not vascular access
    "diet_potassium_phosphorus": (f'({DIAL}) AND (diet[ti] OR diets[ti] OR dietary[ti] OR nutrition[ti] OR '
                                  'nutritional[ti] OR potassium[ti] OR hyperkalemia[ti] OR hyperkalaemia[ti] OR '
                                  'phosphorus[ti] OR phosphate[ti] OR hyperphosphatemia[ti] OR '
                                  'hyperphosphataemia[ti] OR "dietary sodium"[ti] OR "sodium intake"[ti] OR salt[ti] OR '
                                  '"fluid intake"[ti] OR "fluid restriction"[ti] OR protein[ti] OR '
                                  '"Diet"[majr] OR "Nutritional Status"[majr]) NOT pharmacokinetic*[ti]'),   # 2026-12-14: drug names with "sodium", dialysate sodium
    "home_dialysis": ('("Hemodialysis, Home"[mh] OR "home dialysis"[tiab] OR "home hemodialysis"[tiab] OR '
                      '"home haemodialysis"[tiab] OR (("Peritoneal Dialysis"[mh] OR '
                      '"peritoneal dialysis"[ti]) AND home[tiab]))'),
}

BAD_TYPES = {"Retracted Publication", "Retraction of Publication",
             "Expression of Concern", "Preprint", "Case Reports"}

DISCLAIMER = {
    "ko": ("이 목록은 PubMed에 새로 실린 연구의 제목과 서지 정보일 뿐이며 치료 지침이나 의학적 조언이 "
           "아닙니다. 논문 유형은 PubMed 기록에 실린 분류(출판사가 넣거나 색인 과정에서 붙임)이고 연구의 질이나 나에게 맞는지를 "
           "뜻하지 않습니다. 치료·식이 변경은 반드시 담당 의료진과 상의하세요."),
    "en": ("This is a list of recently published research titles from PubMed, not medical advice or "
           "treatment guidance. Article types are taken from PubMed records (supplied by publishers or added "
           "during indexing) and do not indicate quality or whether a study applies to you. Talk to your care team before "
           "changing any treatment or diet."),
    "source": "Courtesy of the U.S. National Library of Medicine (PubMed).",
    "ncbi_disclaimer_url": "https://www.ncbi.nlm.nih.gov/About/disclaimer.html",
}


def _get(endpoint, params):
    params = dict(params, tool=TOOL, retmode="json")
    url = BASE + endpoint + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "dialysis-qna/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)
            time.sleep(DELAY)
            if isinstance(data, dict) and "error" in data:   # 예: API rate limit exceeded
                raise RuntimeError(data["error"])
            return data
        except Exception as e:  # noqa: BLE001
            if attempt == 2:
                raise
            print(f"retry {endpoint}: {e}", file=sys.stderr)
            time.sleep(2 * (attempt + 1))


def esearch(term, days, retmax, datetype="edat"):
    # sort 를 주지 않으면 PubMed 기본(최근 등록순)으로 온다(실측: PMID 역순).
    # sort=pub_date 는 2027년 1월호처럼 미래 날짜가 붙은 인쇄호가 맨 위로 올라와서 쓰지 않는다.
    r = _get("esearch.fcgi", {"db": "pubmed", "term": term, "retmax": retmax,
                              "datetype": datetype, "reldate": days})
    er = r["esearchresult"]
    return int(er["count"]), er.get("idlist", []), er.get("querytranslation", "")


_MARKUP = re.compile(r"</?(?:i|b|u|em|strong|sup|sub|sc)\s*/?>", re.I)


def clean_title(t):
    # 먼저 &lt;i&gt; 같은 엔티티를 풀고, 그다음 서식 태그만 지운다.
    # 아무 태그나 지우는 <[^>]+> 는 "p < 0.05 and x > y" 같은 본문을 망가뜨리므로 쓰지 않는다.
    # 화면에 넣을 때는 별도로 반드시 HTML escape 한다.
    t = _MARKUP.sub("", html.unescape(t or ""))
    return re.sub(r"\s+", " ", t).strip()


def esummary(pmids):
    out = {}
    for i in range(0, len(pmids), 200):
        chunk = pmids[i:i + 200]
        r = _get("esummary.fcgi", {"db": "pubmed", "id": ",".join(chunk)})
        res = r.get("result", {})
        for uid in res.get("uids", []):
            d = res[uid]
            doi = next((a["value"] for a in d.get("articleids", []) if a.get("idtype") == "doi"), None)
            out[uid] = {
                "pmid": uid,
                "title": clean_title(d.get("title")),
                "journal": d.get("fulljournalname") or d.get("source"),
                "journal_abbr": d.get("source"),
                "pub_date": d.get("pubdate"),            # 표시용 원문(예: "2026 Nov")
                "epub_date": d.get("epubdate") or None,
                "sort_date": (d.get("sortpubdate") or "")[:10],   # 정렬용 YYYY/MM/DD
                "types": d.get("pubtype", []),
                "lang": d.get("lang", []),
                "doi": doi,
                "pubmed_url": f"https://pubmed.ncbi.nlm.nih.gov/{uid}/",
                "doi_url": f"https://doi.org/{doi}" if doi else None,
            }
    return out


def is_bad(rec):
    return bool(BAD_TYPES.intersection(rec.get("types", [])))


def counts(days):
    print(f"{'topic':28s} {'pdat':>6s} {'edat':>6s}")
    for k, q in QUERIES.items():
        term = f"({q}) {COMMON}"
        p, _, _ = esearch(term, days, 0, "pdat")
        e, _, _ = esearch(term, days, 0, "edat")
        print(f"{k:28s} {p:6d} {e:6d}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="recent_research.json")
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--max", type=int, default=20, help="주제별 최대 건수")
    ap.add_argument("--datetype", default="edat", choices=["edat", "pdat"],
                    help="edat=PubMed 등록일(갱신용 권장), pdat=출판일")
    ap.add_argument("--prev", help="직전 결과 JSON: 게시 중인 PMID 철회 여부 재확인")
    ap.add_argument("--counts", action="store_true")
    a = ap.parse_args()

    if a.counts:
        counts(a.days)
        return

    topics, all_ids = {}, []
    for k, q in QUERIES.items():
        term = f"({q}) {COMMON}"
        n, ids, qt = esearch(term, a.days, a.max, a.datetype)
        topics[k] = {"query": term, "count_total": n, "pmids": ids}
        all_ids += ids
    uniq = list(dict.fromkeys(all_ids))

    removed = []
    if a.prev:
        try:
            with open(a.prev, encoding="utf-8") as f:
                prev_ids = list(json.load(f).get("records", {}).keys())
        except FileNotFoundError:
            prev_ids = []
        for pmid, rec in esummary(prev_ids).items():   # 그 사이 철회됐는지 다시 확인
            if is_bad(rec):
                removed.append({"pmid": pmid, "types": rec["types"], "title": rec["title"]})

    recs = esummary(uniq)
    bad_now = {p for p, r in recs.items() if is_bad(r)} | {r["pmid"] for r in removed}
    recs = {p: r for p, r in recs.items() if p not in bad_now}
    for t in topics.values():
        t["pmids"] = [p for p in t["pmids"] if p in recs]

    out = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "window_days": a.days, "datetype": a.datetype,
        "notice": DISCLAIMER,
        "topics": topics,
        "records": recs,
        "removed": removed,   # 철회·우려표명 등 BAD_TYPES 에 걸려 내린 것(이유=types)
    }
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"wrote {a.out}: {len(recs)} records, {len(removed)} removed")


if __name__ == "__main__":
    main()
