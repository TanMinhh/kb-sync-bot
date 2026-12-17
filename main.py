import os
from dotenv import load_dotenv
from scraper import save_state, scrape_articles
from uploader import upload_delta_files


def normalize_env() -> None:
    load_dotenv()
    if os.getenv("API_KEY") and not os.getenv("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = os.environ["API_KEY"]


def main() -> int:
    normalize_env()
    state_path = os.getenv("STATE_PATH", "data/state.json")
    articles_dir = os.getenv("ARTICLES_DIR", "data/articles")

    result = scrape_articles(output_dir=articles_dir, state_path=state_path)
    delta = result["added"] + result["updated"]

    upload_info = upload_delta_files(delta)
    save_state(state_path, result["next_state"])

    print(
        f"Summary -> added: {len(result['added'])}, "
        f"updated: {len(result['updated'])}, "
        f"skipped: {len(result['skipped'])}, "
        f"uploaded: {upload_info.get('uploaded', 0)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())