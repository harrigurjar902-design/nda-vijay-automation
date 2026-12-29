#!/usr/bin/env python3
"""
EOS test page numbering/section checker (pakka QA gate).
=========================================================
Rule (29 Dec se):
  - Online TEST page me questions hamesha **1–60** display honge —
    chahe source PDF me wo 61–120 hi kyun na hon (Test-50 = Neutron-44 last 60).
  - Test page ke SECTIONS hamesha **A se shuru** honge (A, B, C, D, E, F...)
    — source PDF ke purane section letters (C–H) test me nahi dikhenge.
  - PDF (next-day) me numbering ORIGINAL rahegi (61–120) aur sections bhi
    original (C–H) — wo is checker ka kaam nahi, PDF job ka hai.

Usage:
  python3 check_eos_numbering.py <test_page.html> [expected_sections=3]
Exit code 0 = pass, 1 = fail (builder aage nahi badhega).
"""
import re, sys, pathlib
from collections import Counter


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 check_eos_numbering.py <test_page.html> [expected_sections]")
        return 2
    html_path = pathlib.Path(sys.argv[1])
    t = html_path.read_text(encoding="utf-8", errors="ignore")

    # English question entries: {id: N, section: S, ...}
    pairs = [(int(a), int(b)) for a, b in re.findall(r"\{\s*id:\s*(\d+),\s*section:\s*(\d+),", t)]
    assert len(pairs) == 60, f"English questions 60 hone chahiye, mile {len(pairs)}"
    ids = [p[0] for p in pairs]
    assert ids == list(range(1, 61)), f"Display numbering 1-60 honi chahiye (61-120 test me nahi dikhega), mila start={ids[:3]} end={ids[-3:]}"

    counts = Counter(s for _, s in pairs)
    sec_nums = sorted(counts.keys())
    assert sec_nums == list(range(1, len(sec_nums) + 1)), f"Section numbers 1 se contiguous hone chahiye, mile {sec_nums}"
    if len(sys.argv) > 2:
        exp = int(sys.argv[2])
        assert len(sec_nums) == exp, f"Sections {exp} expected, mile {len(sec_nums)}"

    # SECTIONS metadata codes A, B, C... sequential hone chahiye
    m = re.search(r"const SECTIONS\s*=\s*\{(.*?)\n\s*\};", t, re.S)
    assert m, "SECTIONS metadata nahi mila HTML me"
    codes = re.findall(r'code:\s*"([A-Z])"', m.group(1))
    expected_codes = [chr(ord("A") + i) for i in range(len(sec_nums))]
    assert codes == expected_codes, f"Section codes {expected_codes} hone chahiye (A se shuru), mile {codes}"

    print("NUMBERING CHECK PASS")
    print(" ids: 1-60 (display renumbered, source PDF number test me nahi dikhega)")
    for s in sec_nums:
        print(f" section {chr(ord('A')+s-1)} (#{s}): {counts[s]} questions")
    print(f" total: 60 | sections: {len(sec_nums)} ({', '.join(expected_codes)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
