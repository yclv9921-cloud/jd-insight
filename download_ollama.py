r"""Download the official Ollama Windows installer from GitHub release assets.

The ollama.com download page can be slow or unavailable on some networks. This
script downloads the same official installer from the GitHub release asset and
verifies its SHA-256 checksum. It supports resume if the download is interrupted.

Usage:
    python download_ollama.py
    python download_ollama.py --version v0.6.8
    python download_ollama.py --version v0.40.25 --out D:\Downloads\OllamaSetup.exe
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import time
import urllib.request
from pathlib import Path

RELEASES = {
    "v0.5.7": {
        "sha256": "2d7f64175a859f3518631cd8805aa61a6bb87f9b1341d23ad05b18ce73bdc5d2",
        "size_mb": 745,
        "note": "最省流量；Qwen2.5 可用",
    },
    "v0.6.8": {
        "sha256": "946cf925bf2e6b7efc107fd69491ac8f3d809fcfdc032e12f40207ac6fc61266",
        "size_mb": 979,
        "note": "较新，体积适中",
    },
    "v0.40.25": {
        "sha256": "60604424688d1f4faf091db6fc83b7c995124f2f5880ef49385108cd8fad2489",
        "size_mb": 2011,
        "note": "最新版，但安装包较大",
    },
}


def download_installer(version: str, out: Path, max_bytes: int | None = None) -> Path:
    info = RELEASES[version]
    url = (
        f"https://github.com/ollama/ollama/releases/download/{version}/OllamaSetup.exe"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    existing = out.stat().st_size if out.exists() else 0

    headers = {"User-Agent": "OllamaSetupDownloader/1.0"}
    if existing:
        headers["Range"] = f"bytes={existing}-"
        print(f"[resume] 已有 {existing / 1024 / 1024:.1f} MB，尝试续传……")

    request = urllib.request.Request(url, headers=headers)
    try:
        response = urllib.request.urlopen(request, timeout=60)
    except Exception as exc:
        raise SystemExit(f"下载失败：{exc}\n\n请检查网络，或先关闭/切换加速器后重试。") from exc

    status = response.getcode()
    mode = "ab" if status == 206 and existing else "wb"
    if status == 200 and existing:
        print("[warn] 服务器不支持续传，将重新下载。")
    content_length = response.headers.get("Content-Length")
    total = None
    if content_length:
        total = int(content_length) + (existing if mode == "ab" else 0)

    done = existing if mode == "ab" else 0
    t0 = time.time()
    last_report = t0
    with out.open(mode) as f:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if max_bytes and done >= max_bytes:
                print(f"[test] 已下载前 {done / 1024 / 1024:.1f} MB，提前停止。")
                break
            now = time.time()
            if now - last_report >= 2:
                speed = (done - existing) / 1024 / 1024 / max(now - t0, 0.1)
                if total:
                    print(
                        f"{done / 1024 / 1024:7.1f} / {total / 1024 / 1024:.1f} MB "
                        f"({done / total * 100:5.1f}%)  {speed:.2f} MB/s",
                        end="\r",
                    )
                else:
                    print(f"{done / 1024 / 1024:7.1f} MB  {speed:.2f} MB/s", end="\r")
                last_report = now
    print()
    print(f"[done] 文件：{out}")
    print(f"[done] 大小：{out.stat().st_size / 1024 / 1024:.1f} MB")

    if max_bytes:
        return out

    digest = hashlib.sha256()
    with out.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    expected = info["sha256"]
    if actual.lower() != expected.lower():
        print("[warn] SHA-256 未通过校验。")
        print("  期望:", expected)
        print("  实际:", actual)
        print("  请删除文件后重新运行脚本。")
        raise SystemExit(1)
    print("[ok] SHA-256 校验通过。")
    print()
    print("下一步：双击运行该 exe，安装完成后重新打开 cmd，再执行：")
    print("  ollama --version")
    print("  ollama pull qwen2.5:7b")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default="v0.5.7", choices=sorted(RELEASES))
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="安装包保存路径；默认当前目录下的 OllamaSetup-<version>.exe",
    )
    parser.add_argument("--max-bytes", type=int, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args()
    out = args.out or Path(f"OllamaSetup-{args.version}.exe")
    info = RELEASES[args.version]
    print(f"使用官方 GitHub release：{args.version}（约 {info['size_mb']} MB）")
    print(f"说明：{info['note']}")
    download_installer(args.version, out, max_bytes=args.max_bytes)


if __name__ == "__main__":
    main()
