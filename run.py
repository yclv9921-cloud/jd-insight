"""Command line entry point for the jd-insight three-day workflow."""

from __future__ import annotations

import argparse
import importlib.util
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Make Chinese log messages readable when output is piped or redirected.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="jd-insight: 网工/网安招聘JD采集、抽取、评估与可视化"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_prepare = sub.add_parser("prepare", help="清洗、解析并脱敏 data/raw 中的JD")
    p_prepare.add_argument("--raw-dir", default="data/raw")
    p_prepare.add_argument("--out", default="data/processed/jd_clean.jsonl")
    p_prepare.add_argument("--csv-out", default="data/processed/jd_clean.csv")
    p_prepare.add_argument("--funnel-out", default="reports/metrics/cleaning_funnel.json")
    p_prepare.add_argument("--min-chars", type=int, default=80)
    p_prepare.add_argument("--min-cjk-ratio", type=float, default=0.0)
    p_prepare.add_argument("--limit", type=int, default=None)

    p_annotation = sub.add_parser("annotation", help="从清洗数据中抽样生成标注CSV")
    p_annotation.add_argument("--clean", default="data/processed/jd_clean.jsonl")
    p_annotation.add_argument("--n", type=int, default=60)
    p_annotation.add_argument("--seed", type=int, default=42)
    p_annotation.add_argument("--template", default="data/annotations/annotation_template.csv")
    p_annotation.add_argument("--gold", default="data/annotations/gold.csv")

    p_extract = sub.add_parser("extract", help="调用本地Ollama模型做JD抽取")
    p_extract.add_argument("--input", default="data/processed/jd_clean.jsonl")
    p_extract.add_argument("--out", default="data/predictions/qwen.jsonl")
    p_extract.add_argument("--model", default="qwen2.5:7b")
    p_extract.add_argument("--method", default="qwen")
    p_extract.add_argument("--prompt", default="prompts/extract_v1.txt")
    p_extract.add_argument("--cache-dir", default="data/cache/llm")
    p_extract.add_argument("--temperature", type=float, default=0.0)
    p_extract.add_argument("--seed", type=int, default=42)
    p_extract.add_argument("--num-ctx", type=int, default=8192)
    p_extract.add_argument("--limit", type=int, default=None)
    p_extract.add_argument("--force", action="store_true")

    p_regex = sub.add_parser("regex", help="运行词典/正则baseline")
    p_regex.add_argument("--input", default="data/processed/jd_clean.jsonl")
    p_regex.add_argument("--out", default="data/predictions/regex.jsonl")

    p_eval = sub.add_parser("evaluate", help="计算精确率、召回率、F1和误差清单")
    p_eval.add_argument("--gold", default="data/annotations/gold.csv")
    p_eval.add_argument("--metrics-dir", default="reports/metrics")
    p_eval.add_argument("--boot", type=int, default=1000)
    p_eval.add_argument("--seed", type=int, default=42)
    p_eval.add_argument("--pred", nargs="+", default=None)

    p_analyze = sub.add_parser("analyze", help="技能统计、聚类和图表")
    p_analyze.add_argument("--clean", default="data/processed/jd_clean.jsonl")
    p_analyze.add_argument("--pred", default="data/predictions/qwen.jsonl")
    p_analyze.add_argument("--metrics-dir", default="reports/metrics")
    p_analyze.add_argument("--figures-dir", default="reports/figures")
    p_analyze.add_argument("--clusters", type=int, default=4)
    p_analyze.add_argument("--top-n", type=int, default=15)

    sub.add_parser("check", help="检查Python依赖、Ollama和关键文件")
    return parser


def check_environment() -> None:
    print(f"Python: {sys.version.split()[0]}")
    for package in ("pandas", "numpy", "matplotlib", "seaborn", "scipy", "ollama"):
        print(f"{package}: {'OK' if importlib.util.find_spec(package) else 'MISSING'}")
    print(f"ollama executable: {shutil.which('ollama') or 'NOT FOUND'}")
    for path in (
        "data/raw",
        "data/processed/jd_clean.jsonl",
        "data/annotations/gold.csv",
        "data/predictions/qwen.jsonl",
        "data/predictions/regex.jsonl",
    ):
        print(f"{path}: {'EXISTS' if Path(path).exists() else 'MISSING'}")


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "prepare":
        from src.prepare_data import prepare

        prepare(
            raw_dir=args.raw_dir,
            out_path=args.out,
            csv_out=args.csv_out,
            funnel_out=args.funnel_out,
            min_chars=args.min_chars,
            min_cjk_ratio=args.min_cjk_ratio,
            limit=args.limit,
        )
    elif args.command == "annotation":
        from src.annotation import create_annotation_template

        create_annotation_template(
            clean_path=args.clean,
            template_path=args.template,
            gold_path=args.gold,
            sample_size=args.n,
            seed=args.seed,
        )
    elif args.command == "extract":
        from src.extract_llm import extract_llm

        extract_llm(
            clean_path=args.input,
            out_path=args.out,
            model=args.model,
            method=args.method,
            prompt_path=args.prompt,
            cache_dir=args.cache_dir,
            temperature=args.temperature,
            seed=args.seed,
            num_ctx=args.num_ctx,
            limit=args.limit,
            force=args.force,
        )
    elif args.command == "regex":
        from src.regex_baseline import run_regex_baseline

        run_regex_baseline(clean_path=args.input, out_path=args.out)
    elif args.command == "evaluate":
        from src.evaluate import evaluate

        evaluate(
            gold_path=args.gold,
            pred_paths=args.pred,
            metrics_dir=args.metrics_dir,
            n_boot=args.boot,
            seed=args.seed,
        )
    elif args.command == "analyze":
        from src.analyze import run_analysis

        run_analysis(
            clean_path=args.clean,
            pred_path=args.pred,
            metrics_dir=args.metrics_dir,
            figures_dir=args.figures_dir,
            n_clusters=args.clusters,
            top_n=args.top_n,
        )
    elif args.command == "check":
        check_environment()


if __name__ == "__main__":
    main()
