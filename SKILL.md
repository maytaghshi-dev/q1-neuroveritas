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
7. **Cross-Artifact Claim Sync (防正文改了补充材料没改)**: Any change to a factual claim, protocol-deviation list, number, or rationale must be grepped and applied to EVERY artifact that states it — manuscript, supplement/SDM, reply letter, tables — before rebuilding. A wording fix applied only to the manuscript leaves the supplement contradicting it, and reviewers open both.
8. **Plan Review Before Batch Execution**: Before committing a batch of edits that touches methods, registration, statistics, or author-locked wording, write the change plan with exact old→new strings for every file and route it to an independent read-only reviewer (`codex exec -m <model> -s read-only`, see the codex skill) FIRST. Self-review misses cross-artifact desyncs, regulatory-wording conflicts (e.g. "approved" for an off-label use), and result-driven causal phrasing that an adversarial reader catches in one pass.
9. **Verify rebuild chains by artifacts, never by piped exit codes**: A wrapper script may lack `set -e` and die mid-chain — internal QA assertions (a word-count band, an old-string count) abort after content legitimately grew — leaving exported markdown/audits stale while an outer `cmd | tail; echo $?` reports **tail's** 0 as success. Capture the inner exit code unpiped (`cmd >log 2>&1; EC=$?`) or use `$PIPESTATUS[0]`, and confirm downstream artifacts' mtimes advanced past the source edit (e.g. exported `manuscript.md` newer than the patched build script) before claiming a pass. Classify every assertion you hit: **fact assertions** (numbers, locked claims, reference counts) are fixed by correcting content; **design bands** (word-count ranges, score thresholds) are widened deliberately when content changed on purpose — never silently relax the former, never let the latter block a justified edit.
10. **Dual-Gate Sol Sign-Off Contract Compliance**: The automated publication audit (`deai_full_audit.py` / `gate.sh`) strictly requires the independent reviewer's report to include an explicit `## Gate H` section (Heading Conciseness & Clinical Jargon Review) and an explicit closing verdict line matching `All Pass` or `Pass with Minor Comments`. Ensure the evaluator prompt requests these exact section headers and verdict tokens so Gate 9 receipt validation passes without syntax-level retries.
11. **Deterministic Locale & Checksum Guards**: Always run checksum checks under `LC_ALL=C` (`LC_ALL=C sha256sum -c CHECKSUMS.sha256`) or check the process return code (`$? == 0`). Non-English host locales (e.g. `zh_CN.UTF-8`) render localized status strings (such as `: 成功` instead of `: OK`), which causes naive string-matching verification scripts to falsely report total checksum failure.
12. **Zero-Touch Auxiliary Package Isolation (多语言/评审镜像隔离)**: When requested to generate secondary or translated review packages (e.g. Chinese translation pack `*_CN.zip`), build strictly into an isolated target folder (`deliverables_CN/`). Mirror every deliverable with bilingual mapping, provide readable `.md` text alongside `.docx` for rapid terminal inspection, bundle original vector figure PDFs, and re-run canonical `CHECKSUMS.sha256` immediately after to deterministically prove zero collateral mutation of the primary submission package.
13. **Numeric & Polarity Conservation Over Blind Freezing (数字极性守恒与呼吸感解耦)**: Never simply freeze all numeric sentences and allow suffocating stat-dumps to survive unchecked. Dense paragraph-level stat-piling with zero breathing room is a hallmark of naive AI generation. Sentence splitting and restructuring ("claim first, numbers second") are actively encouraged to restore natural clinical cadence. HOWEVER, every rewrite must run through the automated guard (`scripts/check_numeric_conservation.py`): every number, percentage, sample size, unit, confidence interval, and clinical polarity direction (`reduced / higher / uncertain / no difference`) must be 100% conserved. Missing numbers or polarity inversions trigger an immediate hard abort.
14. **Empirical Discipline Baseline vs. Goodhart Zero-Chasing (拒绝盲目清零与风格刷分)**: Pre-ChatGPT (2018–2022) pure-blood native Q1 medical literature inherently exhibits an empirical baseline false-positive rate (~10% $P_{\text{AI}} > 0.5$, median $P_{\text{native}} \approx 0.60$) due to formal, rigorous passive medical syntax. Never treat "high-risk count = 0" as an unbending target. Chasing a score of 0 destroys legitimate medical terminology and forces artificial mutations. Conclude editing as soon as prose enters the natural discipline baseline and clears deterministic Gate-1 cliché linters.

## Five-Pass Pre-Submission Protocol (五遍过稿与统筹自查法)

Strict execution sequence: **先结构（Structure）、再内容（Content）、最后格式（Format）** — never polish layout before figures and section boundaries are frozen (see `references/pre-submission-five-pass-checklist.md`).

### Pass 1: Macro Structure & Placement (第一遍·只看结构定位)
- Verify section boundaries without editing prose: Abstract, Introduction, Methods, Results, Discussion, Conclusions.
- Confirm Results reports purely objective findings (no clinical speculation); Discussion addresses mechanisms, clinical implications, and genuine limitations without regurgitating Results; Conclusions delivers a concise takeaway without copy-pasting the Abstract.
- Verify 5-part structured Abstract (Background, Methods, Results, Conclusions, Key words) with concrete numbers anchored to primary endpoints.

### Pass 2: Figures & Tables Self-Sufficiency (第二遍·只看图表自洽)
- **Blindfold Check**: Ensure every figure legend can be understood independently with the main text covered.
- **Pure Three-Line Tables**: Top/bottom rules `1.5 pt`, header mid-rule `0.75 pt`, zero vertical lines, zero background shading (`<w:shd>`). Ensure every column carries units, and all abbreviations/significance markers are fully defined in table notes.
- Cross-check figure labels, axis physical units, effect directionality arrows, and cohort counts against manuscript text.

### Pass 3: Numeric Consistency, Polarity Guard & Breathing Room (第三遍·只看数字一致性与呼吸感)
- Systematically grep `%`, `±`, `P =`, `P <`, `OR`, `RR`, `MD`, `CI`, `n =`, `N =` across the manuscript and triangulate 100% across Abstract $\leftrightarrow$ Results prose $\leftrightarrow$ Tables $\leftrightarrow$ Forest plots $\leftrightarrow$ Reply letter.
- **Breathing Room Restructuring**: Identify suffocating, number-heavy run-ons ($\ge 4$ stats or consecutive nested parentheses) and split them into rhythmic clinical sentences ("Main clinical finding" + "Supporting effect estimates & CIs").
- Enforce `scripts/check_numeric_conservation.py --orig "..." --cand "..."` to deterministically verify zero numeric loss, zero hallucinated values, and zero directionality inversion.

### Pass 4: References & Registry 1-to-1 Loop (第四遍·只看参考文献与引文闭环)
- Enforce bi-directional 1-to-1 parity: every text citation exists in bibliography; every bibliography entry is cited in text.
- Verify strictly monotone first-citation order (`[1]` to `[N]` without gaps or inversions).
- Perform post-citation punctuation sweeps (scan for `et al.^[N] CapitalWord` missing periods or `et al.[N].` double periods).
- Verify inclusion of landmark trials and reviews from the past 5 years so peer reviewers cannot fault missing recent context.

### Pass 5: Language Cadence, Bounded De-AI & Friction Points (第五遍·才读语言呼吸感与阻滞点)
- Read continuously from start to finish. Mark sentences that force the reader to pause or look back — these are the true structural friction points.
- Export proxy env vars (`http_proxy` / `https_proxy`) before running `--verify-refs` so live registry checks do not stall, then run the unified audit script bundled at `scripts/deai_full_audit.py`:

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

- Check `audit.py` + `humanizer_check.py` (under `scripts/`). For Chinese manuscripts ($\ge 500$ chars), run `lieflat/detect.py`.
- **Local SLM Style Critic (`DeBERTa-v3-large` 435M FP16 v4 in `assets/style_critic_model/` + `scripts/score_manuscript.py`)**:
  - Score all body sentences across the full manuscript without a priori section exclusion.
  - Route editable high-risk sentences (`risk >= 0.70`, skipping author-locked sentences) to diagnosis-routed prompts:
    - `HIGH_AI`: Strip AI transitions (`delve`, `pivotal`, `underscore`, `tapestry`); break uniform clause symmetry into varied cadence; revert to plain clinical verbs.
    - `HIGH_NON_NATIVE`: Correct Chinglish prepositional frames, articles (`a/the`), and clinical collocations.
    - `Argmax Rollback & Early Stop (`scripts/select_best_rewrites.py`)`: Track up to 3 candidate rounds, auto-reject Gate-1 violations, select `argmax(p_native)` with semantic-drift penalty, and roll back to original if regression occurs. Stop once text aligns with the natural discipline baseline.
- **Cross-Model Native-Editor QC & Independent Sol Dual-Gate**:
  - Reviewer prompt in `references/native-editor-qc-prompt.md`.
  - Execute `references/sol_standard_audit_prompt.md` read-only, ensure explicit `## Gate H` and `All Pass / Pass with Minor Comments` verdict, produce `sol_audit_report.md`, and re-run `deai_full_audit.py --sol-report sol_audit_report.md`.
- **Cross-Model Native-Editor QC**: Run a fresh read-only reviewer using `references/native-editor-qc-prompt.md` (focused on Chinglish/translationese, articles `a/the`, prepositions, pronoun ambiguity, clinical collocations, and zero factual drift).
- **Independent 7-Gate Dual-Gate Sign-Off**: Execute `references/sol_standard_audit_prompt.md` read-only (Gate H headings veto, Prose/Register, Gate R reference anti-hallucination, Tables/Figures, Metadata, PDF rendering, Checksums), write `sol_audit_report.md`, and re-run `deai_full_audit.py --sol-report sol_audit_report.md`.

## Commercial Editing Boundary & Public Release Hygiene
- Only pay for commercial editing if the journal editor explicitly mandates uploading a third-party **Certificate of Editing**. Otherwise, this 3-pass pipeline + truthful language-editing statement in the Reply Letter suffices.
- **Public release & promotional copy**: When publishing this skill to GitHub or drafting public posts (e.g., Xiaohongshu / README), **omit real commercial editing company names** (refer generically to commercial editing services / 商业润色机构 to avoid commercial-disparagement risk), use clean model-family names (e.g., `Claude` rather than internal tier/version tags) in public copy, provide bilingual `README.md` + `README_CN.md` with a top language switcher and matching EN/CN figures, scrub personal paths, tokens, and private manuscript titles before pushing, exclude >100 MB weight files from git history (upload the portable `.tar.gz` bundle to GitHub Releases instead, passing release notes via `--notes-file` rather than double-quoted `--notes` so bash does not execute backticks), and render ROC/AUC or graphical-abstract figures from real `roc_curve` coordinates via headless Chromium (`--headless=new --force-device-scale-factor=2 --screenshot=...`). Never hand-draw approximate SVG brand logos in figures — fetch official vector SVGs from `@lobehub/icons-static-svg` or `cdn.simpleicons.org` and inline them cleanly.
