#!/usr/bin/env python3
"""CMS "Dialysis Facility - Listing by Facility" (23ew-n7w9) CSV -> 주(state)별 JSON.

표준 라이브러리만 사용. 평점·품질 지표 컬럼은 화이트리스트 방식으로 전부 제외한다.

사용:
    python3 -I build_state_json.py <DFC_FACILITY.csv> <출력폴더> [--modified 2026-10-22]

출력:
    <출력폴더>/<STATE>.json   (예: AL.json, DC.json, PR.json)
    <출력폴더>/_index.json    (주별 건수 + 출처/날짜)
"""
import csv
import json
import os
import sys

DATASET_ID = "23ew-n7w9"
LANDING = "https://data.cms.gov/provider-data/dataset/23ew-n7w9"
CARE_COMPARE = "https://www.medicare.gov/care-compare/details/dialysis-facility/{ccn}"

# CSV 헤더 -> 출력 키. 여기에 없는 컬럼(별점·사망률·입원율 등 품질 지표)은 절대 나가지 않는다.
WHITELIST = {
    "CMS Certification Number (CCN)": "ccn",
    "Facility Name": "name",
    "Address Line 1": "address1",
    "Address Line 2": "address2",
    "City/Town": "city",
    "State": "state",
    "ZIP Code": "zip",
    "County/Parish": "county",
    "Telephone Number": "phone",
    "Profit or Non-Profit": "ownership_type",
    "Chain Organization": "chain",
    "# of Dialysis Stations": "stations",
    "Offers in-center hemodialysis": "in_center_hd",
    "Offers peritoneal dialysis": "pd",
    "Offers home hemodialysis training": "home_hd_training",
    "Late Shift": "shift_after_5pm",
    "Certification Date": "certification_date",
}
BOOL_KEYS = {"in_center_hd", "pd", "home_hd_training", "shift_after_5pm"}


def yes_no(v, col):
    v = v.strip().lower()
    if v == "yes":
        return True
    if v == "no":
        return False
    if v == "":
        return None
    raise ValueError(f"예상 밖 값 {v!r} in {col}")


def mdy_to_iso(v):
    # CMS 원본은 0 채움 없는 m/d/yyyy (예: 9/1/1976)
    v = v.strip()
    if not v:
        return None
    m, d, y = v.split("/")
    return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"


def convert(row):
    out = {}
    for col, key in WHITELIST.items():
        v = (row.get(col) or "").strip()
        if key in BOOL_KEYS:
            out[key] = yes_no(v, col)
        elif key == "stations":
            out[key] = int(v) if v.isdigit() else None
        elif key == "certification_date":
            out[key] = mdy_to_iso(v)
        else:
            out[key] = v or None  # CCN·ZIP은 문자열 유지(앞자리 0 보존)
    # 재택 전용 시설은 스테이션 0 → 화면에서 숨기도록 None 처리
    if not out["in_center_hd"] or out["stations"] == 0:
        out["stations"] = None
    digits = "".join(ch for ch in (out["phone"] or "") if ch.isdigit())
    out["phone_e164"] = "+1" + digits if len(digits) == 10 else None
    out["care_compare_url"] = CARE_COMPARE.format(ccn=out["ccn"])
    return out


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    src, outdir = argv[1], argv[2]
    modified = None
    if "--modified" in argv:
        modified = argv[argv.index("--modified") + 1]

    with open(src, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in WHITELIST if c not in (reader.fieldnames or [])]
        if missing:
            # CMS가 릴리스마다 헤더 이름을 바꿀 수 있다 -> 조용히 넘어가지 말고 멈춘다
            raise SystemExit(f"필수 컬럼 없음(헤더 변경 의심): {missing}")
        by_state, seen = {}, set()
        for row in reader:
            rec = convert(row)
            if rec["ccn"] in seen:
                raise SystemExit(f"CCN 중복: {rec['ccn']}")
            seen.add(rec["ccn"])
            by_state.setdefault(rec["state"], []).append(rec)

    # 삭제·덮어쓰기 금지 규칙: 이미 내용이 있는 폴더에는 쓰지 않는다 (날짜별 새 폴더를 쓸 것)
    if os.path.isdir(outdir) and os.listdir(outdir):
        raise SystemExit(f"출력 폴더가 비어 있지 않음: {outdir} (예: out/2026-10-22/ 처럼 새 폴더 지정)")
    os.makedirs(outdir, exist_ok=True)
    source = {
        "publisher": "Centers for Medicare & Medicaid Services (CMS)",
        "dataset": "Dialysis Facility - Listing by Facility",
        "dataset_id": DATASET_ID,
        "landing_page": LANDING,
        "modified": modified,
    }
    index = {"source": source, "states": {}, "total": 0}
    for st, recs in sorted(by_state.items()):
        recs.sort(key=lambda r: ((r["city"] or "").upper(), (r["name"] or "").upper()))
        path = os.path.join(outdir, f"{st}.json")
        with open(path, "x", encoding="utf-8") as f:  # "x" = 기존 파일이 있으면 실패
            json.dump({"source": source, "state": st, "count": len(recs), "facilities": recs},
                      f, ensure_ascii=False, indent=1)
        index["states"][st] = len(recs)
        index["total"] += len(recs)
    with open(os.path.join(outdir, "_index.json"), "x", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    print(f"{index['total']} facilities, {len(by_state)} states/territories -> {outdir}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
