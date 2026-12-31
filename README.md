# jd-insight：大模型时代网络工程 / 网络安全招聘 JD 分析

作者：吕俊熙（202408060134）

《开源人工智能》课程作业仓库。目标是用**本地开源大模型**完成：

1. 采集/清洗/脱敏不少于 200 条公开网工、网安 JD；
2. 用 Qwen（Ollama 本地部署）做技能抽取；
3. 人工标注 60 条，计算 Precision / Recall / F1，并与正则 baseline 对比；
4. 做技能统计、共现聚类、误差分析；
5. 形成目标岗位画像、标准映射和分阶段学习路径；
6. 生成可视化、报告与可复现开源仓库。

> 当前仓库已完成 **300 条中文网络/安全 JD** 的清洗、60 条人工标注、300 条 Qwen 抽取、正则 baseline、评估、可视化和报告初稿。数据来源：Bingapplier/china-ai-jobs（CC-BY-4.0，2026-09-26 快照）。

## 结果摘要

- 最终数据：300 条脱敏 JD；
- 人工标注：60 条；
- Qwen2.5-7B：Micro F1 = 0.522，Macro F1 = 0.504；
- 正则 baseline：Micro F1 = 0.953，Macro F1 = 0.943；
- 说明：在封闭 20 技能词表 + “明确提及”标注口径下，正则 baseline 明显优于 Qwen；Qwen 主要问题是过度抽取和漏抽隐含技能；
- 样本中 AI/LLM 相关 JD 占 92.3%（Qwen 判定），AI 安全岗位约占 40%；
- 目标岗位：网络安全工程师（AI 安全 / 大模型安全方向）。

详细报告：

- [分析报告](reports/analysis_report.md)
- [目标岗位画像](reports/position_profile.md)
- [学习路径与作品集](reports/learning_path.md)
- [评估结果](reports/metrics/eval_summary.md)
- [统计摘要](reports/metrics/analysis_summary.md)

---

## 1. 环境

建议 Python 3.10+。Windows PowerShell：

```powershell
cd jd-insight
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -r requirements.txt
```

安装 Ollama 后拉取模型（具体 tag 以 `ollama list` 为准）：

```powershell
ollama pull qwen2.5:7b
```

检查环境：

```powershell
python run.py check
```

如果 `ollama` 命令找不到，先启动 Ollama 桌面端，或单独运行 `ollama serve`。

如果 `ollama.com` 官网下载很慢，可以使用项目自带脚本从官方 GitHub release 下载较小安装包（默认 v0.5.7，约 745 MB，支持断点续传和 SHA-256 校验）：

```powershell
python download_ollama.py
# 或指定版本/路径
python download_ollama.py --version v0.6.8
python download_ollama.py --version v0.5.7 --out "$env:USERPROFILE\Downloads\OllamaSetup.exe"
```

下载后双击运行安装包，重新打开终端，再执行 `ollama pull qwen2.5:7b`。如果模型下载也很慢，可以先改用较小的 `qwen2.5:3b` 跑通流程。

如果安装时报 `Setup was unable to create the directory ...\Temp\is-xxxx.tmp` / `Error 5: 拒绝访问`，可以运行项目里的 `install_ollama.bat`（建议右键“以管理员身份运行”）。它会临时把 `TEMP/TMP` 指向项目内的 `.ollama_tmp` 目录，绕过系统 Temp 被拦截的问题。

---

## 2. 三种运行方式

在本目录下执行：

```powershell
# 方式 A：分步执行
python run.py prepare
python run.py annotation --n 60
# 手工填写 data/annotations/gold.csv 之后：
python run.py extract
python run.py regex
python run.py evaluate
python run.py analyze

# 方式 B：Makefile（需安装 make）
make prepare
make annotation
make extract
make regex
make evaluate
make analyze
```

---

## 3. 当前数据（已准备）

仓库已经准备好 300 条中文网络/安全 JD：

- 来源：Bingapplier/china-ai-jobs（China AI Jobs Tracker），CC-BY-4.0，2026-09-26 快照；
- 筛选：active 社招/校招，标题含网络/安全角色词，排除物理安全、物流网络、产品/项目经理等非技术岗位；
- 分层：网络工程 36 条 + AI 安全 132 条 + 其他安全 132 条；
- 原始筛选结果：`data/raw/china_ai_jobs_security_300.jsonl`（不提交 Git）；
- 清洗结果：`data/processed/jd_clean.jsonl`（可提交）；
- 详细来源、筛选规则、许可与局限：见 [SOURCES.md](docs/SOURCES.md) 和 `reports/metrics/data_source_manifest.json`。

如果要把数据换成其他来源，把 220 条左右原始 JD 放到 `data/raw/`，支持：

- `.jsonl`：每行一个 JSON 对象；
- `.json`：数组，或 `{"records": [...]}`；
- `.csv`：推荐使用 `data/templates/jd_template.csv` 的列名。

最小字段：

```text
job_title, company, city, salary_text, experience_text, education,
description, requirements, source_url, collected_at
```

说明：

- `company` 只用于生成不可逆的 `company_id`，清洗后会替换文本中的公司名；
- `source_url` 只保留域名到 `source_domain`，公开版不保留完整 URL；
- 没有 `job_title` 时，至少提供 `description` 或 `requirements`；
- 建议 220 条起采，清洗后保留 200+。

重新清洗当前数据：

```powershell
python run.py prepare
```

输出：

- `data/processed/jd_clean.jsonl`（最终脱敏数据）
- `data/processed/jd_clean.csv`（便于 Excel 查看）
- `reports/metrics/cleaning_funnel.json`（清洗漏斗）

---

## 4. 人工标注

生成 60 条标注模板：

```powershell
python run.py annotation --n 60 --seed 42
```

会生成：

- `data/annotations/annotation_template.csv`（原始模板）
- `data/annotations/gold.csv`（直接编辑这个文件）
- `data/annotations/sample_ids.json`（抽样 ID，保证可复现）

填写 `gold.csv`：

- `job_family`：填岗位类别；
- `ai_related`：填 1/0；
- 20 个技能列：出现填 1，不出现填 0；
- `notes`：可选，记录拿不准的案例。

详细规则见 `docs/annotation_guideline.md`。

> 不要把模型输出直接当金标。可以先用模型预填，但必须人工逐条复核并在报告中说明。

---

## 5. 模型抽取与正则基线

运行 Qwen：

```powershell
python run.py extract --model qwen2.5:7b
```

默认输出 `data/predictions/qwen.jsonl`，并对全部清洗后 JD 运行。结果会缓存到 `data/cache/llm/`，中断后可以继续。若想换模型：

```powershell
python run.py extract --model llama3.1:8b --method llama --out data/predictions/llama.jsonl
```

运行正则基线：

```powershell
python run.py regex
```

输出 `data/predictions/regex.jsonl`。

---

## 6. 评估

```powershell
python run.py evaluate
```

输出：

- `reports/metrics/eval_summary.csv` / `.md`：micro/macro P/R/F1、置信区间、岗位类别准确率、AI 相关 F1；
- `reports/metrics/per_skill_metrics.csv`：逐技能指标；
- `reports/metrics/errors_qwen.csv` / `errors_regex.csv`：错误样本清单，含 `error_category` 空列，供人工分类；
- `reports/metrics/error_categories.csv`：误差分类汇总模板，填写 `count` 后 `analyze` 会自动画图。

建议至少拿 30 个错误样本做人工分类，填入 `error_categories.csv`。

---

## 7. 统计、聚类与图表

```powershell
python run.py analyze
```

> 如果暂时没有跑 Qwen，可用正则预测预览：`python run.py analyze --pred data/predictions/regex.jsonl`。当前数据源没有薪资字段，`salary_by_family.csv` 可能为空。

输出：

- `reports/metrics/skill_frequency.csv`
- `reports/metrics/skill_by_family.csv`
- `reports/metrics/skill_cooccurrence.csv`
- `reports/metrics/skill_jaccard.csv`
- `reports/metrics/skill_clusters.csv`
- `reports/metrics/ai_related_rate.csv`
- `reports/metrics/salary_by_family.csv`
- `reports/metrics/city_distribution.csv`
- `reports/metrics/analysis_summary.md`
- `reports/figures/fig1_cleaning_steps.png`
- `reports/figures/fig2_top_skills.png`
- `reports/figures/fig3_skill_dendrogram.png`
- `reports/figures/fig4_skill_cooccurrence.png`
- `reports/figures/fig5_family_skill_heatmap.png`
- `reports/figures/fig6_ai_related_rate.png`
- `reports/figures/fig7_method_comparison.png`
- 如填写了 `error_categories.csv`：`reports/figures/fig8_error_categories.png`

---

## 8. 报告与岗位画像

报告模板：

- `reports/analysis_report.md`
- `reports/position_profile.md`
- `reports/learning_path.md`

填写时优先引用：

- `reports/metrics/eval_summary.md`
- `reports/metrics/analysis_summary.md`
- `reports/figures/*.png`
- 标准：OWASP LLM Top 10 (2025)、NIST CSF 2.0、NIST AI RMF / AI 600-1、NIST SP 800-61r3、等保 2.0。

---

## 9. 合规提醒

- 采集前查看目标站点 `robots.txt` 和用户协议；禁止爬取就换公开数据集或手工采集；
- 不绕过登录、验证码、付费墙；限速、不并发、明确 User-Agent；
- 不采集招聘者个人联系方式；
- 公开仓库建议只放脱敏后的结构化数据和短摘录，不发布完整原始 JD；
- 所有来源、采集日期、许可、脱敏规则写入 `docs/COMPLIANCE.md` 和 `docs/data_card.md`。

---

## 10. 目录结构

```text
jd-insight/
├── README.md
├── LICENSE
├── requirements.txt
├── Makefile
├── run.py
├── download_ollama.py
├── config/
│   ├── app.json
│   └── skills.json
├── prompts/
│   └── extract_v1.txt
├── data/
│   ├── raw/                  # 原始采集，.gitignore 默认忽略
│   ├── processed/            # jd_clean.jsonl / csv
│   ├── annotations/          # gold.csv
│   ├── predictions/          # qwen.jsonl / regex.jsonl
│   ├── cache/                # LLM 缓存，.gitignore 默认忽略
│   └── templates/
├── src/
│   ├── select_china_ai_jobs.py
│   ├── prepare_data.py
│   ├── annotation.py
│   ├── extract_llm.py
│   ├── regex_baseline.py
│   ├── evaluate.py
│   ├── analyze.py
│   └── skills.py
├── reports/
│   ├── metrics/
│   ├── figures/
│   ├── analysis_report.md
│   ├── position_profile.md
│   └── learning_path.md
├── docs/
│   ├── SOURCES.md
│   ├── annotation_guideline.md
│   ├── COMPLIANCE.md
│   ├── data_card.md
│   └── model_card.md
└── tests/
```

---

## 11. 常见问题

**模型输出不是 JSON / 报错**
脚本会把失败记录写入 `data/cache/llm/errors.log`。先看日志，再运行：

```powershell
python run.py extract --force
```

**评估报“技能列都是空的”**
说明 `gold.csv` 还没填。先填 20 个技能列。

**图里中文是方框**
Windows 一般有 Microsoft YaHei / SimHei；Linux 可安装 Noto Sans CJK。脚本会自动尝试多个中文字体。

**我只想跑 10 条测试**
```powershell
python run.py extract --limit 10
```

**想换目标岗位**
标注完成后，直接改 `reports/position_profile.md` 的选择依据；数据统计以 `analysis_summary.md` 为准。

---

## 12. 发布到 GitHub（示例）

确认 `data/raw/`、`data/cache/` 和 `tests/tmp/` 没有被提交后：

```powershell
git init
git add .
git commit -m "init: jd-insight three-day starter"
git branch -M main
git remote add origin https://github.com/<你的用户名>/jd-insight.git
git push -u origin main
```

如果平台要求匿名提交，可把 `git config user.email` 设置为 GitHub 提供的 noreply 邮箱。

---

## 13. 许可

代码与原创文档使用 MIT 许可证。招聘 JD 数据可能受平台条款或版权约束，公开前请自行确认；不要未经检查发布原始全文。
