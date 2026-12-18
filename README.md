<div align="center">

# Q1-NeuroVeritas

**A Closed-Loop Calibrated Neural Style Critic, De-AI Engine, and 10-Gate Publication Auditor for Q1 Clinical & Biomedical Manuscripts**

**English** | **[简体中文](README_CN.md)**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Backbone](https://img.shields.io/badge/Backbone-DeBERTa--v3--large%20(435M%20FP16)-blueviolet)](assets/style_critic_model/config.json)
[![6-Vendor AI AUROC](https://img.shields.io/badge/6--Vendor%20AI%20AUROC-0.9882-brightgreen)](assets/style_critic_model/eval_report.json)
[![Risk AUROC](https://img.shields.io/badge/Risk%20AUROC-0.9683-brightgreen)](assets/style_critic_model/eval_report.json)
[![Hardware](https://img.shields.io/badge/Inference-Laptop%20CPU%20%2F%20GPU%20Offline-orange)](#quick-start)

</div>

---

<p align="center">
  <img src="graphical_abstract.png" alt="Q1-NeuroVeritas Graphical Abstract" width="100%" />
</p>

> **Stop paying $100–$450 per manuscript for generic commercial editing — and stop trusting blind LLM self-polishing.**
>
> **Q1-NeuroVeritas** pairs a **435M calibrated bidirectional neural style critic** (trained on 2,000 pre-LLM Q1 clinical papers and 6 major LLM families) with an **automated 10-gate publication auditor**, a **2,000-sentence native Q1 style anchor bank**, and a **Best-of-N Argmax Rollback selector** to guide surgical, fact-preserving manuscript refinement completely offline.

---

## Why Q1-NeuroVeritas?

Standard LLM academic polishing fails in two opposite ways:
1. **Unchecked AI Prose Drift**: LLMs claim a manuscript is "publication-ready" while injecting unmistakable AI cadence (*delve, underscore, pivotal, uniform sentence length, formulaic transitions*).
2. **Over-Correction & Data Drift**: Small generative models risk altering clinical endpoints, *P* values, or effect polarity; naive "anti-AI" prompts produce choppy, awkward prose.

**Q1-NeuroVeritas enforces strict Critic–Rewriter separation with anti-regression guardrails:**
- **Flagship LLMs** handle clinical rewriting under strict numeric & polarity locks.
- **Our local 435M neural critic** acts as an **offline, zero-API-cost, calibrated radar** — never rewriting text directly, only pinpointing exact sentences with residual **AI cadence** (`HIGH_AI`) or **non-native phrasing** (`HIGH_NON_NATIVE`).
- **Bounded Diagnostic Closed-Loop (`scripts/select_best_rewrites.py`)**: Routes each flagged sentence to a cause-specific prescription, attaches section-matched **2018–2022 native Q1 exemplars**, iterates up to **3 rounds**, and **automatically selects `argmax(p_native)` among Gate-1-clean candidates (rolling back to the original sentence if all rounds regress)**.

---

## Verified Benchmarks (200 Unseen Test Papers, Zero Leakage)

All evaluations use a strict **paper-level split (`pmcid` 80/10/10 across 2,000 unique papers: 1,600 train / 200 val / 200 test)** with **0 overlapping papers** and **0 overlapping sentences**.

<p align="center">
  <img src="roc_auc_en.png" alt="Q1-NeuroVeritas Held-Out ROC Curves & 6-Vendor AI Corpus Sources" width="78%" />
</p>

### Dual-Mode Evaluation (Held-Out 200 Papers / 6,517 Sentences)

| Evaluation Mode | Macro-F1 | Risk AUROC (`1 - p_native`) | 6-Vendor AI AUROC | Test NLL |
|---|---:|---:|---:|---:|
| **v4 Default (3-Sentence Context Window)** | **0.8837** | **0.9683** | **0.9882** | **0.3057** |
| **v4 Isolated Single-Sentence (Zero Context)** | **0.7903** | **0.9085** | **0.9510** | — |
| *Baseline v2 (Single-Sentence, 4 Vendors, Uncleaned)* | *0.7486* | *0.8753* | *0.9221* | *1.607* |

- **3-Class Held-Out Breakdown (3-Sentence Context Mode)**:
  - `native_q1`: Precision `0.8711` | Recall `0.8294` | F1 **`0.8497`** (*n* = 2,110)
  - `ai_style`: Precision `0.9023` | Recall `0.9185` | F1 **`0.9103`** (*n* = 2,111)
  - `non_native`: Precision `0.8792` | Recall `0.9033` | F1 **`0.8911`** (*n* = 2,296)

### Per-Vendor AI Recall on Unseen Test Papers (All 6 Major LLM Families ≥ 80%)

| LLM Family | Unseen Test Recall | Correct / Total |
|---|---:|---:|
| **Alibaba Qwen (`Qwen3-4B-Instruct`)** | **95.9%** | 306 / 319 |
| **Xiaomi MiMo (`mimo-v2.6`)** | **93.8%** | 873 / 931 |
| **Google Gemini (`gemini-3.5-flash-lite`)** | **92.6%** | 338 / 365 |
| **DeepSeek (`deepseek-chat`)** | **91.0%** | 151 / 166 |
| **OpenAI GPT (`gpt-6.1-terra`)** | **82.6%** | 213 / 258 |
| **Anthropic Claude (`claude-sonnet-5.5`)** | **80.6%** | 58 / 72 |

---

## Anti-Leakage & Anti-Shortcut Methodology

1. **Pre-LLM Pure-Blood Native Q1 Ground Truth (2018–2022)**:
   - Harvested via NCBI PMC E-utilities across **35 Q1 clinical, anesthesiology, and critical care journals** strictly published between **2018 and 2022**.
   - Dual native-institution filter: **both first author and last/corresponding author** must be affiliated with native English-speaking institutions (US, UK, Canada, Australia, New Zealand, Ireland).
2. **Topic-Matched Hard Negatives**:
   - Both `ai_style` (6 major LLM families) and `non_native` (topic-matched Chinglish rewrites + real non-native OA) are grounded on the same clinical topics and bound to their source `pmcid`, eliminating drug-name or specialty shortcuts.
3. **Noise Floor Demolition ($L_\infty$ Reduction)**:
   - **Low-Edit Fake-AI Filter**: Removed **8,987 lazy AI rewrites** (27.5% of raw synthetic pool) whose word-level Jaccard similarity to their native source exceeded `0.85` (<15% actual rewrite).
   - **Zero-Style Boilerplate Filter**: Filtered pure IRB/ethics/registration and standard `P < 0.05` / software declarations identically across all 3 classes.
4. **Shortcut-Free Symmetric 3-Sentence Context Window**:
   - Constructed `[CTX_1] [SEP] [TARGET] [SEP] [CTX_2]` (`max_len = 320`) by sampling 2 non-adjacent sentences from the same `(pmcid, section, class)` identically across all 3 classes, plus **15% single-sentence dropout** for isolated-sentence robustness.
5. **Regularization & Calibration**:
   - Trained with `label_smoothing = 0.05`, cosine LR schedule, 0.25-epoch fine-grained checkpointing (`load_best_model_at_end` on `risk_auroc`), and post-hoc **Temperature Scaling** (`T = 0.9719`) stored in `calibration.json`.

---

## Quick Start (Thin-and-Light Laptop CPU or GPU)

### 1. Clone & Download Pretrained Weights (`v1.0.0` Release)

```bash
git clone https://github.com/maytaghshi-dev/q1-neuroveritas.git
cd q1-neuroveritas
pip install -r requirements.txt
```

Download `q1-neuroveritas-with-model.tar.gz` (**767 MB**, containing the 830 MB FP16 `model.safetensors` weights) from **[GitHub Releases (`v1.0.0`)](https://github.com/maytaghshi-dev/q1-neuroveritas/releases/tag/v1.0.0)**:

```bash
gh release download v1.0.0 -R maytaghshi-dev/q1-neuroveritas -p q1-neuroveritas-with-model.tar.gz
tar -xzf q1-neuroveritas-with-model.tar.gz -C ~/.hermes/skills/research/
```

### 2. Score a Manuscript Offline (`.md` or `.docx`)

Runs in **<1 second on GPU** and **~10–15 seconds on a thin-and-light laptop CPU** (<2 GB RAM):

```bash
python3 scripts/score_manuscript.py path/to/manuscript.md \
  --model-dir assets/style_critic_model \
  --json-out style_scores.json
```

### 3. Best-of-N Argmax Rollback Selection (Multi-Round Anti-Regression)

```bash
python3 scripts/select_best_rewrites.py candidates.json \
  --model-dir assets/style_critic_model \
  --out-json winners.json
```

### 4. Unified De-AI + 10-Gate Publication Audit

```bash
python3 scripts/deai_full_audit.py \
  --ms path/to/manuscript.md \
  --supp path/to/supplement.md \
  --cover path/to/cover_letter.md \
  --sub-dir path/to/submission_dir
```

---

## Repository Structure

```text
q1-neuroveritas/
├── README.md / README_CN.md              # Bilingual documentation (EN / 简体中文)
├── SKILL.md                              # Agent skill specification (3-pass closed loop)
├── graphical_abstract.png                # Publication-grade graphical abstract (3200x1800)
├── roc_auc_en.png / roc_auc_logos.png    # Held-out 200-paper ROC/AUC curves (EN / CN)
├── xhs_poster_cn.png                     # Chinese overview infographic (2160x2880)
├── scripts/
│   ├── score_manuscript.py               # Offline DeBERTa-v3-large critic (3-sent window + T calibration)
│   ├── select_best_rewrites.py           # Best-of-N Argmax Rollback selector (anti-regression)
│   ├── deai_full_audit.py                # Unified 10-gate publication & De-AI auditor
│   ├── audit.py                          # Prose breathing, register & anti-defensive checker
│   ├── humanizer_check.py                # AI-ism pattern detector
│   ├── docx_io.py                        # Pure three-line XML & DOCX I/O helper
│   └── lieflat/                          # Chinese academic translationese detector
├── references/
│   ├── sol_standard_audit_prompt.md      # Independent 7-gate dual-gate sign-off prompt
│   ├── native-editor-qc-prompt.md        # Strict native-editor semantic QC prompt
│   └── slm-style-critic.md               # Full corpus & training architecture notes
└── assets/style_critic_model/
    ├── config.json / calibration.json / eval_report.json
    ├── native_q1_bank.jsonl              # 2,000 Pre-LLM Q1 native style anchor sentences
    ├── tokenizer.json / tokenizer_config.json
    └── model.safetensors                 # (Download from GitHub Releases v1.0.0, 830 MB FP16)
```

---

## License

MIT License. See [LICENSE](LICENSE) for details.
