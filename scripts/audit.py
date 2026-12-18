#!/usr/bin/env python3
"""Mechanical style audit for manuscripts (manuscript-humanize skill) (English and Chinese, Markdown or plain text).

Usage:
  audit.py FILE [--start REGEX] [--end REGEX] [--ban readout,foo] [--json] [--max-list N]
  audit.py --compare OLD NEW [same options]      # before/after table for the Breathing & Pruning Log

Checks (rule numbers refer to SKILL.md):
  R1 opening sentence too long / has parentheses, CI or statistics      R1 closing sentence carries statistics (advisory)
  R1 semicolon chains   R1 more than 2 parenthetical sets   R1 more than 1 CI in a sentence
  R2 runs of 3+ numbers   R2 sentences packed with 5+ statistics
  R3 missing "that" after reporting verbs   R3 inanimate agency   R3 AI vocabulary   R3 em dashes
  R3 rhetorical questions   R3 "not X but Y" contrasts   R5 over-long sentences (top-heavy)
  R4 defensive phrases      T  banned terms (--ban)
Standard library only."""
import re, sys, json, argparse

END_DEFAULT = r"^#+\s*(References|Reference List|参考文献|Acknowledg|致谢|Declarations|声明|Tables and figures|表与图|Multimedia Appendix|Supplementary materials)"
ABBR = ["et al.", "vs.", "Fig.", "Figs.", "e.g.", "i.e.", "approx.", "No.", "Dr.", "cf.", "Eq.", "ca."]
DEFENSIVE_EN = [r"does not imply", r"do(es)? not (necessarily )?mean that", r"make no claim", r"we (do|did) not (claim|infer|try|attempt|draw)", r"should not be (quoted|read|taken|interpreted|extrapolated|over)",
                r"not a single-factor", r"cannot be interpreted", r"must not be (read|interpreted|quoted)", r"limited sample size", r"small sample size", r"interpret(ed)? with caution",
                r"should be treated as", r"no inference", r"is not an? (independent|confirmatory)", r"for what it is worth", r"it should be noted that"]
DEFENSIVE_ZH = [r"不应(被)?(单独)?(引用|解读|外推|理解为)", r"并不意味着", r"不意味着", r"不作.{0,6}(推断|结论|主张)", r"不宜(过度)?(解读|外推)", r"需谨慎(解读|对待)", r"仅供参考", r"样本量(有限|较小)", r"尚不能(据此)?(认为|推断)", r"无意(声称|主张)"]
AI_EN = ["delve", "tapestry", "nuanced", "multifaceted", "pivotal", "underscor", "landscape", "paradigm", "seamless", "cutting-edge", "game-chang", "a testament", "paramount", "showcase",
         "it is worth noting", "it's worth noting", "in conclusion", "moreover", "furthermore", "shed light", "sheds light", "pave the way", "plays a crucial", "crucially", "intricate"]
AI_ZH = ["赋能", "值得注意的是", "综上所述", "不仅如此", "毋庸置疑", "不言而喻", "具有重要意义", "起到了关键作用", "扮演着重要角色", "为.{0,10}提供了新的思路", "总而言之", "众所周知", "深入探讨", "全面提升", "助力"]
REPORT_VERBS = r"(showed|shown|confirmed|found|indicated|suggested|demonstrated|revealed|reported|observed|noted|concluded|indicates|shows|confirms|suggests|demonstrates|reveals)"
AGENTS = r"(seeds?|scripts?|tables?|figures?|fig\.|curves?|pools?|codes?|analys[ie]s|models?\s+outputs?)"
AGENT_VERBS = r"(shows?|showed|confirms?|confirmed|suggests?|suggested|demonstrates?|demonstrated|reveals?|revealed|argues?|argued|indicates?|indicated|proves?|proved)"
STRIP_REF = re.compile(r"\[\d[\d,\s–-]*\]|\b(?:Tables?|Figs?\.|Figures?|Sections?|Sections?|Appendix|Multimedia Appendix)\s*S?\d+[\w.]*(?:\s*(?:,|and|–|-)\s*S?\d+[\w.]*)*|\bS\d+\b|\bH[123]\b|\bT[12]\b|\bk\s*=\s*\d+|\bn\s*=\s*[\d,]+|20\d\d|\b[\d,]+\s*(?:labels?|operations?|cases?|patients?|samples?|tokens?|ms|GB|min|h|s)\b|第\s*\d+\s*[章节表图]|表\s*\d+|图\s*\d+")
NUM = re.compile(r"(?<![\w.])[−+-]?\d+(?:\.\d+)\s*%?|(?<![\w.])\d+\s*%|(?<![\w.])\d+(?:\.\d+)?\s*[–-]\s*\d+(?:\.\d+)?")

def clean(t):
    t = re.sub(r"`[^`]*`", "", t); t = t.replace("**", "").replace("*", ""); t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t); return t.strip()

def split_sentences(p, zh):
    if zh:
        parts = re.split(r"(?<=[。！？])", p); return [x.strip() for x in parts if x.strip()]
    q = p
    for i, a in enumerate(ABBR): q = q.replace(a, a.replace(".", "․"))
    parts = re.split(r"(?<=[.?!])\s+(?=[A-Z0-9(\[“\"])", q)
    return [x.replace("․", ".").strip() for x in parts if x.strip()]

def read_paragraphs(path, start, end):
    lines = open(path, encoding="utf-8").read().split("\n"); paras = []; buf = []; first = 0; on = start is None; fence = False
    end_re = re.compile(end or END_DEFAULT, re.I); start_re = re.compile(start, re.I) if start else None
    def flush():
        nonlocal buf
        if buf: paras.append((first, " ".join(buf))); buf = []
    for i, l in enumerate(lines, 1):
        if l.strip().startswith("```"): fence = not fence; flush(); continue
        if fence: continue
        if re.match(r"^#+\s", l):
            flush()
            if start_re and start_re.search(l): on = True
            if on and end_re.search(l): break
            continue
        if not on: continue
        if re.match(r"^\s*$", l) or l.startswith("---"): flush(); continue
        if l.startswith("|") or l.startswith(">") or re.match(r"^\*\*(Keywords|关键词|Authors|作者|Affiliations|Corresponding)", l): flush(); continue
        if not buf: first = i
        buf.append(l.strip())
    flush(); return paras

def stats_in(s): return NUM.findall(STRIP_REF.sub(" ", s))

def audit(path, start=None, end=None, ban=(), open_max=19):
    F = {k: [] for k in ["R1 opening", "R1 closing (advisory)", "R1 semicolon", "R1 parentheses>2", "R1 CI>1", "R2 number run", "R2 dense (5+ stats)", "R3 missing that", "R3 agency", "R3 AI vocabulary", "R3 em dash", "R3 rhetorical question", "R3 not-X-but-Y", "R5 long sentence (>40 words)", "R4 defensive", "T banned term"]}
    paras = read_paragraphs(path, start, end); n_sent = 0; words = 0
    for ln, p in paras:
        zh = len(re.findall(r"[一-鿿]", p)) / max(1, len(p)) > 0.3
        sents = split_sentences(clean(p), zh); n_sent += len(sents); words += len(re.findall(r"[一-鿿]", p)) if zh else len(p.split())
        if not sents: continue
        f = re.sub(r"^(?:\*|_)?[A-Z][^.]{0,60}\.\s*(?=[A-Z])", "", sents[0]) if re.match(r"^\*[^*]+\*", p) else sents[0]
        size = len(re.findall(r"[一-鿿]", f)) if zh else len(f.split()); lim = 35 if zh else open_max
        if size > lim or re.search(r"[(（]", f) or re.search(r"CI|置信区间", f) or stats_in(f): F["R1 opening"].append((ln, f"{size} {'chars' if zh else 'words'}: {f[:110]}"))
        if stats_in(sents[-1]): F["R1 closing (advisory)"].append((ln, sents[-1][:110]))
        for s in sents:
            if re.search(r"[;；]", s): F["R1 semicolon"].append((ln, s[:110]))
            if len(re.findall(r"[(（]", s)) > 2: F["R1 parentheses>2"].append((ln, s[:110]))
            if len(re.findall(r"\bCI\b|置信区间", s)) > 1: F["R1 CI>1"].append((ln, s[:110]))
            ns = stats_in(s)
            if len(ns) >= 5: F["R2 dense (5+ stats)"].append((ln, f"{len(ns)} stats: {s[:100]}"))
            for m in re.finditer(r"(?:[−+-]?\d[\d,]*\.?\d*%?\s*(?:,\s*|、|和|及|and\s+|，)){2,}[−+-]?\d[\d,]*\.?\d*%?", STRIP_REF.sub(" ", s)):
                toks = [t for t in re.findall(r"[−+-]?\d[\d,]*\.?\d*%?", m.group(0)) if "." in t or "%" in t]
                if len(toks) >= 3: F["R2 number run"].append((ln, m.group(0)[:80]))
            if not zh:
                for m in re.finditer(r"\b" + REPORT_VERBS + r"\s+(?!that\b)(the|a|an|no|both|all|each|most)\s+[a-z]+\s+(was|were|is|are|had|has|did|do|can|could|would|will)\b", s): F["R3 missing that"].append((ln, s[:110]))
                if re.search(r"\b(the )?" + AGENTS + r"\s+" + AGENT_VERBS + r"\b", s, re.I): F["R3 agency"].append((ln, s[:110]))
                for w in AI_EN:
                    if re.search(w, s, re.I): F["R3 AI vocabulary"].append((ln, f"{w}: {s[:90]}"))
                for d in DEFENSIVE_EN:
                    if re.search(d, s, re.I): F["R4 defensive"].append((ln, s[:110])); break
            else:
                for w in AI_ZH:
                    if re.search(w, s): F["R3 AI vocabulary"].append((ln, f"{w}: {s[:60]}"))
                for d in DEFENSIVE_ZH:
                    if re.search(d, s): F["R4 defensive"].append((ln, s[:60])); break
            if (not zh and s.rstrip().endswith("?")) or (zh and re.search(r"[？]$", s.strip())): F["R3 rhetorical question"].append((ln, s[:100]))
            if not zh:
                if re.search(r"\bnot (only|just|merely)\b[^.]{0,70}\bbut\b|\bnot an? [^,.]{1,40}, but\b|\bit is not [^,.]{1,40}, (it|but)\b|\bis not [^,.]{1,40}\. It is\b", s, re.I): F["R3 not-X-but-Y"].append((ln, s[:100]))
                if len(s.split()) > 40: F["R5 long sentence (>40 words)"].append((ln, f"{len(s.split())} words: {s[:80]}"))
            else:
                if re.search(r"不是[^。]{1,30}而是|不仅[^。]{1,40}(更|而且)", s): F["R3 not-X-but-Y"].append((ln, s[:60]))
                if len(re.findall(r"[一-鿿]", s)) > 70: F["R5 long sentence (>40 words)"].append((ln, s[:60]))
            if "—" in s or "——" in s and not zh: F["R3 em dash"].append((ln, s[:90]))
            for b in ban:
                if b and re.search(re.escape(b), s, re.I): F["T banned term"].append((ln, f"{b}: {s[:90]}"))
    return F, dict(paragraphs=len(paras), sentences=n_sent, size=words)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="+"); ap.add_argument("--start"); ap.add_argument("--end"); ap.add_argument("--ban", default="")
    ap.add_argument("--compare", action="store_true"); ap.add_argument("--json", action="store_true"); ap.add_argument("--max-list", type=int, default=12); ap.add_argument("--open-max", type=int, default=19)
    a = ap.parse_args(); ban = [x.strip() for x in a.ban.split(",") if x.strip()]
    res = [audit(f, a.start, a.end, ban, a.open_max) for f in a.files]
    if a.compare:
        if len(a.files) != 2: sys.exit("--compare needs exactly two files: OLD NEW")
        print(f"{'check':26s}{'old':>8s}{'new':>8s}"); print(f"{'paragraphs':26s}{res[0][1]['paragraphs']:>8d}{res[1][1]['paragraphs']:>8d}")
        for k in res[0][0]: print(f"{k:26s}{len(res[0][0][k]):>8d}{len(res[1][0][k]):>8d}")
        return
    F, meta = res[0]
    if a.json: print(json.dumps({"meta": meta, "findings": {k: [{"line": l, "text": t} for l, t in v] for k, v in F.items()}}, ensure_ascii=False, indent=1)); return
    print(f"{a.files[0]}: {meta['paragraphs']} paragraphs, {meta['sentences']} sentences\n")
    for k, v in F.items():
        print(f"{k:26s}{len(v):>5d}")
    print()
    for k, v in F.items():
        if v:
            print(f"== {k} ({len(v)})")
            for l, t in v[:a.max_list]: print(f"  L{l}: {t}")
            if len(v) > a.max_list: print(f"  ... {len(v) - a.max_list} more")
if __name__ == "__main__": main()
