#!/usr/bin/env python3
"""
Strictly serial downloader for FuckingFast links.
Flow: resolve one link -> download with aria2c -> resolve next link.
"""

import subprocess
import sys
import time
from pathlib import Path
import os

# Paths
BYPASS_DIR = Path("./fuckingfast_bypass")
URLS_FILE = Path("./ff_urls.txt")       # Your FuckingFast links, one per line
DOWNLOAD_DIR = Path("./downloads")      # Where downloaded files go

# aria2c settings: single connection per file, no segmentation
ARIA2_CONNECTIONS = 1
ARIA2_SPLIT = 1


def resolve_one(url: str) -> str | None:
    tmp_urls = BYPASS_DIR / "urls.txt"
    tmp_urls.write_text(url + "\n", encoding="utf-8")

    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"          # Force child process to use UTF-8 mode
    env["PYTHONIOENCODING"] = "utf-8" # Force stdio to use UTF-8

    result = subprocess.run(
        [sys.executable, "-X", "utf8", "debug.py"],
        cwd=str(BYPASS_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",             # Parent process also decodes using UTF-8
        errors="replace",
        timeout=300,
        env=env,
    )

    if result.returncode != 0:
        print(f"[RESOLVE FAILED] {url}")
        print(result.stderr[-500:] if result.stderr else "(no stderr)")
        return None

    # Read the last line of direct_links.txt as the current link's result
    links_file = BYPASS_DIR / "direct_links.txt"
    if not links_file.exists():
        print(f"[RESOLVE FAILED] direct_links.txt not found for: {url}")
        return None

    lines = [
        line.strip()
        for line in links_file.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not lines:
        print(f"[RESOLVE FAILED] direct_links.txt is empty for: {url}")
        return None

    return lines[-1]


def download_with_aria2(direct_url: str, out_dir: Path) -> bool:
    """
    Download a single file with aria2c using one connection.
    Blocks until the download finishes.
    """
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        "aria2c",
        "-x", str(ARIA2_CONNECTIONS),      # connections per server
        "-s", str(ARIA2_SPLIT),             # connections per file
        "--max-concurrent-downloads=1",     # only one download at a time
        "--continue=true",                  # resume if interrupted
        "--dir", str(out_dir),
        "--auto-file-renaming=false",
        "--summary-interval=10",
        direct_url,
    ]

    print(f"[DOWNLOADING] {direct_url}")
    result = subprocess.run(cmd)

    if result.returncode != 0:
        print(f"[DOWNLOAD FAILED] aria2c exited with {result.returncode}")
        return False

    return True


def main():
    if not URLS_FILE.exists():
        print(f"Create {URLS_FILE} first, with one FuckingFast link per line.")
        sys.exit(1)

    urls = [
        line.strip()
        for line in URLS_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]

    print(f"Found {len(urls)} links. Processing strictly one at a time.")
    print("=" * 60)

    failed = []

    for idx, url in enumerate(urls, 1):
        print(f"\n[{idx}/{len(urls)}] Resolving: {url}")

        direct = resolve_one(url)
        if not direct:
            failed.append(url)
            print(f"[SKIPPED] Could not resolve")
            continue

        print(f"[DIRECT LINK] {direct}")

        ok = download_with_aria2(direct, DOWNLOAD_DIR)
        if not ok:
            failed.append(url)
            print(f"[SKIPPED] Download failed")
            continue

        print(f"[DONE] {url}")
        time.sleep(2)  # Small pause to reduce chance of hitting rate limits

    print("\n" + "=" * 60)
    print(f"Finished. Success: {len(urls) - len(failed)}/{len(urls)}")

    if failed:
        print("\nFailed links:")
        for u in failed:
            print(u)
        failed_file = BYPASS_DIR / "failed_rerun.txt"
        failed_file.write_text("\n".join(failed), encoding="utf-8")
        print(f"\nSaved failed links to: {failed_file}")


if __name__ == "__main__":
    main()