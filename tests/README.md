# 测试说明

`tests/fixtures/` 里的 4 条数据是**合成测试数据**，只用于验证流水线，不要用于课程提交的数据集。

烟雾测试命令（从仓库根目录）：

```powershell
python run.py prepare --raw-dir tests/fixtures/raw --out tests/tmp/jd_clean.jsonl --csv-out tests/tmp/jd_clean.csv --funnel-out tests/tmp/cleaning_funnel.json
python run.py regex --input tests/tmp/jd_clean.jsonl --out tests/tmp/regex.jsonl
python run.py evaluate --gold tests/fixtures/gold_fixture.csv --metrics-dir tests/tmp/metrics --pred tests/tmp/regex.jsonl --boot 50
python run.py analyze --clean tests/tmp/jd_clean.jsonl --pred tests/tmp/regex.jsonl --metrics-dir tests/tmp/metrics --figures-dir tests/tmp/figures
```

`tests/tmp/` 被 `.gitignore` 忽略。
