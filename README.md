# kb-sync-bot

Automated knowledge base sync pipeline that scrapes support articles into clean Markdown, detects deltas (`added`, `updated`, `skipped`), and uploads only new or changed files to a Google Gemini File Search store on a daily schedule.

## Setup

1. Clone the repository and install dependencies:
   ```bash
   pip install -r requirements.txt

```

2. Copy `.env.sample` to `.env` and fill in your values:
```text
GEMINI_API_KEY=your_gemini_api_key
GEMINI_STORE_ID=fileSearchStores/your_store_id

```


(`API_KEY` is also accepted as a fallback for `GEMINI_API_KEY`.)

## Chunking & Sync Strategy

* **Ingestion & Normalization:** Fetches articles via the Zendesk Help Center API (plus a targeted search query to include YouTube guides), strips nav/header/footer/script/style tags, converts root-relative links to absolute URLs, and saves clean `<slug>.md` files with `Article URL:` and `Updated At:` headers.
* **Chunking:** Uses Gemini File Search whitespace chunking (`max_tokens_per_chunk=400`, `max_overlap_tokens=40`) to keep procedural steps intact while preserving context across chunk boundaries.
* **Delta Detection:** Stores article `updated_at` timestamps and SHA-256 content hashes in `data/state.json`. Subsequent runs upload only `added` or `updated` files and log `added`, `updated`, `skipped`, and `uploaded` counts.

## Run Locally

### Python

```bash
python main.py

```

### Docker

```bash
docker build -t kb-sync-bot .
docker run --rm -e API_KEY=your_gemini_api_key -e GEMINI_STORE_ID=fileSearchStores/your_store_id kb-sync-bot

```

Runs `main.py` once and exits with status `0`.

## Daily Job Logs

* **Schedule:** Runs daily via GitHub Actions / cloud cron (`.github/workflows/daily-sync.yml` or container cron).
* **Logs / Last Run Artifact:** `[https://github.com/TanMinhh/kb-sync-bot/actions/runs/50040285260/job/154260419926]`

![Sanity check answer with citations](assets/sanity-check.png)

## Sanity Check Screenshot

Prompt: **"How do I add a YouTube video?"**