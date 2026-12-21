#!/usr/bin/env python3
"""Unified DeAI-academic-writing automated audit script (v2 — Hard Heading, Jargon & Dual-Gate Lock).

Checks:
1.  Prose breathing & AI patterns (calls manuscript-humanize audit.py + humanizer_check.py, plus register & anti-defensive guards).
1B. Heading & Clinical Jargon-Inflation Audit (blocks bloated/hyphen-stacked subheadings, engineering jargon like
    'gating/cascade/measurement layer/dual-dimension/non-circular/fold allocation/bottleneck', and snake_case/backtick code leaks).
2.  Terminology Lock (--term-lock JSON), First-Use Abbreviations & OR-collision audit.
3.  Standalone figure-legend blindfold audit (cohorts, sample sizes, ops vs patients, error-bar definitions).
4.  Zero-disconnect supplement cross-reference audit (every Table S* / Fig. S* in supplement cited in main prose).
5.  Strict pure three-line table XML audit on submission DOCX files (0 shading, 0 vertical/interior borders, 0 gray/dashed auxiliary rules).
6.  Submission metadata zero-trace audit across DOCX, PDF, PNG, SVG, EPS.
7.  References 1-to-1 & optional live API verification (--verify-refs).
8.  Rendered PDF native formula integrity audit (zero raw LaTeX leaks or squished summation limits).
9.  Mandatory Dual-Gate Sol (Codex) Receipt Enforcement (--sol-report): refuses 'ALL GATES PASSED' (exits 2) unless an independent
    Sol read-only audit receipt with Gate H heading check and All Pass / Pass with Minor Comments verdict is supplied.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

_AUDIT_CANDIDATES = [
    Path(__file__).resolve().parent / "audit.py",
    Path("./scripts/audit.py"),
    Path("./scripts/audit.py"),
]
AUDIT_PY = next((p for p in _AUDIT_CANDIDATES if p.exists()), _AUDIT_CANDIDATES[0])

_HUM_CANDIDATES = [
    Path(__file__).resolve().parent / "humanizer_check.py",
    Path("./scripts/humanizer_check.py"),
    Path("./scripts/humanizer_check.py"),
]
HUMANIZER_PY = next((p for p in _HUM_CANDIDATES if p.exists()), _HUM_CANDIDATES[0])

STOPWORDS = {
    "a", "an", "and", "as", "at", "by", "for", "from", "in", "into", "of", "on", "or",
    "the", "to", "versus", "vs", "with", "within", "during", "after", "before", "across",
}


def extract_main_prose(txt: str) -> str:
    body = txt.split("## References")[0]
    for marker in ("## Background", "## Introduction"):
        if marker in body:
            body = body.split(marker, 1)[1]
            break
    body = body.split("## List of abbreviations", 1)[0].split("## Declarations", 1)[0]
    return body


def check_prose_and_register(ms_path: Path, cover_path: Path | None) -> tuple[int, list[str]]:
    issues: list[str] = []
    txt = ms_path.read_text(encoding="utf-8")
    prose = extract_main_prose(txt)

    # 1. External audit.py & humanizer_check.py
    if AUDIT_PY.exists():
        if "## List of abbreviations" in txt:
            end_pat = "^## List of abbreviations"
        elif "## Abbreviations" in txt:
            end_pat = "^## Abbreviations"
        else:
            end_pat = "^## Declarations"
        res = subprocess.run(
            ["python3", "-I", str(AUDIT_PY), "--start", "^## Abstract", "--end", end_pat, str(ms_path)],
            capture_output=True, text=True,
        )
        for ln in res.stdout.splitlines():
            m = re.match(r"^(R\d.+?|T banned term)\s+(\d+)$", ln.strip())
            if m and "advisory" not in m.group(1) and int(m.group(2)) > 0:
                issues.append(f"[PROSE audit.py] {m.group(1).strip()} = {m.group(2)}")

    if HUMANIZER_PY.exists():
        res = subprocess.run(["python3", "-I", str(HUMANIZER_PY), str(ms_path)], capture_output=True, text=True)
        m_cand = re.search(r"Candidate words to read in context.*?:\s*(\d+)", res.stdout)
        if m_cand and int(m_cand.group(1)) > 0:
            issues.append(f"[PROSE humanizer_check] Candidate AI words = {m_cand.group(1)}")

    # 2. Colloquialisms & contractions check
    colloq_pat = re.compile(
        r"\b(don't|doesn't|didn't|can't|won't|isn't|aren't|it's|that's|we're|beat|cut|came from|winner|vanished|lifted|pretty|really|huge|a lot|sort of|kind of|tricky|flipped)\b",
        re.I,
    )
    for m in colloq_pat.finditer(prose):
        issues.append(f"[REGISTER colloquialism] '{m.group(0)}' in prose")

    # 2b. No negative framing, over-defensive filler, and self-weakening language (EN + ZH)
    anti_defensive_pats = [
        (r"\bnot\s+(?:merely|just|only)\b[^.?!\n]{1,60}\bbut\s+(?:rather|also)\b", "NEGATIVE-FRAMING"),
        (r"\b(?:it is|this is|these are)\s+not\b[^.?!\n]{1,50}\bbut\s+rather\b", "NEGATIVE-FRAMING"),
        (r"\btwo\s+(?:separate|different|distinct)\s+things\b", "NEGATIVE-FRAMING"),
        (r"不是[^，。；\n]{1,24}而是|是两回事|并不意味着|不意味着", "NEGATIVE-FRAMING-ZH"),
        (r"\b(?:it should be noted|it is worth noting|this does not imply|does not necessarily mean|should be interpreted with caution|cannot simply be assumed)\b", "OVER-DEFENSIVE"),
        (r"需要强调的是|值得注意的是|这并不意味着|不能简单地认为", "OVER-DEFENSIVE-ZH"),
        (r"\b(?:unfortunately|disappointingly|regrettably|only limited|still lags far behind|remains clearly inferior)\b", "SELF-WEAKENING"),
        (r"遗憾的是|效果有限|仍明显落后", "SELF-WEAKENING-ZH"),
    ]
    for pat, tag in anti_defensive_pats:
        for m in re.finditer(pat, prose, re.I):
            issues.append(f"[{tag}] '{m.group(0)}' in prose")

    # 2c. Biomedical Idiom, AI-Cliché & Prose Em-Dash Guard
    for ln in prose.splitlines():
        if re.match(r"^\s*---\s*$", ln):
            continue
        if "—" in ln or "---" in ln:
            issues.append(f"[PROSE EM-DASH] Em-dash in prose: {ln.strip()[:70]}...")

    idiom_pats = [
        (r"\b(?:reveal|reveals|revealed|revealing|establish|establishes|established|establishing)\b", "AI-CLICHE"),
        (r"\bhighlight(?:s|ed)?\s+the\s+need\s+for\b", "AI-CLICHE"),
        (r"\bgrounds\s+the\b", "AI-CLICHE"),
        (r"\btrack(?:s|ed)?\s+(?:with|closely|higher|lower)\b", "AI-CLICHE"),
        (r"\bretracted\s+(?:upper-abdominal\s+)?(?:surgery|surgeries|operations?|procedures?|cases?)\b", "CLINICAL-IDIOM"),
        (r"\bonce\s+the\s+upper\s+(?:reference\s+limit|limit\s+of\s+normal)\b", "CLINICAL-IDIOM"),
        (r"\bpump\s+(?:use|rate)s?\b", "CLINICAL-IDIOM"),
        (r"\b(?:a|postoperative)\s+liver\s+tests?\b|\bliver\s+test\s+abnormalities\b|\bLiver\s+tests\s+were\b", "CLINICAL-IDIOM"),
        (r"\bstayed\s+(?:stable|similar|constant|unchanged)\b", "CLINICAL-IDIOM"),
        (r"\bkept\s+one\s+index\b", "CLINICAL-IDIOM"),
    ]
    for pat, tag in idiom_pats:
        for m in re.finditer(pat, prose, re.I):
            issues.append(f"[{tag}] '{m.group(0)}' in prose")

    # 3. Anti-fragmentation check (<35 words & <=2 sentences orphan paragraphs)
    paras = [p.strip() for p in re.split(r"\n\s*\n", prose) if p.strip() and not p.strip().startswith("#") and p.strip() != "---"]
    for idx, p in enumerate(paras, 1):
        sents = [s for s in re.split(r"(?<=[.!?])\s+", p) if s.strip()]
        words = len(re.findall(r"\S+", p))
        if len(sents) <= 2 and words < 35:
            issues.append(f"[FRAGMENTATION] P{idx} ({len(sents)} sents, {words}w): {p[:70]}...")

    # 4. Cover letter check
    if cover_path and cover_path.exists():
        cl = cover_path.read_text(encoding="utf-8")
        if re.search(r"^\d+\.\s+\*\*", cl, re.M):
            issues.append("[COVER LETTER] Contains AI-style bold-first numbered bullets")
        if HUMANIZER_PY.exists():
            res = subprocess.run(["python3", "-I", str(HUMANIZER_PY), str(cover_path)], capture_output=True, text=True)
            m_cand = re.search(r"Candidate words to read in context.*?:\s*(\d+)", res.stdout)
            if m_cand and int(m_cand.group(1)) > 0:
                issues.append(f"[COVER LETTER humanizer_check] Candidate AI words = {m_cand.group(1)}")

    return len(issues), issues


def check_headings_and_jargon(ms_path: Path, supp_path: Path | None, cover_path: Path | None) -> tuple[int, list[str]]:
    """Hard gate against AI/engineering jargon inflation in headings, captions, and clinical prose."""
    issues: list[str] = []
    txt = ms_path.read_text(encoding="utf-8")
    body_no_refs = txt.split("## References")[0]
    fig_sec = txt.split("## Figure Legends", 1)[1] if "## Figure Legends" in txt else ""
    tab_sec = txt.split("## Tables", 1)[1].split("## Figure Legends", 1)[0] if "## Tables" in txt else ""

    # 1. Inspect every ### / #### subheading for bloat & stacked hyphenated coinages
    for lineno, ln in enumerate(body_no_refs.splitlines(), 1):
        m = re.match(r"^(#{3,4})\s+(.+)$", ln.strip())
        if not m:
            continue
        heading = m.group(2).strip()
        # Skip standard Declarations / Abstract headings
        if heading.lower() in {
            "background", "methods", "results", "conclusions",
            "ethics approval and consent to participate", "consent for publication",
            "availability of data and materials", "competing interests",
            "funding", "authors' contributions", "clinical trial number",
        }:
            continue
        words = re.findall(r"[A-Za-z0-9-]+", heading)
        content_words = [w for w in words if w.lower() not in STOPWORDS]
        hyphen_compounds = [w for w in words if "-" in w and not re.match(r"^\d+D$", w, re.I)]
        if len(content_words) > 7:
            issues.append(f"[HEADING BLOAT] L{lineno} ({len(content_words)} content words, max 7): '{heading}'")
        if len(hyphen_compounds) >= 2:
            issues.append(f"[HEADING HYPHEN-STACK] L{lineno} ({len(hyphen_compounds)} hyphen compounds): '{heading}'")

    # 2. Engineering / ML-to-Clinical jargon blacklist in headings, captions, legends, prose, cover letter
    jargon_rules = [
        (r"\b(?:gating|gate|gates)\b", "use 'criteria / selection / exclusion / restriction'"),
        (r"\bgating\s+cascade\b|\bcascade\b", "use 'stepwise criteria' or 'retention across criteria'"),
        (r"\bmeasurement\s+layer\b", "use 'automated waveform measurement' or 'waveform-based detection'"),
        (r"\bdual-dimension(?:al)?\b", "use 'joint' or name the two clinical variables directly"),
        (r"\bnon-circular\b", "describe the independent reference definition plainly"),
        (r"\bfold\s+allocation\b", "use 'cross-validation' or 'patient-level splitting'"),
        (r"\bbottleneck(?:s)?\b", "use 'limiting factor(s)' unless describing neural network architecture"),
        (r"\bzero-disconnect\b|\bend-to-end\b|\bpipeline\b|\bworkflow\b", "replace engineering jargon with clinical/analytic terms"),
        (r"\bsilver[\s-]standard\b", "use 'reference definition' or 'amplitude-envelope criterion'"),
        (r"\bbenchmark\b", "use 'comparison' or 'evaluation' in clinical manuscripts"),
    ]

    scan_targets = [("manuscript", body_no_refs + "\n" + tab_sec + "\n" + fig_sec)]
    if supp_path and supp_path.exists():
        scan_targets.append(("supplement", supp_path.read_text(encoding="utf-8")))
    if cover_path and cover_path.exists():
        scan_targets.append(("cover_letter", cover_path.read_text(encoding="utf-8")))

    for label, content in scan_targets:
        for pat, advice in jargon_rules:
            for m in re.finditer(pat, content, re.I):
                # Allow 'bottleneck' strictly inside a sentence describing neural network layers (ResNet/TCN/UNet)
                ctx_start = max(0, m.start() - 80)
                ctx_end = min(len(content), m.end() + 80)
                ctx = content[ctx_start:ctx_end]
                if "bottleneck" in pat and re.search(r"TCN|UNet|ResNet|encoder|decoder|convolutional", ctx, re.I):
                    continue
                if "pipeline" in pat and "Availability of data" in ctx:
                    continue
                issues.append(f"[JARGON {label}] '{m.group(0)}' ({advice})")

    # 3. Code / Prompt artifact leaks in prose & headings (backticks, snake_case identifiers, Track A / Slot N)
    prose_and_headings = body_no_refs.split("## Declarations", 1)[0]
    for m in re.finditer(r"`[^`\n]+`", prose_and_headings):
        tok = m.group(0)
        issues.append(f"[CODE-LEAK backtick] {tok} in manuscript text/headings (write standard clinical notation)")
    for m in re.finditer(r"\b(?:Track\s+[AB]|Slot\s+\d+|ResNetUNet_TCN|EEG_Conformer|PatchTST_1D_\w+|vuln_z|cum_bs_\w+|bs7p5_\w+|logit_bs|anes_z|age_z|icu_days)\b", prose_and_headings):
        issues.append(f"[CODE-LEAK identifier] '{m.group(0)}' in manuscript (replace with human-readable term)")

    return len(issues), issues


def check_abbreviations(ms_path: Path, term_lock_path: Path | None = None) -> tuple[int, list[str]]:
    issues: list[str] = []
    txt = ms_path.read_text(encoding="utf-8")
    body = txt.split("## References")[0]
    prose = extract_main_prose(txt)

    # Check OR operating-room collision if OR is defined as Odds ratio
    if re.search(r"\bOR:\s*Odds ratio\b", body, re.I):
        if re.search(r"\b(?:pre-OR|post-OR|OR-recorded)\b", prose):
            issues.append("[ABBREV collision] 'pre-OR / post-OR / OR-recorded' collides with OR = Odds ratio")

    must_define = ["ASA-PS", "LLM", "LoRA", "QLoRA", "EHR", "ICU", "LOS", "GBDT", "AUROC", "AUPRC", "CV", "CI", "BMI", "VRAM", "fp16", "NF4", "INT8", "aOR"]
    for ab in must_define:
        if re.search(rf"\b{re.escape(ab)}s?\b", prose):
            if not re.search(rf"\([^)]*\b{re.escape(ab)}s?\b[^)]*\)", body):
                issues.append(f"[ABBREV undefined] '{ab}' appears in prose without parenthetical definition")

    # ASD-STE100 #4: Canonical term lock JSON ({"canonical_term": ["banned_synonym_1", ...]})
    if term_lock_path and term_lock_path.exists():
        term_map = json.loads(term_lock_path.read_text(encoding="utf-8"))
        for canonical, banned_list in term_map.items():
            for alias in banned_list:
                if re.search(rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])", body, re.I):
                    issues.append(f"[TERM-LOCK] Found forbidden term '{alias}'; use canonical '{canonical}'")
    else:
        issues.append("[TERM-LOCK MISSING] Provide --term-lock <term_ledger.json> to lock clinical terminology")

    return len(issues), issues


def check_standalone_legends(ms_path: Path) -> tuple[int, list[str]]:
    issues: list[str] = []
    txt = ms_path.read_text(encoding="utf-8")
    if "## Figure Legends" not in txt:
        return 1, ["[LEGENDS] Missing '## Figure Legends' section"]
    leg_sec = txt.split("## Figure Legends", 1)[1].split("## Additional Files", 1)[0]
    legends = [ln.strip() for ln in leg_sec.splitlines() if re.match(r"^\*\*Fig\.\s*\d+", ln.strip())]
    if not legends:
        return 1, ["[LEGENDS] No figure legends found"]
    for lg in legends:
        fig_id = re.match(r"^\*\*(Fig\.\s*\d+)", lg).group(1)
        if "patient" not in lg.lower():
            issues.append(f"[LEGENDS] {fig_id} does not explicitly state patient count (independent subjects vs repeated ops)")
        if fig_id != "Fig. 1" and not re.search(r"CI|SD|SE|error bar|bootstrap|Wilson", lg, re.I):
            issues.append(f"[LEGENDS] {fig_id} does not define error bars / uncertainty intervals")
    return len(issues), issues


def check_appendix_links(ms_path: Path, supp_path: Path | None) -> tuple[int, list[str]]:
    if not supp_path or not supp_path.exists():
        return 0, []
    issues: list[str] = []
    ms_body = ms_path.read_text(encoding="utf-8").split("## References")[0]
    sp = supp_path.read_text(encoding="utf-8")
    supp_tables = re.findall(r"^#{2,3}\s+(?:Supplementary\s+)?(Table S[0-9]+[A-Z]?)\b", sp, re.M)
    for st in supp_tables:
        code = st.replace("Table ", "")
        if not re.search(rf"\b{code}\b", ms_body):
            issues.append(f"[APPENDIX DISCONNECT] {st} exists in Supplement but is not explicitly named in main text")
    for stale in ("Fig. S1", "Fig. S2", "Fig. S3", "legacy `v11`", "Online Resource 1"):
        if stale in sp:
            issues.append(f"[APPENDIX STALE] Stale token '{stale}' found in Supplement")
    return len(issues), issues


def check_three_line_tables(sub_dir: Path | None) -> tuple[int, list[str]]:
    if not sub_dir or not sub_dir.exists():
        return 0, []
    issues: list[str] = []
    for docx_p in sorted(sub_dir.glob("*.docx")):
        with zipfile.ZipFile(docx_p, "r") as z:
            xml = z.read("word/document.xml").decode("utf-8", errors="ignore")
            for style_fn in ("word/styles.xml", "word/stylesWithEffects.xml"):
                if style_fn in z.namelist():
                    sxml = z.read(style_fn).decode("utf-8", errors="ignore")
                    if "<w:shd" in sxml:
                        issues.append(f"[TABLE SHADING] {docx_p.name}:{style_fn} has residual <w:shd> tags")
                    if re.search(r"<w:(?:insideV|insideH|left|right)\b[^>]*w:val=\"single\"", sxml):
                        issues.append(f"[TABLE STYLE RULE] {docx_p.name}:{style_fn} has built-in grid border rules")
        shd_n = xml.count("<w:shd")
        if shd_n > 0:
            issues.append(f"[TABLE SHADING] {docx_p.name} has {shd_n} <w:shd> background fill tags (must be 0)")
        for m in re.finditer(r"<w:(top|bottom|left|right|insideH|insideV)\b([^/>]*)/?>", xml):
            side, attrs = m.group(1), m.group(2)
            val_m = re.search(r'w:val="([^"]+)"', attrs)
            col_m = re.search(r'w:color="([^"]+)"', attrs)
            val = val_m.group(1) if val_m else "none"
            col = (col_m.group(1) if col_m else "").lower()
            if val in ("none", "nil"):
                continue
            if side in ("left", "right", "insideV", "insideH"):
                issues.append(f"[TABLE RULE] {docx_p.name} has forbidden {side} border (val={val})")
            if val != "single":
                issues.append(f"[TABLE AUX RULE] {docx_p.name} has non-solid border ({side} val={val})")
            if col not in ("000000", "auto"):
                issues.append(f"[TABLE GRAY/COLOR RULE] {docx_p.name} has non-black border ({side} color={col})")
    return len(issues), issues


def check_metadata(sub_dir: Path | None) -> tuple[int, list[str]]:
    if not sub_dir or not sub_dir.exists():
        return 0, []
    issues: list[str] = []
    forbidden = ("python-docx", "matplotlib", "ghostscript", "libreoffice", "2013-12-23", "pipeline", "benchmark", "tracka", "track_a", "slot5")
    for p in sorted(sub_dir.rglob("*")):
        if p.is_file() and p.stat().st_size == 0:
            issues.append(f"[EMPTY FILE] {p.relative_to(sub_dir)} is 0 bytes")
    for p in sorted(sub_dir.glob("*.docx")):
        with zipfile.ZipFile(p, "r") as z:
            for xn in ("docProps/core.xml", "docProps/app.xml"):
                txt = z.read(xn).decode("utf-8", errors="ignore").lower()
                for b in forbidden:
                    if b in txt:
                        issues.append(f"[META DOCX] '{b}' in {p.name}:{xn}")
    try:
        from pypdf import PdfReader
        for p in sorted(sub_dir.rglob("*.pdf")):
            ms = str(dict(PdfReader(str(p)).metadata or {})).lower()
            for b in forbidden:
                if b in ms:
                    issues.append(f"[META PDF] '{b}' in {p.name}")
    except ImportError:
        issues.append("[META PDF] pypdf not installed; skipped PDF metadata check")
    for p in sorted(sub_dir.rglob("*.png")):
        raw = p.read_bytes()
        if b"tEXt" in raw or b"iTXt" in raw or b"Matplotlib" in raw:
            issues.append(f"[META PNG] Text/software chunk found in {p.name}")
    for p in sorted(sub_dir.rglob("*.svg")):
        txt = p.read_text(encoding="utf-8", errors="ignore").lower()
        for b in forbidden:
            if b in txt:
                issues.append(f"[META SVG] '{b}' in {p.name}")
    for p in sorted(sub_dir.rglob("*.eps")):
        full_eps = p.read_text(encoding="latin1", errors="ignore").lower()
        for b in forbidden + ("%%creator:", "%%invocation:", "artifex"):
            if b in full_eps:
                issues.append(f"[META EPS] '{b}' in {p.name}")
    return len(issues), issues


def check_references(ms_path: Path, live: bool = False) -> tuple[int, list[str]]:
    issues: list[str] = []
    txt = ms_path.read_text(encoding="utf-8")
    if "## References" not in txt:
        return 1, ["[REFS] Missing '## References' section"]
    body, ref_rest = txt.split("## References", 1)
    ref_sec = ref_rest.split("## Tables", 1)[0]
    cited = set()
    for g in re.findall(r"\[(\d[\d,\s–-]*)\]", body):
        for tok in g.split(","):
            tok = tok.strip()
            if re.match(r"^\d+[–-]\d+$", tok):
                a, b = re.split(r"[–-]", tok)
                cited.update(range(int(a), int(b) + 1))
            elif tok.isdigit():
                cited.add(int(tok))
    refs = [ln.strip() for ln in ref_sec.splitlines() if re.match(r"^\d+\.\s", ln.strip())]
    defined = {int(r.split(".")[0]) for r in refs}
    if defined - cited:
        issues.append(f"[REFS uncited] {sorted(defined - cited)}")
    if cited - defined:
        issues.append(f"[REFS undefined] {sorted(cited - defined)}")

    if live:
        for r in refs:
            num = r.split(".")[0]
            m_doi = re.search(r"https://doi\.org/([^\s]+)", r)
            m_arx = re.search(r"arXiv\.\s*\d{4};([0-9]+\.[0-9]+)", r)
            if m_doi:
                doi = m_doi.group(1).rstrip(".")
                try:
                    req = urllib.request.Request(f"https://api.crossref.org/works/{doi}", headers={"User-Agent": "DeAI-Audit/1.0"})
                    with urllib.request.urlopen(req, timeout=8) as resp:
                        assert resp.status == 200
                except Exception as e:
                    issues.append(f"[REF LIVE DOI FAIL] [{num}] {doi}: {e}")
            elif m_arx:
                aid = m_arx.group(1)
                try:
                    with urllib.request.urlopen(f"https://export.arxiv.org/api/query?id_list={aid}", timeout=8) as resp:
                        xml = resp.read().decode()
                    if len(re.findall(r"<title>", xml)) < 2:
                        issues.append(f"[REF LIVE ARXIV FAIL] [{num}] {aid}: not found")
                except Exception as e:
                    issues.append(f"[REF LIVE ARXIV FAIL] [{num}] {aid}: {e}")
    return len(issues), issues


def check_rendered_formulas(sub_dir: Path | None) -> tuple[int, list[str]]:
    if not sub_dir or not sub_dir.exists():
        return 0, []
    issues: list[str] = []
    try:
        from pypdf import PdfReader
    except ImportError:
        return 0, []
    for pdf_p in sorted(sub_dir.glob("*.pdf")):
        r = PdfReader(str(pdf_p))
        for i, pg in enumerate(r.pages, 1):
            txt = pg.extract_text() or ""
            for pat, label in (
                (r"\\(?:hat|mathbb|lambda|arg|max|sum|text|mathbf|delta|kappa|le|ge)\b", "raw LaTeX"),
                (r"Σ[a-z]=[0-9]{2}", "squished summation limits"),
                (r"\^[0-9a-zA-Z,*]+\^", "unrendered Markdown superscript"),
            ):
                for m in re.finditer(pat, txt):
                    issues.append(f"[FORMULA {label}] {pdf_p.name} p.{i}: '{m.group(0)}'")
    return len(issues), issues


def check_sol_gate(sol_report_path: Path | None, ms_path: Path) -> tuple[int, list[str]]:
    """Enforce mandatory independent Sol (Codex) read-only second gate receipt."""
    if not sol_report_path or not sol_report_path.exists():
        return 1, ["[SOL GATE MISSING] Independent read-only Sol (Codex) audit report not provided (--sol-report)"]
    txt = sol_report_path.read_text(encoding="utf-8", errors="ignore")
    issues: list[str] = []
    if sol_report_path.stat().st_mtime < ms_path.stat().st_mtime - 2:
        issues.append("[SOL GATE STALE] Sol audit report is older than the current manuscript file; re-run Sol after edits")
    if not re.search(r"Gate\s*H|标题与去工程黑话|标题审稿", txt, re.I):
        issues.append("[SOL GATE H MISSING] Sol report does not include mandatory Gate H heading & jargon review")
        
    # Strict verdict detection: check for explicit verdict lines and forbid pass if failure/rejection keywords exist in verdict
    has_fail = bool(re.search(r"(?i)(?:verdict|final\s+verdict|结论|审查结论|评审结果)\s*[:：]?\s*(?:.*?\b(?:fail|rejected|blocked|不予放行|驳回|未通过)\b)", txt))
    has_explicit_fail = bool(re.search(r"\bGate\s*[A-H]\s*[:：]?\s*(?:Fail|不予放行|驳回)\b", txt, re.I))
    has_explicit_pass = bool(re.search(r"(?i)(?:verdict|final\s+verdict|结论|审查结论|评审结果)\s*[:：]?\s*(?:.*?\b(?:all\s+pass|pass\s+with\s+minor\s+comments)\b)", txt))
    has_verdict_phrase = bool(re.search(r"\b(?:All Pass|Pass with Minor Comments)\b", txt))

    if has_fail or has_explicit_fail:
        issues.append("[SOL GATE FAILED] Sol independent audit returned Fail or Gate Rejection")
    elif not (has_explicit_pass or has_verdict_phrase):
        issues.append("[SOL GATE VERDICT] Sol report missing verified 'All Pass' or 'Pass with Minor Comments' verdict")
    return len(issues), issues


def main() -> int:
    ap = argparse.ArgumentParser(description="Run unified DeAI-academic-writing publication audit (v2).")
    ap.add_argument("--ms", required=True, type=Path, help="Main manuscript markdown path")
    ap.add_argument("--supp", type=Path, default=None, help="Supplement / Additional file markdown path")
    ap.add_argument("--cover", type=Path, default=None, help="Cover letter markdown path")
    ap.add_argument("--sub-dir", type=Path, default=None, help="Submission directory containing DOCX/PDF/figures")
    ap.add_argument("--term-lock", type=Path, default=None, help="Canonical clinical term ledger JSON (REQUIRED for Pass)")
    ap.add_argument("--sol-report", type=Path, default=None, help="Independent read-only Sol (Codex) audit report path (REQUIRED for final Dual-Gate Pass)")
    ap.add_argument("--verify-refs", action="store_true", help="Live-verify all DOI and arXiv references via API")
    args = ap.parse_args()

    sections = [
        ("1A. Prose Breathing, Anti-Defensive, Register & De-AI", check_prose_and_register(args.ms, args.cover)),
        ("1B. Heading Conciseness & Clinical Jargon-Inflation Gate", check_headings_and_jargon(args.ms, args.supp, args.cover)),
        ("2.  Terminology Lock, First-Use Abbreviations & Collision", check_abbreviations(args.ms, args.term_lock)),
        ("3.  Standalone Figure Legends (Blindfold Check)", check_standalone_legends(args.ms)),
        ("4.  Appendix / Supplement Zero-Disconnect Check", check_appendix_links(args.ms, args.supp)),
        ("5.  Strict Pure Three-Line Table XML Audit", check_three_line_tables(args.sub_dir)),
        ("6.  Zero-Trace File Metadata Audit (DOCX/PDF/PNG/SVG/EPS)", check_metadata(args.sub_dir)),
        ("7.  References 1-to-1 & Live Registry Check", check_references(args.ms, live=args.verify_refs)),
        ("8.  Rendered PDF Native Formula Integrity Audit", check_rendered_formulas(args.sub_dir)),
    ]
    sol_cnt, sol_items = check_sol_gate(args.sol_report, args.ms)

    agy_fail = 0
    print("=" * 72)
    print("DeAI-academic-writing Unified Publication Audit Report (v2)")
    print("=" * 72)
    for title, (cnt, items) in sections:
        status = "PASS" if cnt == 0 else f"FAIL ({cnt})"
        print(f"{status:12s} | {title}")
        for it in items:
            print(f"               - {it}")
        agy_fail += cnt

    sol_status = "PASS" if sol_cnt == 0 else f"BLOCKED ({sol_cnt})"
    print(f"{sol_status:12s} | 9.  Independent Sol (Codex) Dual-Gate Receipt")
    for it in sol_items:
        print(f"               - {it}")
    print("=" * 72)

    if agy_fail > 0:
        print(f"OVERALL: AGY GATE FAILED ({agy_fail} ISSUE(S)) — DO NOT SHIP")
        return 1
    if sol_cnt > 0:
        print("OVERALL: BLOCKED — AGY Gate 1 Passed, Awaiting Fresh Independent Sol (Codex) Gate 2 Audit (exit 2)")
        return 2
    print("OVERALL: DUAL-GATE ALL 9 GATES PASSED (AGY + SOL VERIFIED, 0 ISSUES)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
