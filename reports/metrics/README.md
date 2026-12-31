# 指标与统计目录

由 `python run.py evaluate` 和 `python run.py analyze` 生成。

- `eval_summary.md`：模型 vs 正则对比表；
- `per_skill_metrics.csv`：逐技能指标；
- `errors_*.csv`：错误样本，`error_category` 列供人工填写；
- `error_categories.csv`：误差分类汇总，填 `count` 后 `analyze` 会画图；
- `skill_frequency.csv` / `skill_cooccurrence.csv` / `skill_clusters.csv`：技能统计；
- `analysis_summary.md`：自动汇总，写报告可直接引用。
