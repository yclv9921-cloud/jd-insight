"""Skill statistics, co-occurrence clustering and report figures."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, fcluster, leaves_list, linkage
from scipy.spatial.distance import squareform

from .skills import load_app_config, load_skill_config, skill_name_map, skill_keys


def _read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _setup_plotting():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns
    from matplotlib import font_manager

    available = {font.name for font in font_manager.fontManager.ttflist}
    candidates = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans SC",
        "Noto Sans CJK SC",
        "Source Han Sans SC",
        "PingFang SC",
        "Arial Unicode MS",
        "DejaVu Sans",
    ]
    sns.set_style("whitegrid")
    for name in candidates:
        if name in available:
            plt.rcParams["font.sans-serif"] = [name]
            break
    plt.rcParams["axes.unicode_minus"] = False
    return plt, sns


def _markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    lines.extend("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows)
    return "\n".join(lines)


def run_analysis(
    clean_path: str | Path = "data/processed/jd_clean.jsonl",
    pred_path: str | Path = "data/predictions/qwen.jsonl",
    metrics_dir: str | Path = "reports/metrics",
    figures_dir: str | Path = "reports/figures",
    n_clusters: int = 4,
    top_n: int = 15,
) -> dict[str, Any]:
    app = load_app_config()
    config = load_skill_config()
    keys = skill_keys(config)
    names = skill_name_map(config)
    metrics_dir = Path(metrics_dir)
    figures_dir = Path(figures_dir)
    metrics_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)
    plt, sns = _setup_plotting()

    clean_records = _read_jsonl(clean_path)
    pred_records = _read_jsonl(pred_path)
    pred_map = {str(p.get("id")): p for p in pred_records}
    matched = [(rec, pred_map[str(rec.get("id"))]) for rec in clean_records if str(rec.get("id")) in pred_map]
    if not matched:
        raise SystemExit("没有匹配的清洗数据与预测结果，请检查 id 或预测文件。")

    n = len(matched)
    family_counter = Counter()
    skill_counter: Counter[str] = Counter()
    matrix_rows: list[dict[str, int]] = []
    family_skill_rows: list[dict[str, Any]] = []
    ai_rows: list[dict[str, Any]] = []
    for rec, pred in matched:
        family = str(pred.get("job_family") or "其他")
        family_counter[family] += 1
        skills = {key for key in (pred.get("skills") or []) if key in keys}
        for key in skills:
            skill_counter[key] += 1
            family_skill_rows.append({"job_family": family, "skill": key})
        row = {"id": rec.get("id"), "job_family": family}
        row.update({key: int(key in skills) for key in keys})
        matrix_rows.append(row)
        ai_rows.append(
            {
                "job_family": family,
                "ai_related": bool(pred.get("ai_related")),
            }
        )

    matrix = pd.DataFrame(matrix_rows).set_index("id")[keys]
    frequency_rows = []
    for key in keys:
        count = int(skill_counter.get(key, 0))
        frequency_rows.append(
            {
                "skill": key,
                "name": names.get(key, key),
                "count": count,
                "pct": round(count / n * 100, 2) if n else 0.0,
            }
        )
    frequency = pd.DataFrame(frequency_rows).sort_values("count", ascending=False)
    frequency.to_csv(metrics_dir / "skill_frequency.csv", index=False, encoding="utf-8-sig")

    family_df = pd.DataFrame(
        [{"job_family": family, "count": count} for family, count in family_counter.most_common()]
    )
    if not family_df.empty:
        family_df["pct"] = (family_df["count"] / n * 100).round(2)
    family_df.to_csv(metrics_dir / "family_distribution.csv", index=False, encoding="utf-8-sig")

    family_skill_df = pd.DataFrame(family_skill_rows)
    if not family_skill_df.empty:
        family_skill_grouped = (
            family_skill_df.groupby(["job_family", "skill"]).size().reset_index(name="count")
        )
        # The percentage denominator should be the number of JDs in the family,
        # not the number of unique skills mentioned by that family.
        family_sizes = {
            family: family_counter[family]
            for family in family_skill_df["job_family"].unique()
        }
        family_skill_grouped["pct_within_family"] = family_skill_grouped.apply(
            lambda row: round(
                row["count"] / max(family_sizes.get(row["job_family"], 1), 1) * 100, 2
            ),
            axis=1,
        )
        family_skill_grouped.to_csv(
            metrics_dir / "skill_by_family.csv", index=False, encoding="utf-8-sig"
        )

    cooccurrence = matrix.T.dot(matrix).astype(int)
    cooccurrence_out = cooccurrence.reset_index().rename(columns={"index": "skill"})
    cooccurrence_out.to_csv(
        metrics_dir / "skill_cooccurrence.csv", index=False, encoding="utf-8-sig"
    )

    co = cooccurrence.values.astype(float)
    counts = np.diag(co)
    union = counts[:, None] + counts[None, :] - co
    jaccard = np.divide(co, union, out=np.zeros_like(co), where=union > 0)
    jaccard_df = pd.DataFrame(jaccard, index=keys, columns=keys)
    jaccard_df.reset_index().rename(columns={"index": "skill"}).to_csv(
        metrics_dir / "skill_jaccard.csv", index=False, encoding="utf-8-sig"
    )
    dist = 1.0 - jaccard
    np.fill_diagonal(dist, 0.0)
    linkage_matrix = linkage(squareform(dist, checks=False), method="average")
    k = max(2, min(int(n_clusters), len(keys)))
    cluster_ids = fcluster(linkage_matrix, t=k, criterion="maxclust")
    order = list(leaves_list(linkage_matrix))
    cluster_df = pd.DataFrame({"skill": keys, "name": [names[k_] for k_ in keys], "cluster": cluster_ids})
    cluster_sizes = cluster_df.groupby("cluster")["skill"].apply(list).to_dict()
    cluster_rows = []
    for cluster_id, members in sorted(cluster_sizes.items()):
        members_sorted = sorted(members, key=lambda x: skill_counter.get(x, 0), reverse=True)
        cluster_rows.append(
            {
                "cluster": int(cluster_id),
                "top_skills": "、".join(names.get(x, x) for x in members_sorted[:3]),
                "members": ";".join(members_sorted),
                "member_names": "、".join(names.get(x, x) for x in members_sorted),
            }
        )
    pd.DataFrame(cluster_rows).to_csv(
        metrics_dir / "skill_clusters.csv", index=False, encoding="utf-8-sig"
    )

    ai_df = pd.DataFrame(ai_rows)
    ai_overall = int(ai_df["ai_related"].sum()) if not ai_df.empty else 0
    ai_rate_rows = [
        {
            "scope": "全部",
            "n": n,
            "ai_related_count": ai_overall,
            "ai_related_rate": round(ai_overall / n * 100, 2) if n else 0.0,
        }
    ]
    if not ai_df.empty:
        for family, group in ai_df.groupby("job_family"):
            ai_rate_rows.append(
                {
                    "scope": family,
                    "n": len(group),
                    "ai_related_count": int(group["ai_related"].sum()),
                    "ai_related_rate": round(group["ai_related"].mean() * 100, 2),
                }
            )
    ai_rate_df = pd.DataFrame(ai_rate_rows)
    ai_rate_df.to_csv(metrics_dir / "ai_related_rate.csv", index=False, encoding="utf-8-sig")

    salary_rows = []
    for rec, pred in matched:
        salary = rec.get("salary_mid_monthly")
        if salary is not None and not pd.isna(salary):
            salary_rows.append(
                {"job_family": str(pred.get("job_family") or "其他"), "salary_mid_monthly": float(salary)}
            )
    salary_df = pd.DataFrame(salary_rows)
    if not salary_df.empty:
        salary_stats = (
            salary_df.groupby("job_family")["salary_mid_monthly"]
            .agg(
                count="count",
                median="median",
                mean="mean",
                p25=lambda s: s.quantile(0.25),
                p75=lambda s: s.quantile(0.75),
            )
            .reset_index()
        )
        salary_stats = salary_stats.round(0)
        salary_stats.to_csv(metrics_dir / "salary_by_family.csv", index=False, encoding="utf-8-sig")
    else:
        salary_stats = pd.DataFrame(columns=["job_family", "count", "median", "mean", "p25", "p75"])

    city_counter = Counter(str(rec.get("city") or "未知") for rec, _ in matched)
    city_df = pd.DataFrame(
        [{"city": city, "count": count} for city, count in city_counter.most_common(20)]
    )
    city_df.to_csv(metrics_dir / "city_distribution.csv", index=False, encoding="utf-8-sig")

    # Figure 1: cleaning steps
    funnel_path = metrics_dir / "cleaning_funnel.json"
    if funnel_path.exists():
        funnel = json.loads(funnel_path.read_text(encoding="utf-8"))
        raw = int(funnel.get("raw_records", 0))
        after_empty = raw - int(funnel.get("empty_text", 0))
        after_dedupe = after_empty - int(funnel.get("duplicates", 0))
        after_length = after_dedupe - int(funnel.get("too_short", 0))
        after_lang = after_length - int(funnel.get("language_filtered", 0))
        final = int(funnel.get("final", after_lang))
        labels = ["原始记录", "去空文本", "去重", "长度过滤", "语言过滤", "最终进入分析"]
        values = [raw, after_empty, after_dedupe, after_length, after_lang, final]
        plt.figure(figsize=(9, 4.5))
        bars = plt.barh(labels, values, color="#4C78A8")
        plt.gca().invert_yaxis()
        plt.title("JD 清洗流程与留存数量")
        plt.xlabel("记录数")
        for bar, value in zip(bars, values):
            plt.text(bar.get_width() + max(values) * 0.01, bar.get_y() + bar.get_height() / 2, str(value), va="center")
        plt.tight_layout()
        plt.savefig(figures_dir / "fig1_cleaning_steps.png", dpi=200, bbox_inches="tight")
        plt.close()

    # Figure 2: top skills
    top = frequency.head(top_n).sort_values("count")
    plt.figure(figsize=(10, max(4.5, 0.42 * len(top) + 1.5)))
    bars = plt.barh(top["name"], top["count"], color="#4C78A8")
    plt.title(f"技能提及频次 Top {len(top)}（n={n}）")
    plt.xlabel("提及该技能的 JD 数")
    for bar, count, pct in zip(bars, top["count"], top["pct"]):
        plt.text(bar.get_width() + max(top["count"]) * 0.01, bar.get_y() + bar.get_height() / 2, f"{count} ({pct:.1f}%)", va="center", fontsize=8)
    plt.tight_layout()
    plt.savefig(figures_dir / "fig2_top_skills.png", dpi=200, bbox_inches="tight")
    plt.close()

    # Figure 3: dendrogram
    plt.figure(figsize=(10, 8))
    dendrogram(
        linkage_matrix,
        labels=[names[key] for key in keys],
        orientation="left",
        leaf_font_size=9,
        color_threshold=0.7 * max(linkage_matrix[:, 2]),
    )
    plt.title("技能共现层次聚类树状图")
    plt.xlabel("距离（1 - Jaccard）")
    plt.tight_layout()
    plt.savefig(figures_dir / "fig3_skill_dendrogram.png", dpi=200, bbox_inches="tight")
    plt.close()

    # Figure 4: reordered co-occurrence heatmap
    ordered_skills = [keys[i] for i in order]
    heat = cooccurrence.loc[ordered_skills, ordered_skills]
    plt.figure(figsize=(13, 11))
    sns.heatmap(
        heat,
        annot=True,
        fmt="d",
        cmap="Blues",
        square=True,
        linewidths=0.5,
        cbar_kws={"shrink": 0.8},
        xticklabels=[names[key] for key in ordered_skills],
        yticklabels=[names[key] for key in ordered_skills],
    )
    plt.title("技能共现矩阵（按层次聚类排序）")
    plt.xticks(rotation=45, ha="right")
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(figures_dir / "fig4_skill_cooccurrence.png", dpi=200, bbox_inches="tight")
    plt.close()

    # Figure 5: family x top skills heatmap
    top_keys = frequency.head(top_n)["skill"].tolist()
    if not family_skill_df.empty and top_keys:
        pivot = (
            family_skill_df.groupby(["job_family", "skill"]).size().unstack(fill_value=0)
            .reindex(columns=top_keys, fill_value=0)
        )
        row_counts = pd.Series({family: family_counter[family] for family in pivot.index})
        pct = pivot.div(row_counts, axis=0) * 100
        family_order = [f for f, _ in family_counter.most_common() if f in pct.index]
        pct = pct.reindex(family_order)
        plt.figure(figsize=(13, max(4.5, 0.55 * len(pct) + 2)))
        sns.heatmap(
            pct,
            annot=True,
            fmt=".0f",
            cmap="YlGnBu",
            linewidths=0.5,
            cbar_kws={"label": "家族内 JD 占比(%)"},
            xticklabels=[names.get(key, key) for key in pct.columns],
        )
        plt.title("岗位类别 × 技能占比热力图（%）")
        plt.xticks(rotation=45, ha="right")
        plt.yticks(rotation=0)
        plt.tight_layout()
        plt.savefig(figures_dir / "fig5_family_skill_heatmap.png", dpi=200, bbox_inches="tight")
        plt.close()

    # Figure 6: AI-related rate by family
    if len(ai_rate_df) > 1:
        plot_ai = ai_rate_df[ai_rate_df["scope"] != "全部"].sort_values("ai_related_rate")
        if not plot_ai.empty:
            plt.figure(figsize=(9, max(3.5, 0.5 * len(plot_ai) + 1)))
            bars = plt.barh(plot_ai["scope"], plot_ai["ai_related_rate"], color="#F58518")
            plt.title("各岗位类别中提及 AI/LLM 的 JD 比例")
            plt.xlabel("占比 (%)")
            for bar, value in zip(bars, plot_ai["ai_related_rate"]):
                plt.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2, f"{value:.1f}%", va="center", fontsize=8)
            plt.xlim(0, max(100, plot_ai["ai_related_rate"].max() + 10))
            plt.tight_layout()
            plt.savefig(figures_dir / "fig6_ai_related_rate.png", dpi=200, bbox_inches="tight")
            plt.close()

    # Figure 7: model comparison
    summary_path = metrics_dir / "eval_summary.csv"
    if summary_path.exists():
        summary = pd.read_csv(summary_path)
        if len(summary) >= 2:
            x = np.arange(len(summary))
            width = 0.35
            plt.figure(figsize=(9, 4.5))
            plt.bar(x - width / 2, summary["micro_f1"], width, label="Micro F1", color="#4C78A8")
            plt.bar(x + width / 2, summary["macro_f1"], width, label="Macro F1", color="#F58518")
            plt.xticks(x, summary["method"])
            plt.ylim(0, 1.05)
            plt.ylabel("F1")
            plt.title("模型与正则基线对比")
            plt.legend()
            plt.tight_layout()
            plt.savefig(figures_dir / "fig7_method_comparison.png", dpi=200, bbox_inches="tight")
            plt.close()

    # Optional figure: error categories, only if the user filled counts
    err_path = metrics_dir / "error_categories.csv"
    if err_path.exists():
        err_df = pd.read_csv(err_path)
        if "count" in err_df.columns:
            err_df["count"] = pd.to_numeric(err_df["count"], errors="coerce").fillna(0)
            err_df = err_df[err_df["count"] > 0].sort_values("count")
            if not err_df.empty:
                plt.figure(figsize=(9, max(3.5, 0.45 * len(err_df) + 1)))
                bars = plt.barh(err_df["category"], err_df["count"], color="#E45756")
                plt.title("模型误差类型分布")
                plt.xlabel("错误条数")
                for bar, value in zip(bars, err_df["count"]):
                    plt.text(bar.get_width() + 0.2, bar.get_y() + bar.get_height() / 2, str(int(value)), va="center", fontsize=8)
                plt.tight_layout()
                plt.savefig(figures_dir / "fig8_error_categories.png", dpi=200, bbox_inches="tight")
                plt.close()

    # Summary markdown
    lines: list[str] = []
    lines.append("# 自动统计摘要")
    lines.append("")
    lines.append(f"- 进入分析的 JD 数：{n}")
    lines.append(f"- 清洗后总记录：{len(clean_records)}")
    lines.append(f"- 提及 AI/LLM 的 JD：{ai_overall} / {n}（{ai_overall / n * 100:.1f}%）")
    lines.append("")
    lines.append("## 岗位类别分布")
    lines.append(_markdown_table(["岗位类别", "数量", "占比"], [[r["job_family"], r["count"], f"{r['pct']:.1f}%"] for _, r in family_df.iterrows()]))
    lines.append("")
    lines.append("## Top 技能")
    lines.append(_markdown_table(["技能", "提及 JD 数", "占比"], [[r["name"], r["count"], f"{r['pct']:.1f}%"] for _, r in frequency.head(top_n).iterrows()]))
    lines.append("")
    lines.append("## 技能聚类")
    cluster_md = pd.DataFrame(cluster_rows)
    lines.append(_markdown_table(["簇", "代表技能", "全部成员"], [[r["cluster"], r["top_skills"], r["member_names"]] for _, r in cluster_md.iterrows()]))
    lines.append("")
    lines.append("## 各岗位类别 AI/LLM 提及率")
    lines.append(_markdown_table(["范围", "n", "提及数", "提及率"], [[r.scope, r.n, r.ai_related_count, f"{r.ai_related_rate:.1f}%"] for r in ai_rate_df.itertuples()]))
    lines.append("")
    if not salary_stats.empty:
        lines.append("## 薪资中位数（元/月，按岗位类别）")
        lines.append(_markdown_table(["岗位类别", "样本数", "中位数", "均值", "P25", "P75"], [[r.job_family, int(r.count), int(r.median), int(r.mean), int(r.p25), int(r.p75)] for r in salary_stats.itertuples()]))
        lines.append("")
    lines.append("## 生成图表")
    for figure in sorted(figures_dir.glob("*.png")):
        lines.append(f"- [{figure.name}](../figures/{figure.name})")
    lines.append("")
    (metrics_dir / "analysis_summary.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"[analyze] n={n}, AI mention={ai_overall / n * 100:.1f}%")
    print(f"[analyze] metrics -> {metrics_dir}")
    print(f"[analyze] figures -> {figures_dir}")
    return {
        "n": n,
        "ai_mention_rate": ai_overall / n * 100 if n else 0,
        "top_skills": frequency.head(top_n).to_dict("records"),
    }
