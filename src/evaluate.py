"""Evaluate predicted skill sets against the human annotation set."""

from __future__ import annotations

import csv
import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .skills import load_app_config, load_skill_config, skill_keys, skill_name_map


def _read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _truthy_cell(value: Any) -> bool | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "y", "是"}:
        return True
    if text in {"0", "false", "no", "n", "否"}:
        return False
    return None


def _safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
    return numerator / denominator if denominator else default


def _set_metrics(gold: set[str], pred: set[str]) -> tuple[float, float, float, int, int, int]:
    tp = len(gold & pred)
    fp = len(pred - gold)
    fn = len(gold - pred)
    if not gold and not pred:
        return 1.0, 1.0, 1.0, tp, fp, fn
    if not gold or not pred:
        return 0.0, 0.0, 0.0, tp, fp, fn
    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    f1 = _safe_div(2 * precision * recall, precision + recall)
    return precision, recall, f1, tp, fp, fn


def _micro_metrics(
    ids: list[str], gold_sets: dict[str, set[str]], pred_sets: dict[str, set[str]]
) -> tuple[float, float, float]:
    tp = fp = fn = 0
    for id_ in ids:
        gold = gold_sets[id_]
        pred = pred_sets[id_]
        tp += len(gold & pred)
        fp += len(pred - gold)
        fn += len(gold - pred)
    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    f1 = _safe_div(2 * precision * recall, precision + recall)
    return precision, recall, f1


def _macro_metrics(
    ids: list[str], gold_sets: dict[str, set[str]], pred_sets: dict[str, set[str]]
) -> tuple[float, float, float]:
    p_values: list[float] = []
    r_values: list[float] = []
    f_values: list[float] = []
    for id_ in ids:
        p, r, f1, _, _, _ = _set_metrics(gold_sets[id_], pred_sets[id_])
        p_values.append(p)
        r_values.append(r)
        f_values.append(f1)
    if not ids:
        return 0.0, 0.0, 0.0
    return sum(p_values) / len(ids), sum(r_values) / len(ids), sum(f_values) / len(ids)


def _percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = int(round((len(ordered) - 1) * q))
    return ordered[index]


def _bootstrap_ci(
    ids: list[str],
    gold_sets: dict[str, set[str]],
    pred_sets: dict[str, set[str]],
    n_boot: int = 1000,
    seed: int = 42,
) -> tuple[float | None, float | None, float | None, float | None]:
    if n_boot <= 0 or not ids:
        return None, None, None, None
    rng = random.Random(seed)
    micro_values: list[float] = []
    macro_values: list[float] = []
    for _ in range(n_boot):
        sample_ids = [ids[rng.randrange(len(ids))] for _ in ids]
        _, _, micro_f1 = _micro_metrics(sample_ids, gold_sets, pred_sets)
        _, _, macro_f1 = _macro_metrics(sample_ids, gold_sets, pred_sets)
        micro_values.append(micro_f1)
        macro_values.append(macro_f1)
    return (
        _percentile(micro_values, 0.025),
        _percentile(micro_values, 0.975),
        _percentile(macro_values, 0.025),
        _percentile(macro_values, 0.975),
    )


def _macro_f1_classification(gold: list[str], pred: list[str]) -> float:
    labels = sorted(set(gold) | set(pred))
    if not labels:
        return 0.0
    f1_values: list[float] = []
    for label in labels:
        tp = sum(1 for g, p in zip(gold, pred) if g == label and p == label)
        fp = sum(1 for g, p in zip(gold, pred) if g != label and p == label)
        fn = sum(1 for g, p in zip(gold, pred) if g == label and p != label)
        precision = _safe_div(tp, tp + fp)
        recall = _safe_div(tp, tp + fn)
        f1_values.append(_safe_div(2 * precision * recall, precision + recall))
    return sum(f1_values) / len(f1_values)


def _binary_metrics(gold: list[bool], pred: list[bool]) -> tuple[float, float, float, float]:
    tp = sum(1 for g, p in zip(gold, pred) if g and p)
    fp = sum(1 for g, p in zip(gold, pred) if not g and p)
    fn = sum(1 for g, p in zip(gold, pred) if g and not p)
    tn = sum(1 for g, p in zip(gold, pred) if not g and not p)
    accuracy = _safe_div(tp + tn, tp + tn + fp + fn)
    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    f1 = _safe_div(2 * precision * recall, precision + recall)
    return accuracy, precision, recall, f1


def _load_gold(
    gold_path: str | Path, keys: list[str]
) -> tuple[dict[str, set[str]], dict[str, str | None], dict[str, bool | None], dict[str, dict[str, Any]], int]:
    with open(gold_path, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("标注文件为空，请先填写 data/annotations/gold.csv")

    gold_sets: dict[str, set[str]] = {}
    job_family: dict[str, str | None] = {}
    ai_related: dict[str, bool | None] = {}
    raw_rows: dict[str, dict[str, Any]] = {}
    blank_cells = 0

    for row in rows:
        record_id = str(row.get("id", "")).strip()
        if not record_id:
            continue
        raw_rows[record_id] = row
        skills: set[str] = set()
        for key in keys:
            value = _truthy_cell(row.get(key))
            if value is None:
                blank_cells += 1
            elif value:
                skills.add(key)
        gold_sets[record_id] = skills
        family = str(row.get("job_family", "")).strip()
        job_family[record_id] = family or None
        ai_value = _truthy_cell(row.get("ai_related"))
        ai_related[record_id] = ai_value

    if not gold_sets:
        raise SystemExit("标注文件缺少 id 列或没有有效行")
    if blank_cells == len(rows) * len(keys):
        raise SystemExit(
            "所有技能列都是空的。请先填写 data/annotations/gold.csv 的技能 0/1 列。"
        )
    if blank_cells:
        print(f"[evaluate][warn] 技能列有 {blank_cells} 个空格，已按 0 处理。")
    return gold_sets, job_family, ai_related, raw_rows, blank_cells


def evaluate(
    gold_path: str | Path = "data/annotations/gold.csv",
    pred_paths: list[str | Path] | None = None,
    metrics_dir: str | Path = "reports/metrics",
    n_boot: int = 1000,
    seed: int = 42,
) -> list[dict[str, Any]]:
    app = load_app_config()
    config = load_skill_config()
    keys = skill_keys(config)
    names = skill_name_map(config)
    if pred_paths is None:
        pred_paths = [app["llm_pred_file"], app["regex_pred_file"]]

    gold_sets, job_family_gold, ai_gold, raw_rows, _ = _load_gold(gold_path, keys)
    metrics_dir = Path(metrics_dir)
    metrics_dir.mkdir(parents=True, exist_ok=True)

    methods: list[tuple[str, dict[str, dict[str, Any]]]] = []
    for pred_path in pred_paths:
        path = Path(pred_path)
        if not path.exists():
            print(f"[evaluate][warn] 找不到预测文件 {path}，已跳过。")
            continue
        preds = _read_jsonl(path)
        if not preds:
            continue
        method = str(preds[0].get("method") or path.stem)
        pred_map = {str(p.get("id")): p for p in preds}
        methods.append((method, pred_map))
    if not methods:
        raise SystemExit("没有可评估的预测文件，请先运行 extract 和 regex。")

    summary_rows: list[dict[str, Any]] = []
    per_skill_rows: list[dict[str, Any]] = []
    all_ids = list(gold_sets.keys())

    for method, pred_map in methods:
        ids = [id_ for id_ in all_ids if id_ in pred_map]
        missing = len(all_ids) - len(ids)
        if missing:
            print(f"[evaluate][warn] {method} 缺少 {missing} 条预测，仅评估已匹配的 {len(ids)} 条。")
        if not ids:
            print(f"[evaluate][warn] {method} 没有匹配的预测，跳过。")
            continue

        pred_sets = {
            id_: set(pred_map[id_].get("skills", [])) for id_ in ids
        }
        gold_sets_method = {id_: gold_sets[id_] for id_ in ids}
        micro_p, micro_r, micro_f1 = _micro_metrics(ids, gold_sets_method, pred_sets)
        macro_p, macro_r, macro_f1 = _macro_metrics(ids, gold_sets_method, pred_sets)
        exact_match = sum(
            1 for id_ in ids if gold_sets_method[id_] == pred_sets[id_]
        ) / len(ids)

        family_pairs = [
            (job_family_gold[id_], str(pred_map[id_].get("job_family", "")))
            for id_ in ids
            if job_family_gold.get(id_) is not None
        ]
        if family_pairs:
            family_gold = [g for g, _ in family_pairs]
            family_pred = [p for _, p in family_pairs]
            family_acc = sum(1 for g, p in zip(family_gold, family_pred) if g == p) / len(family_gold)
            family_macro_f1 = _macro_f1_classification(family_gold, family_pred)
        else:
            family_acc = None
            family_macro_f1 = None

        ai_pairs = [
            (ai_gold[id_], bool(pred_map[id_].get("ai_related")))
            for id_ in ids
            if ai_gold.get(id_) is not None
        ]
        if ai_pairs:
            ai_acc, ai_p, ai_r, ai_f1 = _binary_metrics(
                [g for g, _ in ai_pairs], [p for _, p in ai_pairs]
            )
        else:
            ai_acc = ai_p = ai_r = ai_f1 = None

        micro_ci_low, micro_ci_high, macro_ci_low, macro_ci_high = _bootstrap_ci(
            ids, gold_sets_method, pred_sets, n_boot=n_boot, seed=seed
        )

        summary_rows.append(
            {
                "method": method,
                "n": len(ids),
                "micro_precision": round(micro_p, 4),
                "micro_recall": round(micro_r, 4),
                "micro_f1": round(micro_f1, 4),
                "micro_f1_ci_low": None if micro_ci_low is None else round(micro_ci_low, 4),
                "micro_f1_ci_high": None if micro_ci_high is None else round(micro_ci_high, 4),
                "macro_precision": round(macro_p, 4),
                "macro_recall": round(macro_r, 4),
                "macro_f1": round(macro_f1, 4),
                "macro_f1_ci_low": None if macro_ci_low is None else round(macro_ci_low, 4),
                "macro_f1_ci_high": None if macro_ci_high is None else round(macro_ci_high, 4),
                "exact_match": round(exact_match, 4),
                "job_family_accuracy": None if family_acc is None else round(family_acc, 4),
                "job_family_macro_f1": None if family_macro_f1 is None else round(family_macro_f1, 4),
                "ai_accuracy": None if ai_acc is None else round(ai_acc, 4),
                "ai_precision": None if ai_p is None else round(ai_p, 4),
                "ai_recall": None if ai_r is None else round(ai_r, 4),
                "ai_f1": None if ai_f1 is None else round(ai_f1, 4),
            }
        )

        for key in keys:
            tp = fp = fn = 0
            support = 0
            for id_ in ids:
                gold_has = key in gold_sets_method[id_]
                pred_has = key in pred_sets[id_]
                support += int(gold_has)
                if gold_has and pred_has:
                    tp += 1
                elif not gold_has and pred_has:
                    fp += 1
                elif gold_has and not pred_has:
                    fn += 1
            precision = _safe_div(tp, tp + fp)
            recall = _safe_div(tp, tp + fn)
            f1 = _safe_div(2 * precision * recall, precision + recall)
            per_skill_rows.append(
                {
                    "method": method,
                    "skill": key,
                    "skill_name": names.get(key, key),
                    "support": support,
                    "tp": tp,
                    "fp": fp,
                    "fn": fn,
                    "precision": round(precision, 4),
                    "recall": round(recall, 4),
                    "f1": round(f1, 4),
                }
            )

        error_rows: list[dict[str, Any]] = []
        for id_ in ids:
            gold = gold_sets_method[id_]
            pred = pred_sets[id_]
            family_g = job_family_gold.get(id_)
            family_p = str(pred_map[id_].get("job_family", ""))
            ai_g = ai_gold.get(id_)
            ai_p_value = bool(pred_map[id_].get("ai_related"))
            missing_skills = sorted(gold - pred)
            extra_skills = sorted(pred - gold)
            family_wrong = family_g is not None and family_g != family_p
            ai_wrong = ai_g is not None and ai_g != ai_p_value
            if not missing_skills and not extra_skills and not family_wrong and not ai_wrong:
                continue
            raw = raw_rows.get(id_, {})
            error_rows.append(
                {
                    "method": method,
                    "id": id_,
                    "job_title": raw.get("job_title", ""),
                    "job_family_gold": family_g or "",
                    "job_family_pred": family_p,
                    "ai_gold": "" if ai_g is None else int(ai_g),
                    "ai_pred": int(ai_p_value),
                    "gold_skills": ";".join(sorted(gold)),
                    "pred_skills": ";".join(sorted(pred)),
                    "missing_skills": ";".join(missing_skills),
                    "extra_skills": ";".join(extra_skills),
                    "error_count": len(missing_skills) + len(extra_skills) + int(family_wrong) + int(ai_wrong),
                    "error_category": "",
                }
            )
        error_rows.sort(key=lambda r: (-r["error_count"], r["id"]))
        error_path = metrics_dir / f"errors_{method}.csv"
        with error_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(error_rows[0].keys()) if error_rows else [
                "method", "id", "job_title", "job_family_gold", "job_family_pred",
                "ai_gold", "ai_pred", "gold_skills", "pred_skills",
                "missing_skills", "extra_skills", "error_count", "error_category",
            ])
            writer.writeheader()
            writer.writerows(error_rows)
        print(f"[evaluate] {method}: n={len(ids)} micro_f1={micro_f1:.3f} macro_f1={macro_f1:.3f} errors={len(error_rows)}")

    if not summary_rows:
        raise SystemExit("评估失败：没有成功评估的方法。")

    summary_path = metrics_dir / "eval_summary.csv"
    with summary_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    per_skill_path = metrics_dir / "per_skill_metrics.csv"
    with per_skill_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(per_skill_rows[0].keys()))
        writer.writeheader()
        writer.writerows(per_skill_rows)

    lines = [
        "| 方法 | n | Micro P | Micro R | Micro F1 (95% CI) | Macro F1 (95% CI) | 精确匹配率 | 岗位类别准确率 | AI相关F1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary_rows:
        micro_ci = ""
        if row["micro_f1_ci_low"] is not None:
            micro_ci = f" ({row['micro_f1_ci_low']:.3f}~{row['micro_f1_ci_high']:.3f})"
        macro_ci = ""
        if row["macro_f1_ci_low"] is not None:
            macro_ci = f" ({row['macro_f1_ci_low']:.3f}~{row['macro_f1_ci_high']:.3f})"
        lines.append(
            "| {method} | {n} | {mp:.3f} | {mr:.3f} | {mf:.3f}{mc} | {maf:.3f}{maci} | {ex:.3f} | {jf} | {ai} |".format(
                method=row["method"],
                n=row["n"],
                mp=row["micro_precision"],
                mr=row["micro_recall"],
                mf=row["micro_f1"],
                mc=micro_ci,
                maf=row["macro_f1"],
                maci=macro_ci,
                ex=row["exact_match"],
                jf="-" if row["job_family_accuracy"] is None else f"{row['job_family_accuracy']:.3f}",
                ai="-" if row["ai_f1"] is None else f"{row['ai_f1']:.3f}",
            )
        )
    md_path = metrics_dir / "eval_summary.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    error_category_path = metrics_dir / "error_categories.csv"
    if not error_category_path.exists():
        categories = [
            "漏抽隐含技能",
            "同义词/缩写/中英混写",
            "粒度不一致",
            "否定/条件误判",
            "幻觉/过度推断",
            "格式/截断",
            "岗位类别混淆",
            "长文本丢失",
            "其他",
        ]
        with error_category_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(
                f, fieldnames=["category", "count", "example_id", "example", "notes"]
            )
            writer.writeheader()
            for category in categories:
                writer.writerow(
                    {
                        "category": category,
                        "count": 0,
                        "example_id": "",
                        "example": "",
                        "notes": "",
                    }
                )

    print(f"[evaluate] summary -> {summary_path}")
    print(f"[evaluate] per-skill -> {per_skill_path}")
    print(f"[evaluate] markdown -> {md_path}")
    return summary_rows
