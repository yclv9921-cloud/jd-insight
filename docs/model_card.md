# 模型卡（Model Card）

## 模型

- 模型名称：`Qwen2.5-7B-Instruct`
- Ollama 模型：`qwen2.5:7b`（默认量化通常为 Q4 级别，以本地 `ollama list` 为准）
- 部署方式：Ollama 本地部署
- 模型许可：`[以模型卡为准]`
- 运行环境：`[CPU/GPU 型号、显存、Ollama 版本]`

## 任务

从招聘 JD 中抽取：

- 岗位类别（7 类）；
- 20 个封闭词表技能；
- 证书；
- 最低学历；
- 最低经验年限；
- 是否 AI/LLM 相关；
- 职责摘要。

## Prompt

- 版本：`prompts/extract_v1.txt`
- 语言：中文
- 输出约束：JSON Schema
- 解码参数：temperature=0，seed=42
- Prompt hash 会写入每条预测记录。

## 评估

评估结果见：

- `reports/metrics/eval_summary.md`
- `reports/metrics/per_skill_metrics.csv`
- `reports/metrics/errors_qwen.csv`

主要指标：

| 指标 | 数值 |
|---|---|
| Micro Precision | 0.452 |
| Micro Recall | 0.616 |
| Micro F1 | 0.522 |
| Macro F1 | 0.504 |
| 岗位类别准确率 | 0.567 |

## 已知问题

- 对同义词、缩写、中英混写的处理依赖 prompt 和封闭词表；
- 可能漏抽隐含技能；
- 可能把“加分项”当成硬性要求；
- 长文本可能丢失后半段信息；
- 封闭词表之外的技能不会输出到 `skills`；
- 模型输出可能不稳定，需要 JSON 校验和缓存。

## 伦理与使用限制

本模型仅用于学术/课程项目中的 JD 信息抽取，不用于自动筛选候选人、给个人打分或做就业歧视性判断。模型输出需经人工抽检，不能直接作为招聘决策依据。
