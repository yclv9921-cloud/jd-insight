# 标注目录

运行：

```powershell
python run.py annotation --n 60 --seed 42
```

生成：

- `annotation_template.csv`：原始模板，不建议直接改；
- `gold.csv`：请直接编辑这个文件；
- `sample_ids.json`：抽样 ID，保证可复现。

规则见 `docs/annotation_guideline.md`。

`gold.csv` 中 20 个技能列只能填 `1` 或 `0`，不要留空。`job_family` 填 7 个类别之一，`ai_related` 填 `1`/`0`。
