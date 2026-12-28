# fuckingfast.co Direct Link Extractor

Extracts direct download links from `fuckingfast.co` by automating a real browser with Playwright. It solves the Cloudflare Turnstile challenge, performs the two-click download flow, and captures the direct `dl.fuckingfast.co` link returned via the HTMX `hx-redirect` header.

## Prerequisites

- **Python 3.9+**
- **Git**
- An active internet connection (Cloudflare challenge must be solvable)

## Setup

1. **Clone the repository**

   ```bash
   git clone https://github.com/lsnrs/fuckingfast_bypass.git
   cd fuckingfast_bypass
   ```

2. **Create and activate a virtual environment**

   ```bash
   python -m venv .venv
   ```

   - Windows (PowerShell): `.venv\Scripts\Activate.ps1`
   - Windows (CMD): `.venv\Scripts\activate.bat`
   - macOS/Linux: `source .venv/bin/activate`

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

   > The `playwright install chromium` command downloads the browser binary the script needs.

## Usage

### Batch mode (process a list of URLs)

1. Open `urls.txt` and paste your links (one per line). Lines starting with `-` are fine — the script strips them automatically.

   ```
   https://fuckingfast.co/abc123#filename.part1.rar
   https://fuckingfast.co/def456#filename.part2.rar
   ```

2. Run the script:

   ```bash
   python debug.py
   ```

3. A Chromium window opens and processes every URL automatically (no input needed). Progress is printed live:

   ```
   [1/62] .part101.rar ... [OK]
   [2/62] .part102.rar ... [OK]
   ...
   ```

4. Results are written to:
   - **`direct_links.txt`** — one direct download link per line.
   - **`failed_urls.txt`** — any URLs that could not be captured (only created if there are failures).

### Single-link mode (interactive)

For quick one-off captures, use `single_link.py`:

```bash
python single_link.py
```

Paste a single URL when prompted, then follow the on-screen ENTER prompts.

## How It Works

The site hides the real download link behind a Cloudflare Turnstile challenge and an HTMX-powered two-click flow. The script:

1. Opens each URL in a fresh browser context (isolated cookies/state per link).
2. Waits for the Cloudflare challenge to clear.
3. Performs a first click to satisfy the site's JavaScript "seen" logic, then closes the spawned ad popups.
4. Performs a second click and waits for the HTMX POST to `/f/<id>/go`.
5. Reads the `hx-redirect` response header, which contains the final `dl.fuckingfast.co` direct link.
6. Saves the link to `direct_links.txt` immediately (crash-safe).

## Files

| File | Purpose |
|------|---------|
| `debug.py` | Batch processor — reads `urls.txt`, writes `direct_links.txt` |
| `single_link.py` | Interactive single-URL capture for quick testing |
| `urls.txt` | Input list of `fuckingfast.co` URLs (one per line) |
| `direct_links.txt` | Output — extracted direct download links |
| `failed_urls.txt` | URLs that failed extraction (for easy re-runs) |
| `requirements.txt` | Python dependencies |

## Notes

- A browser window is visible while running (headed mode) because Cloudflare's challenge is more reliable when not headless.
- If some links fail, re-run the script with the contents of `failed_urls.txt` as the new `urls.txt`.
- Each URL is processed in its own browser context for full state isolation.