"""Local open-source LLM extraction using Ollama structured outputs."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .skills import (
    load_app_config,
    load_skill_config,
    normalize_skill_list,
    predict_ai_related,
    predict_job_family,
    skill_keys,
)

ROOT = Path(__file__).resolve().parents[1]


def build_schema(config: dict[str, Any]) -> dict[str, Any]:
    keys = skill_keys(config)
    return {
        "type": "object",
        "properties": {
            "job_family": {
                "type": "string",
                "enum": config["job_families"],
            },
            "skills": {
                "type": "array",
                "items": {"type": "string", "enum": keys},
            },
            "certificates": {
                "type": "array",
                "items": {"type": "string"},
            },
            "min_education": {
                "type": ["string", "null"],
                "enum": ["大专", "本科", "硕士", "博士", "中专/高中", "不限", "未知", None],
            },
            "min_experience_years": {"type": ["number", "null"]},
            "ai_related": {"type": "boolean"},
            "responsibilities": {
                "type": "array",
                "items": {"type": "string"},
            },
        },
        "required": [
            "job_family",
            "skills",
            "certificates",
            "min_education",
            "min_experience_years",
            "ai_related",
            "responsibilities",
        ],
        "additionalProperties": False,
    }


def _parse_json_content(content: str) -> dict[str, Any]:
    content = (content or "").strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*", "", content, flags=re.I)
        content = re.sub(r"\s*```$", "", content)
    try:
        value = json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, flags=re.S)
        if not match:
            raise
        value = json.loads(match.group(0))
    if not isinstance(value, dict):
        raise ValueError("模型输出不是JSON对象")
    return value


def _as_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, str):
        numbers = re.findall(r"\d+(?:\.\d+)?", value)
        if not numbers:
            return None
        values = [float(n) for n in numbers[:2]]
        return sum(values) / len(values)
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if value is None:
        return None
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "y", "是"}:
        return True
    if text in {"0", "false", "no", "n", "否"}:
        return False
    return None


def coerce_prediction(
    raw: dict[str, Any], text: str, config: dict[str, Any]
) -> dict[str, Any]:
    allowed_edu = {"大专", "本科", "硕士", "博士", "中专/高中", "不限", "未知"}
    job_family = raw.get("job_family")
    if job_family not in config["job_families"]:
        job_family = predict_job_family(text, config)

    certificates = raw.get("certificates")
    if not isinstance(certificates, list):
        certificates = []
    certificates = [str(x).strip() for x in certificates if str(x).strip()][:10]

    education = raw.get("min_education")
    if education not in allowed_edu:
        education_text = str(education or "")
        education = "未知"
        for label in ("博士", "硕士", "本科", "大专", "中专/高中", "不限"):
            if label in education_text:
                education = label
                break

    ai_related = raw.get("ai_related")
    ai_value = _as_bool(ai_related)
    if ai_value is None:
        ai_value = predict_ai_related(text, config)

    responsibilities = raw.get("responsibilities")
    if not isinstance(responsibilities, list):
        responsibilities = []
    responsibilities = [
        str(x).strip()[:40] for x in responsibilities if str(x).strip()
    ][:8]

    return {
        "job_family": job_family,
        "skills": normalize_skill_list(raw.get("skills", []), config),
        "certificates": certificates,
        "min_education": education,
        "min_experience_years": _as_number(raw.get("min_experience_years")),
        "ai_related": bool(ai_value),
        "responsibilities": responsibilities,
    }


def _call_ollama(
    model: str,
    system_prompt: str,
    text: str,
    schema: dict[str, Any],
    options: dict[str, Any],
) -> str:
    try:
        import ollama
    except ImportError as exc:
        raise SystemExit(
            "未安装 ollama Python 包。请先运行：pip install -r requirements.txt"
        ) from exc

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": text},
    ]
    try:
        response = ollama.chat(
            model=model, messages=messages, format=schema, options=options
        )
    except Exception as exc:
        message = str(exc).lower()
        if "format" in message or "schema" in message:
            response = ollama.chat(
                model=model, messages=messages, format="json", options=options
            )
        else:
            raise

    if isinstance(response, dict):
        return response.get("message", {}).get("content", "")
    return response.message.content


def extract_llm(
    clean_path: str | Path = "data/processed/jd_clean.jsonl",
    out_path: str | Path = "data/predictions/qwen.jsonl",
    model: str = "qwen2.5:7b",
    method: str = "qwen",
    prompt_path: str | Path = "prompts/extract_v1.txt",
    cache_dir: str | Path = "data/cache/llm",
    temperature: float = 0.0,
    seed: int = 42,
    num_ctx: int = 8192,
    limit: int | None = None,
    force: bool = False,
) -> list[dict[str, Any]]:
    config = load_skill_config()
    schema = build_schema(config)
    prompt_path = Path(prompt_path)
    system_prompt = prompt_path.read_text(encoding="utf-8").strip()
    prompt_hash = hashlib.sha256(system_prompt.encode("utf-8")).hexdigest()[:12]

    with open(clean_path, "r", encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]
    if limit:
        records = records[:limit]
    if not records:
        raise SystemExit("没有输入数据，请先运行 python run.py prepare")

    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    error_log = cache_dir / "errors.log"
    options = {
        "temperature": temperature,
        "seed": seed,
        "num_ctx": num_ctx,
        "num_predict": 1024,
    }

    predictions: list[dict[str, Any]] = []
    cache_hits = 0
    for index, rec in enumerate(records, start=1):
        text = rec.get("text", "")
        key = hashlib.sha256(
            f"{model}|{prompt_hash}|{text}".encode("utf-8")
        ).hexdigest()
        cache_path = cache_dir / f"{key}.json"
        result: dict[str, Any] | None = None

        if cache_path.exists() and not force:
            try:
                result = json.loads(cache_path.read_text(encoding="utf-8"))
                cache_hits += 1
            except json.JSONDecodeError:
                result = None

        if result is None:
            try:
                content = _call_ollama(
                    model=model,
                    system_prompt=system_prompt,
                    text=text,
                    schema=schema,
                    options=options,
                )
                raw = _parse_json_content(content)
                result = coerce_prediction(raw, text, config)
                cache_path.write_text(
                    json.dumps(result, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
            except Exception as exc:
                with error_log.open("a", encoding="utf-8") as log:
                    log.write(
                        f"{datetime.now(timezone.utc).isoformat()}\t{rec.get('id')}\t{exc}\n"
                    )
                print(f"[extract][warn] {rec.get('id')} 抽取失败: {exc}")
                result = {
                    "job_family": predict_job_family(text, config),
                    "skills": [],
                    "certificates": [],
                    "min_education": "未知",
                    "min_experience_years": None,
                    "ai_related": predict_ai_related(text, config),
                    "responsibilities": [],
                }

        predictions.append(
            {
                "id": rec.get("id"),
                "method": method,
                "model": model,
                "prompt_version": prompt_path.stem,
                "prompt_hash": prompt_hash,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                **result,
            }
        )
        if index % 10 == 0 or index == len(records):
            print(
                f"[extract] {index}/{len(records)} "
                f"(cache_hits={cache_hits})"
            )

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for pred in predictions:
            f.write(json.dumps(pred, ensure_ascii=False) + "\n")
    print(f"[extract] wrote {out_path} ({len(predictions)} records)")
    return predictions
