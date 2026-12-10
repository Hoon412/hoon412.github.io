import json
import requests

from bs4 import BeautifulSoup
from pathlib import Path
from datetime import datetime, timezone, timedelta

SCHOLAR_ID = "cafjDdkAAAAJ"
SCHOLAR_URL = (
    f"https://scholar.google.co.kr/citations"
    f"?user={SCHOLAR_ID}&hl=en"
)

ROOT = Path(__file__).resolve().parents[1]
SAVE_PATH = ROOT / "assets/data/scholar.json"


def fetch_scholar_metrics():
    response = requests.get(
        SCHOLAR_URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30,
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    table = soup.select_one("#gsc_rsb_st")

    if table is None:
        raise ValueError("Scholar metrics table not found.")

    rows = table.select("tbody tr")

    metrics = {}
    key_map = {
        "Citations": "citations",
    }

    for row in rows:
        cells = row.select("td")

        if len(cells) < 2:
            continue

        label = cells[0].get_text(strip=True)

        if label in key_map:
            value = cells[1].get_text(strip=True)
            metrics[key_map[label]] = int(value.replace(",", ""))

    if set(metrics) != set(key_map.values()):
        raise ValueError("Incomplete Scholar metrics.")

    if any(value < 0 for value in metrics.values()):
        raise ValueError("Invalid Scholar metrics.")

    kst = timezone(timedelta(hours=9))
    metrics["updated_at"] = datetime.now(kst).isoformat(
        timespec="seconds"
    )

    return metrics


def main():
    try:
        metrics = fetch_scholar_metrics()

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

    except Exception as e:
        print(f"Scholar update failed: {e}")
        print("Keeping the last successfully collected metrics.")


if __name__ == "__main__":
    main()