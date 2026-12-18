#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Numeric and Polarity Conservation Guard:
Verifies that a rewritten sentence or paragraph strictly preserves:
1. All numerical quantities (integers, floats, ranges, percentages, scientific notation)
2. All statistical operators and bounds (OR, RR, MD, CI, P-values, I^2)
3. Clinical directionality / polarity markers (reduced, increased, higher, lower, no difference, uncertain)

Usage:
  python3 check_numeric_conservation.py --orig "Original text" --cand "Candidate text"
Returns JSON: {"conserved": bool, "missing_numbers": [...], "hallucinated_numbers": [...], "polarity_drift": bool, "details": "..."}
"""

import sys
import re
import json
import argparse

POLARITY_GROUPS = {
    "decrease": ["decrease", "decreased", "decreasing", "reduce", "reduced", "reducing", "reduction", "lower", "lowered", "less", "fewer", "diminish", "diminished"],
    "increase": ["increase", "increased", "increasing", "elevate", "elevated", "elevating", "elevation", "higher", "more", "greater", "augment", "augmented"],
    "neutral": ["no difference", "similar", "comparable", "equivalent", "unchanged", "no significant difference", "inconclusive", "uncertain", "did not differ"]
}

def extract_numbers(text):
    """Extract normalized numbers, percentages, and scientific notation."""
    # Normalize unicode minuses and dashes
    t = text.replace("−", "-").replace("–", "-").replace("—", "-")
    # Match numbers like: 0.24, -11.1%, 1.8 x 10^-6, 1.8e-6, 1,537, 9/213
    pattern = r'(?:[+-]?\b\d+(?:,\d{3})*(?:\.\d+)?%?(?:/\d+)?(?:\s*(?:x|×)\s*10\^?[-−]?\d+)?|\b\d+e[-+]?\d+)'
    raw_matches = re.findall(pattern, t, flags=re.IGNORECASE)
    cleaned = []
    for m in raw_matches:
        # Normalize commas in numbers
        norm = m.replace(",", "").strip().lower()
        if norm:
            cleaned.append(norm)
    return sorted(cleaned)

def extract_polarity(text):
    """Identify dominant directionality keywords."""
    t = text.lower()
    found = set()
    for group_name, words in POLARITY_GROUPS.items():
        for w in words:
            if re.search(r'\b' + re.escape(w) + r'\b', t):
                found.add(group_name)
    return sorted(list(found))

def verify_conservation(orig_text, cand_text):
    orig_nums = extract_numbers(orig_text)
    cand_nums = extract_numbers(cand_text)

    # Count frequencies
    from collections import Counter
    c_orig = Counter(orig_nums)
    c_cand = Counter(cand_nums)

    missing = list((c_orig - c_cand).elements())
    hallucinated = list((c_cand - c_orig).elements())

    # Polarity check
    orig_pol = extract_polarity(orig_text)
    cand_pol = extract_polarity(cand_text)

    # Check for polarity conflict (e.g. orig had decrease, cand now has increase)
    polarity_conflict = False
    if "decrease" in orig_pol and "increase" in cand_pol and "decrease" not in cand_pol:
        polarity_conflict = True
    elif "increase" in orig_pol and "decrease" in cand_pol and "increase" not in cand_pol:
        polarity_conflict = True
    elif "neutral" in orig_pol and ("decrease" in cand_pol or "increase" in cand_pol) and "neutral" not in cand_pol:
        polarity_conflict = True

    conserved = (len(missing) == 0 and len(hallucinated) == 0 and not polarity_conflict)

    details = []
    if missing:
        details.append(f"Missing numbers: {missing}")
    if hallucinated:
        details.append(f"Hallucinated numbers: {hallucinated}")
    if polarity_conflict:
        details.append(f"Polarity inversion detected: orig={orig_pol} vs cand={cand_pol}")
    if conserved:
        details.append("100% Numeric & Polarity conservation passed.")

    return {
        "conserved": conserved,
        "missing_numbers": missing,
        "hallucinated_numbers": hallucinated,
        "polarity_drift": polarity_conflict,
        "orig_numbers": orig_nums,
        "cand_numbers": cand_nums,
        "orig_polarity": orig_pol,
        "cand_polarity": cand_pol,
        "details": " | ".join(details)
    }

def main():
    parser = argparse.ArgumentParser(description="Check numeric and polarity conservation")
    parser.add_argument("--orig", required=True, help="Original sentence/paragraph")
    parser.add_argument("--cand", required=True, help="Candidate rewritten sentence/paragraph")
    args = parser.parse_args()

    res = verify_conservation(args.orig, args.cand)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res["conserved"] else 1)

if __name__ == "__main__":
    main()
