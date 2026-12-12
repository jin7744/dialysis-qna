#!/usr/bin/env python3
"""질병관리청 국가건강정보포털 글을 받아 sources/kd_<번호>.html, .txt 로 저장한다.
txt 는 블록 하나가 한 줄. 서버 세션값(jsessionid)은 지운다. 사용: python3 tools/fetch_source.py 6707 6808"""
import html, re, sys, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
URL = "https://health.kdca.go.kr/healthinfo/biz/health/gnrlzHealthInfo/gnrlzHealthInfo/gnrlzHealthInfoView.do?cntnts_sn={}"
for sn in sys.argv[1:]:
    req = urllib.request.Request(URL.format(sn), headers={"User-Agent": "Mozilla/5.0"})
    s = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    s = re.sub(r";jsessionid=[A-Za-z0-9_.!-]+", "", s)
    (ROOT / f"sources/kd_{sn}.html").write_text(s, encoding="utf-8")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S)
    t = re.sub(r"<br\s*/?>", "\n", t)
    t = re.sub(r"</(p|div|li|h[1-6]|dt|dd|tr)>", "\n", t)
    t = html.unescape(re.sub(r"<[A-Za-z/!][^>]*>", "", t))   # 태그만 지운다 ('<15' 같은 수치는 남김)
    lines = [re.sub(r"\s+", " ", l).strip() for l in t.split("\n")]
    out = [l for l in lines if l]
    (ROOT / f"sources/kd_{sn}.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    title = re.search(r"<title>(.*?)</title>", s, re.S)
    print(sn, len(out), "줄", (title.group(1).strip()[:60] if title else ""))
