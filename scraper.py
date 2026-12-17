import hashlib
import json
import os
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from markdownify import markdownify as md
import requests

BASE_URL = "https://support.optisigns.com"
API_URL = f"{BASE_URL}/api/v2/help_center/en-us/articles.json"
SEARCH_URL = f"{BASE_URL}/api/v2/help_center/articles/search.json"


def slugify(text: str, fallback_id: int) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:80] if slug else f"article-{fallback_id}"


def clean_html_to_markdown(html: str) -> str:
    soup = BeautifulSoup(html or "", "html.parser")
    for tag in soup(["nav", "header", "footer", "aside", "script", "style", "noscript"]):
        tag.decompose()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith("/"):
            a["href"] = urljoin(BASE_URL, href)
    converted = md(str(soup), heading_style="ATX", code_language_callback=lambda el: "")
    return re.sub(r"\n{3,}", "\n\n", converted).strip()


def fetch_articles(min_articles: int = 35, per_page: int = 50) -> list[dict]:
    articles = []
    url = API_URL
    params = {"per_page": per_page}
    while url and len(articles) < min_articles:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        articles.extend(data.get("articles", []))
        url = data.get("next_page")
        params = None
    return articles[:max(min_articles, len(articles))]


def fetch_search_articles(query: str = "youtube", per_page: int = 10) -> list[dict]:
    resp = requests.get(
        SEARCH_URL,
        params={"query": query, "per_page": per_page},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json().get("results", [])


def load_state(state_path: str) -> dict:
    if not os.path.exists(state_path):
        return {}
    with open(state_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(state_path: str, state: dict) -> None:
    os.makedirs(os.path.dirname(state_path) or ".", exist_ok=True)
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, sort_keys=True)


def scrape_articles(
    output_dir: str = "data/articles",
    state_path: str = "data/state.json",
    min_articles: int = 35,
    search_query: str = "youtube",
    search_per_page: int = 10,
) -> dict:
    os.makedirs(output_dir, exist_ok=True)
    prev_state = load_state(state_path)
    next_state = dict(prev_state)

    raw_articles = fetch_articles(min_articles=min_articles)
    extra_articles = fetch_search_articles(query=search_query, per_page=search_per_page)

    by_id = {str(a["id"]): a for a in raw_articles}
    for a in extra_articles:
        by_id.setdefault(str(a["id"]), a)
    merged_articles = list(by_id.values())

    added = []
    updated = []
    skipped = []

    for art in merged_articles:
        art_id = str(art["id"])
        title = (art.get("title") or "").strip()
        html_url = (art.get("html_url") or "").strip()
        updated_at = (art.get("updated_at") or "").strip()
        body_md = clean_html_to_markdown(art.get("body") or "")

        content = (
            f"# {title}\n\n"
            f"Article URL: {html_url}\n"
            f"Updated At: {updated_at}\n\n"
            f"{body_md}\n"
        )
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()

        slug = slugify(title, art["id"])
        file_path = os.path.join(output_dir, f"{slug}.md")

        old = prev_state.get(art_id)
        if not old:
            status = "added"
            added.append(file_path)
        elif old.get("hash") != content_hash or old.get("updated_at") != updated_at:
            status = "updated"
            updated.append(file_path)
        else:
            status = "skipped"
            skipped.append(file_path)

        if status != "skipped" or not os.path.exists(file_path):
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)

        next_state[art_id] = {
            "id": art_id,
            "title": title,
            "slug": slug,
            "file_path": file_path,
            "html_url": html_url,
            "updated_at": updated_at,
            "hash": content_hash,
        }

    return {
        "total_fetched": len(merged_articles),
        "added": added,
        "updated": updated,
        "skipped": skipped,
        "next_state": next_state,
    }


if __name__ == "__main__":
    result = scrape_articles()
    save_state("data/state.json", result["next_state"])
    print(f"Fetched: {result['total_fetched']}")
    print(f"Added: {len(result['added'])}, Updated: {len(result['updated'])}, Skipped: {len(result['skipped'])}")