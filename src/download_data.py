"""Utility to download the official Olist Brazilian E-Commerce dataset into data/raw."""

from pathlib import Path
from typing import Dict
import requests

from src.config import DATA_RAW_DIR, DATASET_FILES, OLIST_GITHUB_RAW_BASE


def download_olist_dataset(
    target_dir: Path = DATA_RAW_DIR,
    force: bool = False,
    timeout: int = 60,
) -> Dict[str, Path]:
    """Download all 9 Olist CSV files from the official Olist GitHub repository.

    Args:
        target_dir: Directory where CSV files are saved.
        force: Re-download even if the file already exists locally.
        timeout: HTTP request timeout in seconds per file.

    Returns:
        Mapping of logical table names to downloaded file paths.
    """
    target_dir.mkdir(parents=True, exist_ok=True)
    downloaded: Dict[str, Path] = {}

    for key, filename in DATASET_FILES.items():
        dest = target_dir / filename
        if dest.exists() and dest.stat().st_size > 0 and not force:
            print(f"[SKIP] {filename} already exists ({dest.stat().st_size:,} bytes)")
            downloaded[key] = dest
            continue

        url = f"{OLIST_GITHUB_RAW_BASE}/{filename}"
        print(f"[DOWNLOAD] Fetching {filename} from {url} ...")
        with requests.get(url, stream=True, timeout=timeout) as resp:
            resp.raise_for_status()
            tmp_dest = dest.with_suffix(".csv.tmp")
            with open(tmp_dest, "wb") as f:
                for chunk in resp.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        f.write(chunk)
            tmp_dest.replace(dest)
        print(f"[OK] Saved {filename} ({dest.stat().st_size:,} bytes)")
        downloaded[key] = dest

    return downloaded


if __name__ == "__main__":
    download_olist_dataset()
