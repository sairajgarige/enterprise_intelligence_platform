"""Download and SHA-256 version documented public NLP customer-intelligence datasets."""

from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

DATASETS_ROOT = Path(__file__).resolve().parents[1] / "datasets"
RAW_DIR = DATASETS_ROOT / "raw"
MANIFEST_DIR = DATASETS_ROOT / "manifests"

NLP_DATASETS = [
    {
        "key": "customer_support_tickets",
        "title": "Multilingual Customer Support Tickets (English subset)",
        "source_name": "Hugging Face: Tobi-Bueck/customer-support-tickets",
        "source_url": "https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets",
        "license_name": "CC BY-NC 4.0",
        "download_url": "https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets/resolve/main/dataset-tickets-multi-lang-4-20k.csv",
        "local_filename": "customer_support_tickets_raw.csv",
        "limitations": (
            "Filtered to English rows with non-empty text, queue, and priority. "
            "Priority labels represent historical support queue triage annotations."
        ),
    },
    {
        "key": "bitext_support_intents",
        "title": "Bitext Customer Support Category & Intent Dataset",
        "source_name": "Hugging Face: bitext/Bitext-customer-support-llm-chatbot-training-dataset",
        "source_url": "https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset",
        "license_name": "CDLA-Sharing-1.0",
        "download_url": "https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset/resolve/main/Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv",
        "local_filename": "bitext_support_intents.csv",
        "limitations": (
            "Structured customer-service utterances covering 27 intents and 11 categories. "
            "Used for ticket intent detection and category alignment."
        ),
    },
    {
        "key": "amazon_reviews_en_sentiment",
        "title": "Amazon Multi-EN Customer Reviews (Validation Split for Sentiment Benchmark)",
        "source_name": "Hugging Face: SetFit/amazon_reviews_multi_en",
        "source_url": "https://huggingface.co/datasets/SetFit/amazon_reviews_multi_en",
        "license_name": "Apache 2.0",
        "download_url": "https://huggingface.co/datasets/SetFit/amazon_reviews_multi_en/resolve/main/validation.jsonl",
        "local_filename": "amazon_reviews_en_val.jsonl",
        "limitations": (
            "5,000 real English product reviews mapped from star rating: "
            "0-1 stars -> negative, 2 stars -> neutral, 3-4 stars -> positive (0-indexed 5-star labels)."
        ),
    },
]


def _download(url: str, target: Path) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "EnterpriseIntelligencePlatform/0.5"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    target.write_bytes(data)
    return data


def download_nlp_datasets(force: bool = False) -> list[dict[str, Any]]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

    manifests: list[dict[str, Any]] = []
    for spec in NLP_DATASETS:
        target = RAW_DIR / spec["local_filename"]
        manifest_path = MANIFEST_DIR / f"{spec['key']}.json"
        if target.exists() and manifest_path.exists() and not force:
            manifests.append(json.loads(manifest_path.read_text(encoding="utf-8")))
            continue

        print(f"Downloading {spec['key']}...")
        raw = _download(spec["download_url"], target)
        sha = hashlib.sha256(raw).hexdigest()
        version = f"v1-{sha[:12]}"

        if target.suffix == ".jsonl":
            df = pd.read_json(target, lines=True)
        else:
            df = pd.read_csv(target)

        manifest = {
            **spec,
            "version": version,
            "sha256": sha,
            "row_count": int(len(df)),
            "column_count": int(len(df.columns)),
            "columns": [str(c) for c in df.columns],
            "downloaded_at": datetime.now(timezone.utc).isoformat(),
        }
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(f"  -> {spec['local_filename']}: {len(df)} rows, cols={list(df.columns)}, version={version}")
        manifests.append(manifest)
    return manifests


if __name__ == "__main__":
    download_nlp_datasets()
