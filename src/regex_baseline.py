"""Dictionary/regex baseline for skill extraction."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .skills import (
    load_skill_config,
    match_skill_keys,
    predict_ai_related,
    predict_job_family,
)


def run_regex_baseline(
    clean_path: str | Path = "data/processed/jd_clean.jsonl",
    out_path: str | Path = "data/predictions/regex.jsonl",
) -> list[dict[str, Any]]:
    config = load_skill_config()
    with open(clean_path, "r", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]
    if not records:
        raise SystemExit("没有输入数据，请先运行 python run.py prepare")

    predictions: list[dict[str, Any]] = []
    for rec in records:
        text = rec.get("text", "")
        predictions.append(
            {
                "id": rec.get("id"),
                "method": "regex",
                "model": "regex-dictionary-v1",
                "prompt_version": "regex-v1",
                "prompt_hash": "regex",
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "job_family": predict_job_family(text, config),
                "skills": match_skill_keys(text, config),
                "certificates": [],
                "min_education": None,
                "min_experience_years": None,
                "ai_related": predict_ai_related(text, config),
                "responsibilities": [],
            }
        )

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for pred in predictions:
            f.write(json.dumps(pred, ensure_ascii=False) + "\n")
    print(f"[regex] wrote {out_path} ({len(predictions)} records)")
    return predictions
