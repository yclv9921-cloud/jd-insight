"""Create the human annotation template (CSV) from cleaned JDs."""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path

from .skills import load_app_config, load_skill_config, skill_keys


def create_annotation_template(
    clean_path: str | Path = "data/processed/jd_clean.jsonl",
    template_path: str | Path = "data/annotations/annotation_template.csv",
    gold_path: str | Path = "data/annotations/gold.csv",
    sample_size: int = 60,
    seed: int = 42,
) -> list[dict]:
    config = load_skill_config()
    keys = skill_keys(config)

    with open(clean_path, "r", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]
    if not records:
        raise SystemExit("没有可标注数据，请先运行 python run.py prepare")

    rng = random.Random(seed)
    n = min(sample_size, len(records))
    sampled = rng.sample(records, n)
    sampled.sort(key=lambda x: x["id"])

    fieldnames = [
        "id",
        "job_title",
        "city",
        "job_family",
        "ai_related",
        *keys,
        "notes",
        "text",
    ]
    rows = []
    for rec in sampled:
        row = {
            "id": rec["id"],
            "job_title": rec.get("job_title", ""),
            "city": rec.get("city", ""),
            "job_family": "",
            "ai_related": "",
            "notes": "",
            "text": rec.get("text", ""),
        }
        for key in keys:
            row[key] = ""
        rows.append(row)

    template_path = Path(template_path)
    template_path.parent.mkdir(parents=True, exist_ok=True)
    gold_path_obj = Path(gold_path)
    gold_existed = gold_path_obj.exists()
    for path in (template_path, gold_path_obj):
        if path == gold_path_obj and gold_existed:
            continue
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    sample_ids_path = template_path.parent / "sample_ids.json"
    sample_ids_path.write_text(
        json.dumps([r["id"] for r in rows], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[annotation] sampled {len(rows)} / {len(records)} JDs (seed={seed})")
    print(f"[annotation] wrote {template_path}")
    if gold_existed:
        print(f"[annotation] {gold_path} 已存在，未覆盖；请直接编辑该文件。")
    print("[annotation] 填完后运行：python run.py evaluate")
    return rows
