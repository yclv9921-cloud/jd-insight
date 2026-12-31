# 原始数据目录

把采集到的 JD 放在本目录，支持 `.jsonl`、`.json`、`.csv`。

当前已放入：

- `china_ai_jobs_2026-09-26.parquet`：下载的源数据集（约 44 MB，不提交 Git）；
- `china_ai_jobs_security_300.jsonl`：筛选后的 300 条网络/安全 JD（不提交 Git）；
- `data/processed/jd_clean.jsonl`：清洗后的 300 条（可提交 Git）。

来源、筛选规则与许可见 `docs/SOURCES.md`。

## CSV 列名

参考 `data/templates/jd_template.csv`：

```text
id, job_title, company, city, salary_text, experience_text,
education, description, requirements, source_url, collected_at,
job_family, ai_related
```

只有 `job_title`、`description`、`requirements` 中至少一个有内容即可。

如果你在 Excel 里整理，请另存为 **CSV UTF-8（逗号分隔）**，不要用 `.xlsx` 直接放入本目录。

## 注意

- 本目录默认被 `.gitignore` 忽略，防止原始数据泄露；
- 如果来源允许再分发，完成脱敏和合规检查后再决定是否提交；
- 不要把招聘者手机号、微信、邮箱、简历等个人信息放入本目录；
- 运行 `python run.py prepare` 后，最终数据在 `data/processed/`。
