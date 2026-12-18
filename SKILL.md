---
name: q1-neuroveritas
description: Use when polishing academic papers. De-AI, QC & dual-gate.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [academic-writing, de-ai, polishing, peer-review, dual-gate]
    related_skills: [humanizer, codex, cursor-agent]
---

# Academic De-AI Polish, Native QC & Dual-Gate Pipeline

## When to Use
- Polishing or de-AIing English/Chinese medical or scientific manuscripts, cover letters, reply letters, or supplements before submission.
- Running deterministic publication gates (prose audit, pure three-line tables, metadata scrubbing, 1-to-1 live reference verification) plus read-only cross-model native-editor QC.

Unified publication-grade English/Chinese academic polishing workflow replacing commercial editing services. Combines `DeAI-academic-writing`, `manuscript-humanize`, native-editor semantic QC, and cross-model dual-gate verification.

## Core Anti-Failure Rules (Hard-Won Guardrails)

1. **Single Source of Truth (防源码与成品脱节)**: Never patch `.docx` in place without writing back to the build script (`content.py` / `revise.py`). Every revision flows `source script -> rebuild docx/pdf -> export audit md -> checksum`. Never reuse the same `Path` variable across two target files in a patch script (prevents silent overwrite of `build_sdm1.py` etc.).
2. **Respect Author-Locked Claims**: Never alter author-locked wording (e.g., prospective registration phrasing, agreed GRADE levels, original correspondence images). If a deterministic linter flags a locked sentence (e.g., a semicolon inside a locked PROSPERO line), keep the sentence verbatim and document the exception in the audit report.
3. **No Over-Defensive Prose (反过度防御)**: Put exhaustive data-audit trails in the Reply Letter and Supplement, not the main text. Ban self-undermining labels (`fragility of the evidence base`, `temper clinical enthusiasm`, `Following peer-review recommendations`, `Recalibrated`).
4. **No Reverse Over-Correction**: While stripping AI clichés (`delve`, `underscore`, `pivotal`, `reveal`, `establish`, `yield/yielded`, `via`, prose em-dashes), never introduce casual/journalistic verbs (`cut`, `beat`, `came from`, `stayed stable`, `kept`) or rotate canonical terms (`One Concept, One Term`). Never delete load-bearing logical bridges.
5. **Context Isolation (去工程黑话)**: Never leak upstream code/ML terms (`pipeline`, `gating`, `fold allocation`, `benchmark`, `Track A`, snake_case/backticks) into clinical headings or prose. Keep `###` headings $\le 7$ content words.
6. **Heterogeneous Fallback for Gate 2 (防单点额度卡死)**: Gate 2 independent read-only audit MUST use a fresh session/different model from the drafter. If Codex (`codex exec -s read-only`) hits quota or sandbox errors, fall back to another model/agent executing the exact same 7-gate prompt and record the actual verifier honestly.

## Three-Pass Polishing Workflow

### Pass 1: Journal-Register & ASD-STE100 Structural Polish
- Apply *BJA / Anesthesiology / Lancet / BMJ* register: conclusion-first paragraphs, $\le 1$ CI per sentence, no 5+ stat dense sentences, no $>40$-word run-ons, no orphan 1-sentence stubs (`<35` words).
- Enforce strict pure three-line tables (`1.5 pt` top/bottom, `0.75 pt` header mid-rule, zero shading `<w:shd>`, zero vertical/interior rules) and zero-trace metadata scrubbing (DOCX/PDF/PNG/SVG/EPS).

### Pass 2: Deterministic De-AI & Publication Audit (Gate 1)
Export proxy env vars (`http_proxy` / `https_proxy`) before running `--verify-refs` so live registry checks do not stall, then run the unified audit script bundled at `scripts/deai_full_audit.py`:

```bash
export http_proxy=http://127.0.0.1:7890 https_proxy=http://127.0.0.1:7890
python3 scripts/deai_full_audit.py \
  --ms /abs/path/manuscript.md \
  --supp /abs/path/supplement.md \
  --cover /abs/path/cover_letter.md \
  --sub-dir /abs/path/deliverables \
  --term-lock /abs/path/term_ledger.json \
  [--sol-report /abs/path/sol_audit_report.md] \
  [--verify-refs]
```

- Check `audit.py` + `humanizer_check.py` (under `scripts/`).
- For Chinese manuscripts ($\ge 500$ chars), run `lieflat/detect.py`.
- Verify 1-to-1 references (`verified_references.json`), standalone figure legends, appendix zero-disconnect, pure three-line XML, metadata zero-trace, and `LC_ALL=C sha256sum -c CHECKSUMS.sha256`.
- Note on Markdown export: keep bullet lists properly separated from headings and verify whether any `R1 opening` hit is a list-join false positive. Also avoid ending a sentence with `et al.[N]` before a new sentence if the prose parser merges adjacent sentences across the bracketed citation.

### Pass 3: Native-Editor Semantic QC + Local SLM Style Critic (Gate 2)
- **Local SLM Style Critic (bundled in `assets/style_critic_model/` + `scripts/score_manuscript.py`; see `references/slm-style-critic.md` for full corpus & training recipe)**:
  - Use a discriminative bidirectional encoder (**`DeBERTa-v3-large` 435M FP16**, ~830 MB — runs <1s on GPU and ~10–15s on thin-and-light laptop CPU/iGPU) as a **critic**, never a generative small-model rewriter (generative SLMs risk drifting statistics or clinical polarity). Never unilaterally downsize a requested model tier without asking the user.
  - **Corpus & anti-shortcut discipline**: Pull pre-ChatGPT (**2018–2022**, hard-filtered in code) Q1 clinical OA XMLs via NCBI batched `efetch` and require **both first and last/corresponding authors** at native English-speaking institutions. Make BOTH `ai_style` (multi-model LLM rewrites) and `non_native` (predominantly topic-matched Chinglish rewrites, not domain-skewed OA queries alone) topic-matched to `native_q1` so the classifier cannot cheat on drug/topic tokens, and split strictly by verified unique `pmcid`.
  - **Bounded Diagnostic Closed-Loop (Diagnosis-Routed Prompts + Max 3 Rounds + Hill-Climbing Lock)**: Run `scripts/score_manuscript.py <manuscript.md|docx>` to score every body sentence (`p_native`, `p_ai`, `p_non_native`), isolate high-risk editable prose sentences (`risk = 1 - p_native >= 0.70`, skipping author-locked sentences and pure stat/CI boilerplate), and **route each sentence to a cause-specific rewrite prompt**:
    - **`HIGH_AI` prescription**: Ban AI transitions/elevated verbs (`Consequently`, `Moreover`, `A key strength`, `governed by`, `precluding`, `established`, `pivotal`, `underscore`); break uniform clause symmetry into varied short/long clinical cadence; revert to plain clinical verbs (`found`, `showed`, `used`, `compared`, `reported`). Never let an LLM rewrite an entire clean paragraph from scratch (whole-paragraph LLM rewrites trigger AI-cadence regression).
    - **`HIGH_NON_NATIVE` prescription**: Fix Chinglish prepositional frames (`with respect to`, `alongside`, `pose different clinical questions`), articles (`a/the`), and clinical verb–noun collocations, anchoring each edit with 2–3 section-matched 2018–2022 exemplars from `assets/style_critic_model/native_q1_bank.jsonl`.
    - **Best-of-N Argmax Rollback & Early Stop (`scripts/select_best_rewrites.py`)**: Track `(Round 0 original, Round 1, Round 2, Round 3)` for every flagged sentence and run `scripts/select_best_rewrites.py candidates.json --out-json winners.json`. It scores every round with the calibrated 435M critic, auto-rejects any round that triggers Gate-1 AI clichés/em-dashes or `p_ai` regression, **automatically picks the single `argmax(p_native)` winner across all rounds and discards all lower/regressed rounds — rolling back to Round 0 original if all 3 rounds regress** (prevents Goodhart reward hacking and semantic drift). When an upstream script regenerates manuscript sources on rebuild, chain verified edits as a dedicated post-patch script in `rebuild.sh` so rebuilds stay deterministic and never overwrite author-locked text or correspondence figures.
  - **Self-contained packaging**: Bundle all Gate 1 audit helpers (`deai_full_audit.py`, `audit.py`, `humanizer_check.py`, `docx_io.py`, `lieflat/`), `sol_standard_audit_prompt.md`, inference weights, tokenizer, `calibration.json` (`temperature`, `context_window`, `max_len`), `native_q1_bank.jsonl`, `eval_report.json`, and `scripts/score_manuscript.py` inside the skill directory with relative/sibling-path resolution (`Path(__file__).resolve().parent` first, zero external `~/.gemini/...` paths) so the exported `.tar.gz` runs offline on any laptop.
- **Cross-Model Native-Editor QC**: Run a fresh read-only reviewer using `references/native-editor-qc-prompt.md` (focused on Chinglish/translationese, articles `a/the`, prepositions, pronoun ambiguity, clinical collocations, and zero factual drift).
- **Independent 7-Gate Dual-Gate Sign-Off**: Execute `references/sol_standard_audit_prompt.md` read-only (Gate H headings veto, Prose/Register, Gate R reference anti-hallucination, Tables/Figures, Metadata, PDF rendering, Checksums), write `sol_audit_report.md`, and re-run `deai_full_audit.py --sol-report sol_audit_report.md`.

## Commercial Editing Boundary & Public Release Hygiene
- Only pay for commercial editing if the journal editor explicitly mandates uploading a third-party **Certificate of Editing**. Otherwise, this 3-pass pipeline + truthful language-editing statement in the Reply Letter suffices.
- **Public release & promotional copy**: When publishing this skill to GitHub or drafting public posts (e.g., Xiaohongshu / README), **omit real commercial editing company names** (refer generically to commercial editing services / 商业润色机构 to avoid commercial-disparagement risk), scrub personal paths, tokens, and private manuscript titles before pushing, exclude >100 MB weight files from git history (upload the portable `.tar.gz` bundle to GitHub Releases instead, passing release notes via `--notes-file` rather than double-quoted `--notes` so bash does not execute backticks), and render ROC/AUC or graphical-abstract figures from real `roc_curve` coordinates via headless Chromium (`--headless=new --force-device-scale-factor=2 --screenshot=...`). Never hand-draw approximate SVG brand logos in figures — fetch official vector SVGs from `@lobehub/icons-static-svg` or `cdn.simpleicons.org` and inline them cleanly.
