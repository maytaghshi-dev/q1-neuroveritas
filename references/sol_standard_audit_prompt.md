# Standard Strictly Read-Only Sol (Codex) Pre-Submission Audit Prompt (AGY–Codex Dual Gate v2)

Use this template when invoking `codex exec -s read-only --skip-git-repo-check -C <SUBMISSION_DIR>` as the second independent verifier (**Gate 2: Codex/Sol**) after **AGY** completes `DeAI-academic-writing` (`deai_full_audit.py` + live API reference check). Save Sol's output to `sol_audit_report.md` and pass `--sol-report sol_audit_report.md` back to `deai_full_audit.py` to unlock the final Dual-Gate Pass.

---

```markdown
你正在对 `<SUBMISSION_DIR>` 执行 **投稿前独立双门禁终审（严格只读，严禁修改、新建或删除任何文件）**。请以顶刊（如 *BJA* / *Anesthesiology* / *Lancet* / *BMJ*）资深副主编与出版制作编辑的双重身份，逐项核查以下 7 个门禁（**首要执行 Gate H：标题与去工程黑话一票否决门禁**，以及 **Gate R：参考文献防幻觉核验门禁**），任何真实缺陷均须指出具体文件与行号：

0. **Gate H：各级标题与去工程黑话一票否决门禁（Heading & Jargon-Inflation Veto Gate）**：
   - 在报告最开头**逐条列出主稿全部 `# / ## / ###` 标题、表题与图题清单**；
   - 逐条审问：“如果这篇稿件投往目标临床期刊，副主编看到这个标题或措辞，会不会一眼觉得像工程师或 AI 硬拼出来的？”
   - 严查以下一票否决项：① 小标题冗长堆砌（>7 个实词）或连续连字符自造复合词（如 `dual-dimension vulnerability-exposure decomposition`、`non-circular raw-EEG silver standard`）；② 上游实验代码/ML 工程黑话泄漏进临床正文、标题或图轴标签（如 `gate/gating`、`gating cascade`、`measurement layer`、`fold allocation`、`pipeline`、`bottleneck`、`benchmark`、`Track A`、`Slot N`、蛇形变量名或反引号变量如 `` `u_i` `` / `ResNetUNet_TCN`）；③ 任何自造装饰性概念未用临床期刊标准短语替代。凡发现 1 处未清理，直接判 `Fail`。

1. **文稿定位、字数、亮点与语言语域（Prose & Register）**：
   - 核查标题页、摘要、正文、Highlights（若期刊限字数如 `≤ 85` 字符，逐条实测不含项目符号但含空格的长度）、Cover Letter 与中文镜像版本是否完全同步；
   - 核查摘要与正文是否残留非正式/口语动词（`cut`、`came from`、`beat`、`huge`、`pretty`、`really`、`vanished`、`lifted`、`stayed stable`、`kept` 等）或自我拆台/过度防御表达；
   - 核查 **临床医学惯用语与 AI 痕迹门禁（Biomedical Idiom & AI-Cliché Guard）**：排查 AI 高频套话（`reveal`、`establish`、`highlight the need for`、`grounds the`、`track(ed) with`、`yield`/`yielded`、`via`）、正文长破折号（`---`/`—`）、连续重复 `We` 开头或超长分号链，以及不地道临床医学英语；
   - 核查核心结果数值在摘要、正文、表格、图注、附表、Cover Letter 之间是否 100% 一致。

2. **Gate R：参考文献防幻觉核验门禁（Mandatory Anti-Hallucination Reference Gate）**：
   - **R1｜1-to-1 引用完整度**：核查主稿与补充材料全部文内引用与参考文献列表是否严格 1-to-1 对应，确认**零未定义引用、零孤立未引文献、零重复编号**；
   - **R2｜跨文件书目逐字一致性**：核对主稿与补充材料共用文献的标题、作者顺序、期刊缩写、年份、卷期、页码与 DOI 是否完全一致；
   - **R3｜真伪、DOI/PMID 合法性与 API 回执交叉复核**：交叉审计 AGY 留存的实时 API 验证回执（如 `verified_references.json`），核对每条记录的回执标题、第一作者、年份、卷期页码与稿件列表逐条吻合；
   - **R4｜主张-文献主题对齐（Anti-Misattribution）**：抽检关键方法学/机制/数据来源句与其所引文献真实标题/主题是否匹配，严防张冠李戴。

3. **图表视觉、三线表与图注闭环**：
   - 检查全部主图、附图、表题与图注：轴标、图例、置信区间清晰无重叠；表格遵循纯三线表（无底纹阴影、无纵线与冗余横线）；所有补充表/附图在正文均有引用。

4. **全包元数据零痕迹（Zero-Trace Metadata）**：
   - 核查全部图档（PDF/PNG/SVG/EPS）与文档（DOCX/PDF）：确认无 `Ghostscript`、`%%Invocation`、`%%Creator`（EPS）、`pypdf`、`matplotlib`、`python-docx`、`LibreOffice` 或 AI 工具痕迹。

5. **PDF 编译与页面渲染完整性**：
   - 确认所有最终 PDF 逐页渲染无报错、无 `??`/未定义引用、无正文越界溢出或原始 LaTeX 残留。

6. **校验和闭环**：
   - 实测 `LC_ALL=C sha256sum -c CHECKSUMS.sha256` 全部 `OK`。

请输出清晰、精炼的 **简体中文终审报告**，明确包含 **Gate H 标题逐条清单与审查意见**，并在文末给出唯一明确结论：**All Pass** / **Pass with Minor Comments** / **Fail**。
```
