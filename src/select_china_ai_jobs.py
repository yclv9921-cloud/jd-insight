"""Select Chinese network/security job posts from Bingapplier/china-ai-jobs.

Source dataset: China AI Jobs Tracker (Bingapplier/china-ai-jobs), CC-BY-4.0,
snapshot 2026-09-26. It contains full JD text and is collected from official
recruitment sites of major Chinese AI companies.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

SOURCE_URL = (
    "https://hf-mirror.com/datasets/Bingapplier/china-ai-jobs/"
    "resolve/main/jobs-2026-09-26.parquet"
)
SOURCE_PAGE = "https://huggingface.co/datasets/Bingapplier/china-ai-jobs"
SOURCE_PATH = Path("data/raw/china_ai_jobs_2026-09-26.parquet")
OUT_PATH = Path("data/raw/china_ai_jobs_security_300.jsonl")
MANIFEST_PATH = Path("reports/metrics/data_source_manifest.json")

JOB_WORDS = (
    r"工程师|专家|经理|总监|负责人|研究员|研究|架构师|运营|研发|开发|产品|分析|"
    r"测试|评估|评测|审计|顾问|主管|组长|Leader|Lead|专员|管理员|科学家|算法|"
    r"架构|安全官|CISO|设计师"
)
SEC_KEYWORDS = (
    r"网络安全|信息安全|安全工程师|安全专家|安全研究员|安全运营|安全开发|安全研发|"
    r"安全架构|安全算法|安全产品|安全策略|安全治理|安全合规|安全中台|安全分析|"
    r"安全研究|安全技术|安全攻防|安全服务|安全解决方案|安全平台|安全审计|安全测试|"
    r"安全评估|安全经理|安全总监|安全负责人|数据安全|内容安全|AI安全|大模型安全|"
    r"模型安全|AI代码安全|代码安全|Agent安全|安全大模型|网络安全大模型|AI红队|"
    r"身份安全|零信任|IAM|访问控制|隐私|风控|安全"
)
NET_KEYWORDS = (
    r"网络工程师|网络架构|网络运维|网络规划|网络研发|网络算法|网络协议|网络自动化|"
    r"网络系统|网络专家|网络技术|网络开发|网络软件|数通|路由交换|SDN|骨干网|"
    r"传输网|边缘网络|高性能网络|云网络|DCN|AI网络|网络架构师|网络管理员"
)
EXCLUDE_ALWAYS = (
    r"安全员|安全生产|食品安全|环境安全|EHS|消防安全|安全环保|网络销售|网络营销|"
    r"销售网络|渠道网络|物流网络|供应链网络|服务网络|门店网络|招聘|HR|人力|行政|"
    r"法务|财务|功能安全|预期功能安全|SOTIF|全域安全|整车安全|车辆安全|汽车安全|"
    r"安全零部件|零部件|电气|机械|电池|车身|底盘|整车|结构|材料|工艺|制造|生产线|"
    r"厂房|设施|消防|环境|健康|机审|人审|审核|标注|数据运营|内容审核|广告风控|"
    r"广告审核|社区治理|客服|培训|产品|项目经理|项目专家|交付专家|售前|解决方案|"
    r"顾问|销售|商务|市场|渠道|体验运营|策略产品|用户运营|直播运营|模型运营|"
    r"账号治理|治理策略运营|内容治理|生态治理"
)
EXCLUDE_SEC_ONLY = r"信贷|金融|支付|交易|信用|理财|保险|投资|风控情报"
AI_PATTERN = (
    r"AI安全|大模型安全|模型安全|内容安全|AI代码安全|代码安全|Agent安全|安全大模型|"
    r"网络安全大模型|AI红队|智能安全|大模型.*风控|AI.*风控|大模型.*安全|内容风控|"
    r"风控.*大模型|AI.*安全"
)


def download_source(path: Path = SOURCE_PATH) -> None:
    import requests

    path.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(SOURCE_URL, stream=True, timeout=180) as response:
        response.raise_for_status()
        with path.open("wb") as f:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
    print(f"[source] downloaded {path}")


def has_role(title: str, keywords: str, extra_exclude: str = "") -> bool:
    title = str(title)
    pattern = EXCLUDE_ALWAYS + (("|" + extra_exclude) if extra_exclude else "")
    if re.search(pattern, title, flags=re.I):
        return False
    for segment in re.split(r"[-\u2013\u2014]", title):
        if re.search(keywords, segment, flags=re.I) and re.search(
            JOB_WORDS, segment, flags=re.I
        ):
            return True
    return False


def is_security(title: str) -> bool:
    title = str(title)
    if not has_role(title, SEC_KEYWORDS, EXCLUDE_SEC_ONLY):
        return False
    if "风控" in title and not re.search(
        r"安全|内容|大模型|AI风控|风控.*AI", title, flags=re.I
    ):
        return False
    return True


def is_network(title: str) -> bool:
    return has_role(title, NET_KEYWORDS)


def is_ai_security(title: str) -> bool:
    return re.search(AI_PATTERN, str(title), flags=re.I) is not None


def extract_experience(text: str) -> str:
    for pattern in (
        r"(\d{1,2}\s*[-~至—]\s*\d{1,2}\s*年)",
        r"(\d{1,2}\s*年以上)",
        r"(经验不限)",
        r"(应届)",
    ):
        match = re.search(pattern, text)
        if match:
            return re.sub(r"\s+", "", match.group(1))
    return ""


def extract_education(text: str) -> str:
    for label in ("博士", "硕士", "本科", "大专", "中专", "高中", "学历不限"):
        if label in text:
            return label
    return ""


def to_record(row: pd.Series) -> dict[str, Any]:
    text = str(row.get("jd_text") or "")
    return {
        "id": f"caj_{row.get('id')}",
        "job_title": str(row.get("title") or ""),
        "company": str(row.get("company") or ""),
        "city": str(row.get("location") or ""),
        "salary_text": "",
        "experience_text": extract_experience(text),
        "education": extract_education(text),
        "description": text,
        "requirements": "",
        "source_url": SOURCE_PAGE,
        "original_job_url": str(row.get("url") or ""),
        "collected_at": str(row.get("publish_date") or row.get("first_seen") or ""),
        "source_dataset": "Bingapplier/china-ai-jobs",
        "source_category_group": str(row.get("category_group") or ""),
        "recruit_type": str(row.get("recruit_type") or ""),
    }


def select_jobs(
    df: pd.DataFrame, total: int = 300, seed: int = 42
) -> tuple[list[pd.Series], dict[str, Any]]:
    df = df[(df["status"] == "active") & (df["recruit_type"].isin(["社招", "校招"]))].copy()
    df = df[df["jd_text"].fillna("").astype(str).str.len() >= 100].copy()
    df["_sec"] = df["title"].apply(is_security)
    df["_net"] = df["title"].apply(is_network)
    df["_ai"] = df["title"].apply(is_ai_security)

    candidates = df[df["_sec"] | df["_net"]].drop_duplicates("jd_hash").copy()
    net_pool = candidates[candidates["_net"]]
    ai_pool = candidates[(~candidates["_net"]) & candidates["_ai"]]
    other_pool = candidates[(~candidates["_net"]) & (~candidates["_ai"])]

    rng = random.Random(seed)
    selected: list[pd.Series] = []
    selected_hashes: set[str] = set()

    def take(pool: pd.DataFrame, n: int) -> None:
        if n <= 0 or pool.empty:
            return
        records = pool.sample(n=min(n, len(pool)), random_state=rng.randint(0, 10**9))
        for _, row in records.iterrows():
            h = str(row["jd_hash"])
            if h not in selected_hashes:
                selected_hashes.add(h)
                selected.append(row)

    take(net_pool, min(len(net_pool), total))
    remaining = total - len(selected)
    if remaining > 0:
        # Balance AI-security and traditional security/network roles.
        target_ai = remaining // 2
        target_other = remaining - target_ai
        n_ai = min(target_ai, len(ai_pool))
        n_other = min(target_other, len(other_pool))
        take(ai_pool, n_ai)
        take(other_pool, n_other)
        # If one stratum was short, fill from the other strata.
        if len(selected) < total:
            take(ai_pool, total - len(selected))
        if len(selected) < total:
            take(other_pool, total - len(selected))
        if len(selected) < total:
            take(net_pool, total - len(selected))

    selected_df = pd.DataFrame(selected).sort_values("id").reset_index(drop=True)
    stats = {
        "active_fulltime_jds_after_min_length": int(len(df)),
        "security_title_matches": int(df["_sec"].sum()),
        "network_title_matches": int(df["_net"].sum()),
        "ai_security_title_matches": int(df["_ai"].sum()),
        "candidate_union": int(len(candidates)),
        "candidate_unique_jd_hashes": int(candidates["jd_hash"].nunique()),
        "pool_sizes": {
            "network": int(len(net_pool)),
            "ai_security": int(len(ai_pool)),
            "other_security": int(len(other_pool)),
        },
        "selected": int(len(selected_df)),
        "selected_strata": {
            "network": int(selected_df["_net"].sum()),
            "ai_security": int((~selected_df["_net"] & selected_df["_ai"]).sum()),
            "other_security": int((~selected_df["_net"] & ~selected_df["_ai"]).sum()),
        },
        "seed": seed,
    }
    return [selected_df.iloc[i] for i in range(len(selected_df))], stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE_PATH)
    parser.add_argument("--out", type=Path, default=OUT_PATH)
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    parser.add_argument("--total", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()

    if not args.source.exists():
        if args.download:
            download_source(args.source)
        else:
            raise SystemExit(
                f"找不到 {args.source}。先运行：python src/select_china_ai_jobs.py --download"
            )

    df = pd.read_parquet(args.source)
    rows, stats = select_jobs(df, total=args.total, seed=args.seed)
    records = [to_record(row) for row in rows]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    manifest = {
        "source_dataset": "Bingapplier/china-ai-jobs",
        "source_url": SOURCE_URL,
        "source_page": SOURCE_PAGE,
        "license": "CC-BY-4.0",
        "snapshot": "2026-09-26",
        "selection_date": datetime.now(timezone.utc).isoformat(),
        "selection": (
            "active, 社招/校招, full-time only, jd_text >= 100 chars; title contains "
            "a network/security role phrase with a job-level word; exclude physical "
            "safety, logistics network, product/project/presales roles, content-review "
            "operations, internships, and finance-only risk roles; deduplicate by jd_hash; "
            "stratified sample: network + AI security + other security"
        ),
        "stats": stats,
        "output": str(args.out),
        "output_count": len(records),
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"[select] wrote {args.out} ({len(records)} records)")
    print(f"[select] manifest -> {args.manifest}")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
