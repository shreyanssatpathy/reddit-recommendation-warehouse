"""Sample the Amazon Reviews 2023 Electronics corpus without downloading 22.6 GB.

The file is a 22.6 GB JSONL on the HuggingFace CDN, which serves byte ranges.
Rather than pulling the whole thing we read small windows at deterministic
pseudo-random offsets and keep only the complete lines inside each window.
Consecutive records in the file carry unrelated ASINs, users and years, so
offset sampling is a reasonable proxy for a random sample.
"""

import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor

import requests

URL = (
    "https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023"
    "/resolve/main/raw/review_categories/Electronics.jsonl"
)
TOTAL_BYTES = 22_616_233_652
CHUNKS = 40
CHUNK_BYTES = 2 * 1024 * 1024
SEED = 20260826
OUT = "data/spike/reviews_sample.jsonl"


def fetch(offset: int) -> list[dict]:
    """Read one window and return the complete JSON lines inside it."""
    end = min(offset + CHUNK_BYTES - 1, TOTAL_BYTES - 1)
    for attempt in range(3):
        try:
            r = requests.get(
                URL, headers={"Range": f"bytes={offset}-{end}"}, timeout=120
            )
            r.raise_for_status()
            break
        except requests.RequestException:
            if attempt == 2:
                raise
    # First and last lines are almost certainly truncated by the window edges.
    lines = r.content.split(b"\n")[1:-1]
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def main() -> None:
    rng = random.Random(SEED)
    offsets = sorted(
        rng.randrange(0, TOTAL_BYTES - CHUNK_BYTES) for _ in range(CHUNKS)
    )

    rows: list[dict] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for i, chunk in enumerate(pool.map(fetch, offsets), 1):
            rows.extend(chunk)
            print(f"  chunk {i}/{CHUNKS}: +{len(chunk)} (total {len(rows)})",
                  file=sys.stderr)

    # Offsets are drawn with replacement and windows can overlap; dedupe.
    seen, unique = set(), []
    for r in rows:
        key = (r.get("user_id"), r.get("asin"), r.get("timestamp"))
        if key not in seen:
            seen.add(key)
            unique.append(r)

    with open(OUT, "w") as f:
        for r in unique:
            f.write(json.dumps(r) + "\n")

    print(f"\n{len(unique)} unique reviews -> {OUT}")
    print(f"sampled {CHUNKS * CHUNK_BYTES / 1e6:.0f} MB of {TOTAL_BYTES / 1e9:.1f} GB "
          f"({CHUNKS * CHUNK_BYTES / TOTAL_BYTES * 100:.3f}%)")


if __name__ == "__main__":
    main()
