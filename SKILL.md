---
name: q1-neuroveritas
description: Use when polishing papers. De-AI, 5-pass QC & audit.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [academic-writing, de-ai, polishing, peer-review, dual-gate, five-pass-review]
    related_skills: [humanizer, codex, cursor-agent]
---

# Q1-NeuroVeritas (大融通全流程顶刊发表质检与去 AI 润色引擎)

> **大融通定位**：本 Skill 完整融合了历史成熟规范 `DeAI-academic-writing`、`manuscript-humanize`、`lieflat-less-ai-tone`、本地轻量判别式小模型裁判（`DeBERTa-v3-large` 435M FP16 v4）以及最新落地的**“五遍过稿自查法”**与**“数字极性守恒守卫”**。  
> 目标：使医学与科学稿件在语言、结构、图表、数据一致性及文件元数据上，完全达到国际顶刊（*Lancet / NEJM / BJA / Anesthesiology*）资深临床科学家与母语编委独立撰写与排版的发表水准——**零 AI 虚浮腔调、零三线表阴影破绽、零图文数据脱节、零幽灵引文、零文件生成软件指纹**。

**核心工作红线（Core Scope Rule）**：
- 严禁向作者索要新的湿实验、额外消融或额外随机种子，一切以语言规范、逻辑结构、证据自洽与排版合规为边界。
- 严禁擅自捏造统计数据、伦理审批号或参考文献；严禁篡改已锁定的原始客观事实。

---

## 一、全局操作纪律（三大先验铁律）

1. **论文是发布会，不是实验流水账（Product-Launch Framing, Not a Lab Work-Log）**：
   - 绝不按时间顺序记叙“我们做了什么、试了什么、什么失败了”；全文叙事紧扣最强核心主张展开。
   - 摘要与引言开头开门见山：**临床痛点（Problem） $\to$ 知识空白（Gap） $\to$ 解决方案（Approach） $\to$ 最硬证据（Hardest Evidence）**。
   - 严禁任何自损贬低句式（`unfortunately`, `disappointingly`, `still lags behind`; 中文“遗憾的是 / 仍明显落后 / 效果有限”）。不在结论中无端背刺自己的核心论点。
   - **实验主张对齐（Claim-to-Evidence Matrix）**：摘要、引言与结论中的每一句关键主张，必须在正文表、图或核验数据中找到唯一确证源头。
2. **修改举证责任（Evidence-Burden Change-Request Discipline）**：
   - 在已有成熟清稿基础上修改时，任何实质性改动必须满足四要素：(a) 现有表述何处有瑕疵；(b) 不改是否会导致误导或学术失真；(c) 最小必要修改建议；(d) 联动核查是否影响摘要、正文、附录、投稿信或核对表，杜绝“按下葫芦浮起瓢”。
3. **“先写后修”两阶段工作流（Sequential Pipeline）**：
   - 第一阶段确立逻辑脊梁（Toulmin 论证骨架、因果动词标定、统一术语台账 `term_ledger.json`）；
   - 第二阶段（本 Skill 核心）接管开展宏观定位、图表自洽、数据极性守恒、引文闭环、去 AI 味及双门禁终审。

---

## 二、核心反失败十四条铁律（Core Anti-Failure Rules）

1. **单一真实事实源（Single Source of Truth，防源码与成品脱节）**：
   - 绝不在修改生成的 `.docx` 上手动涂抹。每一次修订必须严格流转：`源码构建脚本 -> rebuild 重新生成 docx/pdf -> export 导出 audit markdown -> checksum 哈希校验`。严禁在补丁脚本中跨两个文件复用同一 `Path` 变量以防意外踩踏覆写。
2. **尊重作者锁定主张（Respect Author-Locked Claims）**：
   - 绝不改动已与作者敲定的锁定表述（如前瞻性注册措辞、已定稿的 GRADE 评级、原始通讯截图等）。若静态检查器报错（如 PROSPERO 句括号内分号），保留原句并在审计报告中明确列为已签核特例。
3. **反过度防御与防杠剪刀（Anti-Defensive & Scissor Test）**：
   - 详尽的数据审计流水放回复信与补充材料，正文主线坚决干脆利落。封杀自贬标签（`fragility of the evidence`、`temper clinical enthusiasm`）。
   - 剪刀测试：若一句话的存在纯粹是为了防杠而非推进论证，坚决删除；但**绝不能误删承重逻辑桥梁**与核心论证凭据。
4. **反过度纠偏与术语锁定（No Reverse Over-Correction & Term Lock）**：
   - 剔除 AI 套话时，绝不引入轻佻新闻俚语（`cut`, `beat`, `came from`, `stayed stable`）；严格执行“一概念一词（One Concept, One Term）”，严禁同义词乱跳。
5. **去工程黑话（Context Isolation）**：
   - 严禁任何上游代码或机器学习词汇（`pipeline`, `gating`, `Track A`, snake_case）泄漏进临床正文或标题。三级标题（`###`）实词不超过 7 个。
6. **双门禁异构兜底（Heterogeneous Fallback for Gate 2）**：
   - Gate 2 独立只读终审必须使用全新独立会话与异构模型（如 `codex exec -m gpt-6.2-sol -s read-only`）。若遇配额或网络阻断，切换独立异构模型按同一提示词执行，如实记录审核员身份。
7. **跨文件主张同步（Cross-Artifact Claim Sync）**：
   - 正文修改任何事实主张、方案偏离、数据或依据，必须同步检索并更新至所有关联文件（清稿、补充材料 SDM、回复信、表格、附信），杜绝正文改了附录没改。
8. **批量修改前先出计划审核（Plan Review Before Batch Execution）**：
   - 涉及方法、注册、统计或作者锁定句的批量改动前，先输出包含新旧原句对比的修改计划，交独立只读评审把关后再落地。
9. **凭产物 mtime 验真，不信管道假退出码（Verify Rebuild Chains by Artifacts）**：
   - 包装脚本未设 `set -e` 时可能中途断言失败，但管道 `cmd | tail` 仍返回 0。必须通过捕获无管道退出码（`EC=$?`）并核查下游导出文件（如 `manuscript.md`）修改时间确实晚于源码修改，确认真实成功。区分事实断言（必须修正数据）与设计带宽（合理调整上限）。
10. **Sol 签字契约合规（Dual-Gate Sign-Off Contract）**：
    - 自动化门禁脚本（`deai_full_audit.py`）硬性检验独立报告中包含显式 `## Gate H`（标题与术语审查）以及 `All Pass` 或 `Pass with Minor Comments` 终局裁决行。
11. **确定性区域语言环境（Deterministic Locale & Checksums）**：
    - 运行哈希校验一律加环境变量 `LC_ALL=C sha256sum -c CHECKSUMS.sha256`，防范中文语言环境下因输出“`: 成功`”而非“`: OK`”导致脚本误报全盘失败。
12. **零碰触辅助包隔离（Zero-Touch Auxiliary Package Isolation）**：
    - 制作翻译包或中文审核包时，严格在独立目录（`deliverables_CN/`）下生成，并同步输出 `.md` 与 `.docx`，附带原矢量图件，完成后重测英文主包哈希，确保字节级零污染。
13. **数字与极性守恒守卫（Numeric & Polarity Conservation Over Blind Freezing）**：
    - 绝不死板死锁所有带数字的句子。段落内数据堆砌过密、毫无呼吸感同样是拙劣 AI 文的破绽。允许并鼓励拆解长句、重塑节奏（“先下临床定论，再跟统计数据”）。
    - **但所有改写必须通过自动化守恒守卫**（`scripts/check_numeric_conservation.py`）：改写前后所有数值、百分比、样本量、单位、置信区间及临床极性方向（`reduced / higher / uncertain / no difference`）必须 100% 守恒，漏数或极性反转直接一票否决。
14. **学科自然基线认知（Discipline Natural Baseline vs. Goodhart Zero-Chasing）**：
    - 实测证明：2018–2022 纯血母语中科院一区医学文献天然具备 ~10% 的 AI 假阳性率（$P_{\text{AI}} > 0.5$）与约 0.60 的平均母语分。**严禁把“高危句清零”当作硬指标**，盲目刷 0 只会逼模型摧毁严密的学术医学句法。只要文章压入学科自然基线、清除了恶性模板套话即刻收兵。
15. **小模型双锚点基线打分铁律（Dual-Anchor Baseline-to-Perfect Scoring for Small Models）**：
    - **严禁无锚点绝对打分**：小模型（7B/8B/14B、Gemini Flash、DeBERTa）当裁判打分时，若直接打 0~1 分必然导致分数严重通胀（全挤在 0.85~0.95）或无序漂移。
    - **绝不盲目重训**：打分漂移不是模型参数笨，而是缺乏刻度尺。严禁为了打分去搞 SFT/LoRA 微调（高成本标注且极易过拟合/灾难性遗忘）。
    - **双锚点相对推进度**：打分统一转换为“相对增益刻度” $\text{Score} = (\text{当前} - \text{基线}) / (\text{完美} - \text{基线})$。
      - 锚定 0.0 分（基线）：常规未优化产物/及格线，零实质增量不给分；
      - 锚定 1.0 分（完美）：顶级专家金标准、逻辑细节无死角；
    - **强制两步差值思考（Differential CoT）**：打分前强制模型依次输出：(a) 相比基线多了什么实质突破；(b) 相比完美还欠缺什么关键要素；最后才出数值；
    - **四档物理阶梯锁定**：`0.0~0.2` 原地踏步，`0.3~0.5` 初级突破，`0.6~0.8` 高度逼近，`0.9~1.0` 金标准。详见 `references/dual-anchor-scoring-rubric.md`。

---

## 三、五遍过稿自查法（Five-Pass Pre-Submission Protocol）

> **检查顺序铁律：先结构、再内容、最后格式**。绝不在未定稿前花时间排版，防止删改图表导致排版返工。（详细操作清单见 `references/pre-submission-five-pass-checklist.md`）。

```
[第 1 遍·宏观结构] ──> [第 2 遍·图表自洽] ──> [第 3 遍·数字与极性] ──> [第 4 遍·引文闭环] ──> [第 5 遍·语言阻滞点]
      │                     │                     │                     │                     │
   位置与归属            独立可读三线表          100% 三角互验与呼吸感       双向检索无断号          自然基线与去AI味
```

### 第一遍·只看结构定位（Structure & Placement）
- 不动字句，只查位置归属：
  - **摘要**：五句话骨架（背景/方法/主要发现/临床结论/关键词），必须含核心样本量与主效应值；
  - **引言**：背景 $\to$ 矛盾 $\to$ PICO 明确，严禁剧透结论；
  - **方法**：设计透明、数据库时限、真实性工具（INSPECT-SR）、统计模型可重复；
  - **结果**：**只报客观事实，绝不夹杂推论或解释**；
  - **讨论**：机制剖析、临床异同、真实局限性，**绝不复读结果流水账**；
  - **结论**：提炼最核心启示，**绝不照抄摘要**。

### 第二遍·只看图表自洽（Figures & Tables Self-Sufficiency）
- 遮住正文，独立审阅图表：
  - **盲测检查（Blindfold Check）**：不看正文能否读懂图表全部轴系、分组、样本量及显著性标记；
  - **严格纯三线表（Pure Three-Line Tables）**：顶底线 `1.5 pt`，栏目线 `0.75 pt`，零竖线，**绝对禁止 `<w:shd>` 阴影底纹**；每列带量纲单位，表注定义全部首字母缩写；
  - **图件规格**：矢量 PDF/EPS，分辨率 $\ge 300$ dpi，坐标轴物理量纲完备，图题在下，表题在上。

### 第三遍·只看数字一致性与呼吸感（Numbers & Breathing Rhythm）
- 全文正则全局扫 `%`、`±`、`P =`、`P <`、`OR`、`RR`、`MD`、`CI`、`n =`、`N =`：
  - **四维三角核查**：摘要数字 $\leftrightarrow$ 正文结果 $\leftrightarrow$ 表格数值 $\leftrightarrow$ 森林图/插图，100% 吻合；
  - **呼吸感重塑（Breathing Room）**：识别单句 $\ge 4$ 个统计量或连续嵌套括号的窒息长句，拆为节奏短句；
  - **硬守卫把关**：调用 `python3 scripts/check_numeric_conservation.py --orig "..." --cand "..."` 确保数值与极性零失真。

### 第四遍·只看参考文献与引文闭环（References & Registry Loop）
- 引文双向审查：
  - **双向 1 对 1**：正文所引文末必有，文末所列正文必引；
  - **首次引用单调递增**：文内首次出现顺序严格 `[1]` 到 `[N]`，绝无乱序、跳号或断号；
  - **标点闭环**：排查上标引文后的漏句号或多余双句号（`et al.^[N] Word` 漏句号或 `et al.[N].` 双句号）；
  - **近五年文献把关**：核查近五年行业标志性试验与指南无遗漏。

### 第五遍·才读语言呼吸感与阻滞点（Language Cadence & Friction Points）
- 从头到尾连贯通读，标出“需要回头看才能读懂”的卡顿点；
- 运行确定性门禁与本地动作对偶 SLM 裁判（`DeBERTa-v3-large` 435M FP16 v4，71,157 样本 Epoch 2.5 拐点锁死模型）：
  ```bash
  python3 scripts/score_manuscript.py /abs/path/manuscript.md \
    --ckpt /mnt/hdd3/research/q1_neurov_jepa_suite/checkpoints/task4_action_anchored_critic_best.pt \
    --top-k 20 \
    --json-out /abs/path/action_critic_report.json
  ```
- **六大确定性外科修改动作（Action-Guided Surgical Prescriptions）**：
  模型逐句输出 `[Calibrated_Defect_Score, Surgical_Action, Action_Confidence]`，杜绝大模型“瞎猜盲改”：
  1. `ACTION_KEEP`: 原文纯净 Q1 表达，强制放行，严禁换词扩写；
  2. `ACTION_STRIP_FLUFF`: 假大空副词连词堆叠（*furthermore, it is pivotal to highlight*），强制剔除虚词，保留主干；
  3. `ACTION_SPLIT_SENTENCE`: 复合从句过度嵌套（窒息句），在连词处一分为二拆为双短句；
  4. `ACTION_ACTIVE_VOICE`: 官僚被动语态死锁（*was carefully performed by our team*），强制以第一人称复数主动语态重构（*We performed...*）；
  5. `ACTION_NUMERIC_CONSERVE`: 数值浮夸或统计量缺失，强制核对点估计与 95% CI；
  6. `ACTION_PATHOPHYS_DOWN`: 空泛手挥机制（*via unspecified pathways*），强制下沉到具体的受体或分子信号通路。
- **改后即验闭环门禁（Closed-Loop Action Verification）**：改写后句子必须再次过审，唯有动作标签变为 `ACTION_KEEP` 且缺陷分归零（Score=0.00），才准合入手稿！
- 中文成稿（$\ge 500$ 字）执行 `python3 scripts/lieflat/detect.py`；
- **独立 7-Gate 双门禁终审**：按 `references/sol_standard_audit_prompt.md` 执行只读评审，产生包含 `## Gate H` 与 `All Pass / Pass with Minor Comments` 的终审报告。

---

## 四、修回提交前最终清单（Pre-Flight Checklist）与审稿心态

| 检查大项 | 具体核对要点 | 交付验收标准 |
|---|---|---|
| **排版规格** | 目标期刊模板、连续行号（Line Numbers）、页码 | 字体字号严格统一，词数符合范围 |
| **图件表格** | 300+ dpi，三线表无竖线底纹，量纲缩写全覆盖 | 独立可读性通过，正文引用与图表编号 100% 对应 |
| **附属文件** | 定制 Cover Letter、数据共享声明、利益冲突、伦理批件 | Cover Letter 明确说明为何契合该刊定位 |
| **修回格式** | 清稿（Clean）与标色修改稿（Marked Manuscript） | 红色删除线 + 黄色高亮；**绝对不用 Word 追踪修订 XML 标签** |
| **审稿心态** | 逐条回复信（Point-by-point Response Letter） | 能改立改；不能改的摆出先验方案（PROSPERO）或权威指南礼貌论证 |

---

## 五、商业润色边界与公开仓库发布规范

1. **商业机构回避原则**：只有当期刊主编明确强制要求上传第三方商业润色机构证明（Certificate of Editing）时才考虑付费商业润色；否则本 Skill 的五遍过稿自查 + 真实透明的 AI 使用声明完全符合绝大多数顶刊投稿规范。
2. **开源发布与宣发合规**：
   - 公开文案与宣传材料（如 GitHub / 小红书 / 微信公众号）中，**严禁提及具体商业润色公司名称**（统一泛称为“传统商业润色机构”），杜绝不正当竞争或商誉纠纷风险；
   - 提及大模型时采用中性家族名（如 `Claude`、`GPT`、`Gemini`）；
   - 提供中英双语文档（`README.md` 与 `README_CN.md`）；
   - 推送至公开仓库前，彻底排查并清除所有个人物理路径、API 密钥、Token 及未发表稿件隐私信息。大于 100 MB 权重文件通过 GitHub Releases 分发，不塞进 git 历史。
