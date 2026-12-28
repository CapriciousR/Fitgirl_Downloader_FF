#!/usr/bin/env python3
"""
Single script: FitGirl page URL -> extract FuckingFast links -> resolve one -> download one -> next
"""

import subprocess
import sys
import time
from pathlib import Path
import re
import requests
from bs4 import BeautifulSoup

BYPASS_DIR = Path("./fuckingfast_bypass")
DOWNLOAD_DIR = Path("./downloads")
FF_URLS_FILE = Path("./ff_urls.txt")

ARIA2_CONNECTIONS = 1
ARIA2_SPLIT = 1


def extract_ff_links_from_fitgirl(fitgirl_url: str) -> bool:
    print(f"[EXTRACT] Fetching FitGirl page: {fitgirl_url}")

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
    }

    try:
        resp = requests.get(fitgirl_url, headers=headers, timeout=30)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"[EXTRACT FAILED] {e}")
        return False

    soup = BeautifulSoup(resp.text, "html.parser")

    links = []
    seen = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        # Match fuckingfast.co page links (not dl.fuckingfast.co direct links)
        if re.match(r"^https?://fuckingfast\.co/[A-Za-z0-9]+", href):
            # Strip fragment (#filename.rar) — keep only the page URL
            page_url = href.split("#", 1)[0]
            if page_url not in seen:
                seen.add(page_url)
                links.append(page_url)

    if not links:
        print("[EXTRACT FAILED] No FuckingFast links found on page")
        return False

    FF_URLS_FILE.write_text("\n".join(links) + "\n", encoding="utf-8")
    print(f"[EXTRACT OK] {len(links)} FuckingFast links -> {FF_URLS_FILE}")
    return True

def resolve_one(url: str) -> str | None:
    """
    Resolve a single FuckingFast page URL to a direct download link.
    Uses lsnrs/fuckingfast_bypass's debug.py via subprocess.
    """
    tmp_urls = BYPASS_DIR / "urls.txt"
    tmp_urls.write_text(url + "\n", encoding="utf-8")

    import os
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    result = subprocess.run(
        [sys.executable, "-X", "utf8", "debug.py"],
        cwd=str(BYPASS_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        env=env,
    )

    if result.returncode != 0:
        print(f"[RESOLVE FAILED] {url}")
        print(result.stderr[-500:] if result.stderr else "(no stderr)")
        return None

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
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        "aria2c",
        "-x", str(ARIA2_CONNECTIONS),
        "-s", str(ARIA2_SPLIT),
        "--max-concurrent-downloads=1",
        "--continue=true",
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
    if len(sys.argv) < 2:
        print("Usage: python script.py <fitgirl_page_url>")
        sys.exit(1)

    fitgirl_url = sys.argv[1]

    # Step 1: Extract FuckingFast page links from FitGirl page
    if not extract_ff_links_from_fitgirl(fitgirl_url):
        sys.exit(1)

    # Step 2: Read extracted links and run serial download loop
    urls = [
        line.strip()
        for line in FF_URLS_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]

    print(f"\n[START] {len(urls)} links, strictly serial (resolve one -> download -> next)")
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
        time.sleep(2)

    print("\n" + "=" * 60)
    print(f"Finished. Success: {len(urls) - len(failed)}/{len(urls)}")

    if failed:
        print("\nFailed links:")
        for u in failed:
            print(u)
        (BYPASS_DIR / "failed_rerun.txt").write_text("\n".join(failed), encoding="utf-8")


if __name__ == "__main__":
    main()