#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Numeric, Statistical-Operator, Unit-Binding, and Polarity Conservation Guard:
Verifies that a rewritten sentence or paragraph strictly preserves:
1. All numerical quantities (integers, floats, ranges, fractions, percentages, scientific notation)
2. Exact statistical comparison operators (P < 0.001 != P > 0.001)
3. Physical unit bindings (5 mg != 5 g, 5 percentage points != 5%)
4. Explicit negation counts (No deaths != Deaths)
5. Clinical directionality / polarity ordering (Mortality decreased != Mortality increased)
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
    "P_LT": re.compile(r"\bP\s*(?:<|≤|<=)"),
    "P_GT": re.compile(r"\bP\s*(?:>|≥|>=)"),
    "P_EQ": re.compile(r"\bP\s*="),
    "P_VAL": re.compile(r"\bP\s*-\s*values?\b", re.I),
}

P_COMPARISON = re.compile(r"\bP\s*(<=|>=|≤|≥|<|>|=|≠)", re.I)

UNIT_VALUE = re.compile(
    r"(?<![\w.])([+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?)"
    r"\s*(percentage\s+points?|percent|%|mg/dL|mmHg|mL/kg|mg/kg|"
    r"μg|µg|mcg|mg|g|kg|mL|L|mmol/L|bpm|days?|hours?|minutes?)"
    r"(?![\w/])",
    re.I
)

NEGATION = re.compile(r"\b(?:no|not|never|neither|nor|without|failed\s+to|zero|none)\b", re.I)


def _normalize_text(text: str) -> str:
    t = text.replace("−", "-").replace("–", "-").replace("—", " - ")
    t = re.sub(
        r"10([⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)",
        lambda m: "10^" + m.group(1).translate(SUP_MAP),
        t,
    )
    t = re.sub(
        r"(-?\d+(?:\.\d+)?)\s*(?:×|x|\*)\s*10\^?\s*([+-]?\d+)",
        lambda m: f"{m.group(1)}e{m.group(2)}",
        t,
        flags=re.I,
    )
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)
    return t


def _canon_decimal(num_str: str) -> str:
    s = num_str.strip().lower()
    suffix = ""
    if s.endswith("%"):
        suffix = "%"
        s = s[:-1]
    if "/" in s:
        a, b = s.split("/", 1)
        return f"{_canon_decimal(a)}/{_canon_decimal(b)}"
    try:
        if s.startswith("."):
            s = "0" + s
        elif s.startswith("-."):
            s = "-0" + s[1:]
        elif s.startswith("+."):
            s = "0" + s[1:]
            
        d = Decimal(s)
        if "e" in s:
            return format(d.normalize(), "g").lower() + suffix
        if s.startswith("+"):
            s = s[1:]
        return s + suffix
    except InvalidOperation:
        return s + suffix


def extract_numbers(text: str) -> list[str]:
    t = _normalize_text(text)
    t = re.sub(
        r"(?<![eE])(\d+(?:\.\d+)?%?)\s*-\s*(?=\d)",
        r"\1 ",
        t,
    )
    num_pat = re.compile(
        r"(?<![A-Za-z0-9_.])"
        r"("
        r"[-+]?(?:\d+(?:\.\d+)?|\.\d+)e[+-]?\d+|"
        r"\d+/\d+|"
        r"[-+]?(?:\d+(?:\.\d+)?|\.\d+)%?"
        r")",
        re.I,
    )
    out = []
    for m in num_pat.finditer(t):
        tok = m.group(1)
        start = m.start(1)
        if tok.startswith("-") and start > 0 and t[start - 1].isalnum():
            tok = tok[1:]
        out.append(_canon_decimal(tok))
    return sorted(out)


def extract_stats(text: str) -> Counter:
    c = Counter()
    for label, pat in STAT_PATTERNS.items():
        n = len(pat.findall(text))
        if n > 0:
            c[label] = n
    return c


def extract_protected_signatures(text: str):
    t = _normalize_text(text)
    operators = Counter(
        {"<=": "≤", ">=": "≥"}.get(m, m) for m in P_COMPARISON.findall(t)
    )
    unit_map = {
        "percent": "%",
        "percentage point": "percentage points",
        "µg": "μg",
        "mcg": "μg"
    }
    quantities = Counter(
        (_canon_decimal(val), unit_map.get(u.lower(), u.lower()))
        for val, u in UNIT_VALUE.findall(t)
    )
    negations = len(NEGATION.findall(t))
    return operators, quantities, negations


def extract_polarity_stream(text: str) -> list[str]:
    t = text.lower()
    stream = []
    tokens = re.findall(r"\b[a-z-]+\b", t)
    for i, tok in enumerate(tokens):
        if re.match(DECREASE_TERMS, tok):
            prev = tokens[i-1] if i > 0 else ""
            if prev in ["no", "not", "without"]:
                stream.append("neg_decrease")
            else:
                stream.append("decrease")
        elif re.match(INCREASE_TERMS, tok):
            prev = tokens[i-1] if i > 0 else ""
            if prev in ["no", "not", "without"]:
                stream.append("neg_increase")
            else:
                stream.append("increase")
        elif re.match(NEUTRAL_TERMS, tok):
            stream.append("neutral")
    return stream


def extract_entity_number_bindings(text: str) -> Counter:
    """Capture contextual bindings between named groups/arms/endpoints and numeric values."""
    t = _normalize_text(text)
    pat = re.compile(
        r"\b((?:group|arm|cohort|trial|center|study|sample)\s+[A-Za-z0-9]+)\s*"
        r"(?:had|was|were|:|=|\(n=|\s+of)?\s*(\d+(?:\.\d+)?)",
        re.I
    )
    matches = pat.findall(t)
    return Counter((e.strip().lower(), _canon_decimal(n)) for e, n in matches)


def verify_conservation(orig_text: str, cand_text: str) -> dict:
    orig_nums = extract_numbers(orig_text)
    cand_nums = extract_numbers(cand_text)
    c_orig = Counter(orig_nums)
    c_cand = Counter(cand_nums)
    missing = sorted((c_orig - c_cand).elements())
    hallucinated = sorted((c_cand - c_orig).elements())

    s_orig = extract_stats(orig_text)
    s_cand = extract_stats(cand_text)
    missing_stats = sorted(k for k in s_orig if s_cand.get(k, 0) == 0)
    hallucinated_stats = sorted(k for k in s_cand if s_orig.get(k, 0) == 0)

    orig_ops, orig_units, orig_negs = extract_protected_signatures(orig_text)
    cand_ops, cand_units, cand_negs = extract_protected_signatures(cand_text)
    
    op_mismatch = (orig_ops != cand_ops)
    unit_mismatch = (orig_units != cand_units)
    neg_mismatch = (orig_negs != cand_negs)

    orig_bindings = extract_entity_number_bindings(orig_text)
    cand_bindings = extract_entity_number_bindings(cand_text)
    binding_mismatch = (orig_bindings != cand_bindings)

    orig_stream = extract_polarity_stream(orig_text)
    cand_stream = extract_polarity_stream(cand_text)
    polarity_conflict = (orig_stream != cand_stream)

    conserved = (
        len(missing) == 0
        and len(hallucinated) == 0
        and len(missing_stats) == 0
        and len(hallucinated_stats) == 0
        and not op_mismatch
        and not unit_mismatch
        and not neg_mismatch
        and not binding_mismatch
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
    if op_mismatch:
        details.append(f"P-value / inequality operator mismatch: orig={dict(orig_ops)} vs cand={dict(cand_ops)}")
    if unit_mismatch:
        details.append(f"Unit quantity binding mismatch: orig={dict(orig_units)} vs cand={dict(cand_units)}")
    if neg_mismatch:
        details.append(f"Negation count drift: orig={orig_negs} vs cand={cand_negs}")
    if binding_mismatch:
        details.append(f"Group/cohort entity-number binding permutation: orig={dict(orig_bindings)} vs cand={dict(cand_bindings)}")
    if polarity_conflict:
        details.append(f"Clinical directionality / polarity drift: orig={orig_stream} vs cand={cand_stream}")
    if conserved:
        details.append("100% Numeric, Stat-Operator, Unit, and Directional conservation verified.")

    return {
        "conserved": conserved,
        "missing_numbers": missing,
        "hallucinated_numbers": hallucinated,
        "missing_stats": missing_stats,
        "hallucinated_stats": hallucinated_stats,
        "operator_mismatch": op_mismatch,
        "unit_mismatch": unit_mismatch,
        "negation_mismatch": neg_mismatch,
        "polarity_drift": polarity_conflict,
        "details": " | ".join(details),
    }


def main():
    parser = argparse.ArgumentParser(description="Check numeric, stat-operator, unit, and polarity conservation")
    parser.add_argument("--orig", required=True, help="Original sentence/paragraph")
    parser.add_argument("--cand", required=True, help="Candidate rewritten sentence/paragraph")
    args = parser.parse_args()

    res = verify_conservation(args.orig, args.cand)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res["conserved"] else 1)


if __name__ == "__main__":
    main()
