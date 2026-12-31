# 数据来源与抽样说明

## 1. 已选数据源

| 项目 | 内容 |
|---|---|
| 数据集 | China AI Jobs Tracker（中国 AI 大厂岗位跟踪数据集） |
| 作者/仓库 | Bingapplier |
| 页面 | https://huggingface.co/datasets/Bingapplier/china-ai-jobs |
| 许可 | CC-BY-4.0 |
| 快照日期 | 2026-09-26 |
| 原始规模 | 19,405 条岗位 |
| 覆盖来源 | 腾讯、字节跳动、百度、小米、阿里巴巴、智谱、MiniMax、百川智能、零一万物、DeepSeek、月之暗面、阶跃星辰等 16 个招聘源 |
| 关键字段 | company, title, department, location, jd_text（完整岗位描述原文）, category_group, recruit_type, url, publish_date |
| 本地文件 | `data/raw/china_ai_jobs_2026-09-26.parquet`（不提交 Git） |
| 筛选结果 | `data/raw/china_ai_jobs_security_300.jsonl`（不提交 Git） |
| 处理结果 | `data/processed/jd_clean.jsonl`（可提交） |

选择原因：

1. 中文岗位，且**包含完整 JD 正文**（`jd_text`），不是只有标题/技能标签；
2. 来源为 AI 公司官方招聘网站，适合“大模型时代”的网工/网安分析；
3. 量级足够，可筛选出 300 条网络/安全岗位；
4. 许可为 CC-BY-4.0，引用时注明来源即可；
5. 数据快照较新（2026-09-26），包含 AI 安全、内容安全、数据安全、网络工程等方向。

## 2. 筛选规则

筛选脚本：`src/select_china_ai_jobs.py`

条件：

- `status == "active"`；
- `recruit_type` 为 `社招` 或 `校招`（排除实习，避免实习生岗位稀释就业分析）；
- `jd_text` 长度 ≥100 字符；
- 标题拆分为角色段/部门段，要求至少一个段同时包含“网络/安全角色词”和“岗位层级词”；
- 排除物理安全（安全员/安全生产/EHS/消防/功能安全/汽车安全等）、物流网络、财务风控、产品/项目经理/售前等非技术岗位；
- 用 `jd_hash` 去重；
- 分层抽样：
  - 网络工程：36 条；
  - AI 安全/内容安全/模型安全：132 条；
  - 其他网络安全/数据安全/隐私/风控安全：132 条；
  - 总计 300 条，随机种子 42。

筛选统计见 `reports/metrics/data_source_manifest.json`。

## 3. 已知局限

- 数据源以中国 AI 公司为主，**不代表全部网工/网安招聘市场**；
- 没有独立薪资字段，报告中不做薪资统计；这是数据集本身的限制；
- 经验和学历字段由 JD 文本正则抽取，可能缺失或不准确；
- 标题筛选是启发式的，少量岗位可能偏“安全研发/安全运营/内容安全”，而非纯网络工程；
- 清洗后的 `source_domain` 统一记为 `huggingface.co`，原始职位链接只保留在未提交的 raw JSONL 的 `original_job_url` 字段中，避免通过公司招聘域名反推企业；
- 快照时间为 2026-09-26，岗位会随时间变化；
- `jd_text` 来自公开招聘页，具体使用和再分发仍需遵守来源网站条款与 CC-BY-4.0 署名要求。

## 4. 引用格式

Bingapplier. (2026). *China AI Jobs Tracker* [Data set]. Hugging Face. https://huggingface.co/datasets/Bingapplier/china-ai-jobs (CC-BY-4.0, snapshot 2026-09-26).

## 5. 复现命令

```powershell
# 重新下载源数据（约 44 MB）
python src/select_china_ai_jobs.py --download --total 300 --seed 42
# 如果已有源数据，直接筛选
python src/select_china_ai_jobs.py --total 300 --seed 42
# 清洗/脱敏
python run.py prepare
# 生成 60 条标注模板
python run.py annotation --n 60 --seed 42
```
