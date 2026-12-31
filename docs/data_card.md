# 数据卡（Data Card）

## 基本信息

- 数据集名称：`China AI Jobs Tracker — 网络/安全岗位子集（300条）`
- 版本：`v1.0`
- 构建日期：`2026-12-17`
- 构建人：`课程作业作者`
- 数据量：原始 `300` 条（从源数据集 19,405 条中筛选），清洗后 `300` 条
- 语言：中文
- 采集时间：源数据集快照 `2026-09-26`

## 来源与许可

- 来源：公开数据集（Bingapplier/china-ai-jobs，中国 AI 公司官方招聘网站）
- 来源 URL/数据集链接：https://huggingface.co/datasets/Bingapplier/china-ai-jobs
- 许可/条款：CC-BY-4.0；原始 JD 文本版权归原招聘网站/企业
- 是否允许再分发：源数据集允许署名再分发；本项目默认只公开脱敏结构化数据与短文本，避免全文再分发风险

## 字段说明

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 稳定匿名 ID |
| source_domain | string | 来源域名，不保留完整 URL |
| collected_at | string | 采集日期 |
| job_title | string | 岗位标题（已脱敏） |
| city | string | 城市 |
| salary_text | string | 原始薪资文本 |
| salary_min_monthly | int/null | 解析后的月薪下限 |
| salary_max_monthly | int/null | 解析后的月薪上限 |
| salary_mid_monthly | int/null | 月薪中值 |
| experience_text | string | 原始经验要求 |
| experience_mid_years | float/null | 解析后的经验年限 |
| education | string | 学历要求 |
| description | string | 岗位职责（已脱敏） |
| requirements | string | 任职要求（已脱敏） |
| text | string | 标题 + 职责 + 要求（已脱敏，用于抽取） |
| company_id | string | 公司匿名 ID |
| ai_related | bool | JD 是否提及 AI/LLM/生成式 AI |

## 采集与清洗

- 抽样策略：从源数据集 19,405 条中筛选 active 社招/校招、含完整 JD 的网络/安全岗位，按“网络工程 36 + AI安全 132 + 其他安全 132”分层抽取 300 条（seed=42）；
- 去重方式：源数据 `jd_hash` 去重 + 清洗阶段文本 SHA1 精确去重；
- 长度过滤：JD 正文 ≥100 字符；清洗阶段 <80 字删除；
- 语言过滤：源数据为中文，未额外启用；
- 清洗漏斗：见 `reports/metrics/cleaning_funnel.json`；
- 抽样清单：见 `reports/metrics/data_source_manifest.json`；
- 注意：源数据没有独立薪资字段，`salary_*` 字段为空；`description` 存放完整 JD 原文，`requirements` 为空；经验/学历由 JD 文本正则抽取，可能缺失。

## 脱敏

- 公司名：替换为 `company_id` 与 `<COMPANY>`；
- 联系方式：电话、邮箱、微信、QQ、联系人替换为占位符；
- 地址：详细地址替换为 `<ADDRESS>`；
- URL：文本中 URL 替换为 `<URL>`；`source_domain` 统一记为 `huggingface.co`（数据集页面），原始职位链接只留在未提交的 raw JSONL；
- 人工抽查：尚未进行；建议提交前抽查 10%（约 30 条）并在报告中记录结果。

## 已知偏差与限制

- 来源偏差：只覆盖中国 AI 公司官方招聘网站，不代表全部网工/网安市场；
- 时间偏差：2026-09-26 单日快照；
- 岗位偏差：以 AI 安全、内容安全、数据安全、安全研发/运营、网络工程为主，少量岗位可能偏内容安全/风控；
- 薪资字段缺失（源数据集不提供），报告中不做薪资统计；
- 技能标签为人工标注，存在主观性；
- 少量 JD 可能为猎头/外包发布，岗位描述不完全代表甲方要求。

## 使用建议

适合：

- 课程/学术研究中的岗位技能统计；
- 本地 LLM 信息抽取与评估；
- 岗位画像与学习路径设计。

不适合：

- 精确的薪资预测；
- 对个人或企业做画像/歧视性决策；
- 作为真实招聘需求的唯一依据。
