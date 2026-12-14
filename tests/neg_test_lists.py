#!/usr/bin/env python3
"""Negative tests for the US facility lists and the research lists (Codex round 4, 2026-12-14).
Every broken input must stop the build. Runs on temporary copies; the project is not touched.
Usage: python3 tests/neg_test_lists.py"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
bad = 0


def run(tmp, script):
    r = subprocess.run([sys.executable, "-B", script], cwd=tmp, capture_output=True, text=True)
    return r.returncode, [l.strip() for l in r.stdout.splitlines() if "FAIL" in l] + r.stderr.strip().splitlines()[-1:]


def expect_block(name, tmp, script):
    global bad
    code, msg = run(tmp, script)
    ok = code != 0
    bad += not ok
    print(f"[{'blocked' if ok else 'PASSED THROUGH!'}] {name} — {(msg or [''])[0][:100]}")


with tempfile.TemporaryDirectory() as d:
    base = Path(d) / "base"
    (base / "sources/en").mkdir(parents=True)
    for f in ("build_facilities_en.py", "build_en.py", "build_research.py", "template.html", "template_fac_en.html",
              "template_q.html", "template_q_en.html"):
        shutil.copy(ROOT / f, base / f)
    shutil.copytree(ROOT / "sources/en/cms", base / "sources/en/cms")
    shutil.copytree(ROOT / "sources/research", base / "sources/research")
    for script in ("build_facilities_en.py", "build_research.py"):
        code, msg = run(base, script)
        print(f"[base] {script}: exit {code}")
        if code:
            print(msg); sys.exit(2)

    cms = sorted((base / "sources/en/cms").iterdir())[-1]
    fac_cases = [
        ("facility phone link 119", "CA.json", lambda f: f.update(phone_e164="119")),
        ("facility phone link None", "CA.json", lambda f: f.update(phone_e164=None)),
        ("shown number differs from link", "CA.json", lambda f: f.update(phone="(626) 457-9003")),
        ("Medicare link to another site", "CA.json", lambda f: f.update(care_compare_url="https://example.com/")),
        ("rating field added", "CA.json", lambda f: f.update(star_rating="5")),
    ]
    for i, (name, fname, mut) in enumerate(fac_cases):
        t = Path(d) / f"f{i}"
        shutil.copytree(base, t, ignore=shutil.ignore_patterns("docs", "__pycache__"))
        p = t / "sources/en/cms" / cms.name / fname
        data = json.loads(p.read_text(encoding="utf-8"))
        mut(data["facilities"][0])
        p.write_text(json.dumps(data), encoding="utf-8")
        expect_block(name, t, "build_facilities_en.py")
    for i, (name, key, val) in enumerate([("CMS date with markup", "modified", "<b>2026</b>"),
                                          ("CMS source address changed", "landing_page", "https://example.com/")]):
        t = Path(d) / f"s{i}"
        shutil.copytree(base, t, ignore=shutil.ignore_patterns("docs", "__pycache__"))
        p = t / "sources/en/cms" / cms.name / "_index.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        data["source"][key] = val
        p.write_text(json.dumps(data), encoding="utf-8")
        expect_block(name, t, "build_facilities_en.py")

    rs = sorted((base / "sources/research").glob("pubmed_*.json"))[-1]
    first = lambda data: next(iter(data["records"].values()))
    res_cases = [
        ("only a plain Journal Article type", lambda data: first(data).update(types=["Journal Article"])),
        ("DOI link not from the record's DOI", lambda data: first(data).update(doi_url="https://doi.org/10.9999/other")),
        ("abstract stored", lambda data: first(data).update(abstract="x")),
        ("retracted paper", lambda data: first(data)["types"].append("Retracted Publication")),
        ("peritoneal catheter back under vascular access",
         lambda data: data["topics"]["vascular_access"]["pmids"].append("42888640")),
    ]
    for i, (name, mut) in enumerate(res_cases):
        t = Path(d) / f"r{i}"
        shutil.copytree(base, t, ignore=shutil.ignore_patterns("docs", "__pycache__"))
        p = t / "sources/research" / rs.name
        data = json.loads(p.read_text(encoding="utf-8"))
        mut(data)
        p.write_text(json.dumps(data), encoding="utf-8")
        code, msg = run(t, "build_research.py")
        if name.startswith("peritoneal"):
            # the topic filter removes it again; the page must not list it under vascular access
            html = (t / "docs/en/research/index.html").read_text(encoding="utf-8") if not code else ""
            sec = html.split('id="vascular_access"')[1].split("<h2")[0] if html else ""
            ok = "42888640" not in sec
            bad += not ok
            print(f"[{'filtered' if ok else 'STILL LISTED!'}] {name}")
        else:
            ok = code != 0
            bad += not ok
            print(f"[{'blocked' if ok else 'PASSED THROUGH!'}] {name} — {(msg or [''])[0][:100]}")
n = 7 + 5
print(f"\n{n - bad} of {n} handled")
sys.exit(1 if bad else 0)
