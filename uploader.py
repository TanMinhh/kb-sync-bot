import os
import time
from google import genai
from google.genai import types


def get_gemini_client() -> genai.Client:
    api_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or os.getenv("API_KEY")
    )
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY or API_KEY in environment.")
    return genai.Client(api_key=api_key)


def get_or_create_store(client: genai.Client, display_name: str = "optibot-kb") -> str:
    store_name = os.getenv("GEMINI_STORE_ID", "").strip()
    if store_name:
        return store_name
    store = client.file_search_stores.create(
        config=types.CreateFileSearchStoreConfig(display_name=display_name)
    )
    print(f"Created File Search store: {store.name} (save this as GEMINI_STORE_ID in .env)")
    return store.name


def upload_delta_files(
    file_paths: list[str],
    display_name: str = "optibot-kb",
    max_tokens_per_chunk: int = 400,
    overlap_tokens: int = 40,
) -> dict:
    if not file_paths:
        return {"store_id": os.getenv("GEMINI_STORE_ID", ""), "uploaded": 0, "files": []}

    client = get_gemini_client()
    store_name = get_or_create_store(client, display_name=display_name)
    uploaded_files = []

    for path in file_paths:
        if not os.path.exists(path):
            continue
        op = client.file_search_stores.upload_to_file_search_store(
            file=path,
            file_search_store_name=store_name,
            config=types.UploadToFileSearchStoreConfig(
                display_name=os.path.basename(path),
                chunking_config=types.ChunkingConfig(
                    white_space_config=types.WhiteSpaceConfig(
                        max_tokens_per_chunk=max_tokens_per_chunk,
                        max_overlap_tokens=overlap_tokens,
                    )
                ),
            ),
        )
        while not op.done:
            time.sleep(2)
            op = client.operations.get(op)
        uploaded_files.append(path)
        print(f"Uploaded & indexed: {path}")

    return {
        "store_id": store_name,
        "uploaded": len(uploaded_files),
        "files": uploaded_files,
    }