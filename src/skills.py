"""Skill taxonomy, dictionary matching and simple rule-based baselines."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def load_json(path: str | Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_app_config(path: str | Path | None = None) -> dict[str, Any]:
    p = Path(path) if path else ROOT / "config" / "app.json"
    return load_json(p)


def load_skill_config(path: str | Path | None = None) -> dict[str, Any]:
    p = Path(path) if path else ROOT / "config" / "skills.json"
    return load_json(p)


def _is_ascii_alias(alias: str) -> bool:
    return re.fullmatch(r"[A-Za-z0-9/+._ -]+", alias) is not None


def _alias_pattern(alias: str) -> str:
    alias = alias.strip()
    escaped = re.escape(alias)
    if _is_ascii_alias(alias):
        return rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])"
    return escaped


def contains_keyword(text: str, keyword: str) -> bool:
    keyword = keyword.strip()
    if not keyword:
        return False
    escaped = re.escape(keyword)
    if _is_ascii_alias(keyword):
        return re.search(
            rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])", text, flags=re.IGNORECASE
        ) is not None
    return keyword.lower() in text.lower()


def build_skill_patterns(config: dict[str, Any]) -> dict[str, re.Pattern[str]]:
    patterns: dict[str, re.Pattern[str]] = {}
    for skill in config["skills"]:
        aliases = [a for a in skill.get("aliases", []) if a]
        if not aliases:
            continue
        parts = [_alias_pattern(a) for a in aliases]
        patterns[skill["key"]] = re.compile("|".join(parts), flags=re.IGNORECASE)
    return patterns


def match_skill_keys(text: str, config: dict[str, Any]) -> list[str]:
    patterns = build_skill_patterns(config)
    return [skill["key"] for skill in config["skills"] if patterns[skill["key"]].search(text)]


def normalize_skill_list(tokens: Any, config: dict[str, Any]) -> list[str]:
    """Map model/CSV tokens to canonical skill keys, preserving config order."""
    if tokens is None:
        return []
    if isinstance(tokens, str):
        tokens = [tokens]
    if not isinstance(tokens, (list, tuple, set)):
        tokens = [str(tokens)]

    alias_to_key: dict[str, str] = {}
    keys: list[str] = []
    for skill in config["skills"]:
        key = skill["key"]
        keys.append(key)
        alias_to_key[key.lower()] = key
        alias_to_key[skill["name"].lower()] = key
        for alias in skill.get("aliases", []):
            alias_to_key[alias.lower()] = key

    found: set[str] = set()
    patterns = build_skill_patterns(config)
    for token in tokens:
        token = str(token).strip()
        if not token:
            continue
        direct = alias_to_key.get(token.lower())
        if direct:
            found.add(direct)
            continue
        for key in keys:
            if patterns[key].search(token):
                found.add(key)
    return [key for key in keys if key in found]


def predict_job_family(text: str, config: dict[str, Any]) -> str:
    for rule in config.get("job_family_rules", []):
        if any(contains_keyword(text, kw) for kw in rule.get("keywords", [])):
            return rule["family"]
    return "其他"


def predict_ai_related(text: str, config: dict[str, Any]) -> bool:
    return any(
        contains_keyword(text, alias) for alias in config.get("ai_related_aliases", [])
    )


def skill_name_map(config: dict[str, Any]) -> dict[str, str]:
    return {skill["key"]: skill["name"] for skill in config["skills"]}


def skill_keys(config: dict[str, Any]) -> list[str]:
    return [skill["key"] for skill in config["skills"]]


def prompt_skill_list(config: dict[str, Any]) -> str:
    return "; ".join(
        f"{skill['key']}={skill['name']}" for skill in config["skills"]
    )
