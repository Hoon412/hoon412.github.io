import json
import os
import sys
import requests

from pathlib import Path
from datetime import datetime, timezone, timedelta

SCHOLAR_ID = "YAcZeO0AAAAJ"
SERPAPI_URL = "https://serpapi.com/search.json"

ROOT = Path(__file__).resolve().parents[1]
SAVE_PATH = ROOT / "assets/data/scholar.json"


def fetch_scholar_metrics(api_key):
    response = requests.get(
        SERPAPI_URL,
        params={
            "engine": "google_scholar_author",
            "author_id": SCHOLAR_ID,
            "hl": "en",
            "api_key": api_key,
        },
        timeout=60,
    )

    try:
        data = response.json()
    except ValueError:
        # Don't print the request URL: it contains the API key.
        raise ValueError(f"SerpApi returned HTTP {response.status_code}.")

    if "error" in data:
        raise ValueError(f"SerpApi error: {data['error']}")

    if response.status_code != 200:
        raise ValueError(f"SerpApi returned HTTP {response.status_code}.")

    # cited_by.table looks like:
    # [{"citations": {"all": 38, "since_2021": 37}}, {"h_index": {...}}, ...]
    table = data.get("cited_by", {}).get("table", [])
    citations = None

    for row in table:
        if "citations" in row:
            citations = row["citations"].get("all")
            break

    if not isinstance(citations, int) or citations < 0:
        raise ValueError("Citation count not found in SerpApi response.")

    kst = timezone(timedelta(hours=9))

    return {
        "citations": citations,
        "updated_at": datetime.now(kst).isoformat(timespec="seconds"),
    }


def main():
    api_key = os.environ.get("SERPAPI_API_KEY")

    if not api_key:
        print("SERPAPI_API_KEY is not set.")
        sys.exit(1)

    try:
        metrics = fetch_scholar_metrics(api_key)
    except Exception as e:
        print(f"Scholar update failed: {e}")
        print("Keeping the last successfully collected metrics.")
        sys.exit(1)

    SAVE_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Replace the existing file only after a successful write.
    temp_path = SAVE_PATH.with_suffix(".tmp")
    temp_path.write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    temp_path.replace(SAVE_PATH)

    print("Scholar metrics updated successfully.")
    print(metrics)


if __name__ == "__main__":
    main()
