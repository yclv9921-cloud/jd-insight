"""Read raw JD files, clean, parse simple fields and anonymize."""

from __future__ import annotations

import csv
import hashlib
import html
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse

from .skills import load_skill_config, predict_ai_related, predict_job_family

ROOT = Path(__file__).resolve().parents[1]


def normalize_text(text: Any) -> str:
    if text is None:
        return ""
    text = str(text)
    text = html.unescape(text)
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\u200b", "").replace("\ufeff", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def record_text(record: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in ("job_title", "description", "requirements"):
        value = record.get(key)
        if value:
            parts.append(str(value))
    if not parts and record.get("text"):
        parts.append(str(record["text"]))
    return normalize_text("\n".join(parts))


COMPANY_RE = re.compile(
    r"[\u4e00-\u9fa5A-Za-z0-9（）()·]{2,30}"
    r"(?:股份有限公司|有限责任公司|有限公司|集团)"
)
PHONE_RE = re.compile(r"(?<!\d)(?:\+?86[- ]?)?1[3-9]\d{9}(?!\d)")
LANDLINE_RE = re.compile(r"(?<!\d)0\d{2,3}[- ]?\d{7,8}(?!\d)")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.I)
CONTACT_LINE_RE = re.compile(
    r"(?:联系人|招聘负责人|HR|人事|联系电话|电话|手机|微信|QQ|邮箱|简历投递)"
    r"\s*[：:]\s*[^\n，。；;]{1,60}",
    re.I,
)
ADDRESS_RE = re.compile(
    r"(?:工作地址|办公地址|公司地址|地址)\s*[：:]\s*[^\n，。；;]{3,60}",
    re.I,
)


def strip_contacts(text: str, company_names: Iterable[str] = ()) -> str:
    text = text or ""
    for name in sorted({n for n in company_names if n and len(n.strip()) >= 2}, key=len, reverse=True):
        text = text.replace(name, "<COMPANY>")
    text = COMPANY_RE.sub("<COMPANY>", text)
    text = CONTACT_LINE_RE.sub("<CONTACT>", text)
    text = ADDRESS_RE.sub("地址：<ADDRESS>", text)
    text = PHONE_RE.sub("<PHONE>", text)
    text = LANDLINE_RE.sub("<PHONE>", text)
    text = EMAIL_RE.sub("<EMAIL>", text)
    text = URL_RE.sub("<URL>", text)
    return text


def _sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def parse_salary(salary_text: Any) -> dict[str, int | None]:
    text = normalize_text(salary_text)
    result: dict[str, int | None] = {
        "salary_min_monthly": None,
        "salary_max_monthly": None,
        "salary_mid_monthly": None,
        "salary_months": None,
    }
    if not text or any(word in text for word in ("面议", "待定", "详见")):
        return result

    months = 12
    months_match = re.search(r"(\d{2})\s*薪", text)
    if months_match:
        months = int(months_match.group(1))
    text_without_months = re.sub(r"\d+\s*薪", "", text)
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text_without_months)]
    if not nums:
        return result

    low, high = (nums[0], nums[1]) if len(nums) >= 2 else (nums[0], nums[0])
    low, high = min(low, high), max(low, high)

    if "万" in text_without_months:
        multiplier = 10000.0
    elif "k" in text_without_months.lower() or "千" in text_without_months:
        multiplier = 1000.0
    elif "元" in text_without_months:
        multiplier = 1.0
    else:
        multiplier = 1.0
    if multiplier == 1.0 and high <= 100:
        multiplier = 1000.0  # e.g. "15-25" is usually 15-25K in JD titles.

    is_annual = ("年" in text_without_months) or (
        multiplier == 10000.0 and "月" not in text_without_months
    )
    is_daily = (
        "天" in text_without_months or "日薪" in text_without_months
    ) and not is_annual

    low *= multiplier
    high *= multiplier
    if is_annual:
        low, high = low / 12, high / 12
    elif is_daily:
        low, high = low * 21.75, high * 21.75

    return {
        "salary_min_monthly": int(round(low)),
        "salary_max_monthly": int(round(high)),
        "salary_mid_monthly": int(round((low + high) / 2)),
        "salary_months": months if months_match else None,
    }


def parse_experience(experience_text: Any) -> dict[str, float | None]:
    text = normalize_text(experience_text)
    result: dict[str, float | None] = {
        "experience_min_years": None,
        "experience_max_years": None,
        "experience_mid_years": None,
    }
    if not text:
        return result
    if "不限" in text:
        return result
    if any(word in text for word in ("应届", "无经验", "在校")):
        return {
            "experience_min_years": 0.0,
            "experience_max_years": 0.0,
            "experience_mid_years": 0.0,
        }

    range_match = re.search(
        r"(\d+(?:\.\d+)?)\s*[-~至—]\s*(\d+(?:\.\d+)?)\s*年", text
    )
    if range_match:
        low, high = float(range_match.group(1)), float(range_match.group(2))
        return {
            "experience_min_years": low,
            "experience_max_years": high,
            "experience_mid_years": (low + high) / 2,
        }

    above_match = re.search(r"(\d+(?:\.\d+)?)\s*年(?:以上|及以上|\+)", text)
    if above_match:
        low = float(above_match.group(1))
        return {
            "experience_min_years": low,
            "experience_max_years": None,
            "experience_mid_years": low,
        }

    within_match = re.search(r"(\d+(?:\.\d+)?)\s*年以内", text)
    if within_match:
        high = float(within_match.group(1))
        return {
            "experience_min_years": 0.0,
            "experience_max_years": high,
            "experience_mid_years": high / 2,
        }

    single_match = re.search(r"(\d+(?:\.\d+)?)\s*年", text)
    if single_match:
        value = float(single_match.group(1))
        return {
            "experience_min_years": value,
            "experience_max_years": value,
            "experience_mid_years": value,
        }
    return result


def parse_education(education_text: Any) -> str:
    text = normalize_text(education_text)
    if not text:
        return "未知"
    if "博士" in text:
        return "博士"
    if "硕士" in text or "研究生" in text:
        return "硕士"
    if "本科" in text or "学士" in text:
        return "本科"
    if "大专" in text or "专科" in text:
        return "大专"
    if "中专" in text or "高中" in text:
        return "中专/高中"
    if "不限" in text:
        return "不限"
    return "未知"


def infer_city(record: dict[str, Any], text: str) -> str:
    city = str(record.get("city") or "").strip()
    if city:
        return city
    match = re.search(
        r"(?:工作地点|工作城市|base地|城市)\s*[：:]\s*([\u4e00-\u9fa5]{2,8})",
        text,
    )
    return match.group(1) if match else "未知"


def _domain_from_record(record: dict[str, Any]) -> str:
    if record.get("source_domain"):
        return str(record["source_domain"]).strip()
    url = record.get("source_url") or record.get("url")
    if not url:
        return "unknown"
    parsed = urlparse(str(url))
    return parsed.netloc or "unknown"


def _as_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if value is None or (isinstance(value, float) and str(value) == "nan"):
        return None
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "y", "是"}:
        return True
    if text in {"0", "false", "no", "n", "否"}:
        return False
    return None


def read_records(raw_dir: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for path in sorted(raw_dir.glob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        suffix = path.suffix.lower()
        if suffix == ".jsonl":
            with path.open("r", encoding="utf-8-sig") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        records.append(json.loads(line))
        elif suffix == ".json":
            with path.open("r", encoding="utf-8-sig") as f:
                data = json.load(f)
            if isinstance(data, list):
                records.extend(x for x in data if isinstance(x, dict))
            elif isinstance(data, dict):
                for key in ("records", "data", "items"):
                    if isinstance(data.get(key), list):
                        records.extend(x for x in data[key] if isinstance(x, dict))
                        break
        elif suffix == ".csv":
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                records.extend(dict(row) for row in csv.DictReader(f))
    return records


def prepare(
    raw_dir: str | Path = "data/raw",
    out_path: str | Path = "data/processed/jd_clean.jsonl",
    csv_out: str | Path | None = "data/processed/jd_clean.csv",
    funnel_out: str | Path = "reports/metrics/cleaning_funnel.json",
    min_chars: int = 80,
    min_cjk_ratio: float = 0.0,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    config = load_skill_config()
    raw_records = read_records(Path(raw_dir))
    if limit:
        raw_records = raw_records[:limit]

    funnel: dict[str, Any] = {
        "raw_records": len(raw_records),
        "empty_text": 0,
        "duplicates": 0,
        "too_short": 0,
        "language_filtered": 0,
        "min_chars": min_chars,
        "min_cjk_ratio": min_cjk_ratio,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

    company_names = []
    for rec in raw_records:
        for key in ("company", "company_name"):
            if rec.get(key):
                company_names.append(str(rec[key]))

    seen_hashes: set[str] = set()
    seen_ids: set[str] = set()
    cleaned: list[dict[str, Any]] = []
    for rec in raw_records:
        text = record_text(rec)
        if not text:
            funnel["empty_text"] += 1
            continue
        text_hash = _sha1(text)
        if text_hash in seen_hashes:
            funnel["duplicates"] += 1
            continue
        seen_hashes.add(text_hash)
        if len(text) < min_chars:
            funnel["too_short"] += 1
            continue
        if min_cjk_ratio > 0:
            cjk = sum("\u4e00" <= ch <= "\u9fff" for ch in text)
            if cjk / max(len(text), 1) < min_cjk_ratio:
                funnel["language_filtered"] += 1
                continue

        title = strip_contacts(normalize_text(rec.get("job_title")), company_names)
        description = strip_contacts(normalize_text(rec.get("description")), company_names)
        requirements = strip_contacts(normalize_text(rec.get("requirements")), company_names)
        clean_text = strip_contacts(text, company_names)
        company = str(rec.get("company") or rec.get("company_name") or "").strip()
        company_id = f"company_{_sha1(company)[:6]}" if company else "unknown"
        record_id = str(rec.get("id") or "").strip()
        if not record_id or record_id in seen_ids:
            record_id = f"jd_{_sha1(title + clean_text)[:8]}"
        while record_id in seen_ids:
            record_id = record_id + "_x"
        seen_ids.add(record_id)

        ai_flag = _as_bool(rec.get("ai_related"))
        if ai_flag is None:
            ai_flag = predict_ai_related(clean_text, config)

        item: dict[str, Any] = {
            "id": record_id,
            "source_domain": _domain_from_record(rec),
            "collected_at": str(rec.get("collected_at") or rec.get("date") or "").strip(),
            "job_title": title,
            "city": infer_city(rec, clean_text),
            "salary_text": normalize_text(rec.get("salary_text") or rec.get("salary")),
            **parse_salary(rec.get("salary_text") or rec.get("salary")),
            "experience_text": normalize_text(rec.get("experience_text") or rec.get("experience")),
            **parse_experience(rec.get("experience_text") or rec.get("experience")),
            "education": parse_education(rec.get("education")),
            "description": description,
            "requirements": requirements,
            "text": clean_text,
            "company_id": company_id,
            "ai_related": bool(ai_flag),
            "char_len": len(clean_text),
            "text_hash": text_hash,
        }
        cleaned.append(item)

    funnel["after_dedupe_and_filters"] = len(cleaned)
    funnel["final"] = len(cleaned)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for item in cleaned:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    if csv_out:
        csv_path = Path(csv_out)
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        fields = [
            "id",
            "job_title",
            "city",
            "salary_text",
            "salary_mid_monthly",
            "experience_text",
            "education",
            "ai_related",
            "source_domain",
            "text",
        ]
        with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(cleaned)

    funnel_path = Path(funnel_out)
    funnel_path.parent.mkdir(parents=True, exist_ok=True)
    funnel_path.write_text(
        json.dumps(funnel, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"[prepare] raw={funnel['raw_records']} final={funnel['final']}")
    print(f"[prepare] wrote {out_path}")
    if csv_out:
        print(f"[prepare] wrote {csv_out}")
    if funnel["final"] < 200:
        print("[prepare][warn] 清洗后少于200条，请继续补充数据。")
    return cleaned
