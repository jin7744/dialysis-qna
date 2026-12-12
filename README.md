# 투석 질문집 (시안) — https://tuseok.kr

투석 환자가 자주 묻는 질문에 공공기관 원문을 한 덩어리씩, 글자를 바꾸지 않고 붙인 무료 안내 사이트.

- 원문: 질병관리청 국가건강정보포털 (공공누리 제4유형: 출처표시, 상업적 이용금지, 변경금지). 스냅숏은 `sources/`, 받기는 `tools/fetch_source.py`.
- `cards.py` 카드 정의. 원문은 줄 앞부분으로만 지정하고 `faq`(질문+답 전체) 또는 `span`(제목부터 같은 단계 다음 제목 앞까지)만 쓴다.
  직접 쓰는 글: 질문 제목, 대상 표시, 진료실 질문, '저희가 적은 안내'(공식 고시·기관 안내로 확인한 사실만).
  원문이 현행 기준과 다르면 인용하지 않고 `note_only` 안내로 바꾼다. 위험한 원문은 `HOLD` 에 이유와 함께 보관.
- `python3 build.py` → `docs/index.html`, `robots.txt`, `sitemap.xml`, `llms.txt`.
  완결성 규칙·출처 메타·화면 HTML·JSON-LD 를 원문에서 다시 만들어 한 글자까지 대조하고, 하나라도 다르면 쓰지 않는다.
- 승인 잠금: 카드 내용이 `approved.json` 과 다르면 빌드 실패. 사람이 확인한 뒤 `python3 build.py --approve`.
- 회귀 시험: `python3 tests/neg_test.py` (잘못된 입력 23가지가 모두 막혀야 함).
- 응급 안내 시험: `<playwright python> tests/emergency_test.py [주소]` (검색어 30개가 119 / 투석실 연락 / 없음 중 맞는 상자를 띄워야 함).
- `build.py` 의 `INDEX`(검색 노출, 2026-12-12부터 True)와 `DRAFT`(의료진 검토 전 표시)는 따로 움직인다. 의료 판단·개인 수치 해석 없음.

## English (United States) edition — /en/ (2026-12-12)

- `cards_en.py` + `sources/en/niddk_*.txt` (made by `tools/fetch_niddk.py`) → `python3 build_en.py` → `docs/en/` (index, `q/<id>/`, `sitemap.xml`, `llms.txt`).
- Source: NIDDK patient pages. Licence checked 2026-12-12 at https://www.niddk.nih.gov/copyright ("copyright free … acknowledge NIDDK"). The build stops if a source's licence status is not `ok` or its "Last Reviewed" date is not in the snapshot.
- Units: `sec` (heading + everything under it) or `lead` (heading + text before its first sub-heading, used to leave out fill-in worksheets). Tables are refused.
- The Korean KDCA text is NOT translated (KOGL type 4 = no derivatives). The English edition is separate content.
- Emergency number 911. The build stops if `119` or Korean text appears anywhere in the English output.
- Approval lock: `approved_en.json` (`--approve` after a human reads the change).
- Tests: `python3 tests/neg_test_en.py` (17 broken inputs, each must stop the build for the stated reason), `<playwright python> tests/emergency_test_en.py` (30 emergency-box queries + 7 searches + no 119 on the page).
- `/` and `/en/` link to each other with hreflang; `robots.txt` lists both sitemaps.
