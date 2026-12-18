# Q1-NeuroVeritas

**A Closed-Loop Neural Style Critic, De-AI Engine, and Dual-Gate Publication Audit Framework for Q1 Clinical & Biomedical Manuscripts**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Backbone](https://img.shields.io/badge/Backbone-DeBERTa--v3--large%20(435M%20FP16)-blueviolet)](assets/style_critic_model/config.json)
[![6-Vendor AI AUROC](https://img.shields.io/badge/6--Vendor%20AI%20AUROC-0.9882-brightgreen)](assets/style_critic_model/eval_report.json)
[![Risk AUROC](https://img.shields.io/badge/Risk%20AUROC-0.9683-brightgreen)](assets/style_critic_model/eval_report.json)
[![Hardware](https://img.shields.io/badge/Inference-Laptop%20CPU%20%2F%20GPU%20Offline-orange)](#quick-start)

> **Stop paying $100–$450 per manuscript for generic commercial editing — and stop trusting blind LLM self-polishing.**
>
> **Q1-NeuroVeritas** pairs a **435M calibrated bidirectional neural style critic** (trained on 2,000 pre-ChatGPT Q1 clinical papers and 6 major LLM families) with an **automated 10-gate publication auditor** and a **2,000-sentence native Q1 style anchor bank** to guide surgical, fact-preserving manuscript refinement completely offline.

---

## Why Q1-NeuroVeritas?

Standard LLM academic polishing fails in two opposite ways:
1. **Unchecked AI Prose Drift**: LLMs claim a manuscript is "publication-ready" while injecting unmistakable AI cadence (*delve, underscore, pivotal, uniform sentence length, formulaic contrast transitions*).
2. **Defensive Over-Correction & Data Drift**: Small generative models risk altering clinical endpoints, *P* values, or effect direction; naive "anti-AI" prompts produce choppy, awkward prose.

**Q1-NeuroVeritas solves this with a strict Critic–Rewriter separation:**
- **Flagship LLMs** handle clinical rewriting under strict meaning-preservation rules.
- **Our local 435M neural critic** acts as an **offline, zero-API-cost, calibrated radar** — never rewriting text directly, only pinpointing exact sentences with residual **AI cadence** or **non-native/Chinglish phrasing**, pairing each flagged sentence with **section-matched 2018–2022 native Q1 exemplars**, and re-scoring until the manuscript clears both gates.

---

## Architecture

```text
                     ┌────────────────────────────────────────┐
                     │      Raw / Draft Clinical Manuscript   │
                     └───────────────────┬────────────────────┘
                                         ▼
           ┌───────────────────────────────────────────────────────────┐
           │   Pass 1 — Surgical Clinical Register Polish (LLM)        │
           │   • Preserves 100% of numbers, P values & polarity        │
           │   • Anchored by 2,000-sentence Pre-ChatGPT Q1 Style Bank  │
           └─────────────────────────────┬─────────────────────────────┘
                                         ▼
           ┌───────────────────────────────────────────────────────────┐
           │   Pass 2 — Gate 1: Automated De-AI & 10-Point Audit       │
           │   scripts/deai_full_audit.py                              │
           │   • Prose breathing, anti-defensive & humanizer rules     │
           │   • Terminology lock, blindfold legends, pure 3-line XML  │
           │   • Reference 1-to-1 check, metadata zero-trace, PDF math │
           └─────────────────────────────┬─────────────────────────────┘
                                         ▼
           ┌───────────────────────────────────────────────────────────┐
           │   Pass 3 — Gate 2: Q1-NeuroVeritas Neural Style Critic    │
           │   scripts/score_manuscript.py (DeBERTa-v3-large, 435M)    │
           │   • Symmetric 3-sentence sliding context window           │
           │   • Post-hoc Temperature Scaling (T = 0.9719)             │
           │   • Flags ONLY high-risk sentences (AI vs Non-Native)     │
           │   • Loops flagged sentences + Q1 exemplars back to LLM    │
           └─────────────────────────────┬─────────────────────────────┘
                                         ▼
                     ┌────────────────────────────────────────┐
                     │   Submission-Ready Q1 Manuscript Pack  │
                     └────────────────────────────────────────┘
```

---

## Verified Benchmarks (200 Unseen Test Papers, Zero Leakage)

All evaluations are strictly **paper-level split (`pmcid` 80/10/10 across 2,000 unique papers: 1,600 train / 200 val / 200 test)** with **0 overlapping papers** and **0 overlapping sentences** between train, validation, and test.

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

1. **Pre-ChatGPT Pure-Blood Native Q1 Ground Truth (2018–2022)**:
   - Harvested via NCBI PMC E-utilities across **35 Q1 clinical, anesthesiology, and critical care journals** strictly published between **2018 and 2022** (pre-ChatGPT).
   - Enforced dual native-institution verification: **both first author and last/corresponding author** must be affiliated with native English-speaking institutions (US, UK, Canada, Australia, New Zealand, Ireland).
2. **Topic-Matched Negative Synthesis**:
   - Both `ai_style` (6 major LLM vendors) and `non_native` (topic-matched Chinglish rewrites + real non-native OA) are grounded on the same clinical topics and bound to their original `pmcid`, preventing drug-name or specialty shortcuts.
3. **Noise Floor Demolition ($L_\infty$ Reduction)**:
   - **Low-Edit Fake-AI Filter**: Removed **8,987 lazy AI rewrites** (27.5% of raw synthetic pool) whose word-level Jaccard similarity to their native source exceeded `0.85` (<15% actual rewrite).
   - **Zero-Style Boilerplate Filter**: Filtered pure IRB/ethics/registration and standard `P < 0.05` / `SPSS` software declarations identically across all 3 classes.
4. **Shortcut-Free Symmetric 3-Sentence Context Window**:
   - Constructed `[CTX_1] [SEP] [TARGET] [SEP] [CTX_2]` (`max_len = 320`) by sampling 2 non-adjacent sentences from the same `(pmcid, section, class)` identically across all 3 classes (eliminating adjacency/coherence shortcuts) plus **15% single-sentence dropout** for isolated-sentence robustness.
5. **Regularization & Calibration**:
   - Trained with `label_smoothing = 0.05`, cosine LR schedule, 0.25-epoch fine-grained checkpointing (`load_best_model_at_end` on `risk_auroc`), and post-hoc **Temperature Scaling** (`T = 0.9719`) saved in `calibration.json`.

---

## Quick Start (Thin-and-Light Laptop CPU or GPU)

### 1. Clone & Download Pretrained Weights (`v1.0.0` Release)

```bash
git clone https://github.com/maytaghshi-dev/q1-neuroveritas.git
cd q1-neuroveritas
pip install -r requirements.txt
```

Download `q1-neuroveritas-with-model.tar.gz` (~767 MB, containing the 830 MB FP16 `model.safetensors` weights) from the **[GitHub Releases (`v1.0.0`)](https://github.com/maytaghshi-dev/q1-neuroveritas/releases)** page and extract `model.safetensors` into `assets/style_critic_model/`:

```bash
# Or install directly as a self-contained agent skill:
tar -xzf q1-neuroveritas-with-model.tar.gz -C ~/.hermes/skills/research/
```

### 2. Run the Offline Neural Style Critic (`.md` or `.docx`)

Runs in **<1 second on GPU** and **~10–15 seconds on a thin-and-light laptop CPU** (<2 GB RAM):

```bash
python3 scripts/score_manuscript.py path/to/manuscript.md \
  --model-dir assets/style_critic_model \
  --json-out style_scores.json
```

### 3. Run the Unified De-AI + 10-Gate Publication Audit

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
├── SKILL.md                              # Agent skill specification (3-pass closed loop)
├── scripts/
│   ├── score_manuscript.py               # Offline DeBERTa-v3-large critic (3-sent window + T calibration)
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
    ├── config.json                       # DeBERTa-v3-large 3-class head config
    ├── calibration.json                  # Temperature scaling (T=0.9719) & context_window=3
    ├── eval_report.json                  # Full 200-paper held-out evaluation report
    ├── native_q1_bank.jsonl              # 2,000 Pre-ChatGPT Q1 native style anchor sentences
    ├── tokenizer.json / tokenizer_config.json
    └── model.safetensors                 # (Download from GitHub Releases v1.0.0, 830 MB FP16)
```

---

## 中文简介

**Q1-NeuroVeritas** 是一套面向临床与生物医学 SCI 一区稿件的**离线去 AI 味、母语润色与双门禁质检框架**：
- **自训 435M 神经文风裁判**（`DeBERTa-v3-large` FP16，轻薄本 CPU 10–15 秒离线扫完全文）：基于 2,000 篇 2018–2022（ChatGPT 出现前）纯血母语一区医学论文与 **六大主流 LLM 厂商（Qwen / MiMo / Gemini / DeepSeek / GPT / Claude Sonnet）** 均衡负样本训练，严格按论文级（`pmcid`）零泄漏切分；
- **200 篇未见测试论文实测**：3 句滑窗模式 **6 厂 AI AUROC = `0.9882`、综合风险 AUROC = `0.9683`、Macro-F1 = `0.8837`**；纯单句零上下文模式 **AI AUROC = `0.9510`、Risk AUROC = `0.9085`**，六大厂商单厂召回率全线 ≥ 80%；
- **大厨写 + 裁判验闭环**：绝不用小模型直接改写医学数据，而是由本地裁判精准揪出高风险 AI 腔/中式腔句子，搭配内置 2,000 句纯血一区母语样板库指导旗舰大模型定向精修，并内置完整 DeAI + 10 关双门禁审计脚本，开箱即用。

---

## License

MIT License. See [LICENSE](LICENSE) for details.
