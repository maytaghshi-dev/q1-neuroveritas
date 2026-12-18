<div align="center">

# Q1-NeuroVeritas

**面向医学与生物医学 SCI 一区稿件的离线神经文风裁判、去 AI 味引擎与 10 关双门禁质检框架**

**[English](README.md)** | **简体中文**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![底座模型](https://img.shields.io/badge/Backbone-DeBERTa--v3--large%20(435M%20FP16)-blueviolet)](assets/style_critic_model/config.json)
[![六厂 AI AUROC](https://img.shields.io/badge/6--Vendor%20AI%20AUROC-0.9882-brightgreen)](assets/style_critic_model/eval_report.json)
[![综合风险 AUROC](https://img.shields.io/badge/Risk%20AUROC-0.9683-brightgreen)](assets/style_critic_model/eval_report.json)
[![轻薄本离线](https://img.shields.io/badge/Inference-轻薄本CPU%2015秒离线-orange)](#快速上手)

</div>

---

<p align="center">
  <img src="graphical_abstract.png" alt="Q1-NeuroVeritas Graphical Abstract" width="100%" />
</p>

> **告别动辄数百至数千元一篇的商业润色，也告别盲信大模型“自以为改好了”的满篇 AI 味。**
>
> **Q1-NeuroVeritas** 将一颗 **435M 自训校准版双向神经文风裁判**（基于 2,000 篇大模型普及前纯血一区临床论文 + 六大主流模型家族训练）、一套 **10 关全自动投稿门禁审计器**、一个 **2,000 句纯血一区母语样板库** 以及 **Best-of-N 自动择优回滚器** 深度整合，在普通轻薄本 CPU 上即可完全离线、零 API 费运行。

---

## 核心设计理念：大厨写 + 裁判验（绝不让小模型代写）

直接拿小模型改写医学论文风险极高（容易改错统计量、`P` 值或临床方向）；而直接让大模型盲改又极易满篇 AI 套话或越改越僵硬。

**Q1-NeuroVeritas 采用严格分离的“三遍诊断闭环”：**
1. **动笔精修（旗舰大模型）**：锁定全部数字、置信区间与临床方向 100% 不飘，锚定内置 **2,000 句 2018–2022 纯血一区母语样板库** 对齐顶刊语域；
2. **Gate 1 规则门禁（`scripts/deai_full_audit.py`）**：自动核查散文呼吸感、去 AI 套话、术语锁、纯三线表 XML、盲审图注、1-to-1 文献核验与文件元数据零痕迹；
3. **Gate 2 神经裁判 + 自动防回潮回滚（`scripts/score_manuscript.py` + `scripts/select_best_rewrites.py`）**：
   - 本地 435M 裁判按 **3 句滑窗 + 温度校准（`T = 0.9719`）** 逐句输出母语 / AI 味 / 中式腔概率；
   - 按病因分流改写处方（`HIGH_AI` 禁套话、拉开长短句；`HIGH_NON_NATIVE` 修硬译介词与冠词并附同章节一区母语样板）；
   - **最多 3 轮 Best-of-N Argmax 回滚**：统一对 `Round 0 原句 + Round 1/2/3` 打分，**自动采用母语分最高且无 AI 回潮的那一轮、舍弃其余两轮**；若三轮均回潮则自动回滚保留原句。

---

## 200 篇未见测试论文实测战报（零论文重叠、零句子重叠）

全部评估严格按论文级（`pmcid`）80/10/10 切分（**1,600 训练 / 200 验证 / 200 测试**），训练集与测试集**论文重叠 = 0、句子重叠 = 0**。

<p align="center">
  <img src="roc_auc_logos.png" alt="Q1-NeuroVeritas 200 篇未见论文 ROC/AUC 曲线与六大 AI 语料来源" width="78%" />
</p>

### 双口径测试对比（200 篇未见测试论文 / 6,517 句）

| 测试口径 | Macro-F1 | 综合风险 AUROC (`1 - p_native`) | 六厂 AI AUROC | Test NLL |
|---|---:|---:|---:|---:|
| **v4 默认（3 句滑窗上下文）** | **0.8837** | **0.9683** | **0.9882** | **0.3057** |
| **v4 纯单句零上下文（硬刚自证）** | **0.7903** | **0.9085** | **0.9510** | — |
| *旧版 v2 基线（单句、4 厂、未清洗）* | *0.7486* | *0.8753* | *0.9221* | *1.607* |

### 六大主流模型家族未见论文召回率（全线 ≥ 80%）

| 模型家族 | 未见论文召回率 | 命中 / 总数 |
|---|---:|---:|
| **Alibaba Qwen (`Qwen3-4B-Instruct`)** | **95.9%** | 306 / 319 |
| **Xiaomi MiMo (`mimo-v2.6`)** | **93.8%** | 873 / 931 |
| **Google Gemini (`gemini-3.5-flash-lite`)** | **92.6%** | 338 / 365 |
| **DeepSeek (`deepseek-chat`)** | **91.0%** | 151 / 166 |
| **OpenAI GPT (`gpt-6.1-terra`)** | **82.6%** | 213 / 258 |
| **Anthropic Claude (`claude-sonnet-5.5`)** | **80.6%** | 58 / 72 |

---

## 研发核心方法论（防泄漏与砸穿噪声天花板）

1. **纯血一区母语正样本（2018–2022，大模型普及前）**：
   - 从 NCBI PMC 批量抓取 **35 本临床/麻醉/重症一区期刊** OA XML，硬控发表年份 **2018–2022**，且**第一作者与末位/通讯作者必须均位于母语英语国家机构**。
2. **同主题硬负样本（堵死药名/病种捷径）**：
   - AI 负样本（6 大主流模型家族）与中式翻译腔负样本均绑定原论文 `pmcid` 同主题生成，模型无法靠药名或学科词偷懒作弊。
3. **砸穿不可约噪声天花板（$L_\infty$）**：
   - **清洗 27.5%（8,987 句）偷懒假 AI 句**：剔除与原句词级 Jaccard 重合度 > 0.85（实际改动 < 15%）的伪改写；
   - **三类同步剔除零风格样板句**：过滤纯伦理审批、注册号及纯 `P < 0.05` / 统计软件声明。
4. **对称 3 句滑窗上下文 + 校准**：
   - 三类统一按同 `(pmcid, section, class)` 构造非邻接 3 句窗 `[CTX_1] [SEP] [TARGET] [SEP] [CTX_2]`（`max_len=320`，零邻接捷径），配合 **15% 单句 dropout**、`label_smoothing=0.05`、余弦退火、每 0.25 轮精扫拐点及验证集 **Temperature Scaling（`T = 0.9719`）**。

---

## 快速上手（轻薄本 CPU / GPU 通用）

### 1. 克隆仓库并下载预训练权重包（`v1.0.0` Release）

```bash
git clone https://github.com/maytaghshi-dev/q1-neuroveritas.git
cd q1-neuroveritas
pip install -r requirements.txt
```

前往 **[GitHub Releases (`v1.0.0`)](https://github.com/maytaghshi-dev/q1-neuroveritas/releases/tag/v1.0.0)** 下载完整离线包 `q1-neuroveritas-with-model.tar.gz`（**767 MB**，解压 839 MB，内置 830 MB FP16 权重）：

```bash
gh release download v1.0.0 -R maytaghshi-dev/q1-neuroveritas -p q1-neuroveritas-with-model.tar.gz
tar -xzf q1-neuroveritas-with-model.tar.gz -C ~/.hermes/skills/research/
```

### 2. 离线神经文风扫描（支持 `.md` / `.docx`）

GPU < 1 秒，普通轻薄本 CPU 约 **10–15 秒**扫完全文（内存 < 2 GB）：

```bash
python3 scripts/score_manuscript.py path/to/manuscript.md \
  --model-dir assets/style_critic_model \
  --json-out style_scores.json
```

### 3. 多轮改写自动择优回滚（Best-of-N Argmax Rollback）

```bash
python3 scripts/select_best_rewrites.py candidates.json \
  --model-dir assets/style_critic_model \
  --out-json winners.json
```

### 4. 一键运行 De-AI + 10 关双门禁审计

```bash
python3 scripts/deai_full_audit.py \
  --ms path/to/manuscript.md \
  --supp path/to/supplement.md \
  --cover path/to/cover_letter.md \
  --sub-dir path/to/submission_dir
```

---

## 中文信息图速览

<p align="center">
  <img src="xhs_poster_cn.png" alt="Q1-NeuroVeritas 中文信息图" width="62%" />
</p>

---

## 开源协议

MIT License，详见 [LICENSE](LICENSE)。
