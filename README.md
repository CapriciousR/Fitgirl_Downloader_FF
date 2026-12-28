# FitGirl → FuckingFast Serial Downloader

A single-script orchestrator that takes a FitGirl repack page URL, extracts all
FuckingFast part links, resolves each one to a direct download URL, and downloads
them **strictly one at a time** — resolving one link, downloading it, then moving
to the next.

This avoids the two failure modes people hit with FuckingFast:

- **Cloudflare rate limiting (HTTP 429)** from resolving dozens of links at once.
- **Broken multi-connection downloads** — FuckingFast's CDN misbehaves with
  Range requests, so each file is fetched over a single connection.

---

## How it works

```
FitGirl page URL
      │
      ▼
[1] Extract FuckingFast page links (requests + BeautifulSoup)
      │
      ▼
ff_urls.txt  (one https://fuckingfast.co/<id> per line)
      │
      ▼
[2] For each link, in order:
      ├─ resolve → direct URL via lsnrs/fuckingfast_bypass (Playwright)
      ├─ download → aria2c -x1 -s1 --max-concurrent-downloads=1
      └─ wait for completion, then next link
```

The resolution step handles Cloudflare Turnstile and FuckingFast's HTMX
two-click flow, capturing the `hx-redirect` response header that carries the
real `dl.fuckingfast.co` link. That logic lives in
[`lsnrs/fuckingfast_bypass`](https://github.com/lsnrs/fuckingfast_bypass) and is
invoked as a subprocess — this repo does not reimplement it.

---

## Requirements

### Python packages

```txt
requests>=2.31.0
beautifulsoup4>=4.12.0
playwright>=1.40.0
```

Install:

```bash
pip install -r requirements.txt
playwright install chromium
```

### External tools

- **aria2c** — not a Python package. Install separately:
  - Windows: `winget install aria2.aria2` (or download from https://aria2.github.io/)
  - macOS: `brew install aria2`
  - Linux: `apt install aria2`
- **Git** — to clone the bypass helper.

### The bypass helper

This script depends on `lsnrs/fuckingfast_bypass` being cloned alongside it:

```bash
git clone https://github.com/lsnrs/fuckingfast_bypass.git
cd fuckingfast_bypass
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

Expected directory layout:

```
your-project/
├── downloader.py
├── requirements.txt
├── fuckingfast_bypass/     ← cloned repo
│   ├── debug.py
│   └── ...
└── downloads/              ← created automatically
```

---

## Usage

```bash
python downloader.py https://fitgirl-repacks.site/the-mound-omen-of-cthulhu/
```

What happens:

1. The FitGirl page is fetched and all `https://fuckingfast.co/<id>` anchors are
   extracted (fragments like `#...part10.rar` are stripped, duplicates removed)
   and written to `ff_urls.txt`.
2. For each link in order: resolve → download → next.
3. Failed links are listed at the end and saved to
   `fuckingfast_bypass/failed_rerun.txt` so you can retry just those.

### Options (edit the constants at the top of `downloader.py`)

| Constant | Default | Meaning |
|---|---|---|
| `ARIA2_CONNECTIONS` | `1` | Connections per server (`-x`). Keep at 1. |
| `ARIA2_SPLIT` | `1` | Connections per file (`-s`). Keep at 1. |
| `DOWNLOAD_DIR` | `./downloads` | Where files are saved. |

---

## Important notes

### A visible browser window will pop up

The resolution step launches a **headed** Chromium window because Cloudflare's
Turnstile challenge is far more reliable in a real browser than headless. Do not
close the window — let it finish on its own. If a challenge appears, you may
need to click it manually once.

### Windows UTF-8 encoding

`lsnrs/fuckingfast_bypass/debug.py` prints a `→` character, which crashes on
Windows' default `cp1252` console encoding. The script works around this by
passing `PYTHONUTF8=1` / `PYTHONIOENCODING=utf-8` to the subprocess and decoding
with `encoding="utf-8", errors="replace"`. If you still see
`UnicodeEncodeError`, add these two lines near the top of `debug.py`:

```python
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")
```

### Rate limiting

FuckingFast enforces **IP-level rate limits** when too many requests arrive in a
short burst. This is **not a daily quota** — it's an HTTP 429 with a cooldown of
roughly 45–60 minutes. The script mitigates this by:

- resolving only one link at a time (no batch resolution),
- downloading with a single connection,
- sleeping 2 seconds between files.

If a link still fails, it's recorded in `failed_rerun.txt`; wait for the cooldown
and re-run with that file as input.

### No daily download cap

There is no daily download size limit. A 23 GB game with 100+ parts will
complete as long as you keep concurrency low. Do not raise `ARIA2_CONNECTIONS`
or `ARIA2_SPLIT` — the CDN breaks on Range requests.

### `uv` is not required

An earlier version of this script called `uv run ... scrape-fitgirl` from
`fitgirl-ddl-ng`. That dependency has been removed; link extraction is now done
inline with `requests` + `BeautifulSoup`. You do not need `uv` or
`fitgirl-ddl-ng` installed.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `FileNotFoundError: [WinError 2]` for `uv` | Old script version calling `uv` | Update to the current script (inline extraction) |
| `UnicodeEncodeError: 'charmap' codec...` | Windows cp1252 vs `→` | See "Windows UTF-8 encoding" above |
| `[RESOLVE FAILED]` for every link | `debug.py` crashing or Cloudflare blocking | Run `python debug.py` manually inside `fuckingfast_bypass/` to see the real error |
| `[DOWNLOAD FAILED] aria2c exited with ...` | aria2c not installed or link expired | Check `aria2c --version`; re-resolve expired links |
| Extraction returns 0 links | FitGirl page changed structure or links are JS-rendered | Inspect the page HTML; if JS-rendered, switch extraction to Playwright |

---

## Limitations

- **FitGirl pages only** — the extractor matches `fuckingfast.co/<id>` anchors on
  the given page. It does not follow paste links or mirror pages.
- **Headed browser required** — this cannot run fully headless in practice.
- **Direct links expire** — resolve and download must happen close together; the
  script does this naturally by resolving one at a time.
- **No resume across runs** — if interrupted, re-running will re-download
  completed parts unless aria2c's `--continue` finds the `.aria2` control file
  in `downloads/`.

---

## Legal

This tool is for downloading files you have the right to access. It does not
host, distribute, or crack anything. Use responsibly and in accordance with
applicable law.