#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Numeric, Statistical-Operator, and Polarity Conservation Guard:
Verifies that a rewritten sentence or paragraph strictly preserves:
1. All numerical quantities (integers, floats, ranges, fractions, percentages, scientific notation)
   - Range hyphens (e.g., 0.13-0.42, 0.13–0.42, 0.13 to 0.42) are NOT treated as negative signs.
   - Equivalent scientific notation (e.g., 1.8e-06 vs 1.8 × 10⁻⁶) normalizes to the same value.
   - Thousands separators (1,537 vs 1537) normalize cleanly.
2. Key statistical operators (OR, RR, HR, MD, SMD, RD, NNT, NNH, CI, PI, I², τ², P-value).
3. Negation-aware clinical directionality / polarity markers.

Usage:
  python3 check_numeric_conservation.py --orig "Original text" --cand "Candidate text"
Returns JSON with conserved/missing_numbers/hallucinated_numbers/missing_stats/hallucinated_stats/polarity_drift/details.
Exit code: 0 if conserved, 1 otherwise.
"""

import sys
import re
import json
import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation

SUP_MAP = str.maketrans("⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹", "-+0123456789")

DECREASE_TERMS = (
    r"decrease[sd]?|decreasing|reduce[sd]?|reducing|reductions?|lower(?:ed|s|ing)?|"
    r"less\s+(?:frequent(?:ly)?|common(?:ly)?|pain|likely|risk|hypotension|bradycardia|bleeding|mortality|incidence|severe)|"
    r"fewer|diminish(?:ed|es|ing)?|attenuat(?:e|ed|es|ing)|drop(?:ped|s)?|declin(?:e|ed|es|ing)|shorter"
)
INCREASE_TERMS = (
    r"increase[sd]?|increasing|elevat(?:e|ed|es|ing|ion|ions)|higher|"
    r"more\s+(?:frequent(?:ly)?|common(?:ly)?|pain|likely|risk|hypotension|bradycardia|bleeding|mortality|incidence|severe)|"
    r"greater|augment(?:ed|s|ing)?|ris(?:e|es|ing)|rose|longer"
)
NEUTRAL_TERMS = (
    r"no\s+(?:significant\s+|clear\s+|statistically\s+significant\s+)?difference[s]?|"
    r"did\s+not\s+differ|no\s+effect|similar|comparable|equivalent|unchanged|"
    r"inconclusive|uncertain(?:ty)?|not\s+statistically\s+significant|non[- ]significant|"
    r"remained\s+(?:within|unchanged)"
)
NEG_PREFIX = r"(?:\bnot|\bno|\bnever|\bneither|\bnor|\bwithout|\bdid\s+not|\bdoes\s+not|\bdo\s+not|\bcannot|\bwas\s+not|\bwere\s+not|\bfailed\s+to)\s+(?:\w+\s+){0,2}"

STAT_PATTERNS = {
    "OR": re.compile(r"\b(?:OR|ORs|odds\s+ratios?)\b"),
    "RR": re.compile(r"\b(?:RR|RRs|risk\s+ratios?|relative\s+risks?)\b"),
    "HR": re.compile(r"\b(?:HR|HRs|hazard\s+ratios?)\b"),
    "MD": re.compile(r"\b(?:MD|MDs|mean\s+differences?)\b"),
    "SMD": re.compile(r"\b(?:SMD|SMDs|standardized\s+mean\s+differences?)\b"),
    "RD": re.compile(r"\b(?:RD|RDs|risk\s+differences?)\b"),
    "NNT": re.compile(r"\bNNT\b"),
    "NNH": re.compile(r"\bNNH\b"),
    "CI": re.compile(r"\b(?:CI|CIs|confidence\s+intervals?)\b"),
    "PI": re.compile(r"\b(?:PI|PIs|prediction\s+intervals?)\b"),
    "I2": re.compile(r"I[²2]|I\^2"),
    "tau2": re.compile(r"(?:τ|tau)[²2]|\btau\^2\b", re.I),
    "P": re.compile(r"\bP\s*(?:[<>=≤≥]|-?values?\b)"),
}


def _normalize_text(text: str) -> str:
    t = text.replace("−", "-").replace("–", "-").replace("—", " - ")
    # Convert Unicode superscripts in × 10⁻⁶ style to ^-6
    t = re.sub(
        r"10([⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)",
        lambda m: "10^" + m.group(1).translate(SUP_MAP),
        t,
    )
    # Normalize "1.8 × 10^-6" or "1.8 x 10^-6" -> "1.8e-6"
    t = re.sub(
        r"(-?\d+(?:\.\d+)?)\s*(?:×|x|\*)\s*10\^?\s*([+-]?\d+)",
        lambda m: f"{m.group(1)}e{m.group(2)}",
        t,
        flags=re.I,
    )
    # Strip thousands commas inside digits
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)
    return t


def _canon_decimal(num_str: str) -> str:
    """Canonicalize numeric representation without rounding away precision."""
    s = num_str.strip().lower()
    suffix = ""
    if s.endswith("%"):
        suffix = "%"
        s = s[:-1]
    if "/" in s:
        a, b = s.split("/", 1)
        return f"{_canon_decimal(a)}/{_canon_decimal(b)}"
    try:
        d = Decimal(s)
        # Canonicalize scientific notation & trailing zeros when comparing equivalents (e.g. 1.8e-06 == 1.8e-6)
        if "e" in s:
            return format(d.normalize(), "g").lower() + suffix
        # Preserve exact decimal text for ordinary floats (0.24 != 0.2, 4.20 != 4.2? keep exact digits except leading +)
        if s.startswith("+"):
            s = s[1:]
        return s + suffix
    except InvalidOperation:
        return s + suffix


def extract_numbers(text: str) -> list[str]:
    """Extract normalized numbers, percentages, fractions, and scientific notation.
    Range hyphens (0.13-0.42, 8-20, 0.13 to 0.42) are split so upper bounds stay positive."""
    t = _normalize_text(text)
    # Normalize percentage words into % only if unambiguous? Keep exact "percent"/"percentage points" -> %
    t = re.sub(r"(\d+(?:\.\d+)?)\s*(?:percentage\s+points?|percent)\b", r"\1%", t, flags=re.I)
    # Replace range separator hyphens between two numbers with spaces:
    # Careful NOT to break negative upper bound like "-2.21--1.03" or "-3.43 to -4.73" or scientific "1.8e-6".
    # Replace `<num> - <num>` or `<num>-<num>` (not preceded by 'e'/'E') where the second sign isn't preceded by another '-'.
    t = re.sub(
        r"(?<![eE])(\d+(?:\.\d+)?%?)\s*-\s*(?=\d)",
        r"\1 ",
        t,
    )
    # Also separate `number` followed by `to` and `number` naturally (spaces already work).
    # Single-pass extraction handling leading signs cleanly without double-matching:
    num_pat = re.compile(
        r"(?<![A-Za-z0-9_.])"
        r"("
        r"[-+]?\d+(?:\.\d+)?e[+-]?\d+|"
        r"\d+/\d+|"
        r"[-+]?\d+(?:\.\d+)?%?"
        r")",
        re.I,
    )
    out = []
    for m in num_pat.finditer(t):
        tok = m.group(1)
        # Skip standalone numbers that are part of "I2" / "S5" / "S6-7" / "COVID-19" (already excluded by lookbehind [A-Za-z0-9_.])
        # Wait: exclude "-7" inside "S6-7" or "2026" inside IDs? Check char before '-'
        start = m.start(1)
        if tok.startswith("-") and start > 0 and t[start - 1].isalnum():
            tok = tok[1:]
        out.append(_canon_decimal(tok))
    return sorted(out)


def extract_stats(text: str) -> Counter:
    """Count occurrences of key statistical operators/labels."""
    c = Counter()
    # Normalize "ORs" etc. simply by presence/count; group aliases cleanly
    for label, pat in STAT_PATTERNS.items():
        n = len(pat.findall(text))
        if n > 0:
            c[label] = n
    return c


def extract_polarity(text: str) -> list[str]:
    """Identify negation-aware clinical directionality keywords."""
    t = text.lower()
    found = set()
    # First detect negated decrease / negated increase, masking matched spans to avoid double-tagging
    masked = t
    for label, terms in [
        ("neg_decrease", DECREASE_TERMS),
        ("neg_increase", INCREASE_TERMS),
    ]:
        pat = re.compile(NEG_PREFIX + r"(?:" + terms + r")\b")
        if pat.search(masked):
            found.add(label)
            masked = pat.sub(" [MASKED] ", masked)

    if re.search(r"\b(?:" + NEUTRAL_TERMS + r")\b", masked):
        found.add("neutral")
    if re.search(r"\b(?:" + DECREASE_TERMS + r")\b", masked):
        found.add("decrease")
    if re.search(r"\b(?:" + INCREASE_TERMS + r")\b", masked):
        found.add("increase")
    return sorted(found)


def verify_conservation(orig_text: str, cand_text: str) -> dict:
    orig_nums = extract_numbers(orig_text)
    cand_nums = extract_numbers(cand_text)
    c_orig = Counter(orig_nums)
    c_cand = Counter(cand_nums)
    missing = sorted((c_orig - c_cand).elements())
    hallucinated = sorted((c_cand - c_orig).elements())

    # Statistical operator conservation (check presence of distinct operators; swapping OR->RR or dropping CI/P/I2 fails)
    s_orig = extract_stats(orig_text)
    s_cand = extract_stats(cand_text)
    missing_stats = sorted(k for k in s_orig if s_cand.get(k, 0) == 0)
    hallucinated_stats = sorted(k for k in s_cand if s_orig.get(k, 0) == 0)

    # Strict negation-aware polarity check
    orig_pol = extract_polarity(orig_text)
    cand_pol = extract_polarity(cand_text)
    polarity_conflict = False
    op, cp = set(orig_pol), set(cand_pol)

    # Any polarity token added or flipped is flagged (allowing pure restructuring that preserves direction).
    if ("decrease" in op) != ("decrease" in cp) and ("neg_increase" not in cp or "decrease" in cp):
        polarity_conflict = True
    if ("increase" in op) != ("increase" in cp) and ("neg_decrease" not in cp or "increase" in cp):
        polarity_conflict = True
    if ("neutral" in op) and not (("neutral" in cp) or ("neg_decrease" in cp) or ("neg_increase" in cp)):
        polarity_conflict = True
    if ("neg_decrease" in op) and ("decrease" in cp):
        polarity_conflict = True
    if ("neg_increase" in op) and ("increase" in cp):
        polarity_conflict = True

    conserved = (
        len(missing) == 0
        and len(hallucinated) == 0
        and len(missing_stats) == 0
        and len(hallucinated_stats) == 0
        and not polarity_conflict
    )

    details = []
    if missing:
        details.append(f"Missing numbers: {missing}")
    if hallucinated:
        details.append(f"Hallucinated numbers: {hallucinated}")
    if missing_stats:
        details.append(f"Missing stat operators: {missing_stats}")
    if hallucinated_stats:
        details.append(f"Hallucinated stat operators: {hallucinated_stats}")
    if polarity_conflict:
        details.append(f"Polarity drift detected: orig={orig_pol} vs cand={cand_pol}")
    if conserved:
        details.append("100% Numeric, Stat-Operator & Polarity conservation passed.")

    return {
        "conserved": conserved,
        "missing_numbers": missing,
        "hallucinated_numbers": hallucinated,
        "missing_stats": missing_stats,
        "hallucinated_stats": hallucinated_stats,
        "polarity_drift": polarity_conflict,
        "orig_numbers": orig_nums,
        "cand_numbers": cand_nums,
        "orig_stats": sorted(s_orig.keys()),
        "cand_stats": sorted(s_cand.keys()),
        "orig_polarity": orig_pol,
        "cand_polarity": cand_pol,
        "details": " | ".join(details),
    }


def main():
    parser = argparse.ArgumentParser(description="Check numeric, stat-operator, and polarity conservation")
    parser.add_argument("--orig", required=True, help="Original sentence/paragraph")
    parser.add_argument("--cand", required=True, help="Candidate rewritten sentence/paragraph")
    args = parser.parse_args()

    res = verify_conservation(args.orig, args.cand)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res["conserved"] else 1)


if __name__ == "__main__":
    main()
